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
from dante.modules.intelligence.application.future_capacity import Calendar, Grid, Outage
from dante.modules.intelligence.application.pressure import Ramp
from dante.platform.database.mappings.capacity import ExecutionPoolRow as Pool
from dante.platform.database.mappings.capacity import ExecutionSlotRow as Slot
from dante.platform.database.mappings.watches import PrivateWatchRow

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
    maintenance: tuple[Outage, ...] = ()
    ramp: Ramp | None = None

    def ceiling(self, at: datetime, places: int) -> int:
        return places if self.ramp is None else min(places, self.ramp.ceiling(at))

    @property
    def reserved_us(self) -> int:
        return self.timing.required // timedelta.resolution

    def available_until(self, at: datetime, limit: datetime) -> datetime:
        for period in self.maintenance:
            if period.end > at:
                return min(limit, period.start)
        return limit

    def __post_init__(self) -> None:
        if self.ramp is not None and not isinstance(self.ramp, Ramp):
            raise ValueError("invalid_ramp")
        if not isinstance(self.maintenance, tuple) or any(
            not isinstance(p, Outage) for p in self.maintenance
        ):
            raise ValueError("invalid_maintenance")
        if self.maintenance and (not isinstance(self.timing, Timing) or not self.timing.required):
            raise ValueError("maintenance_requires_timing")
        object.__setattr__(self, "maintenance", tuple(sorted(self.maintenance)))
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


def matches(w: PrivateWatchRow, boundary: Boundary | None) -> bool:
    return w.execution_scope is None or (
        boundary is not None
        and (w.execution_scope, w.execution_revision, w.reserved_us)
        == (boundary.scope, boundary.revision, boundary.reserved_us)
    )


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
    if boundary is None:
        return True
    if boundary.ramp is not None and not boundary.ramp.ceiling(now):
        return False
    if not boundary.timing.required:
        return True
    first = first.astimezone(UTC)
    deadline = deadline.astimezone(UTC)
    if first >= deadline or boundary.timing.required > step:
        return False
    if boundary.maintenance:
        grid = Grid(first, deadline, step, boundary.timing.required)
        if any(grid.hits(period) for period in boundary.maintenance):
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


async def lock_pool(db: AsyncSession, boundary: Boundary) -> Pool:
    # Separate statement before reading occupancy so a contender sees the
    # winner's commit. Advancing sequence also fences older MVCC snapshots.
    pool = await db.get(
        Pool, boundary.scope, with_for_update={"key_share": True}, populate_existing=True
    )
    if pool is None or pool.revision != boundary.revision:
        raise WorkError("unknown_capacity_policy")
    return pool


async def commitments(
    db: AsyncSession,
    boundary: Boundary,
    pool: Pool,
    owner: UUID,
    at: datetime,
    omit: tuple[UUID, UUID] | None,
) -> Calendar:
    """One indexed snapshot. Omit only the exact mandate being renewed or served."""
    query = select(
        PrivateWatchRow.account_ref == owner,
        PrivateWatchRow.anchor_at,
        PrivateWatchRow.deadline,
        PrivateWatchRow.cadence_seconds,
        PrivateWatchRow.reserved_us,
        PrivateWatchRow.execution_revision,
    ).where(
        PrivateWatchRow.execution_scope == boundary.scope,
        PrivateWatchRow.state == "ACTIVE",
        PrivateWatchRow.deadline > at,
    )
    if omit is not None:
        query = query.where(
            ~(
                (PrivateWatchRow.account_ref == owner)
                & (PrivateWatchRow.self_person_ref == omit[0])
                & (PrivateWatchRow.watch_ref == omit[1])
            )
        )
    entries = []
    for own, anchor, end, cadence, width, revision in await db.execute(query):
        if (
            revision != boundary.revision
            or anchor > at
            or width is None
            or width != boundary.reserved_us
        ):
            raise WorkError("incompatible_capacity")
        step = timedelta(seconds=cadence)
        entries.append((Grid(anchor + step, end, step, timedelta(microseconds=width)), own))
    return Calendar(
        boundary.ceiling(
            at, min(pool.in_flight, pool.connections - pool.controls - pool.occupied_elsewhere)
        ),
        pool.per_owner,
        tuple(entries),
    )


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
    cadence: timedelta | None = None,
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
        pool = await lock_pool(db, boundary)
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
    ceiling = boundary.ceiling(now, limits.in_flight)
    if not demand.control and usage.ordinary >= ceiling:
        decision = Admission.BUSY
    service = None
    if watch is not None:
        if demand.control or demand.children or demand.memory or demand.tokens:
            raise WorkError("incompatible_capacity")
        places = min(
            ceiling - usage.ordinary,
            limits.connections - limits.occupied_elsewhere - limits.controls - usage.connections,
        )
        if decision == Admission.ACQUIRED and boundary.reserved_us:
            # Late work can see an idle connection just before another
            # commitment starts. It must fit the whole useful interval.
            calendar = await commitments(db, boundary, pool, demand.owner, now, watch)
            if calendar.commitments:
                span = boundary.timing.required
                if (
                    cadence is None
                    or span > cadence
                    or not calendar.fits(Grid(now, now + span, cadence, span))
                ):
                    return Admission.BUSY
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
    await lock_pool(db, permit.boundary)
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
