"""Read-only operator check. Never load an administrative key into the Home runtime."""

import argparse
import json
import os
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from hashlib import sha256
from time import monotonic
from typing import TYPE_CHECKING, Any
from uuid import UUID

import httpx2

from dante.modules.intelligence.contracts.bounded_json import Bounds, decode

if TYPE_CHECKING:
    from dante.modules.chat.accounting_evidence import AccountingAuthority
    from dante.modules.chat.charge_recovery import Inventory
    from dante.modules.chat.project_statement import Allocation, Difference

_URL = "https://api.openai.com/v1/organization/costs"
_DAY = 86400
_LIMITS = Bounds(262144, 16, 16384, 48)


class CostsError(ValueError):
    """Fixed diagnostic only. Never echo headers, URLs or documents."""


def _nano(amount: object) -> int:
    if not isinstance(amount, dict) or amount.get("currency") != "usd":
        raise CostsError("invalid_currency")
    value = amount.get("value")
    if (type(value) is not int and not isinstance(value, Decimal)) or value < 0:
        raise CostsError("invalid_amount")
    if value == 0:
        return 0
    if isinstance(value, Decimal) and not -9 <= value.adjusted() <= 47:
        raise CostsError("invalid_precision")
    numerator, denominator = value.as_integer_ratio()
    nano, remainder = divmod(numerator * 1_000_000_000, denominator)
    if remainder:
        raise CostsError("invalid_precision")
    return nano


def _page(raw: bytes) -> dict[str, Any]:
    try:
        # Apply the shared duplicate-key, depth and number limits first.
        # Read the original decimal lexemes instead of converting binary floats.
        decode(raw, _LIMITS)
        body = json.loads(raw, parse_float=Decimal)
    except ValueError, ArithmeticError, RecursionError:
        raise CostsError("invalid_page") from None
    if (
        not isinstance(body, dict)
        or body.get("object") != "page"
        or type(body.get("has_more")) is not bool
        or not isinstance(body.get("data"), list)
        or not body["data"]
    ):
        raise CostsError("invalid_page")
    return body


def _bucket(item: object, project: str) -> tuple[int, int]:
    if not isinstance(item, dict) or item.get("object") != "bucket":
        raise CostsError("invalid_bucket")
    start, end = item.get("start_time"), item.get("end_time")
    if type(start) is not int or type(end) is not int or end - start != _DAY or start % _DAY:
        raise CostsError("invalid_bucket")
    rows = item.get("results")
    # The query groups only by project. Empty data is not evidence of zero spend.
    if not isinstance(rows, list) or len(rows) != 1:
        raise CostsError("unproven_day")
    row = rows[0]
    if (
        not isinstance(row, dict)
        or row.get("object") != "organization.costs.result"
        or row.get("project_id") != project
        or row.get("line_item") is not None
        or row.get("api_key_id") is not None
    ):
        raise CostsError("invalid_result")
    return start, _nano(row.get("amount"))


@dataclass(frozen=True, slots=True, repr=False)
class ProjectCosts:
    provider_project: str
    start: int
    end: int
    amounts: tuple[int, ...]

    @property
    def amount(self) -> int:
        return sum(self.amounts)

    @property
    def reference(self) -> str:
        # Stable across page order, sensitive to revisions with identical totals.
        fields = [
            "openai-costs:v1:usd_nano",
            self.provider_project,
            self.start,
            self.end,
            self.amounts,
        ]
        return (
            "openai:"
            + sha256(json.dumps(fields, separators=(",", ":")).encode("ascii")).hexdigest()
        )

    def compare(
        self,
        authority: AccountingAuthority,
        snapshot: Inventory,
        rows: tuple[Allocation, ...],
        payload: bytes,
        *,
        project: UUID,
        source: UUID,
        clock: Callable[[], datetime],
    ) -> Difference:
        """The independent issuer must bind the reference and the allocation evidence."""
        from dante.modules.chat.charge_recovery import RecoveryError

        result = authority.statement(snapshot, rows, payload, clock=clock)
        if (
            result.project != project
            or result.source != source
            or result.reference != self.reference
            or result.reported != self.amount
            or result.period.start != datetime.fromtimestamp(self.start, UTC)
            or result.period.end != datetime.fromtimestamp(self.end, UTC)
        ):
            raise RecoveryError("statement_mismatch")
        return result


