"""Exercise the actual runtime role and check transaction locality on a reused connection."""

from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi import Response
from sqlalchemy import event, text
from sqlalchemy.engine import Connection
from tests.integration.temporal.test_schedule_create import _context, _seed_self_person
from tests.integration.temporal.test_session_panel import _fake_request

from dante.modules.temporal.activity_edit_snapshot_api import get_activity_edit_snapshot
from dante.modules.temporal.application import TemporalTimelineApplication, TimelinePersistenceError
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.contracts import TimelineWindowQuery
from dante.modules.temporal.resolution_queue_api import list_resolution_queue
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
