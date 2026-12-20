"""C05-C12 and C17-C18. Real ACLs, only the outbound HTTP service is replaced."""

import asyncio
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
from sqlalchemy import select

from dante.auth.contracts import Principal
from dante.modules.chat.contracts import (
    ChatChange,
    ChatQuery,
    ChatReceipt,
    ChatSend,
    ChatWindow,
)
from dante.modules.chat.history import change, library, window
from dante.modules.chat.service import Job, admit, complete
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import ChatRequest, ChatResponse
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.runtime import create_database_runtime
from dante.platform.http.problem import ProblemError

pytestmark = pytest.mark.postgres


def test_private_chat(migrated_database: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    database = migrated_database
    now = datetime.now(UTC)
    principal = Principal(uuid7(), uuid7(), now, now)
    owner = principal.account_ref
    key = uuid4()
    with psycopg.connect(
        host=database.cluster.host,
        port=database.cluster.port,
        dbname=database.name,
        user=database.cluster.admin_user,
        password=database.cluster.admin_password,
        autocommit=True,
    ) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',%s)",
            (owner, now),
        )
        conn.execute(
            """INSERT INTO dante.auth_session(auth_session_ref,account_ref,secret_verifier,created_at,authenticated_at,recent_auth_at,last_user_activity_at,expires_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                principal.auth_session_ref,
                owner,
                secrets.token_bytes(32),
                now,
                now,
                now,
                now,
                now + timedelta(days=1),
            ),
        )
    calls = []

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
                        "content": [{"type": "output_text", "text": "Una risposta sintetica"}],
                    }
                ],
                "usage": {
                    "input_tokens": 20,
                    "output_tokens": 5,
                    "total_tokens": 25,
                    "input_tokens_details": {"cached_tokens": 0},
                    "output_tokens_details": {"reasoning_tokens": 2},
                },
            },
            packet.model,
        )

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(home, "exchange", exchange)
    monkeypatch.setenv("DANTE_UAT_CHAT_ACCOUNTS", str(owner))
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")

    async def run() -> None:
        runtime = create_database_runtime(database.runtime_settings())
        factory = runtime.session_factory

        async def submit(q: ChatSend) -> tuple[ChatReceipt, Job | None]:
            async with factory.begin() as db:
                return await admit(db, principal, q, 3600)

        first = ChatSend(id=key, request=uuid4(), question="Prima domanda")
        try:
            a, b = await asyncio.gather(submit(first), submit(first))
            assert a[0] == b[0]
            assert bool(a[1]) != bool(b[1])
            job = a[1] or b[1]
            assert job
            with pytest.raises(ProblemError, match="conflict"):
                await submit(first.model_copy(update={"question": "different"}))
            await complete(factory, job)
            assert len(calls) == 1
            async with factory.begin() as db:
                page = await window(db, owner, ChatWindow(id=key))
                assert page.item.unread
                assert page.turns[0].answer == "Una risposta sintetica"
                assert not (await library(db, uuid7(), ChatQuery())).items
                assert (await library(db, owner, ChatQuery(query="sintetica"))).items[
                    0
                ].match == job.turn
                with pytest.raises(ProblemError, match="missing"):
                    await window(db, uuid7(), ChatWindow(id=key))
                row = await db.get(Turn, job.turn)
                assert row
                assert row.input_tokens == 20
                assert row.reasoning_tokens == 2
                assert row.charge == 4500
                await change(db, owner, ChatChange(id=key, action="read", turn=job.turn))
            q = ChatSend(
                id=key,
                request=uuid4(),
                head=job.turn,
                parent=job.turn,
                question="Sposta la riunione",
                quote=job.turn,
                excerpt="sintetica",
            )
            with pytest.raises(ProblemError, match="quote"):
                await submit(q.model_copy(update={"excerpt": "inventata"}))
            second, work = await submit(q)
            assert work is None
            async with factory.begin() as db:
                with pytest.raises(ProblemError, match="conflict"):
                    await change(
                        db,
                        owner,
                        ChatChange(
                            id=key, action="delete", turn=job.turn, revision=page.item.revision
                        ),
                    )
                latest = await window(db, owner, ChatWindow(id=key))
                assert latest.head == second.turn
                assert latest.item.revision > page.item.revision
            assert second.state == "completed"
            with pytest.raises(ProblemError, match="conflict"):
                await submit(q.model_copy(update={"request": uuid4()}))
            alternate, work = await submit(
                ChatSend(
                    id=key,
                    request=uuid4(),
                    head=second.turn,
                    source=job.turn,
                    question="Versione alternativa",
                )
            )
            assert work
            assert len(work.packet.messages) == 2
            async with factory.begin() as db:
                await change(db, owner, ChatChange(id=key, action="stop", turn=alternate.turn))
            await complete(factory, work)
            assert len(calls) == 1
            async with factory.begin() as db:
                old = await window(db, owner, ChatWindow(id=key, branch=job.turn))
                assert old.tip == second.turn
                assert len(old.turns) == 2
                assert len(old.turns[0].variants) == 2
                assert (await window(db, owner, ChatWindow(id=key))).turns[0].status == "stopped"
                for i, op in enumerate(("rename", "pin", "archive", "restore"), old.item.revision):
                    await change(
                        db,
                        owner,
                        ChatChange.model_validate(
                            {"id": key, "revision": i, "action": op, "title": "Synthetic"}
                        ),
                    )
                assert (await library(db, owner, ChatQuery())).items[0].pinned
            _, work = await submit(
                ChatSend(
                    id=key,
                    head=alternate.turn,
                    parent=alternate.turn,
                    request=uuid4(),
                    question="revocation",
                )
            )
            assert work
            monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
            await complete(factory, work)
            async with factory.begin() as db:
                assert (await window(db, owner, ChatWindow(id=key))).turns[-1].status == "stopped"
                current = await window(db, owner, ChatWindow(id=key))
                await change(
                    db,
                    owner,
                    ChatChange(
                        id=key, action="delete", revision=current.item.revision, turn=current.head
                    ),
                )
                assert not (await library(db, owner, ChatQuery())).items
                assert not any(
                    t.question or t.answer or t.quotation for t in await db.scalars(select(Turn))
                )
            with pytest.raises(ProblemError, match="missing"):
                await submit(first)
            monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
            monkeypatch.setattr(home, "LIMIT", 1)
            with pytest.raises(ProblemError, match="budget"):
                await submit(first.model_copy(update={"id": uuid4()}))
        finally:
            await runtime.engine.dispose()

    asyncio.run(run())


def test_history_pressure(migrated_database: Any) -> None:
    """C20. Bound first render data independently of deep history; check old anchors."""
    from time import perf_counter

    database = migrated_database
    owner = uuid7()

    async def probe(key: UUID, total: int) -> None:
        runtime = create_database_runtime(database.runtime_settings())
        try:
            async with runtime.session_factory.begin() as db:
                start = perf_counter()
                newest = await window(db, owner, ChatWindow(id=key))
                opened = perf_counter()
                assert len(newest.turns) == 20
                assert newest.older
                assert not newest.newer
                page = await window(db, owner, ChatWindow(id=key, before=newest.turns[0].id))
                assert page.newer
                assert newest.turns[0].parent == page.turns[-1].id
                following = await window(db, owner, ChatWindow(id=key, after=page.turns[-1].id))
                assert following.turns == newest.turns
                searched = perf_counter()
                match = (await library(db, owner, ChatQuery(query="needle42", within=key))).items[0]
                assert match.match
                result = await window(db, owner, ChatWindow(id=key, branch=match.match))
                assert result.tip == newest.tip
                assert any(t.id == match.match for t in result.turns)
                print(  # noqa: T201 - bounded synthetic latency evidence
                    "C20",
                    total,
                    "messages, load/older+newer/search+anchor ms",
                    round(1000 * (opened - start)),
                    round(1000 * (searched - opened)),
                    round(1000 * (perf_counter() - searched)),
                    "page bytes",
                    len(newest.model_dump_json().encode()),
                )
        finally:
            await runtime.engine.dispose()

    with psycopg.connect(
        host=database.cluster.host,
        port=database.cluster.port,
        dbname=database.name,
        user=database.cluster.admin_user,
        password=database.cluster.admin_password,
        autocommit=True,
    ) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (owner,),
        )
        for total in (100, 1000, 10000, 50000):
            key, chat = uuid4(), uuid7()
            conn.execute(
                """INSERT INTO dante.chat_conversation
                (chat_ref, account_ref, client_ref,title,pinned,archived,deleted,revision,updated_at)
                VALUES (%s,%s,%s,'synthetic',false,false,false,1,now())""",
                (chat, owner, key),
            )
            conn.execute(
                """WITH seed AS MATERIALIZED(SELECT i,uuidv7() AS id FROM generate_series(1,%s) AS i)
                INSERT INTO dante.chat_turn (turn_ref,chat_ref,request_ref,parent_ref,question,answer,status,model,reserved,charge,created_at,finished_at)
                SELECT id,%s,uuidv7(),lag(id) OVER (ORDER BY i),CASE WHEN i=3 THEN 'needle42' ELSE 'example' END,
                       repeat('answer ',60),'completed','fixture',0,0,now(),now() FROM seed""",
                (total // 2, chat),
            )
            conn.execute(
                "UPDATE dante.chat_conversation SET head_ref=(SELECT turn_ref FROM dante.chat_turn WHERE chat_ref=%s ORDER BY turn_ref DESC LIMIT 1) WHERE chat_ref=%s",
                (chat, chat),
            )
            asyncio.run(probe(key, total))
