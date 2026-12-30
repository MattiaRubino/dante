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
from dante.modules.intelligence.contracts.route_config import RouteConfigSnapshot

from .provider_http import IncompleteTransferError


@dataclass(frozen=True, slots=True)
class Message:
    role: Literal["system", "user", "assistant"]
    content: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class ChatRequest:
    model: str
    messages: tuple[Message, ...]
    max_tokens: int
    composition: str | None = None
    deadline: datetime | None = None


@dataclass(frozen=True, slots=True)
class ChatResponse:
    text: str = field(repr=False)
    finish: Literal["stop", "length", "refused", "invalid", "expired"]
    usage: ProviderUsageEvidence


class ChatPreflightError(ValueError):
    """Local validation completed before any generation request was submitted."""


class ChatAdapter:
    supports_dialogue = True

    def __init__(
        self,
        transport: Callable[[ChatRequest], Awaitable[ChatResponse]],
        *,
        laboratory: RouteConfigSnapshot | None = None,
        home_route: RouteConfigSnapshot | None = None,
        authorize: Callable[[ProviderInvocationRequest], Awaitable[bool]] | None = None,
    ) -> None:
        self.transport = transport
        if (home_route is None) != (authorize is None) or (home_route and laboratory):
            raise ValueError("Home dispatch requires exclusive durable admission")
        self.home_route = home_route
        self.authorize = authorize
        self.laboratory = laboratory

    def _matches(self, request: ProviderInvocationRequest) -> bool:
        if self.home_route:
            (binding,) = self.home_route.document.provider_binding_definitions
            return (
                request.route_config_identity == self.home_route.identity
                and request.provider_endpoint == binding.endpoint
                and request.provider_model == binding.model
                and request.provider_binding_ref == binding.ref
                and binding.provider == "openai-home"
                and "home-uat-only" in binding.security_profiles
            )
        if self.laboratory is None:
            return (
                request.provider_endpoint == "https://synthetic.invalid/chat"
                and request.provider_binding_ref == "offline-chat"
                and request.provider_model == "synthetic-chat"
                and request.route_config_identity.revision == "dialogue-synthetic-v1"
            )
        (binding,) = self.laboratory.document.provider_binding_definitions
        return (
            request.route_config_identity == self.laboratory.identity
            and binding.provider in {"llama.cpp", "openai-mock", "openai-lab"}
            and "synthetic-only" in binding.security_profiles
            and request.provider_endpoint == binding.endpoint
            and request.provider_binding_ref == binding.ref
            and request.provider_model == binding.model
            and request.provider_api_revision == binding.api_revision
        )

    async def invoke(self, request: ProviderInvocationRequest) -> ProviderAttemptResult:
        start = datetime.now(UTC)
        if (
            request.structured_output is not None
            or not request.rendered_instructions
            or not self._matches(request)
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
                max(start, datetime.now(UTC)),
                error_class=ProviderErrorClass.UNSUPPORTED_FEATURE,
                error_code="unsupported_chat_route",
            )
        messages = [Message("system", request.rendered_instructions)]
        for pair in request.history:
            messages.extend((Message("user", pair.user), Message("assistant", pair.assistant)))
        messages.append(Message("user", request.rendered_input))
        digest = (
            request.route_config_identity.content_sha256
            if self.home_route and self.home_route.identity.revision.startswith("home-interpret-")
            else None
        )
        wire = ChatRequest(
            request.provider_model,
            tuple(messages),
            request.max_output_tokens,
            digest,
            request.deadline,
        )
        try:
            if (self.authorize and not await self.authorize(request)) or datetime.now(
                UTC
            ) >= request.deadline:
                raise ChatPreflightError("dispatch denied")
            response = await self.transport(wire)
        except ChatPreflightError:
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.PRE_ACCEPTANCE_FAILURE,
                ProviderAcceptanceCertainty.NOT_ACCEPTED,
                ProviderUsageEvidence(ProviderUsageState.UNKNOWN),
                start,
                max(start, datetime.now(UTC)),
                error_class=ProviderErrorClass.INVALID_REQUEST,
                error_code="local_preflight_rejected",
            )
        except (TimeoutError, ConnectionError) as exc:
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.INDETERMINATE,
                ProviderAcceptanceCertainty.POSSIBLE,
                ProviderUsageEvidence(ProviderUsageState.UNKNOWN),
                start,
                max(start, datetime.now(UTC)),
                error_class=ProviderErrorClass.TIMEOUT
                if isinstance(exc, TimeoutError)
                else ProviderErrorClass.CONNECTION,
                error_code="incomplete_transfer"
                if isinstance(exc, IncompleteTransferError)
                else "chat_transport_uncertain",
            )
        if response.finish == "expired" or datetime.now(UTC) >= request.deadline:
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.CANCELLED,
                ProviderAcceptanceCertainty.ESTABLISHED,
                response.usage,
                start,
                max(start, datetime.now(UTC)),
                error_class=ProviderErrorClass.CANCELLATION,
                error_code="expired_after_dispatch",
            )
        if response.finish == "refused":
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.REFUSED,
                ProviderAcceptanceCertainty.ESTABLISHED,
                response.usage,
                start,
                max(start, datetime.now(UTC)),
                refusal_reason="provider_refusal",
            )
        if (not response.text.strip() and response.finish != "length") or response.finish not in (
            "stop",
            "length",
        ):
            return ProviderAttemptResult(
                request.provider_attempt_id,
                request.model_invocation_id,
                ProviderAttemptOutcome.INVALID_RESPONSE,
                ProviderAcceptanceCertainty.ESTABLISHED,
                response.usage,
                start,
                max(start, datetime.now(UTC)),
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
            max(start, datetime.now(UTC)),
            output_text=response.text or None,
            finish_reason=response.finish,
        )
