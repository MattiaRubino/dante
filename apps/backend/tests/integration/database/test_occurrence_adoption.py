"""One reviewed occurrence. Use real Temporal, owner access, guards and receipts."""

import asyncio
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID, uuid4, uuid7

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from tests.integration.database.watch_support import Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene

from dante.modules.chat import changes, week
from dante.modules.chat import move_receipt as receipt
from dante.modules.chat import occurrence_move as move
from dante.modules.chat.actions import confirm_instance
from dante.modules.chat.contracts import (
    ChatChange,
    ChatOutcomeQuery,
    ChatSend,
    ChatWindow,
    MovePart,
)
from dante.modules.chat.history import change, window
from dante.modules.chat.history import outcome as read_outcome
from dante.modules.chat.origin import CommandBasis, Operation, resolve
from dante.modules.chat.service import admit
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.availability import personal_day
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.modules.temporal.recurrence import CalendarRecurrence
from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
from dante.modules.temporal.routine_occurrence_materialization import (
    RoutineOccurrenceMaterializationApplication,
)
from dante.modules.temporal.routine_occurrence_policy import RoutineOccurrencePolicyApplication
from dante.modules.temporal.schedule import NamedZoneLocalIntervalPlacement
from dante.modules.temporal.session_runtime import SessionApplication
from dante.platform.database.mappings.chat import ChatConversationRow, ChatTurnRow
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow
from dante.platform.database.references import NativeRef
from dante.platform.http.problem import ProblemError

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]
ZONE = "Europe/Rome"
# Preserve the reference date while it is future, then use the next January.
TODAY = datetime.now(UTC).date()
DAY = date(max(2027, TODAY.year + int((TODAY.month, TODAY.day) >= (1, 15))), 1, 16)
NEXT = DAY + timedelta(days=1)
TARGET = datetime.combine(DAY, time(11, 30))


async def seed(s: Scenario) -> None:
    actor = s.ctx.self_person_ref
    routine = await RecurringAuthoringApplication(s.factory).create_routine(
        self_person_ref=actor,
        operation_id="study:series",
        title="Inglese",
        life_area_intent=None,
        recurrence=CalendarRecurrence(
            family_code="calendar_wall_clock",
            range_kind="expected_count",
            expected_occurrence_count=2,
            effective_from=DAY,
            effective_until=None,
            pattern_code="daily",
            interval_count=1,
            clock_basis_code="named_zone",
            zone_id=ZONE,
            pattern_anchor_date=None,
            wall_times=(time(10),),
            weekdays=(),
            month_days=(),
            ordinal_weekdays=(),
            year_month_days=(),
            nonexistent_local_time_policy="skip_civil_candidate",
            ambiguous_local_time_policy="earlier",
        ),
    )
    # Sixty active minutes and ten preparation minutes occupy one native envelope.
    await RoutineOccurrencePolicyApplication(s.factory).set(
        self_person_ref=actor,
        routine_ref=routine.source_ref,
        duration_minutes=70,
        reminder_lead_minutes=None,
        activity_template={"version": 1, "session_capture_mode": "record_and_live"},
    )
    await RoutineOccurrenceMaterializationApplication(s.factory).checkpoint_window(
        self_person_ref=actor,
        operation_id="study:two",
        start_date=DAY,
        end_date_exclusive=NEXT + timedelta(days=1),
        effective_zone_id=ZONE,
    )


async def offer(s: Scenario, *, notify: bool = True) -> tuple[move.Offer, CommandBasis]:
    async with s.factory.begin() as db:
        parent = await db.get(ChatTurnRow, s.origin.turn)
        assert parent
        chat = await db.get(ChatConversationRow, parent.chat_ref)
        assert chat
        plan = await move.preview(
            db,
            s.ctx,
            title="Inglese",
            start=TARGET,
            now=datetime.now(UTC),
            conversation=chat.chat_ref,
            proposal=parent.turn_ref,
            revision=chat.revision,
            notify=notify,
        )
        parent.timeline_action = plan.model_dump_json()
        q = ChatSend(
            id=s.chat,
            parent=parent.turn_ref,
            head=parent.turn_ref,
            request=uuid4(),
            question="Confermo",
        )
        return plan, resolve(chat.chat_ref, chat.revision, uuid7(), Operation.ACCEPT, q, parent)


