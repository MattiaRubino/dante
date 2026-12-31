"""Server-owned decisions for read-only work. No provider names or answer keys."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from dante.modules.intelligence.application.attempts import AttemptBudget
from dante.modules.intelligence.contracts.route_config import ProviderBindingDefinition
from dante.modules.intelligence.ports.model_access import AdmittedModelAccessPort

if TYPE_CHECKING:
    from dante.modules.intelligence.application.dialogue import Turn
    from dante.modules.intelligence.contracts.model_access import ConversationExchange


class Task(StrEnum):
    DIALOGUE = "dialogue"
    EXTRACTION = "extraction"
    ANALYSIS = "analysis"
    CONSTRAINTS = "constraints"


class Check(StrEnum):
    ACCEPT = "accept"
    REPAIR = "repair"
    STOP = "stop"


class Coverage(StrEnum):
    """Computed from authorized evidence by the caller before any model selection."""

    DIALOGUE = "dialogue"
    INCOMPLETE = "incomplete"
    AMBIGUOUS = "ambiguous"
    STALE = "stale"


@dataclass(frozen=True, slots=True)
class Request:
    """Trusted application signals. No client-supplied route, tariff or system prompt."""

    task: Task
    check: Callable[[str], Check]
    pinned_digest: str | None = None
    allow_revision: bool = True


@dataclass(frozen=True, slots=True)
class Resolution:
    """A read-only native result or a stop. Never interpreted as an authorization."""

    reason: str
    text: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if (
            self.reason not in {"native", "clarify", "abstain"}
            or ((self.reason == "native") != bool(self.text and self.text.strip()))
            or (self.reason != "native" and self.text is not None)
        ):
            raise ValueError("invalid native resolution")


def local_treatment(binding: ProviderBindingDefinition) -> bool:
    """Only registered offline transports qualify. Zone alone is not a guarantee."""
    return (
        binding.data_zone == "local"
        and binding.retention_mode == "none"
        and "synthetic-only" in binding.security_profiles
        and (binding.provider, binding.serving_platform, binding.protocol_family, binding.endpoint)
        in {
            ("synthetic", "in-process", "chat", "https://synthetic.invalid/chat"),
            (
                "llama.cpp",
                "unix-socket",
                "chat-completions",
                "https://llama.invalid/v1/chat/completions",
            ),
        }
    )


@dataclass(frozen=True, slots=True)
class Option:
    runtime: AdmittedModelAccessPort
    budget: AttemptBudget
    tasks: frozenset[Task]
    home_only: bool = False
    digest: str = field(init=False)
    local: bool = field(init=False)
    output: int = field(init=False)

    def __post_init__(self) -> None:
        route = self.runtime.route_config
        (binding,) = route.document.provider_binding_definitions
        (harness,) = route.document.harness_definitions
        if (
            not self.tasks
            or ("home-uat-only" if self.home_only else "synthetic-only")
            not in binding.security_profiles
            or binding.provider
            not in (
                {"openai-home"} if self.home_only else {"openai-lab", "llama.cpp", "openai-mock"}
            )
        ):
            raise ValueError("unqualified route option")
        object.__setattr__(self, "digest", route.identity.content_sha256)
        object.__setattr__(self, "local", local_treatment(binding))
        object.__setattr__(self, "output", harness.max_output_tokens)


@dataclass(frozen=True, slots=True)
class Step:
    route: str
    invocation: UUID | None
    attempt: UUID | None
    reason: str
    held: Decimal
    elapsed_ns: int


@dataclass(frozen=True, slots=True)
class Policy:
    revision: str
    resolve: Callable[[Turn, tuple[ConversationExchange, ...]], Request | Resolution]
    # Options are in preference order per capability. A second model must be
    # explicitly admitted for revision, not just another cheaper provider.
    options: tuple[Option, ...]
    revisions: tuple[tuple[str, str], ...] = ()
    coverage: Callable[[Turn, tuple[ConversationExchange, ...]], Coverage | Resolution] | None = (
        None
    )

    def prerequisite(
        self, turn: Turn, history: tuple[ConversationExchange, ...]
    ) -> Resolution | None:
        """Read current evidence only. Never invoke a selector or acquire a source here."""
        if self.coverage is None:
            return None
        status = self.coverage(turn, history)
        if status is Coverage.DIALOGUE:
            return None
        if isinstance(status, Resolution):
            return status
        return Resolution("clarify" if status is Coverage.AMBIGUOUS else "abstain")

    def decide(self, turn: Turn, history: tuple[ConversationExchange, ...]) -> Request | Resolution:
        return self.prerequisite(turn, history) or self.resolve(turn, history)

    def __post_init__(self) -> None:
        ids = {o.digest for o in self.options}
        if (
            len({o.home_only for o in self.options}) > 1
            or not self.revision.strip()
            or len(ids) != len(self.options)
            or len(dict(self.revisions)) != len(self.revisions)
            or any(a == b or {a, b} - ids for a, b in self.revisions)
        ):
            raise ValueError("invalid routing policy")

    def select(
        self,
        request: Request,
        *,
        allowed: frozenset[str],
        local: bool | None,
        remaining: Decimal,
        context: int,
        output: int,
        previous: str | None = None,
    ) -> Option | None:
        if type(local) is not bool:
            return None
        required = request.pinned_digest
        if previous is not None:
            if required is not None or not request.allow_revision:
                return None
            required = dict(self.revisions).get(previous)
            if required is None:
                return None
        for o in self.options:
            if (
                o.digest not in allowed
                or (required is not None and required != o.digest)
                or request.task not in o.tasks
                or (local and not o.local)
                or o.runtime.route_config.identity.content_sha256 != o.digest
                or o.output > output
            ):
                continue
            if o.budget.tariff.ceiling(context, o.output) <= min(remaining, o.budget.available):
                return o
        return None
