"""Role-preserving unary chat adapter. Transport is injected, no network client here."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal

from dante.modules.intelligence.contracts.model_access import (
    ProviderAcceptanceCertainty,
    ProviderAttemptOutcome,
    ProviderAttemptResult,
    ProviderErrorClass,
    ProviderInvocationRequest,
    ProviderUsageEvidence,
    ProviderUsageState,
)


@dataclass(frozen=True, slots=True)
class Message:
    role: Literal["system", "user", "assistant"]
    content: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class ChatRequest:
    model: str
    messages: tuple[Message, ...]
    max_tokens: int


@dataclass(frozen=True, slots=True)
class ChatResponse:
    text: str = field(repr=False)
    finish: Literal["stop", "length"]
    usage: ProviderUsageEvidence


class ChatAdapter:
    supports_dialogue = True

    def __init__(self, transport: Callable[[ChatRequest], Awaitable[ChatResponse]]) -> None:
        self.transport = transport

    async def invoke(self, request: ProviderInvocationRequest) -> ProviderAttemptResult:
        start = datetime.now(UTC)
        if (
            request.structured_output is not None
            or not request.rendered_instructions
            or request.provider_endpoint != "https://synthetic.invalid/chat"
            or request.provider_binding_ref != "offline-chat"
            or request.provider_model != "synthetic-chat"
            or request.route_config_identity.revision != "dialogue-synthetic-v1"
            or request.model_target_ref != "general_reasoning"
            or set(request.feature_modes)
            != {
                "streaming:off",
                "background:off",
                "provider_storage:off",
                "provider_native_tools:off",
                "provider_continuation:off",
            }
        ):
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.UNSUPPORTED_FEATURE,
                ProviderAcceptanceCertainty.NOT_ACCEPTED,
                ProviderUsageEvidence(ProviderUsageState.UNKNOWN),
                start,
                datetime.now(UTC),
                error_class=ProviderErrorClass.UNSUPPORTED_FEATURE,
                error_code="unsupported_chat_route",
            )
        messages = [Message("system", request.rendered_instructions)]
        for pair in request.history:
            messages.extend((Message("user", pair.user), Message("assistant", pair.assistant)))
        messages.append(Message("user", request.rendered_input))
        wire = ChatRequest(request.provider_model, tuple(messages), request.max_output_tokens)
        try:
            response = await self.transport(wire)
        except (TimeoutError, ConnectionError) as exc:
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.INDETERMINATE,
                ProviderAcceptanceCertainty.POSSIBLE,
                ProviderUsageEvidence(ProviderUsageState.UNKNOWN),
                start,
                datetime.now(UTC),
                error_class=ProviderErrorClass.TIMEOUT
                if isinstance(exc, TimeoutError)
                else ProviderErrorClass.CONNECTION,
                error_code="chat_transport_uncertain",
            )
        if not response.text.strip() or response.finish not in ("stop", "length"):
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.INVALID_RESPONSE,
                ProviderAcceptanceCertainty.ESTABLISHED,
                response.usage,
                start,
                datetime.now(UTC),
                error_class=ProviderErrorClass.INVALID_RESPONSE,
                error_code="invalid_chat_response",
            )
        return ProviderAttemptResult(
            request.provider_attempt_id,
            request.model_invocation_id,
            ProviderAttemptOutcome.COMPLETED
            if response.finish == "stop"
            else ProviderAttemptOutcome.INCOMPLETE,
            ProviderAcceptanceCertainty.ESTABLISHED,
            response.usage,
            start,
            datetime.now(UTC),
            output_text=response.text,
            finish_reason=response.finish,
        )
