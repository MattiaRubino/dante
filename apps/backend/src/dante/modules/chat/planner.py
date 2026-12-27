"""Adapt server-owned history to the same decision and invocation path as the lab."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from uuid import UUID, uuid7

from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.context_composition import Composition, compose_dialogue
from dante.modules.intelligence.application.conversation import (
    CHOICE,
    FIRST,
    Selection,
    Source,
    quoted,
    select_context,
    select_current_projection,
)
from dante.modules.intelligence.application.dialogue import Access, Scope, Turn
from dante.modules.intelligence.application.dispatch import (
    Resolution,
)
from dante.modules.intelligence.application.evidence import (
    EvidenceBundle,
    Gap,
    SourceSlice,
)
from dante.modules.intelligence.application.gateway import Manifest
from dante.modules.intelligence.application.intent import coverage
from dante.modules.intelligence.contracts.context import (
    ContextPlan,
    ContextReadiness,
    ContextReadinessState,
    InformationGuarantee,
)
from dante.modules.intelligence.contracts.model_access import (
    ConversationExchange,
)
from dante.modules.intelligence.contracts.retrieval import RetrievalPlan
from dante.modules.intelligence.contracts.work import WorkContract
from dante.modules.intelligence.home_gateway import LIMITS as LIMITS
from dante.platform.database.mappings.chat import ChatTurnRow

from . import clarification
from .context import Branch, acquisition, fingerprint
from .contracts import ChatSend, problem
from .protected_content import excluded, excluded_context
from .retrieval import BranchCut


def _grant(turn: Turn, admission: gateway.Admission) -> Access:
    return Access(
        turn.scope,
        turn.work.work_id,
        1,
        turn.work.execution_deadline,
        turn.work.revision,
        frozenset(range(1, turn.position)),
        frozenset(p.digest for p in admission.profiles),
    )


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
    composition: Composition = field(repr=False)
    readiness: ContextReadiness
    retrieval: RetrievalPlan
    bundle: EvidenceBundle
    wire_bytes: tuple[tuple[str, int], ...]
    selection: Selection
    cut: BranchCut | None
    stamps: tuple[tuple[UUID, bytes], ...] = field(repr=False)

    def verified(self) -> bool:
        if excluded(self.question) or excluded_context(self.turn.text, self.history):
            return False
        work = self.turn.work
        if (
            self.turn.local_only
            or self.turn.position != len(self.history) + 1
            or self.access.expires.utcoffset() is None
            or self.access.expires.astimezone(UTC) != work.execution_deadline.astimezone(UTC)
            or self.access != _grant(self.turn, self.admission)
            or not self.admission.bound_to(
                work.work_id, work.purpose, self.language, work.execution_deadline
            )
            or self.admission.task.value != self.strategy
            or self.admission.profiles[0].model != self.model
            or self.admission.profiles[0].maximum != self.maximum
        ):
            return False
        sources = frozenset(self.turn.source_refs)
        if self.cut and (
            self.cut.client != self.turn.scope.conversation
            or str(self.cut.owner) != self.context.principal_binding
            or len(self.bundle.sources) != 1
            or self.bundle.sources[0].source != self.cut.chat
            or self.bundle.sources[0].revision != self.cut.version
        ):
            return False
        return (
            self.composition.faithful()
            and self.composition.plan == self.context
            and self.composition.retrieval == self.retrieval
            and self.composition.readiness == self.readiness
            and self.composition.selection == self.selection
            and self.composition.stamps == self.stamps
            and self.composition.turn == self.turn
            and self.readiness.state == self.selection.readiness
            and self.retrieval.work_id == self.turn.work.work_id
            and self.retrieval.context_plan_id == self.context.plan_id
            and self.retrieval.context_plan_revision == self.context.revision
            and self.retrieval.work_id == self.context.work_id
            and self.retrieval.work_revision == self.context.work_revision
            and self.retrieval.information_need_ids == self.context.information_need_ids
            and self.bundle.need in self.context.protected_need_ids
            and self.selection.counters == self.bundle.counter
            and self.selection.required == self.bundle.required
            and self.bundle.covers(sources)
            and self.selection.refs == self.turn.source_refs
            and self.history == self.selection.pairs
            and (not sources or self.cut is not None)
            and sources <= {ref for ref, _ in self.stamps}
            and bool(self.wire_bytes)
            and self.wire_bytes
            == tuple(
                (p.digest, gateway.route_size(p.model, self.turn.text, self.history, destination=p))
                for p in self.admission.profiles
            )
            and all(size <= self.retrieval.budget_units for _, size in self.wire_bytes)
        )


def prepare(
    q: ChatSend,
    rows: list[ChatTurnRow] | Branch,
    owner: UUID,
    work_id: UUID,
    deadline: datetime,
    *,
    extracting: bool = False,
    destination: Manifest | None = None,
) -> Plan | Resolution:
    branch = rows if isinstance(rows, Branch) else None
    records = rows.rows if isinstance(rows, Branch) else rows
    if destination and (not extracting or branch is not None):
        raise problem("conflict")
    if extracting and (records or q.quote or q.source or q.excerpt):
        raise problem("conflict")
    if excluded(q.question) or excluded(q.excerpt):
        raise problem("protected_content", 422)
    if not extracting:
        native = coverage(q.question, q.language, quoted=bool(q.quote))
        if isinstance(native, Resolution):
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
        destination.purpose if destination else "dialogue",
        str(owner),
        str(owner),
        "home-chat",
        ("dialogue",),
        deadline,
    )
    intent = (
        branch.acquisition
        if branch and branch.acquisition
        else acquisition(q, owner, work_id, purpose=work.purpose)
    )
    contract, retrieval = intent.context, intent.retrieval
    needs = contract.information_need_ids
    if (
        contract.work_id != work_id
        or contract.principal_binding != str(owner)
        or contract.privacy_compartment != str(q.id)
    ):
        raise problem("conflict")
    if (
        branch
        and branch.cut
        and (branch.cut.owner != owner or branch.cut.client != q.id or branch.cut.tip != q.parent)
    ):
        raise problem("conflict")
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
    if (
        branch
        and branch.lists
        and records
        and records[0].turn_ref == q.parent == q.head
        and not (q.quote or q.source or q.excerpt)
    ):
        resumed = clarification.follow_up(
            q.question,
            records[0].question,
            () if branch.overflow else sources,
            branch.lists,
            q.language == "it",
        )
        if resumed:
            return resumed
    current = quoted(q.question, q.excerpt)
    try:
        ceiling = min(gateway.projection_ceiling(), contract.resource_constraints.max_bytes)
        if destination:
            selected = select_current_projection(
                current=current,
                system=destination.instructions,
                ceiling=ceiling,
                encoded_size=gateway.encoded_size,
            )
        else:
            selected = select_context(
                q.question,
                sources,
                current=current,
                system=gateway.INSTRUCTIONS,
                ceiling=ceiling,
                encoded_size=gateway.encoded_size,
                has_quote=bool(q.quote),
                incomplete=bool(branch and branch.partial),
                overflow=bool(branch and branch.overflow),
            )
    except ValueError as exc:
        raise problem("length", 422) from exc
    if selected.readiness == ContextReadinessState.NEEDS_CLARIFICATION:
        if selected.insufficient_coverage:
            return Resolution(
                "native",
                "Non posso verificare tutti i vincoli della conversazione. Puoi riportare quelli ancora validi? Nessuna azione avviata."
                if q.language == "it"
                else "I can't verify every conversation constraint. Which ones still apply? No action started.",
            )
        if CHOICE.search(q.question) and not (q.quote or q.source or q.excerpt or first):
            return clarification.ask(
                q.question, sources, selected.ambiguous_lists, q.language == "it"
            )
        return Resolution(
            "native",
            "A quale passaggio ti riferisci? Citalo o riportalo qui, così posso riprendere il filo."
            if q.language == "it"
            else "Which passage do you mean? Quote it or paste it here so I can pick up the thread.",
        )
    if len(selected.refs) > retrieval.max_candidates:
        raise problem("length", 422)
    history = selected.pairs
    if excluded_context(current, history):
        raise problem("protected_context", 422)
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
        q.question,
        q.language,
        bool(q.quote),
        prior=selected.routing,
        extracting=extracting,
        destination=destination,
    )
    dependencies = set(selected.refs)
    if q.quote:
        dependencies.add(q.quote)
    source_rows = (*records, *(branch.dependencies if branch else ()))
    upstream = {row.turn_ref: row.quote_ref for row in source_rows if row.quote_ref}
    frontier = list(dependencies)
    while frontier:
        ref = upstream.get(frontier.pop())
        if ref and ref not in dependencies:
            dependencies.add(ref)
            frontier.append(ref)
    stamps = tuple(
        (row.turn_ref, fingerprint(row)) for row in source_rows if row.turn_ref in dependencies
    )
    decision = policy.decide(turn, history)
    if isinstance(decision, Resolution):
        return decision
    mandate = gateway.mandate(work_id, q.language, deadline, destination)
    if decision.pinned_digest:
        mandate = replace(mandate, pinned=decision.pinned_digest)
    admission = gateway.select(mandate, policy, decision.task, current, history)
    if not admission:
        raise problem("disabled", 503)
    access = _grant(turn, admission)
    primary = admission.profiles[0]
    cut = branch.cut if branch else None
    slices: tuple[SourceSlice, ...] = ()
    if cut:
        guarantee = (
            InformationGuarantee.BEST_EFFORT
            if selected.trimmed
            else InformationGuarantee.BOUNDED_COMPLETE
        )
        slices = (
            SourceSlice(
                cut.chat,
                cut.version,
                InformationGuarantee.BOUNDED_COMPLETE,
                guarantee,
                not selected.trimmed,
                frozenset({Gap.INCOMPLETE}) if selected.trimmed else frozenset(),
            ),
        )
    bundle = EvidenceBundle(
        needs[0],
        slices,
        frozenset(selected.refs) - selected.counters,
        selected.counters,
        selected.required,
        frozenset(),
    )
    wire = tuple(
        (p.digest, gateway.route_size(p.model, current, history, destination=p))
        for p in admission.profiles
    )
    if not bundle.covers(frozenset(selected.refs)) or any(
        size > retrieval.budget_units for _, size in wire
    ):
        raise problem("length", 422)
    composition = compose_dialogue(contract, retrieval, turn, selected, stamps, datetime.now(UTC))
    if composition.readiness.state != selected.readiness:
        raise problem("conflict")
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
        composition,
        composition.readiness,
        retrieval,
        bundle,
        wire,
        selected,
        branch.cut if branch else None,
        stamps,
    )
