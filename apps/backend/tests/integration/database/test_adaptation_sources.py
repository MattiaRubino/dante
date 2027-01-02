"""Real owner reads from Temporal and memory in separate delivery transactions."""

import asyncio
import collections.abc
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid7

import pytest
from sqlalchemy import text
from tests.integration.database.watch_support import Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene
from tests.producer_access import admitted

from dante.modules.chat.adaptation import (
    RecordingGrant,
    Review,
    current_frontier,
    declared,
    describe_recordings,
    recheck,
)
from dante.modules.chat.contracts import ChatChange, ChatPage, ChatSend, ChatWindow
from dante.modules.chat.history import change, window
from dante.modules.chat.recording_plan import Simulation, SimulationGrant, simulate
from dante.modules.chat.service import admit
from dante.modules.intelligence.application.choices import Comparison, Frontier
from dante.modules.intelligence.application.estimates import Cohort, Guidance, Span
from dante.modules.memory.owner import apply, locked, selected_rules
from dante.modules.memory.rules import DeclarationControl, FieldChange, MemoryChange, resolve
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.modules.temporal.session_recording_deletion import SessionRecordingDeletions
from dante.modules.temporal.session_runtime import SessionApplication
from dante.platform.database.references import MaterialStateRef, NativeRef, ScopedRecordRef

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]

START = datetime(2026, 1, 7, 9, tzinfo=UTC)
MIN = timedelta(minutes=1)
END = START + 60 * MIN
DAY = timedelta(days=1)


async def create(
    s: Scenario,
    op: str,
    start: datetime = START,
    *,
    parts: tuple[str, ...] = ("Part",),
    length: int = 60,
) -> NativeRef:
    result = await TemporalAuthoringApplication(s.factory).create_activity(
        self_person_ref=s.ctx.self_person_ref,
        operation_id=op,
        title="Focus",
        placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=start + length * MIN),
        planned_slices=(None,) * len(parts),
        planned_slice_names=parts,
        session_capture_mode="record_and_live",
    )
    return result.item.subject_native_ref


def review(s: Scenario, *refs: NativeRef) -> Review:
    cohort = Cohort(
        s.ctx.self_person_ref,
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        s.ctx.effective_zone_id,
        Span(START - DAY, END + DAY),
    )
    return Review(cohort, tuple((ref, START) for ref in refs), datetime.now(UTC) + DAY)


async def permit(s: Scenario, request: Review) -> RecordingGrant:
    """Simulate a separate owner decision over the exact request and current generation."""
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        return RecordingGrant(
            uuid7(),
            owner.account_ref,
            s.ctx.principal.auth_session_ref,
            owner.memory_generation,
            3600,
            request,
        )


async def test_origins_track_native_receipts_without_exposing_other_recordings(
    scene: Scenario,
) -> None:
    from dante.modules.temporal.recording_evidence import recordings

    actor = scene.ctx.self_person_ref
    timer = await create(scene, "capture:live", parts=())
    manual = await create(scene, "capture:retro", start=START + DAY, parts=())
    sessions = SessionApplication(scene.factory)
    recorded = await sessions.record_manual(
        self_person_ref=actor,
        operation_id="capture:input",
        activity_ref=manual,
        started_at=START,
        ended_at=END,
    )
    started = await sessions.start(
        self_person_ref=actor,
        operation_id="capture:begin",
        subject_kind="activity",
        subject_native_ref=timer,
    )
    request = review(scene, timer, manual)
    request = replace(
        request, cohort=replace(request.cohort, window=Span(START - DAY, started.started_at + DAY))
    )
    grant = await permit(scene, request)
    async with scene.factory.begin() as db:
        plain = await recordings(db, scene.ctx, frozenset({timer, manual}))
        assert not plain.origins
        from sqlalchemy import event

        reads: list[str] = []

        def observe(_conn: object, _cursor: object, statement: str, *_: object) -> None:
            if "list_self_activity_estimate_attempts" in statement:
                reads.append(statement)

        connection = (await db.connection()).sync_connection
        event.listen(connection, "before_cursor_execute", observe)
        try:
            projected = await recordings(
                db, scene.ctx, frozenset({timer, manual}), include_origins=True
            )
        finally:
            event.remove(connection, "before_cursor_execute", observe)
        assert len(reads) == 1
        assert replace(projected, origins=()) == plain
        initial = await describe_recordings(db, scene.ctx, request, grant=grant)
        assert initial.result.opened == 1
        assert initial.result.observed == 1
        assert {(o.session, o.capture, o.corrected) for o in initial.basis.origins} == {
            (started.session_ref, "timer", False),
            (recorded.session_ref, "manual", False),
        }
        query = text(
            "SELECT session_ref FROM dante.list_self_activity_estimate_attempts(:actor,:ref)"
        )
        assert (await db.scalars(query, {"actor": uuid7(), "ref": timer})).all() == []
        assert (await db.scalars(query, {"actor": actor, "ref": timer})).all() == [
            started.session_ref
        ]
        for table in (
            "session_editor_operation",
            "session_start_operation",
            "session_manual_record_operation",
        ):
            assert not await db.scalar(
                text("SELECT has_table_privilege('dante_runtime', :name, 'SELECT')"),
                {"name": "dante." + table},
            )
    stopped = await sessions.end(
        self_person_ref=actor,
        operation_id="capture:stop",
        session_ref=started.session_ref,
        expected_material_state_ref=started.timing_material_state_ref,
    )
    async with scene.factory.begin() as db:
        assert await recheck(db, scene.ctx, initial, grant) is None
        complete = await describe_recordings(db, scene.ctx, request, grant=grant)
        assert complete.result.observed == 2
        current = next(o for o in complete.basis.origins if o.session == started.session_ref)
        assert current.revision == stopped.timing_material_state_ref
        assert current.capture == "timer"
        assert not current.corrected
    for index, item in enumerate((stopped, recorded)):
        await sessions.write_editor(
            self_person_ref=actor,
            operation_id=f"capture:edit:{index}",
            activity_ref=item.subject_native_ref,
            planned_schedule_ref=None,
            session_ref=item.session_ref,
            expected_material_state_ref=item.timing_material_state_ref,
            started_at=START,
            ended_at=END,
            pause_ranges=[],
        )
    async with scene.factory.begin() as db:
        assert await recheck(db, scene.ctx, complete, grant) is None
        changed = await describe_recordings(db, scene.ctx, request, grant=grant)
        assert {(o.session, o.capture, o.corrected) for o in changed.basis.origins} == {
            (started.session_ref, "timer", True),
            (recorded.session_ref, "manual", True),
        }
        assert changed.result.observed == 2
        assert changed.result.active == 60
        assert changed.result.typical == 60
        assert {ref for ref, _ in changed.result.lineage} == {timer, manual}
        assert {
            (item.root, item.kind.value, item.corrected)
            for _, items in changed.result.lineage
            for item in items
        } == {(started.session_ref, "timer", True), (recorded.session_ref, "manual", True)}
        assert await recheck(db, scene.ctx, changed, grant) is not None


async def test_real_correction_replaces_paused_duration_and_stop_blocks_delivery(
    scene: Scenario,
) -> None:
    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "measure:main")
    request = review(s, ref)
    sessions = SessionApplication(s.factory)
    grant = await permit(s, request)
    async with s.factory.begin() as db:
        initial = await describe_recordings(db, s.ctx, request, grant=grant)
        assert initial.result.observed == 0
        assert initial.result.missing == 1
        planned = await db.scalar(
            text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
            :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
            {"actor": actor, "activity": ref},
        )
        assert planned is not None
    main = await sessions.write_editor(
        self_person_ref=actor,
        operation_id="m:record",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[(START + 35 * MIN, START + 45 * MIN)],
    )
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="m:child",
        activity_ref=ref,
        planned_schedule_ref=ScopedRecordRef(planned),
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=START + 20 * MIN,
        pause_ranges=[],
    )
    async with s.factory.begin() as db:
        assert await recheck(db, s.ctx, initial, grant) is None
        before = await describe_recordings(db, s.ctx, request, grant=grant)
        assert before.result.active == 50
        assert before.result.occupied == 60
        assert before.result.observed == 1
        assert before.result.coverage is None

        assert len(before.basis.origins) == 2
        assert {(item.capture, item.corrected) for item in before.basis.origins} == {
            ("manual", False)
        }
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="m:correct",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=main.session_ref,
        expected_material_state_ref=main.timing_material_state_ref,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    async with s.factory.begin() as db:
        assert await recheck(db, s.ctx, before, grant) is None
        after = await describe_recordings(db, s.ctx, request, grant=grant)
        assert after.result.typical == 60

        assert {item.session for item in after.basis.origins} == {
            item.session for item in before.basis.origins
        }
        assert {item.session for item in after.basis.origins if item.corrected} == {
            main.session_ref
        }
        assert all(item.capture == "manual" for item in after.basis.origins)
        assert not {item.revision for item in after.basis.origins} & {
            main.timing_material_state_ref
        }
        assert (
            await recheck(db, s.ctx, replace(after, basis=replace(after.basis, origins=())), grant)
            is None
        )
    async with s.factory.begin() as db:
        assert await recheck(db, s.ctx, after, grant) is not None
        assert await recheck(db, s.ctx, after, None) is None
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
            ),
            datetime.now(UTC),
        )
    async with s.factory.begin() as db:
        assert await recheck(db, s.ctx, after, grant) is None
        with pytest.raises(PermissionError):
            await describe_recordings(db, s.ctx, request, grant=grant)


@pytest.mark.parametrize("parts", [("Part",), ("A", "B", "C")])
async def test_cascaded_skip_counts_once_and_explicit_memory_is_independent(
    scene: Scenario,
    parts: tuple[str, ...],
) -> None:
    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "measure:skip", parts=parts)
    request = review(s, ref)
    await SessionApplication(s.factory).write_editor_batch(
        self_person_ref=actor, activity_ref=ref, commands=(), not_performed=(None,)
    )
    now = datetime.now(UTC)
    async with s.factory.begin() as db:
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(),
                action="EDIT",
                target=ref,
                expected=None,
                zone=s.ctx.effective_zone_id,
                changes=(
                    FieldChange(weekly=False, dimension="minutes", operation="SET", minutes=35),
                ),
            ),
            now,
        )
    grant = await permit(s, request)
    async with s.factory.begin() as db:
        view = await describe_recordings(db, s.ctx, request, grant=grant)
        marks = list(
            await db.scalars(
                text("""
            SELECT planned_schedule_ref FROM dante.list_self_session_not_performed(:actor)
            WHERE activity_ref=:activity"""),
                {"actor": actor, "activity": ref},
            )
        )
        assert marks.count(None) == 1
        assert len(set(marks)) == 1 + len(parts)
        assert view.result.not_performed == 1
        assert view.result.interrupted == 0
        assert view.result.observed == 0
        assert view.result.typical is None
        owner = await locked(db, s.ctx)
        rule = resolve(await selected_rules(db, owner, [ref], now), now, now)
        assert declared(rule).minutes == 35
        assert declared(rule, Guidance(25)).minutes == 25
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(),
                action="DECLARATION",
                expected=owner.memory_revision,
                zone=s.ctx.effective_zone_id,
                control=DeclarationControl(operation="REJECT_PERIODS"),
            ),
            datetime.now(UTC),
        )
    refreshed = await permit(s, request)
    async with s.factory.begin() as db:
        comparison = Comparison(
            actor, uuid7(), uuid7(), uuid7(), uuid7(), ("am", "pm"), activity=ref
        )
        assert (
            await current_frontier(
                db, s.ctx, Frontier(comparison, uuid7(), uuid7(), 1, True, START)
            )
            is None
        )
        assert await recheck(db, s.ctx, view, grant) is None
        assert (
            await describe_recordings(db, s.ctx, request, grant=refreshed)
        ).result.not_performed == 1
        # A separate grant cannot substitute for Temporal's own ownership checks.
        for invalid in (
            replace(request, cohort=replace(request.cohort, subject=uuid7())),
            replace(request, opportunities=((uuid7(), START),)),
        ):
            with pytest.raises(PermissionError):
                await describe_recordings(
                    db, s.ctx, invalid, grant=replace(refreshed, request=invalid)
                )


@pytest.mark.parametrize("operation", ["pause", "delete"])
async def test_deferred_count_drops_stale_inputs_before_delivery(
    scene: Scenario,
    operation: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.chat import adaptation
    from dante.modules.chat.contracts import ChatChange, ChatWindow
    from dante.modules.chat.history import change, window
    from dante.modules.memory.api import MemoryQuery, page

    s = scene
    ref = await create(s, "measure:deferred")
    request = review(s, ref)
    now = datetime.now(UTC)
    async with s.factory.begin() as db:
        initial = await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(),
                action="EDIT",
                target=ref,
                expected=None,
                zone=s.ctx.effective_zone_id,
                changes=(
                    FieldChange(weekly=False, dimension="minutes", operation="SET", minutes=35),
                ),
            ),
            now,
        )
    grant = await permit(s, request)
    started, release = asyncio.Event(), asyncio.Event()

    async def worker() -> bool:
        async with s.factory.begin() as db:
            prior = await describe_recordings(db, s.ctx, request, grant=grant)
        started.set()
        await release.wait()
        async with s.factory.begin() as db:
            return await recheck(db, s.ctx, prior, grant) is not None

    def forbidden(*args: object) -> None:
        pytest.fail("stale worker read the old population")

    pending = asyncio.create_task(worker())
    try:
        await asyncio.wait_for(started.wait(), 5)
        if operation == "delete":
            async with s.factory.begin() as db:
                chat = await window(db, s.ctx.principal.account_ref, ChatWindow(id=s.chat))
                await change(
                    db,
                    s.ctx.principal.account_ref,
                    ChatChange(
                        id=s.chat, action="delete", revision=chat.item.revision, turn=chat.head
                    ),
                )
        else:
            expected = initial.current
            for action in ("PAUSE", "FORGET", "RESUME"):
                async with s.factory.begin() as db:
                    if action == "FORGET":
                        result = await page(db, s.ctx, MemoryQuery(), now)
                        assert result.paused
                        assert result.entries[0].fields[0].minutes == 35
                    cmd = MemoryChange.model_validate(
                        {
                            "request": uuid7(),
                            "action": action,
                            "expected": expected,
                            "zone": s.ctx.effective_zone_id,
                            "target": ref if action == "FORGET" else None,
                            "confirm_erasure": action == "FORGET",
                        }
                    )
                    expected = (await apply(db, s.ctx, cmd, now)).current
        monkeypatch.setattr(adaptation, "recordings", forbidden)
    finally:
        release.set()
    assert not await pending
    async with s.factory.begin() as db:
        final = await page(db, s.ctx, MemoryQuery(), now)
        assert not final.paused
        assert bool(final.entries) == (operation == "delete")


async def test_resume_cannot_revive_old_order_or_grant_an_unapproved_family(
    scene: Scenario,
) -> None:
    s = scene
    query = Comparison(s.ctx.self_person_ref, uuid7(), uuid7(), uuid7(), uuid7(), ("am", "pm"))
    controls = Frontier(query, uuid7(), uuid7(), 1, True, START)
    async with s.factory.begin() as db:
        assert await current_frontier(db, s.ctx, None) is None
        before = await current_frontier(db, s.ctx, controls)
        assert before is not None
    async with s.factory.begin() as db:
        paused = await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
            ),
            datetime.now(UTC),
        )
    async with s.factory.begin() as db:
        assert await current_frontier(db, s.ctx, controls) is None
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(),
                action="RESUME",
                expected=paused.current,
                zone=s.ctx.effective_zone_id,
            ),
            datetime.now(UTC),
        )
    async with s.factory.begin() as db:
        after = await current_frontier(db, s.ctx, controls)
        assert after is not None
        assert after != before
        # A previously bound permission is not a request for a fresh one.
        assert await current_frontier(db, s.ctx, before) is None
        assert await current_frontier(db, s.ctx, replace(controls, permitted=False)) is None
        assert (
            await current_frontier(
                db, s.ctx, replace(controls, comparison=replace(query, subject=uuid7()))
            )
            is None
        )


async def ask_time(s: Scenario, key: UUID, question: str, parent: UUID | None = None) -> None:
    async with s.factory.begin() as db:
        receipt, job = await admit(
            db,
            s.ctx.principal,
            ChatSend(id=key, request=uuid7(), question=question, head=parent, parent=parent),
            3600,
            identity=s.ctx,
        )
        assert job is None
        assert receipt.turn


async def time_window(s: Scenario, key: UUID, *, statements: list[str] | None = None) -> ChatPage:
    from sqlalchemy import event

    async with s.factory.begin() as db:
        if statements is not None:
            # This connection is scoped to this projection. No values or
            # credentials are collected, only the SQL sent by the reader.
            def track(_connection: object, _cursor: object, statement: str, *_args: object) -> None:
                statements.append(statement)

            event.listen((await db.connection()).sync_connection, "before_cursor_execute", track)
        return await window(
            db,
            s.ctx.principal.account_ref,
            ChatWindow(id=key),
            session=s.ctx.principal.auth_session_ref,
            ctx=s.ctx,
            idle=3600,
        )


async def test_midnight_pause_splits_active_time_without_a_second_attempt(scene: Scenario) -> None:
    from dante.modules.chat.activity_time import elapsed
    from dante.modules.temporal.recording_evidence import (
        RecordingPage,
        measure,
        measure_pages,
        recordings,
    )
    from dante.platform.time import local_day_utc_bounds

    left, edge = local_day_utc_bounds(START.date(), scene.ctx.effective_zone_id)
    following, right = local_day_utc_bounds((START + DAY).date(), scene.ctx.effective_zone_id)
    assert following == edge
    ref = await create(scene, "measure:midnight", edge - 10 * MIN)
    attempt = await SessionApplication(scene.factory).write_editor(
        self_person_ref=scene.ctx.self_person_ref,
        operation_id="m:midnight",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=edge - 10 * MIN,
        ended_at=edge + 20 * MIN,
        pause_ranges=[(edge - 5 * MIN, edge + 5 * MIN)],
    )
    async with scene.factory.begin() as db:
        first = await recordings(db, scene.ctx, frozenset({ref}))
        second = await recordings(db, scene.ctx, frozenset({ref}))
    assert [r.session for r in first.attempts[ref]] == [attempt.session_ref]
    assert elapsed(measure(first, left, edge, right).intervals) == (5, 0)
    assert elapsed(measure(second, edge, right, right).intervals) == (15, 0)
    total = measure_pages(
        (RecordingPage(left, edge, first), RecordingPage(edge, right, second)), left, right, right
    )
    assert elapsed(total.intervals) == (20, 0)
    assert total.closed == 1
    assert not total.opened
    assert total == measure(first, left, right, right)


async def test_recorded_activity_delivery_needs_the_live_session_projection(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import date
    from unittest.mock import AsyncMock

    from dante.modules.chat import activity_time
    from dante.modules.chat.access import private_read
    from dante.modules.intelligence.application.private_read import ReadOperation

    s = scene
    ref = await create(s, "read:bound")
    await SessionApplication(s.factory).record_manual(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="read:measurement",
        activity_ref=ref,
        started_at=START,
        ended_at=END,
    )
    turn = uuid7()
    async with (
        s.factory.begin() as db,
        private_read(db, s.ctx, 3600, turn, ReadOperation.SESSIONS) as grant,
    ):
        selected = await activity_time.resolve(db, s.ctx, date(2026, 1, 1), "Focus")
        assert selected
        assert selected.chosen == ref
        now = datetime.now(UTC)
        label, options = await activity_time.project(
            db, s.ctx, selected, True, now, work=turn, access=grant
        )
        assert "60 min 0 s" in label
        assert options is None
        for as_of in (END + DAY, now + DAY):
            answer, _ = await activity_time.project(
                db, s.ctx, selected, True, as_of, work=turn, access=grant
            )
            assert answer == label
        for key in (
            turn,
            s.ctx.self_person_ref,
            s.ctx.principal.account_ref,
            ref,
            s.ctx.principal.auth_session_ref,
        ):
            assert str(key) not in label
        forbidden = AsyncMock(side_effect=AssertionError("not a session read"))
        monkeypatch.setattr(activity_time, "lock_roots", forbidden)
        request = grant.request
        for altered in (
            replace(request, work=uuid7()),
            replace(request, session=uuid7()),
            replace(request, subject=uuid7()),
            replace(request, recipient=uuid7()),
            replace(request, account=uuid7()),
            replace(request, operation=ReadOperation.EVENTS),
            replace(request, destination="model"),
            replace(request, purpose="other"),
            replace(request, policy_revision=2),
        ):
            assert await activity_time.project(
                db, s.ctx, selected, True, now, work=turn, access=replace(grant, request=altered)
            ) == (activity_time.unavailable(True), None)
        for denied in (
            replace(grant, valid_until=now),
            replace(grant, sources=()),
            replace(grant, evaluated_at=now + DAY),
        ):
            assert await activity_time.project(
                db, s.ctx, selected, True, now, work=turn, access=denied
            ) == (activity_time.unavailable(True), None)
        forbidden.assert_not_called()


async def test_named_activity_time_choices_correction_and_withdrawal(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "measure:a", length=45)
    await create(s, "measure:b", START + DAY)
    async with owner_scene(s.db, monkeypatch) as other:
        await create(other, "measure:c", START + 2 * DAY)
    sessions = SessionApplication(s.factory)
    async with s.factory.begin() as db:
        planned = await db.scalar(
            text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
            :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
            {"actor": actor, "activity": ref},
        )
        assert planned is not None
    main = await sessions.write_editor(
        self_person_ref=actor,
        operation_id="m:main",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=START + 45 * MIN,
        pause_ranges=[(START + 15 * MIN, START + 25 * MIN)],
    )
    child = await sessions.write_editor(
        self_person_ref=actor,
        operation_id="m:part",
        activity_ref=ref,
        planned_schedule_ref=ScopedRecordRef(planned),
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=START + 12 * MIN,
        pause_ranges=[],
    )
    month = uuid7()
    await ask_time(s, month, "Quanto tempo ho registrato a gennaio 2026?")
    monthly = await time_window(s, month)
    assert "35 min 0 s" in (monthly.turns[-1].answer or "")
    assert "2 sessioni concluse" in (monthly.turns[-1].answer or "")
    from dante.modules.chat.activity_time import unavailable

    async with s.factory.begin() as db:
        history = await window(db, s.ctx.principal.account_ref, ChatWindow(id=month))
        assert history.turns[-1].answer == unavailable(True)
        wrong = await window(
            db,
            s.ctx.principal.account_ref,
            ChatWindow(id=month),
            ctx=s.ctx,
            session=uuid7(),
            idle=3600,
        )
        assert wrong.turns[-1].answer == unavailable(True)
    question = "Quanto tempo ho registrato per Focus a gennaio 2026?"
    key = uuid7()
    await ask_time(s, key, question)
    page = await time_window(s, key)
    choices = page.turns[-1].activity_options
    assert choices == ["2026-01-07 · 10:00", "2026-01-08 · 10:00"]
    assert "min" not in (page.turns[-1].answer or "")
    await ask_time(s, key, choices[0], page.head)
    page = await time_window(s, key)
    assert "35 min" in (page.turns[-1].answer or "")
    assert not any(t.activity_options for t in page.turns)
    from dante.modules.chat.activity_time import elapsed
    from dante.modules.temporal.recording_evidence import RecordingPage, measure_pages, recordings

    # Native parent (45 min minus a 10 min pause) and its 12 min child
    # are read again under one owner lock. Vary only the page boundaries.
    async with s.factory.begin() as db:
        left_cut = await recordings(db, s.ctx, frozenset({ref}))
        right_cut = await recordings(db, s.ctx, frozenset({ref}))
    assert {attempt.session for attempt in left_cut.attempts[ref]} == {
        main.session_ref,
        child.session_ref,
    }
    by_session = {r.session: r for r in left_cut.attempts[ref]}
    principal = by_session[main.session_ref]
    component = by_session[child.session_ref]
    assert principal.schedule is None
    assert principal.end == principal.start + 45 * MIN
    assert elapsed(principal.active) == (35, 0)
    assert component.schedule == planned
    assert elapsed(component.active) == (12, 0)
    request = review(s, ref)
    grant = await permit(s, request)
    async with s.factory.begin() as db:
        report = await describe_recordings(db, s.ctx, request, grant=grant)
        assert report.result.active == 35
        assert report.result.occupied == 45
        assert report.result.observed == 1
    for split in (1, 5, 10, 12, 15, 20, 25, 35, 45, 59):
        edge = START + split * MIN
        front = RecordingPage(START, edge, left_cut)
        back = RecordingPage(edge, END, right_cut)
        total = measure_pages((front, back), START, END, END)
        assert total.closed == 2
        assert total.opened == 0
        assert elapsed(total.intervals) == (35, 0)
        for incomplete in ((front,), (back,), (back, front), (front, front, back)):
            with pytest.raises(ValueError, match="incomplete recording coverage"):
                measure_pages(incomplete, START, END, END)
    front = RecordingPage(START, START + 5 * MIN, left_cut)
    back = RecordingPage(START + 5 * MIN, END, right_cut)
    foreign = replace(right_cut, root=replace(right_cut.root, person=uuid7()))
    with pytest.raises(ValueError, match="changed recording basis"):
        measure_pages((front, replace(back, cut=foreign)), START, END, END)
    inconsistent = replace(
        right_cut, attempts={ref: [replace(right_cut.attempts[ref][0], revision=uuid7())]}
    )
    with pytest.raises(ValueError, match="conflicting attempt"):
        measure_pages((front, replace(back, cut=inconsistent)), START, END, END)
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="m:fix",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=main.session_ref,
        expected_material_state_ref=main.timing_material_state_ref,
        started_at=START,
        ended_at=START + 45 * MIN,
        pause_ranges=[(START + 15 * MIN, START + 20 * MIN)],
    )
    page = await time_window(s, key)
    assert "40 min" in (page.turns[-1].answer or "")
    monthly = await time_window(s, month)
    assert "40 min 0 s" in (monthly.turns[-1].answer or "")
    async with s.factory.begin() as db:
        changed_cut = await recordings(db, s.ctx, frozenset({ref}))
    with pytest.raises(ValueError, match="changed recording basis"):
        measure_pages((front, replace(back, cut=changed_cut)), START, END, END)
    # An activity selected among homonyms stays scoped after a period correction.
    await ask_time(s, key, "Correggi il totale a febbraio", page.head)
    page = await time_window(s, key)
    assert "Nessuna sessione" in (page.turns[-1].answer or "")
    await ask_time(s, key, "Il totale però era di gennaio", page.head)
    page = await time_window(s, key)
    assert "40 min" in (page.turns[-1].answer or "")
    assert not page.turns[-1].activity_options
    async with s.factory.begin() as db:
        await change(
            db,
            s.ctx.principal.account_ref,
            ChatChange(id=key, action="delete", revision=page.item.revision, turn=page.head),
        )
    for day, expected in (("08", "Nessuna sessione"), ("07", "40 min")):
        key = uuid7()
        await ask_time(s, key, question)
        page = await time_window(s, key)
        async with s.factory.begin() as db:
            await change(
                db,
                s.ctx.principal.account_ref,
                ChatChange(id=key, action="isolate", revision=page.item.revision),
            )
        await ask_time(s, key, "quella", page.head)
        page = await time_window(s, key)
        assert page.item.isolated
        assert page.turns[-1].activity_options == choices
        await ask_time(s, key, f"quella del {day} gennaio alle 10", page.head)
        page = await time_window(s, key)
        assert expected in (page.turns[-1].answer or "")
    async with s.factory.begin() as db:
        fingerprint = await db.scalar(
            text("SELECT dante.get_self_activity_recording_impact_hash(:actor,:ref)"),
            {"actor": actor, "ref": ref},
        )
        assert fingerprint is not None
    await sessions.write_editor_batch(
        self_person_ref=actor,
        activity_ref=ref,
        commands=(),
        outcome_operation_id="m:withdraw",
        deletions=SessionRecordingDeletions(
            expected_fingerprint=fingerprint, session_refs=[main.session_ref, child.session_ref]
        ),
    )
    page = await time_window(s, key)
    assert "Nessuna sessione" in (page.turns[-1].answer or "")
    assert "40 min" not in page.model_dump_json()
    monthly = await time_window(s, month)
    assert "0 min 0 s" in (monthly.turns[-1].answer or "")
    assert "40 min" not in monthly.model_dump_json()
    await ask_time(s, month, "Correggi il totale a febbraio", monthly.head)
    recent = await time_window(s, month)
    assert recent.turns[-2].answer == unavailable(True)
    assert "2026-02" in (recent.turns[-1].answer or "")


async def test_named_activity_never_uses_an_obsolete_choice_or_an_unrelated_total(
    scene: Scenario,
) -> None:
    s = scene
    key = uuid7()
    question = "Quanto tempo ho registrato per Focus a gennaio?"
    await create(s, "measure:single")
    await ask_time(s, key, question)
    page = await time_window(s, key)
    assert "anno" in (page.turns[-1].answer or "")
    await ask_time(s, key, "2026", page.head)
    page = await time_window(s, key)
    assert "Nessuna sessione" in (page.turns[-1].answer or "")
    await create(s, "measure:second", START + DAY)
    page = await time_window(s, key)
    assert "Non posso verificare" in (page.turns[-1].answer or "")
    await ask_time(s, key, question[:-1] + " 2026?", page.head)
    page = await time_window(s, key)
    options = page.turns[-1].activity_options
    assert options
    # Changing the period cannot pick one of two equal titles.
    await ask_time(s, key, "Correggi il totale a febbraio", page.head)
    page = await time_window(s, key)
    assert page.turns[-1].activity_options == options
    assert "min" not in (page.turns[-1].answer or "")
    await ask_time(s, key, "il 9 gennaio alle 11", page.head)
    page = await time_window(s, key)
    assert page.turns[-1].activity_options == options
    await create(s, "measure:third", START + 2 * DAY)
    await ask_time(s, key, options[0], page.head)
    page = await time_window(s, key)
    assert "Non posso verificare" in (page.turns[-1].answer or "")
    assert not page.turns[-1].activity_options


