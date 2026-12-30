"""Context boundaries with synthetic sources and a local transport envelope."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from threading import Barrier
from typing import Any
from uuid import uuid4, uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.chat.context import Branch
from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.planner import Plan, prepare
from dante.modules.chat.retrieval import BranchCut
from dante.modules.intelligence import home_gateway
from dante.modules.intelligence.application.context_composition import (
    AcquisitionBudget,
    Volume,
    evaluate_states,
)
from dante.modules.intelligence.application.conversation import Source, select_context
from dante.modules.intelligence.contracts import context as c
from dante.modules.temporal.execution_window import SessionPanelPauseRange, SessionPanelVisual
from dante.modules.temporal.recorded_total import aggregate
from dante.platform.database.mappings.chat import ChatTurnRow


def dialogue() -> Plan:
    result = prepare(
        ChatSend(id=uuid4(), request=uuid4(), question='Riassumi "perché" 🕰️'),
        [
            ChatTurnRow(
                turn_ref=uuid7(),
                model="fixture",
                status="completed",
                question="Mai spostare il lavoro",
                answer="Testo della fonte",
            )
        ],
        uuid7(),
        uuid7(),
        datetime.now(UTC) + timedelta(seconds=50),
    )
    assert isinstance(result, Plan)
    return result


@pytest.mark.parametrize("position", [0, 60, 120])
def test_constraint_survives_position_and_incomplete_context_abstains(position: int) -> None:
    turns = [
        ChatTurnRow(
            turn_ref=uuid7(), model="fixture", status="completed", question="Pausa", answer="Ok"
        )
        for _ in range(121)
    ]
    turns[position].question = "Mai spostare il lavoro di giovedì."
    branch = Branch(
        turns, {r.turn_ref: i for i, r in enumerate(turns)}, partial=False, overflow=False
    )
    q = ChatSend(
        id=uuid4(),
        request=uuid4(),
        question="Riassumi i vincoli del lavoro.",
        head=turns[0].turn_ref,
        parent=turns[0].turn_ref,
    )
    deadline = datetime.now(UTC) + timedelta(seconds=50)
    owner = uuid7()
    unbound = prepare(q, branch, owner, uuid7(), deadline)
    assert isinstance(unbound, Plan)
    assert not unbound.verified()
    branch = replace(branch, cut=BranchCut(owner, q.id, uuid7(), turns[0].turn_ref, b"x" * 32))
    plan = prepare(q, branch, owner, uuid7(), deadline)
    assert isinstance(plan, Plan)
    assert turns[position].turn_ref in plan.selection.required
    assert turns[position].turn_ref in plan.selection.counters
    assert plan.verified()
    limited = prepare(q, replace(branch, overflow=True), owner, uuid7(), deadline)
    assert not isinstance(limited, Plan)
    assert limited.text
    assert "verificare tutti i vincoli" in limited.text


def test_roles_revisions_and_recipients_must_survive_serialization() -> None:
    plan = dialogue()
    frozen = plan.composition
    profile = plan.admission.profiles[0]
    now = datetime.now(UTC)
    size = dict(plan.wire_bytes)[profile.digest]
    view = frozen.project(profile, size, now)
    other = frozen.project(profile, size, now)
    assert view
    assert other
    assert view.context.context_id != other.context.context_id
    assert view.readiness.readiness_id != other.readiness.readiness_id
    assert view.volume.octets == size > len(plan.turn.text.encode())
    assert view.context.fragment_ids == tuple(f.fragment_id for f in frozen.fragments)
    first, second, current = frozen.fragments
    assert current.instruction_provenance is c.InstructionProvenance.CURRENT_USER_INSTRUCTION
    for changed in (
        replace(frozen, fragments=(second, current)),
        replace(frozen, fragments=(second, first, current)),
        replace(
            frozen,
            fragments=(
                replace(
                    first, instruction_provenance=c.InstructionProvenance.TRUSTED_SYSTEM_INSTRUCTION
                ),
                second,
                current,
            ),
        ),
        replace(frozen, audience=replace(frozen.audience, compartment="shared")),
        replace(frozen, readiness=replace(frozen.readiness, plan_revision=2)),
    ):
        assert changed.project(profile, size, now) is None
    assert frozen.project(replace(profile, tokenizer="remote"), size, now) is None
    assert frozen.project(profile, profile.input_bytes + 1, now) is None
    denied = view.receipt(uuid7(), c.ExposureState.NOT_SENT, now)
    assert not denied.exposed_fragment_ids
    assert not denied.source_bindings
    possible = view.receipt(uuid7(), c.ExposureState.POSSIBLE, now)
    assert possible.exposed_fragment_ids == view.context.fragment_ids
    assert "Mai spostare" not in repr(possible)
    assert "internal_processing_unobserved" in possible.limitations


def test_shared_destination_rebuilds_only_from_its_own_authorized_record() -> None:
    from dante.modules.intelligence.contracts.references import NativeRefBinding

    private = dialogue().composition
    target = NativeRefBinding(uuid7())
    now = datetime.now(UTC)
    shared = replace(private.audience, compartment="shared", classes=frozenset({"published"}))
    fields = frozenset({"hour"})
    plan = c.ContextPlan(
        uuid7(),
        1,
        uuid7(),
        1,
        "published_hour",
        shared.purpose,
        shared.principal,
        c.RealityScope(c.RealityScopeKind.CANONICAL_CURRENT),
        shared.compartment,
        c.ContextResourceConstraints(1, 200, 200, 0),
        (uuid7(),),
        known_targets=(target,),
        actor_binding=shared.principal,
    )
    assert (
        shared.rebuild_record(private.plan, fields, now, lambda *_: pytest.fail("private plan"))
        is None
    )

    allowed = c.RecordContextRepresentation((c.ContextField("hour", "16:00"),))
    record = c.ContextFragment(
        uuid7(),
        plan.information_need_ids,
        target,
        c.SourceRealityClass.CANONICAL_CURRENT,
        plan.reality_scope,
        c.ReferenceBindingState.EXACT,
        "schedule",
        "published",
        c.InstructionProvenance.DATA,
        now,
        c.SourceCurrentness.CURRENT,
        allowed,
        source_version_ref="schedule/v2",
        purpose_restrictions=(shared.purpose,),
    )

    def reread(destination: c.ContextPlan, columns: frozenset[str]) -> c.ContextFragment:
        assert destination == plan
        assert columns == fields
        return record

    result = shared.rebuild_record(plan, fields, now, reread)
    assert result == allowed
    assert "Mai spostare" not in repr(result)
    rejected = (
        *private.fragments,
        replace(record, sensitivity="private"),
        replace(record, derived_sensitivity="private"),
        replace(record, source_binding=NativeRefBinding(uuid7())),
        replace(record, transformation_lineage=("personal_ranking",)),
        replace(record, provenance_refs=("private-source",)),
        replace(record, source_class=c.SourceRealityClass.DERIVED_PROJECTION),
        replace(
            record,
            representation=c.RecordContextRepresentation(
                (*allowed.fields, c.ContextField("reason", "private preference"))
            ),
        ),
    )
    for refused in rejected:
        assert shared.rebuild_record(plan, fields, now, lambda *_, value=refused: value) is None


def test_combination_and_required_coverage_are_checked_after_reduction() -> None:
    plan = dialogue()
    now = datetime.now(UTC)
    view = plan.composition
    a, b = (
        replace(f, sensitivity=s)
        for f, s in zip(view.fragments[:2], ("place", "person"), strict=True)
    )
    audience = replace(
        view.audience,
        classes=frozenset({"place", "person"}),
        forbidden_sets=(frozenset({"place", "person"}),),
    )
    assert audience.admits(plan.context, (a,), now)
    assert audience.admits(plan.context, (b,), now)
    assert not audience.admits(plan.context, (a, b), now)
    required, optional = plan.readiness.need_states
    with pytest.raises(ValueError, match="partition"):
        evaluate_states(plan.context, (optional,), now=now)
    partial = replace(required, status=c.InformationNeedStatus.PARTIAL)
    assert (
        evaluate_states(plan.context, (partial, optional), now=now, limitations=("gap",)).state
        is c.ContextReadinessState.INSUFFICIENT
    )
    blocked = replace(optional, status=c.InformationNeedStatus.POLICY_BLOCKED)
    assert (
        evaluate_states(plan.context, (partial, blocked), now=now).state
        is c.ContextReadinessState.POLICY_BLOCKED
    )


def test_joint_budget_includes_output_margin_and_distinct_pages() -> None:
    limits = c.ContextResourceConstraints(5, 5000, 4096, 1)
    assert Volume(4, 3200, 2650).fits(limits, 4096, 768, 256)
    assert not Volume(5, 3680, 3130).fits(limits, 4096, 768, 256)
    assert not Volume(4, 5001, 2650).fits(limits, 4096, 768, 256)
    now = datetime.now(UTC)
    budget = AcquisitionBudget(pages=3, items=10, deadline=now + timedelta(seconds=30))
    source, need = uuid7(), uuid7()
    assert budget.reserve(need, source, b"v", None, items=6, now=now)
    assert not budget.reserve(need, source, b"v", None, items=0, now=now)
    assert not budget.reserve(uuid7(), source, b"v", None, items=6, now=now)
    assert budget.reserve(need, source, b"v", "next", items=4, now=now)
    assert not budget.reserve(need, source, b"v", "last", items=0, now=now + timedelta(seconds=30))


def test_budget_drops_only_the_optional_group_and_refuses_a_lost_exception() -> None:
    # 2,650 inclusive of framing. The other complete exchange costs 480.
    text = "Organizziamo il lavoro"
    system = "Dante"
    required = "Mai spostare il lavoro."
    body = "x" * (2650 - len(text) - len(system) - 128 - len(required))
    core = Source(uuid7(), 1, required, body)
    extra = Source(uuid7(), 0, "Tema", "y" * 412)
    selection = select_context(text, (core, extra), current=text, system=system, ceiling=3072)
    assert selection.refs == (core.ref,)
    assert selection.upper_bound == 2650
    assert selection.readiness is c.ContextReadinessState.PARTIAL_WITH_DECLARED_LIMITATION
    exception = replace(extra, question="Salvo sabato", answer="y" * 404)
    refused = select_context(text, (core, exception), current=text, system=system, ceiling=3072)
    assert refused.insufficient_coverage
    assert not refused.pairs
    complete = select_context(text, (core, exception), current=text, system=system, ceiling=3130)
    assert complete.upper_bound == 3130
    assert complete.refs == (core.ref, exception.ref)


def test_two_real_readers_compete_before_spending_shared_capacity() -> None:
    now = datetime.now(UTC)
    budget = AcquisitionBudget(pages=2, items=10, deadline=now + timedelta(seconds=30))
    start = Barrier(2, timeout=5)
    source = uuid7()

    def reserve() -> bool:
        start.wait()
        return budget.reserve(uuid7(), source, b"cut", None, items=6, now=now)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(reserve) for _ in range(2)]
        assert sorted(f.result(timeout=6) for f in futures) == [False, True]
    assert budget.reserve(uuid7(), source, b"cut", None, items=4, now=now)


def test_unchanged_ids_cannot_weaken_the_contract_for_either_consumer() -> None:
    plan = dialogue()
    view = plan.composition
    first, other = view.needs
    read, search = view.strategies
    retrieval = view.retrieval
    now = datetime.now(UTC)
    changes = (
        replace(view, needs=(replace(first, subject_bindings=(str(uuid7()),)), other)),
        replace(view, needs=(replace(first, revision=2), other)),
        replace(view, needs=(replace(first, purpose="unrelated"), other)),
        replace(view, needs=(replace(first, criticality=other.criticality), other)),
        replace(
            view, needs=(replace(first, coverage_requirement=other.coverage_requirement), other)
        ),
        replace(view, needs=(first, replace(other, origin=first.origin))),
        replace(
            view, strategies=(replace(read, required_guarantee=search.required_guarantee), search)
        ),
        replace(view, strategies=(read, replace(search, kind=read.kind))),
        replace(view, strategies=(replace(read, max_refinements=read.max_refinements + 1), search)),
        replace(view, strategies=(read, replace(search, source_classes=("external",)))),
        replace(view, retrieval=replace(retrieval, work_revision=2)),
        replace(view, retrieval=replace(retrieval, context_plan_id=uuid7())),
        replace(view, retrieval=replace(retrieval, purpose="unrelated")),
        replace(view, retrieval=replace(retrieval, excluded_source_classes=())),
        replace(view, retrieval=replace(retrieval, budget_units=0)),
        replace(view, retrieval=replace(retrieval, max_candidates=retrieval.max_candidates + 1)),
        replace(view, retrieval=replace(retrieval, permitted_transformations=("arbitrary",))),
        replace(view, plan=replace(view.plan, objective="unrelated")),
    )
    for profile in home_gateway.catalogue():
        size = home_gateway.route_size(profile.model, plan.turn.text, plan.history)
        assert view.project(profile, size, now)
        for changed in changes:
            assert not changed.faithful()
            assert changed.project(profile, size, now) is None


@pytest.mark.parametrize("invalid", [True, False, 1.0, 0.5, "1"])
def test_exact_numeric_identity_and_measurements_across_consumers(invalid: Any) -> None:
    plan = dialogue()
    view = plan.composition
    profile = plan.admission.profiles[0]
    now = datetime.now(UTC)
    projection = view.project(profile, dict(plan.wire_bytes)[profile.digest], now)
    assert projection
    receipt = projection.receipt(uuid7(), c.ExposureState.ESTABLISHED, now)
    for record, keys in (
        (view.plan, ("revision", "work_revision")),
        (view.needs[0], ("revision",)),
        (view.readiness, ("plan_revision",)),
        (projection.context, ("work_revision", "plan_revision")),
        (receipt, ("work_revision", "plan_revision")),
        (view.fragments[0], ("estimated_tokens", "size_bytes")),
    ):
        for key in keys:
            with pytest.raises(ValueError, match="revision" if "revision" in key else key):
                replace(record, **{key: invalid})


def test_capacity_boundaries_require_whole_measured_units() -> None:
    limits = c.ContextResourceConstraints(3, 10, 11, 0)
    volume = Volume(3, 10, 11)
    assert volume.fits(limits, 15, 3, 1)
    assert not volume.fits(limits, 14, 3, 1)
    assert not volume.fits(limits, 15, True, 1)
    assert not volume.fits(limits, 15, 3, False)
    for field in ("max_fragments", "max_bytes", "max_estimated_tokens", "max_refinements"):
        with pytest.raises(ValueError, match=field):
            replace(limits, **{field: True})
    retrieval = dialogue().retrieval
    with pytest.raises(ValueError, match="max_candidates"):
        replace(retrieval, max_candidates=True)
    with pytest.raises(ValueError, match="max_refinements"):
        replace(retrieval, max_refinements=True)
    with pytest.raises(ValueError, match="budget_units"):
        replace(retrieval, budget_units=True)


def test_acquisition_deadline_and_fragment_expiry_use_the_actual_instant() -> None:
    view = dialogue().composition
    zone = ZoneInfo("Europe/Rome")
    first = datetime(2027, 10, 31, 2, 20, tzinfo=zone)
    later = first.replace(fold=1)
    between = first.replace(minute=50)
    past = later.replace(minute=5)
    assert AcquisitionBudget(pages=1, items=1, deadline=later).live(between)
    assert not AcquisitionBudget(pages=1, items=1, deadline=first).live(past)
    item = replace(view.fragments[0], retrieved_at=between, valid_until=later)
    assert view.audience.admits(view.plan, (item,), past)
    assert not view.audience.admits(view.plan, (item,), later)
    assert not view.audience.admits(view.plan, (item,), first)
    assert not view.audience.admits(view.plan, (), first.replace(tzinfo=None))


def test_combined_readiness_preserves_both_reasons_in_either_order() -> None:
    base = dialogue().context
    p = replace(base, protected_need_ids=base.information_need_ids)
    now = datetime.now(UTC)
    s, r = c.InformationNeedStatus, c.ContextReadinessState
    ranked = (
        (s.POLICY_BLOCKED, r.POLICY_BLOCKED),
        (s.SOURCE_RETIRED, r.INSUFFICIENT),
        (s.STALE, r.STALE),
        (s.CONFLICTED, r.CONFLICTED),
        (s.AMBIGUOUS_TARGET, r.NEEDS_CLARIFICATION),
        (s.AMBIGUOUS_INTERPRETATION, r.NEEDS_CLARIFICATION),
        (s.MISSING, r.NEEDS_ACQUISITION),
        (s.PARTIAL, r.NEEDS_ACQUISITION),
        (s.SOURCE_UNAVAILABLE, r.NEEDS_ACQUISITION),
        (s.SATISFIED, r.READY),
    )
    assert {status for status, _ in ranked} == set(s)
    first, second = p.information_need_ids
    for i, (a, _) in enumerate(ranked):
        for j, (b, _) in enumerate(ranked):
            reasons = c.NeedReadiness(first, a), c.NeedReadiness(second, b)
            for pair in (reasons, reasons[::-1]):
                ready = evaluate_states(
                    p, pair, now=now, recoverable=frozenset(p.protected_need_ids)
                )
                assert ready.state is ranked[min(i, j)][1]
                assert ready.need_states == pair


def test_recoverable_gap_cannot_hide_a_permanently_missing_requirement() -> None:
    p = dialogue().context
    need, optional = p.information_need_ids
    mandatory = c.NeedReadiness(need, c.InformationNeedStatus.MISSING)
    extra = c.NeedReadiness(optional, c.InformationNeedStatus.SOURCE_UNAVAILABLE)
    now = datetime.now(UTC)
    for states in ((mandatory, extra), (extra, mandatory)):
        assert (
            evaluate_states(p, states, now=now, recoverable=frozenset({optional})).state
            is c.ContextReadinessState.INSUFFICIENT
        )
        assert (
            evaluate_states(p, states, now=now, recoverable=frozenset({need, optional})).state
            is c.ContextReadinessState.NEEDS_ACQUISITION
        )


def test_each_consumer_rechecks_transport_cost_capabilities_and_reality() -> None:
    plan = dialogue()
    now = datetime.now(UTC)
    composition = plan.composition
    first = plan.admission.profiles[0]
    second = next(p for p in home_gateway.catalogue() if p.digest != first.digest)
    size = home_gateway.route_size(first.model, plan.turn.text, plan.history)
    other = home_gateway.route_size(second.model, plan.turn.text, plan.history)
    initial = composition.project(first, size, now)
    assert initial
    assert not composition.project(replace(second, input_bytes=other - 1), other, now)
    assert not composition.project(replace(second, tokenizer="remote"), other, now)
    assert not composition.project(replace(second, output_profile="schema"), other, now)
    assert not composition.project(replace(second, audience="shared"), other, now)
    assert not composition.project(second, 1, now)
    document = second.route.document
    for changed in (
        replace(document, feature_modes=(*document.feature_modes, "provider_native_tools:on")),
        replace(document, control_profiles=(*document.control_profiles, "schema:json")),
        replace(document, control_profiles=(*document.control_profiles, "tool-choice:auto")),
        replace(
            document,
            control_profiles=tuple(x for x in document.control_profiles if x != "schema:none"),
        ),
    ):
        profile = replace(second, route=replace(second.route, document=changed))
        assert not composition.project(profile, other, now)
    a, b, last = composition.fragments
    for revoked in (
        replace(a, source_class=c.SourceRealityClass.SCENARIO),
        replace(a, reference_binding=c.ReferenceBindingState.AMBIGUOUS),
        replace(a, size_bytes=1),
        replace(a, purpose_restrictions=()),
        replace(a, fragment_id=b.fragment_id),
        replace(a, instruction_provenance=c.InstructionProvenance.TOOL_OUTPUT),
    ):
        assert not replace(composition, fragments=(revoked, b, last)).project(second, other, now)
    valid = composition.project(second, other, now)
    assert valid
    assert valid.context.consumer_id == second.digest
    assert valid.readiness.readiness_id != initial.readiness.readiness_id
    assert valid.context.fragment_ids == initial.context.fragment_ids


@pytest.mark.parametrize("text", ["è", "漢字", "🕰️", '"\\n\\t"'])
def test_exact_wire_measure_includes_escaping_and_roles(text: str) -> None:
    profile = home_gateway.catalogue()[0]
    baseline = home_gateway.route_size(profile.model, "x", ()) - 1
    measured = home_gateway.route_size(profile.model, text, ())
    assert measured == baseline + home_gateway.encoded_size(text)
    assert measured > baseline + len(text)


def test_month_uses_only_completed_active_time_clipped_once() -> None:
    start = datetime(2026, 10, 1, tzinfo=UTC)
    end = start + timedelta(days=31)
    row = SessionPanelVisual(
        activity_ref=uuid7(),
        session_ref=uuid7(),
        planned_schedule_ref=uuid7(),
        started_at=start - timedelta(hours=1),
        ended_at=start + timedelta(hours=1),
        pause_ranges=[
            SessionPanelPauseRange(
                started_at=start - timedelta(minutes=2), ended_at=start + timedelta(minutes=15)
            )
        ],
    )
    running = row.model_copy(update={"ended_at": None, "session_ref": uuid7()})
    result = aggregate((row, row, running), start, end)
    assert result.active == timedelta(minutes=45)
    assert result.open_count == result.completed == 1
    with pytest.raises(ValueError, match="conflicting"):
        aggregate((row, row.model_copy(update={"ended_at": None})), start, end)


@pytest.mark.parametrize("reverse", [True, False])
def test_month_unions_distinct_attempts_but_counts_each_completed_identity(reverse: bool) -> None:
    from zoneinfo import ZoneInfo

    rome = ZoneInfo("Europe/Rome")
    start = datetime(2026, 10, 25, 2, 0, tzinfo=rome)
    middle = start.replace(fold=1)
    end = start.replace(hour=3)
    a = SessionPanelVisual(
        activity_ref=uuid7(),
        session_ref=uuid7(),
        planned_schedule_ref=None,
        started_at=start,
        ended_at=end,
        pause_ranges=[
            SessionPanelPauseRange(
                started_at=start.replace(minute=40), ended_at=middle.replace(minute=20)
            )
        ],
    )
    b = SessionPanelVisual(
        activity_ref=uuid7(),
        session_ref=uuid7(),
        planned_schedule_ref=uuid7(),
        started_at=start.replace(minute=30),
        ended_at=middle.replace(minute=5),
        pause_ranges=[],
    )
    rows = (a, b, a)
    result = aggregate(rows[::-1] if reverse else (b, a, b), start, end)
    assert result.active == timedelta(minutes=105)
    assert result.completed == 2
    assert aggregate(rows, start, middle).active == timedelta(hours=1)
    assert aggregate(rows, middle, end).active == timedelta(minutes=45)
    with pytest.raises(ValueError, match="conflicting"):
        aggregate((a, a.model_copy(update={"started_at": middle})), start, end)


def test_context_source_cannot_claim_unmeasured_or_conflicting_coverage() -> None:
    plan = dialogue()
    frozen = plan.composition
    first, *tail = frozen.fragments
    profile = plan.admission.profiles[0]
    now = datetime.now(UTC)
    for altered in (
        replace(first, contradiction_group_ref="unresolved"),
        replace(first, provenance_refs=("unverified",)),
        replace(first, source_version_ref="different"),
        replace(first, derived_sensitivity="private"),
        replace(first, retrieved_at=first.retrieved_at - timedelta(seconds=1)),
    ):
        changed = replace(frozen, fragments=(altered, *tail))
        assert changed.project(profile, dict(plan.wire_bytes)[profile.digest], now) is None


def test_reduced_branch_cannot_upgrade_continuity_to_a_complete_count() -> None:
    from dante.modules.intelligence.application.evidence import Gap

    owner, key, work, ref = uuid7(), uuid4(), uuid7(), uuid7()
    q = ChatSend(
        id=key,
        request=uuid4(),
        question="Explain this further",
        head=ref,
        parent=ref,
        language="en",
    )
    row = ChatTurnRow(
        turn_ref=ref,
        question="Talk about rocks",
        answer="Basalt",
        status="completed",
        model="fixture",
    )
    cut = BranchCut(owner, key, uuid7(), ref, b"x" * 32)
    for partial in (True, False):
        branch = Branch([row], {ref: 0}, partial=partial, overflow=False, cut=cut)
        plan = prepare(q, branch, owner, work, datetime.now(UTC) + timedelta(seconds=50))
        assert isinstance(plan, Plan)
        assert plan.verified()
        assert plan.selection.trimmed is partial
        (source,) = plan.bundle.sources
        for wrong in (
            replace(source, allow_count=True),
            replace(source, exhausted=not source.exhausted),
            replace(source, gaps=frozenset() if partial else frozenset({Gap.STALE})),
            replace(source, achieved=c.InformationGuarantee.EXACT),
        ):
            assert not replace(plan, bundle=replace(plan.bundle, sources=(wrong,))).verified()
        assert not replace(
            plan, bundle=replace(plan.bundle, support=frozenset({uuid7()}))
        ).verified()
        assert not replace(
            plan,
            stamps=plan.stamps * 2,
            composition=replace(plan.composition, stamps=plan.stamps * 2),
        ).verified()


def test_optional_history_rebuild_never_removes_required_evidence_or_a_quote() -> None:
    from dante.platform.http.problem import ProblemError

    owner, key = uuid7(), uuid4()
    base = ChatTurnRow(
        turn_ref=uuid7(),
        question="Sono celiaco",
        answer="Frase innocua",
        status="completed",
        model="fixture",
    )
    latest = ChatTurnRow(
        turn_ref=uuid7(),
        question="Illustra i cristalli",
        answer="Quarzo",
        status="completed",
        model="fixture",
        parent_ref=base.turn_ref,
    )
    q = ChatSend(
        id=key,
        request=uuid4(),
        parent=latest.turn_ref,
        head=latest.turn_ref,
        question="Come funziona il sonar?",
    )
    deadline = datetime.now(UTC) + timedelta(seconds=45)
    branch = Branch(
        [latest, base],
        {latest.turn_ref: 0, base.turn_ref: 1},
        False,
        False,
        cut=BranchCut(owner, key, uuid7(), latest.turn_ref, b"x" * 32),
    )
    for mode in ("citation", "inherited", "restriction", "correction", "review"):
        base.question = "Sono celiaco"
        latest.question = "Illustra i cristalli"
        latest.quote_ref = latest.quotation = None
        packet = q
        if mode == "citation":
            packet = q.model_copy(update={"quote": base.turn_ref, "excerpt": base.answer})
        if mode == "inherited":
            latest.quote_ref = base.turn_ref
            latest.quotation = base.answer
        if mode == "restriction":
            base.question += ". Non usare metafore."
        if mode == "correction":
            latest.question = "Anzi, rettifico."
        if mode == "review":
            packet = q.model_copy(update={"question": "Riassumi la conversazione"})
        with pytest.raises(ProblemError) as err:
            prepare(packet, branch, owner, uuid7(), deadline)
        assert err.value.code == "chat.protected_context"


@pytest.mark.parametrize(
    ("reaction", "context"),
    [
        ("Mi sento male", "Quali ingredienti contiene?"),
        ("I react badly to it", "Can you check the restaurant?"),
        ("I **get** sick", "Is it safe to eat?"),
        ("Ho problemi con questa miscela", "Parlavo del pasto."),
    ],
)
def test_joint_disclosure_blocks_both_orders_without_changing_individual_facts(
    reaction: str,
    context: str,
) -> None:
    from dante.modules.chat.protected_content import excluded, excluded_context
    from dante.modules.intelligence.contracts.model_access import ConversationExchange
    from dante.platform.http.problem import ProblemError

    assert not excluded(reaction)
    assert not excluded(context)
    for first, last in ((reaction, context), (context, reaction)):
        pair = ConversationExchange(1, first, "OK")
        assert not excluded_context("Continua", (pair,))
        assert excluded_context(last, (pair,))
        assert excluded_context("Continua", (ConversationExchange(1, first, last),))
        source = ChatTurnRow(
            turn_ref=uuid7(), question=first, answer="OK", status="completed", model="fixture"
        )
        packet = ChatSend(
            id=uuid4(),
            request=uuid4(),
            question="Recap. " + last,
            parent=source.turn_ref,
            head=source.turn_ref,
        )
        with pytest.raises(ProblemError) as caught:
            prepare(packet, [source], uuid7(), uuid7(), datetime.now(UTC) + timedelta(seconds=50))
        assert caught.value.code == "chat.protected_context"


def test_extract_does_not_remove_sensitivity_inherited_from_original_material() -> None:
    from dante.platform.http.problem import ProblemError

    owner, key = uuid7(), uuid4()
    source = ChatTurnRow(
        turn_ref=uuid7(),
        status="completed",
        model="fixture",
        question="Preferisco il blu.",
        answer="Blu. " * 120 + "Gli ingredienti sono disponibili.",
    )
    child = ChatTurnRow(
        turn_ref=uuid7(),
        status="completed",
        model="fixture",
        parent_ref=source.turn_ref,
        question="Parliamo di blu.",
        answer="Certo.",
    )
    last = ChatTurnRow(
        turn_ref=uuid7(),
        status="completed",
        model="fixture",
        parent_ref=child.turn_ref,
        question="Mostra altre tonalità.",
        answer="Indaco.",
    )
    branch = Branch(
        [last, child, source],
        {last.turn_ref: 0, child.turn_ref: 1, source.turn_ref: 2},
        False,
        False,
        cut=BranchCut(owner, key, uuid7(), last.turn_ref, b"x" * 32),
    )
    q = ChatSend(
        id=key,
        request=uuid4(),
        parent=last.turn_ref,
        head=last.turn_ref,
        question="Riassumi la conversazione sul blu.",
    )
    end = datetime.now(UTC) + timedelta(seconds=45)
    ordinary = prepare(q, branch, owner, uuid7(), end)
    assert isinstance(ordinary, Plan)
    assert source.turn_ref in ordinary.selection.summaries
    assert "ingredienti" not in ordinary.history[0].assistant
    with pytest.raises(ProblemError) as caught:
        prepare(
            q.model_copy(update={"question": q.question + " Mi sento male."}),
            branch,
            owner,
            uuid7(),
            end,
        )
    assert caught.value.code == "chat.protected_context"
