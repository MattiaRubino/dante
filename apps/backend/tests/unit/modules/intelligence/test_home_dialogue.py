"""Private UAT projection and provider transport tests. Synthetic data only."""

import asyncio
import json
from uuid import uuid4, uuid7

import httpx2 as http
import pytest
from pydantic import ValidationError

from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.service import project
from dante.modules.intelligence.adapters.outbound.model import home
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
    packet, _ = project(
        ChatSend(id=uuid4(), request=uuid4(), question=question),
        [
            ChatTurnRow(status="stopped", question="never project", answer=None),
            ChatTurnRow(status="completed", question="first", answer="visible"),
        ],
    )
    assert packet.model == model
    assert [m.content for m in packet.messages[1:]] == ["first", "visible", question]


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
        project(ChatSend(id=uuid4(), request=uuid4(), question="漢" * 8000), [])


def test_wire_boundary(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    marker = "synthetic-private-input-19"
    query = ChatSend(id=uuid4(), request=uuid4(), question=marker)
    packet, _ = project(query, [])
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
    with pytest.raises(http.HTTPError):
        asyncio.run(home.exchange(packet))
    assert len(calls) == 1
    assert marker not in caplog.text
    with pytest.raises(ValueError, match="unexpected"):
        home.parse_response({"model": "unexpected"}, packet.model)
