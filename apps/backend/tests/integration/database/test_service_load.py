"""Paired local PostgreSQL workload. No network provider or timing pass threshold."""

import asyncio
import logging
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from time import perf_counter_ns, process_time_ns
from typing import Any
from uuid import UUID, uuid7

import pytest
from sqlalchemy import event, text
from sqlalchemy.pool import QueuePool
from tests.integration.database.watch_support import Scenario, materialize_routine, owner_scene

from dante.modules.intelligence.application.cost_report import Evaluation
from dante.modules.intelligence.application.exposure import Balance, Observation, Result, Window
from dante.modules.intelligence.application.sizing import (
    Resource,
    Sample,
    Span,
    State,
    compare_shared,
)
from dante.modules.temporal import availability as av
from dante.modules.temporal import availability_sources, routine
from dante.modules.temporal.application import TemporalTimelineApplication, TimelineWindowResult
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.contracts import TimelineWindowQuery
from dante.modules.temporal.occurrence import MAX_CHECKPOINT_OCCURRENCES
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.platform.database.runtime import DatabaseRuntime, create_database_runtime

log = logging.getLogger(__name__)
pytestmark = pytest.mark.postgres
DAY = datetime(2027, 1, 14, 9, tzinfo=UTC)
MIN = timedelta(minutes=1)
ZONE = "Europe/Rome"
MS = 1_000_000
ALL = ("availability", "timeline", "list", "replay")


@dataclass(frozen=True)
class Owner:
    scenario: Scenario
    recurring: UUID
    command: UUID
    occupied: int
    timeline: TimelineWindowResult


async def _timeline(app: TemporalTimelineApplication, scene: Scenario) -> TimelineWindowResult:
    return await app.read_window(
        query=TimelineWindowQuery(
            start_date=DAY.date(), end_date_exclusive=DAY.date() + timedelta(days=1)
        ),
        context=scene.ctx,
    )


async def _create(app: routine.RoutineApplication, scene: Scenario) -> routine.RoutineView:
    return await app.create(
        self_person_ref=scene.ctx.self_person_ref,
        operation_id="paired-replay",
        title="Later",
        life_area_ref=None,
        starts_on=DAY.date() + timedelta(days=30),
    )


async def _seed(scene: Scenario, days: int) -> Owner:
    source = await materialize_routine(scene, DAY.date(), "Active", ZONE, count=days)
    command = await _create(routine.RoutineApplication(scene.factory), scene)
    assert not command.replayed
    view = await _timeline(TemporalTimelineApplication(scene.factory), scene)
    assert len(view.items) == 1
    return Owner(scene, source, command.routine_ref, days, view)


async def _run(runtime: DatabaseRuntime, owner: Owner, family: str) -> None:
    ctx = owner.scenario.ctx
    app = routine.RoutineApplication(runtime.session_factory)
    if family == "list":
        views = await app.list(self_person_ref=ctx.self_person_ref)
        assert len(views) == 2
        assert {v.routine_ref for v in views} == {owner.recurring, owner.command}
    elif family == "timeline":
        assert (
            await _timeline(TemporalTimelineApplication(runtime.session_factory), owner.scenario)
            == owner.timeline
        )
    elif family == "replay":
        saved = await _create(app, owner.scenario)
        assert saved.replayed
        assert saved.routine_ref == owner.command
    else:
        assert family == "availability"
        question = av.Question(av.Window(DAY, DAY + 180 * MIN), 45, ZONE)
        async with runtime.session_factory.begin() as db:
            proof = await av.assess(db, ctx, question, until=datetime.now(UTC) + MIN)
            assert proof.status == av.Status.WINDOW, proof.limit
            assert proof.first == av.Window(DAY + 70 * MIN, DAY + 115 * MIN)


@dataclass
class Trace:
    started: int
    checkout: int = 0
    checkin: int = 0
    statements: int = 0
    before: int = 0
    durations: list[int] = field(default_factory=list)


