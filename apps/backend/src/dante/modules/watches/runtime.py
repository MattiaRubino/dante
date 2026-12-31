"""Run checks only for independently attested owners supplied by the host."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from .authority import Fence, Owner, WorkError, current_at
from .availability import Calendar, Policy, Profile
from .capacity import Boundary
from .queue import PublicationBus
from .suggestions import Suggestions
from .worker import Worker


@dataclass(slots=True)
class _Refresh:
    """One reader and at most one waiting wave per equivalent snapshot."""

    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    waiting: asyncio.Future[bool] | None = None
    users: int = 0


@dataclass(slots=True)
class WatchRuntime:
    """A missing or stopped worker cannot make a promise. Owner controls survive."""

    policy: Policy
    grants: tuple[Fence, ...]
    suggestions: Suggestions | None = None
    interests: Suggestions | None = None
    publications: PublicationBus | None = None
    execution_boundary: Boundary | None = None
    _ready: set[Fence] = field(default_factory=set, init=False)

    _refresh: dict[tuple[async_sessionmaker[AsyncSession], Fence, UUID], _Refresh] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    async def source_changed(
        self, factory: async_sessionmaker[AsyncSession], fence: Fence, source: UUID
    ) -> None:
        """Refresh current snapshots only. Ordered transitions go through progress.observe."""
        if fence not in self._ready or (self.suggestions is None and self.interests is None):
            return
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
                async with group.lock:
                    await asyncio.sleep(0)
                    # Only signals already received can use the upcoming read.
                    # Later invalidations join a new wave, serialized by lock.
                    group.waiting = None
                    for service in (self.suggestions, self.interests):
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
        return original

    async def _run(
        self, factory: async_sessionmaker[AsyncSession], fence: Fence, started: asyncio.Event
    ) -> None:
        verifier = Calendar(factory, self)
        while self.current(fence.owner, fence.epoch) == fence:
            try:
                worker = await Worker.start(factory, self, fence)
                self._ready.add(fence)
                started.set()
                while self.current(fence.owner, fence.epoch) == fence:
                    try:
                        result = await worker.run_once(
                            timedelta(seconds=45), verifier, bus=self.publications
                        )
                    except WorkError as exc:
                        if str(exc) not in {"lost_claim", "expired_claim", "unavailable"}:
                            raise
                        result = None
                    if result is None:
                        await asyncio.sleep(5)
            except WorkError, SQLAlchemyError:
                logging.getLogger(__name__).warning("watch.worker.suspended")
            finally:
                self._ready.discard(fence)
                started.set()
            await asyncio.sleep(5)

    @asynccontextmanager
    async def running(self, factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[None]:
        tasks = []
        try:
            for fence in set(self.grants):
                if self.current(fence.owner, fence.epoch) != fence:
                    continue
                started = asyncio.Event()
                task = asyncio.create_task(self._run(factory, fence, started))
                tasks.append(task)

                def notify(_: asyncio.Task[None], event: asyncio.Event = started) -> None:
                    event.set()

                task.add_done_callback(notify)
                await started.wait()
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self._ready.clear()
            if self.suggestions is not None:
                self.suggestions.clear()
            if self.interests is not None:
                self.interests.clear()
