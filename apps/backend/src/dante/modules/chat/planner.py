"""Adapt server-owned history to the same decision and invocation path as the lab."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatAdapter,
)
from dante.modules.intelligence.application.attempts import AttemptBudget
from dante.modules.intelligence.application.dialogue import Access, Limits, Scope, Turn, project
from dante.modules.intelligence.application.dispatch import (
    Option,
    Policy,
    Resolution,
    Task,
)
from dante.modules.intelligence.application.intent import coverage
from dante.modules.intelligence.application.model_access import ModelAccessRuntime
from dante.modules.intelligence.application.strategy import dialogue_policy
from dante.modules.intelligence.contracts.model_access import (
    ConversationExchange,
    ProviderInvocationRequest,
)
from dante.modules.intelligence.contracts.work import WorkContract
from dante.platform.database.mappings.chat import ChatTurnRow

from .context import FIRST
from .contracts import ChatSend, problem

REVISION = "home-bilingual-1"
# Bounded independently of the cumulative 10 USD allocation. Reserve the entire
# conservative envelope of each admitted attempt, including any revision.
LIMITS = Limits(home.INPUT + home.OUTPUT, home.OUTPUT, home.INPUT, Decimal("0.10"))
Guard = Callable[[ProviderInvocationRequest], Awaitable[bool]]


@dataclass(frozen=True, slots=True)
class Plan:
    turn: Turn
    history: tuple[ConversationExchange, ...]
    access: Access
    strategy: str
    model: str
    maximum: int
    question: str = field(repr=False)
    language: str
    quoted: bool


async def _preview(_: ProviderInvocationRequest) -> bool:
    return False


def policy_for(question: str, language: str, quoted: bool, guard: Guard = _preview) -> Policy:
    def option(role: str) -> Option:
        route = home.snapshot(role)
        (binding,) = route.document.provider_binding_definitions
        runtime = ModelAccessRuntime(
            route, {binding.ref: ChatAdapter(home.dispatch, home_route=route, authorize=guard)}
        )
        return Option(
            runtime,
            AttemptBudget(LIMITS.turn_usd, home.rate(binding.model)),
            frozenset(Task),
            home_only=True,
        )

    standard, analysis, constraints = map(option, home.ROLES)
    return dialogue_policy(
        revision=REVISION,
        instruction=question,
        standard=standard,
        analysis=analysis,
        constraints=constraints,
        coverage=lambda *_: coverage(question, language, quoted=quoted),
    )


def prepare(
    q: ChatSend, rows: list[ChatTurnRow], owner: UUID, work_id: UUID, deadline: datetime
) -> Plan | Resolution:
    # A local capability denial is visible to the person only. Do not feed it
    # to the next model, including via quoted text or a root reference.
    pairs: list[ConversationExchange] = []
    for row in reversed(rows):
        if row.model == "boundary" or not row.answer or row.status != "completed":
            continue
        prompt = with_excerpt(row.question, row.quotation)
        pairs.append(ConversationExchange(len(pairs) + 1, prompt, row.answer))

    scope = Scope(owner, q.id)
    work = WorkContract(
        work_id,
        1,
        "conversation",
        "dialogue",
        str(owner),
        str(owner),
        "home-chat",
        ("dialogue",),
        deadline,
    )
    first = bool(rows and FIRST.search(q.question) and rows[-1].parent_ref is None)
    if first and (rows[-1].model == "boundary" or not rows[-1].answer):
        raise problem("quote")
    turn = Turn(
        scope,
        q.request,
        len(pairs) + 1,
        work,
        with_excerpt(q.question, q.excerpt),
        required_position=1 if first else None,
    )
    policy = policy_for(q.question, q.language, bool(q.quote))
    history = tuple(pairs)
    window = project(turn, history, LIMITS, home.SYSTEM, 32)
    if window is None:
        raise problem("length", 422)
    # Retain exactly the eligible suffix. Re-number the request-local projection
    # so the router cannot see user messages omitted from the model's basis.
    if window.trimmed:
        history = tuple(
            ConversationExchange(j, p.user, p.assistant) for j, p in enumerate(window.pairs, 1)
        )
        turn = Turn(
            scope,
            q.request,
            len(history) + 1,
            work,
            turn.text,
            required_position=turn.required_position,
        )
    decision = policy.decide(turn, history)
    if isinstance(decision, Resolution):
        return decision
    access = Access(
        scope,
        work_id,
        1,
        deadline,
        1,
        frozenset(range(1, turn.position)),
        frozenset(o.digest for o in policy.options),
    )
    option = policy.select(
        decision,
        allowed=access.allowed_routes,
        local=False,
        remaining=LIMITS.turn_usd,
        context=LIMITS.context_tokens,
        output=LIMITS.output_tokens,
    )
    if option is None:
        raise problem("disabled", 503)
    (binding,) = option.runtime.route_config.document.provider_binding_definitions
    maximum = option.budget.tariff.ceiling(LIMITS.context_tokens, option.output)
    return Plan(
        turn,
        history,
        access,
        decision.task.value,
        binding.model,
        int(maximum * home.NANO),
        q.question,
        q.language,
        bool(q.quote),
    )


def with_excerpt(question: str, excerpt: str | None) -> str:
    return "Quoted passage:\n" + excerpt + "\n\n" + question if excerpt else question
