"""Run checks only for independently attested owners supplied by the host."""

import asyncio
import logging
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, nullcontext
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from .authority import Fence, Owner, WorkError, current_at
from .availability import Calendar, Policy, Profile
from .capacity import Boundary
from .deferred import Lane
from .queue import PublicationBus
from .rotation import POLL
from .suggestions import Suggestions
from .worker import Worker


@dataclass(slots=True)
class _Refresh:
    """One reader and at most one waiting wave per equivalent snapshot."""

    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    waiting: asyncio.Future[bool] | None = None
    users: int = 0


_LEASE = timedelta(seconds=45)


@dataclass(frozen=True, slots=True)
class ReaderLimits:
    in_flight: int
    waiting: int
    timeout: timedelta

    def __post_init__(self) -> None:
        if (
            type(self.in_flight) is not int
            or self.in_flight < 1
            or type(self.waiting) is not int
            or self.waiting < 0
            or self.timeout <= timedelta()
        ):
            raise WorkError("invalid_reader_limits")


@dataclass(slots=True)
class _Batch:
    slots: asyncio.Semaphore | None
    lease: timedelta
    admitted: asyncio.Event = field(default_factory=asyncio.Event)

    @asynccontextmanager
    async def turn(self, until: float) -> AsyncIterator[None]:
        if self.slots is None:
            yield
            return
        async with asyncio.timeout_at(until):
            await self.slots.acquire()
        try:
            yield
        finally:
            self.slots.release()


@dataclass(slots=True)
class _Probes:
    """One bounded sequence per reader, reset only after a healthy work cycle."""

    until: float | None = None
    attempts: int = 0

    def next_delay(self, now: float) -> float | None:
        if self.attempts >= 3:
            return None
        if self.until is None:
            self.until = now + _LEASE.total_seconds()
        base = POLL.total_seconds()
        delay = base * ((1 << self.attempts) + secrets.randbelow(1000) / 2000)
        if now + delay >= self.until:
            return None
        self.attempts += 1
        return delay


def _transient(error: Exception) -> bool:
    if isinstance(error, DBAPIError):
        code = getattr(error.orig, "sqlstate", None)
        return error.connection_invalidated or (
            isinstance(code, str) and (code.startswith("08") or code in {"40001", "40P01", "57P03"})
        )
    return isinstance(error, (TimeoutError, PoolTimeout, ConnectionError))


async def _pause(stopping: asyncio.Event, delay: float = POLL.total_seconds()) -> None:
    try:
        async with asyncio.timeout(delay):
            await stopping.wait()
    except TimeoutError:
        pass


