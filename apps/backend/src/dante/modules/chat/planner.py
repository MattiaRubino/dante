"""Adapt server-owned history to the same decision and invocation path as the lab."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from uuid import UUID, uuid7

from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.context_composition import Composition, compose_dialogue
from dante.modules.intelligence.application.conversation import (
    CHOICE,
    FIRST,
    RECALL,
    REVIEW,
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
from dante.platform.observability.phases import Axis
from dante.platform.observability.phases import observe as phase_signal

from . import clarification
from .context import Branch, acquisition, fingerprint
from .contracts import ChatSend, problem
from .protected_content import excluded, excluded_context, input_risk, signals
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


def _branch_evidence(need: UUID, cut: BranchCut | None, selected: Selection) -> EvidenceBundle:
    """A reduced branch supports bounded continuity, never an exhaustive count."""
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
    return EvidenceBundle(
        need,
        slices,
        frozenset(selected.refs) - selected.counters,
        selected.counters,
        selected.required,
        frozenset(),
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
            or not self.cut.version
            or not isinstance(self.cut.version, bytes)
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
            and self.bundle
            == _branch_evidence(self.context.information_need_ids[0], self.cut, self.selection)
            and all(
                s.allow_count is False
                and s.exhausted is (not self.selection.trimmed)
                and isinstance(s.advertised, InformationGuarantee)
                and isinstance(s.achieved, InformationGuarantee)
                for s in self.bundle.sources
            )
            and self.bundle.covers(sources)
            and self.selection.refs == self.turn.source_refs
            and self.history == self.selection.pairs
            and (not sources or self.cut is not None)
            and len(self.stamps) == len(dict(self.stamps))
            and sources <= {ref for ref, _ in self.stamps}
            and (not self.quoted or bool(self.stamps))
            and bool(self.wire_bytes)
            and self.wire_bytes
            == tuple(
                (p.digest, gateway.route_size(p.model, self.turn.text, self.history, destination=p))
                for p in self.admission.profiles
            )
            and all(size <= self.retrieval.budget_units for _, size in self.wire_bytes)
        )


def _dependencies(refs: set[UUID], upstream: dict[UUID, UUID]) -> set[UUID]:
    """Close over every quotation, including ancestors outside the recent window."""
    found = set(refs)
    pending = list(found)
    while pending:
        parent = upstream.get(pending.pop())
        if parent is not None and parent not in found:
            found.add(parent)
            pending.append(parent)
    return found


def _restricted(
    selected: Selection,
    rows: tuple[ChatTurnRow, ...],
    upstream: dict[UUID, UUID],
    quote: UUID | None,
    current: str,
) -> set[UUID]:
    """Inspect original exchanges before any shortening, then exclude all derived quotations."""
    refs = set(selected.refs)
    if quote:
        refs.add(quote)
    dependencies = _dependencies(refs, upstream)
    risks = {
        row.turn_ref: signals(row.question) | signals(row.answer) | signals(row.quotation)
        for row in rows
        if row.turn_ref in dependencies
    }
    denied = {ref for ref, risk in risks.items() if risk.blocked}
    if denied:
        children: dict[UUID, list[UUID]] = {}
        for child, parent in upstream.items():
            children.setdefault(parent, []).append(child)
        pending = list(denied)
        while pending:
            for child in children.get(pending.pop(), ()):
                if child not in denied:
                    denied.add(child)
                    pending.append(child)
        dependencies = _dependencies(refs - denied, upstream)

    # Reassess the original material contributing to the surviving projection.
    # An extractive summary can omit a signal without removing its influence.
    combined = signals(current)
    for ref, risk in risks.items():
        if ref in dependencies:
            combined |= risk
    if combined.blocked:
        raise problem("protected_context", 422)
    return denied & refs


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
    if extracting != (destination is not None) or (extracting and branch is not None):
        raise problem("conflict")
    if extracting and (records or q.quote or q.source or q.excerpt):
        raise problem("conflict")
    if input_risk(q.question, q.excerpt).blocked:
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
    source_rows = (*records, *(branch.dependencies if branch else ()))
    upstream = {row.turn_ref: row.quote_ref for row in source_rows if row.quote_ref}
    try:
        ceiling = min(gateway.projection_ceiling(), contract.resource_constraints.max_bytes)
        filtered = False
        phase_signal(Axis.BEFORE, len(sources))
        if destination:
            selected = select_current_projection(
                current=current,
                system=destination.instructions,
                ceiling=ceiling,
                encoded_size=gateway.encoded_size,
            )
        else:

            def select(available: tuple[Source, ...], *, partial: bool) -> Selection:
                return select_context(
                    q.question,
                    available,
                    current=current,
                    system=gateway.INSTRUCTIONS,
                    ceiling=ceiling,
                    encoded_size=gateway.encoded_size,
                    has_quote=bool(q.quote),
                    incomplete=partial,
                    overflow=bool(branch and branch.overflow),
                )

            selected = select(sources, partial=bool(branch and branch.partial))
            denied = _restricted(selected, source_rows, upstream, q.quote, current)
            if denied:
                filtered = True
                phase_signal(Axis.COVERAGE, "filtered")
                # The immediate parent may be the referent even for an elliptical reply.
                # Never redirect a quotation, review, ordinal or explicit recall.
                if (
                    q.quote in denied
                    or q.parent in denied
                    or denied & (selected.required | selected.counters)
                    or REVIEW.search(q.question)
                    or RECALL.search(q.question)
                    or CHOICE.search(q.question)
                ):
                    raise problem("protected_context", 422)
                # Re-evaluate only the remaining admitted groups. Freeing space does
                # not authorize bringing in other texts or changing the active rule.
                retained = set(selected.refs) - denied
                reduced = select(tuple(s for s in sources if s.ref in retained), partial=True)
                if (
                    reduced.required != selected.required
                    or reduced.counters != selected.counters
                    or reduced.readiness
                    is not ContextReadinessState.PARTIAL_WITH_DECLARED_LIMITATION
                ):
                    raise problem("protected_context", 422)
                selected = reduced
    except ValueError as exc:
        phase_signal(Axis.COVERAGE, "invalid")
        raise problem("length", 422) from exc
    phase_signal(Axis.AFTER, len(selected.refs))
    if selected.insufficient_coverage:
        phase_signal(Axis.COVERAGE, "insufficient")
    elif selected.readiness == ContextReadinessState.NEEDS_CLARIFICATION:
        phase_signal(Axis.COVERAGE, "ambiguous")
    elif not filtered:
        phase_signal(Axis.COVERAGE, "trimmed" if selected.trimmed else "selected")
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
    dependencies = _dependencies(dependencies, upstream)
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
    bundle = _branch_evidence(needs[0], cut, selected)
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
