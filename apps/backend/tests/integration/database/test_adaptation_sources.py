"""Real owner reads from Temporal and memory in separate delivery transactions."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

import pytest
from sqlalchemy import text
from tests.integration.database.watch_support import Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene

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
from dante.modules.chat.service import admit
from dante.modules.intelligence.application.choices import Comparison, Frontier
from dante.modules.intelligence.application.estimates import Cohort, Guidance, Span
from dante.modules.memory.owner import apply, locked, selected_rules
from dante.modules.memory.rules import DeclarationControl, FieldChange, MemoryChange, resolve
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.modules.temporal.session_recording_deletion import SessionRecordingDeletions
from dante.modules.temporal.session_runtime import SessionApplication
from dante.platform.database.references import NativeRef, ScopedRecordRef

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]
START = datetime(2026, 1, 7, 9, tzinfo=UTC)
MIN = timedelta(minutes=1)
END = START + 60 * MIN
DAY = timedelta(days=1)


async def create(s: Scenario, op: str, start: datetime = START) -> NativeRef:
    result = await TemporalAuthoringApplication(s.factory).create_activity(
        self_person_ref=s.ctx.self_person_ref,
        operation_id=op,
        title="Focus",
        placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=start + 60 * MIN),
        planned_slices=(None,),
        planned_slice_names=("Part",),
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


async def test_cascaded_skip_counts_once_and_explicit_memory_is_independent(
    scene: Scenario,
) -> None:
    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "measure:skip")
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
        assert view.result.not_performed == 1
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


async def time_window(s: Scenario, key: UUID) -> ChatPage:
    async with s.factory.begin() as db:
        return await window(
            db,
            s.ctx.principal.account_ref,
            ChatWindow(id=key),
            session=s.ctx.principal.auth_session_ref,
            ctx=s.ctx,
            idle=3600,
        )


async def test_named_activity_time_choices_correction_and_withdrawal(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "measure:a")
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
        ended_at=START + 10 * MIN,
        pause_ranges=[],
    )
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


async def test_series_progress_distinguishes_due_sessions_and_open_evidence(
    scene: Scenario,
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
        for offset, duration in [(0, 20), (25, 25)] if i == 0 else [(0, 45)]:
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
            await recordings(db, s.ctx, frozenset({items[0]}), max_attempts=1)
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
    partial = await time_window(s, key)
    assert "1 senza attività collegata" in (partial.turns[-1].answer or "")
    assert await refs() == items
    await generate(date(2026, 1, 30), date(2026, 1, 31))
    complete = await time_window(s, key)
    assert complete.item.isolated
    answer = complete.turns[-1].answer or ""
    assert "1080 min" in answer, answer
    assert "24 su 30" in answer
    assert "25 sessioni concluse" in answer
    assert "4 non svolte" in answer
    assert "2 da verificare" in answer
    assert "B1" not in answer
    assert len(await refs()) == 30

    assert "senza attività collegata" not in answer
    assert "parti segnate come non svolte · 1" in answer
    corrected = datetime(2026, 2, 2, 9, tzinfo=UTC)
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
    await RecurringAuthoringApplication(s.factory).create_routine(
        self_person_ref=actor,
        operation_id="other-same-title",
        title="Focus",
        life_area_intent=None,
        recurrence=spec,
    )
    assert "1035 min" not in (await time_window(s, key)).model_dump_json()
    assert "1035 min" not in (await time_window(s, another)).model_dump_json()


async def test_open_routine_reports_only_the_proven_month_without_creating_activities(
    scene: Scenario,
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
    key = uuid7()
    await ask_time(s, key, "Quanto tempo ho registrato per la routine Chitarra a gennaio 2026?")
    page = await time_window(s, key)
    answer = page.turns[-1].answer or ""
    assert "Serie aperta" in answer, answer
    assert "31 da verificare" in answer
    assert "0 min" not in answer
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

    async def logout(db: AsyncSession, ctx: DanteContext, refs: frozenset[UUID]) -> Recordings:
        source = await recordings(db, ctx, refs)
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
    row, revision, execution = uuid7(), uuid7(), uuid7()

    def read(bound: c.Scope, definition: c.Field) -> c.Sample:
        assert bound == scope
        return c.Sample(definition, row, revision, execution, actor, actor, 60)

    for stage in (c.Stage.PLAN, c.Stage.PERFORMED):
        definition = replace(field, stage=stage)
        measurement = c.tool(
            scope, definition, read, grant=c.ToolGrant(scope, frozenset({definition}))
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
