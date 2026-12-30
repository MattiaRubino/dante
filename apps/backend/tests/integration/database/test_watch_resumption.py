"""Private worker recovery against real PostgreSQL and an independent test issuer."""

from dataclasses import dataclass, replace
from datetime import timedelta
from uuid import UUID, uuid7

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from tests.integration.database.watch_support import BASE, MIN, SPEC, Scenario
from tests.integration.database.watch_support import scene as scene

from dante.modules.intelligence.application.capacity import Admission, Demand, Schedule
from dante.modules.watches import capacity
from dante.modules.watches.authority import Fence, Owner, Profile, WorkError
from dante.modules.watches.capacity import Boundary, Permit
from dante.modules.watches.commands import Control
from dante.modules.watches.recovery import Continuity
from dante.modules.watches.resumption import Protection, Restart, Sample, resume
from dante.modules.watches.worker import Claim, Observation
from dante.platform.database.mappings.capacity import ExecutionSlotRow
from dante.platform.database.mappings.watches import (
    PrivateWatchRow,
    WatchCheckRow,
    WatchPublicationRow,
)

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]
MARGIN = timedelta(seconds=2)


@dataclass
class Host:
    source: Scenario
    boundary: Boundary
    head: Protection
    drift: timedelta | None = timedelta()
    connected: bool = True
    observations: int = 0

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.source.current(owner, epoch)

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        return Profile(
            15,
            8,
            controls=True,
            admit=True,
            check=True,
            expose=True,
            publish=True,
            source="AVAILABLE",
        )

    def read(self) -> Sample | None:
        return Sample(self.head, self.source.at, self.drift) if self.connected else None

    async def restart(self, cut: Protection | None = None) -> Restart:
        return await resume(
            self.source.factory,
            self,
            self.boundary,
            cut or self.head,
            self.read,
            database_ready=BASE,
            margin=MARGIN,
        )

    async def observe(self, claim: Claim) -> Observation:
        self.observations += 1
        return self.source.window()

    async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
        return await self.source.verify(db, claim, observation)


def provision(s: Scenario) -> Host:
    boundary = Boundary(uuid7(), 1)
    with s.admin() as conn:
        conn.execute(
            "INSERT INTO dante.execution_pool VALUES (%s,1,0,3,1,1,1,1,10,10,1)",
            (boundary.scope,),
        )
    head = Protection(
        Continuity(s.fence, True, True, True, True, False),
        uuid7(),
        15,
        uuid7(),
        frozenset(),
        BASE + 500 * MIN,
        BASE + 500 * MIN,
    )
    return Host(s, boundary, head)


async def test_database_ready_is_not_worker_authority_and_only_live_cuts_can_resume(
    scene: Scenario,
) -> None:
    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    base = host.head
    basis = base.continuity
    for missing, reason in (
        (replace(basis, primary_exclusive=False), "primary_not_exclusive"),
        (replace(basis, commits_complete=False), "history_gap"),
        (replace(basis, outputs_complete=False), "unproven_history"),
        (replace(basis, revocations_complete=False), "unproven_history"),
        (replace(basis, restored=True), "history_gap"),
    ):
        host.head = replace(base, continuity=missing)
        with pytest.raises(WorkError, match=reason):
            await host.restart()
    host.head = replace(base, pending=frozenset({uuid7()}))
    with pytest.raises(WorkError, match="withdrawal_pending"):
        await host.restart()
    for until in (s.at, base.recoverable_until - timedelta.resolution):
        host.head = replace(base, protected_until=until)
        with pytest.raises(WorkError, match="insufficient_retention"):
            await host.restart()
    for other in (
        replace(base, stream=uuid7()),
        replace(base, segment=uuid7()),
        replace(base, sequence=base.sequence + 1),
        replace(base, sequence=base.sequence - 1),
    ):
        host.head = other
        with pytest.raises(WorkError, match="protection_changed"):
            await host.restart(base)

    host.head = base
    host.connected = False
    with pytest.raises(WorkError, match="protection_unavailable"):
        await host.restart()
    host.connected = True
    async with s.factory.begin() as db:
        assert await db.scalar(select(WatchCheckRow.generation)) == 0
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is None
    opened = await host.restart()
    assert opened.worker_ready - opened.database_ready == 15 * MIN
    assert (opened.due, opened.expired) == (1, 0)
    assert await opened.worker.run_once(MIN, host) == "PUBLISHED"
    assert host.observations == 1
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1")
    with pytest.raises(WorkError, match="isolated"):
        await host.restart()