@dataclass(slots=True)
class WatchRuntime:
    """A missing or stopped worker cannot make a promise. Owner controls survive."""

    policy: Policy
    grants: tuple[Fence, ...]
    suggestions: Suggestions | None = None
    interests: Suggestions | None = None
    publications: PublicationBus | None = None
    execution_boundary: Boundary | None = None
    refresh_lane: Lane | None = None
    _stop: asyncio.Event | None = field(default=None, init=False, repr=False, compare=False)
    _ready: set[Fence] = field(default_factory=set, init=False)

    _refresh: dict[tuple[async_sessionmaker[AsyncSession], Fence, UUID], _Refresh] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    async def source_changed(
        self, factory: async_sessionmaker[AsyncSession], fence: Fence, source: UUID
    ) -> None:
        """Refresh current snapshots only. Ordered transitions go through progress.observe."""
        if (
            (self._stop and self._stop.is_set())
            or fence not in self._ready
            or (self.suggestions is None and self.interests is None)
        ):
            return
        lifetime = self._stop
        key = factory, fence, source
        group = self._refresh.get(key)
        if group is None:
            group = self._refresh[key] = _Refresh()
        group.users += 1
        try:
            while group.waiting is not None:
                # A cancelled follower cannot cancel the owner's read. If a
                # leader is cancelled a remaining caller takes responsibility.
                if await asyncio.shield(group.waiting):
                    return
            result = group.waiting = asyncio.get_running_loop().create_future()
            try:
                turn = (
                    self.refresh_lane.turn(fence.owner.account)
                    if self.refresh_lane
                    else nullcontext()
                )
                async with group.lock, turn:
                    await asyncio.sleep(0)
                    # Only signals already received can use the upcoming read.
                    # Later invalidations join a new wave, serialized by lock.
                    group.waiting = None
                    for service in (self.suggestions, self.interests):
                        if lifetime is not self._stop or (lifetime and lifetime.is_set()):
                            break
                        if service is not None and fence in self._ready:
                            await service.review(factory, self, fence, source)
                result.set_result(True)
            except asyncio.CancelledError:
                result.set_result(False)
                raise
            except Exception as exc:
                result.set_exception(exc)
                result.exception()  # The leader also observes a failure with no followers.
                raise
            finally:
                if group.waiting is result:
                    group.waiting = None
        finally:
            group.users -= 1
            if not group.users:
                del self._refresh[key]

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.policy.current(owner, epoch)

    def current_at(self, owner: Owner, epoch: int, database_at: datetime) -> Fence | None:
        return current_at(self.policy, owner, epoch, database_at)

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        original = self.policy.profile(fence, watch)
        if fence not in self._ready or original.cadence_minutes != 15:
            return replace(original, admit=False, check=False)
        if self._stop and self._stop.is_set():
            return replace(original, admit=False)
        return original

    async def _run(
        self,
        factory: async_sessionmaker[AsyncSession],
        fence: Fence,
        started: asyncio.Event,
        stopping: asyncio.Event,
        batch: _Batch,
    ) -> None:
        verifier = Calendar(factory, self)
        boundary = self.execution_boundary
        clock = asyncio.get_running_loop().time
        probes = _Probes()
        while not stopping.is_set() and self.current(fence.owner, fence.epoch) == fence:
            try:
                if self.execution_boundary != boundary:
                    raise WorkError("unknown_capacity_policy")
                # The only half-open probe is preflight. It cannot consume a
                # check or replay an observation whose outcome is unknown.
                if probes.until is not None and clock() >= probes.until:
                    return
                cutoff = clock() + batch.lease.total_seconds()
                if probes.until is not None:
                    cutoff = min(cutoff, probes.until)
                async with asyncio.timeout_at(cutoff), batch.turn(cutoff):
                    worker = await Worker.start(factory, self, fence)
                if stopping.is_set() or (probes.until is not None and clock() >= probes.until):
                    return
                if (
                    self.execution_boundary
                    and self.execution_boundary.timing.required >= batch.lease
                ):
                    raise WorkError("incompatible_capacity")
                self._ready.add(fence)
                started.set()
                await batch.admitted.wait()
                while not stopping.is_set() and self.current(fence.owner, fence.epoch) == fence:
                    try:
                        cutoff = clock() + batch.lease.total_seconds()
                        async with batch.turn(cutoff):
                            if stopping.is_set():
                                return
                            remaining = cutoff - clock()
                            if remaining <= 0:
                                raise TimeoutError
                            lease = (
                                timedelta(seconds=remaining)
                                if batch.slots is not None
                                else batch.lease
                            )
                            result = await worker.run_once(
                                lease, verifier, bus=self.publications, stopping=stopping
                            )
                    except WorkError as exc:
                        if str(exc) not in {"lost_claim", "expired_claim", "unavailable"}:
                            raise
                        result = None
                    else:
                        if probes.attempts:
                            probes = _Probes()
                    if result is None:
                        await _pause(stopping)
            except (WorkError, SQLAlchemyError, TimeoutError, ConnectionError) as error:
                logging.getLogger(__name__).warning("watch.worker.suspended")
                delay = probes.next_delay(clock()) if _transient(error) else None
            finally:
                self._ready.discard(fence)
                started.set()
            if delay is None:
                return
            await _pause(stopping, delay)

    @asynccontextmanager
    async def running(
        self,
        factory: async_sessionmaker[AsyncSession],
        *,
        drain: timedelta = _LEASE,
        limits: ReaderLimits | None = None,
    ) -> AsyncIterator[None]:
        if drain <= timedelta():
            raise WorkError("invalid_drain")
        if self._stop is not None:
            raise WorkError("already_running")
        active = [f for f in dict.fromkeys(self.grants) if self.current(f.owner, f.epoch) == f]
        if limits and len(active) > limits.in_flight + limits.waiting:
            raise WorkError("reader_queue_full")
        batch = _Batch(
            asyncio.Semaphore(limits.in_flight) if limits else None,
            min(_LEASE, limits.timeout) if limits else _LEASE,
        )
        self._stop = stopping = asyncio.Event()
        tasks = []
        starts = []
        try:
            for fence in active:
                started = asyncio.Event()
                task = asyncio.create_task(self._run(factory, fence, started, stopping, batch))
                tasks.append(task)

                def notify(_: asyncio.Task[None], event: asyncio.Event = started) -> None:
                    event.set()

                task.add_done_callback(notify)
                if limits is None:
                    batch.admitted.set()
                    await started.wait()
                else:
                    starts.append(started)
            if starts:
                # A fast reader cannot occupy a local slot while its peers
                # are still verifying receipts. No DB lock crosses this barrier.
                await asyncio.gather(*(event.wait() for event in starts))
                batch.admitted.set()
            yield
        finally:
            # Disable admission immediately. Checks already running may finish
            # within the original lease. An interrupted read retains its slot.
            stopping.set()
            batch.admitted.set()
            try:
                if tasks:
                    await asyncio.wait(tasks, timeout=min(_LEASE, drain).total_seconds())
            finally:
                for task in tasks:
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                self._ready.clear()
                self._stop = None
            if self.suggestions is not None:
                self.suggestions.clear()
            if self.interests is not None:
                self.interests.clear()