def _instrument(runtime: DatabaseRuntime) -> ContextVar[Trace | None]:
    current: ContextVar[Trace | None] = ContextVar("request", default=None)
    engine = runtime.engine.sync_engine

    @event.listens_for(engine, "checkout")
    def checkout(*args: object) -> None:
        if (trace := current.get()) is not None:
            assert not trace.checkout
            trace.checkout = perf_counter_ns()

    @event.listens_for(engine, "checkin")
    def checkin(*args: object) -> None:
        if (trace := current.get()) is not None:
            assert not trace.checkin
            trace.checkin = perf_counter_ns()

    @event.listens_for(engine, "before_cursor_execute")
    def statement(*args: object) -> None:
        if (trace := current.get()) is not None:
            trace.statements += 1
            trace.before = perf_counter_ns()

    @event.listens_for(engine, "after_cursor_execute")
    def finished(*args: object) -> None:
        if (trace := current.get()) is not None:
            trace.durations.append((perf_counter_ns() - trace.before) // 1000)

    return current


async def _burst(
    runtime: DatabaseRuntime,
    owners: tuple[Owner, Owner],
    environment: UUID,
    cases: dict[tuple[int, str], UUID],
    shared: bool,
) -> list[Sample]:
    current = _instrument(runtime)
    profile = "shared" if shared else "alone"
    families = ALL if shared else ALL[1:]
    counts: dict[str, set[int]] = {k: set() for k in families}

    durations: dict[str, list[list[int]]] = {k: [] for k in families}

    async def execute(i: int, family: str) -> Sample:
        owner = owners[i % 2]
        trace = Trace(perf_counter_ns())
        token = current.set(trace)
        try:
            await _run(runtime, owner, family)
            end = perf_counter_ns()
        finally:
            current.reset(token)
        assert trace.started <= trace.checkout <= trace.checkin <= end
        counts[family].add(trace.statements)
        durations[family].append(trace.durations)
        spans = tuple(
            Span(resource, (a - start) // MS, (b - start) // MS)
            for resource, a, b in (
                (Resource.QUEUE, start, trace.started),
                (Resource.CONNECTION_WAIT, trace.started, trace.checkout),
                (Resource.CONNECTION, trace.checkout, trace.checkin),
            )
            if (a - start) // MS < (b - start) // MS
        )
        obs = Observation(
            family,
            profile,
            Result.QUALIFIED,
            0,
            0,
            Balance(),
            0,
            (end - start) // MS,
            end - start <= 60_000 * MS,
        )
        ev = Evaluation(cases[i, family], frozenset({"self"}), "local", "replay", 0, 0, 1, obs)
        return Sample(
            ev,
            owner.scenario.ctx.self_person_ref,
            environment,
            DAY,
            State.NATIVE,
            spans,
            False,
            False,
        )

    # Admit a burst at one logical instant. Include all dispatch delay.
    cpu = process_time_ns()
    start = perf_counter_ns()
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(execute(i, family)) for i, family in cases if family in families]
    elapsed = perf_counter_ns() - start
    consumed = process_time_ns() - cpu
    assert all(len(values) == 1 and min(values) > 0 for values in counts.values())
    log.info(
        "%s wall_ms=%d python_cpu_ms=%d sql=%s", profile, elapsed // MS, consumed // MS, counts
    )
    for name, times in durations.items():
        log.info(
            "%s %s sql_mean_us=%s",
            profile,
            name,
            [sum(batch) // len(batch) for batch in zip(*times, strict=True)],
        )
    return [task.result() for task in tasks]


def _largest_estimate(plan: dict[str, Any]) -> int:
    return max([int(plan["Plan Rows"]), *(_largest_estimate(p) for p in plan.get("Plans", []))])


async def _plans(owner: Owner) -> None:
    actor = owner.scenario.ctx.self_person_ref
    async with owner.scenario.factory.begin() as db:
        for name, statement, params, expected in (
            ("list", routine._LIST, {"self_person_ref": actor}, 2),
            ("coverage", av._COVERED, {"actor": actor}, 1),
            (
                "sources",
                availability_sources._SOURCES,
                {"actor": actor, "bound": MAX_CHECKPOINT_OCCURRENCES + 1},
                2,
            ),
            (
                "placements",
                availability_sources._PLACEMENTS,
                {"actor": actor, "bound": MAX_CHECKPOINT_OCCURRENCES + 1},
                owner.occupied,
            ),
        ):
            plan = await db.scalar(
                text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + str(statement)), params
            )
            assert plan
            root = plan[0]["Plan"]
            assert root["Actual Rows"] == expected
            assert root["Shared Hit Blocks"] + root["Shared Read Blocks"] > 0
            log.info(
                "%s execution_ms=%s jit=%s max_rows=%d cost=%s buffers=%s",
                name,
                plan[0]["Execution Time"],
                "JIT" in plan[0],
                _largest_estimate(root),
                root["Total Cost"],
                {
                    k: root[k]
                    for k in (
                        "Node Type",
                        "Actual Rows",
                        "Shared Hit Blocks",
                        "Shared Read Blocks",
                        "Temp Read Blocks",
                        "Temp Written Blocks",
                    )
                },
            )
            if name == "placements":
                assert _largest_estimate(root) < 1_000_000
                assert (
                    root["Total Cost"] < 100_000
                )  # PostgreSQL default JIT threshold on this small fixture


@pytest.mark.asyncio
async def test_native_reads_and_command_replays_share_bounded_pool_with_protected_availability(
    migrated_database: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with (
        owner_scene(migrated_database, monkeypatch) as first,
        owner_scene(migrated_database, monkeypatch) as second,
    ):
        owners = await _seed(first, 4), await _seed(second, 9)
        for owner in owners:
            await _plans(owner)
        environment = uuid7()
        cases = {(i, family): uuid7() for i in range(8) for family in ALL}
        settings = migrated_database.runtime_settings().model_copy(
            update={"pool_size": 2, "max_overflow": 0}
        )
        runs = []
        for shared in (False, True):
            runtime = create_database_runtime(settings)
            try:
                async with runtime.engine.connect(), runtime.engine.connect():
                    pass
                runs.append(await _burst(runtime, owners, environment, cases, shared))
                pool = runtime.engine.sync_engine.pool
                assert isinstance(pool, QueuePool)
                assert pool.checkedout() == 0
            finally:
                await runtime.dispose()
        study = compare_shared(runs[0], runs[1], Window(DAY, DAY + MIN), timedelta(seconds=1))
        assert (
            study.baseline_peaks[Resource.CONNECTION]
            == study.shared_peaks[Resource.CONNECTION]
            == 2
        )
        assert study.overlapping_requests == {"availability": 8}
        log.info(
            "joint_connection_us=%d",
            study.simultaneous[Resource.CONNECTION] // timedelta.resolution,
        )
        for family, pair in study.native.items():
            assert pair.paired_qualified_delta_ms.measured == 8
            assert pair.outcomes == {(Result.QUALIFIED, Result.QUALIFIED): 8}
            assert pair.lost_on_time == pair.gained_on_time == 0
            log.info("%s delta_ms=%s", family, pair.paired_qualified_delta_ms)
        samples = {"shared availability": study.added["availability"]}
        for name, result in study.native.items():
            samples[f"alone {name}"] = result.baseline
            samples[f"shared {name}"] = result.shared
        for label, load in samples.items():
            assert load.outcomes == {Result.QUALIFIED: 8}
            assert load.largest_owner_share == 0.5
            log.info(
                "%s elapsed_ms=%s to_checkout_ms=%s",
                label,
                load.qualified_ms,
                load.resources[Resource.CONNECTION_WAIT].duration_ms,
            )
        for owner in owners:
            await _run_after_replay(owner)
        await _check_unrelated_events(owners)


async def _run_after_replay(owner: Owner) -> None:
    rows = await routine.RoutineApplication(owner.scenario.factory).list(
        self_person_ref=owner.scenario.ctx.self_person_ref
    )
    assert {row.routine_ref for row in rows} == {owner.recurring, owner.command}


async def _check_unrelated_events(owners: tuple[Owner, Owner]) -> None:
    # Refresh the planner's owner distribution, including an owner with no Events.
    scene = owners[0].scenario
    app = TemporalAuthoringApplication(scene.factory)
    for i in range(32):
        start = DAY + timedelta(days=i + 1)
        await app.create_event(
            self_person_ref=scene.ctx.self_person_ref,
            operation_id=f"load-event-{i}",
            title="Later",
            placement=AbsoluteIntervalPlacement(start, start + MIN * 30),
        )
    with scene.admin() as conn:
        conn.execute("ANALYZE dante.event_expectation")
    await _plans(replace(owners[0], occupied=owners[0].occupied + 32))
    await _plans(owners[1])


@pytest.mark.asyncio
async def test_logout_while_queued_denies_inventory_on_connection_reused_by_another_owner(
    migrated_database: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async with (
        owner_scene(migrated_database, monkeypatch) as first,
        owner_scene(migrated_database, monkeypatch) as second,
    ):
        await materialize_routine(first, DAY.date(), "Occupied", ZONE)
        question = av.Question(av.Window(DAY, DAY + 180 * MIN), 45, ZONE)
        settings = migrated_database.runtime_settings().model_copy(
            update={"pool_size": 1, "max_overflow": 0}
        )
        runtime = create_database_runtime(settings)
        inventory = 0

        @event.listens_for(runtime.engine.sync_engine, "before_cursor_execute")
        def observe(_connection: object, _cursor: object, sql: str, *args: object) -> None:
            nonlocal inventory
            if "dante.list_self_scheduled_occurrences(" in sql:
                inventory += 1

        queued = asyncio.Event()

        async def pending() -> av.AvailabilityEvidence:
            async with runtime.session_factory.begin() as db:
                queued.set()
                return await av.assess(db, first.ctx, question, until=datetime.now(UTC) + MIN)

        pid_query = text("SELECT pg_backend_pid()")
        try:
            async with asyncio.TaskGroup() as group, runtime.session_factory.begin() as holder:
                pid = await holder.scalar(pid_query)
                prior = await av.assess(holder, first.ctx, question, until=datetime.now(UTC) + MIN)
                assert prior.first == av.Window(DAY + 70 * MIN, DAY + 115 * MIN)
                assert inventory == 1
                task = group.create_task(pending())
                await queued.wait()
                assert not task.done()
                with first.admin() as conn:
                    conn.execute("SET LOCAL lock_timeout='1s'")
                    updated = conn.execute(
                        "UPDATE dante.auth_session SET revoked_at=clock_timestamp(),revocation_reason_code='logout' WHERE auth_session_ref=%s",
                        (first.ctx.principal.auth_session_ref,),
                    )
                    assert updated.rowcount == 1
            denied = task.result()
            assert denied.status == av.Status.DENIED
            assert denied.first is None
            assert denied.basis is None
            async with runtime.session_factory.begin() as db:
                assert await db.scalar(pid_query) == pid
                assert not await av.verify(db, first.ctx, prior, until=datetime.now(UTC) + MIN)
                mismatch = replace(second.ctx, self_person_ref=first.ctx.self_person_ref)
                assert (
                    await av.assess(db, mismatch, question, until=datetime.now(UTC) + MIN)
                ).status == av.Status.DENIED
                assert inventory == 1
                current = await av.assess(db, second.ctx, question, until=datetime.now(UTC) + MIN)
                assert current.first == av.Window(DAY, DAY + 45 * MIN)
                assert inventory == 2
        finally:
            await runtime.dispose()
