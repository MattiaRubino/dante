"""Adapt server-owned history to the same decision and invocation path as the lab."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from uuid import UUID, uuid7

from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.conversation import (
    FIRST,
    Selection,
    Source,
    quoted,
    select_context,
)
from dante.modules.intelligence.application.dialogue import Access, Scope, Turn
from dante.modules.intelligence.application.dispatch import (
    Resolution,
)
from dante.modules.intelligence.application.intent import coverage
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
)
from dante.modules.intelligence.contracts.work import WorkContract
from dante.modules.intelligence.home_gateway import LIMITS as LIMITS
from dante.platform.database.mappings.chat import ChatTurnRow

from .context import MAX_SIGNALS, RECENT, Branch, fingerprint
from .contracts import ChatSend, problem
from .retrieval import BranchCut


@dataclass(frozen=True, slots=True)
class Plan:
    turn: Turn
    history: tuple[ConversationExchange, ...]
    access: Access
    admission: gateway.Admission
    strategy: str
    model: str
    maximum: int
    question: str = field(repr=False)
    language: str
    quoted: bool
    context: ContextPlan
    readiness: ContextReadiness
    selection: Selection
    cut: BranchCut | None
    stamps: tuple[tuple[UUID, bytes], ...] = field(repr=False)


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
        ContextResourceConstraints(
            RECENT + 3 * MAX_SIGNALS + 64, LIMITS.input_bytes, LIMITS.input_bytes, 1
        ),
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
            system=gateway.INSTRUCTIONS,
            ceiling=min(gateway.projection_ceiling(), contract.resource_constraints.max_bytes),
            encoded_size=gateway.encoded_size,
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
    policy = gateway.policy_for(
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
    mandate = gateway.mandate(work_id, q.language, deadline)
    if decision.pinned_digest:
        mandate = replace(mandate, pinned=decision.pinned_digest)
    admission = gateway.select(mandate, policy, decision.task, current, history)
    if not admission:
        raise problem("disabled", 503)
    access = Access(
        scope,
        work_id,
        1,
        deadline,
        1,
        frozenset(range(1, turn.position)),
        frozenset(p.digest for p in admission.profiles),
    )
    primary = admission.profiles[0]
    return Plan(
        turn,
        history,
        access,
        admission,
        decision.task.value,
        primary.model,
        primary.maximum,
        q.question,
        q.language,
        bool(q.quote),
        contract,
        readiness,
        selected,
        branch.cut if branch else None,
        stamps,
    )
