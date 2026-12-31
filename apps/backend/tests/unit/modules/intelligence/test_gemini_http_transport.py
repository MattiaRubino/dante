"""Unit acceptance for the private Gemini Interactions HTTP transport."""

from __future__ import annotations

import json
from collections.abc import Mapping

import pytest

from dante.modules.intelligence.adapters.outbound.model.gemini_http import (
    GeminiInteractionsHttpTransport,
)
from dante.modules.intelligence.adapters.outbound.model.gemini_interactions import (
    GEMINI_INTERACTIONS_API_REVISION,
    GEMINI_INTERACTIONS_ENDPOINT,
    GEMINI_INTERACTIONS_MODEL,
    GEMINI_INTERACTIONS_SERVICE_TIER,
    GeminiInteractionStatus,
    GeminiInteractionsWireRequest,
    GeminiTransportError,
    GeminiTransportErrorKind,
)


class _Response:
    def __init__(
        self,
        status_code: int,
        payload: object,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.content = json.dumps(payload).encode()
        self.headers: Mapping[str, str] = headers or {}

    def json(self) -> object:
        return json.loads(self.content)


class _Client:
    def __init__(self, response: _Response) -> None:
        self.response = response
        self.calls: list[tuple[str, Mapping[str, str], object, float]] = []
        self.closed = False

    async def post(
        self,
        url: str,
        *,
        headers: Mapping[str, str],
        json: object,
        timeout: float,  # noqa: ASYNC109
    ) -> _Response:
        self.calls.append((url, headers, json, timeout))
        return self.response

    async def aclose(self) -> None:
        self.closed = True


def _request(*, structured: bool = True) -> GeminiInteractionsWireRequest:
    return GeminiInteractionsWireRequest(
        model=GEMINI_INTERACTIONS_MODEL,
        endpoint=GEMINI_INTERACTIONS_ENDPOINT,
        api_revision=GEMINI_INTERACTIONS_API_REVISION,
        service_tier=GEMINI_INTERACTIONS_SERVICE_TIER,
        input_text="Return exactly the structured result.",
        system_instruction="Use only supplied data.",
        max_output_tokens=128,
        thinking_level="low",
        timeout_seconds=30,
        structured_output_schema=(
            {"type": "object", "properties": {"ok": {"type": "boolean"}}} if structured else None
        ),
    )


@pytest.mark.asyncio
async def test_http_transport_forces_exact_stateless_unary_native_request() -> None:
    client = _Client(
        _Response(
            200,
            {
                "id": "interaction-1",
                "status": "completed",
                "model": GEMINI_INTERACTIONS_MODEL,
                "service_tier": GEMINI_INTERACTIONS_SERVICE_TIER,
                "steps": [
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": '{"ok":true}'}],
                    }
                ],
                "usage": {
                    "total_input_tokens": 100,
                    "total_output_tokens": 20,
                    "total_thought_tokens": 35,
                    "total_cached_tokens": 5,
                    "total_tool_use_tokens": 0,
                    "total_tokens": 155,
                },
            },
            {"x-goog-request-id": "request-1"},
        )
    )
    transport = GeminiInteractionsHttpTransport("secret", client=client)

    result = await transport.create(_request())

    assert result.status is GeminiInteractionStatus.COMPLETED
    assert result.output_text == '{"ok":true}'
    assert result.model == GEMINI_INTERACTIONS_MODEL
    assert result.service_tier == GEMINI_INTERACTIONS_SERVICE_TIER
    assert result.thought_tokens == 35
    assert result.cached_tokens == 5
    assert result.total_tokens == 155
    url, headers, payload, timeout = client.calls[0]
    assert url == GEMINI_INTERACTIONS_ENDPOINT
    assert headers["x-goog-api-key"] == "secret"
    assert headers["Api-Revision"] == GEMINI_INTERACTIONS_API_REVISION
    assert timeout == 30
    assert isinstance(payload, dict)
    assert payload["store"] is False
    assert payload["stream"] is False
    assert payload["background"] is False
    assert payload["service_tier"] == "standard"
    assert payload["generation_config"] == {
        "max_output_tokens": 128,
        "thinking_level": "low",
        "thinking_summaries": "none",
        "tool_choice": "none",
    }
    assert payload["response_format"] == {
        "type": "text",
        "mime_type": "application/json",
        "schema": {"type": "object", "properties": {"ok": {"type": "boolean"}}},
    }


@pytest.mark.asyncio
async def test_http_transport_allows_missing_id_for_stateless_unary_response() -> None:
    client = _Client(
        _Response(
            200,
            {
                "status": "completed",
                "model": GEMINI_INTERACTIONS_MODEL,
                "service_tier": GEMINI_INTERACTIONS_SERVICE_TIER,
                "steps": [
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": '{"ok":true}'}],
                    }
                ],
                "usage": {
                    "total_input_tokens": 10,
                    "total_output_tokens": 5,
                    "total_thought_tokens": 0,
                    "total_tokens": 15,
                },
            },
            {"x-goog-request-id": "request-no-interaction-id"},
        )
    )

    result = await GeminiInteractionsHttpTransport("secret", client=client).create(_request())

    assert result.status is GeminiInteractionStatus.COMPLETED
    assert result.interaction_id is None
    assert result.request_id == "request-no-interaction-id"
    assert result.output_text == '{"ok":true}'


