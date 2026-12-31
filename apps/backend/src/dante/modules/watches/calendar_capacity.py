"""Calendar of native checks sharing one pool. Only confirmation serializes."""

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.future_capacity import Calendar, Grid
from dante.platform.database.mappings.capacity import ExecutionPoolRow as Pool
from dante.platform.database.mappings.watches import PrivateWatchRow as Watch

from . import authority, capacity
from .authority import WorkError


async def snapshot(
    db: AsyncSession,
    boundary: capacity.Boundary,
    owner: UUID,
    at: datetime,
    *,
    adopting: Watch | None = None,
) -> Calendar:
    pool: Pool | None
    if adopting is not None:
        pool = await capacity.lock_pool(db, boundary)
        # Fence an earlier repeatable-read snapshot even though the capacity
        # policy is unchanged. The transaction also owns the watch mutation.
        pool.sequence += 1
        await db.flush()
        checked = await authority.now(db)
        if checked < at or checked >= adopting.deadline:
            raise WorkError("capacity")
        at = checked
    else:
        pool = await db.get(Pool, boundary.scope, populate_existing=True)
        if pool is None or pool.revision != boundary.revision:
            raise WorkError("unknown_capacity_policy")
    omit = (adopting.self_person_ref, adopting.watch_ref) if adopting is not None else None
    return await capacity.commitments(db, boundary, pool, owner, at, omit)


async def book(
    db: AsyncSession, boundary: capacity.Boundary | None, w: Watch, first: datetime, at: datetime
) -> None:
    if w.execution_scope is None:
        # A legacy admission has no future allocation to extend.
        if boundary and boundary.reserved_us:
            raise WorkError("capacity")
        return
    if not boundary or not capacity.matches(w, boundary):
        raise WorkError("capacity")
    calendar = await snapshot(db, boundary, w.account_ref, at, adopting=w)
    if not calendar.fits(
        Grid(first, w.deadline, timedelta(seconds=w.cadence_seconds), boundary.timing.required)
    ):
        raise WorkError("capacity")
