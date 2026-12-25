"""Single composition root for the existing opt-in Home audience.

No development credentials, generic fallback or lab bindings. Chat retains
the durable claim and settlement ports, never the transport factory.
"""

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from .adapters.outbound.model import home
from .adapters.outbound.model.chat import ChatAdapter, ChatRequest, Message
from .adapters.outbound.model.pricing import ENDPOINT
from .application.attempts import AttemptBudget, Receipt, nano_usd
from .application.dialogue import Access, Dialogue, Limits
from .application.dispatch import Coverage, Option, Policy, Task
from .application.gateway import Mandate, Manifest
from .application.intent import coverage, safe_answer
from .application.model_access import ModelAccessRuntime
from .application.strategy import dialogue_policy
from .contracts.model_access import (
    ConversationExchange,
    ProviderAttemptOutcome,
    ProviderInvocationRequest,
)

REVISION = home.POLICY
LIMITS = Limits(home.INPUT + home.OUTPUT, home.OUTPUT, home.INPUT, Decimal("0.10"))
INSTRUCTIONS = home.SYSTEM
Guard = Callable[[ProviderInvocationRequest], Awaitable[bool]]
Settlement = Callable[[Receipt, ProviderAttemptOutcome], Awaitable[None]]


def enabled() -> bool:
    return home.enabled()


def available() -> bool:
    if not enabled():
        return False
    try:
        home.credential()
    except ValueError, KeyError, OSError:
        return False
    return True


def allowance() -> int:
    return home.LIMIT


def catalogue() -> tuple[Manifest, ...]:
    base = frozenset({Task.DIALOGUE, Task.EXTRACTION})
    roles = (base, base | {Task.ANALYSIS}, frozenset(Task))
    result = []
    for role, tasks in zip(home.ROLES, roles, strict=True):
        route = home.snapshot(role)
        (binding,) = route.document.provider_binding_definitions
        result.append(
            Manifest(
                REVISION,
                route,
                home.rate(binding.model),
                tasks,
                frozenset({"it", "en"}),
                "dialogue",
                "home-authorized-branch",
                INSTRUCTIONS,
                LIMITS.input_bytes,
                LIMITS.context_tokens,
                "safe-answer-v1",
                "text-only-v1",
                "utf8-envelope-v1",
                "branch-v2",
                "home-uat-only",
            )
        )
    return tuple(result)


# Approval covers these exact immutable descriptors, not a mutable alias or
# an entry merely added to the price list. Recompose only on a new deployment.
_QUALIFIED = catalogue()


def encoded_size(value: str) -> int:
    return len(json.dumps(value, ensure_ascii=False).encode()) - 2


def projection_ceiling() -> int:
    # Each subsequent role pair occupies <=64 framing bytes in the compact
    # protocol. Reserve the actual fixed fields for the longest model ID.
    prefix = max(route_size(p.model, "x", ()) for p in catalogue()) - 1 - encoded_size(INSTRUCTIONS)
    return LIMITS.input_bytes - max(0, prefix - 64)


def route_size(model: str, text: str, history: tuple[ConversationExchange, ...]) -> int:
    messages = [Message("system", INSTRUCTIONS)]
    for pair in history:
        messages.extend((Message("user", pair.user), Message("assistant", pair.assistant)))
    messages.append(Message("user", text))
    return home.wire_size(ChatRequest(model, tuple(messages), LIMITS.output_tokens))


@dataclass(frozen=True, slots=True)
class Admission:
    scope: Mandate
    profiles: tuple[Manifest, ...]
    task: Task
    first: str
    revisions: tuple[tuple[str, str], ...]

    def resolve(self, digest: str, *, previous: str | None = None) -> Manifest | None:
        expected = self.first if previous is None else dict(self.revisions).get(previous)
        if digest != expected or (previous is not None and previous != self.first):
            return None
        current = catalogue()
        if current != _QUALIFIED:
            return None
        return next((p for p in self.profiles if p.digest == digest and p in current), None)

    def dispatch(
        self, request: ProviderInvocationRequest, *, previous: str | None, spent: int
    ) -> Manifest | None:
        profile = self.resolve(request.route_config_identity.content_sha256, previous=previous)
        now = datetime.now(UTC)
        if not profile or not profile.matches(request, self.scope, now):
            return None
        try:
            size = route_size(profile.model, request.rendered_input, request.history)
        except ValueError:
            return None
        if not profile.permits(
            self.scope,
            self.task,
            now,
            ordinal=1 + int(previous is not None),
            spent=spent,
            wire_bytes=size,
        ):
            return None
        return profile