def confirmation(s: Scenario, question: str = "Confermo") -> ChatSend:
    return ChatSend(
        id=s.chat, parent=s.origin.turn, head=s.origin.turn, request=uuid4(), question=question
    )


async def accept(s: Scenario, basis: CommandBasis, question: str = "Confermo") -> receipt.Evidence:
    async with s.factory.begin() as db:
        parent = await db.get(ChatTurnRow, s.origin.turn)
        assert parent
        return await confirm_instance(db, s.ctx, confirmation(s, question), parent, basis, 3600)


async def test_move_metadata_cannot_self_approve_a_single_occurrence(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.integration.database.chat_delivery_support import clients

    from dante.modules.chat.contracts import ChatReceipt
    from dante.platform.database.mappings.chat import ChatAttemptRow

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    await seed(scene)
    async with clients(scene) as (a, _):
        request = ChatSend(
            id=uuid7(), request=uuid7(), question=f"Sposta solo Inglese del {NEXT} alle 11:30"
        )
        response = await a.post("chat/send", json=request.model_dump(mode="json"))
        assert response.status_code == 200
        preview = ChatReceipt.model_validate(response.json())
        assert preview.turn
        assert not preview.timeline_changed
        window_response = await a.post("chat/window", json={"id": str(request.id)})
        assert window_response.status_code == 200
        shown = window_response.json()["turns"][-1]
        assert shown["instance_decision"]
        assert "11:30" in shown["answer"]
        confirm = ChatSend(
            id=request.id,
            request=uuid7(),
            head=preview.turn,
            parent=preview.turn,
            question="Confermo",
        )
        for q in (request.model_copy(update={"id": uuid7(), "request": uuid7()}), confirm):
            for field in ("approved", "occurrence_id", "operation_id", "proposal_id"):
                value = True if field == "approved" else str(preview.turn)
                resp = await a.post("chat/send", json={**q.model_dump(mode="json"), field: value})
                assert resp.status_code == 422
            async with scene.factory.begin() as db:
                assert not await db.scalar(
                    select(ChatTurnRow).where(ChatTurnRow.request_ref == q.request)
                )
                assert not await db.scalar(select(PlanMoveReceiptRow))
                assert not await db.scalar(select(ChatAttemptRow))
        # The invalid wire did not consume the request. Only the valid consent
        # can move this occurrence. Its replay cannot produce another receipt.
        committed = await a.post("chat/send", json=confirm.model_dump(mode="json"))
        assert committed.status_code == 200
        accepted = ChatReceipt.model_validate(committed.json())
        assert accepted.timeline_changed
        assert accepted.turn
        replay = await a.post("chat/send", json=confirm.model_dump(mode="json"))
        assert replay.status_code == 200
        assert replay.json()["turn"] == str(accepted.turn)
        async with scene.factory.begin() as db:
            assert len((await db.scalars(select(PlanMoveReceiptRow))).all()) == 1


async def test_second_occurrence_preserves_the_first_and_the_adopted_base(scene: Scenario) -> None:
    from dante.modules.chat.timeline_checks import window as timeline
    from dante.modules.memory.api import MemoryQuery, page
    from dante.modules.memory.owner import apply
    from dante.modules.memory.rules import FieldChange, MemoryChange
    from dante.modules.temporal.application import TimelineNamedZoneLocalActivityItem

    s = scene
    await seed(s)
    now = datetime.now(UTC)
    async with s.factory.begin() as db:
        (instance,) = await timeline(db, s.ctx, NEXT)
        assert isinstance(instance, TimelineNamedZoneLocalActivityItem)
        target = instance.activity_ref
        first = await personal_day(db, s.ctx, DAY)
        second = await personal_day(db, s.ctx, NEXT)
        assert first
        assert second
        (previous,) = second.occupied
        assert previous.occurrence
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(),
                expected=None,
                target=target,
                action="EDIT",
                zone=ZONE,
                changes=(
                    FieldChange(weekly=False, dimension="minutes", operation="SET", minutes=45),
                    FieldChange(
                        weekly=False, dimension="period", operation="SET", period="evening"
                    ),
                ),
            ),
            now,
        )
        original = await page(db, s.ctx, MemoryQuery(), now)
        assert len(original.entries[0].fields) == 2

    head = s.origin.turn
    for message, committed in (
        (f"Sposta solo Inglese del {NEXT} alle 11:30", False),
        ("Confermo", True),
    ):
        async with s.factory.begin() as db:
            q = ChatSend(id=s.chat, head=head, parent=head, request=uuid4(), question=message)
            out, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
            assert job is None
            assert out.turn
            head = out.turn
            assert out.timeline_changed == committed
        async with s.factory.begin() as db:
            shown = await window(
                db,
                s.ctx.principal.account_ref,
                ChatWindow(id=s.chat),
                session=s.ctx.principal.auth_session_ref,
            )
            assert shown.turns[-1].instance_decision == (not committed)
            if not committed:
                assert "11:30" in (shown.turns[-1].answer or "")
            current = await personal_day(db, s.ctx, NEXT)
            other = await personal_day(db, s.ctx, DAY)
            assert current
            assert other
            assert other.occupied == first.occupied
            (actual,) = current.occupied
            assert actual.occurrence == previous.occurrence
            assert actual.schedule == previous.schedule
            assert actual.interval.start == previous.interval.start + timedelta(
                minutes=90 * int(committed)
            )
            assert actual.interval.end - actual.interval.start == timedelta(minutes=70)
            assert (actual.state != previous.state) == committed
            assert await page(db, s.ctx, MemoryQuery(), now) == original