async def _check_local_report_budget(
    s: Scenario, patch: pytest.MonkeyPatch, question: str, expected: str
) -> None:
    from dante.modules.chat import service
    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.contracts.model_access import ConversationExchange
    from dante.platform.database.mappings.chat import ChatTurnRow

    # Measure the actual serialized envelopes without sending anything.
    # An external explanation would have to keep the limitations as well.
    models = {route.model for route in home_gateway.catalogue()}

    def sizes(value: str) -> list[int]:
        pair = ConversationExchange(1, question, value)
        return [
            home_gateway.route_size(model, "Spiegami il risultato", (pair,)) for model in models
        ]

    number_only = max(sizes("1080 min"))
    whole = sizes(expected)
    assert number_only < min(whole)

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("A numeric report must not delegate to dialogue")

    with patch.context() as local:
        local.setattr(home_gateway, "available", lambda: True)
        local.setattr(service, "prepare", unexpected)
        for limit in (number_only, min(whole) - 1, max(whole)):
            local.setattr(home_gateway, "LIMITS", replace(home_gateway.LIMITS, input_bytes=limit))
            key = uuid7()
            await ask_time(s, key, question)
            answer = await time_window(s, key)
            assert answer.turns[-1].answer == expected
            async with s.factory.begin() as db:
                row = await db.get(ChatTurnRow, answer.head)
                assert row
                assert "1080" not in (row.answer or "")
                assert not await db.scalar(text("SELECT count(*) FROM dante.chat_attempt"))


def _closed_window(request: Review, *members: UUID) -> Review:
    from dante.modules.intelligence.application.evidence import EvidenceBundle, SourceSlice
    from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee

    source = SourceSlice(uuid7(), b"set", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True)
    ids = frozenset(members)
    proof = EvidenceBundle(request.cohort.revision, (source,), ids, frozenset(), ids, frozenset())
    return replace(request, population=proof)


async def _simulation_permit(s: Scenario, request: Review) -> SimulationGrant:
    from dante.modules.temporal.availability import Window
    from dante.modules.temporal.course_plan import Problem

    at = request.cohort.window.end + DAY
    problem = Problem(
        uuid7(),
        s.ctx.self_person_ref,
        request.cohort.method,
        uuid7(),
        s.ctx.effective_zone_id,
        (Window(at, at + 150 * MIN),),
        120,
        5,
        120,
        10,
        complete=True,
    )
    return SimulationGrant(uuid7(), uuid7(), await permit(s, request), problem)


async def test_recording_population_gap_withholds_total_and_plan(scene: Scenario) -> None:
    s = scene
    ref = await create(s, "measure:population")
    await SessionApplication(s.factory).write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="m:recorded",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    request = _closed_window(review(s, ref), ref)
    proof = request.population
    assert proof
    (source,) = proof.sources
    for incomplete in (
        replace(proof, required=proof.required | {uuid7()}),
        replace(proof, sources=(source, replace(source, revision=b"new-cut"))),
        replace(proof, sources=(replace(source, allow_count=False),)),
    ):
        limited = replace(request, population=incomplete)
        grant = await _simulation_permit(s, limited)
        async with s.factory.begin() as db:
            view = await describe_recordings(db, s.ctx, limited, grant=grant.recordings)
            assert view.result.active == 60
            assert view.result.expected is None
            assert view.result.coverage is None
        async with s.factory.begin() as db:
            current = await recheck(db, s.ctx, view, grant.recordings)
            assert current
            assert current.completions == (1, None)

        async def authorize(current_grant: SimulationGrant = grant) -> SimulationGrant:
            return current_grant

        assert await simulate(s.factory, s.ctx, authorize, seconds=3) is None


async def test_revise_active_minute_simulation_under_current_authority(scene: Scenario) -> None:

    s = scene
    ref = await create(s, "measure:revision")
    request = _closed_window(review(s, ref), ref)
    grant = await _simulation_permit(s, request)
    sessions = SessionApplication(s.factory)
    attempt = await sessions.write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="m:original",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    reads = 0

    async def authorize() -> SimulationGrant:
        nonlocal reads
        reads += 1
        if reads == 2:
            # Commit on another connection after the first certified result.
            await sessions.write_editor(
                self_person_ref=s.ctx.self_person_ref,
                operation_id="m:shorter",
                activity_ref=ref,
                planned_schedule_ref=None,
                session_ref=attempt.session_ref,
                expected_material_state_ref=attempt.timing_material_state_ref,
                started_at=START,
                ended_at=END,
                pause_ranges=[(START + 10 * MIN, START + 25 * MIN)],
            )
        return grant

    preview = await simulate(s.factory, s.ctx, authorize, seconds=3)
    assert preview
    assert preview.kind == "simulation"
    assert preview.proposal.witness
    assert preview.proposal.witness.active == 75
    assert preview.proposal.witness.occupied == 85
    assert preview.reopened
    assert preview.proposal.witness.problem.revision != grant.target.revision
    assert reads >= 3
    replay = await simulate(s.factory, s.ctx, authorize, seconds=3)
    assert replay
    assert not replay.reopened
    assert preview.proposal == replay.proposal
    assert await simulate(s.factory, s.ctx, authorize, seconds=1e-10) is None

    for other in (
        None,
        replace(grant, decision=uuid7()),
        replace(grant, algorithm=uuid7()),
        replace(grant, target=replace(grant.target, calendar=uuid7())),
        replace(grant, target=replace(grant.target, total=90)),
    ):
        permits = iter((grant, other))

        async def change_grant(
            sequence: Iterator[SimulationGrant | None] = permits,
        ) -> SimulationGrant | None:
            return next(sequence)

        assert await simulate(s.factory, s.ctx, change_grant, seconds=3) is None

    async def no_inventory() -> SimulationGrant:
        return replace(
            grant, recordings=replace(grant.recordings, request=replace(request, population=None))
        )

    assert await simulate(s.factory, s.ctx, no_inventory, seconds=3) is None
    from dante.modules.temporal.course_plan import Neighborhood

    delayed_start = grant.target.slots[0].start + 5 * MIN
    changed_algorithm = replace(
        grant, algorithm=uuid7(), neighborhood=Neighborhood(starts=(delayed_start,))
    )

    async def current_algorithm() -> SimulationGrant:
        return changed_algorithm

    # No historical trace is available. The fresh calculation is a simulation,
    # even with the same observations and the same resulting minutes.
    simulated = await simulate(s.factory, s.ctx, current_algorithm, seconds=3)
    assert simulated
    assert simulated.kind == "simulation"
    assert simulated.algorithm == changed_algorithm.algorithm
    assert simulated.proposal.witness
    assert simulated.proposal.witness.active == 75
    assert simulated.proposal.witness.sittings[0].start == delayed_start
    assert preview.proposal.witness.sittings[0].start != delayed_start
    assert simulated.proposal.status == "feasible"
    assert not simulated.proposal.proven
    assert simulated.proposal.witness.problem.revision != preview.proposal.witness.problem.revision
    with pytest.raises(ValueError, match="authority"):
        replace(grant, decision=grant.recordings.decision)
    with pytest.raises(ValueError, match="authority"):
        replace(grant, target=replace(grant.target, owner=uuid7()))
    with pytest.raises(ValueError, match="authority"):
        replace(grant, target=replace(grant.target, method=uuid7()))
    async with s.factory.begin() as db:
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
            ),
            datetime.now(UTC),
        )
    assert await simulate(s.factory, s.ctx, authorize, seconds=3) is None


async def _recheck_adjacent_weeks(scene: Scenario, source: UUID, refs: list[NativeRef]) -> None:
    from datetime import date

    from dante.modules.chat.activity_time import elapsed
    from dante.modules.temporal.recording_evidence import recordings
    from dante.modules.temporal.series_progress import report
    from dante.platform.time import local_day_utc_bounds

    zone = scene.ctx.effective_zone_id
    actor = scene.ctx.self_person_ref
    sessions = SessionApplication(scene.factory)
    monday = date(2026, 1, 12)
    start, boundary, end = [local_day_utc_bounds(monday + n * DAY, zone)[0] for n in (-7, 0, 7)]
    windows = ((monday - 7 * DAY, start, boundary), (monday, boundary, end))
    target = refs[10]  # Sunday 11 January. Each adjacent date has one other session.
    around = frozenset(refs[9:12])
    request = review(scene, target)
    requests = [
        replace(
            request,
            cohort=replace(request.cohort, window=Span(a, b)),
            opportunities=((target, boundary - 12 * 60 * MIN),),
        )
        for _, a, b in windows
    ]
    grants = [await permit(scene, q) for q in requests]

    async def verify(
        totals: tuple[int, int], attempts: tuple[int, int], active: tuple[int, int]
    ) -> None:
        async with scene.factory.begin() as db:
            for index, (day, left, right) in enumerate(windows):
                progress = await report(db, scene.ctx, source, day, day + 7 * DAY, left, right, end)
                assert (progress.due, progress.with_recording) == (7, 7)
                assert progress.time.closed == attempts[index]
                assert elapsed(progress.time.intervals) == (totals[index], 0)
                view = await describe_recordings(
                    db, scene.ctx, requests[index], grant=grants[index]
                )
                assert view.result.active == active[index]
                assert view.result.observed == int(active[index] > 0)

        for request, actual in zip(requests, active, strict=True):
            grant = await _simulation_permit(
                scene, _closed_window(request, *((target,) if actual else ()))
            )

            async def allowed(current: SimulationGrant = grant) -> SimulationGrant:
                return current

            plan = await simulate(scene.factory, scene.ctx, allowed, seconds=3)
            assert plan
            assert plan.proposal.witness
            assert plan.proposal.witness.active == 120 - actual
            assert plan.proposal.witness.problem.method == request.cohort.method
            if not actual:
                from dante.modules.chat.recording_plan import decide_simulation

                async def unresolved(original: SimulationGrant = grant) -> SimulationGrant:
                    return replace(original, mode="unspecified")

                equivalent = await decide_simulation(
                    scene.factory, scene.ctx, unresolved, seconds=3
                )
                assert isinstance(equivalent, Simulation)
                assert equivalent.proposal.witness
                assert equivalent.proposal.witness.active == grant.target.total

    async with scene.factory.begin() as db:
        initial = await recordings(db, scene.ctx, around)
        (original,) = initial.attempts[target]
    assert original.start == datetime(2026, 1, 11, 9, tzinfo=UTC)
    await verify((315, 315), (7, 7), (45, 0))
    session = original
    moved = datetime(2026, 1, 12, 13, tzinfo=UTC)
    for op, when, paused in (
        ("move", moved, False),
        ("pause", moved, True),
        ("back", original.start, True),
    ):
        async with scene.factory.begin() as db:
            previous = [
                await describe_recordings(db, scene.ctx, q, grant=grant)
                for q, grant in zip(requests, grants, strict=True)
            ]
        saved = await sessions.write_editor(
            self_person_ref=actor,
            operation_id="weeks:" + op,
            activity_ref=target,
            planned_schedule_ref=None,
            session_ref=NativeRef(session.session),
            expected_material_state_ref=MaterialStateRef(session.revision),
            started_at=when,
            ended_at=when + 45 * MIN,
            pause_ranges=[(when + 10 * MIN, when + 20 * MIN)] if paused else [],
        )
        async with scene.factory.begin() as db:
            for prior, grant in zip(previous, grants, strict=True):
                assert await recheck(db, scene.ctx, prior, grant) is None
            current = await recordings(db, scene.ctx, around)
            for neighbour in (refs[9], refs[11]):
                assert current.attempts[neighbour] == initial.attempts[neighbour]
            (session,) = current.attempts[target]
            assert session.session == original.session
            assert session.revision == saved.timing_material_state_ref
        if op == "move":
            await verify((270, 360), (6, 8), (0, 45))
        elif op == "pause":
            await verify((270, 350), (6, 8), (0, 35))
        else:
            await verify((305, 315), (7, 7), (35, 0))


@pytest.mark.parametrize(("split_index", "correct_split"), [(0, False), (4, True)])
async def test_series_progress_distinguishes_due_sessions_and_open_evidence(
    scene: Scenario,
    split_index: int,
    correct_split: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import date

    from dante.modules.chat.series_windows import rule
    from dante.modules.intelligence.application.change_intent import Change
    from dante.modules.temporal.occurrence import OccurrenceApplication
    from dante.modules.temporal.recurring_authoring import (
        RecurringAuthoringApplication,
        RoutineAuthoringPolicy,
    )
    from dante.modules.temporal.routine_occurrence_materialization import (
        RoutineOccurrenceMaterializationApplication,
    )

    s = scene
    actor = s.ctx.self_person_ref
    first = date(2026, 1, 1)
    sessions = SessionApplication(s.factory)
    unrelated = await create(s, "one-off")
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="separate",
        activity_ref=unrelated,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    spec = rule(
        Change(
            kind="routine", title="Focus", day=first, value="daily", minute=600, occurrence_count=30
        ),
        "Europe/Rome",
    )
    receipt = await RecurringAuthoringApplication(s.factory).create_routine(
        self_person_ref=actor,
        operation_id="routine:create",
        title="Focus",
        life_area_intent=None,
        recurrence=spec,
        policy=RoutineAuthoringPolicy(
            duration_minutes=60,
            reminder_lead_minutes=None,
            activity_template={
                "version": 1,
                "placement_kind": "timed",
                "root_window": {"start_offset_minutes": 0, "duration_minutes": 60},
                "session_capture_mode": "record_and_live",
                "child_guard_mode": "none",
                "reality_mode": "manual",
                "objectives": [],
                "activity_intervals": [],
                "planned_slices": [{"name": "Step", "time_enabled": False}],
                "children": [],
            },
        ),
    )

    async def refs() -> list[NativeRef]:
        async with s.factory.begin() as db:
            rows = await db.scalars(
                text("""SELECT a.activity_ref
                FROM dante.activity_intention a
                JOIN LATERAL dante.get_self_occurrence(:actor,dante.get_self_materialized_activity_occurrence(:actor,a.activity_ref)) o ON true
                WHERE a.self_person_ref=:actor AND o.source_native_ref=:source ORDER BY o.generated_date"""),
                {"actor": actor, "source": receipt.source_ref},
            )
            return [NativeRef(value) for value in rows]

    key = uuid7()
    question = "Quanto tempo ho registrato per la routine Focus a gennaio 2026?"
    await ask_time(s, key, question)
    assert not await refs()
    page = await time_window(s, key)
    assert "min" not in (page.turns[-1].answer or "")
    async with s.factory.begin() as db:
        await change(
            db,
            s.ctx.principal.account_ref,
            ChatChange(id=key, action="isolate", revision=page.item.revision),
        )
    materializer = RoutineOccurrenceMaterializationApplication(s.factory)

    async def generate(start: date, end: date) -> None:
        await materializer.checkpoint_window(
            self_person_ref=actor,
            operation_id=f"materialize:{start}",
            start_date=start,
            end_date_exclusive=end,
            effective_zone_id="Europe/Rome",
        )

    await generate(first, date(2026, 1, 30))
    items = await refs()
    assert len(items) == 29
    attempts = []
    for i, ref in enumerate(items[:24]):
        base = datetime(2026, 1, i + 1, 9, tzinfo=UTC)
        for offset, duration in [(0, 20), (25, 25)] if i == split_index else [(0, 45)]:
            attempts.append(
                await sessions.record_manual(
                    self_person_ref=actor,
                    operation_id=f"attempt:{i}:{offset}",
                    activity_ref=ref,
                    started_at=base + offset * MIN,
                    ended_at=base + (offset + duration) * MIN,
                )
            )
    for i, ref in enumerate(items[24:28]):
        await sessions.write_editor_batch(
            self_person_ref=actor,
            activity_ref=ref,
            commands=(),
            outcome_operation_id=f"missed:{i}",
            not_performed=(None,),
        )
    async with s.factory.begin() as db:
        planned = await db.scalar(
            text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
            :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
            {"actor": actor, "activity": items[-1]},
        )
        assert planned is not None
    await sessions.write_editor_batch(
        self_person_ref=actor,
        activity_ref=items[-1],
        commands=(),
        outcome_operation_id="part-only",
        not_performed=(ScopedRecordRef(planned),),
    )
    from dante.modules.temporal.recording_evidence import recordings

    async with s.factory.begin() as db:
        with pytest.raises(ValueError, match="unverified recording coverage"):
            await recordings(db, s.ctx, frozenset({items[split_index]}), max_attempts=1)
    incomplete = await time_window(s, key)
    assert "1080" not in (incomplete.turns[-1].answer or "")
    assert await refs() == items
    await OccurrenceApplication(s.factory).checkpoint(
        owner="routine",
        self_person_ref=actor,
        source_ref=receipt.source_ref,
        operation_id="only-date",
        start_date=date(2026, 1, 30),
        end_date_exclusive=date(2026, 1, 31),
        effective_zone_id="Europe/Rome",
    )
    partial_sql: list[str] = []
    partial = await time_window(s, key, statements=partial_sql)
    partial_answer = partial.turns[-1].answer or ""
    assert "1 senza attività collegata" in partial_answer
    assert "parti segnate come non svolte · 1" in partial_answer
    assert "24 su 30" in partial_answer
    assert "4 non svolte e 2 da verificare" in partial_answer
    assert "1080 min" in partial_answer
    if correct_split:
        await _check_local_report_budget(s, monkeypatch, question, partial_answer)
    assert await refs() == items
    await generate(date(2026, 1, 30), date(2026, 1, 31))
    complete_sql: list[str] = []
    complete = await time_window(s, key, statements=complete_sql)
    assert len(complete_sql) == len(partial_sql)
    for statements in (partial_sql, complete_sql):
        sql = " ".join(statements)
        assert sql.count("dante.get_self_routine_inventory_seed(") == 1
        assert sql.count("dante.list_self_session_not_performed(") == 1
        assert sql.count("dante.list_self_routine_occurrence_activities(") == 1
        assert "dante.get_self_materialized_activity_occurrence(" not in sql
        assert "dante.list_self_expected_occurrences_in_window(" not in sql
    assert complete.item.isolated
    answer = complete.turns[-1].answer or ""
    assert "1080 min" in answer, answer
    assert "24 su 30" in answer
    assert "25 sessioni concluse" in answer
    assert "4 non svolte" in answer
    assert "2 da verificare" in answer
    assert "B1" not in answer
    # Only the native quantities and their scope are supported. Any added
    # level, grade, forecast or claim of completion changes the assertion.
    assert answer == (
        "2026-01 · Europe/Rome\n\n"
        "Nel mese hai registrato **1080 min** di tempo attivo in 25 sessioni concluse, "
        "al netto di pause e sovrapposizioni.\n\n"
        "Per data originaria, 24 su 30 occorrenze con almeno una sessione conclusa, "
        "4 non svolte e 2 da verificare. Occorrenze con singole parti segnate come non svolte · 1."
    )
    assert len(await refs()) == 30

    assert "senza attività collegata" not in answer
    assert "parti segnate come non svolte · 1" in answer
    if not correct_split:
        await _check_local_report_budget(s, monkeypatch, question, answer)
    from dante.modules.memory import progress as p
    from dante.modules.memory.contributions import Scope
    from dante.modules.memory.progress import Metric

    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        scope = Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
        objective = uuid7()
        from dante.modules.memory.measurements import Unit

        observation, state = uuid7(), uuid7()
        unit = Unit("km", uuid7(), uuid7())
        await db.execute(
            text("""
            SELECT * FROM dante.create_self_temporal_objective(
             :actor,'progress:define',repeat('a',64),:objective,'activity',:subject,
             'Distance','quantity','gte',3,NULL,NULL,'km',0)
            """),
            {"actor": actor, "objective": objective, "subject": items[0]},
        )
        await db.execute(
            text("""
            SELECT * FROM dante.record_self_temporal_objective_result(
              :actor,'progress:observe',repeat('b',64),:objective,:observation,:state,
              NULL,2,NULL,NULL)
            """),
            {"actor": actor, "objective": objective, "observation": observation, "state": state},
        )
        q = p.Question(
            scope,
            s.ctx.principal.auth_session_ref,
            actor,
            p.Purpose.SUMMARY,
            p.Kind.ROUTINE,
            receipt.source_ref,
            frozenset(Metric),
            first,
            date(2026, 2, 1),
            s.ctx.effective_zone_id,
            60,
            objective=p.Objective(items[0], objective, unit),
        )
        from dante.modules.temporal.availability_guard import read_root

        native = {Metric.QUANTITY: observation, Metric.ASSESSMENT: state}
        decision = p.Permit(
            q,
            uuid7(),
            uuid7(),
            datetime.now(UTC) + DAY,
            frozenset((key, native.get(key, uuid7())) for key in q.dimensions),
            await read_root(db, actor),
        )

        async def permit_read() -> p.Permit:
            return decision

        view = await p.read(db, s.ctx, q, idle=3600, authorize=permit_read)
        assert view.facts[Metric.QUANTITY].value == 2
        assert view.facts[Metric.ASSESSMENT].value == "not_satisfied"
        assert view.facts[Metric.ACTIVE].value == 1080 * MIN
        assert view.facts[Metric.CLOSED].value == 25
        assert view.facts[Metric.DUE].value == 30
        assert view.facts[Metric.WITH_RECORDING].value == 24
        assert view.facts[Metric.UNRESOLVED].value == 2
        assert view.facts[Metric.MISSED].value == 4
        assert view.facts[Metric.OPEN].value == view.facts[Metric.SKIPPED].value == 0
        decision = replace(decision, question=replace(q, limit=29))
        with pytest.raises(ValueError, match="budget"):
            await p.read(db, s.ctx, decision.question, idle=3600, authorize=permit_read)
        decision = replace(
            decision, question=replace(q, objective=p.Objective(unrelated, objective, unit))
        )
        with pytest.raises(PermissionError):
            await p.read(db, s.ctx, decision.question, idle=3600, authorize=permit_read)
    corrected = datetime(2026, 2, 2, 9, tzinfo=UTC)
    if correct_split:
        # Move only the second attempt of Monday's pair. The other attempt
        # and the due date stay in January. No new occurrence is created.
        moved = attempts[split_index + 1]
        assert moved.session_ref != attempts[split_index].session_ref
        assert (first + split_index * DAY).weekday() == 0
        changed = await sessions.write_editor(
            self_person_ref=actor,
            operation_id="move-one-of-two",
            activity_ref=items[split_index],
            session_ref=moved.session_ref,
            expected_material_state_ref=moved.timing_material_state_ref,
            planned_schedule_ref=None,
            started_at=corrected,
            ended_at=corrected + 25 * MIN,
            pause_ranges=[],
        )
        assert changed.session_ref == moved.session_ref
        assert changed.timing_material_state_ref != moved.timing_material_state_ref
        month = (await time_window(s, key)).turns[-1].answer or ""
        assert "1055 min" in month
        assert "24 sessioni concluse" in month
        assert "24 su 30" in month
        later = uuid7()
        await ask_time(s, later, question.replace("gennaio", "febbraio"))
        moved_answer = (await time_window(s, later)).turns[-1].answer or ""
        assert "25 min" in moved_answer
        assert "1 sessione conclusa" in moved_answer
        assert "Nessuna data dovuta" in moved_answer
        assert len(await refs()) == 30
        assert (await time_window(s, key)).turns[-1].answer == month
        return
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="moved-recording",
        activity_ref=items[1],
        session_ref=attempts[2].session_ref,
        expected_material_state_ref=attempts[2].timing_material_state_ref,
        planned_schedule_ref=None,
        started_at=corrected,
        ended_at=corrected + 45 * MIN,
        pause_ranges=[],
    )
    updated = await time_window(s, key)
    assert "1035 min" in (updated.turns[-1].answer or "")
    assert "24 su 30" in (updated.turns[-1].answer or "")
    assert "1080 min" not in updated.model_dump_json()
    another = uuid7()
    await ask_time(s, another, question.replace("gennaio", "febbraio"))
    february = await time_window(s, another)
    assert "45 min" in (february.turns[-1].answer or "")
    await ask_time(s, another, "Correggi il totale a gennaio", february.head)
    january = await time_window(s, another)
    assert "1035 min" in (january.turns[-1].answer or "")
    assert "24 su 30" in (january.turns[-1].answer or "")
    all_items = await refs()
    assert len(all_items) == 30
    assert all_items[:-1] == items
    await _recheck_adjacent_weeks(s, receipt.source_ref, all_items)
    assert await refs() == all_items
    assert "1025 min" in ((await time_window(s, key)).turns[-1].answer or "")
    await RecurringAuthoringApplication(s.factory).create_routine(
        self_person_ref=actor,
        operation_id="other-same-title",
        title="Focus",
        life_area_intent=None,
        recurrence=spec,
    )
    for selected_key in (key, another):
        ambiguous = (await time_window(s, selected_key)).model_dump_json()
        assert "1035 min" not in ambiguous
        assert "1025 min" not in ambiguous


async def test_open_routine_reports_only_the_proven_month_without_creating_activities(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import date

    from dante.modules.chat.series_windows import rule
    from dante.modules.intelligence.application.change_intent import Change
    from dante.modules.temporal.occurrence import OccurrenceApplication
    from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication

    s = scene
    actor = s.ctx.self_person_ref
    start = date(2026, 1, 1)
    spec = rule(
        Change(
            kind="routine",
            title="Chitarra",
            day=start,
            value="daily",
            minute=600,
            occurrence_count=31,
        ),
        "Europe/Rome",
    )
    receipt = await RecurringAuthoringApplication(s.factory).create_routine(
        self_person_ref=actor,
        operation_id="routine:open",
        title="Chitarra",
        life_area_intent=None,
        recurrence=replace(spec, range_kind="open", expected_occurrence_count=None),
    )
    native = OccurrenceApplication(s.factory)
    result = await native.checkpoint(
        owner="routine",
        self_person_ref=actor,
        source_ref=receipt.source_ref,
        operation_id="open:jan",
        start_date=start,
        end_date_exclusive=date(2026, 2, 1),
        effective_zone_id="Europe/Rome",
    )
    assert len(result.occurrences) == 31
    seed = text("SELECT dante.get_self_routine_inventory_seed(:actor,:source)")
    async with owner_scene(s.db, monkeypatch) as other, s.factory.begin() as db:
        assert await db.scalar(seed, {"actor": actor, "source": receipt.source_ref}) in {
            occurrence.occurrence_ref for occurrence in result.occurrences
        }
        assert (
            await db.scalar(
                seed, {"actor": other.ctx.self_person_ref, "source": receipt.source_ref}
            )
            is None
        )
        assert await db.scalar(seed, {"actor": actor, "source": uuid7()}) is None
        assert not await db.scalar(
            text(
                "SELECT has_table_privilege(current_user, 'dante.occurrence_generation', 'SELECT')"
            )
        )
    key = uuid7()
    await ask_time(s, key, "Quanto tempo ho registrato per la routine Chitarra a gennaio 2026?")
    page = await time_window(s, key)
    answer = page.turns[-1].answer or ""
    assert "Serie aperta" in answer, answer
    assert "31 da verificare" in answer
    assert "0 min" not in answer
    assert "%" not in answer
    # A missing last source invalidates the entire aggregate, even on a
    # previously successful open horizon. The persisted fallback is neutral.
    with s.admin() as conn:
        conn.execute(
            "REVOKE EXECUTE ON FUNCTION dante.list_self_routine_occurrence_activities(uuid,uuid[]) FROM dante_runtime"
        )
    try:
        withheld = await time_window(s, key)
        assert withheld.turns[-1].answer == "Non posso verificare tutte le date della routine."
        assert "31 da verificare" not in withheld.model_dump_json()
    finally:
        with s.admin() as conn:
            conn.execute(
                "GRANT EXECUTE ON FUNCTION dante.list_self_routine_occurrence_activities(uuid,uuid[]) TO dante_runtime"
            )
    assert (await time_window(s, key)).turns[-1].answer == answer
    await native.skip(
        self_person_ref=actor,
        occurrence_ref=result.occurrences[0].occurrence_ref,
        operation_id="open:skip",
        reason="Cancelled",
    )
    updated = await time_window(s, key)
    answer = updated.turns[-1].answer or ""
    assert "30 da verificare" in answer, answer
    assert "Date saltate escluse dal conteggio · 1" in answer
    # A calendar can have no visible seed left. Skipped dates still carry
    # native evidence even when no Activity has ever been materialized.
    for index, occurrence in enumerate(result.occurrences[1:], 1):
        await native.skip(
            self_person_ref=actor,
            occurrence_ref=occurrence.occurrence_ref,
            operation_id=f"open:skip:{index}",
            reason=None,
        )
    final = (await time_window(s, key)).turns[-1].answer or ""
    assert "Date saltate escluse dal conteggio · 31" in final, final
    assert "Nessuna data dovuta" in final
    assert "Serie aperta" in final
    assert "0 min" not in final
    async with s.factory.begin() as db:
        assert not await db.scalar(
            text("SELECT count(*) FROM dante.activity_intention WHERE self_person_ref=:actor"),
            {"actor": actor},
        )


async def test_unset_pause_never_grants_new_recording_estimates(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.chat import adaptation
    from dante.modules.chat.preferences import applicable

    s = scene
    ref = await create(s, "measure:unset")
    request = review(s, ref)
    now = datetime.now(UTC)
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        assert owner.memory_paused is None
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(),
                action="EDIT",
                target=ref,
                expected=None,
                zone=s.ctx.effective_zone_id,
                changes=(
                    FieldChange(weekly=False, dimension="minutes", operation="SET", minutes=35),
                ),
            ),
            now,
        )

    def forbidden(*args: object) -> None:
        pytest.fail("unapproved recording read")

    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        assert owner.memory_paused is None
        day = (now + DAY).date()
        assert await applicable(db, s.ctx, {ref}, day, now, True) == {ref: "35 min"}
        with monkeypatch.context() as blocked:
            blocked.setattr(adaptation, "recordings", forbidden)
            with pytest.raises(PermissionError, match="recording basis unavailable"):
                await describe_recordings(db, s.ctx, request)

    grant = await permit(s, request)
    async with s.factory.begin() as db:
        initial = await describe_recordings(db, s.ctx, request, grant=grant)
        assert initial.result.missing == 1
        assert await recheck(db, s.ctx, initial, grant) is not None
        owner = await locked(db, s.ctx)
        assert owner.memory_paused is None
        revision = owner.memory_revision
        assert owner.memory_generation == grant.generation
        with monkeypatch.context() as blocked:
            blocked.setattr(adaptation, "recordings", forbidden)
            from zoneinfo import ZoneInfo

            repeated = datetime(2026, 10, 25, 2, 30, tzinfo=ZoneInfo("Europe/Rome"))
            first = replace(request, opportunities=((ref, repeated),))
            second = replace(request, opportunities=((ref, repeated.replace(fold=1)),))
            assert first != second
            with pytest.raises(PermissionError, match="recording basis unavailable"):
                await describe_recordings(db, s.ctx, second, grant=replace(grant, request=first))
            expired = replace(request, expires=now - MIN)
            with pytest.raises(PermissionError, match="recording basis unavailable"):
                await describe_recordings(db, s.ctx, expired, grant=replace(grant, request=expired))
            for invalid in (
                None,
                replace(grant, account=uuid7()),
                replace(grant, session=uuid7()),
                replace(grant, generation=grant.generation + 1),
                replace(
                    grant, request=replace(request, cohort=replace(request.cohort, family=uuid7()))
                ),
                replace(grant, request=replace(request, opportunities=((uuid7(), START),))),
            ):
                assert await recheck(db, s.ctx, initial, invalid) is None
                with pytest.raises(PermissionError, match="recording basis unavailable"):
                    await describe_recordings(db, s.ctx, request, grant=invalid)
            assert await recheck(db, s.ctx, initial, replace(grant, decision=uuid7())) is None
        assert owner.memory_revision == revision

    for action in ("PAUSE", "RESUME"):
        async with s.factory.begin() as db:
            changed = await apply(
                db,
                s.ctx,
                MemoryChange.model_validate(
                    {
                        "request": uuid7(),
                        "action": action,
                        "expected": revision,
                        "zone": s.ctx.effective_zone_id,
                    }
                ),
                now,
            )
            revision = changed.current
        latest = await permit(s, request)
        with monkeypatch.context() as blocked:
            blocked.setattr(adaptation, "recordings", forbidden)
            async with s.factory.begin() as db:
                assert await recheck(db, s.ctx, initial, grant) is None
                assert await recheck(db, s.ctx, initial, latest) is None
                for stale in (None, grant):
                    with pytest.raises(PermissionError, match="recording basis unavailable"):
                        await describe_recordings(db, s.ctx, request, grant=stale)
                if action == "PAUSE":
                    with pytest.raises(PermissionError, match="recording basis unavailable"):
                        await describe_recordings(db, s.ctx, request, grant=latest)
                    assert not await applicable(db, s.ctx, {ref}, day, now, True)
                else:
                    assert await applicable(db, s.ctx, {ref}, day, now, True) == {ref: "35 min"}

    async with s.factory.begin() as db:
        fresh = await describe_recordings(db, s.ctx, request, grant=latest)
        assert await recheck(db, s.ctx, fresh, latest) is not None

    # End the real session after Temporal has returned, before the final access check.
    from sqlalchemy.ext.asyncio import AsyncSession

    from dante.context.contracts import DanteContext
    from dante.modules.temporal.recording_evidence import Recordings, recordings

    async def logout(
        db: AsyncSession, ctx: DanteContext, refs: frozenset[UUID], *, include_origins: bool
    ) -> Recordings:
        assert include_origins
        source = await recordings(db, ctx, refs, include_origins=True)
        with s.admin() as conn:
            conn.execute("SET LOCAL lock_timeout = '900ms'")
            updated = conn.execute(
                """UPDATE dante.auth_session SET revoked_at=clock_timestamp(),
                revocation_reason_code='logout' WHERE auth_session_ref=%s AND revoked_at IS NULL""",
                (ctx.principal.auth_session_ref,),
            )
            assert updated.rowcount == 1
        return source

    async with s.factory.begin() as db:
        monkeypatch.setattr(adaptation, "recordings", logout)
        assert await recheck(db, s.ctx, fresh, latest) is None
    async with s.factory.begin() as db:
        monkeypatch.setattr(adaptation, "recordings", forbidden)
        assert await recheck(db, s.ctx, fresh, latest) is None


