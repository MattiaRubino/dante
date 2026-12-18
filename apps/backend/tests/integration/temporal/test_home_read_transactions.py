"""Exercise the actual runtime role and check transaction locality on a reused connection."""

from datetime import UTC, date, datetime
from typing import Any

import psycopg
import pytest
from fastapi import Response
from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from tests.integration.temporal.test_schedule_create import _context, _seed_self_person
from tests.integration.temporal.test_session_panel import _fake_request

from dante.modules.temporal.activity_edit_snapshot_api import get_activity_edit_snapshot
from dante.modules.temporal.activity_inspector_api import get_self_activity_session_impact
from dante.modules.temporal.activity_replan_api import (
    ActivityAtomicEditCommand,
    AtomicPlannedName,
    apply_activity_atomic_edit,
)
from dante.modules.temporal.application import TemporalTimelineApplication, TimelinePersistenceError
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.contracts import TimelineWindowQuery
from dante.modules.temporal.reality_objective_api import (
    ActivityObjectiveBatchCommand,
    ObjectiveCreateCommand,
    apply_activity_objective_edits_in_session,
    list_activity_objectives,
)
from dante.modules.temporal.resolution_queue_api import (
    list_home_objective_work,
    list_resolution_queue,
)
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.modules.temporal.session_panel_api import get_session_panel
from dante.platform.database.runtime import create_database_runtime
from dante.platform.http.problem import ProblemError


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_home_projection_jit_is_local_to_each_read(migrated_database: Any) -> None:
    actor = _seed_self_person(migrated_database)
    other = _seed_self_person(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    context = _context(actor)
    request = _fake_request(runtime)
    settings: list[tuple[int, str]] = []
    fail_read = False
    probe = "SELECT pg_backend_pid(), current_setting('jit')"

    def observe(conn: Connection, _cursor: Any, statement: str, *_args: Any) -> None:
        # Observe actual execution, independently of how the setting is applied.
        if "dante." in statement:
            pid, jit = conn.exec_driver_sql(probe).one()
            settings.append((pid, jit))
            if fail_read:
                # Abort an actual PostgreSQL transaction without breaking the connection.
                conn.exec_driver_sql("SELECT 1 / 0")

    async def check_restored() -> None:
        assert set(settings) == {(backend, "off")}
        settings.clear()
        async with runtime.session_factory.begin() as session:
            assert (await session.execute(text(probe))).one() == (backend, "on")

    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="home:planned",
            title="Studio",
            placement=AbsoluteIntervalPlacement(
                starts_at=datetime(2026, 10, 25, 0, 15, tzinfo=UTC),
                ends_at=datetime(2026, 10, 25, 1, 45, tzinfo=UTC),
            ),
            planned_slices=(None,),
            planned_slice_names=("Ripasso",),
            session_capture_mode="live",
        )
        ref = created.item.subject_native_ref
        async with runtime.session_factory.begin() as session:
            await session.execute(text("SET jit = on"))
            backend = await session.scalar(text("SELECT pg_backend_pid()"))
        event.listen(runtime.engine.sync_engine, "before_cursor_execute", observe)
        timeline = TemporalTimelineApplication(runtime.session_factory)
        query = TimelineWindowQuery(
            start_date=date(2026, 10, 25), end_date_exclusive=date(2026, 10, 26)
        )
        window = await timeline.read_window(query=query, context=context)
        assert len(window.items) == 1
        await check_restored()
        await get_session_panel(context, request, Response())
        await check_restored()
        await list_resolution_queue(request, context)
        await check_restored()
        snapshot = await get_activity_edit_snapshot(ref, context, request, Response())
        assert snapshot.activity_ref == ref
        await check_restored()
        impact = await get_self_activity_session_impact(ref, context, request, Response())
        assert impact.activity_ref == ref
        assert impact.attempts == []
        await check_restored()
        with pytest.raises(ProblemError) as foreign:
            await get_self_activity_session_impact(ref, _context(other), request, Response())
        assert foreign.value.status == 404
        await check_restored()
        assert not (await timeline.read_window(query=query, context=_context(other))).items
        await check_restored()
        with pytest.raises(ProblemError) as denied:
            await get_activity_edit_snapshot(ref, _context(other), request, Response())
        assert denied.value.status == 404
        await check_restored()
        fail_read = True
        with pytest.raises(TimelinePersistenceError):
            await timeline.read_window(query=query, context=context)
        await check_restored()
    finally:
        await runtime.dispose()


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_objective_read_plans_restore_jit_after_commit_and_rollback(
    migrated_database: Any,
) -> None:
    actor = _seed_self_person(migrated_database)
    other = _seed_self_person(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    request = _fake_request(runtime)
    context = _context(actor)
    probe = "SELECT pg_backend_pid(), current_setting('jit')"
    observed: list[tuple[int, str]] = []

    def observe(conn: Connection, _cursor: Any, statement: str, *_args: Any) -> None:
        # Watch the projections themselves, including the readback inside a write.
        if (
            "dante.get_self_objective_verification" in statement
            or "WITH self_subject AS" in statement
        ):
            pid, setting = conn.exec_driver_sql(probe).one()
            observed.append((pid, setting))

    async def check_restored(count: int) -> None:
        assert observed == [(backend, "off")] * count
        observed.clear()
        async with runtime.session_factory.begin() as session:
            assert (await session.execute(text(probe))).one() == (backend, "on")

    try:
        start = datetime(2020, 1, 2, 9, tzinfo=UTC)
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="objective:activity",
            title="Studio",
            placement=AbsoluteIntervalPlacement(
                starts_at=start, ends_at=datetime(2020, 1, 2, 10, tzinfo=UTC)
            ),
            planned_slices=(None,),
            planned_slice_names=("Prima",),
        )
        ref = created.item.subject_native_ref
        objective = ObjectiveCreateCommand(
            operation_id="objective:readback",
            label="Lettura",
            result_kind="boolean",
            presentation_order=1,
        )
        async with runtime.session_factory.begin() as session:
            await session.execute(text("SET jit = on"))
            backend = await session.scalar(text("SELECT pg_backend_pid()"))
        event.listen(runtime.engine.sync_engine, "before_cursor_execute", observe)
        async with runtime.session_factory.begin() as session:
            saved = await apply_activity_objective_edits_in_session(
                session,
                actor=actor,
                subject_ref=ref,
                payload=ActivityObjectiveBatchCommand(add=[objective]),
                effective_zone_id=context.effective_zone_id,
            )
        assert [row.label for row in saved] == ["Lettura"]
        await check_restored(1)
        listed = await list_activity_objectives(ref, context, request)
        assert [row.objective_ref for row in listed] == [saved[0].objective_ref]
        assert listed[0].input_opens_at == start
        await check_restored(2)
        initial = await get_activity_edit_snapshot(ref, context, request, Response())
        await check_restored(1)
        planned = next(row for row in initial.schedules if row.role_code == "planned")
        # No Objective batch runs on this path. The final snapshot still resolves
        # verification for each existing Objective and needs its own read policy.
        result = await apply_activity_atomic_edit(
            ref,
            ActivityAtomicEditCommand(
                planned_names=[
                    AtomicPlannedName(
                        schedule_ref=planned.schedule_ref,
                        expected_name="Prima",
                        name="Seconda",
                    )
                ]
            ),
            context,
            request,
            Response(),
        )
        assert [row.objective_ref for row in result.snapshot.objectives] == [saved[0].objective_ref]
        assert any(row.display_name == "Seconda" for row in result.snapshot.schedules)
        await check_restored(1)
        work = await list_home_objective_work(request, context, Response())
        assert [row.objective_ref for row in work] == [saved[0].objective_ref]
        await check_restored(1)
        assert not await list_home_objective_work(request, _context(other), Response())
        await check_restored(1)
        async with runtime.session_factory.begin() as session:
            await apply_activity_objective_edits_in_session(
                session,
                actor=actor,
                subject_ref=ref,
                payload=ActivityObjectiveBatchCommand(),
                effective_zone_id=context.effective_zone_id,
            )
            await session.rollback()
        await check_restored(1)
    finally:
        await runtime.dispose()


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_window_resolves_only_visible_owned_activities_and_batches_roles(
    migrated_database: Any,
) -> None:
    # Observe the real self-scoped functions without relying on elapsed time
    # or a particular join plan. This database belongs to this test only.
    with psycopg.connect(
        **migrated_database.connection_kwargs("postgres", migrated_database.cluster.admin_password),
        autocommit=True,
    ) as conn:
        conn.execute(
            psycopg.sql.SQL("ALTER DATABASE {} SET track_functions TO 'all'").format(
                psycopg.sql.Identifier(migrated_database.name)
            )
        )
    actor = _seed_self_person(migrated_database)
    other = _seed_self_person(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    counts: dict[str, int] = {}

    def observe(conn: Connection, _cursor: Any, statement: str, *_args: Any) -> None:
        if "dante.get_self_activity_schedule_roles" in statement:
            rows = conn.exec_driver_sql(
                "SELECT funcname,calls FROM pg_stat_xact_user_functions WHERE schemaname='dante'"
            )
            counts.update(rows.tuples().all())

    try:
        author = TemporalAuthoringApplication(runtime.session_factory)
        for label, owner, day in (
            ("First", actor, 25),
            ("Second", actor, 25),
            ("Earlier", actor, 24),
            ("Later", actor, 26),
            ("Foreign", other, 25),
        ):
            await author.create_activity(
                self_person_ref=owner,
                operation_id=f"window:{label}",
                title=label,
                placement=AbsoluteIntervalPlacement(
                    starts_at=datetime(2026, 10, day, 9, tzinfo=UTC),
                    ends_at=datetime(2026, 10, day, 10, tzinfo=UTC),
                ),
                planned_slices=(None,),
                planned_slice_names=("Part",),
                session_capture_mode="live",
            )
        event.listen(runtime.engine.sync_engine, "after_cursor_execute", observe)
        result = await TemporalTimelineApplication(runtime.session_factory).read_window(
            query=TimelineWindowQuery(
                start_date=date(2026, 10, 25), end_date_exclusive=date(2026, 10, 26)
            ),
            context=_context(actor),
        )
        assert sorted(item.title for item in result.items) == ["First", "Second"]
        assert counts["get_self_materialized_activity_occurrence"] == 2
        assert counts["get_self_activity_schedule_roles"] == 1
    finally:
        await runtime.dispose()
