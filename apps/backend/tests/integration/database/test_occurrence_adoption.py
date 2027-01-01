"""One reviewed occurrence. Use real Temporal, owner access, guards and receipts."""

import asyncio
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID, uuid4, uuid7
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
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
from dante.modules.chat.history import change, recovered_outcome, window
from dante.modules.chat.history import outcome as read_outcome
from dante.modules.chat.origin import CommandBasis, Operation, resolve
from dante.modules.chat.service import admit
from dante.modules.temporal.authoring import TemporalAuthoringApplication
from dante.modules.temporal.availability import personal_day
from dante.modules.temporal.personal_plan import ProtectedPlanError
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


async def seed(s: Scenario) -> UUID:
    from tests.integration.database.watch_support import materialize_routine

    return await materialize_routine(s, DAY, "Inglese", ZONE)


async def test_conditional_week_uses_only_the_free_dimension_of_the_native_series(
    scene: Scenario,
) -> None:
    from dante.modules.chat.change_basis import Run
    from dante.modules.intelligence.application.week_intent import parse

    s = scene
    ref = await seed(s)
    now = datetime.now(UTC)
    request = parse(
        f"Organizza dal {DAY} per 3 giorni dalle 10 alle 16: Inglese 40 minuti, sposta solo Inglese del {DAY} solo se necessario",
        now.date(),
    )

    async def proposal() -> week.Snapshot:
        async with s.factory.begin() as db, db.begin_nested():
            return await week.snapshot(await Run.bind(db, s.ctx, now, True), request)

    before = await proposal()
    with s.admin() as conn:
        conn.execute(
            """INSERT INTO dante.activity_preference(
            account_ref,self_person_ref,routine_ref,field_ref,weekly,minutes,period,zone_id,since_at,confirmed_at,revision,dimension,disposition,generation,origin)
            SELECT account_ref,self_person_ref,%s,%s,false,35,NULL,'Europe/Rome',%s,%s,%s,'minutes','SET',memory_generation,'SETTINGS'
            FROM dante.account_application_context WHERE account_ref=%s""",
            (ref, uuid7(), now, now, uuid7(), s.ctx.principal.account_ref),
        )
    duration_only = await proposal()
    # Writes advance the availability root even when the feasible plan is unchanged.
    assert duration_only.week == before.week
    assert duration_only.instance == before.instance
    with s.admin() as conn:
        conn.execute(
            """INSERT INTO dante.activity_preference(
            account_ref,self_person_ref,routine_ref,field_ref,weekly,minutes,period,zone_id,since_at,confirmed_at,revision,dimension,disposition,generation,origin)
            SELECT account_ref,self_person_ref,%s,%s,false,NULL,'afternoon','Europe/Rome',%s,%s,%s,'period','SET',memory_generation,'SETTINGS'
            FROM dante.account_application_context WHERE account_ref=%s""",
            (ref, uuid7(), now, now, uuid7(), s.ctx.principal.account_ref),
        )
    after = await proposal()
    assert after != before
    task, move_job = after.week.jobs
    assert not task.preferred_starts
    assert task.minutes == 40
    assert move_job.preferred_starts[0] == (720, 1080)
    assert move_job.minutes == 70
    assert before.instance == after.instance
    explicit, _ = await offer(s)
    assert explicit.start == TARGET
    assert explicit.end - explicit.start == timedelta(minutes=70)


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
            for scope in ("this_and_following", "all"):
                widened = await a.post(
                    "chat/send", json={**q.model_dump(mode="json"), "scope": scope}
                )
                assert widened.status_code == 422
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
        with scene.admin() as conn:
            assert conn.execute(
                "SELECT count(*) FROM dante.schedule_revision_operation"
            ).fetchone() == (0,)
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


@pytest.mark.parametrize(
    ("winner", "delayed", "same_key"),
    [
        ("Confermo", "Confermo", True),
        ("Confermo", "No", True),
        ("No", "Confermo", True),
        ("No", "No", True),
        ("No", "No", False),
        ("No", "Confermo", False),
        ("Confermo", "No", False),
        ("Confermo", "Confermo", False),
    ],
)
async def test_decision_race_replays_only_the_exact_request(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, winner: str, delayed: str, same_key: bool
) -> None:
    from tests.integration.database.chat_delivery_support import clients

    from dante.modules.chat import protected_intake

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    await seed(scene)
    async with clients(scene) as (client, _):
        preview = ChatSend(
            id=uuid7(), request=uuid7(), question=f"Sposta solo Inglese del {DAY} alle 11:30"
        )
        response = await client.post("chat/send", json=preview.model_dump(mode="json"))
        assert response.status_code == 200
        head = UUID(response.json()["turn"])
        decision = ChatSend(id=preview.id, request=uuid7(), head=head, parent=head, question=winner)
        first = decision.model_dump(mode="json")
        second = dict(first, question=delayed)
        if not same_key:
            second["request"] = str(uuid7())

        # Pause after the first real PostgreSQL snapshot. The competing send
        # commits before this transaction takes the owner admission lock.
        entered, release = asyncio.Event(), asyncio.Event()
        serialize = protected_intake.serialize

        async def hold_first(db: AsyncSession, account: UUID) -> None:
            if not entered.is_set():
                await db.execute(text("SELECT txid_current_snapshot()"))
                entered.set()
                await release.wait()
            await serialize(db, account)

        with monkeypatch.context() as gates:
            gates.setattr(protected_intake, "serialize", hold_first)
            async with asyncio.timeout(15), asyncio.TaskGroup() as group:
                pending = group.create_task(client.post("chat/send", json=second))
                await entered.wait()
                committed = await client.post("chat/send", json=first)
                release.set()
        assert committed.status_code == 200
        moved = winner == "Confermo"
        assert committed.json()["timeline_changed"] is moved
        exact = same_key and winner == delayed
        for result in (pending.result(), await client.post("chat/send", json=second)):
            assert result.status_code == (200 if exact else 409)
            if exact:
                assert result.json() == committed.json()
        stopped = await client.post(
            "chat/change",
            json={"id": str(preview.id), "action": "stop", "turn": committed.json()["turn"]},
        )
        assert stopped.status_code == 200
        assert stopped.json()["state"] == "completed"
        again = await client.post("chat/send", json=first)
        assert again.json() == committed.json()
        with scene.admin() as conn:
            assert conn.execute(
                """SELECT count(*) FROM dante.chat_turn WHERE parent_ref=%s""", (head,)
            ).fetchone() == (1,)
            assert conn.execute(
                "SELECT count(*) FROM dante.schedule_revision_operation"
            ).fetchone() == (int(moved),)
            assert conn.execute("SELECT notice_state FROM dante.plan_move_receipt").fetchall() == (
                [("NONE",)] if moved else []
            )


async def _event(s: Scenario, left: int, right: int) -> None:
    await TemporalAuthoringApplication(s.factory).create_event(
        self_person_ref=s.ctx.self_person_ref,
        operation_id=f"busy:{left}:{right}",
        title="Prova tecnica",
        placement=NamedZoneLocalIntervalPlacement(
            TARGET + timedelta(minutes=left), TARGET + timedelta(minutes=right), ZONE
        ),
    )


@pytest.mark.parametrize(
    ("left", "right", "allowed"),
    [
        (-15, 0, True),
        (-15, 1, False),
        (70, 85, True),
        (69, 85, False),
        (0, 70, False),
        (12, 34, False),
    ],
)
async def test_reviewed_interval_edges(
    scene: Scenario, left: int, right: int, allowed: bool
) -> None:
    from dante.modules.temporal.availability import Question, Status, assess

    await seed(scene)
    await _event(scene, left, right)
    question = Question.civil(TARGET, TARGET + timedelta(minutes=70), ZONE, 70)
    async with scene.factory.begin() as db:
        evidence = await assess(
            db, scene.ctx, question, until=datetime.now(UTC) + timedelta(minutes=5)
        )
        assert evidence.status == (Status.WINDOW if allowed else Status.NO_WINDOW)
        assert evidence.first == (question.span if allowed else None)
        before = await personal_day(db, scene.ctx, DAY)
        assert before
    if allowed:
        plan, basis = await offer(scene, notify=False)
        outcome = await accept(scene, basis)
        assert outcome == await accept(scene, basis)
        async with scene.factory.begin() as db:
            after = await personal_day(db, scene.ctx, DAY)
            assert after
            (moved,) = [x for x in after.occupied if x.schedule == plan.source.schedule]
            assert moved.interval == question.span
            assert moved.state == outcome.result
            assert [x for x in after.occupied if not x.occurrence] == [
                x for x in before.occupied if not x.occurrence
            ]
    else:
        with pytest.raises(ProtectedPlanError):
            await offer(scene)
        async with scene.factory.begin() as db:
            assert before == await personal_day(db, scene.ctx, DAY)
    with scene.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (int(allowed),)
        assert conn.execute("SELECT count(*) FROM dante.plan_move_receipt").fetchone() == (
            int(allowed),
        )


@pytest.mark.parametrize("event_first", [True, False])
async def test_last_window_is_guarded_in_both_commit_orders(
    scene: Scenario, event_first: bool
) -> None:
    from dante.modules.temporal.availability import Question, Status, assess, verify

    s = scene
    await seed(s)
    plan, basis = await offer(s, notify=False)
    request = Question.civil(TARGET, plan.end, ZONE, 70)
    until = datetime.now(UTC) + timedelta(minutes=10)
    async with s.factory.begin() as db:
        initial = await assess(db, s.ctx, request, until=until)
        assert initial.status == Status.WINDOW
        assert initial.first == request.span
        following = await personal_day(db, s.ctx, NEXT)
        assert following

    async def decide(db: AsyncSession) -> receipt.Evidence:
        parent = await db.get(ChatTurnRow, s.origin.turn)
        assert parent
        return await confirm_instance(db, s.ctx, confirmation(s), parent, basis, 3600)

    async def occupy(db: AsyncSession) -> None:
        joined = async_sessionmaker(await db.connection(), join_transaction_mode="create_savepoint")
        await _event(replace(s, factory=joined), 65, 75)

    async with s.factory.begin() as holder, s.factory.begin() as waiter:
        pid = await waiter.scalar(text("SELECT pg_backend_pid()"))
        if event_first:
            await occupy(holder)
            assert not await verify(holder, s.ctx, initial, until=until)
            after_insert = await assess(holder, s.ctx, request, until=until)
            assert after_insert.status == Status.NO_WINDOW
            assert after_insert.first is None
            assert after_insert.basis
            assert initial.basis
            assert after_insert.basis.roots != initial.basis.roots
            current = await personal_day(holder, s.ctx, DAY)
            assert current
            assert [(x.schedule, x.state) for x in current.occupied if x.occurrence] == [
                (plan.source.schedule, plan.source.state)
            ]
        else:
            committed = await decide(holder)

        async def second() -> None:
            if event_first:
                with pytest.raises(ProtectedPlanError):
                    await decide(waiter)
            else:
                await occupy(waiter)

        async with asyncio.timeout(10), asyncio.TaskGroup() as group:
            task = group.create_task(second())
            while not await holder.scalar(
                text("SELECT pg_backend_pid()=ANY(pg_blocking_pids(:pid))"), {"pid": pid}
            ):
                assert not task.done()
                await asyncio.sleep(0.01)
            await holder.commit()
    async with s.factory.begin() as db:
        after = await personal_day(db, s.ctx, DAY)
        other = await personal_day(db, s.ctx, NEXT)
        assert after
        assert other
        assert other.occupied == following.occupied
        assert len(after.occupied) == 2
        (instance,) = [x for x in after.occupied if x.occurrence]
        assert instance.schedule == plan.source.schedule
        assert instance.state == (plan.source.state if event_first else committed.result)
        assert (instance.interval == request.span) is not event_first
        assert not await verify(db, s.ctx, initial, until=until)
        assert len((await db.scalars(select(PlanMoveReceiptRow))).all()) == int(not event_first)
    if not event_first:
        assert await accept(s, basis) == committed
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (int(not event_first),)


