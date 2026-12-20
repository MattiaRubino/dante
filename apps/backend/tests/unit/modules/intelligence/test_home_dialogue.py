"""Private UAT projection and provider transport tests. Synthetic data only."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import uuid4, uuid7

import httpx2 as http
import pytest
from pydantic import ValidationError

from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.planner import Plan, prepare
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatAdapter,
    ChatPreflightError,
    ChatRequest,
    Message,
)
from dante.modules.intelligence.application.dispatch import Coverage, Resolution
from dante.modules.intelligence.application.intent import coverage, safe_answer
from dante.platform.database.mappings.chat import ChatTurnRow
from dante.platform.http.problem import ProblemError


@pytest.mark.parametrize(
    ("question", "model"),
    [
        ("Proponi due nomi", "gpt-6-luna"),
        ("Compare the alternatives", "gpt-6.1-terra"),
        ("Trova orari compatibili con i vincoli", "gpt-6.2-sol"),
    ],
)
def test_private_route(question: str, model: str) -> None:
    plan = prepare(
        ChatSend(id=uuid4(), request=uuid4(), question=question),
        [
            ChatTurnRow(status="stopped", question="never project", answer=None),
            ChatTurnRow(status="completed", question="first", answer="visible"),
            ChatTurnRow(
                model="boundary", status="completed", question="never share", answer="local"
            ),
        ],
        uuid7(),
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=30),
    )
    assert isinstance(plan, Plan)
    assert plan.model == model
    assert [(pair.user, pair.assistant) for pair in plan.history] == [("first", "visible")]
    assert plan.turn.text == question


def test_projection_and_explicit_authorization(monkeypatch: pytest.MonkeyPatch) -> None:
    owner = uuid7()
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_UAT_CHAT_ACCOUNTS", str(owner))
    assert home.allowed(owner)
    assert not home.allowed(uuid7())
    with pytest.raises(ValidationError):
        ChatSend.model_validate(
            {"id": uuid4(), "request": uuid4(), "question": "test", "tools": ["calendar"]}
        )
    with pytest.raises(ProblemError, match="length"):
        prepare(
            ChatSend(id=uuid4(), request=uuid4(), question="漢" * 8000),
            [],
            uuid7(),
            uuid7(),
            datetime.now(UTC) + timedelta(seconds=30),
        )


def test_wire_boundary(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    marker = "synthetic-private-input-19"
    query = ChatSend(id=uuid4(), request=uuid4(), question=marker)
    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", query.question)), home.OUTPUT
    )
    calls = []

    def respond(request: http.Request) -> http.Response:
        calls.append(request)
        assert str(request.url) == "https://api.openai.com/v1/responses"
        payload = json.loads(request.content)
        assert payload["store"] is False
        assert payload["tools"] == []
        assert payload["stream"] is False
        assert payload["input"] == [{"role": "user", "content": marker}]
        assert "previous_response_id" not in payload
        assert str(query.id) not in request.content.decode()
        return http.Response(429, json={"error": marker})

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    with pytest.raises(ChatPreflightError, match="provider rejected"):
        asyncio.run(home.exchange(packet))
    assert len(calls) == 1
    assert marker not in caplog.text
    with pytest.raises(ValueError, match="unexpected"):
        home.parse_response({"model": "unexpected"}, packet.model)


@pytest.mark.parametrize(
    "text",
    [
        "Move it to tomorrow",
        "What do I have today?",
        "Sposta la riunione",
        "Scrivi una bozza e sposta la riunione",
        "Summarize this and then delete my meeting",
        "Sono libero domani?",
        "Use the other chat",
        "Come nell'altra conversazione",
    ],
)
def test_local_coverage(text: str) -> None:
    for language in ("it", "en"):
        result = coverage(text, language, quoted=False)
        assert isinstance(result, Resolution)
        assert result.text
        assert result.reason == "native"


@pytest.mark.parametrize(
    "text",
    [
        "Explain JSON",
        "Spiegami JSON",
        "Come posso creare un evento?",
        "Translate move the meeting",
        "Scrivi una bozza per la riunione",
    ],
)
def test_discussion_allowed(text: str) -> None:
    assert coverage(text, "it", quoted=False) == Coverage.DIALOGUE


@pytest.mark.parametrize(
    ("text", "ok"),
    [
        ("Ho spostato la call", False),
        ("Non ho spostato nulla", True),
        ("I've rescheduled the meeting", False),
        ("I have not scheduled anything", True),
        ('{"changed":true}', False),
        ('{"executed":false}', True),
    ],
)
def test_effect_claims(text: str, ok: bool) -> None:
    assert safe_answer(text) is ok


def test_explicit_root_and_quote_separation() -> None:
    owner = uuid7()
    end = datetime.now(UTC) + timedelta(seconds=30)
    rows = [
        ChatTurnRow(status="completed", question="recent", answer="yes"),
        ChatTurnRow(status="completed", question="large", answer="字" * 8000),
        ChatTurnRow(status="completed", question="root", answer="visible"),
    ]
    plan = prepare(
        ChatSend(
            id=uuid4(),
            request=uuid4(),
            question="Repeat my first message",
            quote=uuid7(),
            excerpt="vincoli, solo numero",
        ),
        rows,
        owner,
        uuid7(),
        end,
    )
    assert isinstance(plan, Plan)
    assert plan.model == "gpt-6-luna"
    assert [pair.user for pair in plan.history] == ["root", "recent"]
    assert plan.turn.required_position == 1
    assert "vincoli" in plan.turn.text
    rows[-1].model = "boundary"
    with pytest.raises(ProblemError, match="quote"):
        prepare(
            ChatSend(id=uuid4(), request=uuid4(), question="Repeat my first message"),
            rows,
            owner,
            uuid7(),
            end,
        )


def test_home_route_requires_an_exclusive_guard() -> None:
    snap = home.snapshot("luna")
    with pytest.raises(ValueError, match="durable"):
        ChatAdapter(home.dispatch, home_route=snap)

    async def deny(_: object) -> bool:
        return False

    with pytest.raises(ValueError, match="exclusive"):
        ChatAdapter(home.dispatch, home_route=snap, authorize=deny, laboratory=snap)


@pytest.mark.parametrize("status", [307, 408, 500, 503])
def test_unconfirmed_responses_never_redirect_or_retry(
    status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", "synthetic")), home.OUTPUT
    )
    calls = []

    def respond(request: http.Request) -> http.Response:
        calls.append(str(request.url))
        return http.Response(status, headers={"Location": "https://synthetic.invalid/redirect"})

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    with pytest.raises(ConnectionError):
        asyncio.run(home.dispatch(packet))
    assert calls == ["https://api.openai.com/v1/responses"]


def _projection(
    question: str, *pairs: tuple[str, str], language: Literal["it", "en"] = "it"
) -> Plan | Resolution:
    rows = [
        ChatTurnRow(
            turn_ref=uuid7(),
            parent_ref=uuid7() if k else None,
            status="completed",
            model="gpt-6-luna",
            question=q,
            answer=a,
        )
        for k, (q, a) in enumerate(pairs)
    ]
    return prepare(
        ChatSend(id=uuid4(), request=uuid4(), question=question, language=language),
        rows[::-1],
        uuid7(),
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=30),
    )


def test_keep_distant_ban_when_recent_replies_exhaust_the_window() -> None:
    plan = _projection(
        "Quali giorni avevo escluso?",
        ("Mai il venerdì", "Ricevuto"),
        *(("Altro esempio", "x" * 3000) for _ in range(10)),
    )
    assert isinstance(plan, Plan)
    assert any("Mai il venerdì" in pair.user for pair in plan.history)
    assert len(plan.history) < 11


@pytest.mark.parametrize(
    ("question", "language"),
    [("La seconda, ma senza venerdì", "it"), ("Keep the second one", "en")],
)
def test_unresolved_choice_requests_clarification_without_charge(
    question: str, language: Literal["it", "en"]
) -> None:
    answer = _projection(question, language=language)
    assert isinstance(answer, Resolution)
    assert answer.text
    assert "?" in answer.text


def test_past_quote_is_evidence_only_for_model_routing() -> None:
    plan = prepare(
        ChatSend(id=uuid4(), request=uuid4(), question="Quando?"),
        [
            ChatTurnRow(
                status="completed",
                question="Che ne pensi?",
                quotation="alle 18:30",
                answer="Vediamo",
            )
        ],
        uuid7(),
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=30),
    )
    assert isinstance(plan, Plan)
    assert "18:30" in plan.history[0].user
    assert plan.model == "gpt-6-luna"