async def test_manual_recording_and_correction_without_dialogue(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from unittest.mock import AsyncMock

    from dante.modules.intelligence.adapters.outbound.model import home
    from dante.modules.temporal.recording_evidence import measure, recordings
    from dante.modules.temporal.session_runtime import SessionEditorConflictError

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    transport = AsyncMock(side_effect=AssertionError("no model for native recording"))
    monkeypatch.setattr(home, "exchange", transport)
    actor = scene.ctx.self_person_ref
    ref = await create(scene, "manual:subject")
    sessions = SessionApplication(scene.factory)

    def counts() -> tuple[int, ...]:
        with scene.admin() as conn:
            row = conn.execute("""SELECT (SELECT count(*) FROM dante.chat_turn),
                (SELECT count(*) FROM dante.chat_attempt),(SELECT count(*) FROM dante.memory_receipt),
                (SELECT count(*) FROM dante.activity_preference)""").fetchone()
            assert row
            return tuple(row)

    before = counts()
    async with scene.factory.begin() as db:
        initial = await recordings(db, scene.ctx, frozenset({ref}))
        assert measure(initial, START, END, END).closed == 0
    from dante.modules.temporal.session_runtime import SessionView

    async def record() -> SessionView:
        return await sessions.record_manual(
            self_person_ref=actor,
            operation_id="manual:first",
            activity_ref=ref,
            started_at=START,
            ended_at=END,
        )

    item = await record()
    retry = await record()
    assert retry.session_ref == item.session_ref
    assert retry.replayed

    async def read() -> SessionView:
        return await sessions.get(self_person_ref=actor, session_ref=item.session_ref)

    assert (await read()).active_seconds == 3600

    async def correct(op: str) -> SessionView:
        return await sessions.write_editor(
            self_person_ref=actor,
            operation_id=op,
            activity_ref=ref,
            planned_schedule_ref=None,
            session_ref=item.session_ref,
            expected_material_state_ref=item.timing_material_state_ref,
            started_at=START,
            ended_at=END - 7 * MIN,
            pause_ranges=[(START + 10 * MIN, START + 18 * MIN)],
        )

    updated = await correct("manual:correct")
    assert updated.session_ref == item.session_ref
    assert updated.timing_material_state_ref != item.timing_material_state_ref
    assert (await correct("manual:correct")).replayed
    with pytest.raises(SessionEditorConflictError):
        await correct("manual:stale")
    current = await read()
    assert current.active_seconds == 2700
    assert current.timing_material_state_ref == updated.timing_material_state_ref
    async with scene.factory.begin() as db:
        cut = await recordings(db, scene.ctx, frozenset({ref}))
        assert cut.versions != initial.versions
        actual = measure(cut, START, END, END)
        assert actual.closed == 1
        assert actual.intervals == ((START, START + 10 * MIN), (START + 18 * MIN, END - 7 * MIN))
    assert counts() == before
    transport.assert_not_awaited()


async def test_fold_keeps_proven_instants_separate_from_unlocated_duration(scene: Scenario) -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.chat.activity_time import elapsed
    from dante.modules.memory import contributions as c
    from dante.modules.temporal.recording_evidence import measure, recordings
    from dante.platform.time import local_day_utc_bounds

    actor = scene.ctx.self_person_ref
    zone = scene.ctx.effective_zone_id
    clock = ZoneInfo(zone)
    # The same wall time recurs one hour later in Rome.
    first, second = (
        datetime(2026, 10, 25, 2, 30, tzinfo=clock, fold=i).astimezone(UTC) for i in (0, 1)
    )
    assert second - first == 60 * MIN
    ref = await create(scene, "fold:planned", first)
    sessions = SessionApplication(scene.factory)
    for n, start in enumerate((first, second)):
        await sessions.record_manual(
            self_person_ref=actor,
            operation_id=f"fold:{n}",
            activity_ref=ref,
            started_at=start,
            ended_at=start + 15 * MIN,
        )
    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
        cut = await recordings(db, scene.ctx, frozenset({ref}))
        field = c.Field(uuid7(), uuid7(), uuid7(), c.Stage.PERFORMED, "minutes")
        sample = c.Sample(
            field, c.SampleKey(uuid7(), uuid7(), uuid7(), uuid7(), uuid7()), actor, actor, 41
        )
        unlocated = c.tool(
            scope,
            field,
            lambda bound, definition: sample,
            expected=sample.key,
            current=lambda *_: True,
            grant=admitted(scope, frozenset({field}), c.Purpose.DURATION),
        )
        assert unlocated
        assert unlocated.amount == 41 * MIN
        assert not c.practice(scope, (unlocated,))
        evidence = c.sessions(scope, cut, ref)
        assert c.practice(scope, (*evidence, unlocated)) == c.practice(scope, evidence)
        left, right = local_day_utc_bounds(first.date(), zone)
        whole = measure(cut, left, right, right)
        assert whole.closed == 2
        assert elapsed(whole.intervals) == (30, 0)
        for start in (first, second):
            assert measure(cut, start, start + 30 * MIN, right).intervals == (
                (start, start + 15 * MIN),
            )
    query = uuid7()
    await ask_time(scene, query, "Quanto tempo ho registrato per Focus a ottobre 2026?")
    answer = (await time_window(scene, query)).turns[-1].answer or ""
    assert "30 min" in answer, answer
    # The planning restriction is local to the affected horizon.
    for day, expected in (("2090-10-29", "cambio d'ora"), ("2090-10-30", "09:30")):
        key = uuid7()
        await ask_time(scene, key, f"Simula organizza il {day} dalle 9 alle 11: Focus 30 minuti")
        text_value = (await time_window(scene, key)).turns[-1].answer or ""
        assert expected in text_value, text_value
    assert (await time_window(scene, query)).turns[-1].answer == answer


async def test_duration_contributions_keep_three_origins_without_recounting(
    scene: Scenario,
) -> None:
    from dante.modules.intelligence.application.estimates import minutes
    from dante.modules.intelligence.application.turn_graph import prepare
    from dante.modules.memory import contributions as c
    from dante.modules.temporal.availability import personal_day
    from dante.modules.temporal.recording_evidence import recordings

    actor = scene.ctx.self_person_ref
    ref = await create(scene, "duration:main")
    sessions = SessionApplication(scene.factory)
    item = await sessions.record_manual(
        self_person_ref=actor,
        operation_id="duration:first",
        activity_ref=ref,
        started_at=START,
        ended_at=END,
    )
    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
        basis = await personal_day(db, scene.ctx, START.date())
        assert basis
        schedule = next(o.schedule for o in basis.occupied if o.interval.start == START)
        plan = c.planned(scope, c.Schedule(basis, schedule))
        assert plan
        assert plan.stage is c.Stage.PLAN
        assert plan.maximum is c.Use.NATIVE
        assert not c.planned(replace(scope, person=uuid7()), c.Schedule(basis, schedule))
        cut = await recordings(db, scene.ctx, frozenset({ref}))
        (performed,) = c.sessions(scope, cut, ref)
        with pytest.raises(PermissionError):
            c.sessions(replace(scope, person=uuid7()), cut, ref)
        assert performed.stage is c.Stage.PERFORMED
        assert performed.root == (item.session_ref,)
        assert performed.revision == cut.attempts[ref][0].revision
        assert performed.maximum is c.Use.NATIVE
        assert performed.family == "PK.F02"
        for forged in (
            {"scope": replace(scope, person=uuid7())},
            {"revision": uuid7()},
            {"stage": c.Stage.PREFERENCE},
            {"maximum": c.Use.OWNER_REVIEW},
            {"amount": 5 * MIN},
        ):
            with pytest.raises(TypeError):
                replace(performed, **forged)
    source = prepare(
        "Crea attività Focus il 2026-01-07 alle 10 per 60 minuti",
        request=uuid7(),
        owner=scope.account,
        branch=uuid7(),
        revision=1,
        accepted=START - DAY,
        zone="Europe/Rome",
        locale="it",
    )
    chat = c.chat(scope, c.Chat(uuid7(), source))
    assert chat
    assert chat.stage is c.Stage.PLAN
    assert chat.maximum is c.Use.TASK
    field = c.Field(uuid7(), uuid7(), uuid7(), c.Stage.PLAN, "minutes")
    key = c.SampleKey(uuid7(), uuid7(), uuid7(), uuid7(), uuid7())

    def read(bound: c.Scope, definition: c.Field) -> c.Sample:
        assert bound == scope
        return c.Sample(definition, key, actor, actor, 60)

    for stage in (c.Stage.PLAN, c.Stage.PERFORMED):
        definition = replace(field, stage=stage)
        measurement = c.tool(
            scope,
            definition,
            read,
            expected=key,
            current=lambda *_: True,
            grant=admitted(scope, frozenset({definition}), c.Purpose.DURATION),
        )
        assert measurement
        assert measurement.stage is stage
        assert measurement.maximum is c.Use.TASK
        assert measurement.family == ("PK.F02" if stage is c.Stage.PERFORMED else None)
        assert not c.practice(scope, (plan, chat, measurement))
        evidence = c.distinct(scope, (plan, chat, measurement, performed, performed))
        assert len(evidence) == 4
        assert all(e.amount == 60 * MIN and e.family != "PK.F05" for e in evidence)
        assert minutes(c.practice(scope, evidence)) == 60

    await sessions.record_manual(
        self_person_ref=actor,
        operation_id="duration:second",
        activity_ref=ref,
        started_at=END,
        ended_at=END + 60 * MIN,
    )
    async with scene.factory.begin() as db:
        both = c.sessions(scope, await recordings(db, scene.ctx, frozenset({ref})), ref)
        assert len(both) == 2
        assert minutes(c.practice(scope, both)) == 120
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="duration:correct",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=item.session_ref,
        expected_material_state_ref=item.timing_material_state_ref,
        started_at=START,
        ended_at=END,
        pause_ranges=[(START + 10 * MIN, START + 25 * MIN)],
    )
    async with scene.factory.begin() as db:
        changed = c.sessions(scope, await recordings(db, scene.ctx, frozenset({ref})), ref)
        with pytest.raises(ValueError, match="conflicting"):
            c.practice(scope, (*both, *changed))
        assert minutes(c.practice(scope, changed)) == 105
    with scene.admin() as conn:
        assert conn.execute("SELECT count(*) FROM dante.activity_preference").fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM dante.memory_receipt").fetchone() == (0,)


async def test_series_read_rechecks_placement_skip_and_following_revision(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import date, time, tzinfo

    from dante.modules.chat import history
    from dante.modules.chat.series_windows import rule
    from dante.modules.intelligence.application.change_intent import Change
    from dante.modules.temporal.availability import Question, Window, assess
    from dante.modules.temporal.occurrence import OccurrenceApplication
    from dante.modules.temporal.recurring_authoring import (
        RecurringAuthoringApplication,
        RoutineAuthoringPolicy,
    )
    from dante.modules.temporal.recurring_series_edit import RecurringSeriesEditApplication
    from dante.modules.temporal.routine_occurrence_materialization import (
        RoutineOccurrenceMaterializationApplication,
    )

    class AfterSeries:
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return datetime(2090, 4, 10, 12, tzinfo=UTC).astimezone(tz)

    s = scene
    actor = s.ctx.self_person_ref
    first = date(2090, 3, 1)
    stop = first + 5 * DAY
    zone = s.ctx.effective_zone_id
    spec = rule(
        Change(
            kind="routine",
            title="Ceramica",
            day=first,
            value="daily",
            minute=600,
            until_exclusive=stop,
        ),
        zone,
    )
    created = await RecurringAuthoringApplication(s.factory).create_routine(
        self_person_ref=actor,
        operation_id="study:window",
        title="Ceramica",
        life_area_intent=None,
        recurrence=spec,
        policy=RoutineAuthoringPolicy(
            duration_minutes=60,
            reminder_lead_minutes=None,
            activity_template={
                "version": 1,
                "placement_protected": False,
                "placement_kind": "timed",
                "root_window": {"start_offset_minutes": 0, "duration_minutes": 60},
                "session_capture_mode": "record_and_live",
                "child_guard_mode": "none",
                "reality_mode": "manual",
                "objectives": [],
                "activity_intervals": [],
                "planned_slices": [],
                "children": [],
            },
        ),
    )
    native = OccurrenceApplication(s.factory)
    result = await native.checkpoint(
        owner="routine",
        self_person_ref=actor,
        source_ref=created.source_ref,
        operation_id="study:dates",
        start_date=first,
        end_date_exclusive=stop,
        effective_zone_id=zone,
    )
    assert len(result.occurrences) == 5
    reader = uuid7()
    question = "Quanto tempo ho registrato per la routine Ceramica a marzo 2090?"
    await ask_time(s, reader, question)
    monkeypatch.setattr(history, "datetime", AfterSeries)
    initial = await time_window(s, reader)
    assert "5 da verificare" in (initial.turns[-1].answer or "")
    await native.skip(
        self_person_ref=actor,
        occurrence_ref=result.occurrences[0].occurrence_ref,
        operation_id="study:skip",
        reason=None,
    )
    await RoutineOccurrenceMaterializationApplication(s.factory).checkpoint_window(
        self_person_ref=actor,
        operation_id="study:bind",
        start_date=first,
        end_date_exclusive=stop,
        effective_zone_id=zone,
    )
    after_skip = (await time_window(s, reader)).turns[-1].answer or ""
    assert "4 da verificare" in after_skip, after_skip
    assert "Date saltate escluse dal conteggio · 1" in after_skip

    other = uuid7()
    async with s.factory.begin() as db:
        target = datetime(2090, 3, 2, 11, 30, tzinfo=UTC)
        proof = await assess(
            db,
            s.ctx,
            Question(Window(target, target + 60 * MIN), 60, zone),
            until=datetime.now(UTC) + DAY,
        )
        assert proof.complete, proof.limit
    await ask_time(s, other, "Sposta solo Ceramica del 2090-03-02 alle 12:30")
    proposal = await time_window(s, other)
    assert "12:30" in (proposal.turns[-1].answer or ""), proposal.turns[-1].answer
    async with s.factory.begin() as db:
        applied, job = await admit(
            db,
            s.ctx.principal,
            ChatSend(
                id=other,
                request=uuid7(),
                head=proposal.head,
                parent=proposal.head,
                question="Confermo",
            ),
            3600,
            identity=s.ctx,
        )
        assert not job
        assert applied.timeline_changed
    assert (await time_window(s, reader)).turns[-1].answer == after_skip
    selected = result.occurrences[3].occurrence_ref
    series = RecurringSeriesEditApplication(s.factory)
    loaded = await series.source(self_person_ref=actor, selected_occurrence_ref=selected)
    revised = replace(loaded.recurrence, effective_from=first + 3 * DAY, wall_times=(time(14),))
    preview = await series.preview(
        self_person_ref=actor,
        selected_occurrence_ref=selected,
        requested_scope="this_and_following",
        expected_revision=loaded.edit_revision,
        expected_state_ref=loaded.recurrence_state_ref,
        effective_zone_id=zone,
        proposed_recurrence=revised,
        proposed_structure=loaded.structure_snapshot,
        profile_patch=None,
    )
    await series.accept(
        self_person_ref=actor,
        selected_occurrence_ref=selected,
        requested_scope="this_and_following",
        expected_revision=loaded.edit_revision,
        expected_state_ref=loaded.recurrence_state_ref,
        effective_zone_id=zone,
        proposed_recurrence=revised,
        proposed_structure=loaded.structure_snapshot,
        profile_patch=None,
        expected_fingerprint=preview.fingerprint,
        operation_id="study:following",
    )
    stale = await time_window(s, reader)
    assert stale.head == initial.head
    assert "Non posso verificare" in (stale.turns[-1].answer or "")
    assert "da verificare" not in stale.model_dump_json()
    # A new question uses the native history, never the stale turn.
    fresh = uuid7()
    await ask_time(s, fresh, question)
    # The read must not create the missing suffix of the new revision.
    partial = (await time_window(s, fresh)).turns[-1].answer
    assert partial
    assert "Non posso verificare tutte le date" in partial
    await native.checkpoint(
        owner="routine",
        self_person_ref=actor,
        source_ref=created.source_ref,
        operation_id="study:refresh",
        start_date=first,
        end_date_exclusive=stop,
        effective_zone_id=zone,
    )
    from dante.modules.temporal.series_progress import report as series_report
    from dante.platform.time import local_day_utc_bounds

    async with s.factory.begin() as db:
        projection = await series_report(
            db,
            s.ctx,
            created.source_ref,
            first,
            date(2090, 4, 1),
            local_day_utc_bounds(first, zone)[0],
            local_day_utc_bounds(date(2090, 4, 1), zone)[0],
            AfterSeries.now(UTC),
        )
        assert projection.due == 4
    revised_answer = (await time_window(s, fresh)).turns[-1].answer
    assert revised_answer
    assert "4 da verificare" in revised_answer
    assert "Date saltate escluse dal conteggio · 1" in revised_answer


@pytest.mark.parametrize("commit", [True, False])
async def test_publication_waits_for_current_owner_revision_after_session_contention(
    scene: Scenario, commit: bool
) -> None:
    from dante.modules.chat.access import private_read
    from dante.modules.intelligence.application.private_read import ReadOperation
    from dante.platform.http.problem import ProblemError

    # A session row update can make the final joined read wait while another
    # transaction commits a new policy. The initial statement snapshot is old.
    s = scene
    started = asyncio.Event()
    release = asyncio.Event()
    pid = 0

    async def publish() -> str:
        nonlocal pid
        async with s.factory.begin() as db:
            pid = int((await db.scalar(text("SELECT pg_backend_pid()"))) or 0)
            async with private_read(db, s.ctx, 3600, uuid7(), ReadOperation.HISTORY):
                started.set()
                await release.wait()
                return "protected"

    async with asyncio.timeout(10):
        task = asyncio.create_task(publish())
        try:
            await started.wait()
            async with s.factory.begin() as writer:
                await writer.execute(
                    text("SELECT 1 FROM dante.auth_session WHERE auth_session_ref=:ref FOR UPDATE"),
                    {"ref": s.ctx.principal.auth_session_ref},
                )
                await apply(
                    writer,
                    s.ctx,
                    MemoryChange(
                        request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
                    ),
                    datetime.now(UTC),
                )
                await writer.flush()
                release.set()
                while not await writer.scalar(
                    text("SELECT pg_backend_pid()=ANY(pg_blocking_pids(:pid))"), {"pid": pid}
                ):
                    assert not task.done()
                    await asyncio.sleep(0.01)
                if not commit:
                    await writer.rollback()
            if commit:
                with pytest.raises(ProblemError, match=r"^chat\.session$") as refused:
                    await task
                assert refused.value.status == 403
            else:
                assert await task == "protected"
        finally:
            release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)


@pytest.mark.parametrize("requirement", ["required", "optional"])
async def test_event_expectation_and_shared_realization_never_supply_personal_minutes(
    scene: Scenario, requirement: Literal["required", "optional"]
) -> None:
    from dante.modules.memory import contributions as c
    from dante.modules.temporal.actual_runtime import ActualApplication
    from dante.modules.temporal.recorded_total import recorded_total
    from dante.modules.temporal.responsibility_participation import (
        ResponsibilityParticipationApplication,
    )

    s = scene
    actor = s.ctx.self_person_ref
    event = (
        await TemporalAuthoringApplication(s.factory).create_event(
            self_person_ref=actor,
            operation_id="participation:event",
            title="Laboratorio",
            placement=AbsoluteIntervalPlacement(starts_at=START, ends_at=END),
        )
    ).item.subject_native_ref
    participants = ResponsibilityParticipationApplication(s.factory)
    await participants.set_expected_participation(
        self_person_ref=actor,
        operation_id="participation:expect",
        event_ref=event,
        participant_person_ref=actor,
        requirement_code=requirement,
        expected_requirement_code=None,
    )
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
        initial = await c.participation(db, s.ctx, scope, event, idle=3600)
        assert initial.expected == requirement
        assert initial.occurred is None
        assert initial.attended is None
    actuals = ActualApplication(s.factory)
    shared = await actuals.record(
        self_person_ref=actor,
        operation_id="participation:held",
        subject_kind="event",
        subject_native_ref=event,
        realization_occurred=True,
        expected_material_state_ref=None,
        extent_code="interval",
        started_at=START,
        ended_at=END,
    )
    async with s.factory.begin() as db:
        current = await c.participation(db, s.ctx, scope, event, idle=3600)
        assert current.occurred is True
        assert current.attended is None
        # The future person-specific producer can attest multiple visits.
        # Neither the invitation nor the shared realization can supply these.
        proof = c.Attendance(
            scope,
            event,
            shared.material_state_ref,
            uuid7(),
            (
                Span(START + 10 * MIN, START + 25 * MIN),
                Span(START + 20 * MIN, START + 34 * MIN),
                Span(START + 40 * MIN, START + 42 * MIN),
            ),
        )
        observed = await c.participation(db, s.ctx, scope, event, idle=3600, proof=proof)
        assert observed.attended == 26 * MIN
        assert observed.basis == proof.revision
        for other in (
            replace(proof, event=uuid7()),
            replace(proof, scope=replace(scope, person=uuid7())),
            replace(proof, scope=replace(scope, generation=scope.generation + 1)),
            replace(proof, actual_state=uuid7()),
        ):
            with pytest.raises(PermissionError):
                await c.participation(db, s.ctx, scope, event, idle=3600, proof=other)
        total = await recorded_total(db, s.ctx, START, END)
        assert total
        assert total.completed == 0
        assert total.active == timedelta()
    await actuals.record(
        self_person_ref=actor,
        operation_id="participation:revise",
        subject_kind="event",
        subject_native_ref=event,
        realization_occurred=False,
        expected_material_state_ref=shared.material_state_ref,
    )
    async with s.factory.begin() as db:
        with pytest.raises(PermissionError):
            await c.participation(db, s.ctx, scope, event, idle=3600, proof=proof)
        updated = await c.participation(db, s.ctx, scope, event, idle=3600)
        assert updated.occurred is False
        assert updated.attended is None


async def test_joint_delivery_rechecks_missing_observations_without_losing_independent_time(
    scene: Scenario,
) -> None:
    from sqlalchemy import event

    from dante.modules.memory import measurements as m
    from dante.modules.memory import progress as p
    from dante.modules.memory.contributions import Scope
    from dante.modules.memory.progress import Metric
    from dante.modules.temporal.availability_guard import read_root

    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "joint:activity", parts=())
    await SessionApplication(s.factory).record_manual(
        self_person_ref=actor,
        operation_id="joint:practice",
        activity_ref=ref,
        started_at=START,
        ended_at=END,
    )
    unit = m.Unit("km", uuid7(), uuid7())
    objective, observation, evaluation = uuid7(), uuid7(), uuid7()
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        scope = Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
        await db.execute(
            text("""SELECT * FROM dante.create_self_temporal_objective(
                    :actor,'joint:define',repeat('a',64),:objective,'activity',:subject,
                    'Distance','quantity','gte',3,NULL,NULL,'km',0)"""),
            {"actor": actor, "objective": objective, "subject": ref},
        )

    dimensions = frozenset({Metric.ACTIVE, Metric.CLOSED, Metric.QUANTITY, Metric.ASSESSMENT})
    q = p.Question(
        scope,
        s.ctx.principal.auth_session_ref,
        actor,
        p.Purpose.SUMMARY,
        p.Kind.ACTIVITY,
        ref,
        dimensions,
        START.date(),
        (START + DAY).date(),
        s.ctx.effective_zone_id,
        32,
        objective=p.Objective(ref, objective, unit),
    )
    revisions = {
        Metric.ACTIVE: uuid7(),
        Metric.CLOSED: uuid7(),
        Metric.QUANTITY: observation,
        Metric.ASSESSMENT: evaluation,
    }
    async with s.factory.begin() as db:
        cut = await read_root(db, actor)
        decision = p.Permit(
            q, uuid7(), uuid7(), datetime.now(UTC) + DAY, frozenset(revisions.items()), cut
        )
        reads = 0

        def trace(_conn: object, _cursor: object, sql: str, *_args: object) -> None:
            nonlocal reads
            if "list_self_temporal_objectives" in sql:
                reads += 1

        event.listen((await db.connection()).sync_connection, "before_cursor_execute", trace)

        async def permit() -> p.Permit:
            return decision

        unavailable = await p.read(db, s.ctx, q, idle=3600, authorize=permit)
        assert unavailable.facts[Metric.CLOSED].value == 1
        assert unavailable.facts[Metric.ACTIVE].value == END - START
        for key in (Metric.QUANTITY, Metric.ASSESSMENT):
            assert unavailable.facts[key].value is None
            assert unavailable.facts[key].partial
        initial_reads = reads
        checks = 0

        async def arriving() -> p.Permit:
            nonlocal checks
            checks += 1
            if checks == 2:
                await db.execute(
                    text("""SELECT * FROM dante.record_self_temporal_objective_result(
                        :actor,'joint:record',repeat('b',64),:objective,:observation,:state,
                        NULL,4,NULL,NULL)"""),
                    {
                        "actor": actor,
                        "objective": objective,
                        "observation": observation,
                        "state": evaluation,
                    },
                )
            return decision

        with pytest.raises(PermissionError, match="objective changed"):
            await p.read(db, s.ctx, q, idle=3600, authorize=arriving)
        assert checks == 2
        assert initial_reads == 2
        assert reads == 4

    # Start over from the current population. Losing either or both objective
    # dimensions must not invalidate, duplicate or extend the recorded episode.
    async with s.factory.begin() as db:
        event.listen((await db.connection()).sync_connection, "before_cursor_execute", trace)
        for hidden in (
            (),
            (Metric.QUANTITY,),
            (Metric.ASSESSMENT,),
            (Metric.QUANTITY, Metric.ASSESSMENT),
        ):
            question = replace(q, excluded=frozenset(hidden))
            decision = replace(
                decision,
                question=question,
                decision=uuid7(),
                temporal=await read_root(db, actor),
                revisions=frozenset((k, v) for k, v in revisions.items() if k not in hidden),
            )
            reads = 0
            result = await p.read(db, s.ctx, question, idle=3600, authorize=permit)
            assert result.facts.keys() == dimensions - set(hidden)
            assert result.facts[Metric.CLOSED].value == 1
            assert result.facts[Metric.ACTIVE].value == END - START
            assert reads == (0 if len(hidden) == 2 else 2)
            if Metric.QUANTITY not in hidden:
                assert result.facts[Metric.QUANTITY].value == 4
            if Metric.ASSESSMENT not in hidden:
                assert result.facts[Metric.ASSESSMENT].value == "satisfied"