async def test_declined_offer_rejects_cached_authorization(scene: Scenario) -> None:
    await seed(scene)
    plan, basis = await offer(scene)
    async with scene.factory.begin() as db:
        declined, job = await admit(
            db, scene.ctx.principal, confirmation(scene, "No"), 3600, identity=scene.ctx
        )
        assert not job
        assert declined.turn
        assert not declined.timeline_changed
        row = await db.get(ChatTurnRow, declined.turn)
        assert row
        assert row.answer
        assert "scartata" in row.answer
    with pytest.raises(ProtectedPlanError):
        await accept(scene, basis)
    async with scene.factory.begin() as db:
        current = await personal_day(db, scene.ctx, DAY)
        assert current
        (instance,) = current.occupied
        assert instance.state == plan.source.state
        assert not await db.scalar(select(PlanMoveReceiptRow))
        assert not await receipt.unread(db, scene.ctx, 3600)


async def test_same_question_after_intervening_move_uses_current_state(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.integration.database.chat_delivery_support import clients

    from dante.modules.chat.service import replay_committed

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    await seed(scene)
    async with clients(scene) as (client, other_device):
        chat = uuid7()
        command = f"Sposta solo Inglese del {DAY} alle 11:30"

        async def send(question: str, parent: UUID | None) -> tuple[ChatSend, UUID, bool]:
            q = ChatSend(id=chat, request=uuid7(), head=parent, parent=parent, question=question)
            res = await client.post("chat/send", json=q.model_dump(mode="json"))
            assert res.status_code == 200
            return q, UUID(res.json()["turn"]), res.json()["timeline_changed"]

        original, first, changed = await send(command, None)
        for correction in (command.replace("11:30", "11:45"), command + ". Mandami una notifica"):
            altered = original.model_copy(update={"question": correction})
            conflict = await client.post("chat/send", json=altered.model_dump(mode="json"))
            assert conflict.status_code == 409
        assert not changed
        foreign_view = await other_device.post("chat/window", json={"id": str(chat)})
        assert foreign_view.status_code == 200
        assert not foreign_view.json()["turns"][-1]["instance_decision"]
        refused = ChatSend(id=chat, request=uuid7(), head=first, parent=first, question="Confermo")
        assert (
            await other_device.post("chat/send", json=refused.model_dump(mode="json"))
        ).status_code == 409
        approval, applied, changed = await send("Confermo", first)
        assert changed
        _, second, changed = await send(f"Sposta solo Inglese del {DAY} alle 14:25", applied)
        assert not changed
        _, latest, changed = await send("Confermo", second)
        assert changed
        for request, turn in ((original, first), (approval, applied)):
            result = await client.post("chat/send", json=request.model_dump(mode="json"))
            assert result.status_code == 200
            assert result.json()["turn"] == str(turn)
        # A previous-generation client requires the original closed projection.
        original_key = {"id": str(chat), "request": str(approval.request)}
        old = await client.post("chat/outcome", json=original_key)
        assert old.status_code == 200
        (historic,) = old.json()["parts"]
        assert historic["result"] == "committed"
        assert "current" not in historic
        reread = await client.post("chat/outcome", json={**original_key, "include_current": True})
        assert reread.status_code == 200
        (part,) = reread.json()["parts"]
        current = part.pop("current")
        assert part == historic
        assert current is not None
        assert current["zone"] == scene.ctx.effective_zone_id
        zone = ZoneInfo(current["zone"])
        assert (
            datetime.fromisoformat(current["start"]).astimezone(zone).strftime("%H:%M") == "14:25"
        )
        assert datetime.fromisoformat(current["end"]) > datetime.fromisoformat(current["start"])
        _, again, changed = await send(command, latest)
        assert not changed
        assert again != first
        page = await client.post("chat/window", json={"id": str(chat)})
        shown = page.json()["turns"][-1]
        assert shown["instance_decision"]
        assert "14:25" in shown["answer"]
        assert "11:30" in shown["answer"]
        assert "10:00" not in shown["answer"]
        async with scene.factory.begin() as db:
            day = await personal_day(db, scene.ctx, DAY)
            assert day
            (actual,) = day.occupied
            rows = (await db.scalars(select(PlanMoveReceiptRow))).all()
            assert len(rows) == 2
            by_proposal = {r.proposal_ref: r for r in rows}
            assert by_proposal[first].result_state == by_proposal[second].prior_state
            assert by_proposal[second].result_state == actual.state
            assert (await replay_committed(db, scene.ctx, approval, 3600)).turn == applied
            for key, value in (
                ("question", "No"),
                ("language", "en"),
                ("view_zone_id", "UTC"),
                ("presentation_ref", uuid7()),
                ("head", latest),
                ("parent", latest),
                ("source", first),
                ("quote", second),
                ("excerpt", "Confermo"),
                ("request", uuid7()),
                ("id", uuid7()),
            ):
                with pytest.raises(ProblemError, match="conflict"):
                    await replay_committed(
                        db, scene.ctx, approval.model_copy(update={key: value}), 3600
                    )
        async with owner_scene(scene.db, monkeypatch) as stranger:
            async with stranger.factory.begin() as db:
                with pytest.raises(ProblemError, match="conflict"):
                    await replay_committed(db, stranger.ctx, approval, 3600)
            async with clients(stranger) as (other, _):
                for route, body in (
                    ("send", approval.model_dump(mode="json")),
                    ("outcome", {"id": str(chat), "request": str(approval.request)}),
                ):
                    copied = await other.post("chat/" + route, json=body)
                    absent = await other.post("chat/" + route, json=dict(body, id=str(uuid7())))
                    assert copied.status_code == absent.status_code == 404
                    assert copied.json()["code"] == absent.json()["code"]
                    assert str(applied) not in copied.text
        with scene.admin() as conn:
            conn.execute(
                "UPDATE dante.auth_session SET revoked_at=clock_timestamp(),revocation_reason_code='logout' WHERE auth_session_ref=%s",
                (scene.ctx.principal.auth_session_ref,),
            )
        async with scene.factory.begin() as db:
            with pytest.raises(ProblemError, match="session"):
                await replay_committed(db, scene.ctx, approval, 3600)


async def test_deleted_chat_cannot_reopen_move_but_requested_notice_survives(
    scene: Scenario,
) -> None:
    from dante.modules.chat.service import replay_committed

    s = scene
    await seed(s)
    proposal = confirmation(s, f"Sposta solo Inglese del {DAY} alle 11:30. Mandami una notifica")
    async with s.factory.begin() as db:
        preview, job = await admit(
            db, s.ctx.principal, proposal, 3600, identity=s.ctx, notices_available=True
        )
        assert not job
        assert preview.turn
    decision = ChatSend(
        id=s.chat, parent=preview.turn, head=preview.turn, request=uuid7(), question="Confermo"
    )
    async with s.factory.begin() as db:
        result, job = await admit(
            db, s.ctx.principal, decision, 3600, identity=s.ctx, notices_available=True
        )
        assert not job
        assert result.timeline_changed
        assert result.turn
    async with s.factory.begin() as db:
        chat = await db.scalar(
            select(ChatConversationRow).where(ChatConversationRow.client_ref == s.chat)
        )
        assert chat
        move_row = await db.scalar(select(PlanMoveReceiptRow))
        assert move_row
        assert move_row.notice_state == "PENDING"
        placement = move_row.result_state
        await change(
            db,
            s.ctx.principal.account_ref,
            ChatChange(id=s.chat, action="delete", revision=chat.revision, turn=result.turn),
        )
    for msg in (proposal, decision):
        async with s.factory.begin() as db:
            with pytest.raises(ProblemError, match="missing"):
                await admit(db, s.ctx.principal, msg, 3600, identity=s.ctx, notices_available=True)
        async with s.factory.begin() as db:
            with pytest.raises(ProblemError, match="conflict"):
                await replay_committed(db, s.ctx, msg, 3600)
            erased = await db.scalar(
                select(ChatTurnRow).where(ChatTurnRow.request_ref == msg.request)
            )
            assert erased
            assert erased.status == "deleted"
            assert not erased.question
            assert erased.timeline_action is None
    (done,) = await receipt.recover(s.factory, s.ctx, 3600)
    assert done.result == placement
    assert done.notice == "PUBLISHED"
    assert not await receipt.recover(s.factory, s.ctx, 3600)
    async with s.factory.begin() as db:
        current = await personal_day(db, s.ctx, DAY)
        assert current
        (instance,) = current.occupied
        assert instance.state == placement
        (card,) = await receipt.cards(db, s.ctx, 3600)
        assert await receipt.unread(db, s.ctx, 3600) == 1
        await receipt.cards(db, s.ctx, 3600, open_ref=card.ref)
        assert await receipt.unread(db, s.ctx, 3600) == 0
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (1,)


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


@pytest.mark.parametrize(
    "case",
    [
        "commit",
        "explicit",
        "alternative",
        "during",
        "correction",
        "timezone",
        "zone_lock",
        "session",
        "rollback",
    ],
)
async def test_conditional_week_protects_the_whole_occurrence_and_other_days(
    scene: Scenario, case: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.integration.database.chat_delivery_support import display_plan

    s = scene
    surface = uuid7()
    await seed(s)
    recorded = None
    if case == "correction":
        previous = await TemporalAuthoringApplication(s.factory).create_activity(
            self_person_ref=s.ctx.self_person_ref,
            operation_id="study:history",
            title="Laboratorio",
            session_capture_mode="record_and_live",
        )
        end = datetime.now(UTC).replace(microsecond=0) - timedelta(days=1)
        recorded = await SessionApplication(s.factory).record_manual(
            self_person_ref=s.ctx.self_person_ref,
            operation_id="study:past",
            activity_ref=previous.item.subject_native_ref,
            started_at=end - timedelta(minutes=40),
            ended_at=end,
        )
    third = NEXT + timedelta(days=1)
    start = datetime.combine(third, time(10))
    meeting = await TemporalAuthoringApplication(s.factory).create_event(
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
            result, job = await admit(
                db, s.ctx.principal, msg, 3600, identity=s.ctx, surface=surface
            )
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
    with monkeypatch.context() as producer:
        if case == "explicit":
            original_preview = move.preview

            async def explicit_preview(*args: Any, **kwargs: Any) -> move.Offer:
                return (await original_preview(*args, **kwargs)).for_reader(2)

            producer.setattr(move, "preview", explicit_preview)
        offered = await send(proposal)
    display = await display_plan(s.factory, s.ctx, s.chat, surface)
    assert offered.timeline_action
    assert offered.answer
    assert "11:30-12:40" in offered.answer
    ticket = week.Proposal.model_validate_json(offered.timeline_action)
    plan = ticket.choices[0].instance
    assert plan
    assert (plan.scope == "single") == (case == "explicit")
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
        presentation_ref=display.event_ref,
    )
    if case == "timezone":
        with s.admin() as conn:
            updated = conn.execute(
                """UPDATE dante.account_application_context
                  SET timezone_mode='fixed',fixed_zone_id='Europe/London',
                      preferences_revision=preferences_revision+1
                  WHERE account_ref=%s RETURNING fixed_zone_id""",
                (account,),
            ).fetchone()
            assert updated == ("Europe/London",)
        s.ctx = replace(s.ctx, effective_zone_id="Europe/London")
    concurrent = case in {"during", "correction", "zone_lock"}
    if concurrent:
        from dante.modules.temporal.availability_guard import read_root

        async with s.factory.begin() as db:
            before_check = await read_root(db, actor)
        from dante.modules.temporal import week_solver
        from dante.modules.temporal.schedule import TemporalScheduleApplication

        # The worker is deliberately stopped after acquiring the old input.
        # The owner context is locked, but the availability root must stay
        # writable by Temporal for the entire CPU-bound search.
        loop = asyncio.get_running_loop()
        check = week_solver.necessity
        proved: list[str] = []

        async def revise() -> None:
            if case == "zone_lock":
                from psycopg.errors import LockNotAvailable

                with pytest.raises(LockNotAvailable), s.admin() as conn:
                    conn.execute(
                        "SELECT fixed_zone_id FROM dante.account_application_context WHERE account_ref=%s FOR UPDATE NOWAIT",
                        (account,),
                    )
                return
            if case == "correction":
                assert recorded
                assert recorded.ended_at
                corrected = await SessionApplication(s.factory).write_editor(
                    self_person_ref=actor,
                    operation_id="study:correct",
                    activity_ref=recorded.subject_native_ref,
                    planned_schedule_ref=None,
                    session_ref=recorded.session_ref,
                    expected_material_state_ref=recorded.timing_material_state_ref,
                    started_at=recorded.started_at,
                    ended_at=recorded.ended_at - timedelta(minutes=10),
                    pause_ranges=(),
                )
                assert corrected.session_ref == recorded.session_ref
                assert corrected.timing_material_state_ref != recorded.timing_material_state_ref
                assert corrected.ended_at == recorded.started_at + timedelta(minutes=30)
                return
            assert meeting.schedule
            await TemporalScheduleApplication(s.factory).unschedule(
                self_person_ref=actor,
                operation_id="plan:concurrent-release",
                schedule_ref=meeting.schedule.schedule_ref,
                expected_material_state_ref=meeting.schedule.material_state_ref,
            )

        def during(*args: Any, **kwargs: Any) -> str:
            asyncio.run_coroutine_threadsafe(revise(), loop).result(timeout=10)
            status = check(*args, **kwargs)
            proved.append(status)
            return status

        monkeypatch.setattr(week_solver, "necessity", during)
    committed = case in {"commit", "explicit", "zone_lock"}
    result = await send(choice, changed=committed)
    if concurrent:
        assert proved == ["necessary"], result.answer
        async with s.factory.begin() as db:
            after_check = await read_root(db, actor)
        if case in {"correction", "during"}:
            assert after_check != before_check
            assert not result.timeline_action
    async with s.factory.begin() as db:
        current = await personal_day(db, s.ctx, DAY)
        other_day = await personal_day(db, s.ctx, NEXT)
        assert current
        assert other_day
        assert other_day.occupied == following.occupied
        row = await db.scalar(select(PlanMoveReceiptRow))
        if committed:
            assert row
            assert row.notice_state == "NONE"
            assert row.proposal_ref == offered.turn_ref
            assert result.timeline_action
            applied = move.Applied.model_validate_json(result.timeline_action)
            assert applied.creations
            assert applied.creations.applied_turn == result.turn_ref
            assert len(applied.creations.effects) == len(applied.creations.steps) == 1
            assert applied.creations.steps[0].change.kind == "create"
            assert changes.complete_effects(applied.creations, result.turn_ref)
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
    if case in {"alternative", "during"}:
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
        # Bind the actual no-move witness to a fresh, acknowledged menu.
        # A stale preview cannot authorize the new third-day creation.
        fresh = await display_plan(s.factory, s.ctx, s.chat, surface)
        approved = await send(
            choice.model_copy(
                update={
                    "request": uuid7(),
                    "head": new.turn_ref,
                    "parent": new.turn_ref,
                    "presentation_ref": fresh.event_ref,
                }
            ),
            changed=True,
        )
        assert approved.timeline_action
        from dante.modules.chat.change_basis import Bundle

        result_bundle = Bundle.model_validate_json(approved.timeline_action)
        assert changes.complete_effects(result_bundle, approved.turn_ref)
        (creation,) = result_bundle.steps
        assert creation.change.kind == "create"
        assert creation.change.day == third
        assert creation.change.minutes == 90
        async with s.factory.begin() as db:
            for day, prior_day in ((DAY, initial), (NEXT, following)):
                preserved = await personal_day(db, s.ctx, day)
                assert preserved
                assert preserved.occupied == prior_day.occupied
            added = await personal_day(db, s.ctx, third)
            assert added
            (block,) = added.occupied
            assert block.interval.end - block.interval.start == timedelta(minutes=90)
            assert not await db.scalar(select(PlanMoveReceiptRow))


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

    async def send(
        question: str, *, changed: bool = False, zone: str | None = None
    ) -> tuple[str, bool]:
        nonlocal head
        msg = ChatSend(
            id=s.chat, parent=head, head=head, request=uuid4(), question=question, view_zone_id=zone
        )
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
                    other = await read_outcome(
                        db,
                        account,
                        query.model_copy(update={"include_current": True}),
                        person=uuid4(),
                    )
                    (unproved,) = other.parts
                    assert isinstance(unproved, MovePart)
                    assert unproved.result == "uncertain"
                    assert unproved.current is None
                    assert await receipt.unread(db, s.ctx, 3600) == 0
            else:
                assert not result.parts
            return latest.answer or "", latest.instance_decision

    command = f"Sposta solo Inglese del {DAY} alle 11:30"
    simulated, approval_available = await send(command + ". Solo anteprima.")
    assert "Simulazione" in simulated
    assert not approval_available
    text, buttons = await send(command)
    assert buttons, text
    assert "10:00\u201311:10 → 11:30\u201312:40" in text
    assert "scartata" in (await send("No"))[0]
    assert (await send(command + suffix))[1]
    converted, buttons = await send("Confermo", zone="Europe/London")
    assert not buttons
    assert "11:30" in converted
    assert "Europe/Rome" in converted
    assert "10:30" in converted
    assert "Europe/London" in converted
    assert "Quale orario vuoi usare?" in converted
    assert "Nessuna proposta" in (await send("Confermo"))[0]
    async with s.factory.begin() as db:
        assert await receipt.unread(db, s.ctx, 3600) == 0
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


async def _historical_commit(s: Scenario) -> tuple[move.Offer, CommandBasis, receipt.Evidence]:
    """Seed a real native commit under the original schema, before today's planner exists."""
    from hashlib import sha256

    from sqlalchemy.orm import load_only

    from dante.modules.temporal import personal_plan
    from dante.modules.temporal.activity_window import window as activity_window
    from dante.modules.temporal.application import TimelineNamedZoneLocalActivityItem
    from dante.modules.temporal.recurrence import RecurrenceApplication

    routine = await seed(s)
    rule = await RecurrenceApplication(s.factory).get(
        owner="routine", self_person_ref=s.ctx.self_person_ref, owner_ref=routine
    )
    assert rule
    async with s.factory.begin() as db:
        (item,) = await activity_window(db, s.ctx, DAY)
        assert isinstance(item, TimelineNamedZoneLocalActivityItem)
        source = await personal_plan.inspect_materialized_source(
            db, s.ctx, item.activity_ref, item.title
        )
        parent = await db.get(
            ChatTurnRow,
            s.origin.turn,
            options=[
                load_only(
                    ChatTurnRow.chat_ref,
                    ChatTurnRow.status,
                    ChatTurnRow.timeline_action,
                    ChatTurnRow.proposal_revision,
                    ChatTurnRow.proposal_activity_ref,
                    ChatTurnRow.parent_ref,
                    raiseload=True,
                )
            ],
        )
        assert parent
        chat = await db.get(ChatConversationRow, parent.chat_ref)
        assert chat
        plan = move.Offer(
            method="materialized-envelope/v1",
            owner=s.ctx.principal.account_ref,
            actor=s.ctx.self_person_ref,
            session=s.ctx.principal.auth_session_ref,
            zone=ZONE,
            conversation=parent.chat_ref,
            proposal=parent.turn_ref,
            revision=chat.revision,
            title=item.title,
            source=source,
            routine=routine,
            rule=rule.material_state_ref,
            start=TARGET,
            end=TARGET + (source.end - source.start),
            notify=True,
            proof=sha256(source.model_dump_json().encode()).hexdigest(),
        )
        intent = plan.model_dump_json()
        parent.timeline_action = intent
        basis = resolve(
            chat.chat_ref, chat.revision, uuid7(), Operation.ACCEPT, confirmation(s), parent
        )
    async with s.factory.begin() as db:
        result = await personal_plan.move(
            db, s.ctx, source, plan.title, plan.start, plan.end, basis.turn
        )
        saved = await receipt.record(
            db, s.ctx, basis.turn, plan.proposal, intent, source, result, plan.notify
        )
    async with s.factory.begin() as db:
        assert await receipt.lookup(db, s.ctx, basis.turn, intent) == saved
    return plan, basis, saved


@pytest.mark.parametrize("withdraw", [False, True])
async def test_upgrade_preserves_move_and_recovers_only_the_authorized_follow_up(
    provisioned_database: Any,
    alembic_config: Config,
    monkeypatch: pytest.MonkeyPatch,
    withdraw: bool,
) -> None:
    from tooling.receipt_partition import capture

    await asyncio.to_thread(command.upgrade, alembic_config, "20261223_217")
    async with owner_scene(provisioned_database, monkeypatch, historical_turn=True) as s:
        account = s.ctx.principal.account_ref
        subject = s.ctx.self_person_ref
        empty = await capture(s.factory, account, subject)
        assert empty.count == 0
        with pytest.raises(ValueError, match="unbound"):
            await capture(s.factory, account, uuid7())
        plan, basis, committed = await _historical_commit(s)
        assert committed.notice == "PENDING"
        pending = await capture(s.factory, account, subject)
        assert pending.count == pending.minimum_reader == 1
        assert pending.partition == empty.partition
        assert pending.manifest != empty.manifest
        assert all(
            str(ref) not in pending.model_dump_json()
            for ref in (account, subject, basis.turn, plan.proposal)
        )
        async with s.factory.begin() as db:
            await change(
                db,
                s.ctx.principal.account_ref,
                ChatChange(id=s.chat, action="delete", revision=basis.revision, turn=s.origin.turn),
            )
            if withdraw:
                stopped = await receipt.settle(db, s.ctx, 3600, committed.operation, withdraw=True)
                assert stopped.notice == "WITHDRAWN"
        before = await capture(s.factory, account, subject)
        assert before.count == pending.count
        assert (before == pending) is not withdraw
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
        assert await capture(s.factory, account, subject) == before
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
        assert await capture(s.factory, account, subject) == before
        a, b = await asyncio.gather(
            receipt.recover(s.factory, s.ctx, 3600), receipt.recover(s.factory, s.ctx, 3600)
        )
        assert len(a + b) == int(not withdraw)
        assert not await receipt.recover(s.factory, s.ctx, 3600)
        delivered = await capture(s.factory, account, subject)
        assert delivered.count == before.count
        assert (delivered == before) is withdraw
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


@pytest.mark.parametrize(("committed", "lagged"), [(True, False), (False, False), (True, True)])
@pytest.mark.parametrize("notify", [True, False])
async def test_http_move_recovers_only_a_committed_decision_after_connection_loss(
    scene: Scenario, committed: bool, lagged: bool, notify: bool
) -> None:
    from types import SimpleNamespace

    import httpx2
    from fastapi import FastAPI
    from sqlalchemy.ext.asyncio import AsyncEngine
    from tests.integration.commit_support import lost_commit

    from dante.context.dependencies import require_mutating_dante_context
    from dante.modules.chat import api
    from dante.platform.config.settings import Environment
    from dante.platform.http.problem import install_problem_handlers

    s = scene
    await seed(s)
    async with s.factory() as session:
        engine = session.bind
        assert isinstance(engine, AsyncEngine)
    app = FastAPI()
    install_problem_handlers(app)
    app.include_router(api.router)
    app.dependency_overrides[require_mutating_dante_context] = lambda: s.ctx
    app.state.settings = SimpleNamespace(env=Environment.LOCAL)
    app.state.database_runtime = SimpleNamespace(session_factory=s.factory)
    app.state.auth_runtime = SimpleNamespace(service=SimpleNamespace(session_idle_seconds=3600))
    # Enable private move receipts without admitting any autonomous monitors.
    app.state.watch_authority = SimpleNamespace(current=lambda owner, epoch: None)
    transport = httpx2.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx2.AsyncClient(transport=transport, base_url="https://dante.test/api/v1/") as c:
        msg = f"Sposta solo Inglese del {DAY} alle 11:30"
        if notify:
            msg += ", mandami una notifica"
        query = {"id": str(uuid7()), "request": str(uuid7()), "question": msg}
        preview = await c.post("chat/send", json=query)
        assert preview.status_code == 200
        head = preview.json()["turn"]
        decision = dict(query, request=str(uuid7()), question="Confermo", parent=head, head=head)
        with s.admin() as observer:
            snapshot = None
            if lagged:
                observer.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                exported = observer.execute("SELECT pg_export_snapshot()").fetchone()
                assert exported
                snapshot = exported[0]
            with lost_commit(
                engine,
                "INSERT INTO dante.plan_move_receipt",
                committed=committed,
                stale_snapshot=snapshot,
            ):
                response = await c.post("chat/send", json=decision)
            if lagged:
                assert observer.execute(
                    "SELECT count(*) FROM dante.plan_move_receipt"
                ).fetchone() == (0,)
        if committed and not lagged:
            assert response.status_code == 200
            assert response.json()["timeline_changed"]
        else:
            assert response.status_code >= 500
        with s.admin() as conn:
            assert conn.execute(
                "SELECT count(*) FROM dante.schedule_revision_operation"
            ).fetchone() == (int(committed),)
            assert conn.execute("SELECT count(*) FROM dante.plan_move_receipt").fetchone() == (
                int(committed),
            )
        async with s.factory.begin() as db:
            assert await receipt.unread(db, s.ctx, 3600) == int(committed and notify and not lagged)

        # Only an explicit resend by the caller may consume a still untouched offer.
        again = await c.post("chat/send", json=decision)
        assert again.status_code == 200
        assert again.json()["timeline_changed"]
        if committed and not lagged:
            assert again.json() == response.json()
        changed = await c.post("chat/send", json=dict(decision, question="No"))
        assert changed.status_code == 409
        replay = await c.post("chat/send", json=decision)
        assert replay.json() == again.json()
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (1,)
        assert conn.execute(
            "SELECT operation_id,notice_state FROM dante.plan_move_receipt"
        ).fetchall() == [("chat:" + again.json()["turn"], "PUBLISHED" if notify else "NONE")]
    async with s.factory.begin() as db:
        assert await receipt.unread(db, s.ctx, 3600) == int(notify)


@pytest.mark.parametrize("language", ["it", "en"])
async def test_indivisible_request_cannot_become_a_deferred_home_notice(
    scene: Scenario, language: str
) -> None:
    s = scene
    await seed(s)
    if language == "it":
        command = f"Sposta solo Inglese del {DAY} alle 11:30, mandami una notifica"
        condition = " solo se puoi fare entrambe le cose insieme"
    else:
        command = f"Move only Inglese on {DAY} to 11:30, send me a notification"
        condition = " only if you can do both together"

    async def submit(question: str, available: bool) -> bool:
        q = ChatSend(
            id=uuid7(),
            request=uuid7(),
            question=question,
            language="it" if language == "it" else "en",
        )
        async with s.factory.begin() as db:
            result, job = await admit(
                db, s.ctx.principal, q, 3600, identity=s.ctx, notices_available=available
            )
            assert not result.timeline_changed
            assert not job
            assert result.turn
            row = await db.get(ChatTurnRow, result.turn)
            assert row
            return bool(row.timeline_action)

    assert not await submit(command + condition, True)
    assert not await submit(command, False)
    assert await submit(command, True)
    with s.admin() as conn:
        assert conn.execute("SELECT count(*) FROM dante.plan_move_receipt").fetchone() == (0,)
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (0,)


@pytest.mark.parametrize("count", [2, 12])
async def test_indivisible_following_scope_counts_only_and_never_grants_a_subset(
    scene: Scenario, count: int
) -> None:
    from sqlalchemy import event
    from tests.integration.database.watch_support import materialize_routine

    from dante.modules.chat import series_scope
    from dante.modules.chat.timeline_checks import window as timeline
    from dante.modules.temporal.application import TimelineNamedZoneLocalActivityItem

    s = scene
    source = await materialize_routine(s, DAY, "Laboratorio", ZONE, count=count)
    async with s.factory.begin() as db:
        initial = await personal_day(db, s.ctx, DAY)
        assert initial
        anchor = initial.occupied[0].occurrence
        assert anchor
        (later,) = await timeline(db, s.ctx, NEXT)
        assert isinstance(later, TimelineNamedZoneLocalActivityItem)
        assert await series_scope.blocked(db, s.ctx, anchor, "this_and_following") is None
        next_day = await personal_day(db, s.ctx, NEXT)
        assert next_day
        second = next_day.occupied[0].occurrence
        assert second
    await SessionApplication(s.factory).start(
        self_person_ref=s.ctx.self_person_ref,
        subject_kind="activity",
        subject_native_ref=NativeRef(later.activity_ref),
        operation_id="study:recorded",
    )
    async with s.factory.begin() as db:
        before = await personal_day(db, s.ctx, DAY)
        other = await personal_day(db, s.ctx, NEXT)
        statements: list[str] = []
        conn = (await db.connection()).sync_connection

        def trace(_conn: object, _cursor: object, statement: str, *_args: object) -> None:
            statements.append(statement)

        event.listen(conn, "before_cursor_execute", trace)
        try:
            refusal = await series_scope.blocked(db, s.ctx, anchor, "from_next")
        finally:
            event.remove(conn, "before_cursor_execute", trace)
        assert len(statements) == 1
        assert "get_self_occurrence_profile_edit_preview" in statements[0]
        assert refusal == series_scope.Blocked(eligible=count - 2, registration=1)
        assert str(source) not in repr(refusal)
        assert await series_scope.blocked(
            db, s.ctx, anchor, "this_and_following"
        ) == series_scope.Blocked(eligible=count - 1, registration=1)
        assert await series_scope.blocked(db, s.ctx, second, "this_and_following") == refusal
        assert await series_scope.blocked(db, s.ctx, second, "from_next") is None
        assert await personal_day(db, s.ctx, DAY) == before
        assert await personal_day(db, s.ctx, NEXT) == other
        assert not await db.scalar(select(PlanMoveReceiptRow))
        with pytest.raises(ProtectedPlanError):
            await series_scope.blocked(db, s.ctx, anchor, "only_this")
        with pytest.raises(DBAPIError):
            async with db.begin_nested():
                await series_scope.blocked(db, s.ctx, uuid7(), "from_next")


@pytest.mark.parametrize("language", ["it", "en"])
async def test_inverse_of_a_single_activity_keeps_the_receipt_and_the_new_occupant(
    scene: Scenario, language: str
) -> None:
    from dante.modules.chat.actions import Ticket, verified_action

    s = scene
    original = TARGET - timedelta(minutes=90)
    await TemporalAuthoringApplication(s.factory).create_activity(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="study:inverse",
        title="Atelier",
        placement=NamedZoneLocalIntervalPlacement(original, original + timedelta(minutes=55), ZONE),
    )
    head = s.origin.turn

    async def send(question: str, *, changed: bool = False) -> ChatSend:
        nonlocal head
        q = ChatSend(
            id=s.chat,
            head=head,
            parent=head,
            request=uuid7(),
            question=question,
            language="it" if language == "it" else "en",
        )
        async with s.factory.begin() as db:
            outcome, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
            assert job is None
            assert outcome.turn
            assert outcome.timeline_changed == changed
            head = outcome.turn
        return q

    it = language == "it"
    await send(f"Sposta Atelier il {DAY} alle 11:30" if it else f"Move Atelier on {DAY} to 11:30")
    approval = await send("Confermo" if it else "Confirm", changed=True)
    applied = head
    async with s.factory.begin() as db:
        prior = await db.get(ChatTurnRow, applied)
        assert prior
        committed = verified_action(prior)
        assert isinstance(committed, Ticket)
        assert committed.after
        assert committed.after.start == TARGET
    await _event(s, -36, -21)  # Just the final minute of the old interval.
    async with s.factory.begin() as db:
        before = await personal_day(db, s.ctx, DAY)
        assert before
        assert len(before.occupied) == 2
    undo = await send("Annulla spostamento" if it else "Undo move")
    for msg, turn in ((undo, head), (approval, applied)):
        async with s.factory.begin() as db:
            replay, job = await admit(db, s.ctx.principal, msg, 3600, identity=s.ctx)
            assert job is None
            assert replay.turn == turn
    async with s.factory.begin() as db:
        old = await db.get(ChatTurnRow, applied)
        assert old
        assert verified_action(old) == committed
        refusal = await db.get(ChatTurnRow, head)
        assert refusal
        assert refusal.timeline_action is None
        assert ("occupato" if it else "occupied") in (refusal.answer or "")
        assert await personal_day(db, s.ctx, DAY) == before


@pytest.mark.parametrize(
    "case", ["free", "overlap", "adjacent", "zone", "stale", "wrong_client", "missing_proof"]
)
async def test_inverse_rechecks_the_committed_instance_and_current_calendar(
    scene: Scenario, case: str
) -> None:
    s = scene
    await seed(s)
    head = s.origin.turn
    for question in (f"Sposta solo Inglese del {DAY} alle 11:30, mandami una notifica", "Confermo"):
        async with s.factory.begin() as db:
            msg = ChatSend(id=s.chat, head=head, parent=head, question=question, request=uuid7())
            outcome, job = await admit(
                db, s.ctx.principal, msg, 3600, identity=s.ctx, notices_available=True
            )
            assert job is None
            assert outcome.turn
            head = outcome.turn
    assert outcome.timeline_changed
    if case in {"overlap", "adjacent"}:
        await _event(s, -21 if case == "overlap" else -20, -5)
    async with s.factory.begin() as db:
        parent = await db.get(ChatTurnRow, head)
        assert parent
        assert parent.parent_ref
        chat = await db.get(ChatConversationRow, parent.chat_ref)
        assert chat
        q = ChatSend(
            id=s.chat, request=uuid7(), head=head, parent=head, question="Annulla spostamento"
        )
        basis = resolve(chat.chat_ref, chat.revision, uuid7(), Operation.INVERSE, q, parent)
        before = await personal_day(db, s.ctx, DAY)
        following = await personal_day(db, s.ctx, NEXT)
        assert before
        assert following
        proof = await db.scalar(select(PlanMoveReceiptRow))
        assert proof
        assert proof.notice_state == "PENDING"
        original = (proof.operation_id, proof.proposal_ref, proof.result_state, proof.notice_state)
        if case == "missing_proof":
            offered = await db.get(ChatTurnRow, parent.parent_ref)
            assert offered
            assert offered.timeline_action
            reviewed = move.Offer.model_validate_json(offered.timeline_action)
            offered.timeline_action = reviewed.model_copy(
                update={"notify": False}
            ).model_dump_json()
            await db.flush()

        async def review() -> move.Offer:
            return await move.inverse_preview(
                db,
                replace(s.ctx, effective_zone_id="Europe/London") if case == "zone" else s.ctx,
                basis=replace(basis, revision=basis.revision + 1) if case == "stale" else basis,
                parent=parent,
                idle=3600,
                client=uuid7() if case == "wrong_client" else s.chat,
            )

        if case in {"free", "adjacent"}:
            reverse = await review()
            assert reverse.start == TARGET - timedelta(minutes=90)
            assert reverse.end == TARGET - timedelta(minutes=20)
            assert reverse.source.start == TARGET
            assert reverse.source.state == proof.result_state
            assert reverse.source.occurrence == proof.occurrence_ref
            assert reverse.proposal == basis.turn
            assert not reverse.notify
        elif case == "overlap":
            with pytest.raises(move.PreviousSlotOccupiedError):
                await review()
        else:
            with pytest.raises(ProtectedPlanError):
                await review()
        assert await personal_day(db, s.ctx, DAY) == before
        assert await personal_day(db, s.ctx, NEXT) == following
        (retained,) = (
            await db.scalars(select(PlanMoveReceiptRow).execution_options(populate_existing=True))
        ).all()
        assert (
            retained.operation_id,
            retained.proposal_ref,
            retained.result_state,
            retained.notice_state,
        ) == original
        await db.rollback()


async def test_indivisible_scope_separates_local_moves_from_skipped_instances(
    scene: Scenario,
) -> None:
    from tests.integration.database.watch_support import materialize_routine

    from dante.modules.chat import series_scope
    from dante.modules.temporal.occurrence import OccurrenceApplication

    s = scene
    await materialize_routine(s, DAY, "Inglese", ZONE, count=3)
    plan, basis = await offer(s, notify=False)
    anchor = plan.source.occurrence
    assert anchor
    await accept(s, basis)
    async with s.factory.begin() as db:
        later = await personal_day(db, s.ctx, NEXT)
        assert later
        second = later.occupied[0].occurrence
        assert second
    await OccurrenceApplication(s.factory).skip(
        self_person_ref=s.ctx.self_person_ref,
        occurrence_ref=second,
        operation_id="study:skipped",
        reason=None,
    )
    async with s.factory.begin() as db:
        assert await series_scope.blocked(
            db, s.ctx, anchor, "this_and_following"
        ) == series_scope.Blocked(eligible=1, skipped=1, local_change=1)
        assert await series_scope.blocked(db, s.ctx, anchor, "from_next") == series_scope.Blocked(
            eligible=1, skipped=1
        )
        assert await series_scope.blocked(db, s.ctx, second, "from_next") is None


@pytest.mark.parametrize("committed", [True, False])
async def test_private_notice_commit_loss_does_not_duplicate_a_move_or_a_card(
    scene: Scenario, committed: bool
) -> None:
    from sqlalchemy.ext.asyncio import AsyncEngine
    from tests.integration.commit_support import lost_commit

    s = scene
    await seed(s)
    _, basis = await offer(s)
    admitted = await accept(s, basis)
    async with s.factory() as session:
        engine = session.bind
        assert isinstance(engine, AsyncEngine)
    async with s.factory.begin() as writer:
        pending = await receipt.settle(writer, s.ctx, 3600, admitted.operation)
        assert pending.card
        # The reader must not settle or publish from an uncommitted outcome.
        async with asyncio.timeout(4):
            assert not await receipt.recover(s.factory, s.ctx, 3600)
            async with s.factory.begin() as observer:
                assert not await receipt.cards(observer, s.ctx, 3600)
        await writer.rollback()
    with lost_commit(engine, "UPDATE dante.plan_move_receipt", committed=committed):
        await receipt.publish_requested(s.factory, s.ctx, 3600, basis.turn)
    async with s.factory.begin() as db:
        initial = await receipt.cards(db, s.ctx, 3600)
        assert len(initial) == int(committed)
    attempts = await asyncio.gather(
        receipt.recover(s.factory, s.ctx, 3600), receipt.recover(s.factory, s.ctx, 3600)
    )
    assert sum(map(len, attempts)) == int(not committed)
    async with s.factory.begin() as db:
        (card,) = await receipt.cards(db, s.ctx, 3600)
        if committed:
            assert card == initial[0]
        assert card.ref != pending.card
        assert await receipt.unread(db, s.ctx, 3600) == 1
        (row,) = (await db.scalars(select(PlanMoveReceiptRow))).all()
        assert (row.operation_id, row.result_state, row.card_ref) == (
            admitted.operation,
            admitted.result,
            card.ref,
        )
    with s.admin() as conn:
        assert conn.execute(
            "SELECT count(*) FROM dante.schedule_revision_operation"
        ).fetchone() == (1,)


@pytest.mark.parametrize("count", [1, 3])
async def test_recover_private_notice_batch_has_bounded_round_trips(
    scene: Scenario, count: int
) -> None:
    from sqlalchemy import event
    from sqlalchemy.ext.asyncio import AsyncEngine

    s = scene
    await seed(s)
    head = s.origin.turn
    operations = set()
    for hour in range(12, 12 + count):
        for question in (
            f"Sposta solo Inglese del {DAY} alle {hour}:00, mandami una notifica",
            "Confermo",
        ):
            async with s.factory.begin() as db:
                msg = ChatSend(
                    id=s.chat, head=head, parent=head, question=question, request=uuid7()
                )
                outcome, job = await admit(
                    db, s.ctx.principal, msg, 3600, identity=s.ctx, notices_available=True
                )
                assert job is None
                assert outcome.turn
                head = outcome.turn
        assert outcome.timeline_changed
        operations.add(f"chat:{head}")
    async with s.factory() as session:
        engine = session.bind
        assert isinstance(engine, AsyncEngine)
    calls: list[str] = []

    def trace(_conn: object, _cursor: object, statement: str, *_args: object) -> None:
        calls.append(statement)

    event.listen(engine.sync_engine, "before_cursor_execute", trace)
    try:
        results = await receipt.recover(s.factory, s.ctx, 3600)
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", trace)
    assert {item.operation for item in results} == operations
    assert len({item.card for item in results if item.card}) == count
    assert not await receipt.recover(s.factory, s.ctx, 3600)
    assert len(calls) == 9
    assert sum("FROM dante.plan_move_receipt" in stmt for stmt in calls) == 1
    assert sum("UPDATE dante.plan_move_receipt" in stmt for stmt in calls) == 1


@pytest.mark.parametrize(
    ("word", "resolution"),
    [
        ("Annulla", "confirm"),
        ("Undo move", "confirm"),
        ("Annulla spostamento", "occupied"),
        ("Undo", "occupied"),
        ("Annulla", "late"),
        ("Undo move", "decline"),
    ],
)
async def test_chat_inverse_preview_needs_new_consent_and_cannot_clear_a_conflict(
    scene: Scenario, word: str, resolution: str
) -> None:
    s = scene
    await seed(s)
    it = word.startswith("Annulla")
    head = s.origin.turn

    async def send(question: str, changed: bool = False) -> tuple[ChatSend, ChatTurnRow]:
        nonlocal head
        msg = ChatSend(
            id=s.chat,
            head=head,
            parent=head,
            question=question,
            request=uuid7(),
            language="it" if it else "en",
        )
        async with s.factory.begin() as db:
            outcome, job = await admit(
                db, s.ctx.principal, msg, 3600, identity=s.ctx, notices_available=True
            )
            assert job is None
            assert outcome.turn
            head = outcome.turn
            row = await db.get(ChatTurnRow, head)
            assert row
            assert outcome.timeline_changed == changed, row.answer
            return msg, row

    confirm = "Confermo" if it else "Confirm"
    await send(
        f"Sposta solo Inglese del {DAY} alle 11:30, mandami una notifica"
        if it
        else f"Move only Inglese on {DAY} to 11:30, send me a notification"
    )
    original, applied = await send(confirm, True)
    if resolution == "occupied":
        await _event(s, -72, -40)
    async with s.factory.begin() as db:
        initial = await personal_day(db, s.ctx, DAY)
        following = await personal_day(db, s.ctx, NEXT)
        assert initial
        assert following
        proof = await db.scalar(select(PlanMoveReceiptRow))
        assert proof
        state = proof.result_state
    _, preview = await send(word)
    async with s.factory.begin() as db:
        assert await personal_day(db, s.ctx, DAY) == initial
        assert len((await db.scalars(select(PlanMoveReceiptRow))).all()) == 1
    if resolution == "occupied":
        assert ("occupato" if it else "occupied") in (preview.answer or "")
        assert not preview.timeline_action
    else:
        assert "11:30\u201312:40 → 10:00\u201311:10" in (preview.answer or "")
        assert preview.timeline_action
        reverse = move.Offer.model_validate_json(preview.timeline_action)
        assert reverse.source.state == state
        assert not reverse.notify
        assert preview.parent_ref == applied.turn_ref
        if resolution == "late":
            await _event(s, -90, -87)
            async with s.factory.begin() as db:
                initial = await personal_day(db, s.ctx, DAY)
                assert initial
        decision, result = await send(
            "No" if resolution == "decline" else confirm, resolution == "confirm"
        )
        async with s.factory.begin() as db:
            repeated, job = await admit(db, s.ctx.principal, decision, 3600, identity=s.ctx)
            assert not job
            assert repeated.turn == result.turn_ref
    async with s.factory.begin() as db:
        rows = (
            await db.scalars(select(PlanMoveReceiptRow).order_by(PlanMoveReceiptRow.committed_at))
        ).all()
        assert rows[0].result_state == state
        assert rows[0].notice_state == "PENDING"
        next_day = await personal_day(db, s.ctx, NEXT)
        assert next_day
        assert next_day.occupied == following.occupied
        current = await personal_day(db, s.ctx, DAY)
        assert current
        if resolution == "confirm":
            first, second = rows
            assert second.prior_state == first.result_state
            assert second.proposal_ref == preview.turn_ref
            assert second.notice_state == "NONE"
            assert current.occupied[0].state == second.result_state
            assert current.occupied[0].interval.start.astimezone(ZoneInfo(ZONE)).time() == time(10)
        else:
            assert len(rows) == 1
            assert current == initial
        historical = await read_outcome(
            db,
            s.ctx.principal.account_ref,
            ChatOutcomeQuery(id=s.chat, request=original.request),
            person=s.ctx.self_person_ref,
        )
        (part,) = historical.parts
        assert isinstance(part, MovePart)
        assert part.result == "committed"


async def test_chat_reports_protected_following_counts_without_offering_a_partial_edit(
    scene: Scenario,
) -> None:
    from tests.integration.database.watch_support import materialize_routine

    from dante.modules.chat.timeline_checks import window as timeline
    from dante.modules.temporal.application import TimelineNamedZoneLocalActivityItem

    s = scene
    await materialize_routine(s, DAY, "Progetto blu", ZONE, count=4)
    async with s.factory.begin() as db:
        (later,) = await timeline(db, s.ctx, NEXT)
        assert isinstance(later, TimelineNamedZoneLocalActivityItem)
    await SessionApplication(s.factory).start(
        self_person_ref=s.ctx.self_person_ref,
        subject_kind="activity",
        subject_native_ref=NativeRef(later.activity_ref),
        operation_id="study:registered",
    )
    async with s.factory.begin() as db:
        before = await personal_day(db, s.ctx, DAY)
        following = await personal_day(db, s.ctx, NEXT)
    for it, question, count in (
        (True, f"Sposta tutte le occorrenze successive di Progetto blu dopo il {DAY} alle 15", 2),
        (False, f"Move all occurrences of routine Progetto blu from {DAY} to 15:00", 3),
        (True, "Cambia tutte le prossime occorrenze della routine Progetto blu alle 17", 3),
    ):
        q = ChatSend(id=uuid7(), question=question, request=uuid7(), language="it" if it else "en")
        async with s.factory.begin() as db:
            result, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
            assert not job
            assert not result.timeline_changed
            assert result.turn
            row = await db.get(ChatTurnRow, result.turn)
            assert row
            assert not row.timeline_action
            assert row.answer
            assert ("con registrazioni 1" if it else "with records 1") in row.answer, row.answer
            assert (f"Modificabili: {count}" if it else f"Eligible: {count}") in row.answer
            assert "Progetto blu" not in row.answer
        async with s.factory.begin() as db:
            follow = ChatSend(
                id=q.id, request=uuid7(), parent=result.turn, head=result.turn, question="Confermo"
            )
            refused, job = await admit(db, s.ctx.principal, follow, 3600, identity=s.ctx)
            assert not job
            assert not refused.timeline_changed
            assert await personal_day(db, s.ctx, DAY) == before
            assert await personal_day(db, s.ctx, NEXT) == following
            assert not await db.scalar(select(PlanMoveReceiptRow))


async def test_protected_recurring_event_does_not_absorb_a_routine_with_the_same_title(
    scene: Scenario,
) -> None:
    from tests.integration.database.watch_support import materialize_routine

    from dante.modules.temporal.event import TemporalEventApplication
    from dante.modules.temporal.life_area import LifeAreaApplication
    from dante.modules.temporal.occurrence import OccurrenceApplication
    from dante.modules.temporal.recurrence import CalendarRecurrence, RecurrenceApplication

    s = scene
    actor = s.ctx.self_person_ref
    await materialize_routine(s, DAY, "Atelier", ZONE)
    area = (
        await LifeAreaApplication(s.factory).create(
            self_person_ref=actor, operation_id="study:area", name="Studio"
        )
    ).area
    event = (
        await TemporalEventApplication(s.factory).create_event(
            self_person_ref=actor,
            operation_id="study:event",
            title="Atelier",
            life_area_ref=area.life_area_ref,
        )
    ).event
    await RecurrenceApplication(s.factory).replace(
        owner="event",
        self_person_ref=actor,
        owner_ref=event.event_ref,
        operation_id="study:rule",
        expected_material_state_ref=None,
        recurrence=CalendarRecurrence(
            family_code="calendar_wall_clock",
            range_kind="open",
            expected_occurrence_count=None,
            effective_from=DAY,
            effective_until=None,
            pattern_code="daily",
            interval_count=1,
            clock_basis_code="floating_local",
            zone_id=None,
            pattern_anchor_date=None,
            wall_times=(time(9),),
            weekdays=(),
            month_days=(),
            ordinal_weekdays=(),
            year_month_days=(),
            nonexistent_local_time_policy=None,
            ambiguous_local_time_policy=None,
        ),
    )
    occurrences = OccurrenceApplication(s.factory)
    items = await occurrences.checkpoint(
        owner="event",
        self_person_ref=actor,
        source_ref=event.event_ref,
        operation_id="study:event-window",
        start_date=DAY,
        end_date_exclusive=DAY + timedelta(days=3),
        effective_zone_id=ZONE,
    )
    await occurrences.skip(
        self_person_ref=actor,
        occurrence_ref=items.occurrences[1].occurrence_ref,
        operation_id="study:skip-event",
        reason=None,
    )
    for subject in ("Atelier", "recurring event Atelier", "routine Atelier"):
        q = ChatSend(
            id=uuid7(),
            request=uuid7(),
            language="en",
            question=f"Move all upcoming occurrences of {subject} to 16:00",
        )
        async with s.factory.begin() as db:
            result, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
            assert job is None
            assert not result.timeline_changed
            assert result.turn
            row = await db.get(ChatTurnRow, result.turn)
            assert row
            assert not row.timeline_action
            assert row.answer
            if subject.startswith("recurring"):
                assert "skipped 1" in row.answer, row.answer
                assert "Eligible: 2" in row.answer
            else:
                assert "skipped" not in row.answer
                if subject == "Atelier":
                    assert "Which series" in row.answer


async def test_operator_view_cannot_consume_proposal_or_obtain_owners_receipt(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Supply the whole owner view at the command boundary, bypassing only discovery."""
    from tests.integration.database.chat_delivery_support import clients

    s = scene
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    await seed(s)
    proposal = confirmation(s, f"Sposta solo Inglese del {DAY} alle 11:30")
    async with s.factory.begin() as db:
        preview, job = await admit(db, s.ctx.principal, proposal, 3600, identity=s.ctx)
        assert not job
        assert preview.turn
    decision = ChatSend(
        id=s.chat, parent=preview.turn, head=preview.turn, request=uuid7(), question="Confermo"
    )
    async with s.factory.begin() as db:
        parent = await db.get(ChatTurnRow, preview.turn)
        assert parent
        assert parent.timeline_action
        chat = await db.get(ChatConversationRow, parent.chat_ref)
        assert chat
        basis = resolve(chat.chat_ref, chat.revision, uuid7(), Operation.ACCEPT, decision, parent)
        assert basis.permits(Operation.ACCEPT, parent)
        original = move.Offer.model_validate_json(parent.timeline_action)
        assert original.actor == s.ctx.self_person_ref
        assert original.owner == s.ctx.principal.account_ref
        assert original.revision == basis.revision
        before = await personal_day(db, s.ctx, DAY)
        db.expunge(parent)

    async with owner_scene(s.db, monkeypatch) as operator:
        assert operator.ctx.self_person_ref != original.actor
        async with operator.factory.begin() as db:
            with pytest.raises(ProtectedPlanError):
                await confirm_instance(db, operator.ctx, decision, parent, basis, 3600)
            assert not await db.scalar(select(PlanMoveReceiptRow))
            assert not await db.scalar(
                select(ChatTurnRow).where(ChatTurnRow.request_ref == decision.request)
            )
        async with clients(operator) as (client, _):

            async def denied(route: str, body: dict[str, Any]) -> None:
                copied = await client.post("chat/" + route, json=body)
                absent = await client.post("chat/" + route, json=dict(body, id=str(uuid7())))
                assert copied.status_code == absent.status_code == 404
                assert copied.json()["code"] == absent.json()["code"]
                assert str(preview.turn) not in copied.text
                assert "11:30" not in copied.text

            await denied("send", decision.model_dump(mode="json"))
            await denied("outcome", {"id": str(s.chat), "request": str(proposal.request)})
            async with s.factory.begin() as db:
                assert await personal_day(db, s.ctx, DAY) == before
            async with s.factory.begin() as db:
                success, worker = await admit(db, s.ctx.principal, decision, 3600, identity=s.ctx)
                assert not worker
                assert success.turn
                assert success.timeline_changed
            await denied(
                "outcome",
                {"id": str(s.chat), "request": str(decision.request), "include_current": True},
            )
            async with operator.factory.begin() as db:
                assert (
                    await receipt.lookup(db, operator.ctx, success.turn, original.model_dump_json())
                    is None
                )
                assert await receipt.unread(db, operator.ctx, 3600) == 0
                assert len((await db.scalars(select(PlanMoveReceiptRow))).all()) == 1


@pytest.mark.parametrize("notify", [False, True])
async def test_move_cannot_cross_the_earliest_placement_while_recording_the_receipt(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, notify: bool
) -> None:
    await seed(scene)
    plan, basis = await offer(scene, notify=notify)
    edge = min(plan.start, plan.source.start).replace(tzinfo=ZoneInfo(plan.zone)).astimezone(UTC)
    record = receipt.record
    reached = False

    async def waited(*args: Any, **kwargs: Any) -> receipt.Evidence:
        nonlocal reached
        result = await record(*args, **kwargs)
        reached = True

        async def late(db: AsyncSession) -> datetime:
            return edge

        monkeypatch.setattr(receipt, "now", late)
        return result

    monkeypatch.setattr(receipt, "record", waited)
    with pytest.raises(ProtectedPlanError):
        await accept(scene, basis)
    assert reached
    async with scene.factory.begin() as db:
        assert await db.scalar(select(PlanMoveReceiptRow)) is None
        current = await personal_day(db, scene.ctx, DAY)
        assert current
        assert current.occupied[0].state == plan.source.state


@pytest.mark.parametrize("change", ["record", "extend"])
async def test_series_rechecks_materialized_horizon_and_facts_before_replacement(
    scene: Scenario,
    change: str,
) -> None:
    from tests.integration.database.watch_support import materialize_routine

    from dante.modules.chat import series_scope
    from dante.modules.chat.timeline_checks import window as timeline
    from dante.modules.temporal.application import TimelineNamedZoneLocalActivityItem
    from dante.modules.temporal.recurring_series_edit import (
        RecurringSeriesEditApplication,
        RecurringSeriesEditConflictError,
    )
    from dante.modules.temporal.routine_occurrence_materialization import (
        RoutineOccurrenceMaterializationApplication,
    )

    s = scene
    actor = s.ctx.self_person_ref
    await materialize_routine(
        s,
        DAY,
        "Atelier",
        ZONE,
        count=7,
        materialized_days=2,
        template={
            "version": 1,
            "placement_protected": False,
            "placement_kind": "timed",
            "root_window": {"start_offset_minutes": 0, "duration_minutes": 70},
            "session_capture_mode": "record_and_live",
            "child_guard_mode": "none",
            "reality_mode": "manual",
            "objectives": [],
            "activity_intervals": [],
            "planned_slices": [],
            "children": [],
        },
    )
    async with s.factory.begin() as db:
        initial = await personal_day(db, s.ctx, DAY)
        assert initial
        anchor = initial.occupied[0].occurrence
        assert anchor
        (later,) = await timeline(db, s.ctx, NEXT)
        assert isinstance(later, TimelineNamedZoneLocalActivityItem)
        successor = await personal_day(db, s.ctx, NEXT)
        assert successor
        second = successor.occupied[0].occurrence
        assert second
        assert await series_scope.blocked(db, s.ctx, anchor, "this_and_following") is None
    series = RecurringSeriesEditApplication(s.factory)
    source = await series.source(self_person_ref=actor, selected_occurrence_ref=anchor)
    assert source.remaining_including_selected == 7
    draft: dict[str, Any] = {
        "self_person_ref": actor,
        "selected_occurrence_ref": anchor,
        "requested_scope": "this_and_following",
        "expected_revision": source.edit_revision,
        "expected_state_ref": source.recurrence_state_ref,
        "effective_zone_id": ZONE,
        "proposed_recurrence": replace(source.recurrence, wall_times=(time(14),)),
        "proposed_structure": source.structure_snapshot,
        "profile_patch": None,
    }
    original = await series.preview(**draft)
    assert original.materialized_window.start_date == DAY
    assert original.materialized_window.end_date_exclusive == NEXT + timedelta(days=1)
    assert set(original.reconciliation.superseded_occurrence_refs) == {anchor, second}
    assert [c.generated_date for c in original.reconciliation.new_coordinates] == [DAY, NEXT]
    if change == "record":
        await SessionApplication(s.factory).start(
            self_person_ref=actor,
            subject_kind="activity",
            subject_native_ref=NativeRef(later.activity_ref),
            operation_id="planning:live",
        )
    else:
        await RoutineOccurrenceMaterializationApplication(s.factory).checkpoint_window(
            self_person_ref=actor,
            operation_id="planning:more",
            start_date=NEXT + timedelta(days=1),
            end_date_exclusive=DAY + timedelta(days=5),
            effective_zone_id=ZONE,
        )
    with pytest.raises(RecurringSeriesEditConflictError):
        await series.accept(
            **draft, expected_fingerprint=original.fingerprint, operation_id="planning:stale"
        )
    assert await series.source(self_person_ref=actor, selected_occurrence_ref=anchor) == source
    fresh = await series.preview(**draft)
    assert fresh.fingerprint != original.fingerprint
    async with s.factory.begin() as db:
        current = await personal_day(db, s.ctx, NEXT)
        first = await personal_day(db, s.ctx, DAY)
        assert first
        assert first.occupied == initial.occupied
        assert current
        assert current.occupied == successor.occupied
        assert not await db.scalar(select(PlanMoveReceiptRow))
        if change == "record":
            assert await series_scope.blocked(
                db, s.ctx, anchor, "this_and_following"
            ) == series_scope.Blocked(1, registration=1)
            assert fresh.reconciliation.protected_occurrence_refs == (second,)
            assert fresh.reconciliation.superseded_occurrence_refs == (anchor,)
        else:
            assert fresh.materialized_window.end_date_exclusive == DAY + timedelta(days=5)
            assert len(fresh.reconciliation.superseded_occurrence_refs) == 5
            assert len(fresh.reconciliation.new_coordinates) == 5


@pytest.mark.parametrize("mode", ["positive", "negative", "simulation"])
async def test_whole_week_requires_every_identity_even_when_busy_union_agrees(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    s = scene
    # Neither of two overlapping events is a selected destination.
    for i in range(2):
        start = datetime.combine(NEXT, time(16))
        await TemporalAuthoringApplication(s.factory).create_event(
            self_person_ref=s.ctx.self_person_ref,
            operation_id=f"coverage:{i}",
            title=f"Evento {i}",
            placement=NamedZoneLocalIntervalPlacement(start, start + timedelta(hours=1), ZONE),
        )
    from dante.modules.chat.timeline_checks import window as original

    omitted = False

    async def partial(*args: Any, **kwargs: Any) -> Any:
        nonlocal omitted
        rows = await original(*args, **kwargs)
        if args[2] == NEXT:
            assert len(rows) == 2
            omitted = True
            return rows[:1]
        return rows

    monkeypatch.setattr(week, "window", partial)
    question = (
        f"Simulate plan from {DAY} for 2 days from 09 to 10: Workshop 45 minutes"
        if mode == "simulation"
        else f"Organizza dal {DAY} per 2 giorni dalle 9 alle 10: Teatro {130 if mode == 'negative' else 45} minuti"
    )
    q = ChatSend(id=uuid7(), request=uuid7(), question=question)
    async with s.factory.begin() as db:
        result, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
        assert not result.timeline_changed
        assert job is None
        assert result.turn
        row = await db.get(ChatTurnRow, result.turn)
        assert row
        assert omitted
        assert row.answer
        assert "verificare il piano" in row.answer or "verify this plan" in row.answer
        assert row.timeline_action is None


@pytest.mark.parametrize("extra", [False, True])
async def test_whole_week_readback_rejects_an_extra_native_effect_inside_savepoint(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, extra: bool
) -> None:
    from tests.integration.database.chat_delivery_support import display_plan

    s = scene
    surface = uuid7()
    q = ChatSend(
        id=uuid7(),
        request=uuid7(),
        question=f"Organizza dal {DAY} per 3 giorni dalle 9 alle 12: Teatro 35 minuti, evento Mostra 50 minuti dopo 1",
    )
    async with s.factory.begin() as db:
        preview, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx, surface=surface)
        assert job is None
        assert preview.turn
    display = await display_plan(s.factory, s.ctx, q.id, surface)
    original = changes.commit
    wrote = False

    async def commit(run: Any, bundle: Any, turn: UUID) -> Any:
        nonlocal wrote
        applied = await original(run, bundle, turn)
        assert len(applied.effects) == 2
        if extra:
            start = datetime.combine(NEXT, time(19))
            await TemporalAuthoringApplication(run.factory).create_event(
                self_person_ref=run.actor,
                operation_id="coverage:unrequested",
                title="Fuori piano",
                placement=NamedZoneLocalIntervalPlacement(
                    start, start + timedelta(minutes=30), ZONE
                ),
            )
        wrote = True
        return applied

    monkeypatch.setattr(changes, "commit", commit)
    choice = ChatSend(
        id=q.id,
        request=uuid7(),
        head=preview.turn,
        parent=preview.turn,
        question="Confermo piano 1",
        presentation_ref=display.event_ref,
    )
    async with s.factory.begin() as db:
        result, job = await admit(
            db, s.ctx.principal, choice, 3600, identity=s.ctx, surface=surface
        )
        assert job is None
        assert wrote
        assert result.timeline_changed is not extra
    async with s.factory.begin() as db:
        assert await admit(db, s.ctx.principal, choice, 3600, identity=s.ctx, surface=surface) == (
            result,
            None,
        )
        from dante.modules.temporal.availability import Occupation

        blocks: list[Occupation] = []
        for i in range(3):
            current = await personal_day(db, s.ctx, DAY + timedelta(days=i))
            assert current
            blocks.extend(current.occupied)
        assert len(blocks) == (0 if extra else 2)
        assert sorted(b.interval.end - b.interval.start for b in blocks) == (
            [] if extra else [timedelta(minutes=35), timedelta(minutes=50)]
        )


async def test_weekly_home_keeps_clock_change_out_of_the_minute_grid(scene: Scenario) -> None:
    s = scene
    for month in (3, 10):
        last = date(DAY.year + 1, month, 31)
        change = last - timedelta(days=(last.weekday() + 1) % 7)
        for start, days in ((change, 1), (change - timedelta(days=2), 3)):
            q = ChatSend(
                id=uuid7(),
                request=uuid7(),
                question=f"Organizza dal {start} per {days} giorni dalle 02:15 alle 02:45: Attività Ceramica 30 minuti",
            )
            async with s.factory.begin() as db:
                result, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
                assert job is None
                assert not result.timeline_changed
                assert result.turn
                row = await db.get(ChatTurnRow, result.turn)
                assert row
                assert row.answer
                assert "cambio d'ora" in row.answer
                assert row.timeline_action is None
                day = await personal_day(db, s.ctx, change)
                assert day
                assert not day.occupied


async def test_weekly_preview_reads_one_native_inventory_for_all_creations(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.temporal import availability
    from dante.modules.temporal.availability_sources import placements

    s = scene
    reads = 0

    async def counted(*args: Any, **kwargs: Any) -> Any:
        nonlocal reads
        reads += 1
        return await placements(*args, **kwargs)

    monkeypatch.setattr(availability, "placements", counted)
    tasks = ", ".join(f"Studio {i} 15 minuti" for i in range(10))
    q = ChatSend(
        id=uuid7(), request=uuid7(), question=f"Organizza il {DAY} dalle 9 alle 12: {tasks}"
    )
    async with s.factory.begin() as db:
        result, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
        assert not result.timeline_changed
        assert job is None
        assert result.turn
        row = await db.get(ChatTurnRow, result.turn)
        assert row
        assert row.timeline_action, row.answer
        proposal = week.Proposal.model_validate_json(row.timeline_action)
        assert len(proposal.choices[0].bundle.steps) == 10
        assert reads == 1


@pytest.mark.parametrize("published", [False, True])
async def test_history_gap_preserves_only_the_attested_move(
    scene: Scenario, published: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    await seed(s)
    account, person = s.fence.owner.key
    head = s.origin.turn
    for question in (f"Sposta solo Inglese del {DAY} alle 11:30. Mandami una notifica", "Confermo"):
        message = ChatSend(id=s.chat, request=uuid7(), parent=head, head=head, question=question)
        async with s.factory.begin() as db:
            accepted, job = await admit(
                db, s.ctx.principal, message, 3600, identity=s.ctx, notices_available=True
            )
            assert job is None
            assert accepted.turn
            head = accepted.turn
    assert accepted.timeline_changed
    query = ChatOutcomeQuery(id=s.chat, request=message.request, include_current=True)
    async with s.factory.begin() as db:
        row = (await db.scalars(select(PlanMoveReceiptRow))).one()
        proof = receipt.CommittedMove.from_receipt(row)
        assert row.notice_state == "PENDING"
        live = await read_outcome(db, account, query, person=person)
        (part,) = live.parts
        assert isinstance(part, MovePart)
        assert part.current
        assert part.result == "committed"
    if published:
        assert len(await receipt.recover(s.factory, s.ctx, 3600)) == 1
    async with s.factory.begin() as db:
        row = (await db.scalars(select(PlanMoveReceiptRow))).one()
        card = row.card_ref
        assert bool(card) == published

    with pytest.raises(ProtectedPlanError):
        replace(proof, committed_at=proof.committed_at.replace(tzinfo=None))
    restricted = receipt.historical_sessions(s.factory.kw["bind"], verified=proof)
    async with restricted.begin() as db:
        assert await db.scalar(text("SHOW transaction_read_only")) == "on"
        with pytest.raises(ProblemError, match="unavailable"):
            await read_outcome(db, account, query, person=person)
        with pytest.raises(ProblemError, match="unavailable"):
            await recovered_outcome(db, db, s.ctx, 3600, query)
        assert await receipt.committed_move(
            db,
            account,
            person,
            head,
            proof.proposal,
            proof.placement,
            include_current=True,
            viewer_zone=ZONE,
        ) == (proof.committed_at, None)
        for include in (True, False):
            async with s.factory.begin() as active:
                result = await recovered_outcome(
                    active, db, s.ctx, 3600, query.model_copy(update={"include_current": include})
                )
            assert result.sync == []
            (historical,) = result.parts
            assert isinstance(historical, MovePart)
            assert historical.result == "committed"
            assert historical.as_of == proof.committed_at
            assert historical.current is None
            assert ("current" in historical.model_fields_set) == include
        with pytest.raises(ProblemError, match="unavailable"):
            await window(db, account, ChatWindow(id=s.chat))
        with pytest.raises(ProblemError, match="unavailable"):
            await admit(db, s.ctx.principal, message, 3600, identity=s.ctx)
        with pytest.raises(ProtectedPlanError):
            await receipt.lookup(db, s.ctx, head, "")
        assert not await receipt.cards(db, s.ctx, 3600, open_ref=card)
        assert await receipt.unread(db, s.ctx, 3600) == 0
        with pytest.raises(ProtectedPlanError):
            await receipt.settle(db, s.ctx, 3600, proof.operation)
    assert not await receipt.recover(restricted, s.ctx, 3600)
    await receipt.publish_requested(restricted, s.ctx, 3600, head)
    for mismatched in (
        None,
        replace(proof, account=uuid7()),
        replace(proof, person=uuid7()),
        replace(proof, operation=f"chat:{uuid7()}"),
        replace(proof, proposal=uuid7()),
        replace(proof, placement=uuid7()),
        replace(proof, schedule=uuid7()),
        replace(proof, occurrence=uuid7()),
        replace(proof, committed_at=proof.committed_at + timedelta.resolution),
    ):
        isolated = receipt.historical_sessions(s.factory.kw["bind"], verified=mismatched)
        async with isolated.begin() as db:
            async with s.factory.begin() as active:
                unproved = await recovered_outcome(active, db, s.ctx, 3600, query)
            (unknown,) = unproved.parts
            assert isinstance(unknown, MovePart)
            assert unknown.result == "uncertain"
            assert unknown.current is None
            assert unproved.sync == []
    async with s.factory.begin() as db:
        assert await db.scalar(text("SHOW transaction_read_only")) == "off"
        row = (await db.scalars(select(PlanMoveReceiptRow))).one()
        assert receipt.CommittedMove.from_receipt(row) == proof
        assert row.card_ref == card
        assert row.opened_at is None
        assert row.notice_state == ("PUBLISHED" if published else "PENDING")
        assert await read_outcome(db, account, query, person=person) == live

    # A withdrawal can arrive after the copy was read. Only the live
    # authority can release the result, even if the native fact survives.
    read_commit = receipt.committed_move

    async def withdraw(*args: Any, **kwargs: Any) -> Any:
        fact = await read_commit(*args, **kwargs)
        assert fact == (proof.committed_at, None)
        async with s.factory.begin() as writer:
            chat = (await writer.scalars(select(ChatConversationRow))).one()
            await change(
                writer,
                account,
                ChatChange(id=s.chat, action="delete", revision=chat.revision, turn=head),
            )
        return fact

    monkeypatch.setattr(receipt, "committed_move", withdraw)
    async with restricted.begin() as db, s.factory.begin() as active:
        with pytest.raises(ProblemError, match="missing"):
            await recovered_outcome(active, db, s.ctx, 3600, query)
        # A stable copy still contains the original turn. Recovery was
        # withheld because the live owner withdrew it, not by coincidence.
        status = select(ChatTurnRow.status).where(ChatTurnRow.turn_ref == head)
        assert await db.scalar(status) == "completed"
        assert await active.scalar(status) == "deleted"
        with pytest.raises(ProblemError, match="missing"):
            await recovered_outcome(active, db, s.ctx, 3600, query)
    async with s.factory.begin() as db:
        row = (await db.scalars(select(PlanMoveReceiptRow))).one()
        assert receipt.CommittedMove.from_receipt(row) == proof
        assert row.card_ref == card
        assert row.opened_at is None
        assert row.notice_state == ("PUBLISHED" if published else "PENDING")


async def test_historical_move_never_infers_missing_identity_or_coerces_authority(
    scene: Scenario,
) -> None:
    from dante.modules.chat.actions import instance_button, saved_action

    await seed(scene)
    plan, basis = await offer(scene)
    async with scene.factory.begin() as db:
        parent = await db.get(ChatTurnRow, scene.origin.turn)
        assert parent
        assert instance_button(parent, plan.session, basis.revision)
        for invalid in (
            plan.model_copy(update={"notify": 1}),
            plan.model_copy(update={"revision": str(plan.revision)}),
            plan.model_copy(update={"source": plan.source.model_copy(update={"occurrence": None})}),
        ):
            parent.timeline_action = invalid.model_dump_json(warnings=False)
            assert not instance_button(parent, plan.session, basis.revision)
            with pytest.raises(ValidationError):
                saved_action(parent.timeline_action)
        parent.timeline_action = plan.model_dump_json()
        assert saved_action(parent.timeline_action) == plan
        assert not await db.scalar(select(PlanMoveReceiptRow))


@pytest.mark.parametrize("historical", [True, False])
async def test_move_contract_preserves_the_reviewed_bytes_and_one_effect(
    scene: Scenario, historical: bool
) -> None:
    from dante.modules.chat.actions import instance_button, saved_action

    s = scene
    await seed(s)
    plan, basis = await offer(s)
    assert plan.for_reader(1) is plan
    assert "scope" not in plan.model_dump()
    assert "require_free" not in plan.model_dump()
    upgraded = plan.for_reader(2)
    assert upgraded.for_reader(2) is upgraded
    assert upgraded.scope == "single"
    assert upgraded.require_free is True
    with pytest.raises(ValueError, match="lossy_move_downgrade"):
        upgraded.for_reader(1)
    for invalid in (
        dict(plan.model_dump(), scope=None),
        dict(upgraded.model_dump(), method=plan.method),
        dict(upgraded.model_dump(), scope="following"),
        dict(upgraded.model_dump(), require_free=False),
        dict(upgraded.model_dump(), require_free=1),
        *(
            {k: v for k, v in upgraded.model_dump().items() if k != missing}
            for missing in ("scope", "require_free")
        ),
    ):
        with pytest.raises(ValidationError):
            move.Offer.model_validate(invalid)
    accepted, other = (plan, upgraded) if historical else (upgraded, plan)
    async with s.factory.begin() as db:
        parent = await db.get(ChatTurnRow, s.origin.turn)
        assert parent
        parent.timeline_action = accepted.model_dump_json()
        assert instance_button(parent, plan.session, basis.revision)
        assert saved_action(parent.timeline_action) == accepted
        following = await personal_day(db, s.ctx, NEXT)
    result = await accept(s, basis)
    assert result == await accept(s, basis)
    async with s.factory.begin() as db:
        other_day = await personal_day(db, s.ctx, NEXT)
        changed = await personal_day(db, s.ctx, DAY)
        assert following
        assert other_day
        assert other_day.occupied == following.occupied
        assert changed
        (placed,) = changed.occupied
        assert (placed.occurrence, placed.schedule, placed.state) == (
            plan.source.occurrence,
            plan.source.schedule,
            result.result,
        )
        assert await receipt.lookup(db, s.ctx, basis.turn, accepted.model_dump_json()) == result
        with pytest.raises(ProtectedPlanError):
            await receipt.lookup(db, s.ctx, basis.turn, other.model_dump_json())
        assert len((await db.scalars(select(PlanMoveReceiptRow))).all()) == 1


@pytest.mark.parametrize("withdraw", [False, True])
async def test_retired_chat_keeps_only_original_move_notice_and_late_charge(
    provisioned_database: Any,
    alembic_config: Config,
    monkeypatch: pytest.MonkeyPatch,
    withdraw: bool,
) -> None:
    from tooling.receipt_partition import capture

    from dante.modules.chat import billing, retrieval
    from dante.modules.intelligence import home_gateway as gateway
    from dante.modules.intelligence.adapters.outbound.model import home
    from dante.modules.intelligence.application.automation import (
        Budget,
        Cause,
        History,
        Node,
        RuleBook,
        assess,
    )
    from dante.modules.intelligence.application.exposure import Kind, Proof
    from dante.modules.temporal.personal_plan import ProtectedPlanError
    from dante.platform.database.mappings.billing import ChatChargeProofRow
    from dante.platform.database.mappings.chat import ChatAttemptRow

    await asyncio.to_thread(command.upgrade, alembic_config, "20261223_217")
    async with owner_scene(provisioned_database, monkeypatch, historical_turn=True) as s:
        account = s.ctx.principal.account_ref
        plan, basis, first = await _historical_commit(s)
        assert first.notice == "PENDING"
        book = RuleBook()

        def install(revision: int, enabled: bool) -> None:
            book.publish(
                revision=revision,
                rules=frozenset({"move", "suggestion"}),
                aliases=(),
                ingress=frozenset({(Cause.USER_COMMAND, "move")}),
                edges=frozenset({("move", "committed", "suggestion")}) if enabled else frozenset(),
                maximum=Budget(3, 3, 4, 4, 4, 0, 0, 0, 0),
            )

        install(2, True)
        pinned = book.active
        async with s.factory.begin() as db:
            row = await db.scalar(select(PlanMoveReceiptRow))
            assert row
            assert row.due_before
            chain = History(
                plan.proposal,
                Cause.USER_COMMAND,
                (Node(plan.proposal, row.result_state, None, "move", "command"),),
                Budget(1, 0, 1, 1, 1, 0, 0, 0, 0),
                row.due_before,
                True,
                True,
            )
            at = row.committed_at

        def expansion() -> str:
            return assess(
                pinned,
                book.active,
                chain,
                "suggestion",
                "committed",
                Budget(1, 1, 1, 1, 1, 0, 0, 0, 0),
                at,
            )

        assert expansion() == "ELIGIBLE"

        # A separate unresolved invocation belongs to the same conversation.
        # The native confirmation itself has no model charge.
        attempt, invocation, earlier = uuid7(), uuid7(), uuid7()
        old, *replacement = gateway.catalogue()
        with s.admin() as conn:
            conn.execute(
                """INSERT INTO dante.chat_turn
                (turn_ref,chat_ref,request_ref,question,status,model,reserved,charge,
                created_at,finished_at,request_language)
                VALUES (%s,%s,%s,'retiredpassage','unknown',%s,10,10,
                        now()-interval '2 days',now()-interval '1 day','it')""",
                (earlier, plan.conversation, uuid7(), old.model),
            )
            conn.execute(
                """INSERT INTO dante.chat_attempt
                (attempt_ref,turn_ref,invocation_ref,ordinal,policy,strategy,route,model,tariff,reserved,created_at,outcome,charge,finished_at)
                VALUES (%s,%s,%s,1,%s,'dialogue',%s,%s,%s,10,
                        now()-interval '2 days','unknown',10,now()-interval '1 day')""",
                (
                    attempt,
                    earlier,
                    invocation,
                    old.policy,
                    old.digest,
                    old.model,
                    old.tariff.version,
                ),
            )
        async with s.factory.begin() as db:
            await change(
                db,
                account,
                ChatChange(id=s.chat, action="delete", revision=basis.revision, turn=s.origin.turn),
            )
            if withdraw:
                stopped = await receipt.settle(db, s.ctx, 3600, first.operation, withdraw=True)
                assert stopped.notice == "WITHDRAWN"

        install(3, False)
        assert expansion() == "EDGE_DENIED"
        monkeypatch.setattr(gateway, "catalogue", lambda: tuple(replacement))

        async def forbidden(*args: Any, **kwargs: Any) -> None:
            pytest.fail("a retired conversation reached model transport")

        monkeypatch.setattr(home, "exchange", forbidden)
        await s.factory.kw["bind"].dispose()
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
        with s.admin() as conn:
            conn.autocommit = True
            conn.execute("SET statement_timeout='30s'")
            conn.execute("REINDEX INDEX CONCURRENTLY dante.ix_chat_dialogue_lexical")

        proof = Proof("owner", str(account), "late", attempt, Kind.FINAL, 6)

        async def charge(ref: UUID) -> int:
            async with s.factory.begin() as db:
                return await billing.reconcile(db, account, ref, proof)

        with pytest.raises(ValueError, match="unmatched_attempt"):
            await charge(uuid7())
        # Exercise both sides of the committed boundary on the same migrated row.
        # An inverted database clock must never be treated as a successful retry.
        instant = at - timedelta.resolution

        async def recovery_clock(db: object) -> datetime:
            return instant

        monkeypatch.setattr(receipt, "now", recovery_clock)
        snapshot = await capture(s.factory, account, s.ctx.self_person_ref)
        if withdraw:
            assert not await receipt.recover(s.factory, s.ctx, 3600)
        else:
            with pytest.raises(ProtectedPlanError):
                await receipt.recover(s.factory, s.ctx, 3600)
        assert await capture(s.factory, account, s.ctx.self_person_ref) == snapshot
        instant = at
        old_delivery, current, paid = await asyncio.gather(
            receipt.publish_requested(s.factory, s.ctx, 3600, basis.turn),
            receipt.recover(s.factory, s.ctx, 3600),
            charge(invocation),
        )
        assert old_delivery is None
        assert len(current) <= int(not withdraw)
        assert paid == await charge(invocation) == 6
        assert not await receipt.recover(s.factory, s.ctx, 3600)
        async with s.factory.begin() as db:
            recalled = await receipt.lookup(db, s.ctx, basis.turn, plan.model_dump_json())
            assert recalled
            assert recalled.result == first.result
            assert recalled.notice == ("WITHDRAWN" if withdraw else "PUBLISHED")
            assert len(await receipt.cards(db, s.ctx, 3600)) == int(not withdraw)
            for ref in (s.origin.turn, earlier):
                with pytest.raises(ProblemError, match="conflict"):
                    await retrieval.capture(db, account, s.chat, plan.conversation, ref)
                retired = await db.get(ChatTurnRow, ref)
                assert retired
                assert (
                    retired.status,
                    retired.question,
                    retired.answer,
                    retired.timeline_action,
                ) == ("deleted", "", None, None)
            (entry,) = (await db.scalars(select(ChatAttemptRow))).all()
            assert (
                entry.attempt_ref,
                entry.invocation_ref,
                entry.turn_ref,
                entry.route,
                entry.charge,
            ) == (attempt, invocation, earlier, old.digest, 6)
            (movement,) = (await db.scalars(select(ChatChargeProofRow))).all()
            assert (movement.attempt_ref, movement.confirmed) == (attempt, 6)
        assert expansion() == "EDGE_DENIED"
        with s.admin() as conn:
            assert conn.execute("""SELECT (SELECT count(*) FROM dante.schedule_revision_operation),
                (SELECT count(*) FROM dante.plan_move_receipt),
                (SELECT count(*) FROM dante.private_watch),
                (SELECT count(*) FROM dante.attention_entry)""").fetchone() == (1, 1, 0, 0)


@pytest.mark.parametrize(
    ("title", "offset"), [("Inglese", 0), ("Inglese", 1), ("Inglese avanzato", 0)]
)
async def test_move_preview_requires_a_unique_daily_subject_at_a_free_destination(
    scene: Scenario,
    title: str,
    offset: int,
) -> None:
    s = scene
    await seed(s)
    start = TARGET + timedelta(days=offset, hours=4)
    await TemporalAuthoringApplication(s.factory).create_activity(
        self_person_ref=s.ctx.self_person_ref,
        operation_id="independent:competing-subject",
        title=title,
        placement=NamedZoneLocalIntervalPlacement(start, start + timedelta(minutes=30), ZONE),
    )
    async with s.factory.begin() as db:
        initial = [await personal_day(db, s.ctx, day) for day in (DAY, NEXT)]
        assert all(initial)
    if title == "Inglese" and offset == 0:
        from dante.modules.chat.timeline_checks import RefusalError

        with pytest.raises(RefusalError, match="No unique match"):
            await offer(s)
    else:
        plan, _ = await offer(s)
        assert plan.start == TARGET
        assert plan.source.start.date() == DAY
        assert plan.title == "Inglese"
    async with s.factory.begin() as db:
        assert [await personal_day(db, s.ctx, day) for day in (DAY, NEXT)] == initial
        assert not await db.scalar(select(PlanMoveReceiptRow))
        assert not await receipt.cards(db, s.ctx, 3600)


async def test_agenda_read_rejects_a_grant_from_the_future(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import tzinfo

    from dante.modules.chat import access

    start = datetime.now(UTC)

    class FutureAdmission:
        @staticmethod
        def now(tz: tzinfo | None = None) -> datetime:
            return (start + timedelta(minutes=5)).astimezone(tz)

    msg = ChatSend(id=uuid4(), request=uuid4(), question=f"Agenda {DAY}")
    with monkeypatch.context() as clock:
        clock.setattr(access, "datetime", FutureAdmission)
        with pytest.raises(ProblemError, match="session") as exc:
            async with scene.factory.begin() as db:
                await admit(db, scene.ctx.principal, msg, 3600, identity=scene.ctx)
        assert exc.value.status == 403
    async with scene.factory.begin() as db:
        result, job = await admit(db, scene.ctx.principal, msg, 3600, identity=scene.ctx)
        assert job is None
        assert result.turn
