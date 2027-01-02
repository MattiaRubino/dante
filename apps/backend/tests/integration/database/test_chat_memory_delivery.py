"""Authenticated delivery. Only an explicit manual probe may also reach OpenAI."""

import json
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid7

import httpx2
import pytest
from sqlalchemy import select
from tests.integration.database.chat_delivery_support import (
    DIALOGUE_PROBES,
    STRUCTURED_PROBES,
    clients,
    clients_with_engine,
    lose_response,
    replay_dialogue,
)
from tests.integration.database.watch_support import Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene

from dante.auth.sessions import CSRF_HEADER_NAME, SESSION_COOKIE_NAME
from dante.modules.chat.contracts import ChatReceipt, ChatSend
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import ChatRequest, ChatResponse
from dante.modules.memory.api import MemoryPage
from dante.modules.memory.rules import DeclarationControl, FieldChange, MemoryChange
from dante.modules.watches.authority import now as database_clock
from dante.platform.database.mappings.chat import ChatAttemptRow, ChatTurnRow, MemoryReceiptRow

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


async def profile(client: httpx2.AsyncClient) -> MemoryPage:
    response = await client.post("memory/list", json={"scope": "personal"})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    return MemoryPage.model_validate(response.json())


async def test_private_surfaces_reauthorize_after_logout_and_owner_change(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads = {
        "chat/library": {},
        "memory/list": {"scope": "personal"},
        "memory/health/permission": {"purpose": "health_proposals"},
        "notifications/list": {"section": "notifications"},
        "notifications/badge": {},
        "suggestions/preferences?topic=courses": {},
        "suggestions/visit?topic=interests": {},
    }

    async def read_all(client: httpx2.AsyncClient, status: int, chat: UUID | None) -> None:
        for path, body in reads.items():
            reply = await client.post(path, json=body)
            assert reply.status_code == status, path
            assert reply.headers["cache-control"] == "no-store", path
            assert reply.headers["x-request-id"], path
            if chat is not None and path == "chat/library":
                assert [item["id"] for item in reply.json()["items"]] == [str(chat)]
            if status != 200:
                assert reply.headers["content-type"].startswith("application/problem+json")
                assert str(scene.chat) not in reply.text

    async with clients(scene) as (first, second):
        await read_all(first, 200, scene.chat)
        invalid = await first.post("notifications/list", json={"section": "unknown"})
        assert invalid.status_code == 422
        assert invalid.headers["cache-control"] == "no-store"
        previous = first.cookies[SESSION_COOKIE_NAME]
        logout = await first.delete("auth/session")
        assert logout.status_code == 204
        assert logout.headers["cache-control"] == "no-store"
        first.cookies.clear()
        first.cookies.set(SESSION_COOKIE_NAME, previous)
        await read_all(first, 401, None)
        await read_all(second, 200, scene.chat)
        basis = await profile(second)
        change = MemoryChange(
            request=uuid7(), expected=basis.revision, zone=basis.zone, action="SUMMARIES_ON"
        ).model_dump(mode="json", exclude_unset=True)
        applied = await second.post("memory/change", json=change)
        assert applied.status_code == 200
        receipt = await second.post("memory/change/receipt", json=change)
        assert receipt.status_code == 200
        assert applied.json()["replay"] is False
        assert receipt.json() == {**applied.json(), "replay": True}

        async with owner_scene(scene.db, monkeypatch) as other, clients(other) as (new, _):
            assert other.chat != scene.chat
            # Reuse the original client, application and database pool.
            first.cookies.clear()
            first.cookies.set(SESSION_COOKIE_NAME, new.cookies[SESSION_COOKIE_NAME])
            bootstrap = await first.get("auth/session")
            assert bootstrap.status_code == 200
            first.headers[CSRF_HEADER_NAME] = bootstrap.json()["csrf_token"]
            await read_all(first, 200, other.chat)
            before = await profile(first)
            errors = []
            for request in (change["request"], str(uuid7())):
                denied = await first.post(
                    "memory/change/receipt", json={**change, "request": request}
                )
                assert denied.status_code == 409
                assert denied.headers["cache-control"] == "no-store"
                failure = denied.json()
                assert failure.pop("request_id") == denied.headers["x-request-id"]
                assert failure["code"] == "memory.conflict"
                errors.append(failure)
            assert errors[0] == errors[1]
            assert await profile(first) == before
            assert (
                await second.post("memory/change/receipt", json=change)
            ).json() == receipt.json()
            original = (await second.post("chat/library", json={})).json()
            missing = uuid7()
            for query in ("", "Agenda"):
                for key in (scene.chat, missing):
                    reply = await first.post(
                        "chat/library", json={"within": str(key), "query": query}
                    )
                    assert reply.status_code == 200
                    assert reply.json() == {"items": [], "more": False}
                    assert reply.headers["cache-control"] == "no-store"
            for path, fields in (
                ("window", {"branch": str(scene.origin.turn)}),
                ("outcome", {"request": str(scene.origin.request), "include_current": True}),
                ("change", {"turn": str(scene.origin.turn), "action": "read"}),
            ):
                failures = []
                for key in (scene.chat, missing):
                    reply = await first.post("chat/" + path, json={"id": str(key), **fields})
                    assert reply.status_code == 404
                    assert reply.headers["cache-control"] == "no-store"
                    body = reply.json()
                    assert body.pop("request_id") == reply.headers["x-request-id"]
                    assert body["code"] == "chat.missing"
                    failures.append(body)
                assert failures[0] == failures[1]
            # The rejected acknowledgement cannot mark the first owner's chat as read.
            assert (await second.post("chat/library", json={})).json() == original


@pytest.mark.parametrize("language", ["it", "en"])
async def test_personal_predicate_routing_with_qualified_destination(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    from unittest.mock import AsyncMock

    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.application.interpretation_profiles import Profile

    transport = AsyncMock(side_effect=AssertionError("unexpected personal dispatch"))
    monkeypatch.setattr(home, "exchange", transport)
    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    route = home_gateway.interpretation(Profile.MEMORY, language)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", route.digest)
    it = language == "it"
    title = "Incisione" if it else "Etching"
    competitor = title + (" io" if it else " my sister says")
    target = uuid7()
    with scene.admin() as conn:
        for ref, name in ((target, title), (uuid7(), competitor)):
            conn.execute("INSERT INTO dante.activity VALUES (%s)", (ref,))
            conn.execute(
                "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
                (ref, scene.ctx.self_person_ref, name),
            )

    async with clients(scene) as (client, other):
        before = await profile(other)
        for text in (
            "Per Incisione mia sorella dice che io preferisco la sera"
            if it
            else "For Etching my sister says I prefer mornings",
            "Preferirei dedicare 35 minuti a Incisione se possibile"
            if it
            else "I might prefer to spend 35 minutes on Etching if possible",
            "Grazie, e memorizza la mia taglia quando te la confermo"
            if it
            else "Thanks, and please remember my preferred material is linen",
            "Non salvare il mio indirizzo se cambio casa"
            if it
            else "Please do not store my postcode",
            "Tieni a mente il mio soprannome" if it else "Keep my nickname in memory",
            "Per Incisione la sera questa settimana io preferisco la mattina"
            if it
            else "For Etching in the evening this week I prefer mornings",
            "Per Incisione la sera questa settimana preferisco 47 minuti solo se non lavoro"
            if it
            else "For Etching in the evening this week I prefer 47 minutes only if free",
            "Per Incisione la sera io preferisco la mattina"
            if it
            else "For Etching in the evening I prefer mornings",
        ):
            q = message(text).model_copy(update={"language": language})
            result = await exchange_turn(client, q)
            assert result == await exchange_turn(client, q)
            assert await profile(other) == before

        limit = (
            "Tieni fuori dalla memoria il prossimo messaggio"
            if it
            else "Please leave my next message out of memory"
        )
        first, answer = await exchange_turn(
            client, message(limit).model_copy(update={"language": language})
        )
        assert not answer
        protected = (
            "Preferisco dedicare 35 minuti a Incisione"
            if it
            else "I prefer to spend 35 minutes on Etching"
        )
        hidden = message(protected, first).model_copy(update={"language": language})
        receipt, answer = await exchange_turn(client, hidden)
        assert not answer
        assert (receipt, answer) == await exchange_turn(client, hidden)
        assert await profile(other) == before

        direct = (
            "Per Incisione io preferisco 47 minuti"
            if it
            else "For Etching I usually prefer 47 minutes"
        )
        q = message(direct, receipt).model_copy(update={"language": language})
        result = await exchange_turn(client, q)
        assert result == await exchange_turn(client, q)
        after = await profile(other)
        assert after.generation == before.generation + 1
        (entry,) = after.entries
        assert entry.target == target
        (field,) = entry.fields
        assert field.minutes == 47
    transport.assert_not_awaited()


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


async def group_control(
    client: httpx2.AsyncClient, page: MemoryPage, control: DeclarationControl
) -> MemoryPage:
    command = MemoryChange(
        request=uuid7(),
        expected=page.revision,
        zone=page.zone,
        action="DECLARATION",
        control=control,
        confirm_erasure=True,
    )
    response = await client.post(
        "memory/change", json=command.model_dump(mode="json", exclude_unset=True)
    )
    assert response.status_code == 200, response.text
    current = await profile(client)
    assert current.revision != page.revision
    return current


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


@pytest.mark.parametrize("language", ["it", "en"])
async def test_same_activity_binds_to_the_verified_day_before_any_calendar_consent(
    scene: Scenario,
    language: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import AsyncMock

    transport = AsyncMock(side_effect=AssertionError("shared references stay local"))
    monkeypatch.setattr(home, "exchange", transport)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    it = language == "it"
    title = "Rame e argilla" if it else "Copper and clay"
    pointer = "la stessa attività" if it else "the same activity"
    decision = "Confermo" if it else "Confirm"

    def ask(text: str, parent: ChatReceipt | None = None) -> ChatSend:
        return message(text, parent).model_copy(update={"language": language})

    def linked(hour: int, minutes: int) -> ChatSend:
        return ask(
            f"Sposta {title} il 2090-03-07 alle {hour} e ricordati che per {pointer} preferisco {minutes} minuti"
            if it
            else f"Move {title} on 2090-03-07 at {hour} and remember that for {pointer} I prefer {minutes} minutes"
        )

    async with clients(scene) as (client, other):

        async def create(name: str, day: int, hour: int) -> UUID:
            q = ask(
                f"Crea attività {name} il 2090-03-{day:02d} alle {hour} per 60 minuti"
                if it
                else f"Create activity {name} on 2090-03-{day:02d} at {hour} for 60 minutes"
            )
            preview, _ = await exchange_turn(client, q)
            done, _ = await exchange_turn(client, ask(decision, preview), changed=True)
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, done.turn)
                assert row
                assert row.timeline_action
                return UUID(json.loads(row.timeline_action)["result"])

        namesake = await create(title, 8, 10)
        before = await profile(other)
        _, missing = await exchange_turn(client, linked(16, 45))
        assert ("Indica il titolo" if it else "unique activity title") in missing
        assert await profile(other) == before
        ref = await create(title, 7, 10)
        await create("Atlas", 7, 12)
        undated = ask(
            f"Sposta {title} alle 16 e ricordati che per {pointer} preferisco 45 minuti"
            if it
            else f"Move {title} to 16 and remember that for {pointer} I prefer 45 minutes"
        )
        _, clarification = await exchange_turn(client, undated)
        assert ("giorno" if it else "date") in clarification
        assert await profile(other) == before
        # Replacing a verified ID by a real same-title ID on another day
        # must fail in the owner transaction, even if the chat was fooled.
        from dante.modules.chat import preferences
        from dante.modules.chat.preferences import SharedActivity

        altered = linked(18, 30)
        with monkeypatch.context() as patch:
            patch.setattr(
                preferences,
                "SharedActivity",
                lambda move, _: SharedActivity(move, namesake),
            )
            refused = await client.post("chat/send", json=altered.model_dump(mode="json"))
            assert refused.status_code == 409
        assert await profile(other) == before
        async with scene.factory.begin() as db:
            assert not await db.scalar(
                select(ChatTurnRow).where(ChatTurnRow.request_ref == altered.request)
            )
        q = linked(16, 45)
        preview, answer = await exchange_turn(client, q)
        assert "10:00-11:00" in answer
        assert "16:00-17:00" in answer
        assert "45 min" in answer
        assert await exchange_turn(client, q) == (preview, answer)
        saved = await profile(other)
        assert saved.generation == before.generation + 1
        (entry,) = saved.entries
        assert entry.target == ref
        assert entry.fields[0].minutes == 45
        await exchange_turn(client, ask("No", preview))
        assert await profile(other) == saved
        # A busy destination does not make the antecedent ambiguous.
        _, blocked = await exchange_turn(client, linked(12, 35))
        assert "35 min" in blocked
        assert ("occupato" if it else "occupied") in blocked
        assert (await profile(other)).entries[0].fields[0].minutes == 35
        tip, answer = await exchange_turn(client, linked(17, 40))
        assert "10:00-11:00" in answer
        assert "17:00-18:00" in answer
        await exchange_turn(client, ask(decision, tip), changed=True)
        await create(title, 7, 14)
        prior = await profile(other)
        _, ambiguous = await exchange_turn(client, linked(19, 20))
        assert ("Indica il titolo" if it else "unique activity title") in ambiguous
        assert await profile(other) == prior
    transport.assert_not_awaited()


def _mixed_targets(scene: Scenario) -> dict[str, UUID]:
    refs = {name: uuid7() for name in ("Atlas", "Lab")}
    with scene.admin() as conn:
        for name, ref in refs.items():
            conn.execute("INSERT INTO dante.activity VALUES (%s)", (ref,))
            conn.execute(
                "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
                (ref, scene.ctx.self_person_ref, name),
            )
    return refs


@pytest.mark.parametrize("language", ["it", "en"])
async def test_mixed_groups_distinguish_retraction_from_chat_deletion(
    scene: Scenario, language: str
) -> None:
    refs = _mixed_targets(scene)
    inventory = _calendar_inventory(scene)
    it = language == "it"
    first, second, base, extra, undo = (
        (
            "Il 2090-03-07 alle 14, crea evento Officina per 30 minuti",
            "Crea attività Iris il 2090-03-08 alle 16 per 55 minuti",
            "Ricordati che per Atlas preferisco 47 minuti",
            "Ricordati che per Lab preferisco la mattina",
            "Anzi, non salvare questo",
        )
        if it
        else (
            "On 2090-03-07 at 14, create event Workshop for 30 minutes",
            "Create activity Iris on 2090-03-08 at 16 for 55 minutes",
            "Remember that for Atlas I prefer 47 minutes",
            "Remember that for Lab I prefer mornings",
            "Actually, do not save this",
        )
    )

    def ask(text: str, previous: ChatReceipt | None = None) -> ChatSend:
        return message(text, previous).model_copy(update={"language": language})

    async with clients(scene) as (client, other):
        await exchange_turn(client, ask(base))
        before = await profile(other)
        assert before.entries[0].fields[0].minutes == 47
        query = ask("; ".join((extra, first, base.replace("47", "35"))))
        tip, preview = await exchange_turn(client, query)
        assert ("Officina" if it else "Workshop") in preview
        assert {e.target for e in (await profile(other)).entries} == set(refs.values())
        retract = ask(undo, tip)
        result = await exchange_turn(client, retract)
        assert await exchange_turn(client, retract) == result
        restored = await profile(other)
        assert restored.entries == before.entries
        query = ask(". ".join((first, extra, second)))
        _, preview = await exchange_turn(client, query)
        assert ("Confermo tutte le modifiche" if it else "Confirm all changes") in preview
        saved = await profile(other)
        assert saved.generation == restored.generation + 1
        assert {e.target for e in saved.entries} == set(refs.values())
        page = (await client.post("chat/window", json={"id": str(query.id)})).json()
        removed = await client.post(
            "chat/change",
            json={
                "id": str(query.id),
                "turn": page["head"],
                "revision": page["item"]["revision"],
                "action": "delete",
            },
        )
        assert removed.status_code == 200
        assert {
            e.target: e.fields[0].minutes or e.fields[0].period
            for e in (await profile(other)).entries
        } == {refs["Atlas"]: 47, refs["Lab"]: "morning"}
        assert _calendar_inventory(scene) == inventory


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("approve", [False, True])
async def test_mixed_groups_preserve_one_personal_revision_and_separate_calendar_decision(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    language: str,
    approve: bool,
) -> None:
    from unittest.mock import AsyncMock

    transport = AsyncMock(side_effect=AssertionError("mixed sources must stay local"))
    monkeypatch.setattr(home, "exchange", transport)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    refs = _mixed_targets(scene)
    it = language == "it"
    calendar = (
        (
            "Crea evento Delta il 2090-03-07 alle 14 per trenta minuti",
            "Crea attività Iris il 2090-03-07 alle 16 per 55 minuti",
        )
        if it
        else (
            "Create event Delta on 2090-03-07 at 14 for thirty minutes",
            "Create activity Iris on 2090-03-07 at 16 for 55 minutes",
        )
    )
    personal = (
        (
            "Ricordati che per Atlas preferisco venti minuti",
            "Ricordati che preferisco dedicare un quarto d'ora la sera a Lab",
        )
        if it
        else (
            "Remember that for Atlas I prefer twenty minutes",
            "Remember that I prefer to set aside a quarter of an hour in the evening for Lab",
        )
    )
    veto = "Non salvare le mie preferenze" if it else "Do not store my preferences"
    decision = "Confermo tutte le modifiche" if it else "Confirm all changes"

    def ask(text: str, previous: ChatReceipt | None = None) -> ChatSend:
        return message(text, previous).model_copy(update={"language": language})

    async with clients(scene) as (client, other):
        before = await profile(other)
        inventory = _calendar_inventory(scene)
        parts = [personal[0], calendar[0], personal[1], calendar[1]]
        if not it:
            parts.reverse()
        missing = ". ".join(parts).replace("Lab", "Absent")
        failed, _ = await exchange_turn(client, ask(missing))
        assert await profile(other) == before
        await exchange_turn(client, ask("No", failed))
        blocked, preview = await exchange_turn(
            client, ask(". ".join((*parts[:2], veto, *parts[2:])))
        )
        assert decision in preview
        assert await profile(other) == before
        await exchange_turn(client, ask("No", blocked))
        query = ask((".\r\nInoltre, " if it else ", and then ").join(parts))
        await lose_response(client, "chat/send", query.model_dump(mode="json"))
        receipt, answer = await exchange_turn(client, query)
        assert decision in answer
        for word in (*refs, "Delta", "Iris"):
            assert word in answer
        assert await exchange_turn(client, query) == (receipt, answer)
        saved = await profile(other)
        assert saved.generation == before.generation + 1
        assert {
            entry.target: {field.dimension: field.minutes or field.period for field in entry.fields}
            for entry in saved.entries
        } == {refs["Atlas"]: {"minutes": 20}, refs["Lab"]: {"minutes": 15, "period": "evening"}}
        assert _calendar_inventory(scene) == inventory
        reply = ask(decision if approve else "No", receipt)
        finished = await exchange_turn(client, reply, changed=approve)
        assert await exchange_turn(client, reply, changed=approve) == finished
        assert _calendar_inventory(scene) == tuple(n + int(approve) for n in inventory)
        assert await profile(other) == saved
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, receipt.turn)
            assert row
            assert row.question == query.question
            assert row.timeline_action
            assert len(json.loads(row.timeline_action)["steps"]) == 2
            assert not row.proposal_revision
            assert not row.charge
    transport.assert_not_awaited()


@pytest.mark.parametrize(
    ("language", "join"),
    [("it", ". "), ("en", "; "), ("it", " e poi "), ("en", ", and then ")],
)
async def test_independent_preferences_share_one_gesture_and_withdrawal(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, language: str, join: str
) -> None:
    from unittest.mock import AsyncMock

    transport = AsyncMock(side_effect=AssertionError("direct preferences must stay local"))
    monkeypatch.setattr(home, "exchange", transport)
    it = language == "it"
    names = ("Cartografia", "Scherma", "Legatoria") if it else ("Maps", "Fencing", "Binding")
    refs = {name: uuid7() for name in names}
    with scene.admin() as conn:
        for name, ref in refs.items():
            conn.execute("INSERT INTO dante.activity VALUES (%s)", (ref,))
            conn.execute(
                "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
                (ref, scene.ctx.self_person_ref, name),
            )

    def declare(name: str, minutes: int) -> str:
        return (
            f"Per {name} preferisco {minutes} minuti"
            if it
            else f"For {name} I prefer {minutes} minutes"
        )

    def ask(text: str, previous: ChatReceipt | None = None) -> ChatSend:
        return message(text, previous).model_copy(update={"language": language})

    async with clients(scene) as (client, other):
        await exchange_turn(client, ask(declare(names[0], 24)))
        before = await profile(other)
        parts = [declare(name, 37 + i) for i, name in enumerate(names)]
        # Never leave half a gesture behind on an unknown or duplicate target.
        for invalid in [declare("Phantom", 30), declare(names[0], 50)]:
            await exchange_turn(client, ask(parts[0] + join + invalid))
            assert await profile(other) == before
        request = ask(join.join(parts if it else reversed(parts)))
        receipt, answer = await exchange_turn(client, request)
        assert all(name in answer for name in names)
        assert (receipt, answer) == await exchange_turn(client, request)
        page = await profile(other)
        assert page.generation == before.generation + 1
        assert {e.target: e.fields[0].minutes for e in page.entries} == {
            refs[name]: 37 + i for i, name in enumerate(names)
        }
        await exchange_turn(other, ask(declare(names[1], 52)))
        undo = ask("Anzi, non salvare questo" if it else "Actually, don't save this", receipt)
        result = await exchange_turn(client, undo)
        assert await exchange_turn(client, undo) == result
        restored = await profile(other)
        assert {e.target: e.fields[0].minutes for e in restored.entries} == {
            refs[names[0]]: 24,
            refs[names[1]]: 52,
        }
    transport.assert_not_awaited()


async def test_withdraw_local_projection_never_replays_previous_value(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    packets: list[ChatRequest] = []

    async def unexpected(packet: ChatRequest) -> ChatResponse:
        packets.append(packet)
        raise AssertionError("local projection cannot dispatch")

    monkeypatch.setattr(home, "exchange", unexpected)
    async with clients(scene) as (client, other):
        await exchange_turn(client, message("In ufficio pranzo alle 12"))
        query = message("A che ora pranzo in ufficio?")
        original, answer = await exchange_turn(client, query)
        assert "12:00" in answer
        current = await profile(other)
        assert current.declarations
        assert [v.minute for v in current.declarations.items] == [720]
        for control in (
            DeclarationControl(operation="BLOCK_HABITS"),
            DeclarationControl(operation="UNBLOCK_HABITS"),
        ):
            current = await group_control(other, current, control)
            assert current.declarations
            assert not current.declarations.items
            assert current.declarations.habits_blocked == (control.operation == "BLOCK_HABITS")
            for viewer in (client, other):
                page = await viewer.post("chat/window", json={"id": str(query.id)})
                assert page.status_code == 200
                assert page.headers["cache-control"] == "no-store"
                assert "12:00" not in page.text
            replay, answer = await exchange_turn(client, query)
            assert replay == original
            assert "12:00" not in answer
            _, fresh = await exchange_turn(other, message(query.question))
            assert "12:00" not in fresh
            assert await profile(client) == current
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, original.turn)
            assert row
            assert "12:00" not in (row.answer or "")
            assert not row.timeline_action
            assert not row.proposal_revision
            assert not await db.scalar(select(ChatAttemptRow))
        assert not packets


async def test_course_level_and_presence_do_not_follow_from_account_fields(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import UTC, datetime, timedelta, tzinfo

    from dante.auth.first_profile import FirstProfileService, ProfileUpdate
    from dante.modules.chat import service
    from dante.modules.temporal.authoring import TemporalAuthoringApplication
    from dante.modules.temporal.schedule import NamedZoneLocalIntervalPlacement

    class Clock:
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return datetime(2090, 3, 16, 23, 15, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(service, "datetime", Clock)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    person = scene.ctx.principal
    accounts = FirstProfileService(scene.factory)
    profile_in = ProfileUpdate(
        given_name="Ada",
        family_name=None,
        alias=None,
        height_cm=None,
        weight_kg=None,
        languages="Inglese",
        occupation=None,
        nationality=None,
        city="Torino",
        residence_country=None,
        birth_date=None,
        sex=None,
        revision=(await accounts.offer_profile(person)).revision,
    )
    assert await accounts.save_profile(person, profile_in)
    original = await accounts.current_profile(person)
    assert original
    assert original.city == "Torino"
    assert original.languages == "Inglese"
    author = TemporalAuthoringApplication(scene.factory)
    for hour, title in enumerate(
        (
            "Corso B2 Torino",
            "Corso B2 Roma",
            "Corso C1 Torino",
            "Corso B20 Torino",
            "Corso B2 Torinola",
            "Laboratorio ceramica principianti Reggio Emilia",
            "Workshop advanced pottery San Francisco",
            "Lezione tedesco C1 L\u2019Aquila",
            "Lezione spagnolo C1 L\u2019Aquila",
            "Lezione musica C1 L\u2019Aquila",
            "Arrampicata principianti Trento",
            "Canyoning principianti Trento",
            "Chess advanced Bristol",
            "Orienteering 3 Como",
            "Arrampicata avanzato Trento",
            "Linea 3 Bari",
            "Linea 3 Bari 3",
        ),
        start=6,
    ):
        left = datetime.fromisoformat(f"2090-03-17T{hour:02}:00")
        await author.create_event(
            self_person_ref=scene.ctx.self_person_ref,
            operation_id=f"course-level-{hour}",
            title=title,
            placement=NamedZoneLocalIntervalPlacement(
                left, left + timedelta(hours=1), "Europe/Rome"
            ),
        )
    async with clients(scene) as (a, b):
        saved = await profile(b)
        q = message("Posso seguire un corso B2 oggi a Torino?")
        receipt, answer = await exchange_turn(a, q)
        prompt = "Che livello hai e dove ti trovi oggi?"
        assert answer.endswith(prompt)
        assert "2090-03-17" in answer
        assert "Corso B2 Torino" in answer
        assert all(other not in answer for other in ("Roma", "C1", "B20", "Torinola"))
        assert "Solo voci riconosciute dal titolo" in answer
        assert (await exchange_turn(a, q)) == (receipt, answer)
        assert await accounts.current_profile(person) == original
        assert await accounts.save_profile(
            person,
            profile_in.model_copy(
                update={"revision": original.revision, "languages": None, "city": None}
            ),
        )
        assert (await exchange_turn(b, message(q.question)))[1] == answer
        assert (await exchange_turn(a, message("Posso seguire un corso A1 oggi a Roma?")))[
            1
        ] == prompt
        english = message("Can I attend a B2 course today in Turin?").model_copy(
            update={"language": "en"}
        )
        assert (await exchange_turn(a, english))[1] == "What is your level and where are you today?"
        en_match = english.model_copy(
            update={
                "id": uuid7(),
                "request": uuid7(),
                "question": "Can I take a B2 course today in Torino?",
            }
        )
        english_answer = (await exchange_turn(b, en_match))[1]
        assert "Corso B2 Torino" in english_answer
        assert english_answer.endswith("What is your level and where are you today?")
        many, matches = await exchange_turn(
            a, message("Oggi posso seguire una lezione C1 a L'Aquila?")
        )
        assert matches.count("Lezione ") == 3
        assert matches.endswith(prompt)
        async with scene.factory.begin() as db:
            listing = await db.get(ChatTurnRow, many.turn)
            assert listing
            assert not listing.timeline_action
        for question, lang, match in (
            (
                "Oggi a Reggio Emilia posso frequentare un laboratorio di ceramica per principianti?",
                "it",
                "Laboratorio ceramica principianti Reggio Emilia",
            ),
            (
                "Can I attend an advanced pottery workshop in San Francisco today?",
                "en",
                "Workshop advanced pottery San Francisco",
            ),
            (
                "Posso seguire a L'Aquila oggi una lezione di tedesco livello C1?",
                "it",
                "Lezione tedesco C1 L\u2019Aquila",
            ),
            (
                "Posso fare arrampicata per principianti a Trento oggi?",
                "it",
                "Arrampicata principianti Trento",
            ),
            ("Can I attend advanced chess in Bristol today?", "en", "Chess advanced Bristol"),
            ("Mostrami oggi orienteering livello 3 a Como", "it", "Orienteering 3 Como"),
        ):
            query = message(question).model_copy(update={"language": lang})
            result, reply = await exchange_turn(b, query)
            assert match in reply
            assert "spagnolo" not in reply
            assert "Canyoning" not in reply
            assert "Arrampicata avanzato" not in reply
            if match.startswith(("Arrampicata", "Chess", "Orienteering")):
                assert "Corso" not in reply
                assert "Course" not in reply
            assert reply.endswith(
                prompt if lang == "it" else "What is your level and where are you today?"
            )
            assert (await exchange_turn(a, query)) == (result, reply)
            async with scene.factory.begin() as db:
                current = await db.get(ChatTurnRow, result.turn)
                assert current
                assert not current.timeline_action
        _, distinct = await exchange_turn(a, message("Posso fare Linea 3 livello 3 oggi a Bari?"))
        assert distinct.count("Linea 3 Bari") == 1
        assert "Linea 3 Bari 3" in distinct
        assert distinct.endswith(prompt)
        assert await profile(b) == saved
        async with scene.factory.begin() as db:
            assert not await db.scalar(select(ChatAttemptRow))
            assert not await db.scalar(select(MemoryReceiptRow))
            turn = await db.get(ChatTurnRow, receipt.turn)
            assert turn
            assert not turn.timeline_action


@pytest.mark.parametrize(
    ("revision_text", "minutes", "end_time"),
    [
        ("Anzi 30, solo questa volta", 30, "10:30"),
        ("Solo per questa volta, un\u2019ora", 60, "11:00"),
        ("73 minutes, just this once", 73, "11:13"),
    ],
)
async def test_one_off_duration_replaces_only_the_open_preview_and_requires_new_consent(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    revision_text: str,
    minutes: int,
    end_time: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging

    caplog.set_level(logging.INFO, logger="dante.modules.chat.diagnostics")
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
        correction = message(revision_text, original)
        payload = correction.model_dump(mode="json")
        await lose_response(a, "chat/send", payload)
        revised, text = await exchange_turn(a, correction)
        checkpoints = [
            getattr(entry, "dante_fields", {}).get("outcome")
            for entry in caplog.records
            if entry.name == "dante.modules.chat.diagnostics"
            and entry.msg == "chat.turn.checkpoint"
        ]
        assert "p1" in checkpoints
        assert checkpoints.count("p3") == 1
        assert "receipt" in checkpoints
        assert "dispatch" not in checkpoints
        assert revised.turn != original.turn
        assert "Anteprima" in text
        assert f"10:00-{end_time}" in text
        assert f"{minutes} min" in text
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
        assert f"10:00-{end_time}" in after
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
    paid = metafunc.config.getoption("--home-delivery-openai-usd", default=None) == "0.10"
    probe = metafunc.config.getoption("--home-delivery-probe", default=None)
    if "structured_mode" in metafunc.fixturenames:
        metafunc.parametrize(
            "structured_mode",
            ["live-" + probe]
            if paid and probe in STRUCTURED_PROBES
            else [
                *STRUCTURED_PROBES,
                "natural-modifiers",
                "natural-modifiers-en",
                "choice",
                "choice-en",
                "busy-unavailable-choice",
                "busy-unavailable-choice-en",
                "unavailable-choice",
                "unavailable-choice-en",
                "busy-choice-withdrawn",
                "busy-choice-withdrawn-en",
                "lost-choice",
                "lost-choice-en",
                "inverse",
                "misbound",
                "busy-cancel-monitor",
                "busy-unclear-monitor",
                "busy-deadline",
                "busy-different",
                "lost-veto",
                "lost-ban",
                *(
                    f"terminal-{name}-{profile}"
                    for name in ("partial", "refusal", "mixed", "truncated", "changed", "transport")
                    for profile in ("memory", "move", "availability")
                ),
                "shift-week",
                "shift-week-en",
                "missing-week",
                "missing-week-en",
                "wrong-target-scope",
                "lost-condition",
                "wrong-revision",
                "lost-revision",
                "separate-revision",
                "separate-revision-en",
                "separate-wrong-revision",
                "separate-lost-revision-en",
                "no-link",
                "transferred",
                "demoted",
                "withdraw-before",
                "withdraw-during",
                "withdraw-returned",
                "withdraw-before-en",
                "withdraw-during-en",
                "withdraw-returned-en",
                "race",
                "rebound-before",
                "rebound-before-en",
                "rebound-during",
                "rebound-during-en",
                "rebound-returned",
                "rebound-returned-en",
                "competitor",
                "competitor-en",
                "unrelated",
                "unrelated-en",
                "renewed",
                "renewed-en",
                "appeared",
                "appeared-en",
                "generation",
                "generation-en",
                "expired-owner",
                "expired-owner-en",
                "missing",
                "revoked",
                "disabled",
                "rollback",
                "other-receipt",
                "other-receipt-en",
                "wrong-scope",
                "series",
                "capacity",
                "withdrawn",
                "preview",
            ],
        )
        return
    if "live_title" in metafunc.fixturenames:
        title_cases = [
            (False, lang, style)
            for lang in ("it", "en")
            for style in ("title", "title-words", "title-compound")
        ]
        if (
            paid
            and probe
            and probe.removesuffix("-en") in {"title", "title-words", "title-compound"}
        ):
            title_cases.append(
                (True, "en" if probe.endswith("-en") else "it", probe.removesuffix("-en"))
            )
        metafunc.parametrize(("live_title", "title_language", "title_style"), title_cases)
        return
    if "transport_mode" not in metafunc.fixturenames:
        return
    modes = [("simulated", name) for name in DIALOGUE_PROBES]
    if paid and probe in DIALOGUE_PROBES:
        modes.append(("openai", probe))
    metafunc.parametrize(("transport_mode", "dialogue_probe"), modes)


async def private_total(scene: Scenario) -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.temporal.authoring import TemporalAuthoringApplication
    from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
    from dante.modules.temporal.session_runtime import SessionApplication

    author = TemporalAuthoringApplication(scene.factory)
    clock = SessionApplication(scene.factory)
    for day, minutes in ((8, 83), (9, 84)):
        start = datetime(2026, 10, day, 10, tzinfo=UTC)
        end = start + timedelta(minutes=minutes)
        item = await author.create_activity(
            self_person_ref=scene.ctx.self_person_ref,
            operation_id=f"private-source-{day}",
            title="Confidential fluorite",
            placement=AbsoluteIntervalPlacement(starts_at=start, ends_at=end),
            planned_slices=(None,),
            planned_slice_names=("Practice",),
            session_capture_mode="record_and_live",
        )
        await clock.record_manual(
            self_person_ref=scene.ctx.self_person_ref,
            operation_id=f"private-recording-{day}",
            activity_ref=item.item.subject_native_ref,
            started_at=start,
            ended_at=end,
        )


def private_payload(packet: ChatRequest) -> dict[str, object]:
    # The complete serialized body, including instructions, explanation,
    # optional schema and control fields. No transport adapter is contacted.
    body = home.payload(packet)
    encoded = home._verify_final_body(packet, body).decode()
    for part in (
        "Confidential fluorite",
        "2026-10",
        "167 min",
        "2 sessioni",
        "2 completed sessions",
        "Correggi il totale",
    ):
        assert part not in encoded
    for extra in (
        {"metadata": {"count": 2}},
        {"explanation": "167 min"},
        {"instructions": packet.messages[0].content + " 167 min"},
    ):
        with pytest.raises(ValueError, match="unapproved envelope"):
            home._verify_final_body(packet, {**body, **extra})
    return body


async def counted_prior(client: httpx2.AsyncClient, prior: ChatReceipt) -> ChatReceipt:
    receipt, answer = await exchange_turn(client, message("Quanto ho fatto a ottobre 2026?", prior))
    assert "167 min" in answer
    assert "2 sessioni" in answer
    return receipt


async def test_dialogue_after_personal_write_replays_without_another_dispatch(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    transport_mode: str,
    dialogue_probe: str,
) -> None:
    query, expected, _ = DIALOGUE_PROBES[dialogue_probe]
    packets: list[ChatRequest] = []
    actual = home.exchange

    async def exchange(packet: ChatRequest) -> ChatResponse:
        # No fallback dispatch, private history, free-form input or unbounded cost.
        if packets or private_payload(packet)["input"] != [{"role": "user", "content": query}]:
            pytest.fail("unexpected second dispatch or unapproved context")
        if home.rate(packet.model).ceiling(home.INPUT, home.OUTPUT) > Decimal("0.10"):
            pytest.fail("unapproved Home estimate")
        packets.append(packet)
        if transport_mode == "openai":
            response = await actual(packet)
            print("HOME_DIALOGUE_USD", home.rate(packet.model).cost(response.usage))  # noqa: T201
            return response
        return home.parse_response(
            {
                "model": packet.model,
                "service_tier": "default",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [
                            {
                                "type": "output_text",
                                "text": f"«{expected}»"
                                if dialogue_probe == "quote-en"
                                else expected.capitalize(),
                            }
                        ],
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
        await private_total(scene)
        september, _ = await exchange_turn(a, message("Quanto ho fatto a settembre 2026?", revised))
        october, total = await exchange_turn(a, message("Correggi il totale a ottobre", september))
        assert "2026-10" in total
        assert "167 min" in total
        assert "2 sessioni" in total
        assert october.turn
        assert not packets
        course, answer = await exchange_turn(
            a, message("Posso seguire un corso B2 oggi a Torino?", october)
        )
        assert course.turn
        assert answer.endswith("Che livello hai e dove ti trovi oggi?")
        assert not packets
        attempt = await replay_dialogue(scene, a, first.id, course.turn, probe=dialogue_probe)
        if transport_mode == "openai":
            print(  # noqa: T201 - manual probe metrics only
                "HOME_DELIVERY",
                attempt.model,
                attempt.input_tokens,
                attempt.output_tokens,
                attempt.charge,
            )
        (packet,) = packets
        assert [m.content for m in packet.messages if m.role == "user"] == [query]
        assert "pranzo" not in str(packet).lower()
        assert await profile(b) == saved


async def test_masked_subject_only_proposes_and_replays_once(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    live_title: bool,
    title_language: str,
    title_style: str,
) -> None:
    from datetime import date

    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.application.interpretation_profiles import CalendarProfile
    from dante.modules.intelligence.application.timeline_intent import extraction

    it = title_language == "it"
    title = "Officina lunare" if it else "Structural Constraints"
    amount = {
        "title": "45 minuti" if it else "45 minutes",
        "title-words": "tre quarti d\u2019ora" if it else "three quarters of an hour",
        "title-compound": "un\u2019ora e trentacinque minuti"
        if it
        else "one hour and thirty-five minutes",
    }[title_style]
    query = (
        f"Mi aggiungi per il 2090-03-07 alle 14:30 una attività di {amount} chiamata {title}?"
        if it
        else f"Can you add an activity named {title} on 2090-03-07 at 14:30 for {amount}?"
    )
    frame = extraction(query, date(2027, 1, 1))
    assert frame
    masked = (
        f"Mi aggiungi per [DATE] [TIME] una attività di [DURATION] chiamata {title}"
        if it
        else f"Can you add an activity named {title} [DATE] [TIME] for [DURATION]"
    )
    assert frame.utterance == masked
    destination = home_gateway.interpretation(CalendarProfile.TITLE, title_language)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", destination.digest)
    packets: list[ChatRequest] = []
    actual = home.exchange

    async def exchange(packet: ChatRequest) -> ChatResponse:
        assert packet.composition == destination.digest
        assert packet.model == destination.model
        assert packet.messages[0].content == destination.instructions
        assert json.loads(packet.messages[-1].content) == {"utterance": masked}
        if packets or private_payload(packet)["input"] != [
            {"role": "user", "content": frame.payload()}
        ]:
            pytest.fail("unapproved context or second dispatch")
        if home.rate(packet.model).ceiling(home.INPUT, home.OUTPUT) > Decimal("0.10"):
            pytest.fail("unapproved estimate")
        packets.append(packet)
        if live_title:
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
                        "content": [
                            {
                                "type": "output_text",
                                "text": json.dumps({"operation": "activity", "title": title}),
                            }
                        ],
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
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    if live_title:
        monkeypatch.setenv(
            "DANTE_UAT_CHAT_KEY_FILE", str(Path.home() / ".config/dante/secrets/openai-api-key")
        )
    else:
        monkeypatch.setattr(home, "credential", lambda: "unused")
    async with clients(scene) as (client, other):
        prior, _ = await exchange_turn(client, message("Ogni martedì pranzo alle 13"))
        saved = await profile(other)
        assert saved.declarations
        assert [x.condition for x in saved.declarations.items] == ["tuesday"]
        assert not packets
        await private_total(scene)
        prior = await counted_prior(client, prior)
        cmd = message(query, prior).model_copy(update={"language": title_language})
        await lose_response(client, "chat/send", cmd.model_dump(mode="json"))
        receipt, answer = await exchange_turn(client, cmd)
        assert ("Anteprima" if it else "Preview") in answer
        assert title in answer
        assert "14:30" in answer
        assert ("16:05" if title_style == "title-compound" else "15:15") in answer
        assert await exchange_turn(client, cmd) == (receipt, answer)
        assert len(packets) == 1
        assert await profile(other) == saved
        async with scene.factory.begin() as db:
            (attempt,) = await db.scalars(
                select(ChatAttemptRow).where(ChatAttemptRow.turn_ref == receipt.turn)
            )
            assert attempt.outcome == "completed"
            assert attempt.charge > 0
            assert attempt.route == destination.digest
            assert attempt.policy == destination.policy
            if live_title:
                print(  # noqa: T201 - manual probe metrics only
                    "HOME_TITLE",
                    attempt.model,
                    attempt.input_tokens,
                    attempt.output_tokens,
                    attempt.charge,
                )


@pytest.mark.parametrize("enabled", ["0", "1"])
async def test_unresolved_availability_has_no_delegation_or_implicit_read(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, enabled: str
) -> None:
    from unittest.mock import AsyncMock

    from dante.modules.chat import availability
    from dante.modules.chat.contracts import LimitPart
    from dante.modules.temporal.availability import assess as assess_window

    assess = AsyncMock(wraps=assess_window)
    transport = AsyncMock(side_effect=AssertionError("unqualified destination"))
    monkeypatch.setattr(availability, "assess", assess)
    monkeypatch.setattr(home, "exchange", transport)
    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", enabled)
    async with clients(scene) as (client, _):
        query = "Controlla se domani tra le 15 e le 18 ho 45 minuti consecutivi"
        for condition in ("solo se il laboratorio apre", "solo se il laboratorio non apre"):
            cmd = message(f"{query} {condition}. Non spostare niente.")
            receipt, answer = await exchange_turn(client, cmd)
            assert "Non posso verificare" in answer
            assert await exchange_turn(client, cmd) == (receipt, answer)
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, receipt.turn)
                assert row
                assert not row.timeline_action
                assert row.charge == 0
                assert row.availability_receipt
                detail = availability.Historical.load(row.availability_receipt)
                assert isinstance(detail.reading, LimitPart)
                assert detail.reading.reason == "needs_input"
                assert not detail.offer
        for unsupported in (
            "Quando avrei del tempo libero domani se il turno finisce presto?",
            "Any chance of a free slot tomorrow before 11 am?",
            "Can you fit me in for 42 minutes tomorrow after 3 pm?",
            "Do I have time after three fifteen pm?",
            "Potresti trovarmi tempo domani dalle quindici?",
            "C'è modo di ritagliarmi mezz'ora domani in mattinata?",
            "Per Fotografia preferisco. 50 minuti ma solo in ferie.",
            "Avrei 43 minuti domani dalle 12 alle 16 se non piove?",
            "Would I have half an hour tomorrow? 12:15\u201314:00.",
            'What does "move" mean? Any chance of 27 minutes tomorrow from 3 pm to 5 pm?',
            "I prefer this for cycling. In the morning when it's dry.",
            "In merito a Scultura quando piove, preferisco 27 minuti",
            "Per Ceramica o Scultura preferisco 27 minuti",
            "Would you move just Pottery or Sculpture on 2090-03-07 to 12?",
            "As regards Practice while the museum is open, I prefer 37 minutes",
            "Mi sposti solo Restauro quando riapre del 2090-03-07 alle 12?",
            "Would you move just Pottery when it rains on 2090-03-07 to 12?",
            "Would you find me 33 free minutes tomorrow from 3 pm to 5 pm unless it rains?",
            "Mi puoi trovare domani 33 minuti liberi dalle 14 alle 17 a patto che non piova?",
            "Mi trovi 23 minuti liberi domani dopo le 11?",
            "Find me a free slot tomorrow before 11 am.",
            "Domani ho mezz\u2019ora libera? Tra le 10 e le 13 solo se in sede.",
            "Check if I have 37 free minutes tomorrow from 10:15.",
            "Potresti cercarmi uno spazio di 25 minuti domani 12:05\u201315:35, solo se non piove?",
            "Can you find me 25 free minutes tomorrow 12:05\u201315:35 unless it rains?",
            "Domani trovami 90 minuti liberi tra le 15 e le 16 in totale.",
            "Find me two free hours tomorrow from 3 pm to 6 pm in separate slots.",
            "Domani ho 47 minuti liberi tra le 14 e le 16? Solo se non piove.",
            "Am I free for 40 minutes tomorrow from 2 pm to 4 pm? Except for lunch.",
            "Trova 45 minuti di fila domani dalle 15 alle 18 solo se il laboratorio apre",
            "Find 35 consecutive minutes tomorrow from 3 pm to 6 pm. Only if the workshop is closed.",
            "Riguardo a Ceramica, preferisco la mattina ma soltanto in estate",
            "As for Ceramica, I prefer mornings. Actually, I prefer evenings if free",
            "Forse preferisco 25 minuti per Ceramica",
            "Preferirei dedicare venti minuti a Ceramica se ho tempo",
            "I might prefer to spend twenty minutes on Ceramica unless busy",
            "For Ceramica I don't prefer mornings",
            "Per Ceramica qualcuno dice che io preferisco la sera",
            "Preferisco 35 minuti per Ceramica e cancella Canto",
            "Preferisco 45 minuti per Ceramica se non piove.",
            "Preferisco la sera per Ceramica, da domani se possibile.",
            "Da lunedì preferisco blocchi da 25 minuti per Ceramica, da martedì.",
            "I prefer sessions of 40 minutes from Monday for Ceramica unless late.",
            "This week I prefer one minute for Ceramica. Do not save it.",
            "Ho una richiesta. Preferisco la sera per Ceramica. Questa settimana preferisco la mattina se posso.",
            "I have a request. Find 35 consecutive minutes tomorrow from 3 pm to 6 pm. Only if free.",
            "Ho una richiesta. Puoi spostare soltanto Restauro del 2090-03-07 alle 14:30? A condizione che non piova.",
            "Puoi spostare soltanto Restauro del 2090-03-07 alle 14:30? A condizione che non piova.",
        ):
            receipt, _ = await exchange_turn(client, message(unsupported))
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, receipt.turn)
                assert row
                assert not row.timeline_action
                assert row.charge == 0
        # A previously qualified destination cannot be reused with the new validator.
        for locale, retired, source in (
            (
                "it",
                "16df21d5bd5dabf8fa7440a5c80c3dbe8b7ee15b57776bb021e7cc6b16ac8224",
                "Domani dalle quindici alle diciassette mi trovi 32 minuti liberi?",
            ),
            (
                "en",
                "a7d42b92eae9d835af13d48871ee940f0975cda8e9ff22c774762cf3c496e87a",
                "Tomorrow from three pm to five pm find 32 free minutes.",
            ),
            (
                "it",
                "ff696683fa04cd3e1b8cc666b063fff011c707577f00026f94fc5fc2ab981400",
                "Domani 15:10-18:10 mi trovi 32 minuti liberi?",
            ),
            (
                "en",
                "3c86984d9009a100dc26189360d93dd2a2ab7d1114e984e1ffcb298007f85707",
                "Tomorrow 3:10pm-6:10pm find 32 free minutes",
            ),
        ):
            monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", retired)
            cmd = message(source).model_copy(update={"language": locale})
            receipt, answer = await exchange_turn(client, cmd)
            assert await exchange_turn(client, cmd) == (receipt, answer)
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, receipt.turn)
                assert row
                assert not row.availability_receipt
                assert not row.timeline_action
                assert row.charge == 0
        assess.assert_not_awaited()
        await exchange_turn(client, message(query + ". Non spostare niente."))
        assess.assert_awaited_once()
        transport.assert_not_awaited()


async def test_interpretation_admission_binds_only_the_selected_source(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dataclasses import replace

    from dante.modules.chat.interpretation import admit
    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.turn_graph import prepare
    from dante.platform.database.mappings.application_context import AccountApplicationContextRow

    ctx = scene.ctx
    async with scene.factory.begin() as db:
        owner = await db.scalar(
            select(AccountApplicationContextRow)
            .where(AccountApplicationContextRow.account_ref == ctx.principal.account_ref)
            .with_for_update()
        )
        assert owner
        turn = prepare(
            "Tomorrow find 43 free minutes from two pm to five pm.",
            request=uuid7(),
            owner=owner.account_ref,
            branch=uuid7(),
            revision=1,
            accepted=await database_clock(db),
            zone=ctx.effective_zone_id,
            locale="en",
        )
        candidate = build(turn)
        assert candidate
        manifest = home_gateway.interpretation(candidate.profile, turn.locale)
        monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
        monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", manifest.digest)
        monkeypatch.setattr(home, "credential", lambda: "unused")
        locked = turn.bind_new_turn(uuid7(), 7)
        admission = await admit(db, ctx, owner, candidate, locked, cadence=None, notices=False)
        assert admission
        assert admission.pending.projection.turn == locked
        assert admission.destination == manifest
        assert admission.payload == candidate.payload(manifest.digest)
        assert turn.text not in repr(admission)
        (segment,) = locked.segments
        changed = replace(segment, text=segment.text.replace("43", "42"))
        for wrong in (
            replace(locked, request=uuid7()),
            replace(locked, owner=uuid7()),
            replace(locked, segments=(changed,)),
            replace(locked, segments=(replace(segment, start=1),)),
            replace(locked, segments=turn.segments),
            replace(locked, zone="America/Toronto"),
            replace(locked, locale="it"),
        ):
            assert not await admit(db, ctx, owner, candidate, wrong, cadence=None, notices=False)
        for stale in (
            replace(candidate, turn=locked),
            replace(candidate, canonical=candidate.canonical + " extra"),
            replace(candidate, pieces=candidate.pieces[:-1]),
        ):
            assert not await admit(db, ctx, owner, stale, locked, cadence=None, notices=False)


async def test_structured_delivery(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    structured_mode: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import json
    import logging

    caplog.set_level(logging.INFO, logger="dante.modules.chat.diagnostics")

    def check_diagnostics(*, metered: bool) -> None:
        events = [
            entry for entry in caplog.records if entry.name == "dante.modules.chat.diagnostics"
        ]
        codes = [
            getattr(entry, "dante_fields", {}).get("outcome")
            for entry in events
            if entry.msg == "chat.turn.checkpoint"
        ]
        assert "receipt" in codes
        assert "p2" in codes
        assert ("estimate" in codes) == metered
        for entry in events:
            fields = getattr(entry, "dante_fields", {})
            assert query not in str(fields)
            assert str(cmd.request) not in str(fields)
            assert str(cmd.id) not in str(fields)

    from tests.integration.database.test_occurrence_adoption import DAY, NEXT, seed

    from dante.modules.chat import move_receipt, service
    from dante.modules.chat.diagnostics import Signal, record
    from dante.modules.chat.ledger import Ledger
    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.application.interpretation_profiles import Profile
    from dante.modules.temporal.availability import personal_day
    from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow

    signals: list[Signal] = []

    def observe(signal: Signal) -> None:
        if signal.name.startswith("P2_"):
            signals.append(signal)
        record(signal)

    monkeypatch.setattr(service, "record", observe)
    live = structured_mode.startswith("live-")
    case = structured_mode.removeprefix("live-")
    language = "en" if case.endswith("-en") else "it"
    en = language == "en"
    case = case.removesuffix("-en")
    separate = case.startswith("separate-")
    case = case.removeprefix("separate-")
    terminal = case.split("-")[1] if case.startswith("terminal-") else None
    if terminal:
        case = case.split("-")[2]
    busy = case.startswith("busy-")
    case = case.removeprefix("busy-")
    choice = case in {
        "choice",
        "alternative",
        "unavailable-choice",
        "choice-withdrawn",
        "lost-choice",
    }
    if (busy or choice) and case != "unavailable-choice":
        from unittest.mock import AsyncMock, Mock

        from dante.modules.chat import api as chat_api

        # No worker in the fixture. Expose only its cadence, never a mandate.
        panel = Mock(idle=3600, cadence=AsyncMock(return_value=15))
        monkeypatch.setattr(chat_api, "for_owner", lambda *_: panel)
    blocked = case.startswith("withdraw-")
    changed_subject = case.startswith("rebound-") or case in {
        "competitor",
        "renewed",
        "appeared",
        "generation",
        "expired-owner",
    }
    withdrawals: list[MemoryPage] = []

    async def revoke() -> None:
        assert not withdrawals
        assert not live
        if changed_subject or case == "unrelated":
            with scene.admin() as conn:
                if case.startswith("rebound-"):
                    assert (
                        conn.execute(
                            "UPDATE dante.activity_intention SET retired_at=now(), "
                            "retired_operation_id='retire', profile_revision=profile_revision+1 WHERE activity_ref=%s",
                            (target,),
                        ).rowcount
                        == 1
                    )
                if case == "generation":
                    assert (
                        conn.execute(
                            "UPDATE dante.account_application_context SET memory_generation=memory_generation+1 "
                            "WHERE self_person_ref=%s",
                            (scene.ctx.self_person_ref,),
                        ).rowcount
                        == 1
                    )
                elif case == "renewed":
                    assert (
                        conn.execute(
                            "UPDATE dante.activity_intention SET profile_revision=profile_revision+1 WHERE activity_ref=%s",
                            (target,),
                        ).rowcount
                        == 1
                    )
                else:
                    other_target = uuid7()
                    conn.execute("INSERT INTO dante.activity VALUES (%s)", (other_target,))
                    conn.execute(
                        "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
                        (
                            other_target,
                            scene.ctx.self_person_ref,
                            "Pittura" if case == "unrelated" else "Ceramica",
                        ),
                    )
            return
        updated = await group_control(other, before, DeclarationControl(operation="BLOCK_PERIODS"))
        if case == "withdraw-returned":
            # Restoring the same permission must not renew an old calculation.
            updated = await group_control(
                other, updated, DeclarationControl(operation="UNBLOCK_PERIODS")
            )
            assert updated.revision != before.revision
        withdrawals.append(updated)

    if case in {"withdraw-before", "rebound-before"}:
        from dante.modules.intelligence.contracts.model_access import ProviderInvocationRequest

        claim = Ledger.claim

        async def withdraw_at_claim(ledger: Ledger, request: ProviderInvocationRequest) -> bool:
            await revoke()
            return await claim(ledger, request)

        monkeypatch.setattr(Ledger, "claim", withdraw_at_claim)
    if case in {"withdraw-returned", "rebound-returned"}:
        from dante.modules.intelligence.application.dialogue import Answer

        execute = service.execute

        async def withdraw_after_response(ledger: Ledger) -> Answer:
            result = await execute(ledger)
            assert result.reason == "published"
            await revoke()
            return result

        monkeypatch.setattr(service, "execute", withdraw_after_response)
    queries = {
        "availability": (
            "Find 45 consecutive minutes tomorrow from 3 pm to 6 pm. Do not move anything."
            if en
            else "Trova 45 minuti di fila domani dalle 15 alle 18. Non spostare niente.",
            Profile.AVAILABILITY,
            "ask duration continuous day window_start window_end forbid_move",
        ),
        "move": (
            f"Could you reschedule just Inglese on {NEXT} to 11:30?"
            if en
            else f"Puoi spostare soltanto Inglese del {NEXT} alle 11:30?",
            Profile.MOVE,
            "move one_occurrence target new_start",
        ),
        "memory": (
            "I prefer 45 minutes in the evening for Ceramica"
            if en
            else "Preferisco 45 minuti la sera per Ceramica",
            Profile.MEMORY,
            "attitude duration period target",
        ),
    }
    query, kind, roles = queries.get(case, queries["memory"])
    two_modifiers = case == "natural-modifiers"
    adjacent_scope = two_modifiers or case == "natural-scope"
    if adjacent_scope:
        case = "weekly"
    scoped = case in {"weekly", "future"}
    scope = ""
    if scoped:
        scope = (
            ("This week" if en else "Questa settimana")
            if case == "weekly"
            else (f"Starting {NEXT}" if en else f"Dal {NEXT}")
        )
        if en:
            query = f"{query}, {scope}"
            roles += " validity"
        elif case == "weekly":
            query = f"Preferisco 45 minuti la sera {scope} per Ceramica"
            roles = "attitude duration period validity target"
        else:
            query = f"{scope}, {query}"
            roles = "validity " + roles
    coordinated = case == "natural-exception"
    if coordinated:
        case = "combined"
    positioned = case in {"week-tail", "week-middle", "shift-week", "missing-week"}
    linked_success = case in {
        "exception",
        "remember",
        "correct",
        "combined",
        "duration",
        "week-tail",
        "week-middle",
    }
    linked = (
        linked_success
        or positioned
        or case in {"inverse", "misbound", "no-link", "transferred", "demoted"}
    )
    instructed = case in {"remember", "transferred", "correct", "demoted", "week-tail"}
    if linked:
        query = (
            "I prefer evenings for 45 minutes for Ceramica. This week I prefer mornings."
            if en
            else "Preferisco la sera per 45 minuti per Ceramica. Questa settimana però preferisco la mattina."
        )
        roles = "attitude period duration target validity attitude period"
        if case in {"duration", "combined"}:
            temporary = "30 minutes" if en else "30 minuti"
            roles = "attitude period duration target validity attitude duration"
            if case == "combined":
                temporary = (
                    "sessions of 30 minutes and mornings"
                    if en
                    else "blocchi da 30 minuti e la mattina"
                )
                roles += " period"
            query = (
                query.split(". ")[0]
                + (". This week I prefer " if en else ". Questa settimana preferisco ")
                + temporary
            )
        if coordinated:
            query = (
                "For Ceramica I prefer evenings for 45 minutes, but this week I prefer half an hour in the morning"
                if en
                else "Preferisco la sera per 45 minuti per Ceramica ma questa settimana preferisco mezz\u2019ora la mattina"
            )
            if en:
                roles = "target attitude period duration validity attitude duration period"
        if positioned:
            if case == "week-middle":
                secondary = (
                    "I prefer this week mornings for half an hour"
                    if en
                    else "Preferisco questa settimana la mattina per mezz\u2019ora"
                )
                roles = "attitude period duration target attitude validity period duration"
            else:
                secondary = (
                    "I prefer 30 minutes in the morning this week"
                    if en
                    else "Preferisco 30 minuti la mattina, questa settimana"
                )
                roles = "attitude period duration target attitude duration period validity"
            query = query.split(". ", 1)[0] + ". " + secondary
        if instructed:
            prefix = (
                ("Update: " if en else "Correggi: ")
                if case in {"correct", "demoted"}
                else ("Remember that " if en else "Ricordati che ")
            )
            query = prefix + query
            roles = "directive " + roles
    revising = case in {"revision", "wrong-revision", "lost-revision"}
    if revising or case == "free":
        query = (
            "For Ceramica I prefer 45 minutes in the evening"
            if en and revising
            else "As for Ceramica, in the evening I prefer 45 minutes"
            if en
            else "Riguardo a Ceramica, la sera preferisco 45 minuti"
        )
        roles = (
            "target attitude duration period"
            if en and revising
            else "target period attitude duration"
        )
        if separate:
            query += (
                ". Actually, I prefer 30 minutes. I mean, in the morning"
                if en
                else ", anzi, preferisco 30 minuti. Mi correggo, la mattina"
            )
            roles += " directive attitude duration directive period"
        elif revising:
            query += (
                ". Actually, I prefer 30 minutes in the morning"
                if en
                else ", anzi, preferisco 30 minuti la mattina"
            )
            roles += " directive attitude duration period"
    if case == "natural-clocks":
        case = "compact-window"
        query = (
            "From three fifteen pm to five forty pm, could you find me fifty-three free minutes tomorrow? Do not move anything."
            if en
            else "Dalle quindici e un quarto alle diciassette e quaranta, mi trovi cinquantatré minuti liberi domani? Non spostare niente."
        )
        kind = Profile.AVAILABILITY
        roles = "window_start window_end ask duration continuous day forbid_move"
    elif case == "natural-window":
        case = "spoken-window"
        query = (
            "Tomorrow would you find me 45 free minutes from 3 pm to 6 pm?"
            if en
            else "Domani mi puoi trovare 45 minuti liberi dalle 15 alle 18?"
        )
        kind = Profile.AVAILABILITY
        roles = "day ask duration continuous window_start window_end"
    elif case == "natural-modal":
        case = "spoken-window"
        query = (
            "Tomorrow, from 3 pm to 6 pm, would I have 45 free minutes?"
            if en
            else "Domani, dalle 15 alle 18, avrei 45 minuti liberi?"
        )
        kind = Profile.AVAILABILITY
        roles = "day window_start window_end ask duration continuous"
    elif case == "natural-spaced":
        case = "spoken-window"
        query = (
            "Tomorrow,  could  you  find me  45  free  minutes  from 3 pm  to 6 pm?"
            if en
            else "Domani,  mi  puoi trovare  45  minuti  liberi  dalle 15  alle 18?"
        )
        kind = Profile.AVAILABILITY
        roles = "day ask duration continuous window_start window_end"
    elif case == "natural-infix":
        case = "move"
        query = (
            f"Could  you move  to  11:30  just  Inglese on {NEXT}?"
            if en
            else f"Mi  sposti  alle  11:30  solo  Inglese del {NEXT}?"
        )
        kind = Profile.MOVE
        roles = "move new_start one_occurrence target"
    elif case == "natural-move":
        case = "move"
        query = (
            f"Would you move just Inglese on {NEXT} to 11:30?"
            if en
            else f"Mi sposti solo Inglese del {NEXT} alle 11:30?"
        )
        kind = Profile.MOVE
        roles = "move one_occurrence target new_start"
    elif two_modifiers:
        query = (
            f"For Ceramica in the evening {scope} I prefer three quarters of an hour"
            if en
            else f"Per Ceramica la sera {scope} preferisco tre quarti d'ora"
        )
        roles = "target period validity attitude duration"
    elif adjacent_scope:
        query = (
            f"For Ceramica {scope} I  prefer three quarters of an hour in the evening"
            if en
            else f"Per Ceramica {scope} preferisco tre quarti d'ora la sera"
        )
        roles = "target validity attitude duration period"
    elif case == "natural-order":
        case = "memory"
        query = (
            "For Design (UX/UI), in the evening I prefer three quarters of an hour"
            if en
            else "Per Progetto (UX/UI), la sera preferisco tre quarti d\u2019ora"
        )
        kind = Profile.MEMORY
        roles = "target period attitude duration"
    elif case == "natural-length":
        case = "memory"
        query = (
            "Regarding Ceramica, I prefer one hour and twenty-seven minutes in the evening"
            if en
            else "Quanto a Ceramica, preferisco un\u2019ora e ventisette minuti la sera"
        )
        kind = Profile.MEMORY
        roles = "target attitude duration period"
    elif case == "natural-middle":
        case = "memory"
        query = (
            "I prefer 45 minutes for Ceramica in the evening"
            if en
            else "Preferisco 45 minuti per Ceramica la sera"
        )
        kind = Profile.MEMORY
        roles = "attitude duration target period"
    elif case == "natural-fronted":
        case = "memory"
        query = (
            "For Ceramica in the evening I usually prefer 45 minutes"
            if en
            else "Per Ceramica la sera io preferisco 45 minuti"
        )
        kind = Profile.MEMORY
        roles = "target period attitude duration"
    elif case == "natural-topic":
        case = "memory"
        query = (
            "For Ceramica, I usually prefer to set aside three quarters of an hour in the evening"
            if en
            else "Per Ceramica, di solito preferisco riservare tre quarti d'ora la sera"
        )
        kind = Profile.MEMORY
        roles = "target attitude duration period"
    elif case == "natural-inner":
        case = "memory"
        query = (
            "I usually prefer to set aside three quarters of an hour in the evening for Ceramica"
            if en
            else "Di solito preferisco dedicare tre quarti d'ora la sera a Ceramica"
        )
        kind = Profile.MEMORY
        roles = "attitude duration period target"
    elif case == "natural-allocation":
        case = "memory"
        query = (
            "I usually prefer to spend three quarters of an hour on Ceramica in the evening"
            if en
            else "Di solito preferisco dedicare tre quarti d'ora a Ceramica la sera"
        )
        kind = Profile.MEMORY
        roles = "attitude duration target period"
    elif case == "natural-preference":
        case = "memory"
        query = (
            "With regard to Ceramica, I prefer 45 minutes in the evening"
            if en
            else "In merito a Ceramica, preferisco 45 minuti la sera"
        )
        kind = Profile.MEMORY
        roles = "target attitude duration period"
    elif case == "compact-window":
        query = (
            "Tomorrow, 3:15pm\u20135:40pm, could you find me 53 free minutes? Do not move anything."
            if en
            else "Domani, 15:15\u201317:40, mi trovi 53 minuti liberi? Non spostare niente."
        )
        kind = Profile.AVAILABILITY
        roles = "day window_start window_end ask duration continuous forbid_move"
    elif case == "spoken-window":
        query = (
            "Am I free for forty-five minutes tomorrow between 3 pm and 6 pm?"
            if en
            else "Domani ho quarantacinque minuti liberi dalle 15 alle 18?"
        )
        kind = Profile.AVAILABILITY
        roles = (
            "ask continuous duration day window_start window_end"
            if en
            else "day ask duration continuous window_start window_end"
        )
    if case == "free-window":
        query = (
            "Tomorrow find me 90 free minutes between 3 pm and 4 pm."
            if en
            else "Domani trovami 90 minuti liberi tra le 15 e le 16."
        )
        kind = Profile.AVAILABILITY
        roles = "day ask duration continuous window_start window_end"
    if case == "compound-window":
        query = (
            "Could you find me a slot of 1 hour and 17 minutes tomorrow from 3 pm to 6 pm. Do not move anything."
            if en
            else "Puoi cercarmi uno spazio di 1 ora e 17 minuti domani dalle 15 alle 18. Non spostare niente."
        )
        kind = Profile.AVAILABILITY
        roles = "ask continuous duration day window_start window_end forbid_move"
    if case == "guarded":
        query = (
            "Do not move anything, tomorrow find 45 consecutive minutes from 3 pm to 6 pm."
            if en
            else "Non spostare niente, domani trova 45 minuti di fila dalle 15 alle 18."
        )
        kind = Profile.AVAILABILITY
        roles = "forbid_move day ask duration continuous window_start window_end"
    monitoring = (
        busy
        or choice
        or case
        in {
            "monitor",
            "cancel-monitor",
            "unclear-monitor",
            "lost-veto",
            "lost-ban",
        }
    )
    if kind is Profile.AVAILABILITY or monitoring or case == "wrong-scope":
        from dante.modules.watches import authority

        # The worker fixture freezes its epoch. Publication must instead
        # share PostgreSQL time with the interactive session and observation.
        monkeypatch.setattr(authority, "now", database_clock)
    if monitoring:
        query, kind, roles = queries["availability"]
        if choice and case != "alternative":
            query += (
                " If none now, send me a final summary or notify me when a slot opens."
                if en
                else " Se ora non ci sono, avvisami se si libera uno spazio oppure mandami un riepilogo finale."
            )
            roles += " when_absent unresolved"
            if case == "choice-withdrawn":
                query += " Do not publish." if en else " Non pubblicare."
                roles += " other"
        elif case == "unclear-monitor":
            query += " Notify me later." if en else " Avvisami più tardi."
            roles += " unresolved"
        else:
            query += (
                " If none now, recheck and publish one alert in notifications before 2 pm."
                if en
                else " Se ora non ci sono, ricontrolla e pubblica un solo avviso in notifiche prima delle 14."
            )
            roles += " when_absent recheck publish at_most_one private_panel before"
            if case == "deadline":
                query = query.replace(" prima delle 14", "")
                roles = roles.removesuffix(" before")
            if case == "different":
                query = query.replace("Se ora", "Se domani")
                roles = roles.split(" when_absent")[0] + " unresolved"
            if case == "alternative":
                query = query[:-1] + (" or a final summary." if en else " o un riepilogo finale.")
                roles += " unresolved"
            if case in {"cancel-monitor", "lost-veto"}:
                query += " But do not publish." if en else " Ma non pubblicare."
                roles += " other"
        query += " Do not move anything." if en else " Non spostare niente."
        roles += " forbid_move"
    if case in {"early", "lost-condition", "wrong-target-scope"}:
        query = (
            f"Do not change the series, if still free, at 11:30, could you reschedule just Inglese on {NEXT}, just show me what would change?"
            if en
            else f"Non toccare la serie, se c\u2019è ancora spazio, alle 11:30, puoi spostare soltanto Inglese del {NEXT}, fammi solo vedere cosa cambierebbe?"
        )
        kind = Profile.MOVE
        roles = "protect_series only_if_free new_start move one_occurrence target preview_only"
    if case == "wrong-scope":
        query, kind, roles = queries["availability"]
    if case in {"preview", "series", "capacity"}:
        query, kind, roles = queries["move"]
        query += " Non toccare la serie."
        roles += " protect_series"
    if case == "preview":
        query += " Poi avvisami qui nel pannello. Anzi, fammi solo vedere cosa cambierebbe."
        roles += " panel_after_success preview_only"
    if case == "capacity":
        from dataclasses import replace
        from datetime import UTC, datetime

        from dante.modules.intelligence.application import interpretation_routes as routes
        from dante.modules.intelligence.application.interpretation import prepare_view
        from dante.modules.intelligence.application.turn_graph import prepare

        def measured(text: str) -> int:
            turn = prepare(
                text,
                request=uuid7(),
                owner=uuid7(),
                branch=uuid7(),
                revision=1,
                accepted=datetime.now(UTC),
                zone="Europe/Rome",
                locale="it",
            )
            projection = routes.build(turn)
            assert projection
            return len(
                prepare_view(projection.masked(), kind, uuid7(), routes._LIMITS, allowed=True).wire
            )

        ceiling = measured(queries["move"][0])
        assert measured(query) > ceiling
        monkeypatch.setattr(routes, "_LIMITS", replace(routes._LIMITS, input_bytes=ceiling))
    rolled_back = False
    if case == "other-receipt":
        from typing import Any

        from dante.modules.memory import owner
        from dante.modules.memory.owner import MemoryResult

        original_command = owner.apply

        async def crossed(*args: Any, **kwargs: Any) -> MemoryResult:
            response = await original_command(*args, **kwargs)
            return response.model_copy(update={"applied": uuid7()})

        monkeypatch.setattr(owner, "apply", crossed)
    if case == "expired-owner":
        from datetime import UTC, datetime, timedelta
        from typing import Any
        from unittest.mock import Mock

        from dante.modules.chat import interpretation
        from dante.modules.chat import ledger as attempt_ledger
        from dante.modules.memory.owner import apply

        async def late_owner(*args: Any, **kwargs: Any) -> None:
            nonlocal rolled_back
            await apply(*args, **kwargs)
            rolled_back = True
            clock = Mock(wraps=datetime)
            clock.now.return_value = datetime.now(UTC) + timedelta(days=1)
            monkeypatch.setattr(attempt_ledger, "datetime", clock)

        monkeypatch.setattr(interpretation, "apply", late_owner)
    if case == "rollback":
        from typing import Any

        from dante.modules.chat import interpretation
        from dante.modules.memory.owner import MemoryConflictError, apply

        async def rollback(*args: Any, **kwargs: Any) -> None:
            nonlocal rolled_back
            await apply(*args, **kwargs)
            rolled_back = True
            raise MemoryConflictError

        monkeypatch.setattr(interpretation, "apply", rollback)
    manifest = home_gateway.interpretation(kind, language)
    packets: list[ChatRequest] = []
    actual = home.exchange
    if structured_mode.removeprefix("live-").startswith("natural-"):
        await private_total(scene)
    if kind is Profile.MOVE:
        await seed(scene)
        async with scene.factory.begin() as db:
            days = [await personal_day(db, scene.ctx, d) for d in (DAY, NEXT)]
    target = uuid7()
    if kind is Profile.MEMORY and case != "appeared":
        with scene.admin() as conn:
            conn.execute("INSERT INTO dante.activity VALUES (%s)", (target,))
            conn.execute(
                "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
                (
                    target,
                    scene.ctx.self_person_ref,
                    ("Design (UX/UI)" if en else "Progetto (UX/UI)")
                    if "natural-order" in structured_mode
                    else "Ceramica",
                ),
            )
            if (
                adjacent_scope
                or "natural-fronted" in structured_mode
                or "natural-middle" in structured_mode
            ):
                other_target = uuid7()
                competing_title = (
                    f"Ceramica {scope}"
                    if adjacent_scope and not two_modifiers
                    else "Ceramica in the evening"
                    if en
                    else "Ceramica la sera"
                )
                conn.execute("INSERT INTO dante.activity VALUES (%s)", (other_target,))
                conn.execute(
                    "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
                    (
                        other_target,
                        scene.ctx.self_person_ref,
                        competing_title,
                    ),
                )

    async def exchange(packet: ChatRequest) -> ChatResponse:
        body = (
            private_payload(packet)
            if structured_mode.removeprefix("live-").startswith("natural-")
            else home.payload(packet)
        )
        assert not packets
        assert packet.composition == manifest.digest
        if adjacent_scope:
            assert scope.casefold() not in packet.messages[-1].content.casefold()
        if (
            adjacent_scope
            or "natural-length" in structured_mode
            or "natural-order" in structured_mode
        ):
            assert "hour" not in packet.messages[-1].content
        assert body["tools"] == []
        assert body["store"] is False
        assert "text" in body
        assert len(packet.messages) == 2
        text = packet.messages[-1].content
        assert all(
            word not in text
            for word in (
                "Inglese",
                "Ceramica",
                "11:30",
                "45",
                "30 minuti",
                "30 minutes",
                "ventisette",
                "twenty-seven",
                "UX/UI",
                "quarter",
                "quarti",
                "un\u2019ora",
                "pranzo",
                "martedì",
                "lunch",
                "sera",
                "evening",
                "mattina",
                "morning",
                str(NEXT),
            )
        )
        assert body["input"] == [{"role": "user", "content": text}]
        wire = json.loads(text)
        assert wire["profile"] == kind
        if "natural-clocks" in structured_mode:
            visible = [part["text"] for part in wire["segments"]]
            assert visible[:2] == ["from [time]", "until [time]"]
            assert visible[3] == "[amount] minutes"
            assert all(
                word not in text.casefold()
                for word in ("three", "five", "quindici", "diciassette", "cinquant")
            )
        if coordinated:
            assert all(
                value not in text.casefold()
                for value in ("mezz", "half", "questa settimana", "this week")
            )
        if case in {"free-window", "compound-window", "spoken-window", "compact-window"}:
            assert "forty" not in text
            assert "quarantacinque" not in text
            assert all(not any(c.isdigit() for c in part["text"]) for part in wire["segments"])
        anchors = []
        for piece, role in zip(wire["segments"], roles.split(), strict=True):
            anchor = {"segment": piece["segment"], "role": role, "quote": piece["text"]}
            if kind is not Profile.MEMORY:
                anchor["applies_to"] = (
                    "followup"
                    if role == "panel_after_success"
                    else "change"
                    if kind is Profile.MOVE
                    else "both"
                    if role == "forbid_move"
                    else "watch"
                    if role
                    in {
                        "when_absent",
                        "recheck",
                        "publish",
                        "at_most_one",
                        "private_panel",
                        "before",
                        "other",
                        "unresolved",
                    }
                    else "query"
                )
            anchors.append(anchor)
        assert home.rate(packet.model).ceiling(home.INPUT, home.OUTPUT) <= Decimal("0.10")
        packets.append(packet)
        if live:
            response = await actual(packet)
            # Fixed synthetic probes only. Never log the answer or any quoted fragment.
            if kind in (Profile.MOVE, Profile.AVAILABILITY) and response.finish == "stop":
                parts = json.loads(response.text).get("parts", [])
                print(  # noqa: T201
                    "HOME_MOVE_MATCH" if kind is Profile.MOVE else "HOME_AVAILABILITY_MATCH",
                    len(parts),
                    [
                        tuple(part.get(k) == v for k, v in expected_part.items())
                        for part, expected_part in zip(parts, anchors, strict=False)
                    ],
                    home.rate(packet.model).cost(response.usage),
                )
            return response
        if terminal == "transport":
            raise ConnectionError
        if terminal == "changed":
            from dataclasses import replace as change_limits

            from dante.modules.intelligence.application import interpretation_routes as routes

            monkeypatch.setattr(
                routes,
                "_LIMITS",
                change_limits(routes._LIMITS, timeout_ms=routes._LIMITS.timeout_ms + 1),
            )
        if case == "withdraw-during":
            await revoke()
        if case in {
            "rebound-during",
            "competitor",
            "renewed",
            "unrelated",
            "appeared",
            "generation",
        }:
            await revoke()
        if case == "race":
            await exchange_turn(other, message("Per Ceramica preferisco 25 minuti"))
        if case == "missing":
            anchors.pop()
        if case == "preview":
            assert anchors.pop()["role"] == "preview_only"
        if case == "lost-choice":
            assert anchors.pop(-2)["role"] == "unresolved"
        if case == "lost-veto":
            assert anchors.pop(-2)["role"] == "other"
        if case == "lost-ban":
            assert anchors.pop()["role"] == "forbid_move"
        if case == "wrong-target-scope":
            (target_part,) = (a for a in anchors if a["role"] == "target")
            target_part["applies_to"] = "both"
        if case == "lost-condition":
            assert anchors.pop(1)["role"] == "only_if_free"
        if case == "series":
            # Schema-valid proposal treats both scope restrictions as irrelevant.
            for anchor in anchors:
                if anchor["role"] in {"one_occurrence", "protect_series"}:
                    anchor.update(role="other", applies_to="neither")
        if case == "wrong-scope":
            anchors[-1]["applies_to"] = "query"
        obj_change = "retract" if case == "withdrawn" else "declare"
        if case == "revoked":
            monkeypatch.delenv("DANTE_UAT_INTERPRETATION_ROUTES")
        obj: dict[str, object] = {"profile": kind}
        if separate:
            assert text.count("[correction]") == 2
            assert "Mi correggo" not in text
            assert "I mean" not in text
            updates = [
                {
                    "from": "when",
                    "to": "length" if case == "wrong-revision" else "base",
                    "relation": "corrects",
                },
                {"from": "length", "to": "base", "relation": "corrects"},
            ]
            obj.update(
                claims=[
                    {
                        "local": "length",
                        "kind": "preference",
                        "act": "correct",
                        "anchors": anchors[4:7],
                    },
                    {
                        "local": "base",
                        "kind": "preference",
                        "act": "declare",
                        "anchors": anchors[:4],
                    },
                    {
                        "local": "when",
                        "kind": "preference",
                        "act": "correct",
                        "anchors": anchors[7:],
                    },
                ],
                links=updates[1:] if case == "lost-revision" else updates,
            )
        elif linked or revising:
            cut = 5 if case == "misbound" or instructed else 4
            if case == "shift-week":
                # Keep every quote but attach the trailing validity to the base.
                assert anchors[-1]["role"] == "validity"
                anchors.insert(0, anchors.pop())
                cut += 1
            if case == "missing-week":
                assert anchors.pop()["role"] == "validity"
            base_act = (
                "correct"
                if case == "correct"
                else "remember"
                if case in {"remember", "transferred", "week-tail"}
                else "declare"
            )
            edge = {"from": "temporary", "to": "general", "relation": "exception_to"}
            if revising and case != "wrong-revision":
                edge.update(relation="corrects")
            if case == "inverse":
                edge.update({"from": "general", "to": "temporary"})
            obj.update(
                claims=[
                    {
                        "local": "temporary",
                        "kind": "preference",
                        "act": "remember"
                        if case == "transferred"
                        else "correct"
                        if revising and case != "lost-revision"
                        else "declare",
                        "anchors": anchors[cut:],
                    },
                    {
                        "local": "general",
                        "kind": "preference",
                        "act": base_act,
                        "anchors": anchors[:cut],
                    },
                ],
                links=[] if case == "no-link" else [edge],
            )
        elif kind is Profile.MEMORY:
            obj.update(
                claims=[
                    {"local": "a", "kind": "preference", "act": obj_change, "anchors": anchors}
                ],
                links=[],
            )
        else:
            obj.update(parts=anchors)
        content = [{"type": "output_text", "text": json.dumps(obj)}]
        if terminal in {"refusal", "mixed"}:
            if terminal == "refusal":
                content.clear()
            content.append({"type": "refusal", "refusal": "private marker"})
        return home.parse_response(
            {
                "model": packet.model,
                "service_tier": "default",
                "status": "incomplete" if terminal == "truncated" else "completed",
                "incomplete_details": {"reason": "max_output_tokens"}
                if terminal == "truncated"
                else None,
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "status": "incomplete"
                        if terminal in {"partial", "truncated"}
                        else "completed",
                        "content": content,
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
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv(
        "DANTE_UAT_INTERPRETATION_ROUTES", manifest.digest if case != "disabled" else "0" * 64
    )
    if live:
        monkeypatch.setenv(
            "DANTE_UAT_CHAT_KEY_FILE", str(Path.home() / ".config/dante/secrets/openai-api-key")
        )
    else:
        monkeypatch.setattr(home, "credential", lambda: "unused")
    async with clients(scene) as (client, other):
        if busy:
            from datetime import timedelta
            from zoneinfo import ZoneInfo

            async with scene.factory.begin() as db:
                at = await database_clock(db)
            tomorrow = at.astimezone(ZoneInfo(scene.ctx.effective_zone_id)).date() + timedelta(
                days=1
            )
            preview, _ = await exchange_turn(
                other, message(f"Crea evento Laboratorio il {tomorrow} alle 15 per 180 minuti")
            )
            await exchange_turn(other, message("Confermo", preview), changed=True)
        if case in {"correct", "demoted"}:
            await exchange_turn(other, message("Per Ceramica preferisco 20 minuti nel pomeriggio"))
        prior, _ = await exchange_turn(client, message("Ogni martedì pranzo alle 13"))
        before = await profile(other)
        assert not packets
        if structured_mode.removeprefix("live-").startswith("natural-"):
            prior = await counted_prior(client, prior)
        cmd = message(query, prior).model_copy(update={"language": language})
        await lose_response(client, "chat/send", cmd.model_dump(mode="json"))
        if terminal:
            expected_outcome = {
                "partial": "invalid",
                "mixed": "invalid",
                "refusal": "refused",
                "truncated": "incomplete",
                "transport": "unknown",
                "changed": "completed",
            }[terminal]
            expected_state = (
                expected_outcome
                if expected_outcome in {"completed", "refused", "unknown"}
                else "failed"
            )
            for _ in range(2):
                response = await client.post("chat/send", json=cmd.model_dump(mode="json"))
                assert response.status_code == 200, response.json().get("code")
                receipt = ChatReceipt.model_validate(response.json())
                assert receipt.state == expected_state
                assert (len(packets), receipt.timeline_changed) == (1, False)
            assert await profile(other) == before
            check_diagnostics(metered=True)
            assert signals == [
                {
                    "unknown": Signal.P2_UNAVAILABLE,
                    "invalid": Signal.P2_MALFORMED,
                    "incomplete": Signal.P2_INCOMPLETE,
                    "refused": Signal.P2_REFUSED,
                    "completed": Signal.P2_INVALID,
                }[expected_outcome]
            ]
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, receipt.turn)
                assert row
                assert not row.timeline_action
                assert not row.availability_receipt
                assert not row.proposal_revision
                assert "private marker" not in (row.answer or "")
                assert "segments" not in (row.answer or "")
                assert not await db.scalar(
                    select(MemoryReceiptRow).where(MemoryReceiptRow.request_ref == cmd.request)
                )
                (attempt_row,) = list(
                    await db.scalars(
                        select(ChatAttemptRow).where(ChatAttemptRow.turn_ref == receipt.turn)
                    )
                )
                assert attempt_row.outcome == expected_outcome
                if terminal == "transport":
                    assert attempt_row.input_tokens is None
                    assert attempt_row.output_tokens is None
                    assert attempt_row.charge == attempt_row.reserved
                else:
                    assert attempt_row.input_tokens == 60
                    assert attempt_row.output_tokens == 30
                assert row.charge == attempt_row.charge > 0
                if kind is Profile.MOVE:
                    assert days == [await personal_day(db, scene.ctx, d) for d in (DAY, NEXT)]
            return
        if case == "race" or blocked or changed_subject:
            replay = await client.post("chat/send", json=cmd.model_dump(mode="json"))
            assert replay.status_code == 200
            receipt = ChatReceipt.model_validate(replay.json())
            assert receipt.state == "stopped"
            if blocked or changed_subject:
                assert not receipt.timeline_changed
                assert "X-Dante-Chat-Sync" not in replay.headers
                for viewer in (client, other):
                    page = await viewer.post("chat/window", json={"id": str(cmd.id)})
                    assert page.status_code == 200
                    assert page.headers["cache-control"] == "no-store"
                    last = page.json()["turns"][-1]
                    assert last["id"] == str(receipt.turn)
                    assert last["answer"] is None
                    assert last["status"] == "stopped"
                recovered = await client.post(
                    "chat/outcome", json={"id": str(cmd.id), "request": str(cmd.request)}
                )
                assert recovered.status_code == 200
                assert recovered.headers["cache-control"] == "no-store"
                assert recovered.json()["turn_state"] == "stopped"
                assert recovered.json()["sync"] == []
                assert recovered.json()["parts"] == []
            answer = ""
        else:
            receipt, answer = await exchange_turn(client, cmd)
            assert await exchange_turn(client, cmd) == (receipt, answer)
        assert "segments" not in answer
        assert "claims" not in answer
        after = await profile(other)
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, receipt.turn)
            assert row
            assert row.question == query
            attempts = list(
                await db.scalars(
                    select(ChatAttemptRow).where(ChatAttemptRow.turn_ref == receipt.turn)
                )
            )
            expected = {
                "disabled": Signal.P2_UNAVAILABLE,
                "capacity": Signal.P2_UNAVAILABLE,
                "race": Signal.P2_STALE,
                "revoked": Signal.P2_STALE,
                "missing": Signal.P2_INVALID,
                "wrong-scope": Signal.P2_INVALID,
                "withdrawn": Signal.P2_INVALID,
                "wrong-revision": Signal.P2_INVALID,
                "lost-revision": Signal.P2_INVALID,
                "inverse": Signal.P2_INVALID,
                "misbound": Signal.P2_INVALID,
                "no-link": Signal.P2_INVALID,
                "demoted": Signal.P2_INVALID,
                "transferred": Signal.P2_INVALID,
                "lost-choice": Signal.P2_INVALID,
                "lost-veto": Signal.P2_INVALID,
                "lost-ban": Signal.P2_INVALID,
                "shift-week": Signal.P2_INVALID,
                "missing-week": Signal.P2_INVALID,
                "wrong-target-scope": Signal.P2_INVALID,
                "lost-condition": Signal.P2_INVALID,
                "series": Signal.P2_INVALID,
                "rollback": Signal.P2_CONFLICT,
                "other-receipt": Signal.P2_CONFLICT,
            }
            check_diagnostics(metered=bool(attempts))
            assert signals == [
                Signal.P2_STALE
                if blocked or changed_subject
                else expected.get(case, Signal.P2_MATCH)
            ]
            if changed_subject:
                if case == "generation":
                    assert after.generation == before.generation + 1
                    assert after.revision == before.revision
                    before = before.model_copy(update={"generation": after.generation})
                assert rolled_back == (case == "expired-owner")
                assert after == before
                assert row.answer is None
                assert not await db.scalar(
                    select(MemoryReceiptRow).where(MemoryReceiptRow.request_ref == cmd.request)
                )
                if case == "rebound-before":
                    assert not packets
                    assert not attempts
                    assert not row.charge
                    return
            if blocked:
                assert withdrawals == [after]
                assert not after.entries
                assert before.declarations
                assert after.declarations
                assert after.declarations.periods_blocked == (case != "withdraw-returned")
                assert after.declarations.items == before.declarations.items
                assert [v.minute for v in after.declarations.items] == [780]
                assert row.answer is None
                assert not row.timeline_action
                assert not row.proposal_revision
                assert not row.availability_receipt
                assert not await db.scalar(
                    select(MemoryReceiptRow).where(MemoryReceiptRow.request_ref == cmd.request)
                )
                if case == "withdraw-before":
                    assert not packets
                    assert not attempts
                    assert row.charge == 0
                    return
            if case in {"disabled", "capacity"}:
                if case == "capacity":
                    assert not row.timeline_action
                    assert row.charge == 0
                    assert days == [await personal_day(db, scene.ctx, d) for d in (DAY, NEXT)]
                    assert not await db.scalar(select(PlanMoveReceiptRow))
                assert (len(attempts), len(packets)) == (0, 0)
                assert after == before
                return
            assert len(packets) == 1
            (attempt,) = attempts
            assert attempt.outcome == "completed"
            assert attempt.route == manifest.digest
            assert attempt.charge > 0
            if blocked or changed_subject:
                assert row.charge == attempt.charge
                return
            if live:
                print(  # noqa: T201
                    "HOME_PROFILE",
                    case,
                    language,
                    attempt.model,
                    attempt.input_tokens,
                    attempt.output_tokens,
                    attempt.charge,
                )
            if kind is Profile.MOVE:
                assert days == [await personal_day(db, scene.ctx, d) for d in (DAY, NEXT)]
                assert not await db.scalar(select(PlanMoveReceiptRow))
                assert not await move_receipt.cards(db, scene.ctx, 3600)
            if case == "preview":
                assert "Simulazione" in answer
                assert "Notifiche" not in answer
            if case == "free-window":
                from dante.modules.chat.availability import Historical
                from dante.modules.chat.contracts import LimitPart

                assert row.availability_receipt
                limited = Historical.load(row.availability_receipt)
                assert isinstance(limited.reading, LimitPart)
                assert limited.reading.reason == "needs_input"
                assert not limited.offer
                assert not limited.conditional
                assert not row.timeline_action
                assert after == before
                assert answer == (
                    "The requested duration exceeds the specified time window."
                    if en
                    else "La durata richiesta supera la fascia indicata."
                )
            elif (
                busy
                or case in {"compound-window", "spoken-window", "compact-window"}
                or (choice and case != "lost-choice")
                or case
                in {
                    "availability",
                    "guarded",
                    "monitor",
                    "cancel-monitor",
                    "unclear-monitor",
                }
            ):
                assert row.availability_receipt, answer
                from dante.modules.chat.availability import Historical
                from dante.modules.chat.contracts import ReadPart

                history = Historical.load(row.availability_receipt)
                assert history.matches(row.chat_ref, row.turn_ref, cmd.request)
                assert not history.matches(row.chat_ref, uuid7(), cmd.request)
                assert isinstance(history.reading, ReadPart)
                assert history.reading.result == ("NO_WINDOW" if busy else "WINDOW")
                if case in {"compound-window", "spoken-window", "compact-window"}:
                    window = history.reading.window
                    assert window
                    required_minutes = {
                        "compound-window": 77,
                        "spoken-window": 45,
                        "compact-window": 53,
                    }[case]
                    if case == "compact-window":
                        from zoneinfo import ZoneInfo

                        local = window.start.astimezone(ZoneInfo(scene.ctx.effective_zone_id))
                        assert (local.hour, local.minute) == (15, 15)
                    assert (window.end - window.start).total_seconds() == required_minutes * 60
                    assert not history.conditional
                if choice:
                    assert history.conditional
                    expected_delivery = (
                        "NOT_REQUESTED"
                        if case == "choice-withdrawn"
                        else "CONDITION_FALSE"
                        if not busy
                        else "REFUSED"
                        if case == "unavailable-choice"
                        else "UNRESOLVED"
                    )
                    assert history.conditional.admission == expected_delivery
                    prompt = (
                        "Would you like an alert on detection or a final summary?"
                        if en
                        else "Vuoi un avviso al rilevamento o un riepilogo finale?"
                    )
                    assert (prompt in answer) == (expected_delivery == "UNRESOLVED")
                    assert not history.offer
                if busy and case == "monitor":
                    assert history.offer
                    assert history.can_issue(scene.fence)
                    assert history.offer.cadence == 15
                    assert history.offer.minutes == 45
                    assert history.offer.deadline.hour == 14
                else:
                    assert not history.offer
                if history.conditional:
                    assert history.conditional.admission != "ACCEPTED"
                    assert history.conditional.current is None
                assert not row.timeline_action
                assert after == before
            elif case in {"preview", "early"}:
                assert "11:30" in answer, answer
                assert not row.timeline_action
                assert after == before
            elif case == "move":
                assert "11:30" in answer
                assert row.timeline_action
                assert after == before, answer
            elif linked_success:
                (entry,) = after.entries
                assert entry.target == target
                minutes_changed = positioned or case in {"duration", "combined"}
                period_changed = case != "duration"
                wanted = {
                    ("minutes", False, 45, not minutes_changed),
                    ("period", False, "evening", not period_changed),
                }
                if minutes_changed:
                    wanted.add(("minutes", True, 30, True))
                if period_changed:
                    wanted.add(("period", True, "morning", True))
                assert len(entry.fields) == len(wanted)
                assert {
                    (f.dimension, f.weekly, f.minutes or f.period, f.effective)
                    for f in entry.fields
                } == wanted
                assert after.generation == before.generation + 1
                assert not row.timeline_action
            elif case in {"memory", "revision", "free", "unrelated"} or scoped:
                assert after.entries, answer
                (entry,) = after.entries
                assert entry.target == target
                assert after.generation == before.generation + 1
                assert {f.dimension: f.minutes or f.period for f in entry.fields} == {
                    "minutes": 30
                    if revising
                    else 87
                    if "natural-length" in structured_mode
                    else 45,
                    "period": "morning" if revising else "evening",
                }
                if revising:
                    assert "45 min" not in answer
                    assert "30 min" in answer
                assert not row.timeline_action
                assert len(entry.fields) == 2
                for field in entry.fields:
                    assert field.weekly == (case == "weekly")
                    if field.weekly:
                        from datetime import timedelta
                        from zoneinfo import ZoneInfo

                        from dante.platform.time import local_day_utc_bounds

                        zone_id = scene.ctx.effective_zone_id
                        accepted_day = row.created_at.astimezone(ZoneInfo(zone_id)).date()
                        monday = accepted_day + timedelta(days=7 - accepted_day.weekday())
                        assert field.until == local_day_utc_bounds(monday, zone_id)[0]
                    assert field.pending == (case == "future")
                    assert field.effective == (case != "future")
                    if case == "future":
                        from dante.platform.time import local_day_utc_bounds

                        assert (
                            field.since
                            == local_day_utc_bounds(NEXT, scene.ctx.effective_zone_id)[0]
                        )
            elif case == "race":
                assert [f.minutes for e in after.entries for f in e.fields] == [25]
            else:
                assert after == before
                assert (row.timeline_action, row.availability_receipt) == (None, None)
                assert rolled_back == (case == "rollback")
        if choice and case != "lost-choice":
            # Same decision from the native owner, without another model invocation.
            native_question = (
                "Check if I have 45 consecutive minutes tomorrow between 3 pm and 6 pm"
                if en
                else "Controlla se domani tra le 15 e le 18 ho 45 minuti consecutivi"
            )
            native_question += ", " + query.split(". ", 1)[1]
            native_cmd = message(native_question).model_copy(update={"language": language})
            native_receipt, native_answer = await exchange_turn(other, native_cmd)
            assert await exchange_turn(other, native_cmd) == (native_receipt, native_answer)
            assert (prompt in native_answer) == (prompt in answer)
            for session, original_cmd, result in (
                (client, cmd, receipt),
                (other, native_cmd, native_receipt),
            ):
                outcome = await session.post(
                    "chat/outcome",
                    json={"id": str(original_cmd.id), "request": str(original_cmd.request)},
                )
                assert outcome.status_code == 200
                detail = outcome.json()
                assert detail["turn"] == str(result.turn)
                assert "watches" not in detail["sync"]
                read_part, watch_part = detail["parts"]
                assert read_part["result"] == ("NO_WINDOW" if busy else "WINDOW")
                assert watch_part["admission"] == expected_delivery
                assert not watch_part.get("current")
                async with scene.factory.begin() as db:
                    persisted = await db.get(ChatTurnRow, result.turn)
                    assert persisted
                    assert persisted.availability_receipt
                    assert not Historical.load(persisted.availability_receipt).offer
                    assert not persisted.timeline_action
                    if result == native_receipt:
                        assert persisted.charge == 0
            assert len(packets) == 1
            assert await profile(other) == before
        adopted = case in {"memory", "revision", "free"} or linked_success or scoped
        if adopted:
            assert after.entries
            assert all(f.source_available for e in after.entries for f in e.fields)
            without_origin = [
                e.model_copy(
                    update={
                        "fields": [
                            f.model_copy(update={"source_available": False}) for f in e.fields
                        ]
                    }
                )
                for e in after.entries
            ]
            if case == "combined" and not live:
                # A lost or mismatched attempt invalidates only the link.
                # Try a real route for another purpose or language as well.
                from psycopg.rows import dict_row

                from dante.modules.chat.retrieval import recover_cut
                from dante.modules.memory.evidence import Checkpoint, rebuild
                from dante.modules.memory.evidence import manifest as memory_manifest
                from dante.modules.memory.owner import MemoryConflictError

                async with scene.factory.begin() as db:
                    trusted = Checkpoint(
                        scene.ctx.principal.account_ref,
                        scene.ctx.self_person_ref,
                        after.generation,
                        after.revision,
                        "COMMITTED",
                        await memory_manifest(db, scene.ctx),
                    )
                    assert await rebuild(
                        db, scene.ctx, now=await database_clock(db), independent=trusted
                    )
                    await recover_cut(db, scene.ctx, cmd.id, independent=trusted)
                with scene.admin() as conn, conn.cursor(row_factory=dict_row) as cursor:
                    original = cursor.execute(
                        "SELECT * FROM dante.chat_attempt WHERE turn_ref = %s AND ordinal = 1",
                        (receipt.turn,),
                    ).fetchone()
                assert original
                update_attempt = (
                    "UPDATE dante.chat_attempt SET outcome=%(outcome)s, ordinal=%(ordinal)s, "
                    "model=%(model)s, strategy=%(strategy)s, route=%(route)s, "
                    "tariff=%(tariff)s, policy=%(policy)s WHERE attempt_ref=%(attempt_ref)s"
                )

                other_language = "it" if en else "en"
                wrong = home_gateway.interpretation(Profile.MEMORY, other_language)
                other_purpose = home_gateway.interpretation(Profile.MOVE, language)
                for delta in (
                    {"outcome": "invalid"},
                    {"ordinal": 2},
                    {"model": "other"},
                    {"strategy": "dialogue"},
                    {"route": "0" * 64},
                    {"tariff": "other"},
                    {"policy": wrong.policy, "route": wrong.digest},
                    {"policy": other_purpose.policy, "route": other_purpose.digest},
                ):
                    with scene.admin() as conn:
                        conn.execute(update_attempt, {**original, **delta})
                    try:
                        assert (await profile(other)).entries == without_origin
                        async with scene.factory.begin() as db:
                            with pytest.raises(MemoryConflictError):
                                await rebuild(
                                    db, scene.ctx, now=await database_clock(db), independent=trusted
                                )
                            with pytest.raises(MemoryConflictError):
                                await recover_cut(db, scene.ctx, cmd.id, independent=trusted)
                    finally:
                        with scene.admin() as conn:
                            conn.execute(update_attempt, original)
                assert await profile(other) == after
        if linked_success or scoped or case in {"free", "revision"}:
            native = (
                "For Ceramica I prefer 45 minutes in the evening"
                if en
                else "Per Ceramica preferisco 45 minuti la sera"
            )
            if revising:
                native = (
                    "For Ceramica I prefer 30 minutes in the morning"
                    if en
                    else "Per Ceramica preferisco 30 minuti la mattina"
                )
            elif scoped:
                native += ", " + scope
            elif case == "combined":
                native += (
                    ". This week I prefer mornings for half an hour"
                    if en
                    else ". Questa settimana preferisco la mattina per mezz'ora"
                )
            elif linked_success:
                native += ". " + query.split(". ", 1)[1]
            native_receipt, _ = await exchange_turn(
                other, message(native).model_copy(update={"language": language})
            )
            assert native_receipt.turn != receipt.turn
            assert (await profile(other)).entries == after.entries
            assert len(packets) == 1
        if adopted:
            # D1 applies to the validated source even after its transcript disappears.
            page = (await client.post("chat/window", json={"id": str(cmd.id)})).json()
            removed = await client.post(
                "chat/change",
                json={
                    "id": str(cmd.id),
                    "turn": page["head"],
                    "revision": page["item"]["revision"],
                    "action": "delete",
                },
            )
            assert removed.status_code == 200
            detached = await profile(other)
            assert detached.entries == without_origin
            assert len(packets) == 1
        if case == "move":
            await exchange_turn(client, message("Confermo", receipt), changed=True)
            assert len(packets) == 1


@pytest.mark.parametrize(
    ("directive", "veto", "connector", "approve", "title"),
    [
        (
            "Crea attività Tessitura il 2090-03-07 alle 10 per trentotto minuti",
            "non salvare le mie preferenze",
            ", ma ",
            "Confermo",
            "Tessitura",
        ),
        (
            "Create event Orchid on 2090-03-07 at 14 for forty-six minutes",
            "do not store my preferences",
            " but ",
            "Confirm",
            "Orchid",
        ),
        (
            "Crea routine Incisione ogni giorno da 2090-03-08 alle 11 per 3 volte",
            "Non memorizzare le mie preferenze",
            ". ",
            "Confermo serie",
            "Incisione",
        ),
    ],
)
@pytest.mark.parametrize("multiline", [False, True])
async def test_independent_calendar_command_with_local_memory_veto(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    directive: str,
    veto: str,
    multiline: bool,
    connector: str,
    approve: str,
    title: str,
) -> None:
    from unittest.mock import AsyncMock

    transport = AsyncMock(side_effect=AssertionError("unexpected external transfer"))
    monkeypatch.setattr(home, "exchange", transport)
    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    lang = "en" if approve == "Confirm" else "it"

    def cmd(text: str, prior: ChatReceipt | None = None) -> ChatSend:
        return message(text, prior).model_copy(update={"language": lang})

    async with clients(scene) as (client, other):
        before = await profile(other)
        if not multiline:
            directive = directive.replace("trentotto minuti", "38 minuti").replace(
                "forty-six minutes", "46 minutes"
            )
        ordinary, standard = await exchange_turn(client, cmd(directive))
        assert title in standard
        assert not ordinary.timeline_changed
        reversed_turn, reverse = await exchange_turn(client, cmd(veto + ". " + directive))
        assert reverse == standard
        await exchange_turn(client, cmd("No", reversed_turn))
        for text_value in (
            directive + " " + ("only if " if lang == "en" else "solo se ") + veto,
            "«" + directive + connector + veto + "»",
            directive + connector + veto + ". " + directive,
        ):
            denied, _ = await exchange_turn(client, cmd(text_value))
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, denied.turn)
                assert row
                assert not row.timeline_action
                assert not row.proposal_revision
        personal = (
            "Remember that I prefer to spend 35 minutes on Ceramica in the evening"
            if lang == "en"
            else "Ricordati che preferisco dedicare 35 minuti a Ceramica la sera"
        )
        for first, last in ((directive, personal), (personal, directive)):
            for grouped in (
                (veto, first, last),
                (first, veto, last),
                (first, last, veto),
            ):
                sep = ".\nAlso, " if lang == "en" else ";\r\nInoltre, "
                guarded = cmd((sep if multiline else ". ").join(grouped))
                allowed, preview = await exchange_turn(client, guarded)
                assert preview == standard
                assert (allowed, preview) == await exchange_turn(client, guarded)
                assert await profile(other) == before
                async with scene.factory.begin() as db:
                    from dante.modules.chat import presentation

                    source = await db.get(ChatTurnRow, allowed.turn)
                    assert source
                    assert source.timeline_action
                    assert not source.proposal_revision
                    await db.refresh(source, ["presentation_state"])
                    assert presentation.stored(source.presentation_state).summary_excluded
                await exchange_turn(client, cmd("No", allowed))
        query = cmd(directive + connector + veto)
        offered, reply = await exchange_turn(client, query)
        assert reply == standard
        assert await profile(other) == before
        confirmation = cmd(approve, offered)
        await lose_response(client, "chat/send", confirmation.model_dump(mode="json"))
        accepted, answer = await exchange_turn(client, confirmation, changed=True)
        assert await exchange_turn(client, confirmation, changed=True) == (accepted, answer)
        assert await profile(other) == before
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, offered.turn)
            assert row
            assert row.question == query.question

            await db.refresh(row, ["presentation_state"])
            assert presentation.stored(row.presentation_state).summary_excluded
            assert row.timeline_action
            assert not row.proposal_revision
            assert not await db.scalar(select(ChatAttemptRow))
            assert not await db.scalar(select(MemoryReceiptRow))
        transport.assert_not_awaited()


async def test_equivalent_plan_with_veto_does_not_teach_a_preference(scene: Scenario) -> None:

    from dante.modules.chat import presentation
    from dante.modules.chat.contracts import ChatWindow
    from dante.modules.chat.history import window
    from dante.modules.chat.service import admit

    s = scene
    chat, surface = uuid7(), uuid7()
    head: UUID | None = None

    async def send(message: str, event: UUID | None = None) -> str:
        nonlocal head
        command = ChatSend(
            id=chat,
            request=uuid7(),
            head=head,
            parent=head,
            question=message,
            presentation_ref=event,
        )
        async with s.factory.begin() as db:
            result, job = await admit(
                db, s.ctx.principal, command, 3600, identity=s.ctx, surface=surface
            )
            assert job is None
            assert result.turn
            head = result.turn
            row = await db.get(ChatTurnRow, head)
            assert row
            return row.answer or ""

    await send("Crea attività Scultura il 2090-03-07 alle 12 per 60 minuti")
    assert "Timeline aggiornata" in await send("Confermo")
    plan = "Organizza il {day} dalle 10 alle 15: Restauro 60 minuti solo 12-13, sposta Scultura del {day}"

    preview = await send(plan.format(day="2090-03-07") + ", ma non salvare le mie preferenze")
    assert "Confermo piano 2" in preview
    async with s.factory.begin() as db:
        page = await window(
            db,
            s.ctx.principal.account_ref,
            ChatWindow(id=chat),
            ctx=s.ctx,
            session=s.ctx.principal.auth_session_ref,
            surface=surface,
        )
        event = page.presentation
        assert event
        assert len(event.ordered_options) == 2
        await presentation.acknowledge(db, s.ctx, 3600, event)
    assert "Timeline aggiornata" in await send("Confermo piano 2", event.event_ref)
    async with s.factory.begin() as db:
        committed = await db.get(ChatTurnRow, head)
        assert committed
        await db.refresh(committed, ["presentation_state"])
        proof = presentation.stored(committed.presentation_state)
        assert proof.reply_to == event.event_ref
        assert proof.period_review is None
        assert not await db.scalar(select(MemoryReceiptRow))


@pytest.mark.parametrize(
    ("cadence", "count"),
    [
        ("ogni giorno", 62),
        ("ogni giorno", 63),
        ("ogni settimana", 9),
        ("ogni settimana", 10),
        ("ogni settimana", 100),
        ("ogni settimana", 101),
        ("ogni giorno", 730),
        ("ogni lunedì", 105),
        ("ogni domenica", 3),
        ("ogni domenica", 2),
        ("ogni domenica", 1),
    ],
)
async def test_series_delivery_reconciles_exact_civil_coordinates(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, cadence: str, count: int
) -> None:
    from datetime import UTC, date, datetime, time, timedelta, tzinfo
    from zoneinfo import ZoneInfo

    from dante.modules.chat import service
    from dante.modules.chat.change_basis import Bundle

    class Clock:
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return datetime(2026, 12, 25, 12, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(service, "datetime", Clock)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    zone = ZoneInfo("Europe/Rome")
    start = date(2027, 1, 4)
    wall = time(18)
    until = None
    stop = f"per {count} volte"
    step = 1 if cadence == "ogni giorno" else 7
    dates = [start + timedelta(days=i * step) for i in range(count)]
    if cadence == "ogni lunedì":
        stop = "per due anni"
        until = date(2029, 1, 4)
        assert dates[-1] == date(2029, 1, 1)
    if cadence == "ogni domenica":
        wall = time(2, 30)
        if count == 1:
            dates = [date(2027, 10, 31)]
            stop = "per 1 volta"
        else:
            dates = [date(2027, 3, 21), date(2027, 4, 4), date(2027, 4, 11)][:count]
            if count == 2:
                until = date(2027, 4, 5)
                stop = f"fino al {until} escluso"
    command = f"Crea routine Lettura {cadence} dal {dates[0]} alle {wall:%H:%M} {stop}"

    def inventory() -> tuple[int, ...]:
        with scene.admin() as conn:
            row = conn.execute("""SELECT (SELECT count(*) FROM dante.routine),
                (SELECT count(*) FROM dante.occurrence_generation),
                (SELECT count(*) FROM dante.occurrence_checkpoint_operation),
                (SELECT count(*) FROM dante.session)""").fetchone()
            assert row
            return tuple(row)

    async with clients(scene) as (client, other):
        before = inventory()
        personal = await profile(other)
        if count == 730:
            _, refusal = await exchange_turn(
                client, message(command.replace("730 volte", "731 volte"))
            )
            assert "Nessuna modifica" in refusal
        if count == 105:
            denied, clarify = await exchange_turn(
                client,
                message("Crea routine Ricerca ogni giorno dal 2028-02-29 alle 18 per un anno"),
            )
            assert "anniversario" in clarify
            async with scene.factory.begin() as db:
                blocked = await db.get(ChatTurnRow, denied.turn)
                assert blocked
                assert not blocked.timeline_action
        preview, answer = await exchange_turn(client, message(command))
        assert f"x {count} " in answer, answer
        assert f"{dates[0]} → {dates[-1]}" in answer
        assert f"{wall:%H:%M}" in answer
        if until:
            assert f"Fine esclusa {until}" in answer
        assert inventory() == before
        confirmation = message("Confermo serie", preview)
        await lose_response(client, "chat/send", confirmation.model_dump(mode="json"))
        boundary = until or dates[-1] + timedelta(days=1)
        windows = [
            (dates[0] + timedelta(days=i), min(boundary, dates[0] + timedelta(days=i + 62)))
            for i in range(0, (boundary - dates[0]).days, 62)
        ]
        expected = (before[0] + 1, before[1] + count, before[2] + len(windows), before[3])
        assert inventory() == expected
        receipt, committed = await exchange_turn(client, confirmation, changed=True)
        assert "Timeline aggiornata" in committed
        assert await exchange_turn(client, confirmation, changed=True) == (receipt, committed)
        _, again = await exchange_turn(client, message("Confermo serie", receipt))
        assert "Nessuna" in again
        assert inventory() == expected
        async with scene.factory.begin() as db:
            logged = await db.get(ChatTurnRow, receipt.turn)
            assert logged
            assert logged.timeline_action
            bundle = Bundle.model_validate_json(logged.timeline_action)
            assert bundle.state == "applied"
            assert bundle.personal is None
            assert bundle.preference_basis is None
            (created,) = bundle.steps
            assert created.subject
            assert created.recurrence_state
        with scene.admin() as conn:
            stored = conn.execute(
                """SELECT g.governing_recurrence_state_ref,c.generated_date,c.generated_wall_time,c.zone_id,c.resolved_at
                FROM dante.occurrence_generation g JOIN dante.occurrence_generation_calendar c USING(occurrence_ref)
                WHERE g.source_native_ref=%s ORDER BY c.generated_date""",
                (created.subject,),
            ).fetchall()
            assert stored == [
                (
                    created.recurrence_state,
                    day,
                    wall,
                    zone.key,
                    datetime.combine(day, wall, zone).astimezone(UTC),
                )
                for day in dates
            ]
            assert (
                conn.execute(
                    """SELECT start_date,end_date_exclusive FROM dante.occurrence_checkpoint_operation
                WHERE source_native_ref=%s ORDER BY start_date""",
                    (created.subject,),
                ).fetchall()
                == windows
            )
        assert await profile(client) == personal
        assert await profile(other) == personal


@pytest.mark.parametrize("event", [False, True])
async def test_series_excludes_an_independent_native_commit(scene: Scenario, event: bool) -> None:
    from datetime import UTC, date, datetime

    from dante.modules.chat import changes
    from dante.modules.chat.change_basis import Run
    from dante.modules.intelligence.application.change_intent import Change
    from dante.modules.temporal.personal_plan import ProtectedPlanError

    # A standalone producer would commit before Home could record the receipt.
    def inventory() -> tuple[int, ...]:
        with scene.admin() as conn:
            row = conn.execute("""SELECT (SELECT count(*) FROM dante.routine),
                (SELECT count(*) FROM dante.event),
                (SELECT count(*) FROM dante.occurrence_generation),
                (SELECT count(*) FROM dante.occurrence_checkpoint_operation)""").fetchone()
            assert row
            return tuple(row)

    before = inventory()
    change = Change(
        kind="routine",
        event=event,
        title="Rotazione",
        value="daily",
        day=date(2090, 3, 7),
        minute=600,
        occurrence_count=63,
    )
    rejected = False
    async with scene.factory() as db:
        async with db.begin_nested():
            try:
                run = Run(db, scene.factory, scene.ctx, datetime(2089, 1, 1, tzinfo=UTC), True)
                preview = await changes.preview(run, (change,), 1)
                await changes.commit(run, preview, uuid7())
            except ProtectedPlanError:
                rejected = True
        await db.rollback()
    assert inventory() == before
    assert rejected


async def test_native_sessions_expire_with_the_owning_savepoint(scene: Scenario) -> None:
    from dataclasses import replace
    from datetime import UTC, datetime

    from sqlalchemy import text

    from dante.modules.chat.change_basis import Run
    from dante.modules.temporal.personal_plan import ProtectedPlanError

    now = datetime(2089, 1, 1, tzinfo=UTC)
    async with scene.factory.begin() as db, scene.factory.begin() as other:
        with pytest.raises(ProtectedPlanError):
            await Run.bind(db, scene.ctx, now, True)
        async with db.begin_nested():
            run = await Run.bind(db, scene.ctx, now, True)
            with pytest.raises(ProtectedPlanError):
                replace(run, db=other)
            with pytest.raises(ProtectedPlanError):
                run.factory.configure(bind=await other.connection())
            with pytest.raises(ProtectedPlanError):
                run.factory(join_transaction_mode="control_fully")
            # Two native sessions share the owner's backend and transaction.
            identity = text("SELECT pg_backend_pid(), pg_current_xact_id()::text")
            original = (await db.execute(identity)).one()
            for _ in range(2):
                async with run.factory.begin() as native:
                    assert (await native.execute(identity)).one() == original
            deferred = run.factory()
        # Same session, same physical transaction, different savepoint.
        async with db.begin_nested():
            async with deferred:
                with pytest.raises(ProtectedPlanError):
                    await deferred.execute(identity)
            assert (await db.execute(identity)).one() == original
            with pytest.raises(ProtectedPlanError):
                run.factory()
            with pytest.raises(ProtectedPlanError):
                replace(run, operation="expired")
    with pytest.raises(ProtectedPlanError):
        run.factory()


@pytest.mark.parametrize("kind", ["routine", "evento ricorrente"])
async def test_series_and_checkpoints_roll_back_with_home_receipt(
    scene: Scenario, kind: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.chat.change_basis import Bundle
    from dante.modules.chat.service import admit, replay_committed
    from dante.platform.http.problem import ProblemError

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    ctx = scene.ctx
    create = message(f"Crea {kind} Rotazione ogni giorno da 2090-03-07 alle 10 per 63 volte")
    async with scene.factory.begin() as db:
        preview, job = await admit(db, ctx.principal, create, 3600, identity=ctx)
        assert not job
    confirm = message("Confermo serie", preview)

    def inventory() -> tuple[int, ...]:
        with scene.admin() as conn:
            row = conn.execute(
                """SELECT (SELECT count(*) FROM dante.routine),
                (SELECT count(*) FROM dante.event),
                (SELECT count(*) FROM dante.occurrence_generation),
                (SELECT count(*) FROM dante.occurrence_checkpoint_operation),
                (SELECT count(*) FROM dante.chat_turn WHERE request_ref=%s)""",
                (confirm.request,),
            ).fetchone()
            assert row
            return tuple(row)

    before = inventory()

    async def abort_before_commit() -> None:
        async with scene.factory.begin() as db:
            provisional, job = await admit(db, ctx.principal, confirm, 3600, identity=ctx)
            assert not job
            assert provisional.timeline_changed
            assert provisional.turn
            row = await db.get(ChatTurnRow, provisional.turn)
            assert row
            assert row.timeline_action
            action = Bundle.model_validate_json(row.timeline_action)
            assert action.applied_turn == provisional.turn
            assert action.steps[0].recurrence_state
            assert inventory() == before
            raise RuntimeError("abort Home after native completion")

    with pytest.raises(RuntimeError, match="abort Home"):
        await abort_before_commit()
    after_abort = inventory()
    assert after_abort == before
    async with scene.factory.begin() as db:
        with pytest.raises(ProblemError, match="conflict"):
            await replay_committed(db, ctx, confirm, 3600)
    assert inventory() == before
    # After a known rollback the caller can submit a fresh confirmation.
    fresh = message("Confermo serie", preview)
    async with scene.factory.begin() as db:
        accepted, job = await admit(db, ctx.principal, fresh, 3600, identity=ctx)
        assert not job
        assert accepted.timeline_changed
    async with scene.factory.begin() as db:
        assert await replay_committed(db, ctx, fresh, 3600) == accepted
    assert inventory() == (
        before[0] + int(kind == "routine"),
        before[1] + int(kind != "routine"),
        before[2] + 63,
        before[3] + 2,
        0,
    )


@pytest.mark.parametrize(
    ("question", "approval"),
    [
        ("Crea routine Rotazione ogni giorno da 2090-03-07 alle 12 per 3 volte", "Confermo serie"),
        ("Create event Lecture 2090-03-07 at 10 for 45 minutes", "Confirm"),
        (
            "Crea evento Pittura il 2090-03-07 alle 11 per 30 minuti; Crea evento Musica il 2090-03-07 alle 15 per 30 minuti",
            "Confermo tutte le modifiche",
        ),
    ],
)
async def test_wrong_session_cannot_consume_the_live_confirmation(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, question: str, approval: str
) -> None:
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    async with clients(scene) as (first, second):
        preview, answer = await exchange_turn(first, message(question))
        assert "Anteprima" in answer
        command = message(approval, preview)
        payload = command.model_dump(mode="json")
        refused = await second.post("chat/send", json=payload)
        assert refused.status_code == 409
        async with scene.factory.begin() as db:
            assert not await db.scalar(
                select(ChatTurnRow.turn_ref).where(ChatTurnRow.parent_ref == preview.turn)
            )
        receipt, _ = await exchange_turn(first, command, changed=True)
        recovered = await second.post("chat/send", json=payload)
        assert recovered.status_code == 200
        assert ChatReceipt.model_validate(recovered.json()) == receipt
        async with scene.factory.begin() as db:
            assert list(
                await db.scalars(
                    select(ChatTurnRow.turn_ref).where(ChatTurnRow.parent_ref == preview.turn)
                )
            ) == [receipt.turn]


async def test_series_confirmation_cannot_suspend_a_replaced_recurrence(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dataclasses import replace
    from datetime import time

    from dante.modules.temporal.recurrence import CalendarRecurrence, RecurrenceApplication
    from dante.modules.temporal.routine import RoutineApplication

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    actor = scene.ctx.self_person_ref
    routines = RoutineApplication(scene.factory)
    rules = RecurrenceApplication(scene.factory)
    async with clients(scene) as (client, other):
        proposal, _ = await exchange_turn(
            client,
            message("Crea routine Restauro ogni settimana dal 2090-03-07 alle 12 per 10 volte"),
        )
        await exchange_turn(client, message("Confermo serie", proposal), changed=True)
        (item,) = [r for r in await routines.list(self_person_ref=actor) if r.title == "Restauro"]
        preview, answer = await exchange_turn(other, message("Sospendi routine Restauro"))
        assert "Sospendi" in answer
        async with scene.factory.begin() as db:
            prior = await db.get(ChatTurnRow, preview.turn)
            assert prior
            assert prior.timeline_action
        original = await rules.get(
            owner="routine", self_person_ref=actor, owner_ref=item.routine_ref
        )
        assert original
        assert isinstance(original.recurrence, CalendarRecurrence)
        updated = await rules.replace(
            owner="routine",
            self_person_ref=actor,
            owner_ref=item.routine_ref,
            operation_id="calendar:replace",
            expected_material_state_ref=original.material_state_ref,
            recurrence=replace(original.recurrence, wall_times=(time(15),)),
        )
        assert updated.recurrence.material_state_ref != original.material_state_ref
        refused, reply = await exchange_turn(other, message("Confermo serie", preview))
        assert "Nessuna modifica" in reply
        assert (
            await rules.get(owner="routine", self_person_ref=actor, owner_ref=item.routine_ref)
            == updated.recurrence
        )
        (active,) = [
            r
            for r in await routines.list(self_person_ref=actor)
            if r.routine_ref == item.routine_ref
        ]
        assert active.lifecycle_state == "active"
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, refused.turn)
            assert row
            assert not row.timeline_action


@pytest.mark.parametrize("permanent", [False, True])
@pytest.mark.parametrize("for_series", [False, True])
@pytest.mark.parametrize("routine", [False, True])
async def test_series_delivery_lost_after_personal_retry(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    permanent: bool,
    for_series: bool,
    routine: bool,
) -> None:
    from typing import Any

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import AsyncSession

    from dante.modules.memory import owner
    from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    target = uuid7()
    with scene.admin() as conn:
        conn.execute("INSERT INTO dante.activity VALUES (%s)", (target,))
        conn.execute(
            "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
            (target, scene.ctx.self_person_ref, "Stampa"),
        )

    attempts: list[UUID] = []
    creations: list[str] = []
    method = "create_routine" if routine else "create_event"
    create = getattr(RecurringAuthoringApplication, method)
    save = owner.apply

    async def observed_create(self: RecurringAuthoringApplication, **kwargs: Any) -> Any:
        creations.append(kwargs["operation_id"])
        return await create(self, **kwargs)

    async def interrupted(
        db: AsyncSession, ctx: Any, command: MemoryChange, *args: Any, **kwargs: Any
    ) -> Any:
        attempts.append(command.request)
        result = await save(db, ctx, command, *args, **kwargs)
        await db.flush()
        if permanent or len(attempts) == 1:
            await db.execute(text("DO $$ BEGIN RAISE SQLSTATE '55P03'; END $$"))
        return result

    monkeypatch.setattr(RecurringAuthoringApplication, method, observed_create)
    monkeypatch.setattr(owner, "apply", interrupted)
    async with clients(scene) as (creator, reader):
        initial = await profile(reader)
        offer, info = await exchange_turn(
            creator,
            message(
                ("Per questa serie" if for_series else "Per Stampa")
                + " preferisco 25 minuti la sera; Crea "
                + ("routine" if routine else "evento ricorrente")
                + " Laboratorio ogni giorno dal 2090-03-07 alle 12 per 63 volte"
            ),
        )
        assert "25 min" in info
        assert not attempts
        assert not creations
        assert await profile(reader) == initial
        decision = message("Confermo serie", offer)
        body = decision.model_dump(mode="json")
        await lose_response(creator, "chat/send", body)
        assert len(attempts) == 2
        assert len(creations) == 1
        query = {"id": str(decision.id), "request": str(decision.request)}
        status = await reader.post("chat/outcome", json=query)
        assert status.status_code == 200
        assert "Stampa" not in status.text
        assert "Laboratorio" not in status.text
        restored, answer = await exchange_turn(reader, decision, changed=True)
        assert restored.turn
        assert str(restored.turn) == status.json()["turn"]
        assert attempts == [restored.turn, restored.turn]
        assert len(creations) == 1
        assert status.json()["sync"] == (
            ["timeline", "plan"] if permanent else ["timeline", "plan", "memory"]
        )
        current = await profile(reader)
        from dante.modules.chat.change_basis import Bundle

        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, restored.turn)
            assert row
            assert row.timeline_action
            logged = Bundle.model_validate_json(row.timeline_action)
            effect = logged.personal
            assert effect
            assert logged.preference_basis
            assert logged.matches(row)
            assert (effect.source, effect.operation) == (offer.turn, restored.turn)
            assert len(set(effect.attempts)) == 2
            assert logged.effects[0].attempt.dispatch not in effect.attempts
            assert effect.result == ("lock_timeout" if permanent else "adopted")
            assert effect.revision == (None if permanent else current.revision)
        if permanent:
            assert current == initial
            assert not status.json()["parts"]
            assert "Non ho salvato la preferenza" in answer
            if for_series:
                permanent = False
                _, saved_answer = await exchange_turn(
                    creator, message("Per questa serie preferisco 25 minuti la sera", restored)
                )
                (recovered,) = (await profile(reader)).entries
                assert recovered.series == ("routine" if routine else "event")
                assert {f.dimension: f.minutes or f.period for f in recovered.fields} == {
                    "minutes": 25,
                    "period": "evening",
                }
                assert "25 min" in saved_answer
                assert len(creations) == 1
        else:
            assert "Preferenza salvata" in answer
            assert status.json()["parts"][0]["result"] == "adopted"
            (entry,) = current.entries
            assert entry.series == (("routine" if routine else "event") if for_series else None)
            assert (entry.target == target) is (not for_series)
            assert {f.dimension: f.minutes or f.period for f in entry.fields} == {
                "minutes": 25,
                "period": "evening",
            }
        with scene.admin() as conn:
            assert conn.execute(
                "SELECT count(*) FROM dante.routine"
                if routine
                else "SELECT count(*) FROM dante.event"
            ).fetchone() == (1,)
            assert conn.execute("SELECT count(*) FROM dante.occurrence_generation").fetchone() == (
                63,
            )
            assert conn.execute(
                "SELECT count(*) FROM dante.occurrence_checkpoint_operation"
            ).fetchone() == (2,)


async def test_series_concurrent_confirmations_commit_one_revision(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    from dante.modules.temporal.routine import RoutineApplication

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    async with clients(scene) as (first, second):
        preview, answer = await exchange_turn(
            first, message("Crea routine Prove ogni settimana dal 2090-03-07 alle 12 per 10 volte")
        )
        assert "x 10 " in answer
        responses = await asyncio.gather(
            *(
                client.post(
                    "chat/send", json=message("Confermo serie", preview).model_dump(mode="json")
                )
                for client in (first, second)
            )
        )
        assert sorted(r.status_code for r in responses) == [200, 409]
        (receipt,) = [
            ChatReceipt.model_validate(r.json()) for r in responses if r.status_code == 200
        ]
        assert receipt.timeline_changed
        async with scene.factory.begin() as db:
            assert list(
                await db.scalars(
                    select(ChatTurnRow.turn_ref).where(ChatTurnRow.parent_ref == preview.turn)
                )
            ) == [receipt.turn]
        (created,) = [
            r
            for r in await RoutineApplication(scene.factory).list(
                self_person_ref=scene.ctx.self_person_ref
            )
            if r.title == "Prove"
        ]
        with scene.admin() as conn:
            assert conn.execute(
                """SELECT count(*), count(DISTINCT governing_recurrence_state_ref)
                 FROM dante.occurrence_generation WHERE source_native_ref=%s""",
                (created.routine_ref,),
            ).fetchone() == (10, 1)
            assert conn.execute(
                "SELECT count(*) FROM dante.occurrence_checkpoint_operation WHERE source_native_ref=%s",
                (created.routine_ref,),
            ).fetchone() == (2,)


@pytest.mark.parametrize(
    ("language", "title", "count"), [("it", "Serigrafia", 4), ("en", "Field Notes", 9)]
)
async def test_series_read_after_lost_confirmation_recomputes_only_the_authorized_projection(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, language: str, title: str, count: int
) -> None:
    from dataclasses import replace
    from datetime import UTC, date, datetime, time, tzinfo

    from dante.modules.chat import history, presentation
    from dante.modules.chat.change_basis import Bundle
    from dante.modules.chat.contracts import ChatPage
    from dante.modules.temporal.occurrence import OccurrenceApplication
    from dante.modules.temporal.recurrence import CalendarRecurrence, RecurrenceApplication
    from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
    from dante.modules.temporal.routine import RoutineApplication

    class AfterSeries:
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return datetime(2090, 4, 10, 12, tzinfo=UTC).astimezone(tz)

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    it = language == "it"
    actor = scene.ctx.self_person_ref

    def send(text: str, prior: ChatReceipt | None = None) -> ChatSend:
        return message(text, prior).model_copy(update={"language": language})

    async with clients(scene) as (creator, reader):

        async def page(key: UUID) -> ChatPage:
            response = await reader.post("chat/window", json={"id": str(key)})
            assert response.status_code == 200, response.text
            assert response.headers["cache-control"] == "no-store"
            return ChatPage.model_validate(response.json())

        initial = await profile(reader)
        command = (
            f"Crea routine {title} ogni giorno dal 2090-03-01 alle 12 per {count} volte"
            if it
            else f"Create routine {title} daily from 2090-03-01 at 12 for {count} times"
        )
        preview, info = await exchange_turn(creator, send(command))
        assert f"x {count} " in info, info
        request = send("Confermo serie" if it else "Confirm series", preview)
        await lose_response(creator, "chat/send", request.model_dump(mode="json"))
        routines = RoutineApplication(scene.factory)
        (item,) = [r for r in await routines.list(self_person_ref=actor) if r.title == title]
        snapshot = await RecurrenceApplication(scene.factory).get(
            owner="routine", self_person_ref=actor, owner_ref=item.routine_ref
        )
        assert snapshot
        monkeypatch.setattr(history, "datetime", AfterSeries)
        query = send(
            f"Quanto tempo ho registrato per la routine {title} a marzo 2090?"
            if it
            else f"How much time did I record for the routine {title} in March 2090?"
        )
        waiting = await reader.post("chat/send", json=query.model_dump(mode="json"))
        assert waiting.status_code == 200
        head = ChatReceipt.model_validate(waiting.json())
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, head.turn)
            assert row
            await db.refresh(row, ["presentation_state"])
            scope = presentation.stored(row.presentation_state).activity_time
            assert scope
            assert scope.routine
            assert scope.chosen == item.routine_ref

        # Remove the last input to the live projection in this disposable DB.
        # Neither the source command nor its receipt depends on that read.
        with scene.admin() as conn:
            conn.execute(
                "REVOKE EXECUTE ON FUNCTION dante.list_self_routine_occurrence_activities(uuid,uuid[]) FROM dante_runtime"
            )
        try:
            failed = await page(query.id)
            assert ("Non posso verificare tutte" if it else "I can't verify every") in (
                failed.turns[-1].answer or ""
            )
            confirmation, _ = await exchange_turn(creator, request, changed=True)
            async with scene.factory.begin() as db:
                logged = await db.get(ChatTurnRow, confirmation.turn)
                assert logged
                assert logged.timeline_action
                applied = Bundle.model_validate_json(logged.timeline_action)
                (step,) = applied.steps
                assert step.subject == item.routine_ref
                assert step.recurrence_state == snapshot.material_state_ref
        finally:
            with scene.admin() as conn:
                conn.execute(
                    "GRANT EXECUTE ON FUNCTION dante.list_self_routine_occurrence_activities(uuid,uuid[]) TO dante_runtime"
                )
        assert confirmation.turn
        assert await profile(reader) == initial
        for key, action in [(preview.id, "delete"), (query.id, "isolate")]:
            state = await page(key)
            body = {"id": str(key), "revision": state.item.revision, "action": action}
            if action == "delete":
                body["turn"] = str(confirmation.turn)
            assert (await reader.post("chat/change", json=body)).status_code == 200
        current = await page(query.id)
        assert current.item.isolated
        assert current.head == head.turn
        marker = f"{count} senza attività collegata" if it else f"{count} without a linked activity"
        assert marker in (current.turns[-1].answer or "")
        assert (await page(query.id)).turns == current.turns
        # D1 withdraws the explanation, invalidating older generations.
        after = await profile(reader)
        assert after.revision != initial.revision
        assert after.generation == initial.generation + 1
        assert after == initial.model_copy(
            update={"revision": after.revision, "generation": after.generation}
        )
        assert [r for r in await routines.list(self_person_ref=actor) if r.title == title] == [item]
        with scene.admin() as conn:
            assert conn.execute(
                "SELECT count(*) FROM dante.occurrence_generation WHERE source_native_ref=%s",
                (item.routine_ref,),
            ).fetchone() == (count,)
            assert conn.execute("SELECT count(*) FROM dante.session").fetchone() == (0,)
            assert conn.execute("SELECT count(*) FROM dante.chat_attempt").fetchone() == (0,)

        # Fresh chat *after* withdrawal. Cross a real history page before
        # naming the routine without using an excerpt, summary or receipt.
        filler = "Cosa ho il 2090-05-04?" if it else "What is on my calendar on 2090-05-04?"
        prior, _ = await exchange_turn(reader, send(filler))
        state = await page(prior.id)
        assert (
            await reader.post(
                "chat/change",
                json={
                    "id": str(prior.id),
                    "revision": state.item.revision,
                    "action": "isolate",
                },
            )
        ).status_code == 200
        for _ in range(19):
            response = await reader.post(
                "chat/send", json=send(filler, prior).model_dump(mode="json")
            )
            assert response.status_code == 200
            prior = ChatReceipt.model_validate(response.json())
        fresh, answer = await exchange_turn(reader, send(query.question, prior))
        assert marker in answer
        later = await page(fresh.id)
        assert later.item.isolated
        assert later.older
        older = await reader.post(
            "chat/window", json={"id": str(fresh.id), "before": str(later.turns[0].id)}
        )
        assert older.status_code == 200
        assert marker not in older.text
        assert title not in older.text
        other = await RecurringAuthoringApplication(scene.factory).create_routine(
            self_person_ref=actor,
            operation_id="independent:like-name",
            title=title,
            life_area_intent=None,
            recurrence=snapshot.recurrence,
        )
        assert marker not in ((await page(query.id)).turns[-1].answer or "")
        assert marker not in ((await page(fresh.id)).turns[-1].answer or "")
        for noun in ("quella" if it else "that one", title):
            fresh, ambiguous = await exchange_turn(
                reader, send(query.question.replace(title, noun), fresh)
            )
            assert ("Quale attività" if it else "Which activity") in ambiguous
            assert marker not in ambiguous

            assert not (await page(fresh.id)).turns[-1].activity_options

        # Same day, distinct verified starts. Neither the title nor just
        # the day suffices. Exercise both the button and the free text path.
        assert isinstance(snapshot.recurrence, CalendarRecurrence)
        await RecurrenceApplication(scene.factory).replace(
            owner="routine",
            self_person_ref=actor,
            owner_ref=other.source_ref,
            operation_id="independent:later",
            expected_material_state_ref=other.recurrence_material_state_ref,
            recurrence=replace(
                snapshot.recurrence, wall_times=(time(16),), expected_occurrence_count=2
            ),
        )
        await OccurrenceApplication(scene.factory).checkpoint(
            owner="routine",
            self_person_ref=actor,
            source_ref=other.source_ref,
            operation_id="independent:materialize",
            start_date=date(2090, 3, 1),
            end_date_exclusive=date(2090, 4, 1),
            effective_zone_id=scene.ctx.effective_zone_id,
        )
        labels = ["2090-03-01 · 12:00", "2090-03-01 · 16:00"]
        second_marker = "2 senza attività collegata" if it else "2 without a linked activity"
        for choice_text, include, exclude in (
            (labels[0], marker, second_marker),
            (
                "quella del 1 marzo 2090 alle 16" if it else "on 2090-03-01 at 16:00",
                second_marker,
                marker,
            ),
        ):
            fresh, question = await exchange_turn(reader, send(query.question, fresh))
            assert marker not in question
            assert second_marker not in question
            assert (await page(fresh.id)).turns[-1].activity_options == labels, question
            fresh, _ = await exchange_turn(reader, send("2090-03-01", fresh))
            assert (await page(fresh.id)).turns[-1].activity_options == labels
            fresh, picked = await exchange_turn(reader, send(choice_text, fresh))
            assert include in picked, picked
            assert exclude not in picked
            assert not any(t.activity_options for t in (await page(fresh.id)).turns)
        fresh, _ = await exchange_turn(reader, send(query.question, fresh))
        assert (await page(fresh.id)).turns[-1].activity_options == labels
        await RecurringAuthoringApplication(scene.factory).create_routine(
            self_person_ref=actor,
            operation_id="independent:third",
            title=title,
            life_area_intent=None,
            recurrence=snapshot.recurrence,
        )
        fresh, stale = await exchange_turn(reader, send(labels[0], fresh))
        assert marker not in stale
        assert second_marker not in stale
        for turn in (await page(fresh.id)).turns:
            assert not turn.activity_options
            assert marker not in (turn.answer or "")
            assert second_marker not in (turn.answer or "")


@pytest.mark.parametrize("kind", ["routine", "evento ricorrente"])
async def test_series_concurrent_distinct_previews_recheck_inventory(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    import asyncio

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    async with clients(scene) as (first, second):

        async def preview(client: httpx2.AsyncClient, name: str, count: int) -> ChatSend:
            receipt, answer = await exchange_turn(
                client,
                message(f"Crea {kind} {name} ogni giorno dal 2090-03-07 alle 12 per {count} volte"),
            )
            assert f"x {count} " in answer
            return message("Confermo serie", receipt)

        left = await preview(first, "Straße", 3)
        right = await preview(second, "STRASSE", 5)
        assert left.id != right.id

        async def send(client: httpx2.AsyncClient, cmd: ChatSend) -> ChatReceipt | None:
            response = await client.post("chat/send", json=cmd.model_dump(mode="json"))
            if response.status_code == 409:
                assert response.json()["code"] == "chat.conflict"
                return None
            assert response.status_code == 200, response.text
            return ChatReceipt.model_validate(response.json())

        # Overlapping SERIALIZABLE snapshots may abort one transaction before it
        # can retain a receipt. A later snapshot can commit a refusal directly.
        results = await asyncio.gather(send(first, left), send(second, right))
        assert sum(r.timeline_changed for r in results if r) == 1
        for client, cmd, prior in zip((first, second), (left, right), results, strict=True):
            retry = await send(client, cmd)
            assert retry
            if prior:
                assert retry == prior
            else:
                assert not retry.timeline_changed
                assert await send(client, cmd) == retry
            if not retry.timeline_changed:
                page = await client.post("chat/window", json={"id": str(cmd.id)})
                assert "Nessuna modifica" in page.json()["turns"][-1]["answer"]
        with scene.admin() as conn:
            assert conn.execute("""SELECT count(*), count(DISTINCT source_native_ref)
                FROM dante.occurrence_generation""").fetchone() == (
                3 if results[0] and results[0].timeline_changed else 5,
                1,
            )


def _calendar_inventory(scene: Scenario) -> tuple[int, int]:
    with scene.admin() as conn:
        counts = conn.execute(
            "SELECT (SELECT count(*) FROM dante.event), (SELECT count(*) FROM dante.activity_intention)"
        ).fetchone()
        assert counts
        return counts[0], counts[1]


def _batch(language: str) -> ChatSend:
    parts = (
        (
            "Crea evento Ceramica il 2090-03-07 alle 11 per 25 minuti",
            "Crea attività Rilievo il 2090-03-07 alle 15 per 35 minuti",
            "Crea evento Rassegna il 2090-03-08 alle 16 per 55 minuti",
        )
        if language == "it"
        else (
            "Create activity Sampling 2090-03-08 at 11 for 25 minutes",
            "Create event Survey 2090-03-09 at 14 for 35 minutes",
            "Create event Transit 2090-03-08 at 16 for 55 minutes",
        )
    )
    return message("; ".join(parts)).model_copy(update={"language": language})


@pytest.mark.parametrize("fault", ["truncated", "reordered", "other_chat", "single", "legacy"])
async def test_confirmation_requires_the_entire_preview_from_this_turn(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    import json

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    before = _calendar_inventory(scene)
    async with clients(scene) as (client, _):
        single = fault == "single"
        q = (
            message("Crea evento Forum il 2090-03-07 alle 11 per 25 minuti")
            if single
            else _batch("it")
        )
        shown, preview = await exchange_turn(client, q)
        assert "Anteprima" in preview
        other = shown
        if fault == "other_chat":
            other, _ = await exchange_turn(
                client, message(q.question.replace("Ceramica", "Teatro"))
            )
        with scene.admin() as conn:
            data = conn.execute(
                "SELECT timeline_action FROM dante.chat_turn WHERE turn_ref=%s",
                (other.turn if fault == "other_chat" else shown.turn,),
            ).fetchone()
            assert data
            doc = json.loads(data[0])
            if fault == "truncated":
                doc["steps"].pop()
            elif fault == "reordered":
                doc["steps"].reverse()
            elif single:
                doc["title"] = "Secondo titolo"
            elif fault == "legacy":
                doc.pop("turn_basis", None)
            conn.execute(
                "UPDATE dante.chat_turn SET timeline_action=%s WHERE turn_ref=%s",
                (json.dumps(doc), shown.turn),
            )
        command = message("Confermo" if single else "Confermo tutte le modifiche", shown)
        refused = await client.post("chat/send", json=command.model_dump(mode="json"))
        assert _calendar_inventory(scene) == before
        assert refused.status_code == 409


@pytest.mark.parametrize("fault", ["subject", "command", "stamp", "prior", "alien"])
async def test_inconsistent_second_effect_rolls_back_all_native_writes(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    from dante.modules.chat import changes
    from dante.modules.chat.change_basis import Run, Step
    from dante.modules.intelligence.application.change_intent import Change

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    initial = _calendar_inventory(scene)
    async with clients(scene) as (client, _):
        proposal, preview = await exchange_turn(client, _batch("en"))
        assert "All or none" in preview
        native = changes.process
        writes: list[Step] = []

        async def inconsistent(run: Run, change: Change) -> Step:
            result = await native(run, change)
            if run.operation:
                writes.append(result)
                if len(writes) == 2:
                    if fault == "prior":
                        return writes[0]
                    if fault == "command":
                        return result.model_copy(update={"change": writes[0].change})
                    if fault == "alien":
                        return result.model_copy(update={"subject": uuid7()})
                    if fault == "subject":
                        return result.model_copy(update={"subject": None})
                    return result.model_copy(update={"stamp": "0" * 64})
            return result

        monkeypatch.setattr(changes, "process", inconsistent)
        command = message("Confirm all changes", proposal).model_copy(update={"language": "en"})
        response = await client.post("chat/send", json=command.model_dump(mode="json"))
        assert len(writes) == 2
        assert _calendar_inventory(scene) == initial
        failed = ChatReceipt.model_validate(response.json())
        assert not failed.timeline_changed
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, failed.turn)
            assert row
            assert row.answer
            assert "No changes" in row.answer
            assert row.timeline_action is None
        repeated = await client.post("chat/send", json=command.model_dump(mode="json"))
        assert ChatReceipt.model_validate(repeated.json()) == failed
        assert len(writes) == 2


@pytest.mark.parametrize("language", ["en", "it"])
async def test_lost_batch_delivery_reconciles_every_part_without_redelivery(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    import json

    from dante.modules.chat.change_basis import Bundle

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    before = _calendar_inventory(scene)
    async with clients(scene) as (client, second):
        proposal, _ = await exchange_turn(client, _batch(language))
        command = message(
            "Confirm all changes" if language == "en" else "Confermo tutte le modifiche", proposal
        ).model_copy(update={"language": language})
        payload = command.model_dump(mode="json")
        await lose_response(client, "chat/send", payload)
        after = before[0] + 2, before[1] + 1
        assert _calendar_inventory(scene) == after
        query = {"id": str(command.id), "request": str(command.request)}
        status = await second.post("chat/outcome", json=query)
        assert status.status_code == 200
        assert status.json()["sync"] == ["timeline", "plan"]
        replay = await second.post("chat/send", json=payload)
        receipt = ChatReceipt.model_validate(replay.json())
        assert receipt.timeline_changed
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, receipt.turn)
            assert row
            assert row.timeline_action
            assert row.answer
            result = Bundle.model_validate_json(row.timeline_action)
            assert result.applied_turn == receipt.turn
            assert len(result.steps) == 3
            assert all(step.summary in row.answer for step in result.steps)
            assert len(result.effects) == len(result.steps)
            assert len({e.subject for e in result.effects}) == 3
            assert len({e.attempt.dispatch for e in result.effects}) == 3
            assert len({e.attempt.operation for e in result.effects}) == 3
            partial = json.loads(row.timeline_action)
            partial["steps"].pop()
        with scene.admin() as conn:
            conn.execute(
                "UPDATE dante.chat_turn SET timeline_action=%s WHERE turn_ref=%s",
                (json.dumps(partial), receipt.turn),
            )
        invalid = await second.post("chat/outcome", json=query)
        assert invalid.status_code == 409
        broken = await client.post("chat/send", json=payload)
        assert broken.status_code == 409
        assert _calendar_inventory(scene) == after


@pytest.mark.parametrize(
    "fault", ["absent", "revision", "current", "denied", "crossed_intent", "lost_return"]
)
async def test_series_survives_only_its_own_preference_failure(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    from typing import Any

    from sqlalchemy import text

    from dante.modules.memory import owner

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    original = owner.apply
    attempts = []

    async def crossed(db: Any, ctx: Any, command: MemoryChange, *args: Any, **kw: Any) -> Any:
        attempts.append(command.request)
        if fault == "absent":
            return None
        if fault == "denied":
            await db.execute(text("DO $$ BEGIN RAISE SQLSTATE '42501'; END $$"))
        result = await original(db, ctx, command, *args, **kw)
        if fault in {"crossed_intent", "lost_return"}:
            return result
        if fault == "current":
            return result.model_copy(update={"current": uuid7()})
        return result.model_copy(update={"applied": uuid7()})

    adopt = owner.adopt_series_preference

    async def misdelivered(*args: Any, **kw: Any) -> Any:
        command, receipt = await adopt(*args, **kw)
        if fault == "lost_return":
            return None
        return command.model_copy(update={"target": uuid7()}), receipt

    if fault in {"crossed_intent", "lost_return"}:
        monkeypatch.setattr(owner, "adopt_series_preference", misdelivered)
    monkeypatch.setattr(owner, "apply", crossed)
    async with clients(scene) as (creator, reader):
        initial = await profile(reader)
        offer, _ = await exchange_turn(
            creator,
            message(
                "Crea evento ricorrente Ceramica ogni giorno dal 2090-04-03 alle 10 per 4 volte; Per questa serie preferisco 35 minuti"
            ),
        )
        decision = message("Confermo serie", offer)
        result, text_result = await exchange_turn(creator, decision, changed=True)
        assert "Non ho salvato la preferenza" in text_result
        assert attempts == [result.turn]
        assert await profile(reader) == initial
        assert await exchange_turn(reader, decision, changed=True) == (result, text_result)
        assert attempts == [result.turn]
        response = await reader.post(
            "chat/outcome", json={"id": str(decision.id), "request": str(decision.request)}
        )
        assert response.status_code == 200
        assert response.json()["sync"] == ["timeline", "plan"]
        assert response.json()["parts"] == []
        with scene.admin() as conn:
            assert conn.execute("SELECT count(*) FROM dante.event").fetchone() == (1,)
            assert conn.execute(
                "SELECT count(*) FROM dante.memory_receipt WHERE request_ref=%s", (result.turn,)
            ).fetchone() == (0,)


@pytest.mark.parametrize("entry", ["edit", "quote"])
async def test_unresolved_request_in_edited_or_quoted_turn_stays_private(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    entry: str,
) -> None:
    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.application.interpretation_profiles import Profile

    packets: list[ChatRequest] = []

    async def exchange(packet: ChatRequest) -> ChatResponse:
        packets.append(packet)
        return home.parse_response(
            {
                "model": packet.model,
                "service_tier": "default",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "Una risposta sintetica"}],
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
    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv(
        "DANTE_UAT_INTERPRETATION_ROUTES", home_gateway.interpretation(Profile.MEMORY, "it").digest
    )
    async with clients(scene) as (client, other):
        baseline = await profile(other)
        for question in (
            "Preferisco 47 minuti per Modellismo quando piove",
            "Tieni a mente il mio colore preferito",
            "Please don't remember where I parked",
            "Explain this and check my calendar",
            "Traduci il saluto e consulta la mia agenda",
            "Show my calendar in Italian",
            "Tomorrow would you find me 53 free minutes from 3 pm to 6 pm unless the bus is late?",
            "Mi sposti solo Lettura del 2090-03-07 alle 11 se esco presto?",
        ):
            packets.clear()
            initial = message("Qual è il colore del cielo?")
            sent = await client.post("chat/send", json=initial.model_dump(mode="json"))
            assert sent.status_code == 200
            first, answer = await exchange_turn(client, initial)
            assert "sintetica" in answer
            assert len(packets) == 1
            q = message(question, first)
            if entry == "edit":
                q = q.model_copy(update={"source": first.turn, "parent": None})
            else:
                q = q.model_copy(update={"quote": first.turn, "excerpt": "sintetica"})
            receipt, response = await exchange_turn(client, q)
            assert len(packets) == 1
            assert receipt.turn
            assert await exchange_turn(client, q) == (receipt, response)
            assert len(packets) == 1
            assert await profile(other) == baseline
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, receipt.turn)
                assert row
                assert not row.timeline_action
                assert not row.availability_receipt
                assert not row.proposal_revision
                assert row.charge == 0
                assert not await db.scalar(
                    select(ChatAttemptRow).where(ChatAttemptRow.turn_ref == receipt.turn)
                )


@pytest.mark.parametrize("probe", ["color", "quote-en"])
async def test_committed_dialogue_survives_disconnect_with_one_authorized_dispatch(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, probe: str
) -> None:
    from tests.integration.commit_support import lost_commit

    query, answer, language = DIALOGUE_PROBES[probe]
    calls: list[ChatRequest] = []

    async def exchange(packet: ChatRequest) -> ChatResponse:
        calls.append(packet)
        return home.parse_response(
            {
                "model": packet.model,
                "service_tier": "default",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": answer}],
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

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(home, "exchange", exchange)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    async with clients_with_engine(scene) as (client, other, engine):
        memory = ChatSend(id=uuid7(), request=uuid7(), question="In ufficio pranzo alle 12")
        with lost_commit(engine, "INSERT INTO dante.chat_turn", committed=True):
            stored = await client.post("chat/send", json=memory.model_dump(mode="json"))
        assert stored.status_code == 200
        assert stored.headers.get("X-Dante-Chat-Sync") == "memory"
        assert not calls
        saved = await profile(other)
        assert saved.declarations
        assert [x.minute for x in saved.declarations.items] == [720]

        message = ChatSend(id=uuid7(), request=uuid7(), question=query, language=language)
        body = message.model_dump(mode="json")
        with lost_commit(engine, "INSERT INTO dante.chat_turn", committed=True):
            sent = await client.post("chat/send", json=body)
        assert sent.status_code == 200
        assert sent.json()["state"] == "running"
        assert len(calls) == 1
        replay = await client.post("chat/send", json=body)
        assert replay.json()["turn"] == sent.json()["turn"]
        assert replay.json()["state"] == "completed"
        assert len(calls) == 1
        async with scene.factory.begin() as db:
            (turn,) = await db.scalars(
                select(ChatTurnRow).where(ChatTurnRow.request_ref == message.request)
            )
            (attempt,) = await db.scalars(
                select(ChatAttemptRow).where(ChatAttemptRow.turn_ref == turn.turn_ref)
            )
            assert turn.answer == answer
            assert attempt.outcome == "completed"
            assert 0 < attempt.charge == turn.charge <= turn.reserved


@pytest.mark.parametrize("language", ["it", "en"])
async def test_calendar_search_uses_the_whole_dose_without_a_goal_or_a_watch(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    from datetime import UTC, timedelta
    from unittest.mock import AsyncMock
    from zoneinfo import ZoneInfo

    from dante.modules.chat import availability
    from dante.modules.chat.contracts import ReadPart
    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.application.interpretation_profiles import Profile
    from dante.modules.temporal.availability import assess as assess_window
    from dante.modules.watches import authority

    # The watch fixture freezes its own clock. Availability needs the
    # actual database clock for both the calendar read and publication.
    monkeypatch.setattr(authority, "now", database_clock)
    transport = AsyncMock(side_effect=AssertionError("unexpected dispatch"))
    assess = AsyncMock(wraps=assess_window)
    monkeypatch.setattr(availability, "assess", assess)
    monkeypatch.setattr(home, "exchange", transport)
    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    route = home_gateway.interpretation(Profile.AVAILABILITY, language)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", route.digest)
    it = language == "it"
    zone = ZoneInfo(scene.ctx.effective_zone_id)
    async with scene.factory.begin() as db:
        today = (await database_clock(db)).astimezone(zone).date()
    monday = today + timedelta(days=7 - today.weekday())
    async with clients(scene) as (client, other):
        preview, _ = await exchange_turn(
            other, message(f"Crea evento Laboratorio il {monday} alle 00:00 per 75 minuti")
        )
        await exchange_turn(other, message("Confermo", preview), changed=True)
        await private_total(scene)
        before = await profile(other)
        # With an open week the query must remain a full two hours even if
        # only a few minutes remain. Never silently roll over into Monday.
        current = message(
            "Trovami due ore questa settimana" if it else "Find me two hours this week"
        ).model_copy(update={"language": language})
        receipt, response = await exchange_turn(client, current)
        async with scene.factory.begin() as db:
            row = await db.get(ChatTurnRow, receipt.turn)
            assert row
            assert row.availability_receipt, response
            reading = availability.Historical.load(row.availability_receipt).reading
            if (monday - today).days > 1:
                assert isinstance(reading, ReadPart)
                assert reading.window
            if isinstance(reading, ReadPart):
                assert reading.window
                assert reading.window.end.astimezone(UTC) - reading.window.start.astimezone(
                    UTC
                ) == timedelta(hours=2)
                assert reading.window.start.astimezone(UTC) >= reading.as_of.astimezone(UTC)
                assert reading.window.end.astimezone(zone).date() <= monday
            assert not row.timeline_action
            assert not row.charge
        for question, length, weekly in (
            (
                "Trovami due ore la prossima settimana" if it else "Next week find me two hours",
                120,
                True,
            ),
            (
                "Domani trovami 73 minuti dalle 11 alle 15"
                if it
                else "Look for 73 minutes tomorrow from 11 am to 3 pm",
                73,
                False,
            ),
        ):
            assess.reset_mock()
            cmd = message(question).model_copy(update={"language": language})
            receipt, answer = await exchange_turn(client, cmd)
            assert await exchange_turn(client, cmd) == (receipt, answer)
            assess.assert_awaited_once()
            assert assess.await_args
            assert assess.await_args.args[2].minutes == length
            assert "Laboratorio" not in answer
            async with scene.factory.begin() as db:
                row = await db.get(ChatTurnRow, receipt.turn)
                assert row
                assert not row.timeline_action
                assert row.charge == 0
                assert row.availability_receipt, answer
                detail = availability.Historical.load(row.availability_receipt)
                assert detail.matches(row.chat_ref, row.turn_ref, cmd.request)
                assert not detail.offer
                assert not detail.conditional
                assert isinstance(detail.reading, ReadPart)
                slot = detail.reading.window
                assert slot, (question, answer, detail.reading.result)
                local = slot.start.astimezone(zone)
                assert local.date() == (monday if weekly else today + timedelta(days=1))
                assert (local.hour, local.minute) == ((1, 15) if weekly else (11, 0))
                assert slot.end.astimezone(UTC) - slot.start.astimezone(UTC) == timedelta(
                    minutes=length
                )
        assess.reset_mock()
        for source in (
            "Trovami due ore questa settimana solo se il laboratorio apre"
            if it
            else "Find me two hours this week only if the workshop opens",
            "Trovami venti minuti questa settimana in totale"
            if it
            else "Find me twenty minutes this week in separate slots",
            "Trovami tre ore questa settimana, solo di pomeriggio"
            if it
            else "Find me three hours this week, only in the afternoon",
        ):
            await exchange_turn(client, message(source).model_copy(update={"language": language}))
        assess.assert_not_awaited()
        transport.assert_not_awaited()
        assert await profile(other) == before
