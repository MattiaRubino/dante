"""Aggregate statement checks against an independently verified Home project cut.

The statement never settles a per-attempt movement or releases a reservation.
The issuer owns the complete allocation basis, including differences between
quota and provider billing periods. No allocation is inferred from invoice totals.
"""

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID

from dante.modules.intelligence import home_gateway
from dante.modules.intelligence.application.exposure import Balance, Window

from .charge_recovery import Inventory, RecoveryError


@dataclass(frozen=True, slots=True, repr=False)
class Allocation:
    binding: str
    billed_at: datetime

    def __post_init__(self) -> None:
        if (
            not isinstance(self.binding, str)
            or not re.fullmatch(r"[a-f0-9]{64}", self.binding)
            or not isinstance(self.billed_at, datetime)
            or self.billed_at.utcoffset() is None
        ):
            raise RecoveryError("invalid_period_assignment")
        object.__setattr__(self, "billed_at", self.billed_at.astimezone(UTC))


def allocation_digest(rows: tuple[Allocation, ...]) -> str:
    """Commit to the entire assignment in canonical inventory order."""
    digest = sha256(b"home-period:v1\n")
    for row in rows:
        digest.update(bytes.fromhex(row.binding))
        digest.update(row.billed_at.isoformat(timespec="microseconds").encode("ascii"))
    return digest.hexdigest()


@dataclass(frozen=True, slots=True, repr=False)
class Difference:
    project: UUID
    source: UUID
    reference: str
    inventory: str
    period: Window
    entries: int
    reported: int
    local: Balance
    pending: int
    disputed: int
    unreadable: int

    @property
    def unattributed(self) -> int:
        """Signed variance against known amounts only. An exposure is not a debit."""
        return self.reported - self.local.confirmed - self.local.opening


def compare_period(
    snapshot: Inventory,
    rows: tuple[Allocation, ...],
    *,
    project: UUID,
    source: UUID,
    reference: str,
    start: datetime,
    end: datetime,
    amount: int,
    expected_inventory: str,
    expected_allocations: str,
) -> Difference:
    period = Window(start, end)
    if (
        not isinstance(snapshot, Inventory)
        or not isinstance(rows, tuple)
        or len(rows) != len(snapshot.debits)
        or type(amount) is not int
        or amount < 0
        or not all(isinstance(row, Allocation) for row in rows)
        or allocation_digest(rows) != expected_allocations
        or snapshot.digest != expected_inventory
    ):
        raise RecoveryError("invalid_period_coverage")
    total = Balance()
    count = pending = disputed = unreadable = 0
    seen = set()
    for debit, row in zip(snapshot.debits, rows, strict=True):
        if row.binding != debit.binding or row.binding in seen:
            raise RecoveryError("invalid_period_coverage")
        seen.add(row.binding)
        if not period.start <= row.billed_at < period.end:
            continue
        count += 1
        total += debit.amount
        disputed += debit.disputed
        pending += bool(
            debit.amount.reserved
            or debit.amount.exposed
            or debit.state in {"unknown", "dispatching", "conflict"}
        )
        unreadable += debit.attempt is not None and not home_gateway.reads_reservation(
            debit.profile, debit.maximum
        )
    return Difference(
        project,
        source,
        reference,
        expected_inventory,
        period,
        count,
        amount,
        total,
        pending,
        disputed,
        unreadable,
    )
