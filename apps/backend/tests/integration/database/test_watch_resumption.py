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
from dante.modules.watches.authority import Fence, Owner, Policy, Profile, WorkError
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
from dante.platform.recovery.incident import Failure
from dante.platform.recovery.reopening import REQUIRED, Decision, Opening, Phase, Release, Target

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


def approved_opening(s: Scenario, boundary: Boundary, issuer: UUID, segment: UUID) -> Opening:
    grant = s.fence
    target = Target(
        segment,
        grant.owner.account,
        grant.owner.person,
        grant.history,
        grant.epoch,
        grant.generation,
        boundary.scope,
        boundary.revision,
    )
    chain: list[Decision] = []
    for phase in REQUIRED:
        chain.append(
            Decision(
                target,
                issuer,
                phase,
                uuid7(),
                chain[-1].proof if chain else None,
                BASE,
                BASE + 500 * MIN,
                REQUIRED[phase],
            )
        )
    return Opening(((Release(target, issuer, tuple(chain)), ()),), True)


def provision(s: Scenario, *, slots: int = 1) -> Host:
    boundary = Boundary(uuid7(), 1)
    with s.admin() as conn:
        conn.execute(
            "INSERT INTO dante.execution_pool VALUES (%s,1,0,%s,1,1,%s,%s,10,10,1)",
            (boundary.scope, slots + 2, slots, slots),
        )
    issuer, segment = uuid7(), uuid7()
    head = Protection(
        Continuity(s.fence, True, True, True, True, False),
        issuer,
        15,
        segment,
        frozenset(),
        BASE + 500 * MIN,
        BASE + 500 * MIN,
        approved_opening(s, boundary, issuer, segment),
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
        with pytest.raises(WorkError, match=reason) as refused:
            await host.restart()
        assert refused.value.args == (reason,)
    host.head = replace(base, pending=frozenset({uuid7()}))
    with pytest.raises(WorkError, match="withdrawal_pending") as pending:
        await host.restart()
    assert pending.value.args == ("withdrawal_pending",)
    for until in (s.at, base.recoverable_until - timedelta.resolution):
        host.head = replace(base, protected_until=until)
        with pytest.raises(WorkError, match="insufficient_retention") as uncovered:
            await host.restart()
        assert uncovered.value.args == ("insufficient_retention",)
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
    assert report.oldest_wait == timedelta()
    assert report.service_us is None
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
    assert (after.oldest_wait, after.minimum_slack, after.service_us) == (None, None, 0)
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
    issuer, segment = uuid7(), uuid7()
    host.head = replace(
        previous,
        continuity=replace(previous.continuity, grant=s.fence),
        stream=issuer,
        segment=segment,
        opening=approved_opening(s, host.boundary, issuer, segment),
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


@pytest.mark.parametrize("stage", ["claim", "verification", "runtime"])
async def test_frozen_protection_sample_cannot_authorize_later_database_work(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    from dante.modules.watches.runtime import WatchRuntime
    from dante.modules.watches.worker import Worker

    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    frozen = host.read()
    monkeypatch.setattr(host, "read", lambda: frozen)
    report = await host.restart()
    worker = report.worker
    if stage == "runtime":
        assert isinstance(worker.authority, Policy)
        runtime = WatchRuntime(worker.authority, (s.fence,), execution_boundary=host.boundary)
        worker = await Worker.start(s.factory, runtime, s.fence)
    if stage == "verification":
        verify = host.verify

        async def stall(db: AsyncSession, claim: Claim, observation: Observation) -> bool:
            result = await verify(db, claim, observation)
            s.at += MARGIN + timedelta.resolution
            return result

        monkeypatch.setattr(host, "verify", stall)
    else:
        s.at += MARGIN + timedelta.resolution
    with pytest.raises(WorkError, match="invalid_recovery_clock"):
        await worker.run_once(MIN, host)
    assert host.observations == int(stage == "verification")
    assert worker.authority.current(s.fence.owner, s.fence.epoch) is None
    async with s.factory.begin() as db:
        assert await db.scalar(select(PrivateWatchRow.deadline)) == SPEC.deadline
        assert await db.scalar(select(WatchCheckRow.generation)) == int(stage == "verification")
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is None
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None


async def test_database_regression_within_margin_requires_new_assessment(scene: Scenario) -> None:
    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    sample = host.read()
    report = await resume(
        s.factory,
        host,
        host.boundary,
        host.head,
        lambda: sample,
        database_ready=BASE,
        margin=MARGIN,
    )
    s.at -= timedelta.resolution
    with pytest.raises(WorkError, match="invalid_recovery_clock"):
        await report.worker.run_once(MIN, host)
    s.at += timedelta.resolution
    assert report.worker.authority.current(s.fence.owner, s.fence.epoch) is None
    assert host.observations == 0
    assert await (await host.restart()).worker.run_once(MIN, host) == "PUBLISHED"


@pytest.mark.parametrize("slots", [1, 2])
async def test_unconfirmed_execution_cannot_hide_independent_due_work(
    scene: Scenario, slots: int
) -> None:
    from dante.modules.watches.worker import claim

    s = scene
    early = replace(SPEC, deadline=SPEC.deadline - 15 * MIN)
    first = await s.submit(await s.envelope(early), early)
    s.origin = replace(s.origin, clause=uuid7())
    second = await s.submit(await s.envelope())
    host = provision(s, slots=slots)
    s.at += 15 * MIN
    worker = (await host.restart()).worker
    lost = await claim(s.factory, worker.authority, s.fence, worker.identity, MIN)
    assert lost is not None
    assert lost.watch == first.watch
    assert lost.permit is not None
    s.at = lost.until
    report = await host.restart()
    assert await report.worker.run_once(MIN, host) == ("PUBLISHED" if slots == 2 else None)
    async with s.factory.begin() as db:
        assert (await db.scalars(select(ExecutionSlotRow.permit))).all() == [lost.permit.identity]
        assert (await db.scalars(select(WatchPublicationRow.watch_ref))).all() == (
            [second.watch] if slots == 2 else []
        )
        assert (
            await db.scalar(
                select(WatchCheckRow.generation).where(WatchCheckRow.check_ref == lost.check)
            )
            == 1
        )
        assert await capacity.release(db, lost.permit, confirmed=True)
    assert (report.due, report.retained, report.expired) == (1, 1, 0)
    assert report.minimum_slack == SPEC.deadline - s.at
    assert report.oldest_wait == MIN
    assert report.drain(ordinary_per_minute=2, arrivals_per_minute=0) is None
    after = await host.restart()
    assert (after.due, after.retained) == (3 - slots, 0)
    assert await after.worker.run_once(MIN, host) == "PUBLISHED"
    async with s.factory.begin() as db:
        assert (
            await db.scalar(
                select(WatchCheckRow.generation).where(WatchCheckRow.check_ref == lost.check)
            )
            == 2
        )
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None


async def test_retained_prefix_does_not_add_round_trips_or_hide_another_pool(
    scene: Scenario,
) -> None:
    from typing import Any

    from sqlalchemy import event

    from dante.modules.watches.worker import claim

    s = scene
    width = 16
    host = provision(s, slots=width + 1)
    other = provision(s)
    for i in range(width + 1):
        s.origin = replace(s.origin, clause=uuid7())
        mandate = replace(SPEC, deadline=SPEC.deadline - (width - i) * MIN)
        await s.submit(await s.envelope(mandate), mandate)
    s.at += 15 * MIN
    worker = (await host.restart()).worker
    engine = s.factory.kw["bind"].sync_engine
    calls = 0

    def observe(*args: Any) -> None:
        nonlocal calls
        calls += 1

    # Compare identical claim paths with a growing prefix of expired leases.
    # An unconfirmed physical permit remains charged in its own pool.
    seen = set()
    counts = []
    event.listen(engine, "before_cursor_execute", observe)
    try:
        for _ in range(width):
            calls = 0
            held = await claim(s.factory, worker.authority, s.fence, worker.identity, MIN)
            assert held is not None
            assert held.check not in seen
            seen.add(held.check)
            counts.append(calls)
            s.at = held.until
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    assert counts[0] > 0
    assert len(set(counts)) == 1
    async with s.factory.begin() as db:
        last = (
            await db.scalars(select(WatchCheckRow.check_ref).where(WatchCheckRow.state == "DUE"))
        ).one()
        demand = Demand(
            last, s.fence.owner.account, Schedule(SPEC.deadline, MIN, MIN, MARGIN), 0, 0, 0
        )
        foreign = await capacity.reserve(db, other.boundary, demand, uuid7(), s.at + MIN)
        assert isinstance(foreign, Permit)
    report = await host.restart()
    assert (report.due, report.retained) == (1, width)
    candidate = await claim(s.factory, worker.authority, s.fence, worker.identity, MIN)
    assert candidate is not None
    assert candidate.check == last
    async with s.factory.begin() as db:
        assert await capacity.current(db, foreign)
        assert set(
            await db.scalars(
                select(ExecutionSlotRow.attempt).where(
                    ExecutionSlotRow.scope == host.boundary.scope
                )
            )
        ) == seen | {last}


async def test_planned_shutdown_closes_admission_before_draining_current_observation(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    from dante.modules.watches import runtime

    s = scene
    await s.submit(await s.envelope())
    s.origin = replace(s.origin, clause=uuid7())
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    opened = await host.restart()
    entered, leave, closing = asyncio.Event(), asyncio.Event(), asyncio.Event()

    class Reader:
        async def observe(self, claim: Claim) -> Observation:
            entered.set()
            await leave.wait()
            return await host.observe(claim)

        async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
            return await host.verify(db, claim, observation)

    monkeypatch.setattr(runtime, "Calendar", lambda *_: Reader())
    ready = asyncio.Event()
    assert isinstance(opened.worker.authority, Policy)
    service = runtime.WatchRuntime(
        opened.worker.authority, (s.fence,), execution_boundary=host.boundary
    )

    async def serve() -> None:
        async with service.running(s.factory):
            ready.set()
            await closing.wait()

    async with asyncio.timeout(6):
        task = asyncio.create_task(serve())
        try:
            await ready.wait()
            await entered.wait()
            assert service.profile(s.fence, None).ready
            closing.set()
            assert service._stop is not None
            await service._stop.wait()
            assert not service.profile(s.fence, None).ready
            assert service.profile(s.fence, None).can_fulfill
            assert not task.done()
            leave.set()
            await task
        finally:
            leave.set()
            closing.set()
            await task
    assert host.observations == 1
    async with s.factory.begin() as db:
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None
        assert sorted(await db.scalars(select(WatchCheckRow.generation))) == [0, 1]
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is not None


@pytest.mark.parametrize(("offset", "late"), [(-1, 0), (0, 1), (1, 1)])
async def test_last_useful_start_filters_only_the_late_mandate_after_restart(
    scene: Scenario, offset: int, late: int
) -> None:
    s = scene
    early = replace(SPEC, deadline=BASE + 16 * MIN)
    first = await s.submit(await s.envelope(early), early)
    s.origin = replace(s.origin, clause=uuid7())
    second = await s.submit(await s.envelope())
    host = provision(s)
    timing = capacity.Timing(timedelta(seconds=16), timedelta(seconds=11), timedelta(seconds=3))
    host.boundary = replace(host.boundary, timing=timing)
    s.at = early.deadline - timing.required + timedelta(microseconds=offset)
    opened = await host.restart()
    assert (opened.due, opened.too_late, opened.expired, opened.retained) == (2 - late, late, 0, 0)
    assert opened.oldest_wait == s.at - (BASE + 15 * MIN)
    assert opened.minimum_slack == timedelta(microseconds=-offset)
    assert opened.service_us == 27_000_000 * (2 - late)
    assert opened.drain(ordinary_per_minute=2, arrivals_per_minute=0) == (None if late else 1)
    if late:
        assert await opened.worker.run_once(MIN, host) == "PUBLISHED"
        assert await opened.worker.run_once(MIN, host) is None
        async with s.factory.begin() as db:
            assert await db.scalar(select(WatchPublicationRow.watch_ref)) == second.watch
            assert (
                await db.scalar(
                    select(WatchCheckRow.generation).where(WatchCheckRow.watch_ref == first.watch)
                )
                == 0
            )
        assert host.observations == 1
        s.at = early.deadline
        after = await host.restart()
        assert (after.too_late, after.expired, after.due) == (0, 1, 0)
    else:
        # The snapshot is eligible. It does not promise that SQL can complete
        # in one microsecond, so do not rely on real-time scheduling here.
        assert host.observations == 0


@pytest.mark.parametrize("phase", ["initial", "verification", "success", "draining"])
async def test_native_calendar_revalidates_its_own_phase_after_waiting(
    scene: Scenario, phase: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typing import Any

    from dante.modules.temporal import availability as timeline
    from dante.modules.temporal.availability_sources import placements
    from dante.modules.watches import availability as watches

    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    host.boundary = replace(host.boundary, timing=capacity.Timing(2 * MIN, MIN, MIN))
    s.at += 15 * MIN
    report = await host.restart()
    policy = report.worker.authority
    assert isinstance(policy, Policy)
    import asyncio

    from dante.modules.watches.runtime import WatchRuntime

    service = WatchRuntime(policy, (s.fence,), execution_boundary=host.boundary)
    service._ready.add(s.fence)
    stop = service._stop = asyncio.Event()
    verifier = watches.Calendar(s.factory, service)
    monkeypatch.setattr(timeline, "_now", s.clock)
    assess = timeline.assess_scheduled
    phases: list[bool] = []
    reads = 0

    async def record(*args: Any, **kwargs: Any) -> Any:
        nonlocal reads
        reads += 1
        return await placements(*args, **kwargs)

    async def waited(db: AsyncSession, grant: Any) -> Any:
        phases.append(grant.closing)
        if phase == "initial" or (phase == "verification" and grant.closing):
            s.at = grant.claim.until - (2 if grant.closing else 4) * MIN
        result = await assess(db, grant)
        if phase == "draining" and grant.closing:
            stop.set()
        return result

    monkeypatch.setattr(timeline, "placements", record)
    monkeypatch.setattr(watches, "assess_scheduled", waited)
    if phase in ("success", "draining"):
        assert await report.worker.run_once(5 * MIN, verifier) == "PUBLISHED"
    else:
        with pytest.raises(WorkError, match="expired_claim"):
            await report.worker.run_once(5 * MIN, verifier)
    assert phases == ([False] if phase == "initial" else [False, True])
    assert reads == {"initial": 0, "verification": 1, "success": 2, "draining": 2}[phase]
    async with s.factory.begin() as db:
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None
        card = await db.scalar(select(WatchPublicationRow.card_ref))
        assert (card is not None) == (phase in ("success", "draining"))


async def test_reader_refuses_incompatible_timing_and_can_restart_when_requalified(
    scene: Scenario,
) -> None:
    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    host.boundary = replace(host.boundary, timing=capacity.Timing(MIN))
    s.at += 15 * MIN
    opened = await host.restart()
    async with opened.running() as runtime:
        assert not runtime.profile(s.fence, None).ready
    async with s.factory.begin() as db:
        assert await db.scalar(select(WatchCheckRow.generation)) == 0
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None
    assert await opened.worker.run_once(2 * MIN, host) == "PUBLISHED"


@pytest.mark.parametrize("shorter_drain", [False, True])
async def test_interrupted_shutdown_keeps_physical_occupancy_until_confirmation(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, shorter_drain: bool
) -> None:
    import asyncio
    from contextlib import AbstractAsyncContextManager

    from dante.modules.watches import runtime

    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    report = await host.restart()
    entered = asyncio.Event()
    interrupted = asyncio.Event()
    received: list[Claim] = []

    class Paused:
        async def observe(self, claim: Claim) -> Observation:
            received.append(claim)
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                interrupted.set()
            raise AssertionError("no response was supplied")

    monkeypatch.setattr(runtime, "Calendar", lambda *_: Paused())
    running: AbstractAsyncContextManager[object]
    if shorter_drain:
        assert isinstance(report.worker.authority, Policy)
        reader = runtime.WatchRuntime(
            report.worker.authority, (s.fence,), execution_boundary=host.boundary
        )
        running = reader.running(s.factory, drain=timedelta(milliseconds=40))
    else:
        monkeypatch.setattr(runtime, "_LEASE", timedelta(seconds=1))
        running = report.running()
    async with asyncio.timeout(6), running:
        await entered.wait()
    assert interrupted.is_set()
    (token,) = received
    assert token.permit
    s.at = token.until
    reopened = await host.restart()
    assert (reopened.retained, reopened.due) == (1, 0)
    assert await reopened.worker.run_once(MIN, host) is None
    async with s.factory.begin() as db:
        assert await db.scalar(select(WatchCheckRow.observed_at)) is None
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is None
        assert await capacity.release(db, token.permit, confirmed=True)
    assert await reopened.worker.run_once(MIN, host) == "PUBLISHED"
    assert host.observations == 1


async def test_reopening_needs_every_stage_for_this_account_and_pool_at_each_boundary(
    scene: Scenario,
) -> None:
    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    base = host.head
    release = base.opening.lanes[0][0]
    signal = Failure(
        signal=uuid7(),
        source=uuid7(),
        detected=s.at,
        first_anomaly=s.at,
        last_healthy=BASE,
        onset_known=False,
        affected=frozenset({release.target}),
        trusted=True,
        exclusive=True,
        continuous=True,
        restored=False,
        dependency=False,
        possible_output=False,
    )
    assert signal.contain(base.opening) is base.opening
    for incident in (
        replace(signal, continuous=None),
        replace(signal, exclusive=False),
        replace(signal, trusted=None),
        replace(signal, dependency=True),
        replace(signal, affected=None),
        replace(signal, possible_output=None),
    ):
        host.head = replace(base, opening=incident.contain(base.opening))
        with pytest.raises(WorkError, match="opening_incomplete"):
            await host.restart()
    for length in range(len(Phase) - 1):
        truncated = replace(release, decisions=release.decisions[:length])
        host.head = replace(base, opening=Opening(((truncated, ()),), True))
        with pytest.raises(WorkError, match="opening_incomplete"):
            await host.restart()
    for wrong in (
        replace(base, segment=uuid7()),
        replace(base, stream=uuid7()),
        replace(
            base,
            opening=approved_opening(
                s, replace(host.boundary, scope=uuid7()), base.stream, base.segment
            ),
        ),
    ):
        host.head = wrong
        with pytest.raises(WorkError, match="opening_incomplete"):
            await host.restart()
    # A second live generation cannot supply a competing exclusive claim.
    other = approved_opening(s, host.boundary, uuid7(), base.segment).lanes[0][0]
    competing = replace(release.target, generation=release.target.generation + 1)
    peer = replace(
        other,
        target=competing,
        decisions=tuple(replace(d, target=competing) for d in other.decisions),
    )
    host.head = replace(base, opening=Opening(((release, ()), (peer, ())), True))
    with pytest.raises(WorkError, match="opening_incomplete"):
        await host.restart()
    host.head = base
    worker = (await host.restart()).worker
    async with s.factory.begin() as db:
        assert await db.scalar(select(WatchCheckRow.generation)) == 0
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None

    # Loss of one requirement while reading invalidates the dependent grant.
    class Withdrawal:
        async def observe(self, claim: Claim) -> Observation:
            outage = replace(signal, dependency=True)
            host.head = replace(base, opening=outage.contain(base.opening))
            return s.window()

        async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
            pytest.fail("lost opening cannot reach publication")

    with pytest.raises(WorkError):
        await worker.run_once(MIN, Withdrawal())
    host.head = base
    assert worker.authority.current(s.fence.owner, s.fence.epoch) is None
    async with s.factory.begin() as db:
        assert await db.scalar(select(WatchPublicationRow.card_ref)) is None
        assert await db.scalar(select(ExecutionSlotRow.permit)) is None
    s.at += MIN
    assert await (await host.restart()).worker.run_once(MIN, host) == "PUBLISHED"


async def test_progressive_return_respects_live_occupancy_and_independent_control_capacity(
    scene: Scenario,
) -> None:
    from dante.modules.intelligence.application.pressure import Ramp, Rate, pressure
    from dante.modules.intelligence.application.sizing import Resource
    from dante.modules.watches.worker import claim

    s = scene
    for _ in range(3):
        s.origin = replace(s.origin, clause=uuid7())
        await s.submit(await s.envelope())
    host = provision(s, slots=2)
    s.at += 15 * MIN
    host.boundary = replace(host.boundary, ramp=Ramp(((s.at + MIN, 1), (s.at + 2 * MIN, 2))))
    report = await host.restart()
    assert report.due == 3
    rates = {Resource.CPU: Rate(11, 1, 1, 2, 1), Resource.IO: Rate(6, 1, 1, 1, 1)}
    assert pressure([(uuid7(), report.backlog())], rates).minimum_minutes is None
    load = report.backlog({Resource.CPU: 4, Resource.IO: 2})
    assert pressure([(uuid7(), load)], rates).minimum_minutes == 3
    worker = report.worker

    async def take_one() -> Claim | None:
        return await claim(s.factory, worker.authority, s.fence, worker.identity, 4 * MIN)

    assert await take_one() is None
    s.at += MIN
    first = await take_one()
    assert first is not None
    assert await take_one() is None
    s.at += MIN
    assert await take_one() is not None
    assert await take_one() is None
    async with s.factory.begin() as db:
        control = Demand(
            uuid7(),
            s.fence.owner.account,
            Schedule(s.at + MIN, timedelta(), timedelta(), timedelta()),
            0,
            0,
            0,
            True,
        )
        assert isinstance(
            await capacity.reserve(db, host.boundary, control, uuid7(), s.at + MIN), Permit
        )
        assert len((await db.scalars(select(ExecutionSlotRow.permit))).all()) == 3


@pytest.mark.parametrize("failures", [1, 4])
async def test_probe_budget_fences_admission_until_postgres_preflight_returns(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, failures: int
) -> None:
    import asyncio
    from typing import Any

    from sqlalchemy.exc import TimeoutError as PoolTimeout

    from dante.modules.watches import runtime
    from dante.modules.watches.worker import Worker

    s = scene
    await s.submit(await s.envelope())
    host = provision(s)
    opened = await host.restart()
    original = Worker.start
    calls = 0
    delays: list[float] = []
    waiting = asyncio.Event()
    release = asyncio.Event()
    done = asyncio.Event()

    async def start(*args: Any) -> Worker:
        nonlocal calls
        calls += 1
        if calls <= failures:
            if calls == 4:
                done.set()
            raise PoolTimeout()
        return await original(*args)

    async def pause(stop: asyncio.Event, delay: float | None = None) -> None:
        if delay is None:
            done.set()
            await stop.wait()
            return
        delays.append(delay)
        waiting.set()
        await release.wait()

    monkeypatch.setattr(Worker, "start", staticmethod(start))
    monkeypatch.setattr(runtime, "_pause", pause)
    async with asyncio.timeout(5), opened.running() as reader:
        await waiting.wait()
        assert not reader.profile(s.fence, None).ready
        release.set()
        await done.wait()
        assert reader.profile(s.fence, None).ready is (failures == 1)
        assert calls == min(4, failures + 1)
        assert len(delays) == calls - 1
        for index, delay in enumerate(delays):
            assert 5 * 2**index <= delay < 5 * 2**index + 2.5
        async with s.factory.begin() as db:
            assert await db.scalar(select(WatchCheckRow.generation)) == 0
            assert await db.scalar(select(ExecutionSlotRow.permit)) is None
            assert await db.scalar(select(WatchPublicationRow.watch_ref)) is None


async def test_booked_recovery_never_transfers_demand_or_reprices_an_active_mandate(
    scene: Scenario,
) -> None:
    from dante.modules.intelligence.application.pressure import Ramp
    from dante.modules.watches.commands import apply

    s = scene
    host = provision(s)
    other = provision(s)
    width = timedelta(seconds=8)
    host.boundary = replace(host.boundary, timing=capacity.Timing(width))
    key = await s.envelope()
    admitted = (await host.restart()).worker.authority
    async with s.factory.begin() as db:
        receipt = await apply(db, s.ctx, 3600, admitted, s.fence, key, SPEC, protected=s)
    s.at += 15 * MIN
    assert (await other.restart()).due == 0
    assert (await host.restart()).due == 1
    host.boundary = replace(host.boundary, timing=capacity.Timing(width + timedelta.resolution))
    with pytest.raises(WorkError, match="incompatible_capacity"):
        await host.restart()
    stop = Control(receipt.watch, 1)
    await s.submit(await s.envelope(stop), stop)
    host.boundary = replace(host.boundary, timing=capacity.Timing(), ramp=Ramp(((s.at + MIN, 1),)))
    report = await host.restart()
    assert report.due == 0
    s.origin = replace(s.origin, clause=uuid7())
    next_key = await s.envelope()

    async def create() -> None:
        async with s.factory.begin() as db:
            await apply(
                db, s.ctx, 3600, report.worker.authority, s.fence, next_key, SPEC, protected=s
            )

    with pytest.raises(WorkError, match="capacity"):
        await create()
    s.at += MIN
    await create()


@pytest.mark.parametrize("parallel", [1, 2])
async def test_local_reader_budget_limits_two_owners_without_occupying_a_waiting_slot(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, parallel: int
) -> None:
    import asyncio

    from tests.integration.database.watch_support import owner_scene

    from dante.modules.watches import runtime

    a = scene
    async with owner_scene(a.db, monkeypatch) as b:
        host = provision(a, slots=2)
        for user in (a, b):
            await user.submit(await user.envelope())
        a.at = b.at = BASE + 15 * MIN
        sources = {user.fence.owner: user for user in (a, b)}
        entered = asyncio.Event()
        leave = asyncio.Event()
        both = asyncio.Event()
        seen: set[Owner] = set()
        active = peak = 0

        class PolicyPair:
            def current(self, owner: Owner, epoch: int) -> Fence | None:
                return sources[owner].current(owner, epoch)

            def profile(self, fence: Fence, watch: UUID | None) -> Profile:
                return host.profile(fence, watch)

        class Reader:
            async def observe(self, claim: Claim) -> Observation:
                nonlocal active, peak
                active += 1
                peak = max(peak, active)
                seen.add(claim.fence.owner)
                if active == parallel:
                    entered.set()
                if len(seen) == 2:
                    both.set()
                try:
                    assert claim.until <= a.at + timedelta(seconds=10)
                    await leave.wait()
                    return sources[claim.fence.owner].window()
                finally:
                    active -= 1

            async def verify(
                self, db: AsyncSession, claim: Claim, observation: Observation
            ) -> bool:
                return await sources[claim.fence.owner].verify(db, claim, observation)

        monkeypatch.setattr(runtime, "Calendar", lambda *_: Reader())
        service = runtime.WatchRuntime(
            PolicyPair(), (a.fence, b.fence, a.fence), execution_boundary=host.boundary
        )
        with pytest.raises(WorkError, match="reader_queue_full"):
            async with service.running(a.factory, limits=runtime.ReaderLimits(1, 0, MIN)):
                pytest.fail("unbounded waiting cohort")
        async with a.factory.begin() as db:
            assert (await db.scalars(select(WatchCheckRow.generation))).all() == [0, 0]
        limits = runtime.ReaderLimits(parallel, 2 - parallel, timedelta(seconds=10))
        async with (
            asyncio.timeout(8),
            service.running(a.factory, limits=limits, drain=timedelta(seconds=2)),
        ):
            try:
                await entered.wait()
                assert all(service.profile(user.fence, None).ready for user in (a, b))
                async with a.factory.begin() as db:
                    assert (
                        len((await db.scalars(select(ExecutionSlotRow.permit))).all()) == parallel
                    )
            finally:
                leave.set()
            await both.wait()
        assert peak == parallel
        assert seen == set(sources)
        async with a.factory.begin() as db:
            assert await db.scalar(select(ExecutionSlotRow.permit)) is None
            assert len((await db.scalars(select(WatchPublicationRow.card_ref))).all()) == 2


@pytest.mark.parametrize("late", [False, True])
async def test_restored_panel_checks_both_clocks_before_marking_read(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, late: bool
) -> None:
    from typing import Any

    from sqlalchemy import event

    from dante.modules.watches.panel import Panel
    from dante.modules.watches.runtime import WatchRuntime

    s = scene
    watch = await s.submit(await s.envelope())
    host = provision(s)
    s.at += 15 * MIN
    with s.admin() as conn:
        conn.execute(
            "UPDATE dante.auth_session SET expires_at=%s WHERE auth_session_ref=%s",
            (BASE + timedelta(days=500), s.ctx.principal.auth_session_ref),
        )
    fixed = host.read()
    assert fixed
    fresh_read = host.read
    monkeypatch.setattr(host, "read", lambda: fixed)
    restored = await host.restart()
    worker = restored.worker
    assert await worker.run_once(MIN, host) == "PUBLISHED"
    assert isinstance(worker.authority, Policy)
    runtime = WatchRuntime(worker.authority, (s.fence,), execution_boundary=host.boundary)
    panel = Panel(s.factory, runtime, s.ctx, 100_000_000)
    card = (await panel.read(watch.watch)).card
    assert card
    assert await panel.unread() == 1
    engine = s.factory.kw["bind"].sync_engine
    elapsed = MARGIN + (timedelta.resolution if late else timedelta())

    def delay(_conn: object, _cursor: object, sql: str, *args: Any) -> None:
        if "UPDATE dante.private_watch SET opened_at" in sql:
            s.at = fixed.at + elapsed

    event.listen(engine, "after_cursor_execute", delay)
    try:
        if late:
            with pytest.raises(WorkError, match="invalid_recovery_clock"):
                await panel.opened(watch.watch, card.ref)
        else:
            assert await panel.opened(watch.watch, card.ref) == fixed.at
    finally:
        event.remove(engine, "after_cursor_execute", delay)
    assert s.at == fixed.at + elapsed
    async with s.factory.begin() as db:
        assert await db.scalar(select(PrivateWatchRow.opened_at)) == (None if late else fixed.at)
    assert host.observations == 1
    if late:
        assert runtime.current(s.fence.owner, s.fence.epoch) is None
        monkeypatch.setattr(host, "read", fresh_read)
        reviewed = await host.restart()
        assert isinstance(reviewed.worker.authority, Policy)
        recovered = replace(panel, policy=reviewed.worker.authority)
        assert await recovered.unread() == 1
        assert await recovered.opened(watch.watch, card.ref) == s.at
        assert await recovered.unread() == 0
        assert runtime.current(s.fence.owner, s.fence.epoch) is None