async def test_single_materialized_placement_and_independent_notice(scene: Scenario) -> None:
    s = scene
    await seed(s)
    async with s.factory.begin() as db:
        before = await personal_day(db, s.ctx, DAY)
        following = await personal_day(db, s.ctx, NEXT)
        assert before
        assert following
        assert len(following.occupied) == 1
    plan, basis = await offer(s)
    assert plan.source.start.time() == time(10)
    assert plan.source.end.time() == time(11, 10)
    assert plan.end.time() == time(12, 40)
    async with s.factory.begin() as db:
        assert before == await personal_day(db, s.ctx, DAY)
        assert await db.scalar(select(PlanMoveReceiptRow)) is None
    outcome = await accept(s, basis)
    assert outcome.notice == "PENDING"
    assert outcome.card is None
    assert outcome == await accept(s, basis)
    async with s.factory.begin() as db:
        after = await personal_day(db, s.ctx, DAY)
        other = await personal_day(db, s.ctx, NEXT)
        assert after
        assert other
        assert other.occupied == following.occupied
        (placed,) = after.occupied
        assert (placed.occurrence, placed.schedule, placed.state) == (
            plan.source.occurrence,
            plan.source.schedule,
            outcome.result,
        )
        assert placed.interval.start == TARGET.replace(tzinfo=UTC) - timedelta(hours=1)
        assert placed.interval.end - placed.interval.start == timedelta(minutes=70)
        assert not await receipt.cards(db, s.ctx, 3600)
    with s.admin() as conn:
        assert (
            conn.execute("""SELECT count(*) FROM dante.plan_move_receipt r JOIN dante.schedule_revision_operation o
        ON o.operation_id=r.native_operation AND o.schedule_ref=r.schedule_ref AND o.self_person_ref=r.self_person_ref
        AND o.expected_material_state_ref=r.prior_state AND o.material_state_ref=r.result_state""").fetchone()
            == (1,)
        )
    async with s.factory.begin() as db:
        done = await receipt.settle(db, s.ctx, 3600, outcome.operation)
        assert done.notice == "PUBLISHED"
        assert done.card
    async with s.factory.begin() as db:
        assert done == await receipt.settle(db, s.ctx, 3600, outcome.operation, withdraw=True)
        (card,) = await receipt.cards(db, s.ctx, 3600)
        assert card.ref == done.card
        assert card.opened is None
        (opened,) = await receipt.cards(db, s.ctx, 3600, open_ref=card.ref)
        assert opened.opened
        assert (opened,) == await receipt.cards(db, s.ctx, 3600, open_ref=card.ref)
        assert after == await personal_day(db, s.ctx, DAY)