async def test_new_withdrawal_between_scan_and_open_fences_the_worker(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    cut = host.head
    check = capacity.preflight

    async def concurrent(db: AsyncSession, b: Boundary) -> None:
        await check(db, b)
        host.head = replace(
            cut, segment=uuid7(), sequence=cut.sequence + 1, pending=frozenset({uuid7()})
        )

    with monkeypatch.context() as layer:
        layer.setattr(capacity, "preflight", concurrent)
        with pytest.raises(WorkError, match="unproven_history"):
            await host.restart(cut)
    assert host.head.pending
    assert host.observations == 0
    async with s.factory.begin() as db:
        assert await db.scalar(select(WatchCheckRow.generation)) == 0
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is None


async def test_clock_after_restart_and_subscription_loss_never_refresh_deadlines(
    scene: Scenario,
) -> None:
    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    for drift in (None, -MARGIN - timedelta.resolution, MARGIN + timedelta.resolution):
        host.drift = drift
        with pytest.raises(WorkError, match="invalid_recovery_clock"):
            await host.restart()
    for drift in (-MARGIN, MARGIN):
        host.drift = drift
        report = await host.restart()
        host.connected = False
        with pytest.raises(WorkError, match="unproven_history"):
            await report.worker.run_once(MIN, host)
        host.connected = True
        with pytest.raises(WorkError, match="unproven_history"):
            await report.worker.run_once(MIN, host)
    before = await host.restart()
    host.drift = MARGIN + timedelta.resolution
    with pytest.raises(WorkError, match="unproven_history"):
        await before.worker.run_once(MIN, host)
    host.drift = timedelta()
    s.at = SPEC.deadline
    late = await host.restart()
    assert (late.due, late.expired) == (0, 1)
    assert await late.worker.run_once(MIN, host) is None
    assert host.observations == 0
    async with s.factory.begin() as db:
        assert await db.scalar(select(PrivateWatchRow.state)) == "EXPIRED"
        assert await db.scalar(select(WatchCheckRow.state)) == "CANCELLED"
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is None
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None


async def test_no_finite_drain_at_saturation_and_stop_still_has_capacity(scene: Scenario) -> None:
    s = scene
    receipt = await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    d = Demand(
        uuid7(),
        s.fence.owner.account,
        Schedule(s.at + MIN, timedelta(), timedelta(), timedelta()),
        0,
        0,
        0,
    )
    async with s.factory.begin() as db:
        ordinary = await capacity.reserve(db, host.boundary, d, uuid7(), s.at + MIN)
        assert isinstance(ordinary, Permit)
    report = await host.restart()
    assert report.due == 1
    for rate in (0, 1, 7, 253):
        for incoming in (rate, rate + 1):
            assert report.drain(ordinary_per_minute=rate, arrivals_per_minute=incoming) is None
        if rate:
            assert report.drain(ordinary_per_minute=rate, arrivals_per_minute=rate - 1) == 1
    assert await report.worker.run_once(MIN, host) is None
    async with s.factory.begin() as db:
        request = replace(d, attempt=uuid7())
        assert (
            await capacity.reserve(db, host.boundary, request, uuid7(), s.at + MIN)
            == Admission.BUSY
        )
        protected = await capacity.reserve(
            db, host.boundary, replace(request, control=True), uuid7(), s.at + MIN
        )
        assert isinstance(protected, Permit)
    stop = Control(receipt.watch, receipt.revision)
    assert (await s.submit(await s.envelope(stop), stop)).current == "STOPPED"
    async with s.factory.begin() as db:
        assert await capacity.release(db, protected, confirmed=True)
        assert await capacity.release(db, ordinary, confirmed=True)
    after = await host.restart()
    assert after.drain(ordinary_per_minute=0, arrivals_per_minute=1) == 0
    assert host.observations == 0


async def test_withdrawal_during_observation_prevents_publication_and_reuse(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    cut = host.head
    opened = await host.restart()
    observe = host.observe

    async def withdrawal(claim: Claim) -> Observation:
        result = await observe(claim)
        host.head = replace(
            cut, segment=uuid7(), sequence=cut.sequence + 1, pending=frozenset({uuid7()})
        )
        return result

    monkeypatch.setattr(host, "observe", withdrawal)
    with pytest.raises(WorkError, match="unproven_history"):
        await opened.worker.run_once(MIN, host)
    host.head = cut
    s.at += MIN
    with pytest.raises(WorkError, match="unproven_history"):
        await opened.worker.run_once(MIN, host)
    assert host.observations == 1
    async with s.factory.begin() as db:
        assert await db.scalar(select(WatchCheckRow.state)) == "HELD"
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is None


async def test_offline_confirmation_cannot_migrate_into_a_reopened_history(scene: Scenario) -> None:
    s = scene
    host = provision(s)
    cached = await s.envelope()
    previous = host.head
    replacement = uuid7()
    with s.admin() as db:
        db.execute("UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1")
        db.execute(
            "INSERT INTO dante.watch_epoch VALUES (%s,%s,2,%s,3,'OPEN',%s,%s,1,1)",
            (*s.fence.owner.key, replacement, BASE, BASE + 240 * MIN),
        )
    with pytest.raises(WorkError, match="isolated"):
        await s.submit(cached)
    s.fence = replace(s.fence, epoch=2, generation=3, history=replacement)
    with pytest.raises(WorkError, match="unproven_history"):
        await host.restart(previous)
    host.head = replace(
        previous,
        continuity=replace(previous.continuity, grant=s.fence),
        stream=uuid7(),
        segment=uuid7(),
    )
    assert (await host.restart()).due == 0
    assert await s.envelope() == cached
    with pytest.raises(WorkError, match="missing"):
        await s.submit(cached)
    async with s.factory.begin() as db:
        assert await db.scalar(select(PrivateWatchRow.watch_ref)) is None
    s.origin = replace(s.origin, clause=uuid7())
    new = await s.envelope()
    assert new != cached
    receipt = await s.submit(new)
    with pytest.raises(WorkError, match="missing"):
        await s.submit(cached)
    async with s.factory.begin() as db:
        assert (await db.scalars(select(PrivateWatchRow.watch_ref))).all() == [receipt.watch]


async def test_runtime_keeps_the_same_guard_until_explicit_reassessment(scene: Scenario) -> None:
    s = scene
    host = provision(s)
    f = s.fence
    opened = await host.restart()
    async with opened.running() as runtime:
        assert runtime.execution_boundary == host.boundary
        assert runtime.profile(f, None).ready
        host.connected = False
        assert runtime.current(f.owner, f.epoch) is None
        host.connected = True
        assert runtime.current(f.owner, f.epoch) is None
        with pytest.raises(WorkError, match="unproven_history"):
            runtime.profile(f, None)
    with pytest.raises(WorkError, match="review_required"):
        async with opened.running():
            pytest.fail("A previously closed reader must stay closed")
    reviewed = await host.restart()
    async with reviewed.running() as reopened:
        assert reopened.profile(f, None).ready
    assert not reopened.profile(f, None).ready


async def test_old_host_sample_cannot_assert_zero_drift(scene: Scenario) -> None:
    s = scene
    host = provision(s)
    s.at += 20 * MIN
    for offset in (-MARGIN - timedelta.resolution, MARGIN + timedelta.resolution):
        sample = Sample(host.head, s.at + offset, timedelta())

        def read(snapshot: Sample = sample) -> Sample:
            return snapshot

        with pytest.raises(WorkError, match="invalid_recovery_clock"):
            await resume(
                s.factory,
                host,
                host.boundary,
                host.head,
                read,
                database_ready=BASE,
                margin=MARGIN,
            )
