"""Private HTTP transport for Google Gemini Interactions API.

The API key is constructor-only and never enters DANTE contracts, route artifacts or logs.
"""

from __future__ import annotations

from typing import cast

from dante.modules.intelligence.adapters.outbound.model.gemini_interactions import (
    GeminiInteractionStatus,
    GeminiInteractionsWireRequest,
    GeminiInteractionsWireResponse,
    GeminiTransportError,
    GeminiTransportErrorKind,
)
from dante.modules.intelligence.contracts.bounded_json import decode

from . import provider_http


def _text(value: object, *, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GeminiTransportError(GeminiTransportErrorKind.INVALID_RESPONSE, code=field)
    return value


def _optional_text(value: object, *, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise GeminiTransportError(GeminiTransportErrorKind.INVALID_RESPONSE, code=field)
    return value


def _optional_nonnegative_int(value: object) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise GeminiTransportError(
            GeminiTransportErrorKind.INVALID_RESPONSE,
            code="invalid_usage_count",
        )
    return value


def _error_kind(status_code: int) -> GeminiTransportErrorKind:
    if status_code == 400:
        return GeminiTransportErrorKind.INVALID_REQUEST
    if status_code == 401:
        return GeminiTransportErrorKind.AUTHENTICATION
    if status_code == 403:
        return GeminiTransportErrorKind.PERMISSION
    if status_code == 404:
        return GeminiTransportErrorKind.NOT_FOUND
    if status_code == 409:
        return GeminiTransportErrorKind.CONFLICT
    if status_code == 429:
        return GeminiTransportErrorKind.RATE_LIMIT
    if status_code >= 500:
        return GeminiTransportErrorKind.SERVER
    return GeminiTransportErrorKind.UNKNOWN


_ERROR_CODES = frozenset(
    {
        "CANCELLED",
        "UNKNOWN",
        "INVALID_ARGUMENT",
        "DEADLINE_EXCEEDED",
        "NOT_FOUND",
        "ALREADY_EXISTS",
        "PERMISSION_DENIED",
        "RESOURCE_EXHAUSTED",
        "FAILED_PRECONDITION",
        "ABORTED",
        "OUT_OF_RANGE",
        "UNIMPLEMENTED",
        "INTERNAL",
        "UNAVAILABLE",
        "DATA_LOSS",
        "UNAUTHENTICATED",
        "INTERNAL_BACKEND",
    }
)


def _error_code_from_object(value: object) -> str | None:
    if not isinstance(value, dict):
        return None
    for key in ("status", "code", "reason"):
        candidate = value.get(key)
        if type(candidate) is str and candidate in _ERROR_CODES:
            return candidate
        if type(candidate) is int and (0 <= candidate <= 16 or 400 <= candidate <= 599):
            return str(candidate)
    return None


def _provider_error_code(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    direct = _error_code_from_object(payload.get("error"))
    if direct is not None:
        return direct
    errors = payload.get("errors")
    if isinstance(errors, list):
        for error in errors:
            code = _error_code_from_object(error)
            if code is not None:
                return code
    return None


def _model_output_text(payload: dict[str, object]) -> str | None:
    steps = payload.get("steps")
    if not isinstance(steps, list):
        return None
    chunks: list[str] = []
    for step in steps:
        if isinstance(step, dict) and step.get("type") == "thought":
            continue
        if not isinstance(step, dict) or step.get("type") != "model_output":
            raise GeminiTransportError(
                GeminiTransportErrorKind.INVALID_RESPONSE, code="unexpected_step"
            )
        content = step.get("content")
        if not isinstance(content, list) or not content:
            raise GeminiTransportError(
                GeminiTransportErrorKind.INVALID_RESPONSE, code="invalid_content"
            )
        for block in content:
            if (
                not isinstance(block, dict)
                or block.get("type") != "text"
                or not isinstance(block.get("text"), str)
            ):
                raise GeminiTransportError(
                    GeminiTransportErrorKind.INVALID_RESPONSE, code="unexpected_part"
                )
            chunks.append(block["text"])
    if not chunks:
        return None
    return "".join(chunks)


def _request_payload(request: GeminiInteractionsWireRequest) -> dict[str, object]:
    payload: dict[str, object] = {
        "model": request.model,
        "input": request.input_text,
        "stream": request.stream,
        "store": request.store,
        "background": request.background,
        "service_tier": request.service_tier,
        "generation_config": {
            "max_output_tokens": request.max_output_tokens,
            "thinking_level": request.thinking_level,
            "thinking_summaries": request.thinking_summaries,
            "tool_choice": request.tool_choice,
        },
    }
    if request.system_instruction is not None:
        payload["system_instruction"] = request.system_instruction
    if request.structured_output_schema is not None:
        payload["response_format"] = {
            "type": "text",
            "mime_type": "application/json",
            "schema": request.structured_output_schema,
        }
    return payload


class GeminiInteractionsHttpTransport:
    """Unary, stateless, no-retry Interactions API transport."""

    def __init__(
        self, api_key: str, *, client: provider_http.AsyncHttpClient | None = None
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("Gemini API key must be non-empty")
        self._api_key = api_key
        if client is None:
            self._client = provider_http.client()
            self._owns_client = True
        else:
            self._client = client
            self._owns_client = False

    async def create(
        self,
        request: GeminiInteractionsWireRequest,
    ) -> GeminiInteractionsWireResponse:
        headers = {
            "x-goog-api-key": self._api_key,
            "content-type": "application/json",
            # Retained as an explicit schema marker. Google's post-June-2026 service may ignore
            # this header because the May-20 schema is now the only supported Interactions shape.
            "Api-Revision": request.api_revision,
        }
        try:
            response = await provider_http.post(
                self._client,
                request.endpoint,
                headers=headers,
                json=_request_payload(request),
                seconds=request.timeout_seconds,
            )
        except TimeoutError:
            failure = GeminiTransportErrorKind.TIMEOUT
        except ConnectionError:
            failure = GeminiTransportErrorKind.CONNECTION
        else:
            return _parse_response(response)
        raise GeminiTransportError(failure)

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()


def _parse_response(response: provider_http.HttpResponse) -> GeminiInteractionsWireResponse:
    request_id = provider_http.request_reference(
        response.headers.get("x-request-id") or response.headers.get("x-goog-request-id")
    )
    if 200 <= response.status_code < 300 and not provider_http.complete_envelope(
        response.status_code, response.headers
    ):
        raise GeminiTransportError(
            GeminiTransportErrorKind.CONNECTION, code="incomplete_transfer", request_id=request_id
        )
    try:
        payload = decode(response.content)
    except ValueError:
        pass
    else:
        return _parse_document(response.status_code, request_id, payload)
    raise GeminiTransportError(
        GeminiTransportErrorKind.INVALID_RESPONSE, code="response_not_json", request_id=request_id
    )


def _parse_document(
    status_code: int, request_id: str | None, payload: object
) -> GeminiInteractionsWireResponse:
    if not 200 <= status_code < 300:
        raise GeminiTransportError(
            _error_kind(status_code),
            code=_provider_error_code(payload),
            request_id=request_id,
        )
    if not isinstance(payload, dict):
        raise GeminiTransportError(
            GeminiTransportErrorKind.INVALID_RESPONSE,
            code="response_root_not_object",
            request_id=request_id,
        )
    document = cast(dict[str, object], payload)
    raw = _text(document.get("status"), field="missing_status")
    if raw not in GeminiInteractionStatus:
        raise GeminiTransportError(
            GeminiTransportErrorKind.INVALID_RESPONSE,
            code="unknown_interaction_status",
            request_id=request_id,
        )
    status = GeminiInteractionStatus(raw)

    usage_raw = document.get("usage")
    usage = cast(dict[str, object], usage_raw) if isinstance(usage_raw, dict) else {}
    return GeminiInteractionsWireResponse(
        status=status,
        interaction_id=_optional_text(document.get("id"), field="invalid_interaction_id"),
        request_id=request_id,
        output_text=_model_output_text(document)
        if status is GeminiInteractionStatus.COMPLETED
        else None,
        input_tokens=_optional_nonnegative_int(usage.get("total_input_tokens")),
        output_tokens=_optional_nonnegative_int(usage.get("total_output_tokens")),
        thought_tokens=_optional_nonnegative_int(usage.get("total_thought_tokens")),
        cached_tokens=_optional_nonnegative_int(usage.get("total_cached_tokens")),
        tool_use_tokens=_optional_nonnegative_int(usage.get("total_tool_use_tokens")),
        total_tokens=_optional_nonnegative_int(usage.get("total_tokens")),
        model=_optional_text(document.get("model"), field="invalid_model"),
        service_tier=_optional_text(document.get("service_tier"), field="invalid_service_tier"),
        error_code=_provider_error_code(document),
    )
