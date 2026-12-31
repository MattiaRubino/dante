"""Short PostgreSQL reservations shared by admitted workers.

The caller owns the work lease, authority and transaction. A resource permit
alone never authorizes a dispatch, an effect or a charge.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol, runtime_checkable
from uuid import UUID, uuid7

from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.capacity import (
    Admission,
    Capacity,
    Demand,
    Schedule,
    Usage,
)
from dante.platform.database.mappings.capacity import ExecutionPoolRow as Pool
from dante.platform.database.mappings.capacity import ExecutionSlotRow as Slot

from . import authority, rotation
from .authority import WorkError


@dataclass(frozen=True, slots=True)
class Timing:
    """Qualified residual bounds for one native check, never delivery estimates."""

    work: timedelta = timedelta()
    closing: timedelta = timedelta()
    margin: timedelta = timedelta()

    def __post_init__(self) -> None:
        if any(
            not isinstance(value, timedelta) or value < timedelta()
            for value in (self.work, self.closing, self.margin)
        ):
            raise ValueError("invalid_timing")
        try:
            _ = self.required
        except OverflowError as exc:
            raise ValueError("invalid_timing") from exc

    @property
    def required(self) -> timedelta:
        return self.work + self.closing + self.margin

    def schedule(self, end: datetime) -> Schedule:
        return Schedule(end, self.work, self.closing, self.margin)


@dataclass(frozen=True, slots=True)
class Boundary:
    scope: UUID
    revision: int
    timing: Timing = Timing()

    def __post_init__(self) -> None:
        if not isinstance(self.timing, Timing):
            raise ValueError("invalid_timing")
        if type(self.revision) is not int or self.revision <= 0:
            raise ValueError("invalid_capacity_revision")


@runtime_checkable
class Coordinated(Protocol):
    @property
    def execution_boundary(self) -> Boundary | None: ...


def configured(host: authority.Authority) -> Boundary | None:
    return host.execution_boundary if isinstance(host, Coordinated) else None


def grid_fits(
    host: authority.Authority,
    fence: authority.Fence,
    *,
    first: datetime,
    step: timedelta,
    deadline: datetime,
    now: datetime,
) -> bool:
    """Can the last discrete check still finish under the declared bounds?

    Earlier positions have at least as much slack. A grid is half-open and
    cannot be shortened just to make the final observation fit.
    """
    boundary = configured(host)
    if boundary is None or not boundary.timing.required:
        return True
    first = first.astimezone(UTC)
    deadline = deadline.astimezone(UTC)
    if first >= deadline:
        return False
    last = first + ((deadline - first - timedelta.resolution) // step) * step
    limit = min(deadline, fence.valid_until.astimezone(UTC))
    return limit - max(now.astimezone(UTC), last) > boundary.timing.required


@dataclass(frozen=True, slots=True)
class Permit:
    boundary: Boundary
    attempt: UUID
    owner: UUID
    worker: UUID
    identity: UUID
    until: datetime


# Aggregate live physical occupancy only. No time predicate: expired workers
# still consume resources. The leading PK column restricts the scan to one pool.
_USAGE = text("""
    SELECT count(*) FILTER (WHERE control),
           count(*) FILTER (WHERE NOT control),
           count(*) FILTER (WHERE NOT control AND owner_ref = :owner),
           coalesce(sum(children::numeric + 1) FILTER (WHERE NOT control), 0),
           coalesce(sum(tokens), 0), coalesce(sum(memory), 0),
           bool_or(attempt = :attempt), bool_or(revision <> :revision)
    FROM dante.execution_slot WHERE scope = :scope
