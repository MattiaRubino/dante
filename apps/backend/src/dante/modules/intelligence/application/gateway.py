"""C18. Pure eligibility for a fixed composition, independent of provider selection order."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from ..contracts.model_access import ProviderInvocationRequest
from ..contracts.route_config import ProviderBindingState, RouteConfigSnapshot, RouteTargetState
from .attempts import Tariff, nano_usd
from .dispatch import Task


@dataclass(frozen=True, slots=True)
class Mandate:
    work: UUID
    revision: int
    purpose: str
    language: str
    data_class: str
    zones: frozenset[str]
    recipients: frozenset[str]
    bindings: frozenset[str]
    deadline: datetime
    max_invocations: int
    ceiling: int
    pinned: str | None = None

    def __post_init__(self) -> None:
        if (
            type(self.revision) is not int
            or self.revision < 1
            or self.deadline.utcoffset() is None
            or type(self.max_invocations) is not int
            or not 1 <= self.max_invocations <= 2
            or type(self.ceiling) is not int
            or self.ceiling < 0
        ):
            raise ValueError("invalid_mandate")


@dataclass(frozen=True, slots=True)
class Manifest:
    policy: str
    route: RouteConfigSnapshot
    tariff: Tariff
    tasks: frozenset[Task]
    languages: frozenset[str]
    purpose: str
    data_class: str
    instructions: str
    input_bytes: int
    combined_tokens: int
    validator: str
    output_profile: str
    tokenizer: str
    history: str
    audience: str

    @property
    def digest(self) -> str:
        return self.route.identity.content_sha256

    @property
    def model(self) -> str:
        return self.route.document.provider_binding_definitions[0].model

    @property
    def maximum(self) -> int:
        (harness,) = self.route.document.harness_definitions
        return nano_usd(
            self.tariff.ceiling(self.combined_tokens, harness.max_output_tokens), reserve=True
        )

    def permits(
        self,
        scope: Mandate,
        task: Task,
        now: datetime,
        *,
        ordinal: int,
        spent: int,
        wire_bytes: int,
    ) -> bool:
        doc = self.route.document
        (target,) = doc.target_routes
        (binding,) = doc.provider_binding_definitions
        (harness,) = doc.harness_definitions
        return (
            self.audience in binding.security_profiles
            and doc.retry_profiles == ("off",)
            and doc.fallback_profiles == ("off",)
            and not target.fallback_binding_refs
            and not target.challenger_binding_refs
            and target.state is RouteTargetState.ACTIVE
            and binding.state in (ProviderBindingState.DEVELOPMENT, ProviderBindingState.ACTIVE)
            and target.champion_binding_ref == binding.ref
            and target.harness_profile_ref == harness.ref
            and binding.endpoint in scope.recipients
            and binding.data_zone in scope.zones
            and self.digest in scope.bindings
            and (scope.pinned is None or self.digest == scope.pinned)
            and task in self.tasks
            and scope.language in self.languages
            and scope.purpose == self.purpose
            and scope.data_class == self.data_class
            and 1 <= ordinal <= scope.max_invocations
            and 0 <= spent <= scope.ceiling - self.maximum
            and 0 < wire_bytes <= self.input_bytes
            and wire_bytes + harness.max_output_tokens <= self.combined_tokens
            and now < scope.deadline
        )

    def matches(self, req: ProviderInvocationRequest, scope: Mandate, now: datetime) -> bool:
        (binding,) = self.route.document.provider_binding_definitions
        (harness,) = self.route.document.harness_definitions
        (target,) = self.route.document.target_routes
        return (
            req.route_config_identity == self.route.identity
            and req.provider_binding_ref == binding.ref
            and req.provider_model == binding.model
            and req.provider_endpoint == binding.endpoint
            and req.provider_api_revision == binding.api_revision
            and req.provider_service_tier == binding.service_tier
            and req.harness_profile_ref == harness.ref
            and req.reasoning_level == harness.reasoning_level.value
            and req.feature_modes == harness.feature_modes
            and req.max_output_tokens == harness.max_output_tokens
            and req.model_target_ref == target.target_ref
            and req.rendered_instructions == self.instructions
            and req.structured_output is None
            and bool(req.security_basis_refs)
            and (req.work_id, req.work_revision, req.purpose)
            == (scope.work, scope.revision, scope.purpose)
            and now < req.deadline <= scope.deadline
        )
