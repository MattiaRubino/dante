"""Private OpenAI SDK transport for the admitted Responses/Terra qualification candidate."""

from __future__ import annotations

from typing import Final, Literal, cast, override

import openai
from openai import AsyncOpenAI
from openai.types.responses.response import Response
from openai.types.responses.response_text_config_param import ResponseTextConfigParam
from openai.types.shared_params.reasoning import Reasoning
from opentelemetry import context

from dante.modules.intelligence.adapters.outbound.model.openai_responses import (
    OPENAI_TERRA_MODEL,
    OpenAIResponseStatus,
    OpenAIResponsesTransport,
    OpenAIResponsesWireRequest,
    OpenAIResponsesWireResponse,
    OpenAITransportError,
    OpenAITransportErrorKind,
)
from dante.modules.intelligence.contracts.bounded_json import decode

from .provider_http import complete_envelope, request_reference

_OPENAI_SDK_MAX_RETRIES: Final = 0
_OPENAI_REASONING_EFFORT: Final[Literal["medium"]] = "medium"
_OPENAI_REASONING_CONTEXT: Final[Literal["current_turn"]] = "current_turn"
_OPENAI_SERVICE_TIER: Final[Literal["default"]] = "default"
_OPENAI_TRUNCATION: Final[Literal["disabled"]] = "disabled"


def _require_secret(value: str, *, name: str) -> None:
    if not value or not value.strip():
        raise ValueError(f"{name} must be non-empty")


def _structured_text_config(request: OpenAIResponsesWireRequest) -> ResponseTextConfigParam | None:
    if request.structured_output_schema_json is None:
        return None

    schema_value = decode(request.structured_output_schema_json)
    if not isinstance(schema_value, dict):
        raise OpenAITransportError(
            OpenAITransportErrorKind.INVALID_REQUEST,
            code="structured_schema_not_object",
        )
    schema = cast(dict[str, object], schema_value)
    return {
        "format": {
            "type": "json_schema",
            "name": cast(str, request.structured_output_name),
            "schema": schema,
            "strict": cast(bool, request.structured_output_strict),
        }
    }


def _validated_refusal(raw: bytes) -> str | None:
    """Check the original wire document before SDK coercion or text projection."""
    data = decode(raw)
    if not isinstance(data, dict):
        raise ValueError("invalid root")
    status = data.get("status")
    if status not in ("completed", "incomplete"):
        return None  # Failed and cancelled turns have no publishable content.
    if (
        data.get("model", OPENAI_TERRA_MODEL) != OPENAI_TERRA_MODEL
        or data.get("service_tier", _OPENAI_SERVICE_TIER) != _OPENAI_SERVICE_TIER
    ):
        raise ValueError("unexpected configuration")
    identifier = data.get("id")
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError("invalid response id")
    usage = data.get("usage")
    if usage is not None:
        if not isinstance(usage, dict):
            raise ValueError("invalid usage")
        counts = [usage.get(key) for key in ("input_tokens", "output_tokens", "total_tokens")]
        if any(n is not None and (type(n) is not int or n < 0) for n in counts):
            raise ValueError("invalid counts")
        incoming, outgoing, total = counts
        if (
            incoming is not None
            and outgoing is not None
            and total is not None
            and incoming + outgoing != total
        ):
            raise ValueError("inconsistent usage")
    output = data.get("output")
    if (
        not isinstance(output, list)
        or data.get("error") is not None
        or (status == "completed" and data.get("incomplete_details") is not None)
    ):
        raise ValueError("invalid output")
    seen_message = False
    refusal = None
    for item in output:
        if not isinstance(item, dict) or item.get("status") not in (None, status, "completed"):
            raise ValueError("invalid item")
        if item.get("type") == "reasoning":
            continue
        if seen_message or item.get("type") != "message" or item.get("role") != "assistant":
            raise ValueError("unexpected item")
        seen_message = True
        parts = item.get("content")
        if (
            item.get("status", status) != status
            or not isinstance(parts, list)
            or (not parts and status == "completed")
        ):
            raise ValueError("invalid message")
        for part in parts:
            if not isinstance(part, dict):
                raise ValueError("invalid part")
            if (
                part.get("type") == "output_text"
                and isinstance(part.get("text"), str)
                and part.get("refusal") is None
            ):
                continue
            value = part.get("refusal")
            if (
                part.get("type") != "refusal"
                or "text" in part
                or status != "completed"
                or len(parts) != 1
                or not isinstance(value, str)
                or not value.strip()
            ):
                raise ValueError("unexpected part")
            refusal = value
    return refusal


def _status_error_kind(status_code: int) -> OpenAITransportErrorKind:
    if status_code == 408:
        return OpenAITransportErrorKind.TIMEOUT
    if status_code == 409:
        return OpenAITransportErrorKind.CONFLICT
    if status_code == 429:
        return OpenAITransportErrorKind.RATE_LIMIT
    if status_code >= 500:
        return OpenAITransportErrorKind.SERVER
    if status_code in {400, 422}:
        return OpenAITransportErrorKind.INVALID_REQUEST
    if status_code == 401:
        return OpenAITransportErrorKind.AUTHENTICATION
    if status_code == 403:
        return OpenAITransportErrorKind.PERMISSION
    if status_code == 404:
        return OpenAITransportErrorKind.NOT_FOUND
    return OpenAITransportErrorKind.UNKNOWN