@pytest.mark.parametrize(
    "reason", ["outside", "conflict", "session", "branch", "unlinked", "revision"]
)
async def test_proof_cannot_survive_a_changed_basis(scene: Scenario, reason: str) -> None:
    s = scene
    await seed(s)
    plan, basis = await offer(s)
    if reason in ("outside", "conflict"):
        start = TARGET + (timedelta(days=4) if reason == "outside" else timedelta(minutes=5))
        await TemporalAuthoringApplication(s.factory).create_event(
            self_person_ref=s.ctx.self_person_ref,
            operation_id="external:calendar",
            title="Call",
            placement=NamedZoneLocalIntervalPlacement(start, start + timedelta(minutes=5), ZONE),
        )
    elif reason == "session":
        await SessionApplication(s.factory).start(
            self_person_ref=s.ctx.self_person_ref,
            subject_kind="activity",
            subject_native_ref=NativeRef(plan.source.activity),
            operation_id="study:session",
        )
    elif reason == "branch":
        with s.admin() as conn:
            conn.execute(
                "UPDATE dante.chat_conversation SET head_ref=NULL WHERE chat_ref=%s",
                (basis.conversation,),
            )
    elif reason == "unlinked":
        basis = replace(basis, predecessor=uuid7())
    else:
        basis = replace(basis, revision=basis.revision + 1)
    with pytest.raises(move.ActiveSessionError if reason == "session" else ProtectedPlanError):
        await accept(s, basis)
    async with s.factory.begin() as db:
        assert await db.scalar(select(PlanMoveReceiptRow)) is None
        current = await personal_day(db, s.ctx, DAY)
        assert current
        assert any(p.state == plan.source.state for p in current.occupied)


async def test_partial_day_and_live_session_cannot_reuse_apparently_free_slot(
    scene: Scenario,
) -> None:
    from dante.modules.temporal.availability import Question, Status, assess, verify
    from dante.modules.temporal.availability_sources import placements
    from dante.modules.temporal.schedule import DateSpanPlacement

    s = scene
    await seed(s)
    actor = s.ctx.self_person_ref
    plan, basis = await offer(s)
    request = Question.civil(TARGET, TARGET + timedelta(minutes=70), ZONE, 70)
    until = datetime.now(UTC) + timedelta(minutes=10)

    async def current_series() -> dict[UUID, tuple[UUID, UUID]]:
        async with s.factory.begin() as db:
            return {
                r.schedule_ref: (r.occurrence_ref, r.material_state_ref)
                for r in await placements(db, actor)
                if r.occurrence_ref
            }

    original = await current_series()
    assert len(original) == 2
    async with s.factory.begin() as db:
        initial = await assess(db, s.ctx, request, until=until)
        assert initial.status == Status.WINDOW
        assert initial.first == request.span
    # Another session commits a day-only constraint after the preview.
    await TemporalAuthoringApplication(s.factory).create_activity(
        self_person_ref=actor,
        operation_id="study:unresolved",
        title="Laboratorio",
        placement=DateSpanPlacement(DAY, NEXT),
    )
    async with s.factory.begin() as db:
        partial = await assess(db, s.ctx, request, until=until)
        assert partial.status == Status.UNKNOWN
        assert partial.limit == "day_policy"
        assert partial.first is None
        assert not await verify(db, s.ctx, initial, until=until)
    await SessionApplication(s.factory).start(
        self_person_ref=actor,
        subject_kind="activity",
        subject_native_ref=NativeRef(plan.source.activity),
        operation_id="study:session-change",
    )
    with pytest.raises(ProtectedPlanError):
        await accept(s, basis)
    async with s.factory.begin() as db:
        fresh = await assess(db, s.ctx, request, until=until)
        assert fresh.status == Status.UNKNOWN
        assert not fresh.first
        assert not await db.scalar(select(PlanMoveReceiptRow))
    assert await current_series() == original


