"""Read-only partition evidence for a coordinated placement-receipt upgrade.

Run on the source and on the isolated destination at the same owner frontier.
The returned summary contains no raw identifiers. It does not attest the cut,
the operator or the ability of a previous binary to enforce current constraints.
"""

import time
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from json import dumps
from uuid import UUID

from sqlalchemy import select, text, tuple_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.chat.move_recovery import Delivery
from dante.platform.database.mappings.application_context import AccountApplicationContextRow
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Receipt
from tooling import transition_review as transition
from tooling.transition_review import LIMITS, Commitment, Dependency, Partition, PendingDigest


def _instant(value: datetime | None) -> str | None:
    return value.isoformat(timespec="microseconds") if value is not None else None


async def capture(
    factory: async_sessionmaker[AsyncSession], account: UUID, person: UUID
) -> Partition:
    """Compare every receipt, including closed obligations and explicit absences."""
    return await _capture(factory, account, person, None)


@dataclass(frozen=True, slots=True)
class Notice:
    dependency: Dependency
    commitment: Commitment


async def census(
    factory: async_sessionmaker[AsyncSession], account: UUID, person: UUID
) -> tuple[Partition, tuple[Notice, ...]]:
    """Collect commitments and their partition from exactly the same database snapshot."""
    work: list[Notice] = []
    partition = await _capture(factory, account, person, work)
    return partition, tuple(work)


class _Digest:
    """One bounded, ordered reduction per owner, including owners with no receipts."""

    def __init__(self, account: UUID, person: UUID) -> None:
        self.digest = sha256(b"plan-move-receipt/v1\0" + account.bytes + person.bytes)
        self.partition = self.digest.hexdigest()
        self.pending = PendingDigest(self.partition)
        self.count = 0
        self.reader = 1
        self.size = 0

    def add(self, row: Receipt, work: list[Notice] | None) -> None:
        evidence = Delivery.from_row(row)
        required = 2 if row.occurrence_ref is None else 1
        self.reader = max(self.reader, required)
        if evidence.state == "PENDING":
            key = sha256(
                b"notice/v1\0" + bytes.fromhex(self.partition) + evidence.operation.encode()
            ).hexdigest()
            self.pending.add(key, evidence.binding, required)
            if work is not None:
                dep = Dependency(identity=key, minimum_reader=required)
                item = Commitment(
                    identity=key,
                    binding=evidence.binding,
                    receipt_partition=self.partition,
                    family="active",
                    phase="follow_up",
                )
                self.size += len(dep.model_dump_json()) + len(item.model_dump_json())
                if self.size > LIMITS.size:
                    raise ValueError("receipt inventory exceeds the document bound")
                work.append(Notice(dep, item))
        self.digest.update(
            dumps(
                (
                    evidence.binding,
                    evidence.state,
                    evidence.card.hex if evidence.card else None,
                    _instant(evidence.published),
                    _instant(evidence.opened),
                ),
                separators=(",", ":"),
            ).encode()
        )
        self.digest.update(b"\n")
        self.count += 1

    def finish(self) -> Partition:
        return Partition(
            partition=self.partition,
            pending_digest=self.pending.value(),
            manifest=self.digest.hexdigest(),
            count=self.count,
            minimum_reader=self.reader,
        )


type Subjects = frozenset[tuple[UUID, UUID]]


async def _snapshot(
    factory: async_sessionmaker[AsyncSession], subjects: Subjects, work: list[Notice] | None = None
) -> tuple[str, frozenset[Partition]]:
    """One snapshot and one ordered stream, independent of the number of owners."""
    if not subjects or (work is not None and len(subjects) != 1):
        raise ValueError("invalid scope")
    parts = {pair: _Digest(*pair) for pair in subjects}
    async with factory.begin() as db:
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        ctx = AccountApplicationContextRow
        bindings = await db.execute(
            select(ctx.account_ref, ctx.self_person_ref, text("current_database()")).where(
                tuple_(ctx.account_ref, ctx.self_person_ref).in_(subjects)
            )
        )
        actual = {(account, person): name for account, person, name in bindings}
        if actual.keys() != subjects:
            raise ValueError("unbound receipt partition")
        name = next(iter(actual.values()))
        query = (
            select(Receipt)
            .where(tuple_(Receipt.account_ref, Receipt.self_person_ref).in_(subjects))
            .order_by(
                Receipt.account_ref, Receipt.self_person_ref, Receipt.operation_id.collate("C")
            )
            .execution_options(yield_per=256)
        )
        stream = await db.stream_scalars(query)
        try:
            async for row in stream:
                parts[row.account_ref, row.self_person_ref].add(row, work)
        finally:
            await stream.close()
    return name, frozenset(part.finish() for part in parts.values())


async def _capture(
    factory: async_sessionmaker[AsyncSession],
    account: UUID,
    person: UUID,
    work: list[Notice] | None,
) -> Partition:
    _, (partition,) = await _snapshot(factory, frozenset({(account, person)}), work)
    return partition


async def review_copies(
    source: async_sessionmaker[AsyncSession],
    destination: async_sessionmaker[AsyncSession],
    *,
    subjects: Subjects,
    retained_identity: str,
    inventory: bytes,
    evidence: bytes,
) -> transition.Review:
    """Local rehearsal on distinct named databases at an externally fenced frontier.

    Scope comes from the operator, never from untrusted JSON. Database names
    must differ in this rehearsal even if the connections use different hosts.
    No name, credential or subject identifier is returned to the caller.
    """
    if (
        source is destination
        or not isinstance(subjects, frozenset)
        or not subjects
        or not isinstance(retained_identity, str)
    ):
        return transition.HOLD
    now = int(time.time())
    try:
        original = transition.read_inventory(inventory, retained_identity)
    except ValueError:
        return transition.HOLD
    if len(subjects) != len(original.partitions) or any(
        not isinstance(pair, tuple)
        or len(pair) != 2
        or not all(isinstance(value, UUID) for value in pair)
        for pair in subjects
    ):
        return transition.HOLD
    decision = transition.review_inventory(original, evidence, now=now, cutover=True, receipts=True)
    if decision == transition.HOLD:
        return decision
    expected = frozenset(original.partitions)
    try:
        name, observed = await _snapshot(source, subjects)
        if observed != expected:
            return transition.HOLD
        other, copied = await _snapshot(destination, subjects)
    except ValueError, SQLAlchemyError, OSError:
        return transition.HOLD
    if name == other or copied != expected or not now <= int(time.time()) < original.cut.expires_at:
        return transition.HOLD
    return decision
