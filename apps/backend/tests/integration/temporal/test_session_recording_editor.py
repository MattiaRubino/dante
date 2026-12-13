"""Retrospective Session edits preserve identity, history and main-child bounds."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import Request, Response
from sqlalchemy import text
from tests.integration.temporal.test_activity_quick_authoring_metadata import _seed_self
from tests.integration.temporal.test_schedule_create import _context

from dante.modules.temporal.activity_inspector_api import (
    ActivitySessionAttemptDeleteCommand,
    delete_self_activity_session_attempt,
    get_self_activity_session_impact,
)
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.modules.temporal.session_runtime import (
    SessionApplication,
    SessionEditorConflictError,
    SessionEditorWrite,
    SessionInputError,
    SessionPersistenceError,
)
from dante.platform.database.runtime import create_database_runtime

pytestmark = pytest.mark.postgres


@pytest.mark.asyncio
async def test_editor_records_then_corrects_concluded_sessions_without_reopening_them(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    end = datetime.now(UTC) - timedelta(hours=1)
    start = end - timedelta(hours=2)
    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="editor:create",
            title="Work",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Focus",),
            session_capture_mode="record_and_live",
        )
        activity = created.item.subject_native_ref
        async with runtime.session_factory() as session, session.begin():
            planned = (
                await session.execute(
                    text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
                        :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
                    {"actor": actor, "activity": activity},
                )
            ).scalar_one()
        application = SessionApplication(runtime.session_factory)
        main = await application.write_editor(
            self_person_ref=actor,
            operation_id="editor:main",
            activity_ref=activity,
            planned_schedule_ref=None,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start,
            ended_at=end,
            pause_ranges=[(start + timedelta(minutes=45), start + timedelta(minutes=55))],
        )
        assert not main.open
        replayed_main = await application.write_editor(
            self_person_ref=actor,
            operation_id="editor:main",
            activity_ref=activity,
            planned_schedule_ref=None,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start,
            ended_at=end,
            pause_ranges=[(start + timedelta(minutes=45), start + timedelta(minutes=55))],
        )
        assert replayed_main.replayed
        assert replayed_main.session_ref == main.session_ref
        child = await application.write_editor(
            self_person_ref=actor,
            operation_id="editor:child",
            activity_ref=activity,
            planned_schedule_ref=planned,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start + timedelta(minutes=10),
            ended_at=start + timedelta(minutes=40),
            pause_ranges=[],
        )
        assert child.planned_schedule_ref == planned
        with pytest.raises(SessionEditorConflictError):
            await application.write_editor(
                self_person_ref=actor,
                operation_id="editor:duplicate",
                activity_ref=activity,
                planned_schedule_ref=planned,
                session_ref=None,
                expected_material_state_ref=None,
                started_at=start + timedelta(minutes=10),
                ended_at=start + timedelta(minutes=40),
                pause_ranges=[],
            )
        corrected = await application.write_editor(
            self_person_ref=actor,
            operation_id="editor:correct",
            activity_ref=activity,
            planned_schedule_ref=planned,
            session_ref=child.session_ref,
            expected_material_state_ref=child.timing_material_state_ref,
            started_at=start + timedelta(minutes=12),
            ended_at=start + timedelta(minutes=42),
            pause_ranges=[(start + timedelta(minutes=20), start + timedelta(minutes=25))],
        )
        assert corrected.session_ref == child.session_ref
        assert corrected.timing_material_state_ref != child.timing_material_state_ref
        assert corrected.active_seconds == pytest.approx(25 * 60, abs=1)
        assert (
            await application.get(self_person_ref=actor, session_ref=child.session_ref)
        ).ended_at
        with pytest.raises(SessionEditorConflictError):
            await application.write_editor(
                self_person_ref=actor,
                operation_id="editor:stale",
                activity_ref=activity,
                planned_schedule_ref=planned,
                session_ref=child.session_ref,
                expected_material_state_ref=child.timing_material_state_ref,
                started_at=start + timedelta(minutes=10),
                ended_at=start + timedelta(minutes=40),
                pause_ranges=[],
            )
        with pytest.raises(SessionInputError):
            await application.write_editor(
                self_person_ref=actor,
                operation_id="editor:outside",
                activity_ref=activity,
                planned_schedule_ref=None,
                session_ref=main.session_ref,
                expected_material_state_ref=main.timing_material_state_ref,
                started_at=start + timedelta(minutes=30),
                ended_at=end,
                pause_ranges=[],
            )
        with pytest.raises(SessionInputError, match="già avviata o registrata"):
            await application.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=(),
                not_performed=(None,),
            )
        request = Request(
            {
                "type": "http",
                "app": SimpleNamespace(state=SimpleNamespace(database_runtime=runtime)),
            }
        )
        impact = await get_self_activity_session_impact(
            activity, _context(actor), request, Response()
        )
        await delete_self_activity_session_attempt(
            activity,
            child.session_ref,
            ActivitySessionAttemptDeleteCommand(expected_session_fingerprint=impact.fingerprint),
            _context(actor),
            request,
            Response(),
        )
        assert [
            item.session_ref
            for item in await application.list_for_subject(
                self_person_ref=actor, subject_native_ref=activity
            )
        ] == [main.session_ref]
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_grouped_recording_rolls_back_main_when_child_overlaps_parent_pause(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    end = datetime.now(UTC) - timedelta(hours=2)
    start = end - timedelta(hours=2)
    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="editor-batch:create",
            title="Grouped recording",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Reading",),
            session_capture_mode="record_and_live",
        )
        activity = created.item.subject_native_ref
        async with runtime.session_factory() as session, session.begin():
            planned = (
                await session.execute(
                    text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
                        :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
                    {"actor": actor, "activity": activity},
                )
            ).scalar_one()
        application = SessionApplication(runtime.session_factory)
        main = SessionEditorWrite(
            operation_id="editor-batch:main",
            planned_schedule_ref=None,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start,
            ended_at=end,
            pause_ranges=((start + timedelta(minutes=45), start + timedelta(minutes=60)),),
        )
        invalid_child = SessionEditorWrite(
            operation_id="editor-batch:invalid-child",
            planned_schedule_ref=planned,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start + timedelta(minutes=30),
            ended_at=start + timedelta(minutes=65),
            pause_ranges=(),
        )
        with pytest.raises(SessionInputError):
            await application.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=(invalid_child, main),
            )
        assert not await application.list_for_subject(
            self_person_ref=actor, subject_native_ref=activity
        ), "A failed child must roll back the main, not leave a partial recording."
        valid_child = SessionEditorWrite(
            operation_id="editor-batch:valid-child",
            planned_schedule_ref=planned,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start + timedelta(minutes=10),
            ended_at=start + timedelta(minutes=35),
            pause_ranges=(),
        )
        records = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(valid_child, main),
        )
        assert len(records) == 2
        assert records[0].planned_schedule_ref is None
        assert records[1].planned_schedule_ref == planned
        assert all(not record.open for record in records)
        same = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(main, valid_child),
        )
        assert [record.session_ref for record in same] == [record.session_ref for record in records]
        assert all(record.replayed for record in same)
        assert (
            len(
                await application.list_for_subject(
                    self_person_ref=actor, subject_native_ref=activity
                )
            )
            == 2
        )
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_grouped_editor_records_named_sessions_without_inventing_a_main(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    end = datetime.now(UTC) - timedelta(hours=1)
    start = end - timedelta(hours=1)
    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="editor-independent:create",
            title="Independent sessions",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Independent",),
            session_capture_mode="disabled",
        )
        activity = created.item.subject_native_ref
        async with runtime.session_factory() as session, session.begin():
            planned = (
                await session.execute(
                    text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
                        :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
                    {"actor": actor, "activity": activity},
                )
            ).scalar_one()
        application = SessionApplication(runtime.session_factory)
        result = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(
                SessionEditorWrite(
                    operation_id="editor-independent:record",
                    planned_schedule_ref=planned,
                    session_ref=None,
                    expected_material_state_ref=None,
                    started_at=start,
                    ended_at=end,
                    pause_ranges=(),
                ),
            ),
        )
        assert len(result) == 1
        assert result[0].planned_schedule_ref == planned
        assert not result[0].open
        assert [
            record.planned_schedule_ref
            for record in await application.list_for_subject(
                self_person_ref=actor, subject_native_ref=activity
            )
        ] == [planned]
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_grouped_child_resumes_in_second_main_interval_as_one_attempt(
    migrated_database: Any,
) -> None:
    """A named child may pause across the main gap and resume without a second attempt."""
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    end = datetime.now(UTC) - timedelta(hours=2)
    start = end - timedelta(minutes=75)
    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="editor-multi-parent:create",
            title="Child resumes after main pause",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Reading",),
            session_capture_mode="record_and_live",
        )
        activity = created.item.subject_native_ref
        async with runtime.session_factory() as session, session.begin():
            planned = (
                await session.execute(
                    text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
                        :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
                    {"actor": actor, "activity": activity},
                )
            ).scalar_one()
        main = SessionEditorWrite(
            operation_id="editor-multi-parent:main",
            planned_schedule_ref=None,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start,
            ended_at=end,
            pause_ranges=((start + timedelta(minutes=25), start + timedelta(minutes=35)),),
        )
        child = SessionEditorWrite(
            operation_id="editor-multi-parent:child",
            planned_schedule_ref=planned,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start + timedelta(minutes=5),
            ended_at=start + timedelta(minutes=65),
            pause_ranges=((start + timedelta(minutes=20), start + timedelta(minutes=40)),),
        )
        application = SessionApplication(runtime.session_factory)
        records = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(child, main),
        )
        assert len(records) == 2
        main_record, child_record = records
        assert main_record.planned_schedule_ref is None
        assert child_record.planned_schedule_ref == planned
        assert child_record.paused_seconds == pytest.approx(20 * 60, abs=1)
        assert child_record.active_seconds == pytest.approx(40 * 60, abs=1)
        assert (
            len(
                await application.list_for_subject(
                    self_person_ref=actor, subject_native_ref=activity
                )
            )
            == 2
        )

        correction = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(
                SessionEditorWrite(
                    operation_id="editor-multi-parent:correct-child",
                    planned_schedule_ref=planned,
                    session_ref=child_record.session_ref,
                    expected_material_state_ref=child_record.timing_material_state_ref,
                    started_at=start + timedelta(minutes=6),
                    ended_at=start + timedelta(minutes=65),
                    pause_ranges=((start + timedelta(minutes=20), start + timedelta(minutes=40)),),
                ),
            ),
        )
        assert len(correction) == 1
        assert correction[0].session_ref == child_record.session_ref
        assert correction[0].timing_material_state_ref != child_record.timing_material_state_ref
        assert correction[0].paused_seconds == pytest.approx(20 * 60, abs=1)
        assert (
            len(
                await application.list_for_subject(
                    self_person_ref=actor, subject_native_ref=activity
                )
            )
            == 2
        )
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_grouped_correction_moves_main_and_child_together_without_exposing_an_invalid_final_state(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    start = datetime.now(UTC) - timedelta(hours=6)
    end = start + timedelta(hours=1)
    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="editor-move:create",
            title="Move both actual recordings",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Reading",),
            session_capture_mode="record_and_live",
        )
        activity = created.item.subject_native_ref
        async with runtime.session_factory() as session, session.begin():
            planned = (
                await session.execute(
                    text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
                        :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
                    {"actor": actor, "activity": activity},
                )
            ).scalar_one()
        application = SessionApplication(runtime.session_factory)
        original = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(
                SessionEditorWrite(
                    operation_id="editor-move:main",
                    planned_schedule_ref=None,
                    session_ref=None,
                    expected_material_state_ref=None,
                    started_at=start,
                    ended_at=end,
                    pause_ranges=(),
                ),
                SessionEditorWrite(
                    operation_id="editor-move:child",
                    planned_schedule_ref=planned,
                    session_ref=None,
                    expected_material_state_ref=None,
                    started_at=start + timedelta(minutes=10),
                    ended_at=start + timedelta(minutes=30),
                    pause_ranges=(),
                ),
            ),
        )
        shifted = start + timedelta(hours=2)
        main, child = original
        with pytest.raises(SessionInputError):
            await application.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=(
                    SessionEditorWrite(
                        operation_id="editor-move:main-alone",
                        planned_schedule_ref=None,
                        session_ref=main.session_ref,
                        expected_material_state_ref=main.timing_material_state_ref,
                        started_at=shifted,
                        ended_at=shifted + timedelta(hours=1),
                        pause_ranges=(),
                    ),
                ),
            )
        corrected = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(
                SessionEditorWrite(
                    operation_id="editor-move:main-and-child",
                    planned_schedule_ref=None,
                    session_ref=main.session_ref,
                    expected_material_state_ref=main.timing_material_state_ref,
                    started_at=shifted,
                    ended_at=shifted + timedelta(hours=1),
                    pause_ranges=(),
                ),
                SessionEditorWrite(
                    operation_id="editor-move:child-with-main",
                    planned_schedule_ref=planned,
                    session_ref=child.session_ref,
                    expected_material_state_ref=child.timing_material_state_ref,
                    started_at=shifted + timedelta(minutes=10),
                    ended_at=shifted + timedelta(minutes=30),
                    pause_ranges=(),
                ),
            ),
        )
        assert [row.session_ref for row in corrected] == [
            main.session_ref,
            child.session_ref,
        ]
        assert [row.started_at for row in corrected] == [
            shifted,
            shifted + timedelta(minutes=10),
        ]
        assert (
            len(
                await application.list_for_subject(
                    self_person_ref=actor,
                    subject_native_ref=activity,
                )
            )
            == 2
        )
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_non_performance_cascades_replays_and_never_creates_execution(
    migrated_database: Any,
) -> None:
    """Explicit absence is owner scoped and blocks later fake/live timing."""
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    end = datetime.now(UTC) - timedelta(hours=1)
    start = end - timedelta(hours=1)
    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="not-performed:create",
            title="Not performed",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Focus",),
            session_capture_mode="record_and_live",
        )
        activity = created.item.subject_native_ref
        application = SessionApplication(runtime.session_factory)
        for _ in range(2):
            assert (
                await application.write_editor_batch(
                    self_person_ref=actor,
                    activity_ref=activity,
                    commands=(),
                    not_performed=(None,),
                )
                == ()
            )
        async with runtime.session_factory() as session, session.begin():
            marks = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.list_self_session_not_performed(:actor,:activity)"
                        ),
                        {"actor": actor, "activity": activity},
                    )
                )
                .mappings()
                .all()
            )
            assert len(marks) == 2
            assert sum(mark["planned_schedule_ref"] is None for mark in marks) == 1
            other = (
                await session.execute(
                    text("SELECT * FROM dante.list_self_session_not_performed(:actor,:activity)"),
                    {"actor": activity, "activity": activity},
                )
            ).all()
            assert other == []
        assert (
            await application.list_for_subject(self_person_ref=actor, subject_native_ref=activity)
            == ()
        )
        with pytest.raises((SessionInputError, SessionPersistenceError)):
            await application.write_editor(
                self_person_ref=actor,
                operation_id="not-performed:forbidden-recording",
                activity_ref=activity,
                planned_schedule_ref=None,
                session_ref=None,
                expected_material_state_ref=None,
                started_at=start,
                ended_at=end,
                pause_ranges=(),
            )
        assert (
            await application.list_for_subject(self_person_ref=actor, subject_native_ref=activity)
            == ()
        )
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_correcting_non_performance_keeps_history_and_replay_cannot_clear_a_newer_declaration(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    end = datetime.now(UTC) - timedelta(hours=1)
    start = end - timedelta(hours=1)
    try:
        created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="outcome-correction:create",
            title="Correction",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Child",),
            session_capture_mode="record_and_live",
        )
        activity = created.item.subject_native_ref
        application = SessionApplication(runtime.session_factory)
        await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(),
            not_performed=(None,),
            outcome_operation_id="outcome:mark",
        )
        await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(),
            reopen_not_performed=(None,),
            outcome_operation_id="outcome:reopen",
        )
        async with runtime.session_factory() as session, session.begin():
            assert (
                await session.execute(
                    text("SELECT * FROM dante.list_self_session_not_performed(:actor,:activity)"),
                    {"actor": actor, "activity": activity},
                )
            ).all() == []
        # A later explicit declaration must survive a retry of the older reopen.
        await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(),
            not_performed=(None,),
            outcome_operation_id="outcome:mark-again",
        )
        await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=(),
            reopen_not_performed=(None,),
            outcome_operation_id="outcome:reopen",
        )
        async with runtime.session_factory() as session, session.begin():
            assert (
                len(
                    (
                        await session.execute(
                            text(
                                "SELECT * FROM dante.list_self_session_not_performed(:actor,:activity)"
                            ),
                            {"actor": actor, "activity": activity},
                        )
                    ).all()
                )
                == 2
            )
        # An invalid child-only recording must roll back the preceding main
        # reopening and preserve both explicit outcomes.
        async with runtime.session_factory() as session, session.begin():
            child_ref = (
                await session.execute(
                    text(
                        "SELECT planned_schedule_ref FROM dante.list_self_session_not_performed(:actor,:activity) WHERE planned_schedule_ref IS NOT NULL"
                    ),
                    {"actor": actor, "activity": activity},
                )
            ).scalar_one()
        with pytest.raises(
            (SessionInputError, SessionPersistenceError, SessionEditorConflictError)
        ):
            await application.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                reopen_not_performed=(None,),
                outcome_operation_id="outcome:invalid-child",
                commands=(
                    SessionEditorWrite(
                        operation_id="outcome:invalid-child:record",
                        planned_schedule_ref=child_ref,
                        session_ref=None,
                        expected_material_state_ref=None,
                        started_at=start,
                        ended_at=end,
                        pause_ranges=(),
                    ),
                ),
            )
        async with runtime.session_factory() as session, session.begin():
            assert (
                len(
                    (
                        await session.execute(
                            text(
                                "SELECT * FROM dante.list_self_session_not_performed(:actor,:activity)"
                            ),
                            {"actor": actor, "activity": activity},
                        )
                    ).all()
                )
                == 2
            )
        # Reopening and recording the main are one transaction; children return unresolved.
        views = await application.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            reopen_not_performed=(None,),
            outcome_operation_id="outcome:record",
            commands=(
                SessionEditorWrite(
                    operation_id="outcome:record:main",
                    planned_schedule_ref=None,
                    session_ref=None,
                    expected_material_state_ref=None,
                    started_at=start,
                    ended_at=end,
                    pause_ranges=(),
                ),
            ),
        )
        assert len(views) == 1
        async with runtime.session_factory() as session, session.begin():
            assert (
                await session.execute(
                    text("SELECT * FROM dante.list_self_session_not_performed(:actor,:activity)"),
                    {"actor": actor, "activity": activity},
                )
            ).all() == []
    finally:
        await runtime.dispose()


async def _staged_deletion_fixture(database: Any) -> tuple[Any, ...]:
    """Real main, one real child and a second configured child; no mock writes."""
    actor = _seed_self(database)
    runtime = create_database_runtime(database.runtime_settings())
    end = datetime.now(UTC) - timedelta(hours=1)
    start = end - timedelta(hours=1)
    activity = (
        await TemporalAuthoringApplication(runtime.session_factory).create_activity(
            self_person_ref=actor,
            operation_id="deferred:create",
            title="Deferred recordings",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None, None),
            planned_slice_names=("First", "Second"),
            session_capture_mode="record_and_live",
        )
    ).item.subject_native_ref
    async with runtime.session_factory() as session, session.begin():
        planned = (
            (
                await session.execute(
                    text(
                        "SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(:actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned' ORDER BY presentation_order"
                    ),
                    {"actor": actor, "activity": activity},
                )
            )
            .scalars()
            .all()
        )
    app = SessionApplication(runtime.session_factory)
    main = await app.write_editor(
        self_person_ref=actor,
        operation_id="deferred:main",
        activity_ref=activity,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=start,
        ended_at=end,
        pause_ranges=[],
    )
    child = await app.write_editor(
        self_person_ref=actor,
        operation_id="deferred:child",
        activity_ref=activity,
        planned_schedule_ref=planned[0],
        session_ref=None,
        expected_material_state_ref=None,
        started_at=start,
        ended_at=end,
        pause_ranges=[],
    )
    return runtime, actor, activity, planned, main, child, start, end


async def _recording_hash(runtime: Any, actor: Any, activity: Any) -> str:
    async with runtime.session_factory() as session, session.begin():
        return str(
            await session.scalar(
                text("SELECT dante.get_self_activity_recording_impact_hash(:actor,:activity)"),
                {"actor": actor, "activity": activity},
            )
        )


async def _recording_refs(runtime: Any, actor: Any, activity: Any) -> set[Any]:
    async with runtime.session_factory() as session, session.begin():
        return set(
            (
                await session.execute(
                    text(
                        "SELECT session_ref FROM dante.list_self_subject_sessions(:actor,:activity)"
                    ),
                    {"actor": actor, "activity": activity},
                )
            ).scalars()
        )


@pytest.mark.asyncio
async def test_staged_deletions_rollback_with_invalid_timing_and_replay_without_erasing_new_facts(
    migrated_database: Any,
) -> None:
    from dante.modules.temporal.session_recording_deletion import SessionRecordingDeletions

    runtime, actor, activity, planned, main, child, start, end = await _staged_deletion_fixture(
        migrated_database
    )
    app = SessionApplication(runtime.session_factory)
    try:
        await app.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=[],
            not_performed=[planned[1]],
            outcome_operation_id="deferred:absence",
        )
        changes = SessionRecordingDeletions(
            expected_fingerprint=await _recording_hash(runtime, actor, activity),
            session_refs=[main.session_ref, child.session_ref],
            not_performed=[planned[1]],
        )
        bad = SessionEditorWrite(
            operation_id="deferred:orphan",
            planned_schedule_ref=planned[0],
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start,
            ended_at=end,
            pause_ranges=(),
        )
        with pytest.raises((SessionInputError, SessionEditorConflictError)):
            await app.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=[bad],
                deletions=changes,
                outcome_operation_id="deferred:save",
            )
        assert await _recording_refs(runtime, actor, activity) == {
            main.session_ref,
            child.session_ref,
        }
        async with runtime.session_factory() as session, session.begin():
            marks = (
                (
                    await session.execute(
                        text(
                            "SELECT planned_schedule_ref FROM dante.list_self_session_not_performed(:actor,:activity)"
                        ),
                        {"actor": actor, "activity": activity},
                    )
                )
                .scalars()
                .all()
            )
        assert marks == [planned[1]]
        with pytest.raises(SessionInputError, match="principale"):
            await app.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=[],
                deletions=changes,
                not_performed=[planned[0]],
                outcome_operation_id="deferred:orphan-outcome",
            )
        assert await _recording_refs(runtime, actor, activity) == {
            main.session_ref,
            child.session_ref,
        }

        assert (
            await app.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=[],
                deletions=changes,
                outcome_operation_id="deferred:save",
            )
            == ()
        )
        assert await _recording_refs(runtime, actor, activity) == set()
        replacement = await app.write_editor(
            self_person_ref=actor,
            operation_id="deferred:new-main",
            activity_ref=activity,
            planned_schedule_ref=None,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=start,
            ended_at=end,
            pause_ranges=[],
        )
        # A lost-response retry returns the saved receipt without deleting new history.
        assert (
            await app.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=[],
                deletions=changes,
                outcome_operation_id="deferred:save",
            )
            == ()
        )
        assert await _recording_refs(runtime, actor, activity) == {replacement.session_ref}
        from dante.modules.temporal.session_runtime import SessionOperationReuseError

        with pytest.raises(SessionOperationReuseError):
            await app.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=[],
                deletions=SessionRecordingDeletions(
                    expected_fingerprint=await _recording_hash(runtime, actor, activity),
                    session_refs=[replacement.session_ref],
                ),
                outcome_operation_id="deferred:save",
            )
        assert await _recording_refs(runtime, actor, activity) == {replacement.session_ref}

    finally:
        await runtime.engine.dispose()


@pytest.mark.asyncio
async def test_staged_deletion_rejects_stale_outcomes_foreign_owner_and_remaining_child(
    migrated_database: Any,
) -> None:
    from dante.modules.temporal.session_recording_deletion import SessionRecordingDeletions
    from dante.modules.temporal.session_runtime import SessionNotFoundError

    runtime, actor, activity, planned, main, child, _, _ = await _staged_deletion_fixture(
        migrated_database
    )
    app = SessionApplication(runtime.session_factory)
    try:
        fingerprint = await _recording_hash(runtime, actor, activity)
        changes = SessionRecordingDeletions(
            expected_fingerprint=fingerprint, session_refs=[main.session_ref]
        )
        with pytest.raises(SessionEditorConflictError, match="secondarie"):
            await app.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=[],
                deletions=changes,
                outcome_operation_id="deferred:blocked",
            )
        outsider = _seed_self(migrated_database)
        with pytest.raises(SessionNotFoundError):
            await app.write_editor_batch(
                self_person_ref=outsider,
                activity_ref=activity,
                commands=[],
                deletions=changes,
                outcome_operation_id="deferred:foreign",
            )
        await app.write_editor_batch(
            self_person_ref=actor,
            activity_ref=activity,
            commands=[],
            not_performed=[planned[1]],
            outcome_operation_id="deferred:changed-outcome",
        )
        with pytest.raises(SessionEditorConflictError, match="cambiate"):
            await app.write_editor_batch(
                self_person_ref=actor,
                activity_ref=activity,
                commands=[],
                deletions=SessionRecordingDeletions(
                    expected_fingerprint=fingerprint, session_refs=[child.session_ref]
                ),
                outcome_operation_id="deferred:stale",
            )
        assert await _recording_refs(runtime, actor, activity) == {
            main.session_ref,
            child.session_ref,
        }
    finally:
        await runtime.engine.dispose()