@pytest.mark.parametrize("case", ["commit", "alternative", "session", "rollback"])
async def test_conditional_week_protects_the_whole_occurrence_and_other_days(
    scene: Scenario, case: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    await seed(s)
    third = NEXT + timedelta(days=1)
    start = datetime.combine(third, time(10))
    await TemporalAuthoringApplication(s.factory).create_event(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="study:third",
        title="Riunione",
        placement=NamedZoneLocalIntervalPlacement(start, start + timedelta(hours=1), ZONE),
    )
    text = (
        f"Organizza dal {DAY} per 3 giorni dalle 10 alle 12:40: Palestra 90 minuti solo 10-11:30, "
        f"sposta solo Inglese del {DAY} solo se necessario"
    )

    async def send(msg: ChatSend, changed: bool = False) -> ChatTurnRow:
        async with s.factory.begin() as db:
            result, job = await admit(db, s.ctx.principal, msg, 3600, identity=s.ctx)
            assert result.turn
            assert job is None
        async with s.factory.begin() as db:
            assert await admit(db, s.ctx.principal, msg, 3600, identity=s.ctx) == (result, None)
            row = await db.get(ChatTurnRow, result.turn)
            assert row
            assert row.answer
            assert result.timeline_changed == changed
            db.expunge(row)
            return row

    proposal = ChatSend(
        id=s.chat, request=uuid4(), head=s.origin.turn, parent=s.origin.turn, question=text
    )
    offered = await send(proposal)
    assert offered.timeline_action
    assert offered.answer
    assert "11:30-12:40" in offered.answer
    ticket = week.Proposal.model_validate_json(offered.timeline_action)
    plan = ticket.choices[0].instance
    assert plan
    assert plan.start == TARGET
    assert plan.end - plan.start == timedelta(minutes=70)
    account = s.ctx.principal.account_ref
    actor = s.ctx.self_person_ref
    async with s.factory.begin() as db:
        initial = await personal_day(db, s.ctx, DAY)
        following = await personal_day(db, s.ctx, NEXT)
        assert initial
        assert following
        prior = await read_outcome(
            db, account, ChatOutcomeQuery(id=s.chat, request=proposal.request), person=actor
        )
        (part,) = prior.parts
        assert isinstance(part, MovePart)
        assert part.result == "awaiting_confirmation"

    if case == "alternative":
        other = uuid4()
        removal = await send(
            ChatSend(id=other, request=uuid4(), question=f"Elimina evento Riunione il {third}")
        )
        await send(
            ChatSend(
                id=other,
                request=uuid4(),
                head=removal.turn_ref,
                parent=removal.turn_ref,
                question="Confermo eliminazione",
            ),
            changed=True,
        )
    elif case == "session":
        await SessionApplication(s.factory).start(
            self_person_ref=actor,
            subject_kind="activity",
            subject_native_ref=NativeRef(plan.source.activity),
            operation_id="study:live",
        )
    elif case == "rollback":
        commit = changes.commit

        async def fail_after_creation(*args: Any, **kwargs: Any) -> None:
            await commit(*args, **kwargs)
            raise ProtectedPlanError

        monkeypatch.setattr(changes, "commit", fail_after_creation)

    choice = ChatSend(
        id=s.chat,
        request=uuid4(),
        parent=offered.turn_ref,
        head=offered.turn_ref,
        question="Confermo piano 1",
    )
    result = await send(choice, changed=case == "commit")
    async with s.factory.begin() as db:
        current = await personal_day(db, s.ctx, DAY)
        other_day = await personal_day(db, s.ctx, NEXT)
        assert current
        assert other_day
        assert other_day.occupied == following.occupied
        row = await db.scalar(select(PlanMoveReceiptRow))
        if case == "commit":
            assert row
            assert row.notice_state == "NONE"
            assert row.proposal_ref == offered.turn_ref
            assert len(current.occupied) == 2
            (moved,) = [p for p in current.occupied if p.schedule == plan.source.schedule]
            assert moved.occurrence == plan.source.occurrence
            assert (moved.interval.start, moved.interval.end) == (row.starts_at, row.ends_at)
            outcome = await read_outcome(
                db, account, ChatOutcomeQuery(id=s.chat, request=choice.request), person=actor
            )
            (completed,) = outcome.parts
            assert isinstance(completed, MovePart)
            assert completed.result == "committed"
        else:
            assert row is None
            assert current.occupied == initial.occupied
            assert result.answer
            assert "Nessuna modifica" in result.answer
    if case == "alternative":
        new = await send(
            proposal.model_copy(
                update={"request": uuid4(), "head": result.turn_ref, "parent": result.turn_ref}
            )
        )
        assert new.answer
        assert "Invariata" in new.answer
        assert str(third) in new.answer
        assert new.timeline_action
        revised = week.Proposal.model_validate_json(new.timeline_action)
        assert all(c.instance is None for c in revised.choices)


async def test_receipt_write_failure_rolls_back_even_when_caller_catches(scene: Scenario) -> None:
    s = scene
    await seed(s)
    plan, basis = await offer(s)
    with s.admin() as conn:
        conn.execute("REVOKE INSERT ON dante.plan_move_receipt FROM dante_runtime")
    async with s.factory.begin() as db:
        parent = await db.get(ChatTurnRow, s.origin.turn)
        assert parent
        with pytest.raises(DBAPIError, match="permission denied"):
            await confirm_instance(db, s.ctx, confirmation(s), parent, basis, 3600)
        current = await personal_day(db, s.ctx, DAY)
        assert current
        assert current.occupied[0].state == plan.source.state
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation WHERE schedule_ref=%s",
            (plan.source.schedule,),
        ).fetchone() == (0,)


