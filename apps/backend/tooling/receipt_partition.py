"""Read-only partition evidence for a coordinated placement-receipt upgrade.

Run on the source and on the isolated destination at the same owner frontier.
The returned summary contains no raw identifiers. It does not attest the cut,
the operator or the ability of a previous binary to enforce current constraints.
"""

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from json import dumps
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.chat.move_recovery import Delivery
from dante.platform.database.mappings.application_context import AccountApplicationContextRow
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Receipt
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


async def _capture(
    factory: async_sessionmaker[AsyncSession],
    account: UUID,
    person: UUID,
    work: list[Notice] | None,
) -> Partition:
    identity = sha256(b"plan-move-receipt/v1\0" + account.bytes + person.bytes)
    partition = identity.hexdigest()
    pending = PendingDigest(partition)
    size = 0
    digest = identity.copy()
    count = 0
    reader = 1
    async with factory.begin() as db:
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        subject = await db.scalar(
            select(AccountApplicationContextRow.self_person_ref).where(
                AccountApplicationContextRow.account_ref == account
            )
        )
        if subject != person:
            raise ValueError("unbound receipt partition")
        query = (
            select(Receipt)
            .where(Receipt.account_ref == account, Receipt.self_person_ref == person)
            .order_by(Receipt.operation_id.collate("C"))
            .execution_options(yield_per=256)
        )
        stream = await db.stream_scalars(query)
        try:
            async for row in stream:
                # The recovery owner's binding includes the immutable placement,
                # subject, original request, civil zone and notice deadline.
                evidence = Delivery.from_row(row)
                required = 2 if row.occurrence_ref is None else 1
                reader = max(reader, required)
                if evidence.state == "PENDING":
                    # Stable across corrected values. The separate binding includes
                    # the original effect and due time, which must also match.
                    key = sha256(
                        b"notice/v1\0" + identity.digest() + evidence.operation.encode()
                    ).hexdigest()
                    pending.add(key, evidence.binding, required)
                    if work is not None:
                        dep = Dependency(identity=key, minimum_reader=required)
                        item = Commitment(
                            identity=key,
                            binding=evidence.binding,
                            receipt_partition=partition,
                            family="active",
                            phase="follow_up",
                        )
                        size += len(dep.model_dump_json()) + len(item.model_dump_json())
                        if size > LIMITS.size:
                            raise ValueError("receipt inventory exceeds the document bound")
                        work.append(Notice(dep, item))
                digest.update(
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
                digest.update(b"\n")
                count += 1
        finally:
            await stream.close()
    return Partition(
        partition=partition,
        pending_digest=pending.value(),
        manifest=digest.hexdigest(),
        count=count,
        minimum_reader=reader,
    )
