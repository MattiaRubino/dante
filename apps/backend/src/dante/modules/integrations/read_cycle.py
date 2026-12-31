"""Invocation-local, read-only tool cycle for the qualified calendar port.

The owner supplies the grants and the work revision. Only a single bounded
busy read per scope is exposed. There is no model-defined endpoint, retry,
effect or delegation. The caller releases only the authorized predicate.
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid7

from dante.modules.intelligence.contracts.connector import Busy, Profile, Scope
from dante.modules.watches.authority import WorkError

from .journal import Hub
from .synchronization import read_busy


@dataclass(frozen=True, slots=True)
class ReadCall:
    work: UUID
    revision: int
    invocation: UUID
    logical: UUID
    attempt: UUID
    protocol_id: UUID
    scope: Scope
    profile: Profile


def _profile(hub: Hub, at: datetime) -> Profile:
    return hub.resolve("busy", at, "observed_busy", "bounded_free_if_complete")


class BusyCycle:
    """One event loop, no awaits during reservation, charging or result association."""

    def __init__(
        self,
        work: UUID,
        revision: int,
        hubs: tuple[Hub, ...],
        at: datetime,
        max_calls: int,
        max_intervals: int,
        max_bytes: int,
    ) -> None:
        if not hubs or len(hubs) > max_calls:
            raise WorkError("coverage_budget")
        if len({h.scope for h in hubs}) != len(hubs) or len({h.grant.ref for h in hubs}) != len(
            hubs
        ):
            raise WorkError("invalid_read")
        self._hubs = hubs
        self._remaining = max_intervals
        self._octets = max_bytes
        invocation = uuid7()
        self.calls = tuple(
            ReadCall(
                work, revision, invocation, uuid7(), uuid7(), uuid7(), hub.scope, _profile(hub, at)
            )
            for hub in hubs
        )
        self._pending = {call.protocol_id: call for call in self.calls}
        self._answers: dict[UUID, Busy] = {}
        self._failed = False
        self._started = False

    def _charge(self, intervals: int, size: int) -> None:
        self._remaining -= intervals
        self._octets -= size
        if self._remaining < 0 or self._octets < 0:
            self._failed = True
            raise WorkError("coverage_budget")

    def accept(self, call: ReadCall, answer: Busy | None) -> None:
        if (
            self._failed
            or self._pending.pop(call.protocol_id, None) != call
            or (answer is not None and answer.scope != call.scope)
        ):
            self._failed = True
            raise WorkError("invalid_read")
        if answer is not None:
            self._answers[call.logical] = answer

    def results(self) -> tuple[Busy, ...]:
        if self._failed or self._pending:
            raise WorkError("invalid_read")
        return tuple(self._answers[c.logical] for c in self.calls if c.logical in self._answers)

    def verify(self, at: datetime) -> None:
        for hub, call in zip(self._hubs, self.calls, strict=True):
            if _profile(hub, at) != call.profile:
                raise WorkError("stale_source_profile")

    async def execute(
        self, check: Callable[[datetime], None], parallelism: int
    ) -> tuple[Busy, ...]:
        if (
            self._started
            or self._failed
            or len(self._pending) != len(self.calls)
            or type(parallelism) is not int
            or parallelism < 1
        ):
            raise WorkError("invalid_read")
        self._started = True
        # The offline port declares no dependencies between distinct connections.
        # Keep calls sharing a connection or adapter sequential.
        distinct = len({h.scope.link.connection for h in self._hubs}) == len(self.calls)
        independent = distinct and len({id(h.adapter) for h in self._hubs}) == len(self.calls)
        width = min(parallelism, len(self.calls)) if independent else 1
        queue = iter(zip(self._hubs, self.calls, strict=True))

        async def worker() -> None:
            for hub, call in queue:

                def live(at: datetime, source: Hub = hub, request: ReadCall = call) -> None:
                    if self._failed or _profile(source, at) != request.profile:
                        raise WorkError("stale_source_profile")
                    check(at)

                try:
                    answer = await read_busy(hub, check=live, charge=self._charge)
                except TimeoutError, ConnectionError:
                    self.accept(call, None)
                else:
                    self.accept(call, answer)

        if width == 1:
            await worker()
        else:
            workers = [asyncio.create_task(worker()) for _ in range(width)]
            try:
                await asyncio.gather(*workers)
            finally:
                for task in workers:
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*workers, return_exceptions=True)
        return self.results()