@pytest.mark.parametrize(("distance", "count"), [("3", 3), ("3.2", 4)])
async def test_objective_result_is_one_measurement_across_views_thresholds_and_corrections(
    scene: Scenario, distance: str, count: int
) -> None:
    from decimal import Decimal
    from fractions import Fraction

    from dante.modules.memory import contributions as c
    from dante.modules.memory import measurements as m

    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "measure:run", parts=())
    objective = uuid7()
    unit = m.Unit("km", uuid7(), uuid7())
    metres = m.Unit("m", unit.dimension, uuid7(), Fraction(1, 1000))
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
        await db.execute(
            text("""
            SELECT * FROM dante.create_self_temporal_objective(
              :actor,'measure:define',repeat('a',64),:objective,'activity',:subject,
              'Distance','quantity','gte',3,NULL,NULL,'km',0)
            """),
            {"actor": actor, "objective": objective, "subject": ref},
        )
        assert (
            await m.objective_quantity(
                db, s.ctx, scope, "activity", ref, objective, unit, idle=3600
            )
            is None
        )
    observation, state = uuid7(), uuid7()
    async with s.factory.begin() as db:
        await db.execute(
            text("""
            SELECT * FROM dante.record_self_temporal_objective_result(
              :actor,'measure:observe',repeat('b',64),:objective,:observation,:state,
              NULL,:amount,NULL,NULL)
            """),
            {
                "actor": actor,
                "objective": objective,
                "observation": observation,
                "state": state,
                "amount": Decimal(distance),
            },
        )

    field = c.Field(uuid7(), uuid7(), uuid7(), c.Stage.PERFORMED, "m")
    definition = m.Definition(field, m.Mode.COMPONENTS, metres, objective)
    grant = admitted(scope, frozenset({field}), c.Purpose.MEASUREMENT)

    source_available = True

    def population(n: int) -> tuple[m.Snapshot, list[m.Sample]]:
        rows = [
            m.Sample(
                definition,
                actor,
                observation,
                uuid7(),
                1,
                ref,
                START,
                Fraction(distance) * 1000 / count,
                part=uuid7(),
            )
            for _ in range(n)
        ]
        cut = m.Snapshot(
            scope, definition, observation, uuid7(), frozenset((r.ref, 1) for r in rows)
        )
        return cut, rows

    populations = {n: population(n) for n in (count, count + 1)}

    def source(n: int, budget: int | None = None) -> m.Reader:
        cut, rows = populations[n]
        adapter = m.Reader(
            grant,
            cut,
            current=lambda g, k: source_available and g == grant and k == cut,
            limit=min(2 * n, budget) if budget is not None else 2 * n,
        )
        adapter.add(reversed(rows))
        adapter.add(rows)
        return adapter

    async with s.factory.begin() as db:
        pending_parts = source(count)
        assert (
            await m.objective_quantity(
                db, s.ctx, scope, "activity", ref, uuid7(), unit, idle=3600, parts=pending_parts
            )
            is None
        )
        assert not pending_parts._seen
        assert not pending_parts._latest
        with pytest.raises(ValueError, match="invalidated"):
            pending_parts.finish()
        measured = await m.objective_quantity(
            db, s.ctx, scope, "activity", ref, objective, unit, idle=3600, parts=source(count)
        )
        assert measured
        assert measured.complete
        from datetime import date

        from dante.modules.memory import progress as p
        from dante.modules.memory.progress import Metric

        q = p.Question(
            scope,
            s.ctx.principal.auth_session_ref,
            actor,
            p.Purpose.EXPLAIN,
            p.Kind.ACTIVITY,
            ref,
            frozenset({Metric.CLOSED, Metric.ACTIVE, Metric.QUANTITY, Metric.ASSESSMENT}),
            date(2026, 1, 1),
            date(2026, 2, 1),
            s.ctx.effective_zone_id,
            32,
            objective=p.Objective(ref, objective, unit, components=True),
        )
        from dante.modules.temporal.availability_guard import read_root

        native = {Metric.QUANTITY: observation, Metric.ASSESSMENT: state}
        decision = p.Permit(
            q,
            uuid7(),
            uuid7(),
            datetime.now(UTC) + DAY,
            frozenset((key, native.get(key, uuid7())) for key in q.dimensions),
            await read_root(db, actor),
        )

        async def permit_read() -> p.Permit:
            return decision

        decision = replace(decision, parts=(grant, populations[count][0]))
        calls = []

        def parts(limit: int) -> m.Reader:
            assert limit == q.limit
            calls.append(1)
            return source(count, limit)

        for other in (
            replace(q, purpose=p.Purpose.PLAN),
            replace(q, recipient=uuid7()),
            replace(q, session=uuid7()),
            replace(q, target=uuid7()),
            replace(q, excluded=frozenset({Metric.QUANTITY})),
            replace(q, limit=0),
        ):
            with pytest.raises(PermissionError):
                await p.read(db, s.ctx, other, idle=3600, authorize=permit_read, parts=parts)
        assert not calls
        view = await p.read(db, s.ctx, q, idle=3600, authorize=permit_read, parts=parts)
        assert len(calls) == 1
        assert view.facts.keys() == q.dimensions
        assert view.facts[Metric.QUANTITY].value == Fraction(distance)
        assert view.facts[Metric.QUANTITY].unit == unit
        assert view.facts[Metric.ASSESSMENT].value == "satisfied"
        assert view.facts[Metric.ACTIVE].value == timedelta()
        assert view.facts[Metric.CLOSED].value == 0
        assert "satisfied" not in repr(view)
        # A different population is not covered even with the same unit, policy and actor.
        original_grant = decision
        with pytest.raises(PermissionError):
            await p.read(
                db,
                s.ctx,
                q,
                idle=3600,
                authorize=permit_read,
                parts=lambda budget: source(count + 1, budget),
            )
        decision = replace(decision, parts=(grant, populations[count + 1][0]))
        discordant = await p.read(
            db,
            s.ctx,
            q,
            idle=3600,
            authorize=permit_read,
            parts=lambda budget: source(count + 1, budget),
        )
        assert discordant.facts[Metric.QUANTITY].value is None
        assert discordant.facts[Metric.ASSESSMENT].value is None
        assert discordant.facts[Metric.CLOSED].value == 0
        wrong_policy = replace(grant, policy=replace(grant.policy, version=uuid7()))
        decision = replace(original_grant, parts=(wrong_policy, populations[count][0]))
        incompatible = source(count)
        with pytest.raises(PermissionError):
            await p.read(
                db, s.ctx, q, idle=3600, authorize=permit_read, parts=lambda _limit: incompatible
            )
        assert not incompatible._seen
        assert not incompatible._latest
        for excluded in (Metric.ASSESSMENT, Metric.QUANTITY):
            decision = replace(
                original_grant,
                question=replace(q, excluded=frozenset({excluded})),
                revisions=frozenset((k, v) for k, v in original_grant.revisions if k != excluded),
            )
            reduced = await p.read(
                db, s.ctx, decision.question, idle=3600, authorize=permit_read, parts=parts
            )
            assert reduced.facts.keys() == q.dimensions - {excluded}
        decision = original_grant
        delivery_checks = 0

        async def revoke_source() -> p.Permit:
            nonlocal source_available, delivery_checks
            delivery_checks += 1
            if delivery_checks == 2:
                source_available = False
            return decision

        with pytest.raises(PermissionError):
            await p.read(db, s.ctx, q, idle=3600, authorize=revoke_source, parts=parts)
        assert delivery_checks == 2
        source_available = True
        valid_grant = decision
        decision = replace(decision, question=replace(q, recipient=uuid7()))
        with pytest.raises(PermissionError):
            await p.read(
                db, s.ctx, decision.question, idle=3600, authorize=permit_read, parts=parts
            )
        decision = valid_grant
        grants = iter([decision, replace(decision, generation=uuid7())])

        async def stale() -> p.Permit:
            return next(grants)

        with pytest.raises(PermissionError):
            await p.read(db, s.ctx, q, idle=3600, authorize=stale, parts=parts)
        decision = replace(
            decision,
            question=replace(q, excluded=frozenset({Metric.ASSESSMENT, Metric.QUANTITY})),
            revisions=frozenset((key, uuid7()) for key in (Metric.ACTIVE, Metric.CLOSED)),
            parts=None,
        )
        minimal = await p.read(db, s.ctx, decision.question, idle=3600, authorize=permit_read)
        assert minimal.facts.keys() == {Metric.ACTIVE, Metric.CLOSED}
        assert measured.convert(metres) == Fraction(distance) * 1000
        assert measured.observation == observation
        assert measured.evaluation == state
        assert measured.assessment == "satisfied"
        higher = m.Criterion(uuid7(), unit, Fraction(4))
        assert m.evaluate(measured, higher).satisfied is False
        conflict = await m.objective_quantity(
            db, s.ctx, scope, "activity", ref, objective, unit, idle=3600, parts=source(count + 1)
        )
        assert conflict
        assert not conflict.complete
        assert m.evaluate(conflict, higher).satisfied is None
        with pytest.raises(ValueError, match="incompatible"):
            conflict.convert(metres)
        with pytest.raises(PermissionError):
            await m.objective_quantity(
                db,
                s.ctx,
                replace(scope, person=uuid7()),
                "activity",
                ref,
                objective,
                unit,
                idle=3600,
            )
    async with s.factory.begin() as db:
        live = await m.objective_quantity(
            db, s.ctx, scope, "activity", ref, objective, unit, idle=3600
        )
        assert live
        assert live.evaluation == state
        assert live.assessment == "satisfied"
        assert live.amount == measured.amount
        # Change only the native result at the second authorization. No
        # cooperating invalidation by the joint policy or component owner.
        at_delivery = 0

        async def change_native() -> p.Permit:
            nonlocal at_delivery
            at_delivery += 1
            if at_delivery == 2:
                await db.execute(
                    text("""
                    SELECT * FROM dante.correct_self_temporal_objective_result(
                     :actor,'measure:correct',repeat('c',64),:objective,:observation,:state,
                     NULL,2,NULL,NULL,:expected)
                    """),
                    {
                        "actor": actor,
                        "objective": objective,
                        "observation": uuid7(),
                        "state": uuid7(),
                        "expected": state,
                    },
                )
            return original_grant

        with pytest.raises(PermissionError):
            await p.read(db, s.ctx, q, idle=3600, authorize=change_native, parts=parts)
        assert at_delivery == 2
    async with s.factory.begin() as db:
        with pytest.raises(PermissionError, match="unrelated"):
            await m.objective_quantity(
                db, s.ctx, scope, "activity", ref, objective, unit, idle=3600, parts=source(count)
            )
        revised = await m.objective_quantity(
            db, s.ctx, scope, "activity", ref, objective, unit, idle=3600
        )
        assert revised
        assert revised.evaluation != state
        assert revised.assessment == "not_satisfied"
        assert revised.amount == 2
        assert measured.assessment == "satisfied"
        updated = replace(q, objective=p.Objective(ref, objective, unit))
        decision = p.Permit(
            updated,
            uuid7(),
            uuid7(),
            datetime.now(UTC) + DAY,
            frozenset(
                (
                    key,
                    {
                        Metric.QUANTITY: revised.observation,
                        Metric.ASSESSMENT: revised.evaluation,
                    }.get(key, uuid7()),
                )
                for key in updated.dimensions
            ),
            await read_root(db, actor),
        )
        current = await p.read(db, s.ctx, updated, idle=3600, authorize=permit_read)
        fresh_grant = decision
        for variant in (Metric.ASSESSMENT, Metric.QUANTITY):
            decision = replace(
                fresh_grant,
                revisions=frozenset(
                    (k, native[k] if k == variant else v) for k, v in fresh_grant.revisions
                ),
            )
            with pytest.raises(PermissionError):
                await p.read(db, s.ctx, updated, idle=3600, authorize=permit_read)
        decision = replace(
            fresh_grant,
            temporal=replace(fresh_grant.temporal, basis=fresh_grant.temporal.basis + 1),
        )
        with pytest.raises(PermissionError):
            await p.read(db, s.ctx, updated, idle=3600, authorize=permit_read)
        decision = fresh_grant
        assert current.facts[Metric.QUANTITY].value == 2
        assert current.facts[Metric.ASSESSMENT].value == "not_satisfied"
        valid = decision
        for invalid in (replace(valid, expires=START), replace(valid, revisions=frozenset())):
            decision = invalid
            with pytest.raises(PermissionError):
                await p.read(db, s.ctx, updated, idle=3600, authorize=permit_read)
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
            ),
            datetime.now(UTC),
        )
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        assert owner.memory_paused is True
        paused = replace(updated, scope=replace(scope, generation=owner.memory_generation))
        decision = replace(valid, question=paused)
        with pytest.raises(PermissionError):
            await p.read(db, s.ctx, paused, idle=3600, authorize=permit_read)
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(),
                action="RESUME",
                expected=owner.memory_revision,
                zone=s.ctx.effective_zone_id,
            ),
            datetime.now(UTC),
        )
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        assert not owner.memory_paused
        resumed = replace(updated, scope=replace(scope, generation=owner.memory_generation))
        decision = replace(valid, question=resumed, decision=uuid7(), generation=uuid7())
        fresh = await p.read(db, s.ctx, resumed, idle=3600, authorize=permit_read)
        assert fresh.facts[Metric.QUANTITY].value == 2


async def test_manual_producer_versions_with_dialogue_and_model_disabled(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fractions import Fraction
    from unittest.mock import AsyncMock

    from dante.modules.intelligence.adapters.outbound.model import home
    from dante.modules.memory import contributions as c
    from dante.modules.memory import measurements as m

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    transport = AsyncMock(side_effect=AssertionError("manual operation reached model"))
    monkeypatch.setattr(home, "exchange", transport)

    def counts() -> tuple[int, ...]:
        with scene.admin() as conn:
            row = conn.execute("""SELECT
                (SELECT count(*) FROM dante.activity_intention),
                (SELECT count(*) FROM dante.event_expectation),
                (SELECT count(*) FROM dante.routine),
                (SELECT count(*) FROM dante.session),
                (SELECT count(*) FROM dante.chat_turn),
                (SELECT count(*) FROM dante.chat_attempt),
                (SELECT count(*) FROM dante.memory_receipt),
                (SELECT count(*) FROM dante.activity_preference)""").fetchone()
            assert row
            return tuple(row)

    before = counts()
    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(
            owner.account_ref, scene.ctx.self_person_ref, owner.memory_generation, uuid7()
        )
    field = c.Field(uuid7(), uuid7(), uuid7(), c.Stage.PERFORMED, "items")
    grant = admitted(scope, frozenset({field}), c.Purpose.MEASUREMENT)
    definition = m.Definition(field, m.Mode.INCREMENT, m.Unit("items", uuid7(), uuid7()), uuid7())
    initial = m.Sample(definition, scope.person, uuid7(), uuid7(), 1, uuid7(), START, Fraction(12))
    edit = replace(initial, revision=2, value=Fraction(17))
    removal = replace(edit, revision=3, value=None, withdrawn=True)
    # The future tool owns its revisions. This fixture simulates only that source.
    versions: list[m.Sample] = []
    pending: m.Reader | None = None
    current: m.Snapshot

    def authorized(g: c.ToolGrant, snap: m.Snapshot) -> bool:
        return g == grant and snap == current

    for version in (initial, edit, removal):
        versions.append(version)
        expected: frozenset[tuple[UUID, int]] = (
            frozenset() if version.withdrawn else frozenset({(version.ref, version.revision)})
        )
        current = m.Snapshot(scope, definition, version.execution, uuid7(), expected)
        if pending:
            with pytest.raises(PermissionError):
                pending.finish()
        async with scene.factory.begin() as db, c.authorized_scope(db, scene.ctx, scope, idle=3600):
            read = m.Reader(grant, current, current=authorized, limit=8)
            read.add(reversed(versions))
            read.add(versions)
            result = read.finish()
            assert result.amount == version.value
            assert result.complete is not version.withdrawn
            assert set(result.basis) == expected
            pending = m.Reader(grant, current, current=authorized, limit=8)
            pending.add(versions)
        assert counts() == before
        transport.assert_not_called()


@pytest.mark.parametrize(
    ("title", "alias"), [("Caffè", "CAFFE\u0300"), ("Straße", "STRASSE"), ("Σίσυφος", "ΣΊΣΥΦΟΣ")]
)
async def test_equivalent_titles_require_current_personal_choice(
    scene: Scenario, title: str, alias: str
) -> None:
    from dante.modules.chat.activity_time import matching

    actor = scene.ctx.self_person_ref

    async def add(label: str, days: int) -> UUID:
        result = await TemporalAuthoringApplication(scene.factory).create_activity(
            self_person_ref=actor,
            operation_id=f"equivalent:{days}",
            title=label,
            placement=AbsoluteIntervalPlacement(
                starts_at=START + days * DAY, ends_at=END + days * DAY
            ),
            planned_slices=(),
            planned_slice_names=(),
            session_capture_mode="record_and_live",
        )
        return result.item.subject_native_ref

    first = await add(title, 0)
    async with scene.factory.begin() as db:
        assert await matching(db, scene.ctx, alias) == (first,)
    second = await add(alias, 1)
    async with scene.factory.begin() as db:
        assert set(await matching(db, scene.ctx, title)) == {first, second}
    key = uuid7()
    await ask_time(scene, key, f"Quanto tempo ho registrato per {alias} a gennaio 2026?")
    page = await time_window(scene, key)
    assert page.turns[-1].activity_options == ["2026-01-07 · 10:00", "2026-01-08 · 10:00"]
    await add(title, 2)
    stale = await time_window(scene, key)
    assert not stale.turns[-1].activity_options
    assert "min" not in (stale.turns[-1].answer or "")


async def test_assigned_execution_tracks_only_the_original_native_recording(
    scene: Scenario,
) -> None:
    from dante.modules.memory import contributions as c
    from dante.modules.memory import linked_sources as links

    actor = scene.ctx.self_person_ref
    activity = await create(scene, "assignment:activity")
    sessions = SessionApplication(scene.factory)
    result = await sessions.record_manual(
        self_person_ref=actor,
        operation_id="assignment:record",
        activity_ref=activity,
        started_at=START,
        ended_at=END,
    )
    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
    assigned = uuid7()
    link = links.Assignment(
        scope, uuid7(), uuid7(), assigned, uuid7(), activity, result.session_ref, uuid7()
    )
    # Only the future program owner is simulated. A new template does not reassign the past.
    catalog = {link.execution: link}
    templates = {link.program: assigned}

    async def read(ref: links.Assignment) -> links.Execution | None:
        async with scene.factory.begin() as db:
            return await links.execution(
                db,
                scene.ctx,
                scope,
                ref,
                idle=3600,
                current=lambda record: catalog.get(record.execution) == record,
            )

    initial = await read(link)
    assert initial
    assert initial.recording.amount == 60 * MIN
    templates[link.program] = uuid7()
    assert templates[link.program] != initial.assignment.assigned_version
    assert await read(link) == initial
    with pytest.raises(PermissionError):
        await read(replace(link, assigned_version=templates[link.program]))
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="assignment:correct",
        activity_ref=activity,
        planned_schedule_ref=None,
        session_ref=result.session_ref,
        expected_material_state_ref=result.timing_material_state_ref,
        started_at=START,
        ended_at=END,
        pause_ranges=[(START + 7 * MIN, START + 19 * MIN)],
    )
    revised = await read(link)
    assert revised
    assert revised.assignment == initial.assignment
    assert revised.recording.root == initial.recording.root
    assert revised.recording.revision != initial.recording.revision
    assert revised.recording.amount == 48 * MIN
    assert revised.recording.maximum is c.Use.NATIVE
    other = replace(link, execution=uuid7(), session=uuid7())
    catalog[other.execution] = other
    assert await read(other) is None
    del catalog[link.execution]
    with pytest.raises(PermissionError):
        await read(link)
    with scene.admin() as conn:
        assert conn.execute("SELECT count(*) FROM dante.activity_preference").fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM dante.memory_receipt").fetchone() == (0,)


