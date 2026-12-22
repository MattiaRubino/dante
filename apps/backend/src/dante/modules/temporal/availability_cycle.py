"""Source gate first. One reserved child, then one fenced policy commit."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from uuid import UUID
from weakref import WeakKeyDictionary

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.platform.database.mappings.availability import AvailabilityCycleRow as Cycle
from dante.platform.database.references import NativeRef

from .availability_guard import UnprotectedError, lock_roots
from .occurrence import OccurrenceApplication, OccurrenceCheckpoint, OccurrenceOwner

# Serialize only checkout, never the work. No parent holds a source gate
# while waiting for pool capacity. All downstream owners join the parent.
_pairs: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = WeakKeyDictionary()


@asynccontextmanager
async def reserve_pair(
    factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[tuple[AsyncSession, AsyncSession]]:
    async with factory() as gate, factory() as child, gate.begin():
        async with _pairs.setdefault(asyncio.get_running_loop(), asyncio.Lock()):
            await gate.connection()
            await child.begin()
            await child.connection()
        yield gate, child


@dataclass(frozen=True, slots=True)
class Step:
    operation: str
    starts: date
    ends: date
    zone: str


async def checkpoint(
    gate: AsyncSession,
    child: AsyncSession,
    app: OccurrenceApplication,
    actor: NativeRef,
    family: OccurrenceOwner,
    source: UUID,
    request: Step,
) -> tuple[OccurrenceCheckpoint, Cycle | None, bool]:
    await gate.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
        {"key": f"dante:recurrence-materialization:{source}"},
    )
    # Historical native upgrade fixtures predate the availability capability.
    # No strong reader can run there. A partially upgraded guard fails closed.
    protected = await child.scalar(
        text("SELECT to_regclass('dante.availability_guard') IS NOT NULL")
    )
    step = request
    pending = None
    if protected:
        (root,) = await lock_roots(child, actor)
        pending = await child.scalar(
            select(Cycle)
            .where(
                Cycle.self_person_ref == actor, Cycle.source_ref == source, Cycle.phase == "pending"
            )
            .with_for_update()
        )
        if pending:
            if (pending.epoch, pending.membership_rev, pending.last_step) != (
                root.epoch,
                root.membership,
                1,
            ):
                raise UnprotectedError
            step = Step(pending.operation_id, pending.starts, pending.ends, pending.zone)
    result = await app.checkpoint(
        session=child,
        owner=family,
        self_person_ref=actor,
        source_ref=source,
        operation_id=step.operation,
        start_date=step.starts,
        end_date_exclusive=step.ends,
        effective_zone_id=step.zone,
    )
    if not protected:
        await child.commit()
        return result, None, False
    if pending:
        if not result.replayed:
            raise UnprotectedError
        pending.generation += 1
    else:
        existing = await child.get(Cycle, (actor, step.operation))
        if existing:
            if not result.replayed or existing.source_ref != source or existing.phase != "closed":
                raise UnprotectedError
            await child.commit()
            return result, None, False
        pending = Cycle(
            self_person_ref=actor,
            source_ref=source,
            operation_id=step.operation,
            starts=step.starts,
            ends=step.ends,
            zone=step.zone,
            generation=1,
            phase="pending",
            last_step=1,
            epoch=root.epoch,
            membership_rev=root.membership,
        )
        child.add(pending)
    generation = pending.generation
    await child.commit()
    # Gate remains held. No guard was held by this parent during the child.
    cycle = await claim_step(gate, actor, source, step.operation, generation)
    return result, cycle, step != request


async def claim_step(
    db: AsyncSession, actor: UUID, source: UUID, operation: str, generation: int
) -> Cycle:
    (root,) = await lock_roots(db, actor)
    cycle = await db.get(Cycle, (actor, operation), with_for_update=True, populate_existing=True)
    if not cycle or (
        cycle.source_ref,
        cycle.generation,
        cycle.epoch,
        cycle.membership_rev,
        cycle.phase,
        cycle.last_step,
    ) != (source, generation, root.epoch, root.membership, "pending", 1):
        raise UnprotectedError
    return cycle
