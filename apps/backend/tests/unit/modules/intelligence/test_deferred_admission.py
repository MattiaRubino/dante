"""Only optional snapshots use the discretionary queue."""

import asyncio
from datetime import timedelta
from uuid import UUID, uuid7

import pytest

from dante.modules.watches.authority import WorkError
from dante.modules.watches.deferred import Lane, Limits


@pytest.mark.asyncio
@pytest.mark.parametrize("promote", [False, True])
async def test_oldest_can_be_promoted_only_inside_the_discretionary_lane(promote: bool) -> None:
    first, other = uuid7(), uuid7()
    lane = Lane(Limits(1, 1, 2, timedelta(seconds=0 if promote else 5), timedelta(seconds=10)))
    order: list[UUID] = []

    async def read(owner: UUID) -> None:
        async with lane.turn(owner):
            order.append(owner)

    async with lane.turn(first):
        older = asyncio.create_task(read(first))
        await asyncio.sleep(0)
        newer = asyncio.create_task(read(other))
        await asyncio.sleep(0)
        with pytest.raises(WorkError, match="deferred_full"):
            await read(other)
    await asyncio.gather(older, newer)
    assert order == ([first, other] if promote else [other, first])


@pytest.mark.asyncio
async def test_cancellation_and_timeout_return_capacity_without_hiding_a_spare_slot() -> None:
    lane = Lane(Limits(2, 1, 1, timedelta(), timedelta(milliseconds=120)))
    a, b = uuid7(), uuid7()

    async def work() -> None:
        async with lane.turn(a):
            pytest.fail("the first owner is at its limit")

    async with lane.turn(a):
        queued = asyncio.create_task(work())
        await asyncio.sleep(0)
        async with lane.turn(b):
            queued.cancel()
            with pytest.raises(asyncio.CancelledError):
                await queued
        with pytest.raises(WorkError, match="deferred_timeout"):
            await work()
    async with lane.turn(a), lane.turn(b):
        pass


def test_probe_time_includes_waiting_and_preflight_and_never_renews_a_grant() -> None:
    from sqlalchemy.exc import DBAPIError
    from sqlalchemy.exc import TimeoutError as PoolTimeout

    from dante.modules.watches.runtime import _Probes, _transient

    sequence = _Probes()
    assert sequence.next_delay(20) is not None
    assert sequence.next_delay(55) is None
    assert sequence.until == 65
    assert _transient(PoolTimeout())
    assert _transient(ConnectionResetError())
    assert not _transient(DBAPIError(None, None, ValueError()))
    assert not _transient(WorkError("unproven_history"))