""")


async def _lock(db: AsyncSession, boundary: Boundary) -> Pool:
    # Separate statement before reading occupancy so a contender sees the
    # winner's commit. Advancing sequence also fences older MVCC snapshots.
    pool = await db.get(
        Pool, boundary.scope, with_for_update={"key_share": True}, populate_existing=True
    )
    if pool is None or pool.revision != boundary.revision:
        raise WorkError("unknown_capacity_policy")
    return pool


async def preflight(db: AsyncSession, boundary: Boundary) -> None:
    pool = await db.get(Pool, boundary.scope, populate_existing=True)
    if pool is None or pool.revision != boundary.revision:
        raise WorkError("unknown_capacity_policy")
    if (
        await db.scalar(
            select(Slot.permit)
            .where(Slot.scope == boundary.scope, Slot.revision != boundary.revision)
            .limit(1)
        )
        is not None
    ):
        raise WorkError("undrained_capacity")
    if pool.connections <= pool.controls + pool.occupied_elsewhere:
        raise WorkError("incompatible_capacity")


async def reserve(
    db: AsyncSession,
    boundary: Boundary,
    demand: Demand,
    worker: UUID,
    until: datetime,
    *,
    skip_locked: bool = False,
    watch: tuple[UUID, UUID] | None = None,
) -> Admission | Permit:
    """Reserve inside T2, after locking the work. Commit before computation."""
    if not db.in_transaction():
        raise WorkError("transaction_required")
    if until.utcoffset() is None or until > demand.schedule.deadline:
        raise WorkError("invalid_capacity_term")
    if skip_locked:
        # Never queue for capacity while holding the private work lock.
        pool = await db.get(
            Pool,
            boundary.scope,
            with_for_update={"key_share": True, "skip_locked": True},
            populate_existing=True,
        )
        if pool is None:
            await preflight(db, boundary)
            return Admission.BUSY
        if pool.revision != boundary.revision:
            raise WorkError("unknown_capacity_policy")
    else:
        pool = await _lock(db, boundary)
    limits = Capacity(
        pool.connections,
        pool.controls,
        pool.occupied_elsewhere,
        pool.in_flight,
        pool.per_owner,
        pool.sequence_tokens,
        pool.total_tokens,
        pool.memory,
    )
    row = (
        await db.execute(
            _USAGE,
            {
                "scope": pool.scope,
                "revision": pool.revision,
                "owner": demand.owner,
                "attempt": demand.attempt,
            },
        )
    ).one()
    if row[7]:
        raise WorkError("undrained_capacity")
    usage = Usage(*(int(value) for value in row[:6]))
    now = await authority.now(db)
    if now >= until:
        return Admission.EXPIRED
    decision = usage.decide(limits, demand, now, duplicate=bool(row[6]))
    if decision not in (Admission.ACQUIRED, Admission.BUSY):
        return decision
    service = None
    if watch is not None:
        if demand.control or demand.children or demand.memory or demand.tokens:
            raise WorkError("incompatible_capacity")
        places = min(
            limits.in_flight - usage.ordinary,
            limits.connections - limits.occupied_elsewhere - limits.controls - usage.connections,
        )
        if not await rotation.take(
            db, pool, demand, now, until, watch, places if decision == Admission.ACQUIRED else 0
        ):
            return Admission.BUSY
        service = (demand.schedule.work + demand.schedule.closing) // timedelta.resolution
    elif decision != Admission.ACQUIRED:
        return decision
    else:
        pool.sequence += 1
    permit = Permit(boundary, demand.attempt, demand.owner, worker, uuid7(), until)
    db.add(
        Slot(
            scope=pool.scope,
            attempt=demand.attempt,
            permit=permit.identity,
            owner_ref=demand.owner,
            worker_ref=worker,
            revision=pool.revision,
            control=demand.control,
            children=demand.children,
            tokens=demand.tokens,
            memory=demand.memory,
            started_at=now,
            watch_service_us=service,
            valid_until=until,
        )
    )
    await db.flush()
    return permit


def _match(p: Permit) -> dict[str, object]:
    return {
        "scope": p.boundary.scope,
        "revision": p.boundary.revision,
        "attempt": p.attempt,
        "permit": p.identity,
        "owner_ref": p.owner,
        "worker_ref": p.worker,
        "valid_until": p.until,
    }


async def current(db: AsyncSession, permit: Permit) -> bool:
    """Fence T3 under the same pool lock as physical release."""
    await _lock(db, permit.boundary)
    present = await db.scalar(select(Slot.permit).filter_by(**_match(permit)))
    return present is not None and await authority.now(db) < permit.until


async def release(db: AsyncSession, permit: Permit, *, confirmed: bool) -> bool:
    """Trusted runtime completion/containment, even after expiry or revocation."""
    if confirmed is not True:
        return False
    # A previous revision may still be draining. Never release a successor.
    pool = await db.get(
        Pool, permit.boundary.scope, with_for_update={"key_share": True}, populate_existing=True
    )
    if pool is None:
        return False
    removed = (
        await db.execute(
            delete(Slot)
            .filter_by(**_match(permit))
            .returning(Slot.started_at, Slot.watch_service_us)
        )
    ).one_or_none()
    if removed is None:
        return False
    if removed.watch_service_us:
        await rotation.settle(
            db,
            pool.scope,
            permit.owner,
            permit.boundary.revision,
            removed.started_at,
            await authority.now(db),
            removed.watch_service_us,
        )
    # Invalidate pre-release snapshots even if no replacement has been admitted.
    pool.sequence += 1
    await db.flush()
    return True