@pytest.mark.asyncio
async def test_http_transport_maps_rate_limit_without_exposing_provider_payload() -> None:
    client = _Client(
        _Response(
            429,
            {"error": {"status": "RESOURCE_EXHAUSTED", "message": "redacted detail"}},
            {"x-goog-request-id": "request-429"},
        )
    )
    transport = GeminiInteractionsHttpTransport("secret", client=client)

    with pytest.raises(GeminiTransportError) as caught:
        await transport.create(_request(structured=False))

    assert caught.value.kind is GeminiTransportErrorKind.RATE_LIMIT
    assert caught.value.code == "RESOURCE_EXHAUSTED"
    assert caught.value.request_id == "request-429"


@pytest.mark.asyncio
async def test_http_transport_accepts_new_interaction_statuses() -> None:
    for status in ("budget_exceeded", "queued"):
        client = _Client(
            _Response(
                200,
                {
                    "id": f"interaction-{status}",
                    "status": status,
                    "model": GEMINI_INTERACTIONS_MODEL,
                    "service_tier": GEMINI_INTERACTIONS_SERVICE_TIER,
                    "usage": {
                        "total_input_tokens": 10,
                        "total_output_tokens": 0,
                        "total_thought_tokens": 5,
                        "total_tokens": 15,
                    },
                },
            )
        )
        result = await GeminiInteractionsHttpTransport("secret", client=client).create(_request())
        assert result.status.value == status


@pytest.mark.asyncio
async def test_http_transport_reads_structured_errors_array_without_message_leakage() -> None:
    client = _Client(
        _Response(
            500,
            {"errors": [{"code": "INTERNAL_BACKEND", "message": "do not surface me"}]},
            {"x-goog-request-id": "request-500"},
        )
    )
    transport = GeminiInteractionsHttpTransport("secret", client=client)

    with pytest.raises(GeminiTransportError) as caught:
        await transport.create(_request())

    assert caught.value.kind is GeminiTransportErrorKind.SERVER
    assert caught.value.code == "INTERNAL_BACKEND"
    assert caught.value.request_id == "request-500"


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [False, True])
async def test_http_errors_never_relay_free_form_codes_or_decode_exceptions(invalid: bool) -> None:
    marker = "private request echoed in error"
    response = _Response(
        500,
        {"error": {"status": marker, "code": marker, "reason": marker}},
        {"x-request-id": marker},
    )
    if invalid:
        response.content = marker.encode()
    transport = GeminiInteractionsHttpTransport("secret", client=_Client(response))
    with pytest.raises(GeminiTransportError) as caught:
        await transport.create(_request(structured=False))
    error = caught.value
    assert error.code == ("response_not_json" if invalid else None)
    assert error.request_id is None
    assert error.__cause__ is None
    assert error.__context__ is None
    assert marker not in str(error)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "headers"),
    [
        (206, {}),
        (202, {}),
        (200, {"Content-Range": "bytes 1-3/7"}),
        (200, {"Content-Type": "text/event-stream"}),
    ],
)
async def test_incomplete_envelope_precedes_parsing(status: int, headers: dict[str, str]) -> None:
    client = _Client(_Response(status, {"status": "completed", "steps": []}, headers))
    transport = GeminiInteractionsHttpTransport("synthetic", client=client)
    with pytest.raises(GeminiTransportError) as failure:
        await transport.create(_request())
    assert failure.value.kind is GeminiTransportErrorKind.CONNECTION
    assert failure.value.code == "incomplete_transfer"
    assert len(client.calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize("defect", ["duplicate", "tool", "mixed", "nonfinite", "empty_part"])
async def test_http_rejects_ambiguous_documents_before_projection(
    defect: str, structured: bool
) -> None:
    raw = (
        b'{"status":"completed","steps":[{"type":"model_output","content":['
        b'{"type":"text","text":"hidden-example"}]}]}'
    )
    if defect == "duplicate":
        raw = raw.replace(b'"text":', rb'"text":"prior","t\u0065xt":')
    elif defect == "tool":
        raw = raw.replace(b'"steps":[', b'"steps":[{"type":"function_call"},')
    elif defect == "mixed":
        raw = raw.replace(b'"content":[', b'"content":[{"type":"audio"},')
    elif defect == "empty_part":
        raw = raw.replace(b'"content":[', b'"content":[{"type":"text"},')
    else:
        raw = raw.replace(b'"status":', b'"metric":NaN,"status":')
    response = _Response(200, {})
    response.content = raw
    client = _Client(response)
    with pytest.raises(GeminiTransportError) as failure:
        await GeminiInteractionsHttpTransport("synthetic", client=client).create(
            _request(structured=structured)
        )
    assert failure.value.kind is GeminiTransportErrorKind.INVALID_RESPONSE
    assert failure.value.__context__ is None
    assert "hidden-example" not in repr(failure.value)
    assert len(client.calls) == 1
