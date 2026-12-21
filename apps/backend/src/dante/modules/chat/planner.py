"""Adapt server-owned history to the same decision and invocation path as the lab."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid7

from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatAdapter,
)
from dante.modules.intelligence.application.attempts import AttemptBudget
from dante.modules.intelligence.application.conversation import (
    FIRST,
    Selection,
    Source,
    quoted,
    select_context,
)
from dante.modules.intelligence.application.dialogue import Access, Limits, Scope, Turn
from dante.modules.intelligence.application.dispatch import (
    Coverage,
    Option,
    Policy,
    Resolution,
    Task,
)
from dante.modules.intelligence.application.intent import coverage
from dante.modules.intelligence.application.model_access import ModelAccessRuntime
from dante.modules.intelligence.application.strategy import dialogue_policy
from dante.modules.intelligence.contracts.context import (
    ContextPlan,
    ContextReadiness,
    ContextReadinessState,
    ContextResourceConstraints,
    InformationNeedStatus,
    NeedReadiness,
    RealityScope,
    RealityScopeKind,
)
from dante.modules.intelligence.contracts.model_access import (
    ConversationExchange,
    ProviderInvocationRequest,
)
from dante.modules.intelligence.contracts.work import WorkContract
from dante.platform.database.mappings.chat import ChatTurnRow

from .context import MAX_SIGNALS, RECENT, Branch, fingerprint
from .contracts import ChatSend, problem

REVISION = "home-bilingual-5"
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
    context: ContextPlan
    readiness: ContextReadiness
    selection: Selection
    stamps: tuple[tuple[UUID, bytes], ...] = field(repr=False)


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
        prior_instructions=prior,
        standard=standard,
        analysis=analysis,
        constraints=constraints,
        coverage=lambda *_: (
            Coverage.DIALOGUE if extracting else coverage(question, language, quoted=quoted)
        ),
    )


def prepare(
    q: ChatSend,
    rows: list[ChatTurnRow] | Branch,
    owner: UUID,
    work_id: UUID,
    deadline: datetime,
    *,
    extracting: bool = False,
) -> Plan | Resolution:
    branch = rows if isinstance(rows, Branch) else None
    records = rows.rows if isinstance(rows, Branch) else rows
    native = coverage(q.question, q.language, quoted=bool(q.quote))
    if extracting and (records or q.quote or q.source or q.excerpt):
        raise problem("conflict")
    if not extracting and isinstance(native, Resolution):
        return native
    first = bool(records and FIRST.search(q.question) and records[-1].parent_ref is None)
    if first and (
        records[-1].model == "boundary"
        or records[-1].read_zone
        or records[-1].timeline_action
        or not records[-1].answer
    ):
        raise problem("quote")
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
    needs = (uuid7(),)
    contract = ContextPlan(
        uuid7(),
        1,
        work_id,
        1,
        "authorized dialogue",
        "dialogue",
        str(owner),
        RealityScope(RealityScopeKind.OPEN_WORLD_ASSERTION),
        str(q.id),
        ContextResourceConstraints(RECENT + 3 * MAX_SIGNALS + 64, home.INPUT, home.INPUT, 1),
        needs,
        protected_need_ids=needs,
    )
    sources = tuple(
        Source(
            row.turn_ref or uuid7(),
            branch.depth[row.turn_ref] if branch else j,
            row.question,
            row.answer,
            row.quotation,
            row.parent_ref is None and j == len(records) - 1,
        )
        for j, row in reversed(list(enumerate(records)))
        if row.model != "boundary"
        and not row.read_zone
        and not row.timeline_action
        and row.answer
        and row.status == "completed"
    )
    current = quoted(q.question, q.excerpt)
    try:
        selected = select_context(
            q.question,
            sources,
            current=current,
            system=home.SYSTEM,
            ceiling=contract.resource_constraints.max_bytes,
            has_quote=bool(q.quote),
            incomplete=bool(branch and branch.partial),
            overflow=bool(branch and branch.overflow),
        )
    except ValueError as exc:
        raise problem("length", 422) from exc
    if selected.readiness == ContextReadinessState.NEEDS_CLARIFICATION:
        return Resolution(
            "native",
            "A quale passaggio ti riferisci? Citalo o riportalo qui, così posso riprendere il filo."
            if q.language == "it"
            else "Which passage do you mean? Quote it or paste it here so I can pick up the thread.",
        )
    if len(selected.refs) > contract.resource_constraints.max_fragments:
        raise problem("length", 422)
    readiness = ContextReadiness(
        uuid7(),
        contract.plan_id,
        contract.revision,
        selected.readiness,
        (
            NeedReadiness(
                needs[0],
                InformationNeedStatus.PARTIAL
                if selected.trimmed
                else InformationNeedStatus.SATISFIED,
            ),
        ),
        datetime.now(UTC),
        ("bounded_branch",) if selected.trimmed else (),
    )
    history = selected.pairs
    turn = Turn(
        scope,
        q.request,
        len(history) + 1,
        work,
        current,
        required_position=1 if first else None,
        source_refs=selected.refs,
        summary_refs=selected.summaries,
        history_partial=selected.trimmed,
    )
    policy = policy_for(
        q.question, q.language, bool(q.quote), prior=selected.routing, extracting=extracting
    )
    dependencies = set(selected.refs)
    if q.quote:
        dependencies.add(q.quote)
    dependencies.update(r.quote_ref for r in records if r.turn_ref in dependencies and r.quote_ref)
    stamps = tuple(
        (row.turn_ref, fingerprint(row))
        for row in (*records, *(branch.dependencies if branch else ()))
        if row.turn_ref in dependencies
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
        contract,
        readiness,
        selected,
        stamps,
    )