async def _preview(_: ProviderInvocationRequest) -> bool:
    return False


def policy_for(
    question: str,
    language: str,
    quoted: bool,
    guard: Guard = _preview,
    *,
    prior: tuple[str, ...] = (),
    extracting: bool = False,
) -> Policy:
    def option(profile: Manifest) -> Option:
        route = profile.route
        (binding,) = route.document.provider_binding_definitions
        runtime = ModelAccessRuntime(
            route, {binding.ref: ChatAdapter(home.dispatch, home_route=route, authorize=guard)}
        )
        return Option(
            runtime, AttemptBudget(LIMITS.turn_usd, profile.tariff), profile.tasks, home_only=True
        )

    standard, analysis, constraints = map(option, catalogue())
    return dialogue_policy(
        revision=REVISION,
        instruction=question,
        prior_instructions=prior,
        standard=standard,
        analysis=analysis,
        constraints=constraints,
        coverage=lambda *_: (
            Coverage.DIALOGUE if extracting else coverage(question, language, quoted=quoted)
        ),
    )


def mandate(work: UUID, language: str, deadline: datetime) -> Mandate:
    return Mandate(
        work,
        1,
        "dialogue",
        language,
        "home-authorized-branch",
        frozenset({"remote"}),
        frozenset({ENDPOINT}),
        frozenset(p.digest for p in catalogue()),
        deadline,
        2,
        nano_usd(LIMITS.turn_usd),
    )


def select(
    scope: Mandate, policy: Policy, task: Task, text: str, history: tuple[ConversationExchange, ...]
) -> Admission | None:
    if (
        policy.revision != REVISION
        or not policy.options
        or not all(o.home_only for o in policy.options)
    ):
        return None
    profiles = catalogue()
    if profiles != _QUALIFIED:
        return None
    if tuple(o.digest for o in policy.options) != tuple(p.digest for p in profiles):
        return None
    eligible = []
    for p in profiles:
        try:
            size = route_size(p.model, text, history)
        except ValueError:
            continue
        if p.permits(scope, task, datetime.now(UTC), ordinal=1, spent=0, wire_bytes=size):
            eligible.append(p)
    if not eligible:
        return None
    pairs = tuple(
        link
        for link in policy.revisions
        if scope.max_invocations > 1
        and scope.pinned is None
        and link[0] == eligible[0].digest
        and link[1] in {p.digest for p in eligible}
    )
    return Admission(scope, tuple(eligible), task, eligible[0].digest, pairs)


def dialogue(
    admission: Admission,
    access: Access,
    question: str,
    quoted: bool,
    prior: tuple[str, ...],
    extracting: bool,
    guard: Guard,
    settle: Settlement,
) -> Dialogue:
    policy = policy_for(
        question, admission.scope.language, quoted, guard, prior=prior, extracting=extracting
    )
    option = policy.options[0]
    return Dialogue(
        option.runtime,
        option.budget,
        LIMITS,
        lambda _: access,
        lambda _, output: safe_answer(output),
        policy=replace(policy, revisions=admission.revisions),
        home_instructions=INSTRUCTIONS,
        settle=settle,
    )


# Read-only identities from the pre-transition Home configuration (7bdbcbc5a).
# They are deliberately absent from the dispatch catalogue.
_V6 = {
    "a90784ee25867df5eff64873cd20586ce871fa145bb0aeeabb0ac4cb9425b9aa": "gpt-6-luna",
    "a9b8cbd6b8f8bcc97d81e4657082ffd966234f553eeee46b99b9766f797ae5b5": "gpt-6.1-terra",
    "3196cdd3311395fee1d4a51a3dc252bfe15b4e097dd0d4d480883f8f960cbc88": "gpt-6.2-sol",
}
_HISTORICAL = {
    "7d32223e817a51f7bd6fcf7d26dac5373e13bbe720d0fdcd849719d0b48903b1": "gpt-6-luna",
    "a3af7b0bd47d6e48ca5cdba4537f22c3011d8a82822e81985cbc20708c3b8df5": "gpt-6.1-terra",
    "cd48cea9fa46526dc7eaffc7deb342474cbb3af60c57a0b5c69cab13ab37e419": "gpt-6.2-sol",
}


def historical_profile(policy: str, route: str, model: str, tariff: str) -> Manifest | None:
    for p in _QUALIFIED:
        if (
            p.model == model
            and p.tariff.version == tariff
            and (
                (policy == p.policy and route == p.digest)
                or (policy == "home-bilingual-6" and _V6.get(route) == model)
                or (policy == "home-bilingual-5" and _HISTORICAL.get(route) == model)
            )
        ):
            return p
    return None