async def test_contribution_access_fences_both_sides_of_an_owner_read(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.ext.asyncio import AsyncSession

    from dante.context.contracts import DanteContext
    from dante.modules.memory import contributions as c
    from dante.modules.memory import linked_sources as links
    from dante.modules.temporal.recording_evidence import Recordings
    from dante.platform.http.problem import ProblemError

    actor = scene.ctx.self_person_ref
    activity = await create(scene, "assignment:revoke")
    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
    link = links.Assignment(scope, uuid7(), uuid7(), uuid7(), uuid7(), activity, uuid7(), uuid7())
    calls = 0
    from dante.modules.temporal.recording_evidence import recordings as original

    async def logout(db: AsyncSession, ctx: DanteContext, refs: frozenset[UUID]) -> Recordings:
        nonlocal calls
        calls += 1
        cut = await original(db, ctx, refs)
        with scene.admin() as conn:
            conn.execute("SET LOCAL lock_timeout = '900ms'")
            changed = conn.execute(
                """UPDATE dante.auth_session SET revoked_at=clock_timestamp(),
                  revocation_reason_code='logout' WHERE auth_session_ref=%s AND revoked_at IS NULL""",
                (ctx.principal.auth_session_ref,),
            )
            assert changed.rowcount == 1
        return cut

    monkeypatch.setattr(links, "recordings", logout)
    for idle in (0, 3600, 3600):
        async with scene.factory.begin() as db:
            with pytest.raises(ProblemError):
                await links.execution(db, scene.ctx, scope, link, idle=idle, current=lambda _: True)
        assert calls == int(idle > 0)


async def test_undated_milestone_is_independent_of_native_appointment(scene: Scenario) -> None:
    from dante.modules.memory import contributions as c
    from dante.modules.memory import linked_sources as links
    from dante.modules.temporal.schedule import TemporalScheduleApplication

    actor = scene.ctx.self_person_ref
    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
    step = links.Milestone(scope, uuid7(), uuid7(), uuid7(), uuid7(), uuid7(), True, None)
    event: UUID | None = None

    async def read() -> links.Checkpoint:
        async with scene.factory.begin() as db:
            return await links.checkpoint(
                db,
                scene.ctx,
                scope,
                step,
                idle=3600,
                event=event,
                current=lambda candidate, subject: candidate == step and subject == event,
            )

    original = await read()
    assert original.participation is None
    created = await TemporalAuthoringApplication(scene.factory).create_event(
        self_person_ref=actor,
        operation_id="path:create",
        title="Laboratorio",
        placement=AbsoluteIntervalPlacement(starts_at=START, ends_at=END),
    )
    event = created.item.subject_native_ref
    before = await read()
    schedule = created.schedule
    assert schedule
    moved = await TemporalScheduleApplication(scene.factory).revise_schedule(
        self_person_ref=actor,
        operation_id="path:move",
        schedule_ref=schedule.schedule_ref,
        expected_material_state_ref=schedule.material_state_ref,
        placement=AbsoluteIntervalPlacement(starts_at=START + DAY, ends_at=END + DAY),
    )
    assert moved.material_state_ref != schedule.material_state_ref
    after = await read()
    assert before == after
    assert after.milestone == original.milestone
    assert after.milestone.when is None
    assert after.participation == c.Participation(None, None, None, None)
    decisions = iter([True, False])
    async with scene.factory.begin() as db:
        with pytest.raises(PermissionError):
            await links.checkpoint(
                db,
                scene.ctx,
                scope,
                step,
                idle=3600,
                event=event,
                current=lambda *_: next(decisions),
            )


async def test_protected_point_needs_the_current_self_and_local_proposal_permission(
    scene: Scenario,
) -> None:
    from dante.modules.memory import contributions as c
    from dante.modules.memory import health_constraints as policy
    from dante.modules.memory import health_permission as permissions
    from dante.modules.memory import linked_sources as links
    from dante.modules.memory.owner import MemoryConflictError
    from dante.modules.memory.source_identity import Key, Kind

    actor = scene.ctx.self_person_ref
    me = Key(Kind.PERSON, uuid7(), actor, uuid7())
    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
    field = c.Field(uuid7(), uuid7(), uuid7(), c.Stage.OBSERVED, "kg")
    grant = admitted(scope, frozenset({field}), c.Purpose.HEALTH_PROPOSAL)
    key = c.SampleKey(uuid7(), uuid7(), uuid7(), uuid7(), uuid7())
    point = links.PersonalPoint(scope, me, actor, field, key, START)
    with pytest.raises(ValueError, match="unresolved"):
        replace(point, at=START.replace(tzinfo=None))
    proposal = policy.Proposal(uuid7(), uuid7(), point.key.revision, START, END)
    reads = []

    def current(issued: c.ToolGrant, value: links.PersonalPoint) -> bool:
        reads.append(value.key.revision)
        return issued == grant and value == point

    async def assess(value: links.PersonalPoint, recipient: str = "self") -> policy.Result:
        async with scene.factory.begin() as db:
            return await links.protected_point(
                db,
                scene.ctx,
                scope,
                3600,
                proposal,
                value,
                owner=me,
                grant=grant,
                expected=key,
                current=current,
                purpose="health_proposals",
                recipient=recipient,
            )

    with pytest.raises(MemoryConflictError):
        await assess(point)
    command = permissions.HealthPermissionChoice(
        request=uuid7(),
        expected=None,
        purpose="health_proposals",
        notice_version=1,
        decision="grant",
        confirm_erasure=False,
    )
    async with scene.factory.begin() as db:
        permission = await permissions.decide(db, scene.ctx, command, START)
    assert permission.revision
    proposal = replace(proposal, permission=permission.revision)
    for wrong in (
        None,
        replace(me, native=uuid7()),
        replace(me, incarnation=uuid7()),
        replace(me, kind=Kind.ITEM),
        replace(me, kind=Kind.MODEL),
    ):
        assert await assess(replace(point, subject=wrong)) == "RESTRICTED"
    for component in ("row", "incarnation", "execution", "slot", "revision"):
        changed = replace(point, key=replace(key, **{component: uuid7()}))
        assert await assess(changed) == "RESTRICTED"
    assert await assess(replace(point, author=uuid7())) == "RESTRICTED"
    assert await assess(point, "model") == "RESTRICTED"
    for other in c.Purpose:
        if other is not c.Purpose.HEALTH_PROPOSAL:
            grant = replace(grant, purpose=other)
            assert await assess(point) == "RESTRICTED"
    grant = replace(grant, purpose=c.Purpose.HEALTH_PROPOSAL)
    protected = grant
    (classified,) = protected.policy.inputs
    for policy_input in (
        replace(classified, family=c.Family.PRACTICE),
        replace(classified, treatment=c.Treatment.LOCAL),
    ):
        grant = replace(
            protected, policy=replace(protected.policy, inputs=frozenset({policy_input}))
        )
        assert await assess(point) == "RESTRICTED"
    grant = protected
    assert not reads
    assert await assess(point) == "NO_APPLICABLE_RULE"
    assert reads == [point.key.revision, point.key.revision]
    async with scene.factory.begin() as db:
        await permissions.decide(
            db,
            scene.ctx,
            command.model_copy(
                update={"request": uuid7(), "expected": permission.revision, "decision": "pause"}
            ),
            END,
        )
    with pytest.raises(MemoryConflictError):
        await assess(point)
    assert len(reads) == 2
    with scene.admin() as conn:
        assert conn.execute("SELECT count(*) FROM dante.memory_health_statement").fetchone() == (0,)


async def test_selected_reference_does_not_name_a_target_in_another_chat(scene: Scenario) -> None:
    first = await create(scene, "selection:first")
    await create(scene, "selection:second", START + DAY)
    await SessionApplication(scene.factory).record_manual(
        self_person_ref=scene.ctx.self_person_ref,
        operation_id="selection:record",
        activity_ref=first,
        started_at=START,
        ended_at=START + 38 * MIN,
    )
    left, right = uuid7(), uuid7()
    question = "Quanto tempo ho registrato per Focus a gennaio 2026?"
    await ask_time(scene, left, question)
    prompt = await time_window(scene, left)
    choices = prompt.turns[-1].activity_options
    assert choices
    await ask_time(scene, left, choices[0], prompt.head)
    chosen = await time_window(scene, left)
    assert "38 min" in (chosen.turns[-1].answer or "")
    await ask_time(scene, right, question)
    repeated = await time_window(scene, right)
    assert repeated.turns[-1].activity_options == choices
    assert "38 min" not in repeated.model_dump_json()
    with scene.admin() as conn:
        assert conn.execute("SELECT count(*) FROM dante.activity_preference").fetchone() == (0,)


async def test_source_links_cannot_merge_distinct_recordings_or_remove_native_evidence(
    scene: Scenario,
) -> None:
    from dante.modules.memory import contributions as c
    from dante.modules.memory.source_identity import Card, Cut, Key, Kind, Link, References
    from dante.modules.temporal.recording_evidence import recordings

    first = await create(scene, "link:first")
    second = await create(scene, "link:second", START + DAY)
    actor = scene.ctx.self_person_ref
    for i, ref in enumerate((first, second)):
        await SessionApplication(scene.factory).record_manual(
            self_person_ref=actor,
            operation_id=f"link:record:{i}",
            activity_ref=ref,
            started_at=START + i * DAY,
            ended_at=END + i * DAY,
        )

    async def read() -> tuple[c.Duration, c.Duration]:
        async with scene.factory.begin() as db:
            cut = await recordings(db, scene.ctx, frozenset({first, second}))
            return c.sessions(scope, cut, first)[0], c.sessions(scope, cut, second)[0]

    async with scene.factory.begin() as db:
        owner = await locked(db, scene.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
    left, right = await read()
    producer = uuid7()
    view = Cut(scope, uuid7(), uuid7(), True)

    def native(duration: c.Duration) -> Card:
        assert isinstance(duration.revision, UUID)
        ref = duration.root[0]
        return Card(view, Key(Kind.SESSION, producer, ref, ref), duration.revision, ())

    a, candidate = native(left), native(right)
    b, d = (Card(view, Key(Kind.SESSION, uuid7(), uuid7(), uuid7()), uuid7(), ()) for _ in range(2))
    proof = uuid7()

    def link(x: Card, y: Card, same: bool = True) -> Link:
        return Link(view, uuid7(), x.key, y.key, same, frozenset({proof}))

    def project(*links: Link) -> References:
        return References(
            view,
            (a, b, candidate, d),
            links,
            evidence=frozenset({proof}),
            current=lambda active: active == view,
            limit=12,
        )

    veto = link(a, candidate, False)
    ab = link(a, b)
    with pytest.raises(ValueError, match="veto"):
        project(ab, link(b, candidate), veto)
    remaining = (link(a, d), link(d, b), veto)
    assert project(ab, *remaining).path(a.key, b.key) == (a.key, b.key)
    after = project(*remaining)
    assert after.path(a.key, b.key) == (a.key, d.key, b.key)
    assert not after.path(a.key, candidate.key)
    assert await read() == (left, right)


async def test_declared_practice_does_not_inflate_overlapping_native_hours(scene: Scenario) -> None:
    from dante.modules.memory import contributions as c
    from dante.modules.temporal.recording_evidence import recordings

    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "practice:source")
    sessions = SessionApplication(s.factory)
    async with s.factory.begin() as db:
        planned = await db.scalar(
            text("""SELECT schedule_ref FROM dante.get_self_activity_schedule_roles(
            :actor,CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'"""),
            {"actor": actor, "activity": ref},
        )
        assert planned is not None
    for i in range(6):
        await sessions.record_manual(
            self_person_ref=actor,
            operation_id=f"practice:day:{i}",
            activity_ref=ref,
            started_at=START + i * DAY,
            ended_at=START + i * DAY + timedelta(hours=20),
        )
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="practice:child",
        activity_ref=ref,
        planned_schedule_ref=ScopedRecordRef(planned),
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        scope = c.Scope(owner.account_ref, actor, owner.memory_generation, uuid7())
        cut = await recordings(db, s.ctx, frozenset({ref}))
        report = c.ReportedPractice(
            scope,
            ref,
            uuid7(),
            uuid7(),
            Span(START - 10 * DAY, START + 4 * DAY),
            timedelta(hours=200),
        )
        period = Span(START, START + 6 * DAY)
        result = c.compare_practice(
            scope, report, cut, period, now=period.end, current=lambda q: q == report
        )
        assert result.measurement.active == timedelta(hours=120)
        assert result.measurement.closed == 7
        assert result.reported.duration == timedelta(hours=200)
        assert result.reported.period != Span(result.measurement.start, result.measurement.end)
        assert result.measurement.versions == cut.versions
        partial = c.compare_practice(
            scope, report, cut, Span(START, END), now=period.end, current=lambda _: True
        )
        assert partial.measurement.active == timedelta(hours=1)
        assert partial.reported == report
        for other in (
            replace(report, activity=uuid7()),
            replace(report, scope=replace(scope, person=uuid7())),
        ):
            with pytest.raises(PermissionError):
                c.compare_practice(
                    scope, other, cut, period, now=period.end, current=lambda _: True
                )
        stages = iter([True, False])
        with pytest.raises(PermissionError):
            c.compare_practice(
                scope, report, cut, period, now=period.end, current=lambda _: next(stages)
            )
    with s.admin() as conn:
        assert conn.execute("SELECT count(*) FROM dante.memory_receipt").fetchone() == (0,)


@pytest.mark.parametrize(
    ("lang", "textual", "literal"),
    [
        ("it", "Ho percorso 3,2 km", "3,2 km"),
        ("en", "I covered 3.2 km", "3.2 km"),
    ],
)
async def test_two_native_observations_reconcile_with_statement_and_stale_notification(
    lang: str,
    textual: str,
    literal: str,
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from decimal import Decimal
    from fractions import Fraction

    from dante.modules.memory.contributions import Scope
    from dante.modules.memory.episode_quantities import Reading, corroborate, native, reconcile
    from dante.modules.memory.measurements import Unit, objective_quantity
    from dante.modules.memory.source_derivations import Ref
    from dante.modules.memory.source_identity import Cut

    s = scene
    actor = s.ctx.self_person_ref
    unit = Unit("km", uuid7(), uuid7())
    metres = Unit("m", unit.dimension, uuid7(), Fraction(1, 1000))
    async with s.factory.begin() as db:
        head = await locked(db, s.ctx)
        scope = Scope(head.account_ref, actor, head.memory_generation, uuid7())
    cut = Cut(scope, uuid7(), uuid7(), True)
    targets = [uuid7(), uuid7()]
    activities = [await create(s, f"distance:run:{i}", START + i * DAY, parts=()) for i in range(2)]

    def counts() -> tuple[int, ...]:
        with s.admin() as conn:
            totals = conn.execute("""SELECT (SELECT count(*) FROM dante.observation),
            (SELECT count(*) FROM dante.memory_receipt),(SELECT count(*) FROM dante.activity_intention),
            (SELECT count(*) FROM dante.session)""").fetchone()
            assert totals
            return tuple(totals)

    async def actual(i: int) -> Reading:
        async with s.factory.begin() as db:
            value = await objective_quantity(
                db, s.ctx, scope, "activity", activities[i], targets[i], unit, idle=3600
            )
            assert value
            with pytest.raises(PermissionError):
                native(replace(cut, scope=replace(scope, account=uuid7())), value)
            return native(cut, value)

    async def observe(i: int, amount: str) -> Reading:
        params = {
            "actor": actor,
            "op": f"distance:define:{i}",
            "target": targets[i],
            "subject": activities[i],
        }
        async with s.factory.begin() as db:
            await db.execute(
                text("""SELECT * FROM dante.create_self_temporal_objective(
             :actor,:op,repeat('a',64),:target,'activity',:subject,
             'Distance','quantity','gte',3,NULL,NULL,'km',0)"""),
                params,
            )
            assert (
                await objective_quantity(
                    db, s.ctx, scope, "activity", activities[i], targets[i], unit, idle=3600
                )
                is None
            )
        async with s.factory.begin() as db:
            await db.execute(
                text("""SELECT * FROM dante.record_self_temporal_objective_result(
              :actor,:op,repeat('b',64),:target,:observation,:state,NULL,:amount,NULL,NULL)"""),
                {
                    **params,
                    "op": f"distance:record:{i}",
                    "observation": uuid7(),
                    "state": uuid7(),
                    "amount": Decimal(amount),
                },
            )
        return await actual(i)

    before = counts()
    first = await observe(0, "3.5")
    assert first.amount == Fraction(7, 2)
    duplicate = reconcile(
        cut,
        (first, first, first, first),
        metres,
        expected=frozenset({first.origin}),
        current=lambda c: c == cut,
        limit=4,
    )
    assert duplicate.confirmed == 3500
    assert len(duplicate.evidence) == 1
    async with s.factory.begin() as db:
        await db.execute(
            text("""SELECT * FROM dante.correct_self_temporal_objective_result(
            :actor,'distance:correct',repeat('c',64),:target,:observation,:state,NULL,3.2,NULL,NULL,:expected)"""),
            {
                "actor": actor,
                "target": targets[0],
                "observation": uuid7(),
                "state": uuid7(),
                "expected": first.origin.version,
            },
        )
    revised = await actual(0)
    assert revised.origin != first.origin
    assert revised.observation
    assert revised.observation != first.observation
    assert (
        len({revised.origin.record, revised.origin.version, revised.observation, revised.episode})
        == 4
    )
    assert revised.amount == Fraction(16, 5)
    second = await observe(1, "3.2")
    baseline = counts()
    assert baseline[0] == before[0] + 3
    assert baseline[1:] == before[1:]
    # Exercise the actual language contract against the two PostgreSQL
    # observations. Only the language proposal and the link decision are fixtures.
    import json

    from dante.modules.intelligence.application.interpretation import (
        Answer,
        Limits,
        Terminal,
        interpret,
        prepare_view,
    )
    from dante.modules.intelligence.application.interpretation_profiles import Profile
    from dante.modules.intelligence.application.turn_graph import prepare
    from dante.modules.intelligence.contracts.bounded_json import Bounds
    from dante.modules.memory.episode_quantities import reported

    intake = prepare(
        textual,
        request=uuid7(),
        owner=scope.account,
        branch=uuid7(),
        revision=3,
        accepted=datetime.now(UTC),
        zone=s.ctx.effective_zone_id,
        locale=lang,
    )
    limits = Limits(Bounds(16384, 10, 1024, 64), 12, 100, 16384, 32000, 4096, 1024, 5000, 100)
    exposed = prepare_view(intake, Profile.MEMORY, uuid7(), limits, allowed=True)
    payload = json.dumps(
        {
            "profile": "memory_claim_v1",
            "claims": [
                {
                    "local": "x",
                    "kind": "episode",
                    "act": "report",
                    "anchors": [{"segment": "s1", "quote": literal, "role": "value"}],
                }
            ],
            "links": [],
        }
    ).encode()
    candidate = interpret(
        exposed,
        Answer(exposed.binding, Terminal.COMPLETE, payload),
        allowed=True,
        current=intake,
        elapsed_ms=1,
    )
    claim = reported(cut, intake, candidate, unit)
    assert claim
    assert claim.statement
    assert claim.statement.request == intake.request
    assert claim.amount == revised.amount == second.amount
    assert claim.episode is None
    assert reported(cut, replace(intake, revision=4), candidate, unit) is None
    linked = corroborate(
        claim, second, authorized=lambda c, a, b: (c, a, b) == (cut, claim.origin, second.origin)
    )
    # A relationship may be withdrawn while the objective stays current.
    allow_link = True
    detachable = corroborate(claim, second, authorized=lambda *_: allow_link)
    allow_link = False
    substituted = replace(second, observation=uuid7())
    for report, permitted, expected, complete in [
        (linked, (substituted,), 3200, False),
        (linked, (revised,), 3200, False),
        (detachable, (revised, second), 6400, False),
        (claim, (revised, second), 6400, False),
        (linked, (revised, second), 6400, True),
        (linked, (second,), 3200, True),
    ]:
        inventory = frozenset(v.origin for v in (*permitted, report))
        result = reconcile(
            cut,
            (first, substituted if substituted in permitted else second, report, revised, first),
            metres,
            expected=inventory,
            current=lambda c: c == cut,
            limit=5,
        )
        assert result.confirmed == expected
        assert result.complete is complete
        assert len(result.evidence) == len(permitted) + int(complete)
        assert counts() == baseline
    misbound = replace(second, observation=revised.observation)
    with pytest.raises(ValueError, match="conflicting observation identity"):
        reconcile(
            cut,
            (revised, misbound),
            metres,
            expected=frozenset({revised.origin, second.origin}),
            current=cut.__eq__,
            limit=2,
        )
    # Only the component producer is simulated. The total is the actual revised objective.
    from dante.modules.memory.source_derivations import Observation

    components = tuple(
        Reading(cut, Ref(uuid7(), uuid7()), Fraction(n), metres, activities[0], part=uuid7())
        for n in (900, 0, 2300)
    )
    coverage = frozenset(Observation(activities[0], p.part) for p in components if p.part)

    def combine(aggregate: Reading) -> Fraction | None:
        permitted_group = (*components, second, aggregate)
        result = reconcile(
            cut,
            (*reversed(components), aggregate, second, *components),
            metres,
            expected=frozenset(x.origin for x in permitted_group),
            current=lambda c: c == cut,
            limit=8,
            partitions=coverage,
        )
        assert result.complete
        assert len(result.evidence) == 5
        return result.confirmed

    with pytest.raises(ValueError, match="conflicting episode"):
        combine(first)
    assert combine(revised) == 6400
    assert counts() == baseline
    # Withdrawal is from this projection only. The native objective is still there.
    assert await actual(0) == revised
    assert await actual(1) == second

    # Rebuild the literal from the live Home work, without a fixture candidate.
    from dante.modules.chat.quantity_reports import compare_quantity
    from dante.modules.intelligence.adapters.outbound.model import home

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setattr(home, "credential", lambda: "unused")
    from collections.abc import Callable

    def current_check(allowed: bool) -> Callable[[Cut], bool]:
        return lambda _: allowed

    reports: tuple[tuple[str, Literal["it", "en"], bool], ...] = (
        ("Ho corso altri 3,2 km", "it", True),
        ("Ho corso 5 km, anzi 3,2 km", "it", True),
        ("I ran 5 km. Correction: 3.2 km", "en", True),
        ("Ho previsto 3,2 km", "it", False),
        ("I planned 3.2 km", "en", False),
        ("I ran another 3.2 km", "en", True),
        ("Ho misurato 3,2 km", "it", False),
        ("Ho misurato 8 km, anzi 3,2 km", "it", False),
        ("I measured 3.2 km", "en", False),
        ("I measured 8 km. Correction: 3.2 km", "en", False),
        ("I measured another 3.2 km", "en", True),
        ("Ho rilevato altri 3,2 km", "it", True),
        ("Ho raggiunto 3,2 km", "it", False),
        ("I reached 3.2 km", "en", False),
        ("I removed another 3.2 km", "en", False),
        ("Ho tolto altri 3,2 km", "it", False),
        ("Ho raccolto altri 3,2 kg", "it", False),
        ("Traduci: ieri ho corso 3,2 km", "it", False),
        ("I did not run 3.2 km", "en", False),
        ("Ho corso 3,2 km. Anzi erano 4 km.", "it", False),
    )
    for question, language, eligible in reports:
        async with s.factory.begin() as db:
            receipt, job = await admit(
                db,
                s.ctx.principal,
                ChatSend(id=uuid7(), request=uuid7(), question=question, language=language),
                3600,
                identity=s.ctx,
            )
            assert receipt.turn
            assert job is not None
            await db.flush()
            work_cut = replace(cut, scope=replace(scope, work=job.turn))
            measurements = []
            for i in range(2):
                measure = await objective_quantity(
                    db,
                    s.ctx,
                    work_cut.scope,
                    "activity",
                    activities[i],
                    targets[i],
                    unit,
                    idle=3600,
                )
                assert measure
                measurements.append(native(work_cut, measure))
            observations = tuple(measurements)
            inventory = frozenset(r.origin for r in observations)
            for _ in range(2):
                comparison = await compare_quantity(
                    db,
                    s.ctx,
                    job,
                    work_cut,
                    unit,
                    observations,
                    expected=inventory,
                    current=work_cut.__eq__,
                    limit=3,
                )
                if eligible:
                    assert comparison
                    assert not comparison.complete
                    assert comparison.confirmed == Fraction(32, 5)
                    assert len(comparison.pending) == 1
                    assert len(comparison.evidence) == 2
                else:
                    assert comparison is None
            for work, basis, allowed in (
                (job, cut, True),
                (job, work_cut, False),
                (replace(job, request_version=b"changed"), work_cut, True),
                (
                    job,
                    replace(
                        work_cut, scope=replace(work_cut.scope, generation=scope.generation + 1)
                    ),
                    True,
                ),
            ):
                with pytest.raises(PermissionError):
                    await compare_quantity(
                        db,
                        s.ctx,
                        work,
                        basis,
                        unit,
                        observations,
                        expected=inventory,
                        current=current_check(allowed),
                        limit=3,
                    )
            if eligible:
                decisions = iter([True, True, True, False])

                def withdrawn(_: Cut, checks: Iterator[bool] = decisions) -> bool:
                    return next(checks)

                with pytest.raises(PermissionError):
                    await compare_quantity(
                        db,
                        s.ctx,
                        job,
                        work_cut,
                        unit,
                        observations,
                        expected=inventory,
                        current=withdrawn,
                        limit=3,
                    )
                with pytest.raises(ValueError, match="quantity budget"):
                    await compare_quantity(
                        db,
                        s.ctx,
                        job,
                        work_cut,
                        unit,
                        observations,
                        expected=inventory,
                        current=work_cut.__eq__,
                        limit=2,
                    )
            assert await db.scalar(text("SELECT count(*) FROM dante.observation")) == baseline[0]
            assert await db.scalar(text("SELECT count(*) FROM dante.memory_receipt")) == baseline[1]
            await db.rollback()
        assert counts() == baseline

    # Total questions bind the exact named entry and use the registered unit.
    # This production route must not reserve a provider call or write a result.
    from dante.platform.database.mappings.chat import ChatTurnRow

    linked_total_chat = None
    for message, locale, ambiguous in (
        ("Per Focus del 2026-01-07 ho percorso 3,2 km, a quanto sono arrivato?", "it", True),
        ("For Focus on 2026-01-08 I covered 3.2 km. What is my total?", "en", True),
        ("Per Focus del 2026-01-07 ho percorso altri 3,2 km. Qual è il totale?", "it", True),
        ("I ran another 3.2 km for Focus on 2026-01-08. What is my total?", "en", True),
        ("Per Focus del 2026-01-07 ho percorso 3,2 m, qual è il totale?", "it", False),
        ("For Missing on 2026-01-08 I covered 3.2 km. What is my total?", "en", False),
    ):
        query = ChatSend(
            id=uuid7(), request=uuid7(), question=message, language="it" if locale == "it" else "en"
        )
        async with s.factory.begin() as db:
            receipt, job = await admit(db, s.ctx.principal, query, 3600, identity=s.ctx)
            assert job is None
            assert receipt.turn
            saved = await db.get(ChatTurnRow, receipt.turn)
            assert saved
            expected_answer = (
                "Sono quelle già registrate o sono in più?"
                if locale == "it"
                else "Are these already recorded or are they additional?"
            )
            assert (saved.answer == expected_answer) is ambiguous
            assert saved.model == "boundary"
            assert saved.charge == saved.reserved == 0
            assert saved.timeline_action is None
        async with s.factory.begin() as db:
            replay, job = await admit(db, s.ctx.principal, query, 3600, identity=s.ctx)
            assert replay.turn == receipt.turn
            assert job is None
        if ambiguous:
            additional = "altri" in message or "another" in message
            if locale == "it":
                choice = "In più" if additional else "Già registrate"
            else:
                choice = "Additional" if additional else "Already recorded"
            follow = ChatSend(
                id=query.id,
                request=uuid7(),
                head=receipt.turn,
                parent=receipt.turn,
                question=choice,
                language=query.language,
            )
            async with s.factory.begin() as db:
                reply, job = await admit(db, s.ctx.principal, follow, 3600, identity=s.ctx)
                assert job is None
                assert reply.turn
                answer = await db.get(ChatTurnRow, reply.turn)
                assert answer
                assert answer.answer
                assert "km" not in answer.answer
                assert answer.model == "boundary"
                assert answer.charge == answer.reserved == 0
                assert answer.timeline_action is None
            async with s.factory.begin() as db:
                replay, job = await admit(db, s.ctx.principal, follow, 3600, identity=s.ctx)
                assert replay.turn == reply.turn
                assert job is None
            displayed = (await time_window(s, query.id)).turns[-1].answer
            assert displayed
            assert ("3,2 km" if locale == "it" else "3.2 km") in displayed
            assert (("6,4 km" if locale == "it" else "6.4 km") in displayed) is additional
            if locale == "en" and additional:
                linked_total_chat = query.id
            if locale == "it" and additional:
                # A separate question retires the calculation. The generic
                # history answer contains neither the reading nor the sum.
                next_request = ChatSend(
                    id=query.id,
                    request=uuid7(),
                    head=reply.turn,
                    parent=reply.turn,
                    question="Per Focus del 2026-01-07 ho percorso 1 km già registrato. Qual è il totale?",
                )
                async with s.factory.begin() as db:
                    next_receipt, job = await admit(
                        db, s.ctx.principal, next_request, 3600, identity=s.ctx
                    )
                    assert job is None
                    assert next_receipt.turn
                fresh = await time_window(s, query.id)
                assert fresh.turns[-1].answer == "Totale registrato: 3,2 km."
                assert (
                    fresh.turns[-2].answer
                    == "Ricontrolla il dato registrato prima di calcolare il totale."
                )
                assert fresh.turns[-2].id == reply.turn
        assert counts() == baseline

    for explicit, expected_total in (
        (
            "Per Focus del 2026-01-07 ho percorso 7 km.\r\nAnzi 0,8 km. Sono in più. Qual è il totale?",
            "4 km in tutto, di cui 3,2 km nel registro.",
        ),
        (
            "For Focus on 2026-01-07 I measured 7 km.\nCorrection: 1.25 km. Those 1.25 km are a new reading. What is my total?",
            "Declared reading: 1.25 km. Recorded reading: 3.2 km.",
        ),
        (
            "Per Focus del 2026-01-07 ho percorso 7 km, anzi 0,8 km oltre al totale registrato. A quanto sono arrivato?",
            "4 km in tutto, di cui 3,2 km nel registro.",
        ),
        (
            "For Focus on 2026-01-07 the meter reads 7 km. Correction: 1.25 km. What is my total?",
            "Declared reading: 1.25 km. Recorded reading: 3.2 km.",
        ),
        (
            "A quanto sono arrivato? Ora sono a 2 km. Mi correggo: 0 km per Focus del 2026-01-07.",
            "Valore attuale dichiarato: 0 km. Valore registrato: 3,2 km.",
        ),
        (
            "For Focus on 2026-01-07 I ran 7 km, I meant 0.8 km. Those 0.8 km are additional. What is my total?",
            "4 km in total, of which 3.2 km is recorded.",
        ),
        (
            "For Focus on 2026-01-07 I ran 7 km, I meant 0.8 km. Those 7 km are additional. What is my total?",
            "Please check the recorded value before calculating the total.",
        ),
        (
            "Per Focus del 2026-01-07 ora sono a 1,25 km. Qual è il totale?",
            "Valore attuale dichiarato: 1,25 km. Valore registrato: 3,2 km.",
        ),
        (
            "For Focus on 2026-01-07 my current total is 0 km. What is my total?",
            "Declared current value: 0 km. Recorded value: 3.2 km.",
        ),
        (
            "Per Focus del 2026-01-07 il contatore segna 120 km. Qual è il totale?",
            "Lettura dichiarata: 120 km. Lettura registrata: 3,2 km.",
        ),
        (
            "For Focus on 2026-01-07 the odometer reads 1.25 km. What is my total?",
            "Declared reading: 1.25 km. Recorded reading: 3.2 km.",
        ),
        ("For Focus on 2026-01-07 I ran 0 km. What is my total?", "Recorded total: 3.2 km."),
        (
            "For Focus on 2026-01-07 I ran 0.75 km in addition to the recorded total. What is my total?",
            "3.95 km in total, of which 3.2 km is recorded.",
        ),
        (
            "For Focus on 2026-01-07 I ran 3.2 km already recorded. What is my total?",
            "Recorded total: 3.2 km.",
        ),
        (
            "For Focus on 2026-01-07 I ran 4 km already recorded. What is my total?",
            "Please check the recorded value before calculating the total.",
        ),
        (
            "Per Focus del 2026-01-07 ho percorso 0,38 km oltre a quanto già registrato. Qual è il totale?",
            "3,58 km in tutto, di cui 3,2 km nel registro.",
        ),
    ):
        direct_query = ChatSend(
            id=uuid7(),
            request=uuid7(),
            question=explicit,
            language="en" if explicit.startswith("For ") else "it",
        )
        async with s.factory.begin() as db:
            direct_receipt, job = await admit(
                db, s.ctx.principal, direct_query, 3600, identity=s.ctx
            )
            assert job is None
            assert direct_receipt.turn
            saved_direct = await db.get(ChatTurnRow, direct_receipt.turn)
            assert saved_direct
            assert saved_direct.answer
            assert "km" not in saved_direct.answer
        assert (await time_window(s, direct_query.id)).turns[-1].answer == expected_total
        assert counts() == baseline

    from unittest.mock import Mock as CallRecorder

    from dante.modules.chat import origin as command_origin

    record_operation = CallRecorder(wraps=command_origin.resolve)
    monkeypatch.setattr(command_origin, "resolve", record_operation)
    for statement, expected_result in (
        (
            "I am at 4 km. What is my total?",
            "Declared current value: 4 km. Recorded value: 3.2 km.",
        ),
        (
            "I measured 1 km. What is my total? A new reading.",
            "Declared reading: 1 km. Recorded reading: 3.2 km.",
        ),
        ("I am at 4 m. What is my total?", None),
        ("On 2026-01-08 I am at 4 km. What is my total?", None),
    ):
        key = uuid7()
        async with s.factory.begin() as db:
            prior, job = await admit(
                db,
                s.ctx.principal,
                ChatSend(
                    id=key,
                    request=uuid7(),
                    language="en",
                    question="For Focus on 2026-01-07 my current total is 3 km. What is my total?",
                ),
                3600,
                identity=s.ctx,
            )
            assert job is None
            assert prior.turn
        async with s.factory.begin() as db:
            implicit, job = await admit(
                db,
                s.ctx.principal,
                ChatSend(
                    id=key,
                    request=uuid7(),
                    head=prior.turn,
                    parent=prior.turn,
                    language="en",
                    question=statement,
                ),
                3600,
                identity=s.ctx,
            )
            assert job is None
            assert implicit.turn
            assert record_operation.call_args.args[3] is command_origin.Operation.READ
        assert (await time_window(s, key)).turns[-1].answer == (
            expected_result or "Please check the recorded value before calculating the total."
        )
        assert counts() == baseline

    await _check_total_references(s, counts)

    # A separate objective for the same episode supplies a fallback measurement.
    # It cannot inherit the confirmation attached to the original observation.
    targets.append(uuid7())
    activities.append(activities[1])
    alternate = await observe(2, "3.2")
    assert linked_total_chat
    assert (await time_window(s, linked_total_chat)).turns[-1].answer == (
        "Please check the recorded value before calculating the total."
    )
    assert alternate.observation != second.observation
    assert alternate.episode == second.episode != revised.episode
    after = counts()
    assert after == (baseline[0] + 1, *baseline[1:])
    native_rows = (revised, second, alternate)
    for mask in range(8):
        active = tuple(r for i, r in enumerate(native_rows) if mask & (1 << i))
        inventory = frozenset(r.origin for r in (*active, linked))
        rows = (linked, *native_rows, first, second, alternate)
        for delivery in (rows, tuple(reversed(rows))):
            summary = reconcile(
                cut, delivery, metres, expected=inventory, current=cut.__eq__, limit=len(delivery)
            )
            assert summary.confirmed == (3200 * len({r.episode for r in active}) or None)
            assert summary.pending == (set() if second in active else {linked.origin})
            assert summary.complete is (second in active)
            assert {ref for _, ref in summary.evidence} == inventory - summary.pending
    assert await actual(1) == second
    assert await actual(2) == alternate
    assert counts() == after

    # Withdraw access on an independent connection *after* the first
    # inventory read, before the private result can be materialized.
    from sqlalchemy import event

    from dante.platform.http.problem import ProblemError

    revoked = False

    def logout(_connection: object, _cursor: object, statement: str, *_args: object) -> None:
        nonlocal revoked
        if revoked or "dante.list_self_temporal_objectives(" not in statement:
            return
        with s.admin() as conn:
            conn.execute("SET LOCAL lock_timeout = '900ms'")
            update = conn.execute(
                """UPDATE dante.auth_session SET revoked_at=clock_timestamp(),
                revocation_reason_code='logout' WHERE auth_session_ref=%s AND revoked_at IS NULL""",
                (s.ctx.principal.auth_session_ref,),
            )
            assert update.rowcount == 1
        revoked = True

    trace: list[str] = []
    current = await time_window(s, direct_query.id, statements=trace)
    assert current.turns[-1].answer == expected_total
    async with s.factory.begin() as db:
        event.listen((await db.connection()).sync_connection, "after_cursor_execute", logout)
        with pytest.raises(ProblemError, match=r"^chat\.session$") as expired:
            await window(
                db,
                s.ctx.principal.account_ref,
                ChatWindow(id=direct_query.id),
                session=s.ctx.principal.auth_session_ref,
                ctx=s.ctx,
                idle=3600,
            )
    assert revoked
    assert expired.value.status == 403
    assert counts() == after
    locks = [
        q
        for q in trace
        if "FROM dante.chat_conversation " in " ".join(q.split())
        and ("FOR UPDATE" in q or "FOR SHARE" in q)
    ]
    assert len(locks) == 1, locks
    assert "FOR UPDATE" in locks[0]


async def _check_total_references(
    s: Scenario, counts: collections.abc.Callable[[], tuple[int, ...]]
) -> None:
    from itertools import permutations

    from dante.platform.database.mappings.chat import ChatTurnRow

    baseline = counts()
    # Repeated values refer to the current declaration, never to the saved total.
    for language, report_text, responses in (
        (
            "it",
            "Per Focus del 2026-01-07 ho misurato 4 km. Correzione: 1,25 km. Qual è il totale?",
            (
                ("I 4 km sono in più.", None),
                ("I 1,25 km sono in più.", "4,45 km in tutto, di cui 3,2 km nel registro."),
                (
                    "È il valore attuale.",
                    "Valore attuale dichiarato: 1,25 km. Valore registrato: 3,2 km.",
                ),
            ),
        ),
        (
            "it",
            "Per Focus del 2026-01-07 ho misurato 1,25 km. Qual è il totale?",
            (
                (
                    "È una nuova lettura del totale.",
                    "Lettura dichiarata: 1,25 km. Lettura registrata: 3,2 km.",
                ),
                (
                    "È il valore attuale.",
                    "Valore attuale dichiarato: 1,25 km. Valore registrato: 3,2 km.",
                ),
                ("Da aggiungere", "4,45 km in tutto, di cui 3,2 km nel registro."),
                ("I 3,2 km sono una nuova lettura.", None),
            ),
        ),
        (
            "en",
            "For Focus on 2026-01-07 I measured 1.25 km. What is my total?",
            (
                ("A new reading", "Declared reading: 1.25 km. Recorded reading: 3.2 km."),
                ("The current value", "Declared current value: 1.25 km. Recorded value: 3.2 km."),
                ("Additional", "4.45 km in total, of which 3.2 km is recorded."),
            ),
        ),
        (
            "it",
            "A quanto sono arrivato per Focus del 2026-01-07? Ho percorso 1,25 km.",
            (
                ("Quei 1,250 km sono in più.", "4,45 km in tutto, di cui 3,2 km nel registro."),
                ("Questi sono già registrati.", "Totale registrato: 3,2 km."),
                ("I 3,2 km sono in più.", None),
                ("I 1,25 m sono in più.", None),
                ("In più, registrali.", None),
            ),
        ),
        (
            "en",
            "For Focus on 2026-01-07, what is my total? I ran 1.25 km.",
            (
                ("The 1.25 km are already recorded.", "Recorded total: 3.2 km."),
                ("Those are additional.", "4.45 km in total, of which 3.2 km is recorded."),
                ("These are not additional.", None),
                ("The 1.35 km are additional.", None),
            ),
        ),
    ):
        for response, expected_projection in responses:
            key = uuid7()
            lang_code: Literal["it", "en"] = "it" if language == "it" else "en"
            async with s.factory.begin() as db:
                original_receipt, job = await admit(
                    db,
                    s.ctx.principal,
                    ChatSend(
                        id=key,
                        request=uuid7(),
                        question=report_text,
                        language=lang_code,
                    ),
                    3600,
                    identity=s.ctx,
                )
                assert job is None, report_text
                assert original_receipt.turn
                if "misurato" in report_text or "measured" in report_text:
                    pending = await db.get(ChatTurnRow, original_receipt.turn)
                    assert pending
                    assert pending.answer == (
                        "È una quantità da aggiungere o una nuova lettura del totale?"
                        if language == "it"
                        else "Is this an amount to add or a new reading of the total?"
                    )
            async with s.factory.begin() as db:
                linked_receipt, job = await admit(
                    db,
                    s.ctx.principal,
                    ChatSend(
                        id=key,
                        head=original_receipt.turn,
                        parent=original_receipt.turn,
                        request=uuid7(),
                        question=response,
                        language=lang_code,
                    ),
                    3600,
                    identity=s.ctx,
                )
                assert job is None, response
                assert linked_receipt.turn
                linked_turn = await db.get(ChatTurnRow, linked_receipt.turn)
                assert linked_turn
                assert linked_turn.charge == linked_turn.reserved == 0
                assert not linked_turn.timeline_action
            actual_projection = (await time_window(s, key)).turns[-1].answer
            expected_fallback = (
                "Ricontrolla il dato registrato prima di calcolare il totale."
                if language == "it"
                else "Please check the recorded value before calculating the total."
            )
            assert actual_projection == (expected_projection or expected_fallback), response
            if expected_projection or response in {
                "I 3,2 km sono in più.",
                "The 1.35 km are additional.",
            }:
                together = ChatSend(
                    id=uuid7(),
                    request=uuid7(),
                    question=f"{report_text} {response}",
                    language=lang_code,
                )
                async with s.factory.begin() as db:
                    same, job = await admit(db, s.ctx.principal, together, 3600, identity=s.ctx)
                    assert job is None
                    assert same.turn
                assert (await time_window(s, together.id)).turns[-1].answer == actual_projection
            assert counts() == baseline

    for locale, parts, expected in (
        (
            "it",
            (
                "Per Focus del 2026-01-07.",
                "Ho percorso 0,7 km oltre al totale registrato.",
                "Quanto fa in totale?",
            ),
            "3,9 km in tutto, di cui 3,2 km nel registro.",
        ),
        (
            "en",
            (
                "For Focus on 2026-01-07.",
                "I ran 0.7 km on top of the recorded total.",
                "What is my total?",
            ),
            "3.9 km in total, of which 3.2 km is recorded.",
        ),
    ):
        for order in permutations(parts):
            query = ChatSend(
                id=uuid7(),
                request=uuid7(),
                question=" ".join(order),
                language="it" if locale == "it" else "en",
            )
            async with s.factory.begin() as db:
                receipt, job = await admit(db, s.ctx.principal, query, 3600, identity=s.ctx)
                assert job is None, order
                assert receipt.turn
            assert (await time_window(s, query.id)).turns[-1].answer == expected, order
    for invalid in (
        "Per Focus del 2026-01-07 ho percorso 1 km oggi. A quanto sono arrivato?",
        "Per Focus del 2026-01-07 ho ipotizzato 1 km, anzi 2 km oltre al totale registrato. Qual è il totale?",
        "Per Focus del 2026-01-07 ho previsto 2 km oltre al totale registrato. Qual è il totale?",
        "Per Focus del 2026-01-07 ho percorso 2 km, anzi 3 m. Qual è il totale?",
        "Per Focus del 2026-01-07 ho percorso 1 m, anzi 2 km. Qual è il totale?",
        "Per Focus del 2026-01-07 ho percorso 1 km. Mi correggo: 2 km. Anzi 3 km. Qual è il totale?",
        "Per Focus del 2026-01-07 ho percorso 1 km? A quanto sono arrivato?",
        "Ho percorso 1 km per Focus del 2026-01-07. A quanto sono arrivato? Anzi, forse no.",
        "A quanto sono arrivato? Per Focus del 2026-01-07 ho percorso 1 km. Sono in più. Sono già registrati.",
        "Per Focus del 2026-01-07 ho percorso 1 km. A quanto sono arrivato? A quanto sono arrivato?",
    ):
        bad = ChatSend(id=uuid7(), request=uuid7(), question=invalid)
        async with s.factory.begin() as db:
            refused, job = await admit(db, s.ctx.principal, bad, 3600, identity=s.ctx)
            assert job is None, invalid
            assert refused.turn
            blocked = await db.get(ChatTurnRow, refused.turn)
            assert blocked
            assert blocked.model == "boundary"
            assert blocked.charge == blocked.reserved == 0
            assert not blocked.timeline_action
        assert (await time_window(s, bad.id)).turns[
            -1
        ].answer == "Con questi dati non posso eseguire la richiesta.", invalid
    assert counts() == baseline


async def test_period_comparison_never_materializes_duration(scene: Scenario) -> None:
    from sqlalchemy import event

    from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule

    s = scene
    ref = await create(s, "measure:period")
    query = Comparison(
        s.ctx.self_person_ref, uuid7(), uuid7(), uuid7(), uuid7(), ("am", "pm"), activity=ref
    )
    controls = Frontier(query, uuid7(), uuid7(), 1, True, START)
    async with s.factory.begin() as db:
        missing = replace(controls, comparison=replace(query, activity=uuid7()))
        assert await current_frontier(db, s.ctx, missing) is None
    for edit in (
        FieldChange(weekly=False, dimension="minutes", operation="SET", minutes=31),
        FieldChange(weekly=False, dimension="period", operation="SET", period="morning"),
    ):
        async with s.factory.begin() as db:
            owner = await locked(db, s.ctx)
            await apply(
                db,
                s.ctx,
                MemoryChange(
                    request=uuid7(),
                    action="EDIT",
                    target=ref,
                    expected=owner.memory_revision,
                    zone=s.ctx.effective_zone_id,
                    changes=(edit,),
                ),
                datetime.now(UTC),
            )
        async with s.factory.begin() as db:
            loaded: set[str] = set()

            @event.listens_for(db.sync_session, "loaded_as_persistent")
            def remember_loaded(_session: object, obj: object, seen: set[str] = loaded) -> None:
                if isinstance(obj, Rule):
                    seen.add(obj.dimension)

            result = await current_frontier(db, s.ctx, controls)
            if edit.dimension == "minutes":
                assert result is not None
                assert not loaded
            else:
                assert result is None
                assert loaded == {"period"}


async def test_final_outcomes_require_a_live_joint_grant_and_exact_recording_cut(
    scene: Scenario,
) -> None:
    from dante.modules.chat.adaptation import Interruption, Outcomes

    s = scene
    actor = s.ctx.self_person_ref
    first = await create(s, "final:attempt")
    second = await create(s, "final:unmeasured", START + DAY)
    request = review(s, first, second)
    grant = await permit(s, request)
    sessions = SessionApplication(s.factory)
    attempt = await sessions.write_editor(
        self_person_ref=actor,
        operation_id="final:timing",
        activity_ref=first,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[(START + 10 * MIN, START + 30 * MIN)],
    )
    async with s.factory.begin() as db:
        native = await describe_recordings(db, s.ctx, request, grant=grant)
        assert native.result.observed == 1
        assert native.result.unverified == 1
    versions = dict(native.basis.versions)
    a = Interruption(first, versions[first], uuid7(), uuid7(), END)
    b = Interruption(second, versions[second], uuid7(), uuid7(), START)
    final = Outcomes(
        grant.account,
        actor,
        grant.session,
        grant.generation,
        grant.decision,
        request,
        uuid7(),
        uuid7(),
        START,
        grant.request.expires,
        (a, b),
    )
    allowed = replace(grant, outcomes=final)
    async with s.factory.begin() as db:
        result = await describe_recordings(db, s.ctx, request, grant=allowed)
        assert result.result.interrupted == 2
        assert result.result.lineage == native.result.lineage
        assert result.result.lineage[0][1][0].root == attempt.session_ref
        assert result.result.observed == 0
        assert result.result.typical is None
        assert result.result.active == 40
        assert result.result.occupied == 60
        assert result.result.completions == (0, None)
        assert await recheck(db, s.ctx, native, allowed) is None
        assert await recheck(db, s.ctx, result, grant) is None
        assert await recheck(db, s.ctx, result, allowed)
    for denied in (
        replace(final, subject=uuid7()),
        replace(final, session=uuid7()),
        replace(final, account=uuid7()),
        replace(final, generation=grant.generation + 1),
        replace(final, decision=uuid7()),
        replace(final, request=review(s, first, second)),
        replace(final, starts=datetime.now(UTC) + MIN),
        replace(final, expires=START),
        replace(final, items=(a, a)),
        replace(final, items=(a, replace(b, root=a.root))),
        replace(final, items=(replace(a, ref=uuid7()),)),
        replace(final, items=(replace(a, recording=versions[first] + "!"),)),
        replace(final, items=(replace(a, received=END - MIN),)),
        replace(final, items=(replace(a, received=datetime.now(UTC) + DAY),)),
    ):
        with pytest.raises(PermissionError, match="unavailable"):
            async with s.factory.begin() as db:
                await describe_recordings(db, s.ctx, request, grant=replace(grant, outcomes=denied))
    async with s.factory.begin() as db:
        for corrected in (
            replace(final, revision=uuid7()),
            replace(final, policy=uuid7()),
            replace(final, items=(a,)),
        ):
            assert await recheck(db, s.ctx, result, replace(grant, outcomes=corrected)) is None
    await sessions.write_editor(
        self_person_ref=actor,
        operation_id="final:edit",
        activity_ref=first,
        planned_schedule_ref=None,
        session_ref=attempt.session_ref,
        expected_material_state_ref=attempt.timing_material_state_ref,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    async with s.factory.begin() as db:
        assert await recheck(db, s.ctx, result, allowed) is None
        refreshed = await describe_recordings(db, s.ctx, request, grant=grant)
        assert refreshed.result.active == 60
        assert refreshed.result.interrupted == 0


@pytest.mark.parametrize("targeted", [False, True])
async def test_private_group_delivery_rechecks_order_and_permissions(
    scene: Scenario, targeted: bool
) -> None:
    from fractions import Fraction

    from dante.modules.chat.adaptation import GroupGrant, deliver_group
    from dante.modules.intelligence.application.choices import Cause, Episode, Policy
    from dante.modules.intelligence.application.criteria import Alternative, Equivalence, exact
    from dante.modules.intelligence.application.turn_graph import DisplayAck, PresentedView

    s = scene
    subject = s.ctx.self_person_ref
    now = datetime.now(UTC)
    target = await create(s, "group:activity") if targeted else None
    q = Comparison(
        subject, uuid7(), uuid7(), uuid7(), uuid7(), ("first", "second"), activity=target
    )
    p = Policy(
        uuid7(), q, Span(now - 10 * DAY, now + DAY), 10 * DAY, 4, 2, Fraction(1, 4), qualified=True
    )
    controls = Frontier(q, uuid7(), p.revision, 1, True, now - 10 * DAY)
    signature = Equivalence(
        uuid7(), q.method, Fraction(1), "unit", uuid7(), uuid7(), uuid7(), uuid7()
    )
    options = tuple(
        Alternative(uuid7(), signature, (exact(5),), i, q.features[i % 2]) for i in range(7)
    )
    neutral = tuple(x.ref for x in options)
    grant = GroupGrant(
        uuid7(),
        s.ctx.principal.account_ref,
        s.ctx.principal.auth_session_ref,
        3600,
        options,
        p,
        controls,
        6,
        tuple(
            Span(now + DAY + i * 60 * MIN, now + DAY + (i + 1) * 60 * MIN)
            for i in range(len(options))
        )
        if targeted
        else (),
        s.ctx.effective_zone_id if targeted else None,
    )
    rows = []
    for period in (uuid7(), uuid7(), uuid7()):
        for ids in (neutral[:2], neutral[:2][::-1]):
            decision = uuid7()
            view = PresentedView(
                grant.session,
                uuid7(),
                subject,
                uuid7(),
                decision,
                uuid7(),
                1,
                uuid7(),
                now + DAY,
                ids,
            )
            rows.append(
                Episode(
                    decision,
                    1,
                    uuid7(),
                    q,
                    subject,
                    period,
                    now - DAY,
                    now - DAY,
                    Cause.MANUAL,
                    view,
                    (DisplayAck(view, ids),),
                    view.basis,
                    uuid7(),
                    options[:2],
                    frozenset(ids),
                    neutral[1],
                    True,
                )
            )
    reads = []

    async def read(current: GroupGrant) -> tuple[Episode, ...]:
        reads.append(current)
        return tuple(rows)

    async def deliver(one: GroupGrant | None, two: GroupGrant | None) -> tuple[UUID, ...]:
        decisions = iter((one, two))

        async def live() -> GroupGrant | None:
            return next(decisions)

        async with s.factory.begin() as db:
            return await deliver_group(db, s.ctx, options, q, live, read)

    if targeted:
        for missing in (
            replace(grant, placements=()),
            replace(grant, zone="wrong"),
            replace(grant, placements=grant.placements[1:]),
        ):
            assert await deliver(missing, grant) == neutral
        assert not reads
        assert await deliver(grant, replace(grant, placements=grant.placements[::-1])) == neutral
        assert reads == [grant]
        reads.clear()
    for invalid in (
        None,
        replace(grant, session=uuid7()),
        replace(grant, account=uuid7()),
        replace(grant, options=options[::-1]),
        replace(grant, policy=replace(p, qualified=False)),
        replace(grant, controls=replace(controls, permitted=False)),
        replace(grant, limit=0),
        replace(grant, controls=replace(controls, since=now + DAY)),
    ):
        assert await deliver(invalid, grant) == neutral
    assert not reads
    from typing import Any

    flag: Any = 1
    mutable: Any = set()
    for bad in (
        replace(grant, controls=replace(controls, permitted=flag)),
        replace(grant, controls=replace(controls, removed=mutable)),
        replace(grant, controls=replace(controls, revocation=True)),
        replace(grant, policy=replace(p, qualified=flag)),
        replace(grant, limit=True),
    ):
        reads.clear()
        assert await deliver(bad, grant) == neutral
        assert not reads
        assert await deliver(grant, bad) == neutral
        assert reads == [grant]
    reads.clear()
    assert await deliver(grant, grant) == neutral[1::2] + neutral[::2]
    assert reads == [grant]
    for denied in (
        None,
        replace(grant, decision=uuid7()),
        replace(grant, controls=replace(controls, population=uuid7())),
        replace(grant, controls=replace(controls, removed=frozenset({rows[0].root}))),
    ):
        assert await deliver(grant, denied) == neutral
    limited = replace(grant, limit=5)
    assert await deliver(limited, limited) == neutral
    async with s.factory.begin() as db:
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
            ),
            datetime.now(UTC),
        )
    reads.clear()
    assert await deliver(grant, grant) == neutral
    assert not reads


async def test_month_revision_recomputes_only_declared_personal_residual(scene: Scenario) -> None:
    from collections.abc import Awaitable, Callable

    from dante.modules.chat.facts import month_change
    from dante.modules.chat.recording_plan import MonthlyGoal, recompute_month
    from dante.modules.intelligence.application.turn_graph import (
        ClauseGraph,
        Link,
        Part,
        Relation,
        Revision,
        State,
        prepare,
        revise,
    )

    s = scene
    sessions = SessionApplication(s.factory)
    key = uuid7()
    first = START.date().replace(day=1)
    correction = "Correggi il totale a febbraio"
    delta = month_change(correction)
    assert delta
    month = delta.apply(first)
    feb = START + 31 * DAY
    for op, at, duration in (("jan", START, 60), ("feb", feb, 35)):
        ref = await create(s, "period:" + op, at)
        saved = await sessions.write_editor(
            self_person_ref=s.ctx.self_person_ref,
            operation_id="minutes:" + op,
            activity_ref=ref,
            planned_schedule_ref=None,
            session_ref=None,
            expected_material_state_ref=None,
            started_at=at,
            ended_at=at + duration * MIN,
            pause_ranges=[],
        )
    await ask_time(s, key, "Quanto tempo ho registrato a gennaio 2026?")
    page = await time_window(s, key)
    assert "60 min 0 s" in (page.turns[-1].answer or "")
    assert page.head
    intake = prepare(
        "Monthly total. Remaining minutes. Other proposal.",
        request=page.head,
        owner=s.ctx.principal.account_ref,
        branch=key,
        revision=1,
        accepted=datetime.now(UTC),
        zone=s.ctx.effective_zone_id,
        locale="en",
    )
    total, offer, other = parts = tuple(
        Part(intake.key(token.ref, "work"), (token.ref,), "work", State.READY, "covered", 1)
        for token in intake.segments
    )
    graph = ClauseGraph(intake, parts, (Link(total.ref, offer.ref, Relation.REQUIRES),))
    updated = revise(graph, frozenset({total.ref}), 1)
    assert updated.graph.parts[-1] == other
    await ask_time(s, key, correction, page.head)
    page = await time_window(s, key)
    assert "35 min 0 s" in (page.turns[-1].answer or "")
    from dante.modules.temporal.availability import Window
    from dante.modules.temporal.course_plan import Problem

    target = Problem(
        uuid7(),
        s.ctx.self_person_ref,
        uuid7(),
        uuid7(),
        s.ctx.effective_zone_id,
        (Window(feb + DAY, feb + DAY + 150 * MIN),),
        120,
        5,
        120,
        10,
        complete=True,
    )
    grant = MonthlyGoal(
        uuid7(),
        uuid7(),
        s.ctx.principal.auth_session_ref,
        key,
        intake.request,
        2,
        total.ref,
        offer.ref,
        month,
        target,
    )
    calls = 0

    async def authorize(_db: object) -> MonthlyGoal | None:
        nonlocal calls
        calls += 1
        return grant

    async def run(
        change: Revision = updated,
        decision: Callable[[object], Awaitable[MonthlyGoal | None]] = authorize,
    ) -> Simulation | None:
        return await recompute_month(
            s.factory, s.ctx, change, month, total.ref, offer.ref, decision, idle=3600, seconds=3
        )

    for kind in (Relation.EXCLUDES, Relation.TOGETHER, Relation.LIMITS, Relation.WHEN):
        edge = Link(total.ref, offer.ref, kind, "threshold" if kind is Relation.WHEN else None)
        assert not grant.covers(
            s.ctx, revise(replace(graph, links=(edge,)), frozenset({total.ref}), 1)
        )
    assert await run(revise(replace(graph, links=()), frozenset({total.ref}), 1)) is None
    assert await run(revise(graph, frozenset({total.ref}), 2)) is None
    assert (
        await run(revise(graph, frozenset({total.ref}), 1, uncertain=frozenset({offer.ref})))
        is None
    )
    assert calls == 0
    preview = await run()
    assert preview
    assert preview.proposal.witness
    assert preview.proposal.witness.active == 85
    assert calls == 2
    from dante.modules.chat.plan_calendar import CalendarScope

    scheduled = target.slots[0].start
    scope = CalendarScope(
        grant.decision,
        grant.work,
        target.calendar,
        s.ctx.principal.account_ref,
        target.owner,
        grant.session,
        scheduled.date(),
        1,
        datetime.now(UTC) + DAY,
    )
    await create(s, "period:occupied", scheduled, length=55)

    async def with_calendar(_db: object) -> MonthlyGoal:
        return replace(grant, calendar_read=scope)

    live = await run(decision=with_calendar)
    assert live
    assert live.view.identity != preview.view.identity
    assert live.view.active == 85
    assert live.proposal.witness
    assert live.proposal.witness.sittings[0].start == scheduled + 55 * MIN

    from tests.integration.database.method_support import adopted_method

    method = adopted_method(target, "simulate_only", START, minimum=20, maximum=100, preparation=13)

    async def with_method(_db: object) -> MonthlyGoal:
        return replace(grant, method_evidence=method)

    constrained = await run(decision=with_method)
    assert constrained
    assert constrained.proposal.witness
    assert constrained.proposal.witness.occupied == 98
    assert (
        constrained.proposal.witness.problem.revision != preview.proposal.witness.problem.revision
    )

    async def missing_note(_db: object) -> MonthlyGoal:
        return replace(grant, method_evidence=replace(method, readings=method.readings[:1]))

    assert await run(decision=missing_note) is None
    for altered in (
        replace(grant, month=first),
        replace(grant, branch=uuid7()),
        replace(grant, revision=1),
        replace(grant, session=uuid7()),
        replace(grant, work=uuid7()),
        replace(grant, aggregate=other.ref),
        replace(grant, proposal=other.ref),
        replace(grant, target=replace(target, owner=uuid7())),
        replace(grant, target=replace(target, zone="Asia/Tokyo")),
        replace(grant, target=replace(target, total=35)),
    ):

        async def changed(_db: object, value: MonthlyGoal = altered) -> MonthlyGoal:
            return value

        assert await run(decision=changed) is None
    decisions = iter((grant, None))

    async def revoked(_db: object) -> MonthlyGoal | None:
        return next(decisions)

    assert await run(decision=revoked) is None

    calls = 0

    async def concurrent(db: object) -> MonthlyGoal | None:
        if calls == 1:
            await sessions.write_editor(
                self_person_ref=s.ctx.self_person_ref,
                operation_id="minutes:revision",
                activity_ref=ref,
                planned_schedule_ref=None,
                session_ref=saved.session_ref,
                expected_material_state_ref=saved.timing_material_state_ref,
                started_at=feb,
                ended_at=feb + 35 * MIN,
                pause_ranges=[(feb + 5 * MIN, feb + 15 * MIN)],
            )
        return await authorize(db)

    corrected = await run(decision=concurrent)
    assert corrected
    assert corrected.reopened
    assert corrected.proposal.witness
    assert corrected.proposal.witness.active == 95
    assert corrected.proposal.witness.problem.revision != preview.proposal.witness.problem.revision
    assert calls == 3
    page = await time_window(s, key)
    assert "25 min 0 s" in (page.turns[-1].answer or "")

    # A new correction is a new revision. Replay of February cannot authorize January.
    await ask_time(s, key, "Il totale però era di gennaio", page.head)
    page = await time_window(s, key)
    assert "60 min 0 s" in (page.turns[-1].answer or "")
    next_revision = revise(updated.graph, frozenset({total.ref}), 2)
    january = replace(grant, decision=uuid7(), revision=3, month=first)

    async def same_goal(_db: object) -> MonthlyGoal:
        return january

    for decision in (authorize, same_goal):
        result = await recompute_month(
            s.factory,
            s.ctx,
            next_revision,
            first,
            total.ref,
            offer.ref,
            decision,
            idle=3600,
            seconds=3,
        )
        if decision is authorize:
            assert result is None
        else:
            assert result
            assert result.proposal.witness
            assert result.proposal.witness.active == 60
            assert (
                result.proposal.witness.problem.revision
                != corrected.proposal.witness.problem.revision
            )
    assert next_revision.graph.parts[-1] == other


async def test_monthly_goal_live_home_recovery_split_and_correction(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from unittest.mock import Mock

    from dante.modules.chat import history, service
    from dante.modules.chat.activity_time import unavailable
    from dante.modules.temporal import availability

    s = scene
    key = uuid7()
    clock = Mock(wraps=datetime)
    now = datetime(2026, 2, 10, 7, tzinfo=UTC)
    clock.now.return_value = now
    monkeypatch.setattr(service, "datetime", clock)
    monkeypatch.setattr(history, "datetime", clock)

    async def observed(_db: object) -> datetime:
        return now

    monkeypatch.setattr(availability, "_now", observed)

    async def log(label: str, at: datetime, minutes: int) -> None:
        ref = await create(s, "goal:" + label, at, length=minutes)
        await SessionApplication(s.factory).record_manual(
            self_person_ref=s.ctx.self_person_ref,
            operation_id="logged:" + label,
            activity_ref=ref,
            started_at=at,
            ended_at=at + minutes * MIN,
        )

    await log("jan", START, 60)
    await log("feb", START + 31 * DAY, 60)
    await create(s, "goal:busy", now + 90 * MIN, length=30)

    head: UUID | None = None

    async def send(question: str) -> str:
        nonlocal head
        await ask_time(s, key, question, head)
        page = await time_window(s, key)
        assert page.head
        assert page.head != head
        head = page.head
        assert all(t.answer == unavailable(True) for t in page.turns[:-1])
        return page.turns[-1].answer or ""

    current = await send(
        "Voglio arrivare a 3 ore registrate questo mese, trovami spazio per quelle che mancano."
    )
    assert "2026-02" in current
    assert "120 min" in current
    assert "giorni e orari" in current
    past = await send("Correggi il totale a gennaio")
    assert "2026-01" in past
    assert "120 min" in past
    assert "recuperare" in past
    assert "2026-02" not in past
    recovery = await send("Sì")
    assert "2026-02" in recovery
    assert "Restano 60 min" in recovery
    assert "giorni e orari" in recovery
    choices = await send("Oggi dalle 9 alle 10:30")
    assert "09:00" in choices
    assert "09:30" in choices
    assert "10:00" in choices
    assert "10:30" in choices
    assert "divid" in choices
    assert "Focus" not in choices
    split = await send("Sì")
    assert "09:00" in split
    assert "10:30" in split
    assert "divid" not in split
    await log("late", START + 32 * DAY, 15)
    changed = (await time_window(s, key)).turns[-1].answer or ""
    assert "Restano 45 min" in changed
    assert "divid" in changed
    renewed = await send("Correggi il totale a febbraio")
    assert "Restano 105 min" in renewed
    assert "2026-01" not in renewed
    assert "recuperare" not in renewed
    slot = await send("Domani dalle 9 alle 12")
    assert "09:00" in slot
    assert "10:45" in slot
    assert "divid" not in slot
    assert (await time_window(s, key)).turns[-1].answer == slot
    back = await send("Correggi il totale a gennaio")
    assert "recuperare" in back
    assert "09:00" not in back
    stopped = await send("No")
    assert "2026-01" in stopped
    assert "2026-02" not in stopped
    assert "09:00" not in stopped
    complete = await send(
        "Voglio registrare 75 minuti questo mese, trovami spazio domani dalle 9 alle 11"
    )
    assert "Obiettivo raggiunto" in complete
    assert "09:00" not in complete
    future = await send("Correggi il totale a marzo")
    assert "non è ancora iniziato" in future
    assert "09:00" not in future
    updated = await send("Correggi il totale a gennaio")
    assert "Restano 15 min" in updated
    await log("prior", START + DAY, 10)
    stale = await send("Sì")
    assert "Restano 5 min" in stale
    assert "recuperare" in stale
    assert "2026-02" not in stale
    assert "Obiettivo raggiunto" in await send("Sì")


async def test_monthly_windows_scan_each_grammar_once(monkeypatch: pytest.MonkeyPatch) -> None:
    import re
    from datetime import date

    from dante.modules.chat import monthly_language as language

    # Count the source offered to the real expressions, independent of CPU speed.
    scanned = 0

    class Observed:
        def __init__(self, pattern: re.Pattern[str]) -> None:
            self.pattern = pattern

        def search(self, text: str) -> re.Match[str] | None:
            nonlocal scanned
            scanned += len(text)
            return self.pattern.search(text)

        def finditer(self, text: str) -> Iterator[re.Match[str]]:
            nonlocal scanned
            scanned += len(text)
            return self.pattern.finditer(text)

    observed = tuple(Observed(rule) for rule in language._PAIR)
    monkeypatch.setattr(language, "_PAIR", observed)
    today = date(2027, 1, 1)
    forms = (
        "Monday from three fifteen pm to five forty pm",
        "martedì tra le dodici e mezza e le quindici",
        "Wednesday 13:15-14:00",
        "Thursday from 3pm to 5pm",
    )
    text = ", ".join(forms * 32)
    result = language.bands(text, today)
    assert [(b.days, b.start, b.end) for b in result] == [
        ((0,), 915, 1060),
        ((1,), 750, 900),
        ((2,), 795, 840),
        ((3,), 900, 1020),
    ] * 32
    assert 0 < scanned <= len(observed) * len(text)
    for extra in (", Friday", " only if free", ", Friday from three to five pm", ", "):
        assert not language.bands(text + extra, today)


async def test_monthly_goal_language_anchors_every_constraint() -> None:
    from datetime import date

    from dante.modules.chat.monthly_language import bands, recognize

    today = date(2027, 1, 1)
    for question, amount, month in (
        (
            "Voglio arrivare a 10 ore registrate questo mese, trovami spazio per quelle che mancano",
            600,
            today,
        ),
        (
            "I want to reach 2 hours and 15 minutes recorded last month, find time for the rest",
            135,
            date(2026, 12, 1),
        ),
        ("Vorrei registrare 75 minuti a marzo 2025. Cercami tempo", 75, date(2025, 3, 1)),
        ("Find time to reach three hours this month", 180, today),
        ("Vorrei raggiungere 120 ore e 10 minuti questo mese, trovami spazio", 7210, today),
        ("Find time to reach 18000 minutes this month", 18000, today),
    ):
        result = recognize(question, today)
        assert result
        assert (result.minutes, result.month) == (amount, month)
    for utterance in (
        "Voglio registrare 12 questo mese, trovami spazio",
        "Find time to reach 1 hour this month but not Friday",
        "I want to reach 90 minutes this month",
        "Voglio registrare 2 ore questo mese, trovami spazio per Nuoto",
        "Voglio registrare 0 minuti questo mese, trovami spazio",
    ):
        assert recognize(utterance, today) is None
    assert bands("lunedì e venerdì dalle 10 alle 11, sabato tra le 12 e le 13", today) == bands(
        "Mondays and Fridays from 10 am to 11 am, Saturday between 12 pm and 1 pm", today
    )
    assert len(bands("lunedì e venerdì dalle 10 alle 11, sabato tra le 12 e le 13", today)) == 2
    assert bands("ogni giorno dalle 14 alle 16", today)[0].days == tuple(range(7))
    daily = bands("every day from two thirty pm until six pm", today)
    assert daily
    assert daily == bands("ogni giorno dalle quattordici e mezza alle diciotto", today)
    for query in (
        "Find time to reach three hours this month every day from two thirty pm until six pm",
        "Voglio registrare tre ore questo mese, trovami spazio ogni giorno dalle quattordici e mezza alle diciotto",
    ):
        parsed = recognize(query, today)
        assert parsed
        assert parsed.windows == daily
        assert parsed.minutes == 180
    for utterance in (
        "domani dalle 10 alle 11 tranne se piove",
        "today from 10 to 11 am",
        "2026-02-29 10:00-11:00",
        "today 10:00-09:00",
        "domani dalle 8 alle 9, ieri dalle 7 alle 8",
    ):
        assert not bands(utterance, today)


async def test_monthly_goal_english_calendar_change_and_logout_before_delivery(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from unittest.mock import Mock

    from sqlalchemy.ext.asyncio import AsyncSession

    from dante.context.contracts import DanteContext
    from dante.modules.chat import history, monthly_goal, service
    from dante.modules.temporal import availability
    from dante.platform.http.problem import ProblemError

    s = scene
    key = uuid7()
    clock = Mock(wraps=datetime)
    now = datetime(2026, 1, 10, 7, tzinfo=UTC)
    clock.now.return_value = now
    monkeypatch.setattr(service, "datetime", clock)
    monkeypatch.setattr(history, "datetime", clock)

    async def observed(_db: object) -> datetime:
        return now

    monkeypatch.setattr(availability, "_now", observed)

    async def send(question: str, head: UUID | None = None) -> None:
        async with s.factory.begin() as db:
            receipt, job = await admit(
                db,
                s.ctx.principal,
                ChatSend(
                    id=key,
                    request=uuid7(),
                    question=question,
                    language="en",
                    head=head,
                    parent=head,
                ),
                3600,
                identity=s.ctx,
            )
            assert job is None
            assert receipt.turn

    for partial in (
        "I want to log 90 minutes this month, find free time for the rest only if my train arrives",
        "Find time to reach 90 minutes this month but not on weekdays",
        "Trovami spazio per raggiungere 120 minuti questo mese ma solo se non lavoro",
        "Vorrei registrare 45 minuti questo mese, trovami spazio se arriva il treno",
    ):
        other = uuid7()
        await ask_time(s, other, partial)
        refused = await time_window(s, other)
        assert refused.turns[-1].answer == "Con questi dati non posso eseguire la richiesta."
    for conditional in (
        "Domani dalle 14 alle 17 se non piove",
        "Today between 2 pm and 5 pm unless it rains",
        "Today between two pm and five pm unless it rains",
        "Domani dalle quattordici alle diciassette se non piove",
    ):
        pending_key = uuid7()
        await ask_time(s, pending_key, "Voglio registrare due ore questo mese, cercami tempo")
        pending = await time_window(s, pending_key)
        assert "giorni e orari" in (pending.turns[-1].answer or "")
        await ask_time(s, pending_key, conditional, pending.head)
        blocked = await time_window(s, pending_key)
        assert blocked.turns[-1].answer == "Con questi dati non posso eseguire la richiesta."
    await send(
        "I want to log 90 minutes last month, find free time for the rest today from 9 am to 12 pm"
    )
    page = await time_window(s, key)
    answer = page.turns[-1].answer or ""
    assert "2025-12" in answer
    assert "make up" in answer
    assert "09:00" not in answer
    await send("Yes", page.head)
    await create(s, "goal:inserted", now + 60 * MIN, length=45)
    page = await time_window(s, key)
    updated = page.turns[-1].answer or ""
    assert "09:45" in updated
    assert "11:15" in updated
    assert "09:00" not in updated
    assert "2026-01" in updated
    await send("Change the total to January 2026", page.head)
    page = await time_window(s, key)
    revised = page.turns[-1].answer or ""
    assert "2025-12" not in revised
    assert "09:45" in revised
    async with s.factory.begin() as db:
        hidden = await window(
            db,
            s.ctx.principal.account_ref,
            ChatWindow(id=key),
            ctx=s.ctx,
            session=uuid7(),
            idle=3600,
        )
    assert "09:45" not in (hidden.turns[-1].answer or "")
    plain = uuid7()
    await ask_time(s, plain, "Quanto tempo ho registrato a gennaio 2026?")
    total_page = await time_window(s, plain)
    await ask_time(s, plain, "Correggi il totale a dicembre 2025", total_page.head)
    plain_answer = (await time_window(s, plain)).turns[-1].answer or ""
    assert "2025-12" in plain_answer
    assert "recuperare" not in plain_answer
    assert "09:45" not in plain_answer
    original = availability.assess

    async def logout(
        db: AsyncSession, ctx: DanteContext, request: availability.Question, *, until: datetime
    ) -> availability.AvailabilityEvidence:
        read = await original(db, ctx, request, until=until)
        assert read.complete
        with s.admin() as conn:
            conn.execute("SET LOCAL lock_timeout = '900ms'")
            updated_rows = conn.execute(
                """UPDATE dante.auth_session SET revoked_at=clock_timestamp(),
            revocation_reason_code='logout' WHERE auth_session_ref=%s AND revoked_at IS NULL""",
                (ctx.principal.auth_session_ref,),
            )
            assert updated_rows.rowcount == 1
        return read

    monkeypatch.setattr(monthly_goal, "assess", logout)
    with pytest.raises(ProblemError, match=r"^chat\.session$") as exc:
        await time_window(s, key)
    assert exc.value.status == 403


async def test_monthly_goal_calendar_boundaries_and_stale_agreement() -> None:
    from dante.modules.chat.monthly_goal import Goal, _offer, _ranges
    from dante.modules.chat.monthly_language import bands
    from dante.platform.time import AmbiguousLocalTimeError, NonexistentLocalTimeError

    zone = "Europe/Rome"
    day = START.date()
    windows = bands("today 11:00-11:30, today 11:15-11:45, today 13:00-14:00", day)
    spans = _ranges(windows, START, zone)
    assert spans == [(START + 60 * MIN, START + 105 * MIN), (START + 180 * MIN, START + 240 * MIN)]
    goal = Goal(minutes=75, windows=windows, session=uuid7())
    month = day.replace(day=1)
    view = _offer(goal, "", spans, 75, month, month, zone, False)
    assert view.prompt
    assert "split" in view.text
    consent = goal.model_copy(update={"pending": view.prompt}).follow(True, month)
    assert consent
    assert "13:30" in _offer(consent, "", spans, 75, month, month, zone, False).text
    assert "split" in _offer(consent, "", spans, 80, month, month, zone, False).text
    assert (
        "split"
        in _offer(
            consent, "", [(spans[0][0] + MIN, spans[0][1]), spans[1]], 75, month, month, zone, False
        ).text
    )
    assert "enough" in _offer(goal, "", spans, 110, month, month, zone, False).text
    assert "No free time" in _offer(goal, "", [], 10, month, month, zone, False).text
    for at, error in (
        (datetime(2026, 3, 29, tzinfo=UTC), NonexistentLocalTimeError),
        (datetime(2026, 10, 25, 0, tzinfo=UTC), AmbiguousLocalTimeError),
    ):
        with pytest.raises(error):
            _ranges(bands("today 02:15-04:00", at.date()), at, zone)


async def test_live_inventory_rights_checked_before_rereading_recordings(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typing import Any

    from dante.modules.chat import adaptation

    s = scene
    ref = await create(s, "inventory:release")
    request = _closed_window(review(s, ref), ref)
    grant = await permit(s, request)
    async with s.factory.begin() as db:
        initial = await describe_recordings(db, s.ctx, request, grant=grant)
        assert initial.result.expected == 1

    def forbidden(*args: object) -> None:
        pytest.fail("invalid inventory authorized a recording read")

    proof = request.population
    assert proof
    (source,) = proof.sources
    raw: Any = 1
    exported: Any = source.achieved.value
    mutable: Any = set(proof.support)
    with monkeypatch.context() as blocked:
        blocked.setattr(adaptation, "recordings", forbidden)
        for changed in (
            replace(proof, sources=(replace(source, allow_count=raw),)),
            replace(proof, sources=(replace(source, exhausted=raw),)),
            replace(proof, sources=(replace(source, achieved=exported),)),
            replace(proof, support=mutable),
            replace(proof, sources=(replace(source, revision=b"updated"),)),
            replace(proof, sources=(replace(source, allow_count=False),)),
        ):
            other = replace(request, population=changed)
            current = replace(grant, request=other)
            async with s.factory.begin() as db:
                assert await recheck(db, s.ctx, initial, current) is None
                with pytest.raises(PermissionError, match="recording basis unavailable"):
                    await describe_recordings(db, s.ctx, other, grant=grant)
    async with s.factory.begin() as db:
        assert await recheck(db, s.ctx, initial, grant) is not None


@pytest.mark.parametrize(
    "utterance",
    [
        "Ho letto 20 pagine per Lettura del 2026-01-07. A quanto sono arrivata?",
        "2026-01-07 per Lettura ho letto 20 pagine, quante pagine ho letto in totale?",
    ],
)
@pytest.mark.parametrize("kind", ["event", "occurrence"])
async def test_named_day_total_reading_in_home_requires_a_single_measured_objective(
    scene: Scenario, kind: Literal["event", "occurrence"], utterance: str
) -> None:
    from dante.modules.chat.series_windows import rule
    from dante.modules.intelligence.application.change_intent import Change
    from dante.modules.temporal.occurrence import OccurrenceApplication
    from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
    from dante.platform.database.mappings.chat import ChatTurnRow

    s = scene
    actor = s.ctx.self_person_ref
    subject: UUID
    if kind == "event":
        subject = (
            await TemporalAuthoringApplication(s.factory).create_event(
                self_person_ref=actor,
                operation_id="reading:event",
                title="Lettura",
                placement=AbsoluteIntervalPlacement(starts_at=START, ends_at=END),
            )
        ).item.subject_native_ref
    else:
        source = await RecurringAuthoringApplication(s.factory).create_routine(
            self_person_ref=actor,
            operation_id="reading:routine",
            title="Lettura",
            life_area_intent=None,
            recurrence=rule(
                Change(
                    kind="routine",
                    title="Lettura",
                    day=START.date(),
                    value="daily",
                    minute=600,
                    occurrence_count=3,
                ),
                "Europe/Rome",
            ),
        )
        result = await OccurrenceApplication(s.factory).checkpoint(
            owner="routine",
            self_person_ref=actor,
            source_ref=source.source_ref,
            operation_id="reading:jan",
            start_date=START.date(),
            end_date_exclusive=START.date() + timedelta(days=1),
            effective_zone_id="Europe/Rome",
        )
        subject = result.occurrences[0].occurrence_ref

    async def ask() -> str | None:
        key = uuid7()
        async with s.factory.begin() as db:
            receipt, job = await admit(
                db,
                s.ctx.principal,
                ChatSend(
                    id=key,
                    request=uuid7(),
                    question=utterance,
                ),
                3600,
                identity=s.ctx,
            )
            assert job is None
            assert receipt.turn
            row = await db.get(ChatTurnRow, receipt.turn)
            assert row
            assert not row.timeline_action
            assert not row.charge
            question = row.answer
        if question == prompt:
            async with s.factory.begin() as db:
                reply, job = await admit(
                    db,
                    s.ctx.principal,
                    ChatSend(
                        id=key,
                        request=uuid7(),
                        head=receipt.turn,
                        parent=receipt.turn,
                        question="Sono in più.",
                    ),
                    3600,
                    identity=s.ctx,
                )
                assert reply.turn
                assert job is None
            trace: list[str] = []
            assert (await time_window(s, key, statements=trace)).turns[-1].answer == (
                "40 pagine in tutto, di cui 20 pagine nel registro."
            )
            # One pair for all three chat projections. The observation
            # owner retains its independent checks inside that pair.
            checks = [
                "FOR SHARE" in sql
                for sql in trace
                if "FROM dante.auth_session " in " ".join(sql.split())
                and "preferences_revision" in sql
                and "memory_revision" in sql
            ]
            assert checks == [False, False, True, True]
            # A new report may reuse the objective, never the projected 40.
            async with s.factory.begin() as db:
                implicit, job = await admit(
                    db,
                    s.ctx.principal,
                    ChatSend(
                        id=key,
                        request=uuid7(),
                        head=reply.turn,
                        parent=reply.turn,
                        question="Ho letto altre 5 pagine. A quanto sono arrivato?",
                    ),
                    3600,
                    identity=s.ctx,
                )
                assert job is None
                assert implicit.turn
            assert (await time_window(s, key)).turns[-1].answer == prompt
            async with s.factory.begin() as db:
                follow, job = await admit(
                    db,
                    s.ctx.principal,
                    ChatSend(
                        id=key,
                        request=uuid7(),
                        head=implicit.turn,
                        parent=implicit.turn,
                        question="In più",
                    ),
                    3600,
                    identity=s.ctx,
                )
                assert job is None
                assert follow.turn
            assert (await time_window(s, key)).turns[
                -1
            ].answer == "25 pagine in tutto, di cui 20 pagine nel registro."
            answered.append(key)
        return question

    answered: list[UUID] = []
    prompt = "Sono quelle già registrate o sono in più?"
    assert await ask() != prompt
    for i in range(2):
        target, state = uuid7(), uuid7()
        params = {
            "actor": actor,
            "op": f"reading:define:{i}",
            "target": target,
            "subject": subject,
            "rank": i,
        }
        async with s.factory.begin() as db:
            await db.execute(
                text(
                    """SELECT * FROM dante.create_self_occurrence_objective(
                :actor,:op,repeat('a',64),:target,:subject,
                'Misura','quantity','gte',25,NULL,NULL,'pagine',:rank)"""
                    if kind == "occurrence"
                    else """SELECT * FROM dante.create_self_temporal_objective(
                :actor,:op,repeat('a',64),:target,'event',:subject,
                'Misura','quantity','gte',25,NULL,NULL,'pagine',:rank)"""
                ),
                params,
            )
        assert await ask() != prompt
        async with s.factory.begin() as db:
            await db.execute(
                text("""SELECT * FROM dante.record_self_temporal_objective_result(
              :actor,:op,repeat('b',64),:target,:observation,:state,NULL,20,NULL,NULL)"""),
                {**params, "op": f"reading:record:{i}", "observation": uuid7(), "state": state},
            )
        assert (await ask() == prompt) is (i == 0)
        if i == 0:
            delayed = ChatSend(
                id=uuid7(),
                request=uuid7(),
                question="Per Lettura del 2026-01-07 ho letto 10 pagine. Qual è il totale?",
            )
            async with s.factory.begin() as db:
                original, job = await admit(db, s.ctx.principal, delayed, 3600, identity=s.ctx)
                assert job is None
                assert original.turn
            assert (await time_window(s, delayed.id)).turns[-1].answer == prompt
            async with s.factory.begin() as db:
                await db.execute(
                    text("""SELECT * FROM dante.correct_self_temporal_objective_result(
                    :actor,'reading:correct',repeat('c',64),:target,:observation,:state,NULL,21,NULL,NULL,:expected)"""),
                    {**params, "observation": uuid7(), "state": uuid7(), "expected": state},
                )
            async with s.factory.begin() as db:
                late, job = await admit(
                    db,
                    s.ctx.principal,
                    ChatSend(
                        id=delayed.id,
                        request=uuid7(),
                        head=original.turn,
                        parent=original.turn,
                        question="In più",
                    ),
                    3600,
                    identity=s.ctx,
                )
                assert job is None
                assert late.turn
            assert (await time_window(s, delayed.id)).turns[-1].answer == (
                "Ricontrolla il dato registrato prima di calcolare il totale."
            )
            assert (await time_window(s, answered[0])).turns[-1].answer == (
                "Ricontrolla il dato registrato prima di calcolare il totale."
            )
    await TemporalAuthoringApplication(s.factory).create_event(
        self_person_ref=actor,
        operation_id="reading:homonym",
        title="Lettura",
        placement=AbsoluteIntervalPlacement(
            starts_at=START + 3 * 60 * MIN, ends_at=END + 3 * 60 * MIN
        ),
    )
    assert await ask() == "Quale appuntamento intendi?"


async def test_real_residual_uses_only_adopted_method_and_stops_on_lost_exception(
    scene: Scenario,
) -> None:
    from tests.integration.database.method_support import adopted_method

    from dante.modules.temporal.availability import Window

    s = scene
    ref = await create(s, "measure:adoption")
    await SessionApplication(s.factory).write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="m:method",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    grant = await _simulation_permit(s, _closed_window(review(s, ref), ref))
    at = grant.target.slots[0].start
    slots = tuple(Window(at + d * DAY, at + d * DAY + 45 * MIN) for d in range(3))
    target = replace(grant.target, slots=slots, minimum=20, maximum=60, preparation=0)
    method = adopted_method(target, "simulate_only", START, minimum=30, maximum=30, preparation=11)
    selected = replace(grant, target=target, method_evidence=method)
    latest, active = method.readings
    missing = replace(method, readings=(latest, replace(active, facts=active.facts[:1])))
    decision = replace(
        method.need, adoptions=(replace(method.need.adoptions[0], decision=uuid7()),)
    )
    changed = replace(method, need=decision, readings=(replace(active, need=decision),))
    updated = replace(selected, method_evidence=changed)
    unavailable = replace(selected, method_evidence=missing)

    async def simulate_pair(first: SimulationGrant, second: SimulationGrant) -> Simulation | None:
        permits = iter((first, second))

        async def authorize() -> SimulationGrant:
            return next(permits)

        return await simulate(s.factory, s.ctx, authorize, seconds=3)

    async def live() -> SimulationGrant:
        return selected

    result = await simulate(s.factory, s.ctx, live, seconds=3)
    assert result
    witness = result.proposal.witness
    assert witness
    assert witness.active == 60
    assert witness.occupied == 82
    assert len(witness.sittings) == 2
    assert all(v.end - v.active_at == 30 * MIN for v in witness.sittings)
    irrelevant = replace(selected, method_evidence=replace(method, readings=(active,)))
    assert await simulate_pair(selected, irrelevant) == result
    # A peer may close its inventory without actually supplying its adopted terms.
    peer = replace(
        method.need.adoptions[0],
        source=uuid7(),
        edition=uuid7(),
        decision=uuid7(),
        required=frozenset(),
    )
    joined = replace(
        method.need,
        sources=method.need.sources | {peer.source},
        adoptions=(*method.need.adoptions, peer),
    )
    empty = replace(
        active,
        need=joined,
        source=replace(active.source, source=peer.source, edition=peer.edition),
        facts=(),
    )
    absent = replace(
        method, need=joined, coherent=True, readings=(replace(active, need=joined), empty)
    )
    blocked = replace(selected, method_evidence=absent)
    assert await simulate_pair(blocked, blocked) is None
    supplied = replace(
        empty, facts=(replace(active.facts[-1], ref=uuid7(), root=uuid7(), replaces=frozenset()),)
    )
    complete = replace(
        selected, method_evidence=replace(absent, readings=(supplied, replace(active, need=joined)))
    )
    assert await simulate_pair(complete, complete)
    assert await simulate_pair(complete, blocked) is None
    assert await simulate_pair(unavailable, unavailable) is None
    for other in (updated, unavailable, replace(selected, method_evidence=None)):
        assert await simulate_pair(selected, other) is None
    refreshed = await simulate_pair(updated, updated)
    assert refreshed
    assert refreshed.proposal.witness
    assert refreshed.proposal.witness.problem.revision != witness.problem.revision
    assert refreshed.proposal.witness.active == witness.active
    # A missing exception must never turn a 20-minute remainder into a feasible plan.
    short = replace(target, total=80, revision=uuid7())
    constrained = replace(
        selected, target=short, method_evidence=replace(method, problem=short.revision)
    )
    assert await simulate_pair(constrained, constrained) is None
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (0,)


async def test_program_selection_rechecks_active_branch_and_local_day(scene: Scenario) -> None:
    from tests.integration.database.method_support import adopted_method

    from dante.modules.chat.programs import (
        Clarify,
        ProgramChoice,
        ProgramMatch,
        ProgramRequest,
        resolve,
    )
    from dante.modules.intelligence.application.evidence import SourceSlice
    from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee

    s = scene
    ref = await create(s, "measure:branch")
    await SessionApplication(s.factory).write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="m:program",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    grant = await _simulation_permit(s, _closed_window(review(s, ref), ref))
    p = grant.target
    method = adopted_method(p, "simulate_only", START, minimum=30, maximum=60, preparation=11)
    first, sibling, tip = uuid7(), uuid7(), uuid7()
    with s.admin() as db:
        branch = db.execute(
            "SELECT chat_ref,head_ref FROM dante.chat_conversation WHERE client_ref=%s", (s.chat,)
        ).fetchone()
        assert branch
        chat, root = branch
        # The instant Sunday night in UTC is Monday in Rome.
        for key, parent, at in [
            (first, root, "2026-10-25 00:30+00"),
            (sibling, root, "2026-10-25 23:15+00"),
            (tip, first, "2026-10-25 23:45+00"),
        ]:
            db.execute(
                """INSERT INTO dante.chat_turn
            (turn_ref,chat_ref,request_ref,parent_ref,question,answer,status,model,reserved,charge,created_at,finished_at)
            VALUES (%s,%s,%s,%s,'private','private','completed','fixture',0,0,%s,%s)""",
                (key, chat, uuid7(), parent, at, at),
            )
        changed_row = db.execute(
            "UPDATE dante.chat_conversation SET head_ref=%s, revision=revision+1 WHERE chat_ref=%s RETURNING revision",
            (tip, chat),
        ).fetchone()
        assert changed_row
        revision = changed_row[0]
    chosen = ProgramChoice(tip, uuid7(), p.method, "Officina Δ")
    other = ProgramChoice(first, uuid7(), uuid7(), "Officina Δ")
    hidden = replace(other, turn=sibling)
    source = SourceSlice(uuid7(), b"inventory", Guarantee.EXACT, Guarantee.EXACT, True)
    monday = datetime(2026, 10, 26, tzinfo=UTC).date()
    q = ProgramRequest(
        uuid7(),
        s.ctx.self_person_ref,
        s.ctx.principal.auth_session_ref,
        s.chat,
        tip,
        revision,
        p.zone,
        "  OFFICINA   Δ ",
        frozenset({monday}),
        source,
        (other, hidden, chosen, chosen),
    )

    async def lookup(req: ProgramRequest) -> ProgramMatch | Clarify | None:
        async with s.factory.begin() as db:
            return await resolve(db, s.ctx, req, idle=3600)

    match = ProgramMatch(chosen.program, p.method)
    assert await lookup(q) == match
    # A quoted occurrence of the same words is not a second choice.
    with s.admin() as db:
        db.execute("UPDATE dante.chat_turn SET quotation='quoted' WHERE turn_ref=%s", (first,))
    assert await lookup(replace(q, days=None)) == match
    with s.admin() as db:
        db.execute("UPDATE dante.chat_turn SET quotation=NULL WHERE turn_ref=%s", (first,))
    assert await lookup(replace(q, choices=tuple(reversed(q.choices)))) == match
    assert await lookup(replace(q, days=frozenset({monday - DAY}))) == ProgramMatch(
        other.program, other.method
    )
    assert isinstance(await lookup(replace(q, days=None)), Clarify)
    assert isinstance(await lookup(replace(q, choices=(chosen, replace(other, turn=tip)))), Clarify)
    assert await lookup(replace(q, choices=(chosen, replace(chosen, method=uuid7())))) is None
    for bad in (
        replace(q, owner=uuid7()),
        replace(q, session=uuid7()),
        replace(q, client=uuid7()),
        replace(q, head=sibling),
        replace(q, revision=revision + 1),
        replace(q, zone="UTC"),
        replace(q, days=frozenset()),
        replace(q, title="Officina"),
        replace(q, source=replace(source, exhausted=False)),
        replace(q, choices=(hidden,)),
    ):
        assert await lookup(bad) is None
    selected = replace(grant, method_evidence=method, selection=q, program=chosen.program)

    async def authorize() -> SimulationGrant:
        return selected

    result = await simulate(s.factory, s.ctx, authorize, seconds=3)
    assert result
    assert result.proposal.witness
    assert result.proposal.witness.occupied == 71
    for bad_grant in (
        replace(selected, program=other.program),
        replace(selected, selection=replace(q, days=None)),
        replace(selected, selection=replace(q, days=frozenset({monday - DAY}))),
    ):

        async def changed(item: SimulationGrant = bad_grant) -> SimulationGrant:
            return item

        assert await simulate(s.factory, s.ctx, changed, seconds=3) is None
    calls = 0

    async def switch_branch() -> SimulationGrant:
        nonlocal calls
        calls += 1
        if calls == 2:
            with s.admin() as db:
                db.execute(
                    "UPDATE dante.chat_conversation SET head_ref=%s,revision=revision+1 WHERE chat_ref=%s",
                    (sibling, chat),
                )
        return selected

    assert await simulate(s.factory, s.ctx, switch_branch, seconds=3) is None
    assert calls == 2
    assert await lookup(q) is None
    assert await lookup(replace(q, head=sibling, revision=revision + 1)) == ProgramMatch(
        other.program, other.method
    )


async def test_program_deadline_redaction_rechecks_authority_before_delivery(
    scene: Scenario,
) -> None:
    from dante.modules.chat.programs import (
        DeadlineGrant,
        ProgramChoice,
        ProgramRequest,
        explain_deadline,
    )
    from dante.modules.intelligence.application.evidence import (
        Deadline,
        Effect,
        Need,
        Predicate,
        Reading,
        SourceSlice,
    )
    from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee

    s = scene
    with s.admin() as db:
        state = db.execute(
            "SELECT head_ref,revision FROM dante.chat_conversation WHERE client_ref=%s", (s.chat,)
        ).fetchone()
        assert state
        head, rev = state
    choice = ProgramChoice(head, uuid7(), uuid7(), "Maratona")
    cut = SourceSlice(uuid7(), b"inventory", Guarantee.EXACT, Guarantee.EXACT, True)
    request = ProgramRequest(
        uuid7(),
        s.ctx.self_person_ref,
        s.ctx.principal.auth_session_ref,
        s.chat,
        head,
        rev,
        s.ctx.effective_zone_id,
        "Maratona",
        None,
        cut,
        (choice,),
    )
    refs = frozenset({uuid7(), uuid7(), uuid7()})
    need = Need(
        request.work,
        request.owner,
        choice.program,
        "explain_deadline",
        refs,
        START,
        START,
        Predicate.REPORTED_DEADLINE,
    )

    def reading(source: UUID, offset: int) -> Reading:
        return Reading(
            need,
            replace(cut, source=source),
            (
                Deadline(
                    uuid7(),
                    uuid7(),
                    Effect.REPORTED_DEADLINE,
                    START,
                    START,
                    due=(START + offset * DAY).date(),
                ),
            ),
        )

    rows = tuple(reading(key, i) for i, key in enumerate(sorted(refs)))
    grant = DeadlineGrant(
        uuid7(), request.session, cut, need, rows, refs, True, refs, True, datetime.now(UTC) + DAY
    )

    async def publish(
        first: DeadlineGrant, second: DeadlineGrant | None, it: bool = True
    ) -> str | None:
        pending = iter((first, second))

        async def live() -> DeadlineGrant | None:
            return next(pending)

        return await explain_deadline(s.factory, s.ctx, request, live, idle=3600, it=it)

    for it in (True, False):
        base = (
            "Le fonti non concordano sulla scadenza."
            if it
            else "The sources disagree on the deadline."
        )
        assert (
            await publish(grant, replace(grant, readings=rows[::-1]), it)
            == base + " 2026-01-07 · 2026-01-08 · 2026-01-09"
        )
        for visible in (frozenset(), refs - {rows[-1].source.source}):
            masked = replace(grant, visible=visible)
            assert await publish(masked, masked, it) == base
            assert await publish(grant, masked, it) is None
        ambiguous = replace(request, choices=(choice, replace(choice, program=uuid7())))

        async def forbidden() -> DeadlineGrant:
            raise AssertionError("no deadline read before disambiguation")

        message = await explain_deadline(s.factory, s.ctx, ambiguous, forbidden, idle=3600, it=it)
        assert message == (
            "Quale programma intendi? Indicami un dettaglio per distinguerlo."
            if it
            else "Which program do you mean? Give me a detail to tell them apart."
        )

    def at_instant(row: Reading, instant: datetime) -> Reading:
        fact = row.facts[0]
        assert isinstance(fact, Deadline)
        return replace(row, facts=(replace(fact, due=instant),))

    instants = tuple(
        at_instant(row, datetime(2026, 10, 25, i, 30, tzinfo=UTC)) for i, row in enumerate(rows)
    )
    exact = replace(grant, readings=instants)
    timed = await publish(exact, exact)
    assert timed
    assert "02:30:00+02:00" in timed
    assert "02:30:00+01:00" in timed
    assert await publish(grant, exact) is None
    for lost in (
        None,
        replace(grant, session=uuid7()),
        replace(grant, decision=uuid7()),
        replace(grant, expires=START),
        replace(grant, allow_conflict=False),
        replace(grant, inventory=replace(cut, revision=b"changed")),
        replace(grant, peers=refs - {rows[0].source.source}),
        replace(grant, readings=rows[1:]),
        replace(grant, coherent=False),
        replace(grant, need=replace(need, subject=uuid7())),
    ):
        assert await publish(grant, lost) is None
        if lost is not None and lost.decision == grant.decision:
            assert await publish(lost, lost) is None
    with s.admin() as db:
        assert db.execute(
            "SELECT head_ref,revision FROM dante.chat_conversation WHERE client_ref=%s", (s.chat,)
        ).fetchone() == (head, rev)


async def test_monthly_proof_never_publishes_an_incomplete_set_or_repeats_the_read(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.ext.asyncio import AsyncSession

    from dante.context.contracts import DanteContext
    from dante.modules.chat import session_proof
    from dante.modules.chat.access import private_read
    from dante.modules.intelligence.application.private_read import ReadOperation
    from dante.modules.intelligence.contracts.context import InformationGuarantee
    from dante.modules.intelligence.contracts.semantic_query import (
        SemanticQueryOutcome,
        SemanticQueryRequest,
    )
    from dante.modules.temporal.recorded_total import RecordedTotal, recorded_total

    s = scene
    work = uuid7()
    reads = 0
    original = recorded_total
    project = session_proof._Projection.execute

    async def observe(
        db: AsyncSession, ctx: DanteContext, start: datetime, end: datetime
    ) -> RecordedTotal | None:
        nonlocal reads
        reads += 1
        return await original(db, ctx, start, end)

    async def degrade(
        self: session_proof._Projection, request: SemanticQueryRequest
    ) -> SemanticQueryOutcome:
        answer = await project(self, request)
        if request.information_need.requirement == "open":
            return replace(answer, achieved_guarantee=InformationGuarantee.BEST_EFFORT)
        return answer

    monkeypatch.setattr(session_proof, "recorded_total", observe)
    async with (
        s.factory.begin() as db,
        private_read(db, s.ctx, 3600, work, ReadOperation.SESSIONS) as grant,
    ):

        async def read(ref: UUID) -> RecordedTotal | None:
            return await session_proof.session_total(db, s.ctx, START, END, work=ref, access=grant)

        assert await read(uuid7()) is None
        assert reads == 0
        assert await read(work) == RecordedTotal(timedelta(), 0, 0)
        assert reads == 1
        monkeypatch.setattr(session_proof._Projection, "execute", degrade)
        assert await read(work) is None
        assert reads == 2


async def test_exact_dose_distinguishes_total_addition_and_unresolved_intent(
    scene: Scenario,
) -> None:
    from dante.modules.chat.recording_plan import DoseQuestion, decide_simulation

    s = scene
    ref = await create(s, "measure:dose")
    grant = await _simulation_permit(s, _closed_window(review(s, ref), ref))
    session = SessionApplication(s.factory)
    attempt = await session.write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="m:dose",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=START + 40 * MIN,
        pause_ranges=[],
    )

    async def live() -> SimulationGrant:
        return current

    for total in (37, 40, 83, 120):
        current = replace(grant, target=replace(grant.target, total=total))

        residual = await simulate(s.factory, s.ctx, live, seconds=3)
        if total > 40:
            assert residual
            assert residual.proposal.witness
            assert residual.proposal.witness.active == total - 40
        else:
            assert residual is None
        current = replace(current, mode="additional")
        added = await simulate(s.factory, s.ctx, live, seconds=3)
        assert added
        assert added.proposal.witness
        assert added.proposal.witness.active == total
        assert added.proposal.witness.occupied == total + 10
        current = replace(current, mode="unspecified")
        assert await decide_simulation(s.factory, s.ctx, live, seconds=3) == DoseQuestion(
            current.decision
        )
        assert await simulate(s.factory, s.ctx, live, seconds=3) is None
    from typing import Any

    invalid: Any = "unknown"
    with pytest.raises(ValueError, match="authority"):
        replace(grant, mode=invalid)
    from dante.modules.temporal.availability import Window
    from dante.modules.temporal.course_plan import LoadLimit, Neighborhood, Sitting

    start = grant.target.slots[0].start
    slots = tuple(Window(start + i * 7 * DAY, start + i * 7 * DAY + 60 * MIN) for i in range(3))
    frozen = tuple(
        Sitting(i, slots[i].start, slots[i].start + 5 * MIN, slots[i].start + duration * MIN)
        for i, duration in ((1, 35), (2, 25))
    )
    current = replace(
        grant,
        neighborhood=Neighborhood(frozen=frozen),
        target=replace(
            grant.target,
            slots=slots,
            minimum=10,
            maximum=50,
            preparation=5,
            limits=(LoadLimit(frozenset({0, 1}), 60, 60), LoadLimit(frozenset({0}), 50, 45)),
        ),
    )
    expanded = await simulate(s.factory, s.ctx, live, seconds=3)
    assert expanded
    assert expanded.proposal.restricted_to == Neighborhood(frozen=(frozen[1],))
    assert expanded.proposal.witness
    assert expanded.proposal.witness.active == 80
    assert expanded.proposal.witness.sittings[-1] == frozen[1]
    assert not expanded.proposal.proven
    assert expanded.view.scope == "restricted"
    assert expanded.view.unresolved == ("peak", "sittings")
    assert not expanded.view.objective_bounds

    base = replace(grant, target=replace(grant.target, total=80, slots=slots, exact_count=1))
    current = base
    history: list[Simulation] = []
    for _ in slots:
        current = replace(base, previous=tuple(history))
        item = await simulate(s.factory, s.ctx, live, seconds=3)
        assert item
        assert item.proposal.witness
        assert item.proposal.witness.active == 40
        assert len(item.proposal.excluded_days) == len(history)
        assert item.view.parent == (history[-1].view.identity if history else None)
        assert item.view.search_revision not in {p.view.search_revision for p in history}
        history.append(item)
    assert len({p.proposal.witness.sittings[0].slot for p in history if p.proposal.witness}) == 3
    from dante.modules.chat.recording_plan import PlanLimit

    current = replace(base, previous=tuple(history))
    exhausted = await decide_simulation(s.factory, s.ctx, live, seconds=3)
    assert isinstance(exhausted, PlanLimit)
    assert exhausted.reason == "no_distinct_days"
    assert exhausted.parent == history[-1].view.identity
    assert exhausted.problem_revision == history[0].view.problem_revision
    assert exhausted.search_revision not in {p.view.search_revision for p in history}
    for complete, reason in ((False, "inconclusive"), (True, "infeasible")):
        current = replace(base, target=replace(base.target, total=170, complete=complete))
        limited = await decide_simulation(s.factory, s.ctx, live, seconds=3)
        assert isinstance(limited, PlanLimit)
        assert limited.reason == reason
        assert limited.parent is None
    for prior in (
        tuple(history),
        (history[1],),
        (history[0], history[0]),
        (replace(history[0], view=replace(history[0].view, identity=uuid7())),),
    ):
        current = replace(base, previous=prior)
        assert await simulate(s.factory, s.ctx, live, seconds=3) is None
    current = replace(base, previous=(history[0],), target=replace(base.target, calendar=uuid7()))
    assert await simulate(s.factory, s.ctx, live, seconds=3) is None
    seq = iter((grant, replace(grant, mode="additional")))

    async def switched() -> SimulationGrant:
        return next(seq)

    assert await simulate(s.factory, s.ctx, switched, seconds=3) is None
    calls = 0

    async def corrected() -> SimulationGrant:
        nonlocal calls
        calls += 1
        if calls == 2:
            await session.write_editor(
                self_person_ref=s.ctx.self_person_ref,
                operation_id="m:dose-correction",
                activity_ref=ref,
                planned_schedule_ref=None,
                session_ref=attempt.session_ref,
                expected_material_state_ref=attempt.timing_material_state_ref,
                started_at=START,
                ended_at=START + 55 * MIN,
                pause_ranges=[],
            )
        return replace(grant, mode="additional")

    unchanged = await simulate(s.factory, s.ctx, corrected, seconds=3)
    assert unchanged
    assert unchanged.reopened
    assert unchanged.proposal.witness
    assert unchanged.proposal.witness.active == 120
    assert calls == 3


async def test_weekly_goal_live_home_decisive_choice_correction_and_split(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from unittest.mock import Mock

    from dante.modules.chat import history, service
    from dante.modules.chat.activity_time import unavailable
    from dante.modules.temporal import availability

    s = scene
    key = uuid7()
    clock = Mock(wraps=datetime)
    now = datetime(2026, 1, 30, 7, tzinfo=UTC)
    clock.now.return_value = now
    monkeypatch.setattr(service, "datetime", clock)
    monkeypatch.setattr(history, "datetime", clock)

    async def observed(_db: object) -> datetime:
        return now

    monkeypatch.setattr(availability, "_now", observed)
    start = now - DAY
    ref = await create(s, "weekly:focus", start)
    session = SessionApplication(s.factory)
    head: UUID | None = None

    async def send(question: str, language: Literal["it", "en"] = "it") -> str:
        nonlocal head
        async with s.factory.begin() as db:
            _, job = await admit(
                db,
                s.ctx.principal,
                ChatSend(
                    id=key,
                    request=uuid7(),
                    question=question,
                    language=language,
                    head=head,
                    parent=head,
                ),
                3600,
                identity=s.ctx,
            )
            assert job is None
        page = await time_window(s, key)
        assert page.head
        assert page.head != head
        head = page.head
        assert all(t.answer in {unavailable(True), unavailable(False)} for t in page.turns[:-1])
        return page.turns[-1].answer or ""

    mixed = "Per Focus voglio arrivare a due ore questa settimana, aggiungimi altre due ore."
    equal = await send(mixed)
    assert "giorni e orari" in equal
    assert "120 min" in equal
    assert "o per" not in equal
    attempt = await session.write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="weekly:record",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=start,
        ended_at=start + 40 * MIN,
        pause_ranges=[],
    )
    assert await send("Voglio arrivare a due ore di Focus questa settimana, quanto mi manca?") == (
        "Registrati 40 min. Restano 80 min."
    )
    assert "Restano 0 min." in await send(
        "Questa settimana per Focus voglio raggiungere 25 minuti."
    )
    assert await send(mixed) == (
        "Per raggiungere l'obiettivo mancano 80 minuti. Vuoi cercare spazio per 80 o per 120 minuti?"
    )
    assert "giorni e orari" in await send("80 minuti")
    assert "divida" in await send("sabato dalle 9 alle 10 e domenica dalle 9 alle 10")
    split = await send("Sì")
    assert "2026-01-31 10:00" in split
    assert "2026-02-01 09:20" in split
    from dante.platform.database.mappings.chat import ChatTurnRow

    last = (await time_window(s, key)).turns[-1]
    async with s.factory.begin() as db:
        row = await db.get(ChatTurnRow, last.id)
        assert row
        assert row.answer == unavailable(True)
        await db.refresh(row, ["presentation_state"])
        assert row.presentation_state
        assert "Focus" not in row.presentation_state
        assert "09:20" not in row.presentation_state
        assert not row.timeline_action
        assert not row.charge
        assert not await db.scalar(text("SELECT count(*) FROM dante.chat_attempt"))
    async with s.factory.begin() as db:
        replay, job = await admit(
            db,
            s.ctx.principal,
            ChatSend(
                id=key, request=last.request, question="Sì", head=last.parent, parent=last.parent
            ),
            3600,
            identity=s.ctx,
        )
        assert replay.turn == last.id
        assert not replay.timeline_changed
        assert job is None
    other = uuid7()
    await ask_time(s, other, mixed)
    previous = await time_window(s, other)
    assert "80 o per 120" in (previous.turns[-1].answer or "")
    await session.write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="weekly:correct",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=attempt.session_ref,
        expected_material_state_ref=attempt.timing_material_state_ref,
        started_at=start,
        ended_at=start + 55 * MIN,
        pause_ranges=[],
    )
    fresh = (await time_window(s, key)).turns[-1].answer or ""
    assert "65 min" in fresh
    assert "divida" in fresh
    assert "09:20" not in fresh
    assert "divida" in await send("sabato dalle 9 alle 10 e domenica dalle 9 alle 10")
    assert await send("No") == "Registrati 55 min. Restano 65 min."
    await ask_time(s, other, "80", previous.head)
    renewed = await time_window(s, other)
    assert "65 o per 120" in (renewed.turns[-1].answer or "")
    await ask_time(s, other, "il residuo", renewed.head)
    assert "Restano 65 min." in ((await time_window(s, other)).turns[-1].answer or "")
    assert "2026-02-01 10:05" in await send(
        "Per Focus vorrei totalizzare due ore questa settimana, trovami spazio domenica dalle 9 alle 11"
    )
    question = "For Focus I want to reach two hours this week, find me another two hours."
    assert "65 or 120" in await send(question, "en")
    assert "65 or 120" in await send("80 minutes", "en")
    assert "days and times" in await send("120", "en")
    extra = await send("Sunday from 9 am to 12 pm", "en")
    assert "2026-02-01 11:00" in extra
    assert "Which activity" in await send(
        "I want to reach 100 minutes this week. How much is left?", "en"
    )
    assert "45 min remaining" in await send("Focus", "en")
    assert "45 min remaining" in await send(
        "I want to log 100 minutes across all activities this week.", "en"
    )
    assert "120 min" in await send("Per Focus trovami altre due ore questa settimana.")
    assert "2026-02-01 11:00" in await send("domenica dalle 9 alle 12")
    clock.now.return_value = now + 3 * DAY
    assert (await time_window(s, key)).turns[-1].answer == unavailable(True)


async def test_weekly_goal_scope_authority_and_namesakes(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import AsyncMock, Mock

    from dante.modules.chat import activity_time, history, service, weekly_goal, weekly_language
    from dante.modules.chat.access import private_read
    from dante.modules.intelligence.application.private_read import ReadOperation

    s = scene
    key = uuid7()
    clock = Mock(wraps=datetime)
    now = START + 2 * DAY
    clock.now.return_value = now
    monkeypatch.setattr(service, "datetime", clock)
    monkeypatch.setattr(history, "datetime", clock)
    owner = s.ctx.self_person_ref
    session = SessionApplication(s.factory)
    for i, minutes in enumerate((30, 55)):
        at = START + i * DAY
        ref = await create(s, f"week:subject:{i}", at)
        await session.record_manual(
            self_person_ref=owner,
            operation_id=f"week:actual:{i}",
            activity_ref=ref,
            started_at=at,
            ended_at=at + minutes * MIN,
        )
    question = "Per Focus voglio arrivare a 100 minuti questa settimana."
    await ask_time(s, key, question)
    page = await time_window(s, key)
    choices = page.turns[-1].activity_options
    assert choices == ["2026-01-07 · 10:00", "2026-01-08 · 10:00"]
    assert "85" not in (page.turns[-1].answer or "")
    await ask_time(s, key, choices[1], page.head)
    page = await time_window(s, key)
    assert page.turns[-1].answer == "Registrati 55 min. Restano 45 min."
    await create(s, "week:new", now)
    assert (await time_window(s, key)).turns[-1].answer == activity_time.unavailable(True)
    await ask_time(
        s, key, "Voglio arrivare a 100 minuti di tempo personale questa settimana.", page.head
    )
    page = await time_window(s, key)
    assert page.turns[-1].answer == "Registrati 85 min. Restano 15 min."
    turn = uuid7()
    async with (
        s.factory.begin() as db,
        private_read(db, s.ctx, 3600, turn, ReadOperation.SESSIONS) as grant,
    ):
        request = weekly_language.recognize(
            "My goal is 95 minutes of personal time this week.", now.date()
        )
        assert request
        state = await weekly_goal.start(db, s.ctx, now.date(), request)
        monkeypatch.setattr(
            weekly_goal, "session_total", AsyncMock(side_effect=AssertionError("unauthorized read"))
        )
        for invalid in (
            replace(grant, request=replace(grant.request, work=uuid7())),
            replace(grant, request=replace(grant.request, session=uuid7())),
            replace(grant, request=replace(grant.request, subject=uuid7())),
            replace(grant, request=replace(grant.request, destination="model")),
            replace(grant, sources=()),
        ):
            result = await weekly_goal.project(
                db, s.ctx, 3600, turn, state, now, True, access=invalid
            )
            assert result == weekly_goal.View(activity_time.unavailable(True))


async def test_weekly_goal_scope_duration_and_full_constraints_in_both_languages() -> None:
    from datetime import date

    from dante.modules.chat.weekly_language import recognize, selection

    today = date(2026, 1, 30)
    for title in (
        "Restauro bici",
        "Montaggio video 3D",
        "R&D",
        "Redazione - capitolo 2",
        "a" * 300,
    ):
        for amount, minutes in (
            ("ventitré minuti", 23),
            ("un'ora e mezza", 90),
            ("2h15m", 135),
            ("a quarter of an hour", 15),
            ("two hours and thirty minutes", 150),
        ):
            for question in (
                f"Questa settimana per {title}, vorrei totalizzare {amount}. Quanto mi manca?",
                f"How much time do I need to reach {amount} of {title} this week?",
                f"Quanto mi manca per raggiungere {amount} di {title} questa settimana?",
                f"For {title}, my goal this week is {amount}.",
            ):
                target = recognize(question, today)
                assert target, question
                assert (
                    target.target,
                    target.title,
                    target.extra,
                    target.personal,
                    target.search,
                ) == (
                    minutes,
                    title.lower(),
                    None,
                    False,
                    False,
                )
    for question in (
        "Trova spazio per arrivare a 3 ore di Teatro questa settimana, sabato tra le 10 e le 12",
        "Find time to reach three hours of Teatro this week, Saturday from 10 am to 12 pm",
        "Per Teatro voglio arrivare a 3 ore questa settimana, trovami spazio per quelle che mancano sabato 10:00-12:00",
    ):
        requested = recognize(question, today)
        assert requested, question
        assert requested.search
        assert requested.title == "teatro"
        assert requested.target == 180
        (band,) = requested.windows
        assert (band.days, band.start, band.end) == ((5,), 600, 720)
    for question in (
        "Per Teatro voglio raggiungere 3 ore questa settimana, cercami altri 75 minuti",
        "For Teatro this week I want to reach three hours. Find me 75 more minutes.",
        "This week for Teatro add 75 minutes, my goal is 3 hours.",
    ):
        mixed = recognize(question, today)
        assert mixed, question
        assert (mixed.target, mixed.extra, mixed.title) == (180, 75, "teatro")
    for question in (
        "Trovami due ore questa settimana",
        "Find me two hours this week",
        "Per Teatro trovami due ore questa settimana",
        "Find me another hour this week",
        "Voglio raggiungere 60 questa settimana",
        "My goal is 30 m this week",
        "Non voglio raggiungere 120 minuti questa settimana",
        "My goal is 0 hours this week",
        "I want to log two hours next week",
        "I want to reach 80 minutes this week, find time today 09:00-11:00 except after ten",
        "Voglio raggiungere due ore questa settimana, aggiungimi altri 50 minuti ma escludi oggi",
        "Per Teatro voglio raggiungere 40 minuti di Cucina questa settimana",
        "Per Teatro voglio raggiungere 1 ora e 65 minuti questa settimana",
        "For Teatro I want to reach one hour this week and add 25 minutes for Soccer",
        "Mi ha detto «voglio arrivare a due ore questa settimana»",
    ):
        assert recognize(question, today) is None, question
    assert selection("un'ora e mezza") == 90
    assert selection("for 75 minutes") == 75
    assert selection("80 minutes, maybe 120") is None


@pytest.mark.parametrize(("month", "day", "hours"), [(3, 23, 167), (10, 19, 169)])
async def test_weekly_goal_civil_week_clips_activity_and_personal_time_on_both_clock_changes(
    scene: Scenario,
    month: int,
    day: int,
    hours: int,
) -> None:
    from datetime import date

    from dante.modules.chat import weekly_goal, weekly_language
    from dante.modules.chat.access import private_read
    from dante.modules.intelligence.application.private_read import ReadOperation
    from dante.platform.time import local_day_utc_bounds

    s = scene
    zone = s.ctx.effective_zone_id
    ref = await create(s, "goal:clock")
    monday = date(2026, month, day)
    left = local_day_utc_bounds(monday, zone)[0]
    right = local_day_utc_bounds(monday + 7 * DAY, zone)[0]
    assert right - left == hours * 60 * MIN
    await SessionApplication(s.factory).write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id=f"goal:clock:{hours}",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=left - 20 * MIN,
        ended_at=left + 35 * MIN,
        pause_ranges=[(left - 5 * MIN, left + 5 * MIN)],
    )
    turn = uuid7()
    async with (
        s.factory.begin() as db,
        private_read(db, s.ctx, 3600, turn, ReadOperation.SESSIONS) as grant,
    ):
        for title in ("Focus", "tempo personale"):
            question = f"Voglio arrivare a 50 minuti di {title} questa settimana."
            request = weekly_language.recognize(question, monday)
            assert request
            state = await weekly_goal.start(db, s.ctx, monday, request)
            observed = await weekly_goal.project(
                db, s.ctx, 3600, turn, state, right - MIN, True, access=grant
            )
            assert observed.text == "Registrati 30 min. Restano 20 min."
            expired = await weekly_goal.project(
                db, s.ctx, 3600, turn, state, right, True, access=grant
            )
            assert "30 min" not in expired.text


async def test_live_calendar_reopens_only_under_current_simulation_authority(
    scene: Scenario,
) -> None:
    from dante.modules.chat.plan_calendar import CalendarScope
    from dante.modules.temporal.course_plan import Supply
    from dante.modules.temporal.plan_constraints import Reservation, Resource

    s = scene
    ref = await create(s, "agenda:target")
    grant = await _simulation_permit(s, _closed_window(review(s, ref), ref))
    target = grant.target
    at = target.slots[0].start
    await SessionApplication(s.factory).write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="agenda:progress",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    scope = CalendarScope(
        grant.decision,
        uuid7(),
        target.calendar,
        s.ctx.principal.account_ref,
        target.owner,
        s.ctx.principal.auth_session_ref,
        at.date(),
        1,
        datetime.now(UTC) + DAY,
    )
    stock = Supply(
        target.owner,
        target.calendar,
        target.method,
        uuid7(),
        target.slots,
        (Resource("equipment", 1, (1,), (Reservation(95, 150, 1),)),),
    )
    grant = replace(grant, target=replace(target, supply=stock), calendar_read=scope)
    reads = 0

    async def authorize() -> SimulationGrant:
        nonlocal reads
        reads += 1
        if reads == 2:
            await create(s, "agenda:carry", at - 10 * MIN, length=25)
            await create(s, "agenda:overlap", at + 10 * MIN, length=15)
        return grant

    preview = await simulate(s.factory, s.ctx, authorize, seconds=3)
    assert preview
    assert preview.reopened
    assert reads == 3
    proof = preview.proposal.witness
    assert proof
    assert proof.active == 60
    assert proof.occupied == 70
    assert proof.sittings[0].start == at + 25 * MIN
    assert proof.sittings[0].end == at + 95 * MIN
    assert preview.view.problem_revision == proof.problem.revision
    assert preview.view.objective_bounds == (("peak", 60), ("sittings", 1))
    assert preview.view.valid_until <= scope.valid_until
    assert preview.view.current_for(proof.problem, datetime.now(UTC))
    assert not preview.view.current_for(target, datetime.now(UTC))
    assert not preview.view.current_for(proof.problem, preview.view.valid_until)
    again = await simulate(s.factory, s.ctx, authorize, seconds=3)
    assert again
    assert not again.reopened
    assert preview.view == again.view
    for invalid in (
        replace(scope, subject=uuid7()),
        replace(scope, account=uuid7()),
        replace(scope, session=uuid7()),
        replace(scope, decision=uuid7()),
        replace(scope, calendar=uuid7()),
        replace(scope, first=scope.first + DAY),
        replace(scope, valid_until=datetime.now(UTC)),
    ):
        grant = replace(grant, calendar_read=invalid)
        assert await simulate(s.factory, s.ctx, authorize, seconds=3) is None
    grant = replace(grant, calendar_read=scope)
    reads = 0

    async def changed() -> SimulationGrant:
        nonlocal reads
        reads += 1
        return grant if reads == 1 else replace(grant, calendar_read=replace(scope, days=2))

    assert await simulate(s.factory, s.ctx, changed, seconds=3) is None
    await create(s, "agenda:no-space", at + 94 * MIN, length=1)
    before = reads
    assert await simulate(s.factory, s.ctx, authorize, seconds=3) is None
    assert reads == before + 2
    from dante.modules.chat.recording_plan import PlanLimit, decide_simulation

    checks = 0

    async def negative() -> SimulationGrant:
        nonlocal checks
        checks += 1
        if checks == 2:
            # Even an unrelated new item changes the read generation.
            await create(s, "agenda:revision", at + 200 * MIN, length=1)
        return grant

    refused = await decide_simulation(s.factory, s.ctx, negative, seconds=3)
    assert isinstance(refused, PlanLimit)
    assert refused.reason == "infeasible"
    assert checks == 3
    withdrawn = iter((grant, None))

    async def revoke() -> SimulationGrant | None:
        return next(withdrawn)

    assert await decide_simulation(s.factory, s.ctx, revoke, seconds=3) is None


async def test_personal_itinerary_requires_every_current_schedule_and_state(
    scene: Scenario,
) -> None:
    from dante.modules.chat.plan_calendar import CalendarScope
    from dante.modules.temporal.availability import personal_period
    from dante.modules.temporal.course_plan import Supply
    from dante.modules.temporal.plan_constraints import Itinerary, Stop, Transfer

    s = scene
    ref = await create(s, "travel:base")
    grant = await _simulation_permit(s, _closed_window(review(s, ref), ref))
    target = grant.target
    at = target.slots[0].start
    await SessionApplication(s.factory).write_editor(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="travel:progress",
        activity_ref=ref,
        planned_schedule_ref=None,
        session_ref=None,
        expected_material_state_ref=None,
        started_at=START,
        ended_at=END,
        pause_ranges=[],
    )
    await create(s, "travel:before", at - 40 * MIN, length=30)
    await create(s, "travel:after", at + 105 * MIN, length=30)
    async with s.factory.begin() as db:
        basis = await personal_period(db, s.ctx, at.date(), 1)
        assert basis
        prev, nxt = sorted(basis.occupied, key=lambda b: b.interval.start)
    sites = ((prev.schedule, prev.state, "A"), (nxt.schedule, nxt.state, "B"))
    scope = CalendarScope(
        grant.decision,
        uuid7(),
        target.calendar,
        s.ctx.principal.account_ref,
        target.owner,
        s.ctx.principal.auth_session_ref,
        at.date(),
        1,
        datetime.now(UTC) + DAY,
        sites,
    )
    fixed = (Stop(-40, -10, "A"), Stop(105, 135, "B"))
    costs = {("A", "X"): 30, ("X", "B"): 15}
    route = Itinerary(
        "commute/v1",
        ("X",),
        fixed,
        tuple(
            Transfer(a, b, ((-10, costs.get((a, b), 0)),)) for a in "ABX" for b in "ABX" if a != b
        ),
    )
    stock = Supply(target.owner, target.calendar, target.method, uuid7(), target.slots, route=route)
    grant = replace(grant, target=replace(target, supply=stock), calendar_read=scope)

    async def authorize() -> SimulationGrant:
        return grant

    preview = await simulate(s.factory, s.ctx, authorize, seconds=3)
    assert preview
    proof = preview.proposal.witness
    assert proof
    assert proof.sittings[0].start == at + 20 * MIN
    for invalid in (
        (),
        sites[:1],
        (sites[0], sites[0]),
        ((prev.schedule, uuid7(), "A"), sites[1]),
        ((prev.schedule, prev.state, "B"), (nxt.schedule, nxt.state, "A")),
    ):
        grant = replace(grant, calendar_read=replace(scope, locations=invalid))
        assert await simulate(s.factory, s.ctx, authorize, seconds=3) is None
    grant = replace(grant, calendar_read=scope)
    await create(s, "travel:new", at + 155 * MIN, length=10)
    assert await simulate(s.factory, s.ctx, authorize, seconds=3) is None


async def test_pooled_runtime_rechecks_the_owner_after_commit_and_rollback(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One physical connection, two authenticated principals, no ambient owner."""
    from tests.integration.database.watch_support import materialize_routine

    from dante.modules.chat.access import require_interactive
    from dante.modules.chat.contracts import ChatQuery
    from dante.modules.chat.history import library
    from dante.platform.database.runtime import create_database_runtime
    from dante.platform.http.problem import ProblemError

    a = scene
    source = await materialize_routine(
        a, datetime(2027, 3, 7, tzinfo=UTC).date(), "Local", "Europe/Rome"
    )
    runtime = create_database_runtime(a.db.runtime_settings(pool_size=1, max_overflow=0))
    pid = None
    status = text("""
        SELECT pg_backend_pid(),session_user,current_user,
               current_setting('search_path'),nullif(current_setting('dante.test_scope',true),''),
               pg_get_userbyid(p.proowner), p.prosecdef, p.proconfig,
               has_function_privilege(current_user,p.oid,'EXECUTE'),
               has_table_privilege(current_user,'dante.occurrence_generation','SELECT')
        FROM pg_proc p WHERE p.oid='dante.get_self_routine_inventory_seed(uuid,uuid)'::regprocedure
    """)
    seed = text("SELECT dante.get_self_routine_inventory_seed(:actor,:source)")
    try:
        async with owner_scene(a.db, monkeypatch) as b:
            # One locally scoped marker exercises pool cleanup. It is never an identity input.
            for owner, foreign, rollback in (
                (a, b, False),
                (b, a, True),
                (a, b, True),
                (b, a, False),
            ):
                async with runtime.session_factory() as db:
                    await db.begin()
                    info = (await db.execute(status)).one()
                    if pid is None:
                        pid = info[0]
                    assert info[0] == pid
                    assert info[1:3] == ("dante_runtime", "dante_runtime")
                    assert info[3].replace(" ", "") == "pg_catalog,dante,pg_temp"
                    assert info[4] is None
                    assert info[5:7] == ("dante_owner", True)
                    assert [setting.replace(" ", "") for setting in info[7]] == [
                        "search_path=pg_catalog,dante,pg_temp"
                    ]
                    assert info[8:] == (True, False)
                    await db.execute(
                        text("SELECT set_config('dante.test_scope',:value,true)"),
                        {"value": str(foreign.ctx.self_person_ref)},
                    )
                    auth = await require_interactive(db, owner.ctx, 3600)
                    assert auth.person == owner.ctx.self_person_ref
                    assert auth.account == owner.ctx.principal.account_ref
                    with pytest.raises(ProblemError, match="session"):
                        await require_interactive(
                            db,
                            replace(owner.ctx, self_person_ref=foreign.ctx.self_person_ref),
                            3600,
                        )
                    result = await db.scalar(seed, {"actor": auth.person, "source": source})
                    assert (result is not None) == (owner is a)
                    assert await db.scalar(seed, {"actor": auth.person, "source": uuid7()}) is None
                    items = await library(db, auth.account, ChatQuery())
                    assert [item.id for item in items.items] == [owner.chat]
                    for client in (foreign.chat, uuid7()):
                        assert not (await library(db, auth.account, ChatQuery(within=client))).items
                        with pytest.raises(ProblemError, match="missing") as denied:
                            await change(
                                db,
                                auth.account,
                                ChatChange(id=client, action="read", turn=foreign.origin.turn),
                            )
                        assert denied.value.status == 404
                    if rollback:
                        await db.rollback()
                    else:
                        await db.commit()
            # Client and request IDs are scoped. A foreign parent and an absent
            # parent must not surface a difference from a database constraint.
            async with runtime.session_factory.begin() as db:
                for parent in (a.origin.turn, uuid7()):
                    with pytest.raises(ProblemError, match="missing") as missing:
                        await admit(
                            db,
                            b.ctx.principal,
                            ChatSend(
                                id=a.chat,
                                request=a.origin.request,
                                question="Agenda 2027-03-07",
                                parent=parent,
                            ),
                            3600,
                            identity=b.ctx,
                        )
                    assert missing.value.status == 404
                accepted, job = await admit(
                    db,
                    b.ctx.principal,
                    ChatSend(id=a.chat, request=a.origin.request, question="Agenda 2027-03-07"),
                    3600,
                    identity=b.ctx,
                )
                assert job is None
                assert accepted.turn is not None
                assert accepted.turn != a.origin.turn
            for actor, expected in ((a, a.origin.turn), (b, accepted.turn)):
                async with runtime.session_factory.begin() as db:
                    page = await window(db, actor.ctx.principal.account_ref, ChatWindow(id=a.chat))
                    assert page.head == expected
    finally:
        await runtime.dispose()
