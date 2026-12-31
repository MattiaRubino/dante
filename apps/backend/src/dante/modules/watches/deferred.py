"""Bounded local admission for coalescible reads only, in a dedicated lane."""

import asyncio
from collections import Counter
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from .authority import WorkError


@dataclass(frozen=True, slots=True)
class Limits:
    running: int
    per_owner: int
    waiting: int
    promote_after: timedelta
    timeout: timedelta

    def __post_init__(self) -> None:
        if (
            any(type(n) is not int or n < 1 for n in (self.running, self.per_owner, self.waiting))
            or self.per_owner > self.running
            or not timedelta() <= self.promote_after < self.timeout
        ):
            raise ValueError("invalid_deferred_limits")


@dataclass(slots=True, eq=False)
class _Request:
    owner: UUID
    entered: float
    ready: asyncio.Future[bool]
    active: bool = False


class Lane:
    """One event loop. No waiting inside PostgreSQL or reserved control slots."""

    def __init__(self, limits: Limits):
        self.limits = limits
        self._active: Counter[UUID] = Counter()
        self._pending: dict[_Request, None] = {}
        self._running = 0
        self._last: UUID | None = None

    def _wake(self, now: float) -> None:
        limit = self.limits
        while self._pending and self._running < limit.running:
            selected = None
            best = 3
            # FIFO within each tier. Promotion applies only to discretionary
            # work and cannot bypass the owner's concurrency limit.
            for request in self._pending:
                if request.ready.done() or self._active[request.owner] >= limit.per_owner:
                    continue
                age = now - request.entered
                if age >= limit.timeout.total_seconds():
                    request.ready.set_result(False)
                    continue
                rank = (
                    0
                    if age >= limit.promote_after.total_seconds()
                    else 1 + int(request.owner == self._last)
                )
                if rank < best:
                    selected, best = request, rank
                    if not rank:
                        break
            if selected is None:
                return
            del self._pending[selected]
            self._last = selected.owner
            self._running += 1
            self._active[selected.owner] += 1
            selected.active = True
            selected.ready.set_result(True)

    @asynccontextmanager
    async def turn(self, owner: UUID) -> AsyncIterator[None]:
        loop = asyncio.get_running_loop()
        start = loop.time()
        if len(self._pending) >= self.limits.waiting and (
            self._running >= self.limits.running or self._active[owner] >= self.limits.per_owner
        ):
            raise WorkError("deferred_full")
        request = _Request(owner, start, loop.create_future())
        self._pending[request] = None
        try:
            self._wake(start)
            end = start + self.limits.timeout.total_seconds()
            try:
                async with asyncio.timeout_at(end):
                    if not await request.ready or loop.time() >= end:
                        raise WorkError("deferred_timeout")
            except TimeoutError as exc:
                raise WorkError("deferred_timeout") from exc
            yield
        finally:
            self._pending.pop(request, None)
            if request.active:
                self._running -= 1
                self._active[owner] -= 1
                if not self._active[owner]:
                    del self._active[owner]
            self._wake(loop.time())