def _failed_response_kind(response: Response) -> tuple[OpenAITransportErrorKind, str]:
    if response.error is None:
        return OpenAITransportErrorKind.INVALID_RESPONSE, "failed_without_error"

    code = response.error.code
    if code == "server_error":
        return OpenAITransportErrorKind.SERVER, code
    if code == "rate_limit_exceeded":
        return OpenAITransportErrorKind.RATE_LIMIT, code
    return OpenAITransportErrorKind.INVALID_REQUEST, "provider_request_failed"


def _wire_status(response: Response) -> OpenAIResponseStatus:
    if response.status == "completed":
        return OpenAIResponseStatus.COMPLETED
    if response.status == "incomplete":
        return OpenAIResponseStatus.INCOMPLETE
    if response.status == "cancelled":
        raise OpenAITransportError(
            OpenAITransportErrorKind.CANCELLED,
            code="response_cancelled",
            request_id=request_reference(response._request_id),
        )
    if response.status == "failed":
        kind, code = _failed_response_kind(response)
        raise OpenAITransportError(
            kind, code=code, request_id=request_reference(response._request_id)
        )
    raise OpenAITransportError(
        OpenAITransportErrorKind.INVALID_RESPONSE,
        code="unexpected_response_status",
        request_id=request_reference(response._request_id),
    )


def _wire_response(response: Response, refusal: str | None) -> OpenAIResponsesWireResponse:
    status = _wire_status(response)
    usage = response.usage
    output_text = response.output_text or None
    return OpenAIResponsesWireResponse(
        status=status,
        response_id=response.id,
        request_id=request_reference(response._request_id),
        output_text=output_text,
        refusal_reason=refusal,
        input_tokens=usage.input_tokens if usage is not None else None,
        output_tokens=usage.output_tokens if usage is not None else None,
        total_tokens=usage.total_tokens if usage is not None else None,
    )


def _transport_error(exc: openai.APIError) -> OpenAITransportError:
    if isinstance(exc, openai.APITimeoutError):
        return OpenAITransportError(OpenAITransportErrorKind.TIMEOUT, code="sdk_timeout")
    if isinstance(exc, openai.APIConnectionError):
        return OpenAITransportError(OpenAITransportErrorKind.CONNECTION, code="sdk_connection")
    if isinstance(exc, openai.APIStatusError):
        return OpenAITransportError(
            _status_error_kind(exc.status_code),
            code=f"http_{exc.status_code}",
            request_id=request_reference(exc.request_id),
        )
    return OpenAITransportError(OpenAITransportErrorKind.UNKNOWN, code="sdk_error")


class OpenAISDKResponsesTransport(OpenAIResponsesTransport):
    """SDK-backed transport with retries and provider-managed continuation disabled."""

    def __init__(self, client: AsyncOpenAI) -> None:
        if client.max_retries != _OPENAI_SDK_MAX_RETRIES:
            raise ValueError("OpenAI SDK client must be constructed with max_retries=0")
        self._client = client

    @classmethod
    def from_api_key(
        cls,
        *,
        api_key: str,
        base_url: str | None = None,
    ) -> OpenAISDKResponsesTransport:
        _require_secret(api_key, name="api_key")
        client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            max_retries=_OPENAI_SDK_MAX_RETRIES,
        )
        return cls(client)

    @override
    async def create(self, request: OpenAIResponsesWireRequest) -> OpenAIResponsesWireResponse:
        if request.model != OPENAI_TERRA_MODEL:
            raise OpenAITransportError(
                OpenAITransportErrorKind.INVALID_REQUEST,
                code="unexpected_provider_model",
            )

        text_config = _structured_text_config(request)
        reasoning: Reasoning = {
            "effort": _OPENAI_REASONING_EFFORT,
            "context": _OPENAI_REASONING_CONTEXT,
        }
        token = context.attach(context.Context())
        try:
            if text_config is None:
                raw = await self._client.responses.with_raw_response.create(
                    model=request.model,
                    input=request.input_text,
                    instructions=request.instructions,
                    max_output_tokens=request.max_output_tokens,
                    reasoning=reasoning,
                    service_tier=_OPENAI_SERVICE_TIER,
                    store=False,
                    stream=False,
                    background=False,
                    tools=[],
                    truncation=_OPENAI_TRUNCATION,
                    timeout=request.timeout_seconds,
                )
            else:
                raw = await self._client.responses.with_raw_response.create(
                    model=request.model,
                    input=request.input_text,
                    instructions=request.instructions,
                    max_output_tokens=request.max_output_tokens,
                    reasoning=reasoning,
                    service_tier=_OPENAI_SERVICE_TIER,
                    store=False,
                    stream=False,
                    background=False,
                    tools=[],
                    text=text_config,
                    truncation=_OPENAI_TRUNCATION,
                    timeout=request.timeout_seconds,
                )
            if not complete_envelope(raw.status_code, raw.headers):
                raise OpenAITransportError(
                    OpenAITransportErrorKind.CONNECTION,
                    code="incomplete_transfer",
                    request_id=request_reference(raw.headers.get("x-request-id")),
                )
            refusal = _validated_refusal(raw.content)
            return _wire_response(raw.parse(), refusal)
        except openai.APIError as exc:
            error = _transport_error(exc)
        except ValueError, TypeError, AttributeError, KeyError:
            error = OpenAITransportError(
                OpenAITransportErrorKind.INVALID_RESPONSE, code="invalid_response_document"
            )
        finally:
            context.detach(token)
        # Raise outside the handler. Even suppressed exception contexts may
        # otherwise retain a request, response or vendor-supplied message.
        raise error

    async def close(self) -> None:
        await self._client.close()