@pytest.mark.parametrize("terminal", ["WITHDRAWN", "EXPIRED", "NONE", "PUBLISHED"])
async def test_lost_follow_up_cannot_replay_or_compensate_placement(
    scene: Scenario, terminal: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    await seed(s)
    plan, basis = await offer(s, notify=terminal != "NONE")
    result = await accept(s, basis)

    async def lost_publication() -> None:
        async with s.factory.begin() as db:
            await receipt.settle(db, s.ctx, 3600, result.operation)
            raise RuntimeError("publication failed")

    with pytest.raises(RuntimeError, match="publication failed"):
        await lost_publication()
    assert result == await accept(s, basis)
    if terminal == "EXPIRED":

        async def late(db: object) -> datetime:
            return TARGET.replace(tzinfo=UTC) - timedelta(hours=1)

        monkeypatch.setattr(receipt, "now", late)
    async with s.factory.begin() as db:
        assert not await receipt.cards(db, s.ctx, 3600)
        done = await receipt.settle(
            db, s.ctx, 3600, result.operation, withdraw=terminal == "WITHDRAWN"
        )
        assert done.notice == terminal
        assert done.result == result.result
        assert result.result != plan.source.state
    async with s.factory.begin() as db:
        assert done == await receipt.settle(db, s.ctx, 3600, result.operation)
        assert len(await receipt.cards(db, s.ctx, 3600)) == int(terminal == "PUBLISHED")


async def test_exact_consent_and_concurrent_consumption_recover_after_chat_removal(
    scene: Scenario,
) -> None:
    s = scene
    await seed(s)
    plan, basis = await offer(s)
    for wrong in ("No", "Confermo piano 2", "Confermo serie", "Confermo se necessario"):
        with pytest.raises(ProtectedPlanError):
            await accept(s, basis, wrong)
    left, right = await asyncio.gather(accept(s, basis), accept(s, basis))
    assert left == right
    assert left.notice == "PENDING"
    with pytest.raises(ProtectedPlanError):
        await accept(s, replace(basis, turn=uuid7()))
    with s.admin() as conn:
        conn.execute(
            "UPDATE dante.chat_turn SET timeline_action=NULL WHERE turn_ref=%s",
            (basis.predecessor,),
        )
        conn.execute(
            "UPDATE dante.chat_conversation SET deleted=true,title='' WHERE chat_ref=%s",
            (basis.conversation,),
        )
    a, b = await asyncio.gather(
        receipt.recover(s.factory, s.ctx, 3600), receipt.recover(s.factory, s.ctx, 3600)
    )
    (done,) = a + b
    assert done.notice == "PUBLISHED"
    assert done.result == left.result
    assert not await receipt.recover(s.factory, s.ctx, 3600)
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation WHERE schedule_ref=%s",
            (plan.source.schedule,),
        ).fetchone() == (1,)


