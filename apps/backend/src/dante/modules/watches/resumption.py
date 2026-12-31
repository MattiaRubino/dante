"""Re-admit one private watch worker against a separately verified protection head.

The host owns serialization of independent revocations, prevention of head
rollback and exclusion of previous primaries. Its local snapshot must fail
closed on a lost subscription. This reader cannot open a restored epoch.
"""

from collections.abc import AsyncIterator, Callable, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.intelligence.application.capacity import drain_minutes
from dante.modules.intelligence.application.exposure import count
from dante.modules.intelligence.application.pressure import Backlog
from dante.modules.intelligence.application.sizing import Resource
from dante.platform.recovery.reopening import Opening, Phase, Target

from .authority import Fence, Owner, Policy, Profile, WorkError, authorized, guard, lock_owner
from .capacity import Boundary
from .queue import PublicationBus
from .recovery import Continuity
from .runtime import WatchRuntime
from .worker import Worker


def _instant(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise WorkError("invalid_recovery_clock")
    return value.astimezone(UTC)


@dataclass(frozen=True, slots=True, repr=False)
class Protection:
    """Verified private-watch cut. Pending means prepared without owner closure.

    The two retention horizons cover all recoverable copies of this scope,
    including copies outside the current database. Both ends are exclusive.
    """

    continuity: Continuity
    stream: UUID
    sequence: int
    segment: UUID
    pending: frozenset[UUID]
    recoverable_until: datetime
    protected_until: datetime
    opening: Opening
    version: int = 1

    def __post_init__(self) -> None:
        if (
            type(self.version) is not int
            or self.version != 1
            or type(self.sequence) is not int
            or self.sequence < 1
            or not isinstance(self.opening, Opening)
            or not isinstance(self.stream, UUID)
            or not isinstance(self.segment, UUID)
            or not isinstance(self.pending, frozenset)
            or not all(isinstance(item, UUID) for item in self.pending)
        ):
            raise WorkError("invalid_protection_head")
        for key in ("recoverable_until", "protected_until"):
            object.__setattr__(self, key, _instant(getattr(self, key)))

    def verify(self, at: datetime) -> None:
        basis = self.continuity
        grant = basis.grant
        if basis.primary_exclusive is not True:
            raise WorkError("primary_not_exclusive")
        if basis.restored is not False or basis.commits_complete is not True:
            raise WorkError("history_gap")
        if self.pending:
            raise WorkError("withdrawal_pending")
        if self.protected_until < self.recoverable_until or at >= self.protected_until:
            raise WorkError("insufficient_retention")
        if basis.current(grant.owner, grant.epoch) != grant or at >= grant.valid_until:
            raise WorkError("unproven_history")


@dataclass(frozen=True, slots=True)
class Sample:
    """Local, atomic host sample. A gap or a missing measurement denies use."""

    head: Protection
    at: datetime
    drift: timedelta | None


def check_clocks(database_at: datetime, host_at: datetime, margin: timedelta) -> datetime:
    """Compare actual instants, independently of the drift reported by the host."""
    at = _instant(database_at)
    if not isinstance(margin, timedelta) or abs(at - _instant(host_at)) > margin:
        raise WorkError("invalid_recovery_clock")
    return at


@dataclass(slots=True)
class _Guarded:
    host: Policy
    execution_boundary: Boundary
    approved: Protection
    read: Callable[[], Sample | None]
    margin: timedelta
    _last: datetime = field(init=False, default=datetime.min.replace(tzinfo=UTC))
    _last_database: datetime | None = field(init=False, default=None)
    _closed: bool = field(init=False, default=False)

    def _operational(self, at: datetime) -> None:
        grant = self.approved.continuity.grant
        boundary = self.execution_boundary
        target = Target(
            self.approved.segment,
            grant.owner.account,
            grant.owner.person,
            grant.history,
            grant.epoch,
            grant.generation,
            boundary.scope,
            boundary.revision,
        )
        if not self.approved.opening.permits(target, self.approved.stream, at, Phase.OPERATIONAL):
            raise WorkError("opening_incomplete")

    def verify(self) -> datetime:
        if self._closed:
            raise WorkError("review_required")
        grant = self.approved.continuity.grant
        try:
            if self.host.current(grant.owner, grant.epoch) != grant:
                raise WorkError("unproven_history")
            sample = self.read()
            if not isinstance(sample, Sample) or not isinstance(sample.head, Protection):
                raise WorkError("protection_unavailable")
            at = _instant(sample.at)
            sample.head.verify(at)
            if sample.head != self.approved:
                raise WorkError("protection_changed")
            if (
                at < self._last
                or not isinstance(sample.drift, timedelta)
                or abs(sample.drift) > self.margin
            ):
                raise WorkError("invalid_recovery_clock")
            self._operational(at)
            self._last = at
            return at
        except (ConnectionError, TimeoutError) as exc:
            self._closed = True
            raise WorkError("protection_unavailable") from exc
        except WorkError:
            self._closed = True
            raise

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        grant = self.approved.continuity.grant
        if (owner, epoch) != (grant.owner, grant.epoch):
            return None
        try:
            self.verify()
        except WorkError:
            return None
        return grant

    def current_at(self, owner: Owner, epoch: int, database_at: datetime) -> Fence | None:
        grant = self.current(owner, epoch)
        if grant is None:
            return None
        # The synchronous call above obtained exactly one fresh host sample.
        # Neither clock may move backwards, even inside the allowed skew.
        try:
            at = check_clocks(database_at, self._last, self.margin)
            if self._last_database is not None and at < self._last_database:
                raise WorkError("invalid_recovery_clock")
            if at > self._last:
                self.approved.verify(at)
            self._operational(at)
            self._last_database = at
        except WorkError:
            self._closed = True
            raise
        return grant

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        if self.current(fence.owner, fence.epoch) != fence:
            raise WorkError("unproven_history")
        return self.host.profile(fence, watch)


@dataclass(frozen=True, slots=True)
class Restart:
    """Historical readiness sample for this capability only. Never a dispatch grant."""

    worker: Worker
    database_ready: datetime
    worker_ready: datetime
    due: int
    expired: int
    retained: int
    too_late: int = 0
    oldest_wait: timedelta | None = None
    minimum_slack: timedelta | None = None
    service_us: int | None = None

    @asynccontextmanager
    async def running(
        self, *, publications: PublicationBus | None = None
    ) -> AsyncIterator[WatchRuntime]:
        """Run the same guarded scope in Home. Reread persisted state on each service start."""
        policy = self.worker.authority
        if not isinstance(policy, _Guarded):
            raise WorkError("unproven_history")
        policy.verify()
        runtime = WatchRuntime(
            policy,
            (self.worker.fence,),
            publications=publications,
            execution_boundary=policy.execution_boundary,
        )
        async with runtime.running(self.worker.factory):
            policy.verify()
            yield runtime

    def backlog(self, per_check_us: Mapping[Resource, int] | None = None) -> Backlog:
        """Only operator-supplied bounds can translate a check to resource time."""
        service: tuple[tuple[Resource, int], ...] | None = None
        if not self.due:
            service = ()
        elif per_check_us:
            service = tuple(
                sorted((key, count(value) * self.due) for key, value in per_check_us.items())
            )
        return Backlog(
            self.due,
            self.oldest_wait,
            self.minimum_slack,
            self.expired,
            self.retained,
            self.too_late,
            service,
        )

    def drain(self, *, ordinary_per_minute: int, arrivals_per_minute: int) -> int | None:
        """Homogeneous checks only, after reserving control and recovery resources."""
        estimate = drain_minutes(self.due, ordinary_per_minute, arrivals_per_minute)
        # No finite completion bound for the whole queue without containment.
        return None if self.retained or self.too_late else estimate


# One next actionable check per active mandate, not all its future grid points.
# A held physical permit survives lease expiry. Readiness is an estimate only.
_BACKLOG = text("""
    SELECT count(*) FILTER (WHERE w.deadline <= :at),
           count(*) FILTER (WHERE first_check.check_ref IS NOT NULL AND slot.attempt IS NULL
                            AND least(w.deadline, :authority_end) > :earliest_finish),
           count(*) FILTER (WHERE slot.attempt IS NOT NULL),
           count(*) FILTER (WHERE first_check.check_ref IS NOT NULL AND slot.attempt IS NULL
                            AND least(w.deadline, :authority_end) <= :earliest_finish),
           min(first_check.due_at) FILTER (WHERE slot.attempt IS NULL),
           min(least(w.deadline, :authority_end))
               FILTER (WHERE first_check.check_ref IS NOT NULL AND slot.attempt IS NULL)
    FROM dante.private_watch w
    LEFT JOIN LATERAL (
        SELECT c.check_ref,c.due_at,c.state,c.lease_until
        FROM dante.watch_check c
        WHERE (c.account_ref,c.self_person_ref,c.watch_ref,c.revision) =
              (w.account_ref,w.self_person_ref,w.watch_ref,w.revision)
          AND c.state IN ('DUE','HELD')
        ORDER BY c.slot LIMIT 1
    ) first_check ON w.deadline > :at AND first_check.due_at <= :at
                     AND (first_check.state='DUE' OR first_check.lease_until <= :at)
    LEFT JOIN dante.execution_slot slot
        ON slot.scope=:scope AND slot.attempt=first_check.check_ref
    WHERE w.account_ref=:account AND w.self_person_ref=:person
      AND w.epoch=:epoch AND w.state='ACTIVE'
      AND (w.execution_scope IS NULL OR w.execution_scope=:scope)
""")


async def resume(
    factory: async_sessionmaker[AsyncSession],
    host: Policy,
    boundary: Boundary,
    approved: Protection,
    read: Callable[[], Sample | None],
    *,
    database_ready: datetime,
    margin: timedelta,
) -> Restart:
    """Require the same independent head at selection, after SQL and during work."""
    ready = _instant(database_ready)
    if not isinstance(margin, timedelta) or margin < timedelta():
        raise WorkError("invalid_recovery_clock")
    approved.verify(ready)
    policy = _Guarded(host, boundary, approved, read, margin)
    grant = approved.continuity.grant
    if policy.verify() < ready:
        raise WorkError("invalid_recovery_clock")
    worker = await Worker.start(factory, policy, grant)
    async with factory.begin() as db:
        epoch = await guard(db, grant)
        await lock_owner(db, grant.owner)
        at = await authorized(db, policy, grant, epoch)
        limit = min(grant.valid_until, epoch.ends_at)
        # Clamp before adding even an unserviceably large configured budget.
        earliest = at + min(boundary.timing.required, limit - at)
        expired, due, retained, too_late, oldest, closest = (
            await db.execute(
                _BACKLOG,
                {
                    "account": grant.owner.account,
                    "person": grant.owner.person,
                    "epoch": grant.epoch,
                    "scope": boundary.scope,
                    "authority_end": limit,
                    "earliest_finish": earliest,
                    "at": at,
                },
            )
        ).one()
        await authorized(db, policy, grant, epoch)
    # Measure at the same database instant as eligibility. Age and slack
    # include late work, never a run still physically occupied. Service
    # excludes the safety margin and counts only feasible native checks.
    timing = boundary.timing
    service_us = (timing.work + timing.closing) // timedelta.resolution
    return Restart(
        worker,
        ready,
        policy.verify(),
        due,
        expired,
        retained,
        too_late,
        oldest_wait=None if oldest is None else at - oldest,
        minimum_slack=None if closest is None else closest - at - timing.required,
        service_us=due * service_us if service_us or not due else None,
    )
