"""Read-only C26 rehearsal. Compare independent, trusted snapshots, never authorize deployment."""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from dante.modules.intelligence.contracts.bounded_json import Bounds, decode

LIMITS = Bounds(1_048_576, 12, 65536, 19)
Ref = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Position = Annotated[int, Field(gt=0)]
FAMILIES = frozenset(
    {
        "producers",
        "consumers",
        "active",
        "suspended",
        "errors",
        "uncertain",
        "claims",
        "mandates",
        "dormant_clients",
        "callbacks",
        "copies",
        "recovery",
    }
)


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)


class Cut(Record):
    owner: Ref
    release: Ref
    generation: Position
    frontier: Position
    observed_at: Position
    expires_at: Position
    previous_reader: Position


class Dependency(Record):
    identity: Ref
    minimum_reader: Position


class Outcome(Dependency):
    state: Literal["pending", "drained", "transferred", "isolated", "denied"]
    proof: Ref | None = None
    target: Ref | None = None
    reader: Position | None = None
    recovery: Ref | None = None

    def settled(self) -> bool:
        if self.proof is None or self.state == "pending":
            return False
        if self.state == "transferred":
            return (
                self.target is not None
                and self.target != self.identity
                and self.reader is not None
                and self.reader >= self.minimum_reader
            )
        if self.target is not None:
            return False
        if self.state == "isolated":
            return (
                self.reader is not None
                and self.reader >= self.minimum_reader
                and self.recovery is not None
            )
        return self.reader is None and (self.state == "drained" or self.recovery is not None)


class Snapshot(Record):
    cut: Cut
    first_incompatible_write: Position | None


class Inventory(Snapshot):
    expected: dict[str, list[Dependency]]


class Evidence(Snapshot):
    actual: dict[str, list[Outcome]]
    actions_fenced: Position | None
    writers_drained: Position | None
    credentials_retired: Position | None
    destinations_closed: Position | None
    previous_constraints_preserved: bool
    recovery_proof: Ref | None


def _index(
    groups: dict[str, list[Dependency]] | dict[str, list[Outcome]],
) -> dict[tuple[str, str], int]:
    if groups.keys() != FAMILIES:
        raise ValueError("coverage")
    index: dict[tuple[str, str], int] = {}
    for family, rows in groups.items():
        for row in rows:
            key = family, row.identity
            if key in index:
                raise ValueError("duplicate")
            index[key] = row.minimum_reader
    return index


class Review(Record):
    response: Literal["contain", "forward_only", "rollback_review"]
    retirement: Literal["hold", "reader_review"] = "hold"


HOLD = Review(response="contain")


def review(inventory: bytes, evidence: bytes, *, now: int) -> Review:
    """Positions share a single ordered owner log. No inference from elapsed inactivity."""
    try:
        baseline = Inventory.model_validate(decode(inventory, LIMITS))
        live = Evidence.model_validate(decode(evidence, LIMITS))
        cut = baseline.cut
        if (
            type(now) is not int
            or live.cut != cut
            or not cut.observed_at <= now < cut.expires_at
            or _index(baseline.expected) != _index(live.actual)
        ):
            return HOLD
    except ValueError:
        return HOLD

    first = live.first_incompatible_write
    if (
        (
            baseline.first_incompatible_write is not None
            and baseline.first_incompatible_write != first
        )
        or (first is not None and first > cut.frontier)
        or live.actions_fenced is None
        or live.writers_drained is None
        or (first is not None and first >= live.writers_drained)
        or not live.actions_fenced < live.writers_drained <= cut.frontier
    ):
        return HOLD

    resolved = all(row.settled() for rows in live.actual.values() for row in rows)
    # Binary rollback and removal of historical readers are independent decisions.
    readable = (
        first is None
        and live.previous_constraints_preserved
        and all(
            row.minimum_reader <= cut.previous_reader
            for rows in live.actual.values()
            for row in rows
        )
    )
    retired = (
        live.credentials_retired is not None
        and live.destinations_closed is not None
        and live.writers_drained < live.credentials_retired <= cut.frontier
        and live.writers_drained < live.destinations_closed <= cut.frontier
    )
    if not resolved or not live.recovery_proof:
        return HOLD if readable else Review(response="forward_only")
    return Review(
        response="rollback_review" if readable else "forward_only",
        retirement="reader_review" if retired else "hold",
    )


def _read(path: Path) -> bytes:
    if not path.is_file():
        raise ValueError("regular_file_required")
    with path.open("rb") as source:
        return source.read(LIMITS.size + 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = review(_read(args.inventory), _read(args.evidence), now=int(time.time()))
    except OSError, ValueError:
        result = HOLD
    sys.stdout.write(json.dumps(result.model_dump()) + "\n")
    return 0 if result.retirement == "reader_review" and result.response == "rollback_review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
