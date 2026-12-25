"""Authenticated delivery. Only an explicit manual probe may also reach OpenAI."""

from decimal import Decimal
from pathlib import Path
from uuid import uuid7

import httpx2
import pytest
from sqlalchemy import select
from tests.integration.database.chat_delivery_support import (
    QUESTION,
    clients,
    lose_response,
    replay_dialogue,
)
from tests.integration.database.watch_support import Scenario
from tests.integration.database.watch_support import scene as scene

from dante.auth.sessions import CSRF_HEADER_NAME
from dante.modules.chat.contracts import ChatReceipt, ChatSend
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import ChatRequest, ChatResponse
from dante.modules.memory.api import MemoryPage
from dante.modules.memory.rules import DeclarationControl, FieldChange, MemoryChange
from dante.platform.database.mappings.chat import ChatAttemptRow, ChatTurnRow, MemoryReceiptRow

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


async def profile(client: httpx2.AsyncClient) -> MemoryPage:
    response = await client.post("memory/list", json={"scope": "personal"})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    return MemoryPage.model_validate(response.json())


async def test_lost_confirmation_and_profile_correction_preserve_only_current_preference(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unexpected(*args: object) -> None:
        raise AssertionError("local memory must not call the model")

    monkeypatch.setattr(home, "exchange", unexpected)
    target = uuid7()
    with scene.admin() as conn:
        conn.execute("INSERT INTO dante.activity VALUES (%s)", (target,))
        conn.execute(
            "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
            (target, scene.ctx.self_person_ref, "Inglese"),
        )
    chat = uuid7()

    async with clients(scene) as (a, b):
        seed = ChatSend(
            id=chat, request=uuid7(), question="Per Inglese preferisco 45 minuti la mattina"
        )
        start = await a.post("chat/send", json=seed.model_dump(mode="json"))
        assert start.status_code == 200
        head = ChatReceipt.model_validate(start.json()).turn
        assert head
        initial = await profile(b)
        remove = ChatSend(
            id=chat,
            request=uuid7(),
            parent=head,
            head=head,
            question="Per Inglese la mattina non è più la mia preferenza",
        )
        prompt = await a.post("chat/send", json=remove.model_dump(mode="json"))
        assert prompt.status_code == 200
        parent = ChatReceipt.model_validate(prompt.json()).turn
        assert parent
        preview = await a.post("chat/window", json={"id": str(chat)})
        assert "Confermi" in preview.json()["turns"][-1]["answer"]
        before = await profile(b)
        assert before == await profile(a)
        assert before.revision
        assert before.revision != initial.revision
        assert before.generation == initial.generation
        assert before.entries == initial.entries
        (entry,) = before.entries
        assert entry.target == target
        assert {f.dimension: f.minutes or f.period for f in entry.fields} == {
            "minutes": 45,
            "period": "morning",
        }
        decision = ChatSend(
            id=chat, request=uuid7(), head=parent, parent=parent, question="Confermo"
        )
        body = decision.model_dump(mode="json")
        wrong_session = await a.post(
            "chat/send", json=body, headers={CSRF_HEADER_NAME: b.headers[CSRF_HEADER_NAME]}
        )
        assert wrong_session.status_code == 403
        assert await profile(b) == before
        await lose_response(a, "chat/send", body)
        stale = MemoryChange(
            request=uuid7(),
            expected=before.revision,
            target=target,
            action="EDIT",
            zone="Europe/Rome",
            changes=(
                FieldChange(weekly=False, dimension="period", operation="SET", period="evening"),
            ),
        )
        refused = await b.post(
            "memory/change", json=stale.model_dump(mode="json", exclude_unset=True)
        )
        assert refused.status_code == 409
        assert refused.json()["code"] == "memory.conflict"
        current = await profile(b)
        assert current.revision != before.revision
        assert [f.minutes for f in current.entries[0].fields] == [45]
        correction = stale.model_copy(update={"request": uuid7(), "expected": current.revision})
        payload = correction.model_dump(mode="json", exclude_unset=True)
        await lose_response(b, "memory/change", payload)
        latest = await profile(a)
        assert latest.revision != current.revision
        assert {f.dimension: f.minutes or f.period for f in latest.entries[0].fields} == {
            "minutes": 45,
            "period": "evening",
        }

        # Home first looks up a lost request by opaque references, before
        # any possible explicit retry. The old result carries no field values.
        recovered = await a.post(
            "chat/outcome", json={"id": str(chat), "request": str(decision.request)}
        )
        assert recovered.status_code == 200
        outcome = recovered.json()
        assert outcome["sync"] == ["memory"]
        (part,) = outcome["parts"]
        assert part["kind"] == "memory"
        assert part["result"] == "corrected"
        assert part["controlled_ref"] is None
        assert "Inglese" not in recovered.text
        assert "morning" not in recovered.text
        assert "evening" not in recovered.text
        old = await a.post("chat/send", json=body)
        assert old.status_code == 200
        assert old.headers["X-Dante-Chat-Sync"] == "memory"
        original = ChatReceipt.model_validate(old.json())
        assert original.turn
        assert original.state == "completed"
        assert outcome["turn"] == str(original.turn)
        assert old.json() == original.model_dump(mode="json")
        assert "Inglese" not in old.text
        mismatch = await a.post("chat/send", json={**body, "question": "No"})
        assert mismatch.status_code == 409
        replay = await b.post("memory/change", json=payload)
        assert replay.status_code == 200
        assert replay.json() == {
            "applied": str(latest.revision),
            "current": str(latest.revision),
            "replay": True,
        }
        other = correction.model_copy(
            update={
                "changes": (
                    FieldChange(
                        weekly=False, dimension="period", operation="SET", period="morning"
                    ),
                )
            }
        )
        assert (
            await b.post("memory/change", json=other.model_dump(mode="json", exclude_unset=True))
        ).status_code == 409
        assert await profile(a) == latest
        assert await profile(b) == latest
        async with scene.factory.begin() as db:
            receipts = list(
                await db.scalars(
                    select(MemoryReceiptRow)
                    .where(MemoryReceiptRow.account_ref == scene.ctx.principal.account_ref)
                    .order_by(MemoryReceiptRow.generation)
                )
            )
            assert [r.revision for r in receipts] == [
                initial.revision,
                current.revision,
                latest.revision,
            ]
            assert [r.request_ref for r in receipts] == [head, original.turn, correction.request]
            (actual,) = await db.scalars(
                select(ChatTurnRow).where(ChatTurnRow.request_ref == decision.request)
            )
            assert actual.turn_ref == original.turn
            assert not await db.scalar(select(ChatAttemptRow))


async def test_profile_draft_cannot_overwrite_chat_time_or_restore_a_removed_statement(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected(*args: object) -> None:
        raise AssertionError("a profile conflict cannot dispatch the model")

    monkeypatch.setattr(home, "exchange", unexpected)
    async with clients(scene) as (a, b):

        async def change_in_chat(hour: int) -> None:
            send = ChatSend(id=uuid7(), request=uuid7(), question=f"In ufficio pranzo alle {hour}")
            response = await a.post("chat/send", json=send.model_dump(mode="json"))
            assert response.status_code == 200
            assert response.headers["X-Dante-Chat-Sync"] == "memory"
            assert ChatReceipt.model_validate(response.json()).state == "completed"

        await change_in_chat(12)
        initial = await profile(b)
        assert initial.declarations
        assert initial.revision
        assert [v.minute for v in initial.declarations.items] == [720]
        draft = MemoryChange(
            request=uuid7(),
            expected=initial.revision,
            zone=initial.zone,
            action="DECLARATION",
            control=DeclarationControl(operation="CORRECT", situation="office", minute=795),
        )

        await change_in_chat(14)
        # The editor submits before seeing the second hint. The conflict
        # itself must not disclose what changed or grant a fresh revision.
        stale = draft.model_dump(mode="json", exclude_unset=True)
        refused = await b.post("memory/change", json=stale)
        assert refused.status_code == 409
        assert refused.json()["code"] == "memory.conflict"
        assert not any(
            token in refused.text for token in ("office", "pranzo", "13:15", "14:00", "minute")
        )
        current = await profile(b)
        assert current.declarations
        assert current.revision != initial.revision
        assert str(current.revision) not in refused.text
        (item,) = current.declarations.items
        assert (item.habit, item.condition, item.minute) == ("lunch", "office", 840)
        assert await profile(a) == current

        remove = MemoryChange(
            request=uuid7(),
            expected=current.revision,
            zone=current.zone,
            action="DECLARATION",
            confirm_erasure=True,
            control=DeclarationControl(operation="REMOVE", situation="office"),
        )
        deleted = await a.post(
            "memory/change", json=remove.model_dump(mode="json", exclude_unset=True)
        )
        assert deleted.status_code == 200
        assert (await b.post("memory/change", json=stale)).status_code == 409
        final = await profile(b)
        assert final.revision != current.revision
        assert final.declarations
        assert not final.declarations.items
        assert await profile(a) == final
        async with scene.factory.begin() as db:
            assert not await db.scalar(select(ChatAttemptRow))
            assert not await db.scalar(
                select(MemoryReceiptRow).where(MemoryReceiptRow.request_ref == draft.request)
            )


async def exchange_turn(
    client: httpx2.AsyncClient, q: ChatSend, *, changed: bool = False
) -> tuple[ChatReceipt, str]:
    response = await client.post("chat/send", json=q.model_dump(mode="json"))
    assert response.status_code == 200, response.text
    receipt = ChatReceipt.model_validate(response.json())
    assert receipt.state == "completed"
    assert receipt.timeline_changed == changed
    page = await client.post("chat/window", json={"id": str(q.id)})
    assert page.status_code == 200
    row = page.json()["turns"][-1]
    assert row["id"] == str(receipt.turn)
    return receipt, str(row["answer"])


def message(question: str, prior: ChatReceipt | None = None) -> ChatSend:
    head = prior.turn if prior else None
    return ChatSend(
        id=prior.id if prior else uuid7(),
        request=uuid7(),
        question=question,
        head=head,
        parent=head,
    )


async def test_one_off_duration_replaces_only_the_open_preview_and_requires_new_consent(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    async with clients(scene) as (a, b):
        series, _ = await exchange_turn(
            a, message("Crea routine Piano ogni giorno da 2090-03-08 alle 11 per 3 volte")
        )
        await exchange_turn(a, message("Confermo serie", series), changed=True)
        seed, _ = await exchange_turn(
            a, message("Crea attività Inglese il 2090-03-06 alle 10 per 45 minuti")
        )
        await exchange_turn(a, message("Confermo", seed), changed=True)
        await exchange_turn(a, message("Per Inglese preferisco 45 minuti la mattina"))
        before = await profile(b)
        assert [f.minutes for e in before.entries for f in e.fields if f.minutes] == [45]
        agenda = "Cosa ho il 2090-03-07?"
        _, previous = await exchange_turn(a, message(agenda))
        series_day = "Cosa ho il 2090-03-08?"
        _, recurring = await exchange_turn(a, message(series_day))
        assert "Piano" in recurring
        assert "Inglese" not in previous
        original, text = await exchange_turn(
            a, message("Crea attività Inglese il 2090-03-07 alle 10 per 45 minuti")
        )
        assert "10:00-10:45" in text
        stale = message("Confermo", original)
        correction = message("Anzi 30, solo questa volta", original)
        payload = correction.model_dump(mode="json")
        await lose_response(a, "chat/send", payload)
        revised, text = await exchange_turn(a, correction)
        assert revised.turn != original.turn
        assert "Anteprima" in text
        assert "10:00-10:30" in text
        assert "30 min" in text
        assert "Confermo" in text
        assert (
            await a.post("chat/send", json={**payload, "question": "Anzi 20, solo questa volta"})
        ).status_code == 409
        assert (await b.post("chat/send", json=stale.model_dump(mode="json"))).status_code == 409
        assert (await exchange_turn(a, message(agenda)))[1] == previous
        assert await profile(b) == before

        approve = message("Confermo", revised)
        accepted, _ = await exchange_turn(a, approve, changed=True)
        replay, _ = await exchange_turn(a, approve, changed=True)
        assert replay == accepted
        _, after = await exchange_turn(a, message(agenda))
        assert after.count("Inglese") == 1
        assert "10:00-10:30" in after
        assert "10:00-10:45" not in after
        assert (await exchange_turn(a, message(series_day)))[1] == recurring
        assert "10:00-10:45" in (await exchange_turn(a, message("Cosa ho il 2090-03-06?")))[1]
        assert await profile(b) == before
        async with scene.factory.begin() as db:
            assert not await db.scalar(select(ChatAttemptRow))
            turns = (
                await db.scalars(
                    select(ChatTurnRow).where(ChatTurnRow.request_ref == correction.request)
                )
            ).all()
            assert [r.turn_ref for r in turns] == [revised.turn]


async def test_one_off_duration_cannot_rebind_another_session_zone_or_operation(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    async with clients(scene) as (a, b):
        preview = "Create event Workshop 2090-03-07 at 10 for 45 minutes"
        for reason in ("session", "zone", "series", "simulation", "applied"):
            question = {
                "series": "Crea routine Piano ogni giorno da 2090-03-07 alle 11 per 3 volte",
                "simulation": "Preview " + preview,
            }.get(reason, preview)
            first, answer = await exchange_turn(a, message(question))
            if reason == "simulation":
                assert "Simulazione" in answer
            elif reason == "series":
                assert "Confermo serie" in answer
            else:
                assert "10:00-10:45" in answer
            if reason == "applied":
                first, _ = await exchange_turn(a, message("Confermo", first), changed=True)
            edit = message("Actually 30 minutes, just this once", first)
            if reason == "zone":
                edit = edit.model_copy(update={"view_zone_id": "America/New_York"})
            rejected, answer = await exchange_turn(b if reason == "session" else a, edit)
            assert "Nessuna proposta valida" in answer
            assert "Workshop" not in answer
            _, answer = await exchange_turn(a, message("Confermo", rejected))
            assert "Nessuna proposta" in answer
        _, agenda = await exchange_turn(a, message("Cosa ho il 2090-03-07?"))
        assert agenda.count("Workshop") == 1
        assert "10:00-10:45" in agenda
        assert "Piano" not in agenda


async def test_one_off_duration_checks_occupancy_again_at_revision_and_confirmation(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    async with clients(scene) as (a, b):
        first, _ = await exchange_turn(
            a, message("Crea evento Lettura il 2090-03-07 alle 10 per 45 minuti")
        )
        other, _ = await exchange_turn(
            b, message("Crea attività Musica il 2090-03-07 alle 11 per 30 minuti")
        )
        await exchange_turn(b, message("Confermo", other), changed=True)
        blocked, answer = await exchange_turn(
            a, message("Anzi 75 minuti, solo questa volta", first)
        )
        assert "occupato" in answer
        assert "Nessuna proposta" in (await exchange_turn(a, message("Confermo", blocked)))[1]
        first, _ = await exchange_turn(
            a, message("Crea evento Lettura il 2090-03-07 alle 10 per 45 minuti")
        )
        edit = message("Actually 60 minutes, just this once", first)
        edit = edit.model_copy(update={"language": "en"})
        revised, answer = await exchange_turn(a, edit)
        assert "Preview" in answer
        assert "10:00-11:00" in answer
        other, _ = await exchange_turn(
            b, message("Crea evento Pausa il 2090-03-07 alle 10:50 per 10 minuti")
        )
        await exchange_turn(b, message("Confermo", other), changed=True)
        _, answer = await exchange_turn(a, message("Confermo", revised))
        assert "occupato" in answer
        _, agenda = await exchange_turn(a, message("Cosa ho il 2090-03-07?"))
        assert "Lettura" not in agenda
        assert "Musica" in agenda
        assert "Pausa" in agenda


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "transport_mode" not in metafunc.fixturenames:
        return
    modes = ["simulated"]
    if metafunc.config.getoption("--home-delivery-openai-usd", default=None) == "0.10":
        modes.append("openai")
    metafunc.parametrize("transport_mode", modes)


async def test_dialogue_after_personal_write_replays_without_another_dispatch(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    transport_mode: str,
) -> None:
    packets: list[ChatRequest] = []
    actual = home.exchange

    async def exchange(packet: ChatRequest) -> ChatResponse:
        # No fallback dispatch, private history, free-form input or unbounded cost.
        if packets or home.payload(packet)["input"] != [{"role": "user", "content": QUESTION}]:
            pytest.fail("unexpected second dispatch or unapproved context")
        if home.rate(packet.model).ceiling(home.INPUT, home.OUTPUT) > Decimal("0.10"):
            pytest.fail("unapproved Home estimate")
        packets.append(packet)
        if transport_mode == "openai":
            return await actual(packet)
        return home.parse_response(
            {
                "model": packet.model,
                "service_tier": "default",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "Viola"}],
                    }
                ],
                "usage": {
                    "input_tokens": 60,
                    "output_tokens": 30,
                    "total_tokens": 90,
                    "input_tokens_details": {"cached_tokens": 0},
                    "output_tokens_details": {"reasoning_tokens": 2},
                },
            },
            packet.model,
        )

    monkeypatch.setattr(home, "exchange", exchange)
    if transport_mode == "openai":
        key = Path.home() / ".config/dante/secrets/openai-api-key"
        monkeypatch.setenv("DANTE_UAT_CHAT_KEY_FILE", str(key))
    else:
        monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    async with clients(scene) as (a, b):
        first = ChatSend(id=uuid7(), request=uuid7(), question="In ufficio pranzo alle 12")
        resp = await a.post("chat/send", json=first.model_dump(mode="json"))
        assert resp.status_code == 200
        head = ChatReceipt.model_validate(resp.json()).turn
        assert head
        saved = await profile(b)
        assert saved.declarations
        assert [x.minute for x in saved.declarations.items] == [720]
        assert not packets
        # No local ticket, title or revised duration may enter a later dialogue.
        proposal, _ = await exchange_turn(
            a,
            message(
                "Crea evento Laboratorio il 2090-03-07 alle 10 per 45 minuti",
                ChatReceipt.model_validate(resp.json()),
            ),
        )
        revised, answer = await exchange_turn(a, message("Anzi 30, solo questa volta", proposal))
        assert "10:00-10:30" in answer
        assert revised.turn
        assert not packets
        september, _ = await exchange_turn(a, message("Quanto ho fatto a settembre 2026?", revised))
        october, total = await exchange_turn(a, message("Correggi il totale a ottobre", september))
        assert "2026-10" in total
        assert october.turn
        assert not packets
        attempt = await replay_dialogue(scene, a, first.id, october.turn)
        if transport_mode == "openai":
            print(  # noqa: T201 - manual probe metrics only
                "HOME_DELIVERY",
                attempt.model,
                attempt.input_tokens,
                attempt.output_tokens,
                attempt.charge,
            )
        (packet,) = packets
        assert [m.content for m in packet.messages if m.role == "user"] == [QUESTION]
        assert "pranzo" not in str(packet).lower()
        assert await profile(b) == saved
