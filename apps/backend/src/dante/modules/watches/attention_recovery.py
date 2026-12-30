"""Private attention inventory. A restored balance never authorizes a send."""

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import NamedTuple
from uuid import UUID, uuid5

from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.attention import AttentionEntryRow as Entry
from dante.platform.database.mappings.attention import AttentionProgressRow as Progress
from dante.platform.database.mappings.watches import WatchEpochRow as Epoch

from .authority import Owner, WorkError


def settlement_version(ref: UUID, attempt: UUID, state: str) -> UUID:
    return uuid5(attempt, f"attention/v1:{ref}:{state}")


class Record(NamedTuple):
    kind: str
    ref: UUID
    topic: UUID
    version: UUID
    basis: UUID
    state: str
    recorded: datetime
    changed: datetime
    deadline: datetime | None
    resume: datetime | None

    def follows(self, old: Record, attempt: UUID | None) -> bool:
        if self == old:
            return True
        if (
            self.topic != old.topic
            or self.recorded != old.recorded
            or self.changed < old.changed
            or self.version == old.version
            or old.state in {"ACCEPTED", "DISMISSED"}
        ):
            return False
        if old.kind != "SLOT" or old.state == "RELEASED":
            return True
        # The same reservation must explain both versions. A missing
        # correlation cannot free a slot, even in a later attested copy.
        if self.deadline != old.deadline or self.basis != old.basis:
            return False
        if old.state == "RESERVED":
            attempt = old.version
        elif attempt is None or old.version != settlement_version(old.ref, attempt, "UNKNOWN"):
            return False
        return self.state in {
            "UNKNOWN",
            "ACCEPTED",
            "RELEASED",
        } and self.version == settlement_version(self.ref, attempt, self.state)


class Cursor(NamedTuple):
    kind: str
    ref: UUID
    topic: UUID
    history: UUID
    through: int
    boundary: UUID
    batch: UUID
    changed: datetime

    def follows(self, old: Cursor) -> bool:
        # A later position still requires the source's contiguous history on resume.
        return self == old or (
            self.topic == old.topic
            and self.history == old.history
            and self.through > old.through
            and self.changed >= old.changed
            and self.batch != old.batch
        )


class Totals(NamedTuple):
    """Snapshot of local decisions. A publication or acceptance is not exposure."""

    publications: int
    deferred: int
    dismissed: int
    reserved: int
    unknown: int
    accepted: int
    released: int


@dataclass(frozen=True, slots=True)
class Inventory:
    records: tuple[Record, ...]
    cursors: tuple[Cursor, ...]

    def compare(self, copy: Inventory, attempts: tuple[tuple[UUID, UUID], ...]) -> None:
        rows = {(r.kind, r.ref): r for r in self.records}
        progress = {(c.kind, c.ref): c for c in self.cursors}
        correlated = dict(attempts)
        if (
            len(rows) != len(self.records)
            or len(progress) != len(self.cursors)
            or len(correlated) != len(attempts)
            or any(
                (r.kind, r.ref) not in rows
                or not rows[r.kind, r.ref].follows(r, correlated.get(r.ref))
                for r in copy.records
            )
            or any(
                (c.kind, c.ref) not in progress or not progress[c.kind, c.ref].follows(c)
                for c in copy.cursors
            )
        ):
            raise WorkError("divergent_history")

    @property
    def totals(self) -> Totals:
        counts = Counter(r.state for r in self.records)
        return Totals(
            counts["SHOWN"] + counts["LATER"] + counts["DISMISSED"],
            counts["LATER"],
            counts["DISMISSED"],
            counts["RESERVED"],
            counts["UNKNOWN"],
            counts["ACCEPTED"],
            counts["RELEASED"],
        )

    @property
    def unresolved(self) -> tuple[UUID, ...]:
        return tuple(
            r.ref for r in self.records if r.kind == "SLOT" and r.state in {"UNKNOWN", "RESERVED"}
        )


async def inventory(db: AsyncSession, owner: Owner) -> Inventory:
    """Read both owner-wide ledgers only behind the isolated root and owner lock."""
    states = set(
        await db.scalars(
            select(Epoch.state).where(
                Epoch.account_ref == owner.account, Epoch.self_person_ref == owner.person
            )
        )
    )
    if states != {"ISOLATED"}:
        raise WorkError("isolation_required")
    records: list[Record] = []
    cursors: list[Cursor] = []
    while True:
        q = select(Entry).where(
            Entry.account_ref == owner.account, Entry.self_person_ref == owner.person
        )
        if records:
            last = records[-1]
            q = q.where(tuple_(Entry.kind, Entry.entry_ref) > (last.kind, last.ref))
        page = (
            await db.scalars(
                q.order_by(Entry.kind, Entry.entry_ref)
                .limit(64)
                .execution_options(populate_existing=True)
            )
        ).all()
        records.extend(
            Record(
                row.kind,
                row.entry_ref,
                row.topic_ref,
                row.version_ref,
                row.basis_ref,
                row.state,
                row.recorded_at.astimezone(UTC),
                row.changed_at.astimezone(UTC),
                row.use_before.astimezone(UTC) if row.use_before else None,
                row.resume_at.astimezone(UTC) if row.resume_at else None,
            )
            for row in page
        )
        if len(page) < 64:
            break
    while True:
        query = select(Progress).where(
            Progress.account_ref == owner.account, Progress.self_person_ref == owner.person
        )
        if cursors:
            end = cursors[-1]
            query = query.where(tuple_(Progress.kind, Progress.stream_ref) > (end.kind, end.ref))
        advances = (
            await db.scalars(
                query.order_by(Progress.kind, Progress.stream_ref)
                .limit(64)
                .execution_options(populate_existing=True)
            )
        ).all()
        cursors.extend(
            Cursor(
                c.kind,
                c.stream_ref,
                c.topic_ref,
                c.history_ref,
                c.through_position,
                c.boundary_ref,
                c.batch_ref,
                c.changed_at.astimezone(UTC),
            )
            for c in advances
        )
        if len(advances) < 64:
            return Inventory(tuple(records), tuple(cursors))
