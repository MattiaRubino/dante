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


async def test_real_correction_replaces_paused_duration_and_stop_blocks_delivery(
    scene: Scenario,
) -> None:
    s = scene
    actor = s.ctx.self_person_ref
    ref = await create(s, "measure:main")
    request = review(s, ref)
    sessions = SessionApplication(s.factory)
    async with s.factory.begin() as db:
        initial = await describe_recordings(db, s.ctx, request)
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
        assert await recheck(db, s.ctx, initial, request) is None
        before = await describe_recordings(db, s.ctx, request)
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
        assert await recheck(db, s.ctx, before, request) is None
        after = await describe_recordings(db, s.ctx, request)
        assert after.result.typical == 60
    async with s.factory.begin() as db:
        assert await recheck(db, s.ctx, after, request) is not None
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
        assert await recheck(db, s.ctx, after, request) is None
        with pytest.raises(PermissionError):
            await describe_recordings(db, s.ctx, request)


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
    async with s.factory.begin() as db:
        view = await describe_recordings(db, s.ctx, request)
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
        assert await recheck(db, s.ctx, view, request) is None
        assert (await describe_recordings(db, s.ctx, request)).result.not_performed == 1
        with pytest.raises(PermissionError):
            await describe_recordings(
                db, s.ctx, replace(request, cohort=replace(request.cohort, subject=uuid7()))
            )
        with pytest.raises(PermissionError):
            await describe_recordings(
                db, s.ctx, replace(request, opportunities=((uuid7(), START),))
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
    started, release = asyncio.Event(), asyncio.Event()

    async def worker() -> bool:
        async with s.factory.begin() as db:
            prior = await describe_recordings(db, s.ctx, request)
        started.set()
        await release.wait()
        async with s.factory.begin() as db:
            return await recheck(db, s.ctx, prior, request) is not None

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
    await ask_time(s, key, "il 9 gennaio alle 11", page.head)
    page = await time_window(s, key)
    assert page.turns[-1].activity_options == options
    await create(s, "measure:third", START + 2 * DAY)
    await ask_time(s, key, options[0], page.head)
    page = await time_window(s, key)
    assert "Non posso verificare" in (page.turns[-1].answer or "")
    assert not page.turns[-1].activity_options
