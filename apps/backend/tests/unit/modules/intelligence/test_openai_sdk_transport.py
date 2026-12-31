"""C9 material-SDK conformance for the private OpenAI Responses transport."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import cast

import httpx2
import pytest
from openai import AsyncOpenAI

from dante.modules.intelligence.adapters.outbound.model.openai_responses import (
    OPENAI_TERRA_MODEL,
    OpenAIResponsesWireRequest,
    OpenAITransportError,
    OpenAITransportErrorKind,
)
from dante.modules.intelligence.adapters.outbound.model.openai_sdk import (
    OpenAISDKResponsesTransport,
)

_BASE_URL = "https://synthetic-openai.invalid/v1"


def _wire_request(*, structured: bool = False) -> OpenAIResponsesWireRequest:
    if structured:
        return OpenAIResponsesWireRequest(
            model=OPENAI_TERRA_MODEL,
            input_text="Synthetic public qualification prompt",
            instructions="Answer only from supplied synthetic data.",
            max_output_tokens=64,
            store=False,
            timeout_seconds=7.5,
            structured_output_name="synthetic_answer",
            structured_output_schema_json=(
                '{"type":"object","properties":{"answer":{"type":"string"}},'
                '"required":["answer"],"additionalProperties":false}'
            ),
            structured_output_strict=True,
        )
    return OpenAIResponsesWireRequest(
        model=OPENAI_TERRA_MODEL,
        input_text="Synthetic public qualification prompt",
        instructions="Answer only from supplied synthetic data.",
        max_output_tokens=64,
        store=False,
        timeout_seconds=7.5,
    )


def _server_error_handler(
    seen: list[httpx2.Request],
) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            500,
            request=request,
            headers={"x-request-id": "req_synthetic_500"},
            json={
                "error": {
                    "message": "synthetic server failure",
                    "type": "server_error",
                    "param": None,
                    "code": "server_error",
                }
            },
        )

    return handler


def _body(request: httpx2.Request) -> dict[str, object]:
    document = json.loads(request.content)
    assert isinstance(document, dict)
    return cast(dict[str, object], document)


@pytest.mark.asyncio
async def test_sdk_transport_rejects_client_with_hidden_retries() -> None:
    seen: list[httpx2.Request] = []
    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(_server_error_handler(seen)))
    client = AsyncOpenAI(
        api_key="synthetic-test-key",
        base_url=_BASE_URL,
        max_retries=1,
        http_client=http_client,
    )
    try:
        with pytest.raises(ValueError, match="max_retries=0"):
            OpenAISDKResponsesTransport(client)
    finally:
        await client.close()
    assert seen == []


@pytest.mark.asyncio
async def test_sdk_serializes_one_attempt_with_all_disabled_provider_modes() -> None:
    seen: list[httpx2.Request] = []
    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(_server_error_handler(seen)))
    client = AsyncOpenAI(
        api_key="synthetic-test-key",
        base_url=_BASE_URL,
        max_retries=0,
        http_client=http_client,
    )
    transport = OpenAISDKResponsesTransport(client)

    try:
        with pytest.raises(OpenAITransportError) as captured:
            await transport.create(_wire_request())
    finally:
        await transport.close()

    assert captured.value.kind is OpenAITransportErrorKind.SERVER
    assert captured.value.code == "http_500"
    assert captured.value.request_id == "req_synthetic_500"
    assert len(seen) == 1

    body = _body(seen[0])
    assert body["model"] == OPENAI_TERRA_MODEL
    assert body["input"] == "Synthetic public qualification prompt"
    assert body["instructions"] == "Answer only from supplied synthetic data."
    assert body["max_output_tokens"] == 64
    assert body["store"] is False
    assert body["stream"] is False
    assert body["background"] is False
    assert body["tools"] == []
    assert body["reasoning"] == {
        "effort": "medium",
        "context": "current_turn",
    }
    assert body["service_tier"] == "default"
    assert body["truncation"] == "disabled"
    assert "conversation" not in body
    assert "previous_response_id" not in body
    assert "prompt_cache_key" not in body
    assert "prompt_cache_retention" not in body


@pytest.mark.asyncio
async def test_sdk_serializes_strict_structured_output_without_enabling_tools() -> None:
    seen: list[httpx2.Request] = []
    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(_server_error_handler(seen)))
    client = AsyncOpenAI(
        api_key="synthetic-test-key",
        base_url=_BASE_URL,
        max_retries=0,
        http_client=http_client,
    )
    transport = OpenAISDKResponsesTransport(client)

    try:
        with pytest.raises(OpenAITransportError):
            await transport.create(_wire_request(structured=True))
    finally:
        await transport.close()

    assert len(seen) == 1
    body = _body(seen[0])
    text = body.get("text")
    assert isinstance(text, dict)
    text_mapping = cast(dict[str, object], text)
    response_format = text_mapping.get("format")
    assert isinstance(response_format, dict)
    format_mapping = cast(dict[str, object], response_format)
    assert format_mapping["type"] == "json_schema"
    assert format_mapping["name"] == "synthetic_answer"
    assert format_mapping["strict"] is True
    assert isinstance(format_mapping["schema"], dict)
    assert body["tools"] == []
    assert body["store"] is False
    assert body["background"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("simulate_timeout", [True, False])
async def test_sdk_never_reexports_request_body_on_transport_failure(
    simulate_timeout: bool,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging
    import traceback

    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from dante.platform.config.observability import LogLevel, ObservabilitySettings
    from dante.platform.observability.logging import configure_logging

    wire = _wire_request()
    seen = []

    def echo(request: httpx2.Request) -> httpx2.Response:
        body = request.content.decode()
        assert wire.input_text in body
        assert not trace.get_current_span().is_recording()
        seen.append(True)
        if simulate_timeout:
            raise httpx2.ReadTimeout(body, request=request)
        return httpx2.Response(
            500,
            request=request,
            headers={"x-request-id": wire.input_text},
            json={"error": {"message": body, "code": body}},
        )

    client = AsyncOpenAI(
        api_key="synthetic",
        base_url=_BASE_URL,
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(echo)),
    )
    transport = OpenAISDKResponsesTransport(client)
    traces = TracerProvider()
    sink = InMemorySpanExporter()
    traces.add_span_processor(SimpleSpanProcessor(sink))
    root = logging.getLogger()
    initial = root.level
    try:
        with (
            configure_logging(ObservabilitySettings(log_level=LogLevel.DEBUG)),
            traces.get_tracer("test").start_as_current_span("caller") as span,
        ):
            with pytest.raises(OpenAITransportError) as caught:
                await transport.create(wire)
            assert trace.get_current_span() is span
            span.record_exception(caught.value)
        assert seen == [True]
        error = caught.value
        assert error.kind is (
            OpenAITransportErrorKind.TIMEOUT
            if simulate_timeout
            else OpenAITransportErrorKind.SERVER
        )
        assert error.request_id is None
        assert error.__cause__ is None
        assert error.__context__ is None
        assert wire.input_text not in "".join(traceback.format_exception(error))
        assert wire.input_text not in caplog.text
        (finished,) = sink.get_finished_spans()
        assert wire.input_text not in finished.to_json()
    finally:
        root.setLevel(initial)
        await transport.close()
        traces.shutdown()


@pytest.mark.asyncio
@pytest.mark.parametrize("structured", [True, False])
@pytest.mark.parametrize(
    ("status", "headers"),
    [
        (200, {}),
        (206, {}),
        (202, {}),
        (200, {"content-range": "bytes 1-3/7"}),
        (200, {"content-type": "text/event-stream"}),
    ],
)
async def test_sdk_accepts_only_complete_unary_envelopes(
    status: int, headers: dict[str, str], structured: bool
) -> None:
    seen = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            status,
            headers=headers,
            json={
                "id": "resp_verified",
                "status": "completed",
                "object": "response",
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "confirmed"}],
                    }
                ],
                "usage": {"input_tokens": 11, "output_tokens": 2, "total_tokens": 13},
            },
        )

    client = AsyncOpenAI(
        api_key="synthetic",
        base_url=_BASE_URL,
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )
    transport = OpenAISDKResponsesTransport(client)
    try:
        if status == 200 and not headers:
            result = await transport.create(_wire_request(structured=structured))
            assert result.output_text == "confirmed"
            assert result.total_tokens == 13
        else:
            with pytest.raises(OpenAITransportError) as failure:
                await transport.create(_wire_request(structured=structured))
            assert failure.value.kind is OpenAITransportErrorKind.CONNECTION
            assert failure.value.code == "incomplete_transfer"
        assert len(seen) == 1
    finally:
        await transport.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize(
    "defect",
    [
        "duplicate",
        "tool",
        "mixed",
        "role",
        "partial",
        "nonfinite",
        "usage",
        "wrong_model",
        "incomplete_mixed",
    ],
)
async def test_sdk_rejects_ambiguous_documents_before_projection(
    defect: str, structured: bool
) -> None:
    calls = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        raw = (
            b'{"id":"resp_fake","status":"completed","object":"response","output":['
            b'{"type":"message","role":"assistant","content":['
            b'{"type":"output_text","text":"hidden-example"}]}]}'
        )
        if defect == "duplicate":
            raw = raw.replace(b'"text":', rb'"text":"prior","t\u0065xt":')
        elif defect == "tool":
            raw = raw.replace(b'"output":[', b'"output":[{"type":"function_call"},')
        elif defect == "mixed":
            raw = raw.replace(b'"content":[', b'"content":[{"type":"audio"},')
        elif defect == "role":
            raw = raw.replace(b'"assistant"', b'"user"')
        elif defect == "usage":
            raw = raw.replace(
                b'"id":', b'"usage":{"input_tokens":true,"output_tokens":2,"total_tokens":3},"id":'
            )
        elif defect == "wrong_model":
            raw = raw.replace(b'"id":', b'"model":"unqualified","id":')
        elif defect == "incomplete_mixed":
            raw = raw.replace(b'"completed"', b'"incomplete"').replace(
                b'"output":[', b'"output":[{"type":"function_call"},'
            )
        elif defect == "partial":
            raw = raw.replace(b'"role":', b'"status":"incomplete","role":')
        else:
            raw = raw.replace(b'"id":', b'"metric":1e999,"id":')
        return httpx2.Response(200, headers={"content-type": "application/json"}, content=raw)

    client = AsyncOpenAI(
        api_key="synthetic",
        base_url=_BASE_URL,
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )
    transport = OpenAISDKResponsesTransport(client)
    try:
        with pytest.raises(OpenAITransportError) as failure:
            await transport.create(_wire_request(structured=structured))
        assert failure.value.kind is OpenAITransportErrorKind.INVALID_RESPONSE
        assert failure.value.code == "invalid_response_document"
        assert failure.value.__context__ is None
        assert "hidden-example" not in repr(failure.value)
        assert calls == 1
    finally:
        await transport.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["refusal", "text", "incomplete"])
async def test_sdk_validates_terminal_parts_and_keeps_metering(outcome: str) -> None:
    def respond(request: httpx2.Request) -> httpx2.Response:
        part = (
            {"type": "refusal", "refusal": "not available"}
            if outcome == "refusal"
            else {"type": "output_text", "text": "verified"}
        )
        status = "incomplete" if outcome == "incomplete" else "completed"
        return httpx2.Response(
            200,
            headers={"x-request-id": "req_example"},
            json={
                "id": "resp_example",
                "status": status,
                "model": OPENAI_TERRA_MODEL,
                "object": "response",
                "output": [
                    {"type": "reasoning", "summary": []},
                    {"type": "message", "role": "assistant", "status": status, "content": [part]},
                ],
                "usage": {"input_tokens": 11, "output_tokens": 2, "total_tokens": 13},
            },
        )

    client = AsyncOpenAI(
        api_key="synthetic",
        base_url=_BASE_URL,
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(respond)),
    )
    transport = OpenAISDKResponsesTransport(client)
    try:
        result = await transport.create(_wire_request())
        assert result.status.value == ("incomplete" if outcome == "incomplete" else "completed")
        assert result.refusal_reason == ("not available" if outcome == "refusal" else None)
        assert result.output_text == (None if outcome == "refusal" else "verified")
        assert result.total_tokens == 13
        assert result.request_id == "req_example"
    finally:
        await transport.close()