def collect(
    project: str, start: date, end: date, *, now: datetime, fetch: Callable[[dict[str, str]], bytes]
) -> ProjectCosts:
    if (
        not re.fullmatch(r"proj_[A-Za-z0-9_-]{1,200}", project)
        or type(start) is not date
        or type(end) is not date
        or now.utcoffset() is None
        or not date(1970, 1, 1) <= start < end <= now.astimezone(UTC).date()
    ):
        raise CostsError("invalid_scope")
    first = int(datetime.combine(start, time.min, UTC).timestamp())
    stop = int(datetime.combine(end, time.min, UTC).timestamp())
    params = {
        "start_time": str(first),
        "end_time": str(stop),
        "project_ids[]": project,
        "group_by[]": "project_id",
        "bucket_width": "1d",
        "limit": "180",
    }
    amounts: dict[int, int] = {}
    seen: set[str] = set()
    while True:
        page = _page(fetch(dict(params)))
        for item in page["data"]:
            day, nano = _bucket(item, project)
            if day in amounts or not first <= day < stop:
                raise CostsError("unexpected_day")
            amounts[day] = nano
        cursor = page.get("next_page")
        if not page["has_more"]:
            if cursor is not None or len(amounts) != (end - start).days:
                raise CostsError("incomplete_period")
            break
        if (
            not isinstance(cursor, str)
            or not 1 <= len(cursor) <= 2048
            or not cursor.isascii()
            or not cursor.isprintable()
            or not cursor.strip()
            or cursor in seen
            or len(amounts) >= (end - start).days
        ):
            raise CostsError("invalid_cursor")
        seen.add(cursor)
        params["page"] = cursor
    return ProjectCosts(project, first, stop, tuple(amounts[d] for d in range(first, stop, _DAY)))


def _read(client: httpx2.Client, key: str, params: dict[str, str], deadline: float) -> bytes:
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise CostsError("deadline")
    headers = {"Authorization": f"Bearer {key}", "Accept-Encoding": "identity"}
    with client.stream(
        "GET", _URL, params=params, headers=headers, timeout=min(remaining, 10.0)
    ) as result:
        if result.status_code != 200:
            raise CostsError(
                "costs_access_denied" if result.status_code in {401, 403} else "costs_unavailable"
            )
        if (
            result.headers.get("content-type", "").split(";")[0].strip().lower()
            != "application/json"
            or result.headers.get("content-encoding", "identity").lower() != "identity"
        ):
            raise CostsError("invalid_response")
        body = bytearray()
        for chunk in result.iter_bytes(chunk_size=16384):
            if len(body) + len(chunk) > _LIMITS.size or monotonic() >= deadline:
                raise CostsError("response_limit")
            body.extend(chunk)
        return bytes(body)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare closed UTC days. End date is exclusive.")
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    key = os.environ.get("OPENAI_ADMIN_KEY")
    project = os.environ.get("DANTE_OPENAI_COSTS_PROJECT_ID")
    if not key or not project:
        sys.stderr.write("BLOCKED_ENV: missing administrative cost access or project\n")
        return 2
    try:
        deadline = monotonic() + 60
        with httpx2.Client(follow_redirects=False, trust_env=False) as client:
            report = collect(
                project,
                args.start,
                args.end,
                now=datetime.now(UTC),
                fetch=lambda params: _read(client, key, params, deadline),
            )
    except CostsError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    except httpx2.HTTPError, ValueError, OSError:
        sys.stderr.write("costs_unavailable\n")
        return 1
    sys.stdout.write(
        json.dumps(
            {
                "ref": report.reference,
                "amount": report.amount,
                "unit": "usd_nano",
                "period_start": report.start,
                "period_end": report.end,
            }
        )
        + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