async def test_logout_fences_replay_and_delivery_without_erasing_the_fact(scene: Scenario) -> None:
    s = scene
    await seed(s)
    plan, basis = await offer(s)
    result = await accept(s, basis)
    with s.admin() as conn:
        conn.execute(
            "UPDATE dante.auth_session SET revoked_at=clock_timestamp(),revocation_reason_code='logout' WHERE auth_session_ref=%s",
            (s.ctx.principal.auth_session_ref,),
        )
    with pytest.raises(ProblemError, match="session"):
        await accept(s, basis)
    with pytest.raises(ProblemError, match="session"):
        await receipt.recover(s.factory, s.ctx, 3600)
    with s.admin() as conn:
        assert conn.execute(
            "SELECT notice_state,result_state FROM dante.plan_move_receipt WHERE proposal_ref=%s",
            (plan.proposal,),
        ).fetchall() == [("PENDING", result.result)]


@pytest.mark.parametrize(
    "suffix",
    [
        "",
        ". Avvisami quando hai fatto",
        ", mandami una notifica",
        ". Crea un alert",
        ". Poi avvisami qui nel pannello. Non toccare la serie.",
    ],
)
async def test_real_home_confirmation_control_and_optional_receipt(
    scene: Scenario, suffix: str
) -> None:
    s = scene
    await seed(s)
    head = s.origin.turn

    async def send(question: str, *, changed: bool = False) -> tuple[str, bool]:
        nonlocal head
        msg = ChatSend(id=s.chat, parent=head, head=head, request=uuid4(), question=question)
        async with s.factory.begin() as db:
            outcome, job = await admit(
                db, s.ctx.principal, msg, 3600, identity=s.ctx, notices_available=True
            )
            assert job is None
            assert outcome.turn
            head = outcome.turn
        async with s.factory.begin() as db:
            page = await window(
                db,
                s.ctx.principal.account_ref,
                ChatWindow(id=s.chat),
                session=s.ctx.principal.auth_session_ref,
            )
            latest = page.turns[-1]
            assert latest.id == head
            assert outcome.timeline_changed == changed, latest.answer
            assert not any(t.instance_decision for t in page.turns[:-1])
            query = ChatOutcomeQuery(id=s.chat, request=msg.request)
            account = s.ctx.principal.account_ref
            result = await read_outcome(db, account, query, person=s.ctx.self_person_ref)
            assert result.turn == head
            if changed or latest.instance_decision:
                (part,) = result.parts
                assert isinstance(part, MovePart)
                assert part.clause == head
                assert part.result == ("committed" if changed else "awaiting_confirmation")
                assert part.evidence_ref is None
                assert result.sync == (["timeline", "plan"] if changed else [])
                if changed:
                    other = await read_outcome(db, account, query, person=uuid4())
                    (unproved,) = other.parts
                    assert isinstance(unproved, MovePart)
                    assert unproved.result == "uncertain"
                    assert await receipt.unread(db, s.ctx, 3600) == 0
            else:
                assert not result.parts
            return latest.answer or "", latest.instance_decision

    command = f"Sposta solo Inglese del {DAY} alle 11:30"
    simulated, buttons = await send(command + ". Solo anteprima.")
    assert "Simulazione" in simulated
    assert not buttons
    text, buttons = await send(command)
    assert buttons, text
    assert "10:00\u201311:10 → 11:30\u201312:40" in text
    assert "scartata" in (await send("No"))[0]
    text, buttons = await send(command + suffix)
    assert buttons, text
    notify = any(word in suffix for word in ("notifica", "pannello", "alert"))
    assert ("Notifiche" in text) == notify
    result, buttons = await send("Confermo", changed=True)
    assert result.startswith("Fatto")
    assert not buttons
    assert len(await receipt.recover(s.factory, s.ctx, 3600)) == int(notify)
    async with s.factory.begin() as db:
        assert await receipt.unread(db, s.ctx, 3600) == int(notify)


