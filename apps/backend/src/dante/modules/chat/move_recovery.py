"""Owner-only reconciliation of private move receipts on an offline candidate.

The recovery host isolates producers and traffic and supplies the source lineage
independently of either database. This step neither opens a channel nor sends work.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps
from uuid import UUID

from sqlalchemy import Table, bindparam, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.watches.authority import Owner, WorkError, lock_owner
from dante.modules.watches.recovery import Attestation, require_attestation
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Row

from .move_receipt import now


def _digest(*values: object) -> str:
    return sha256(dumps(values, default=str, separators=(",", ":")).encode()).hexdigest()


def _utc(value: datetime | None) -> datetime | None:
    return value.astimezone(UTC) if value is not None else None


@dataclass(frozen=True, slots=True, repr=False)
class Channel:
    """Original panel lineage from the recovery host, never from a client."""

    owner: Owner
    history: UUID
    epoch: int
    generation: int

    def __post_init__(self) -> None:
        if not isinstance(self.history, UUID) or any(
            type(n) is not int or n < 1 for n in (self.epoch, self.generation)
        ):
            raise WorkError("bad_lineage")


@dataclass(frozen=True, slots=True, repr=False)
class Delivery:
    operation: str
    binding: str
    state: str
    card: UUID | None
    published: datetime | None
    opened: datetime | None

    @classmethod
    def from_row(cls, row: Row) -> Delivery:
        binding = _digest(
            row.account_ref,
            row.self_person_ref,
            row.operation_id,
            row.native_operation,
            row.proposal_ref,
            row.intent_fingerprint,
            row.schedule_ref,
            row.occurrence_ref,
            row.prior_state,
            row.result_state,
            _utc(row.starts_at),
            _utc(row.ends_at),
            row.zone_id,
            _utc(row.committed_at),
            _utc(row.due_before),
        )
        return cls(
            row.operation_id,
            binding,
            row.notice_state,
            row.card_ref,
            _utc(row.published_at),
            _utc(row.opened_at),
        )

    def follows(self, prior: Delivery) -> bool:
        if self == prior:
            return True
        if self.operation != prior.operation or self.binding != prior.binding:
            return False
        if prior.state == "PENDING":
            return self.state in {"PUBLISHED", "WITHDRAWN", "EXPIRED"}
        return (
            self.state == prior.state == "PUBLISHED"
            and self.card == prior.card
            and self.published == prior.published
            and prior.opened is None
            and self.opened is not None
        )


@dataclass(frozen=True, slots=True, repr=False)
class Panel:
    channel: Channel
    entries: tuple[Delivery, ...]

    @property
    def digest(self) -> str:
        c = self.channel
        return _digest(
            "move-panel-v1",
            *c.owner.key,
            c.history,
            c.epoch,
            c.generation,
            [
                (e.operation, e.binding, e.state, e.card, e.published, e.opened)
                for e in self.entries
            ],
        )


async def _read(db: AsyncSession, channel: Channel) -> Panel:
    owner = channel.owner
    query = (
        select(Row)
        .where(Row.account_ref == owner.account, Row.self_person_ref == owner.person)
        .order_by(Row.operation_id.collate("C"))
        .execution_options(yield_per=256, populate_existing=True)
    )
    rows = await db.stream_scalars(query)
    try:
        entries = [Delivery.from_row(row) async for row in rows]
    finally:
        await rows.close()
    return Panel(channel, tuple(entries))


async def inventory(db: AsyncSession, channel: Channel) -> Panel:
    """Take a complete inventory after fencing. Keep the table stable until commit."""
    if not await db.scalar(
        text("""
        SELECT pg_has_role(relowner, 'USAGE') AND current_setting('transaction_isolation')='read committed'
        FROM pg_class WHERE oid='dante.plan_move_receipt'::regclass
    """)
    ):
        raise WorkError("operator_required")
    await lock_owner(db, channel.owner)
    await db.execute(text("LOCK TABLE dante.plan_move_receipt IN SHARE ROW EXCLUSIVE MODE NOWAIT"))
    return await _read(db, channel)


async def reconcile(
    db: AsyncSession,
    origin: Channel,
    final: Panel,
    authority: Callable[[], Attestation | None],
) -> int:
    """Reinstate proven panel facts only. Never synthesize a missing native commit.

    The authority is a current process-local head, without network I/O. Any
    discrepancy requires continued isolation. The caller owns the transaction.
    """
    channel = final.channel
    if (
        channel.owner != origin.owner
        or channel.history != origin.history
        or channel.epoch != origin.epoch
        or channel.generation < origin.generation
    ):
        raise WorkError("divergent_history")
    digest = final.digest
    witness = authority()
    grant = require_attestation(
        channel.owner, channel.epoch, channel.history, channel.generation, digest, witness
    )

    async def verify() -> None:
        if grant.valid_until <= await now(db) or authority() != witness:
            raise WorkError("unproven_history")

    async with db.begin_nested():
        copy = await inventory(db, origin)
        await verify()
        if len(final.entries) != len(copy.entries):
            raise WorkError("native_recovery_required")
        changes = []
        for prior, current in zip(copy.entries, final.entries, strict=True):
            if not current.follows(prior):
                raise WorkError("divergent_history")
            if current != prior:
                changes.append(
                    {
                        "op": current.operation,
                        "state": current.state,
                        "card": current.card,
                        "published": current.published,
                        "opened": current.opened,
                    }
                )
        if changes:
            table = Row.__table__
            if not isinstance(table, Table):
                raise WorkError("invalid_mapping")
            statement = (
                update(table)
                .where(
                    table.c.account_ref == channel.owner.account,
                    table.c.self_person_ref == channel.owner.person,
                    table.c.operation_id == bindparam("op"),
                )
                .values(
                    notice_state=bindparam("state"),
                    card_ref=bindparam("card"),
                    published_at=bindparam("published"),
                    opened_at=bindparam("opened"),
                )
            )
            await db.execute(statement, changes)
            if await _read(db, channel) != final:
                raise WorkError("divergent_history")
        await verify()
        return len(changes)