async def test_post_commit_notice_targets_only_the_requested_turn_without_browser(
    scene: Scenario,
) -> None:
    s = scene
    await seed(s)
    _, basis = await offer(s)
    committed = await accept(s, basis)
    assert committed.notice == "PENDING"
    await receipt.publish_requested(s.factory, s.ctx, 3600, uuid4())
    async with s.factory.begin() as db:
        assert await receipt.unread(db, s.ctx, 3600) == 0
    await asyncio.gather(
        receipt.publish_requested(s.factory, s.ctx, 3600, basis.turn),
        receipt.publish_requested(s.factory, s.ctx, 3600, basis.turn),
    )
    async with s.factory.begin() as db:
        assert await receipt.unread(db, s.ctx, 3600) == 1
        (card,) = await receipt.cards(db, s.ctx, 3600)
        assert not card.opened
    assert not await receipt.recover(s.factory, s.ctx, 3600)


@pytest.mark.parametrize("withdraw", [False, True])
async def test_upgrade_preserves_move_and_recovers_only_the_authorized_follow_up(
    provisioned_database: Any,
    alembic_config: Config,
    monkeypatch: pytest.MonkeyPatch,
    withdraw: bool,
) -> None:
    await asyncio.to_thread(command.upgrade, alembic_config, "20261223_217")
    async with owner_scene(provisioned_database, monkeypatch) as s:
        await seed(s)
        plan, basis = await offer(s)
        committed = await accept(s, basis)
        assert committed.notice == "PENDING"
        async with s.factory.begin() as db:
            await change(
                db,
                s.ctx.principal.account_ref,
                ChatChange(id=s.chat, action="delete", revision=basis.revision, turn=s.origin.turn),
            )
            if withdraw:
                stopped = await receipt.settle(db, s.ctx, 3600, committed.operation, withdraw=True)
                assert stopped.notice == "WITHDRAWN"
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
        a, b = await asyncio.gather(
            receipt.recover(s.factory, s.ctx, 3600), receipt.recover(s.factory, s.ctx, 3600)
        )
        assert len(a + b) == int(not withdraw)
        assert not await receipt.recover(s.factory, s.ctx, 3600)
        async with s.factory.begin() as db:
            result = await receipt.settle(db, s.ctx, 3600, committed.operation)
            assert result.notice == ("WITHDRAWN" if withdraw else "PUBLISHED")
            assert result.result == committed.result
            assert len(await receipt.cards(db, s.ctx, 3600)) == int(not withdraw)
            retired = await db.get(ChatTurnRow, s.origin.turn)
            assert retired
            assert (retired.status, retired.question, retired.answer, retired.timeline_action) == (
                "deleted",
                "",
                None,
                None,
            )
        with s.admin() as conn:
            assert conn.execute(
                "SELECT count(*) FROM dante.schedule_revision_operation WHERE schedule_ref=%s",
                (plan.source.schedule,),
            ).fetchone() == (1,)
            assert conn.execute(
                "SELECT (SELECT count(*) FROM dante.chat_attempt),(SELECT count(*) FROM dante.private_watch),(SELECT count(*) FROM dante.attention_entry)"
            ).fetchone() == (0, 0, 0)
