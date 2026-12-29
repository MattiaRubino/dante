"""Unit acceptance for deterministic Semantic Query contracts and fake gateway."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.proof_plan import (
    Authority,
    EvidencePlan,
    Form,
    Measure,
    Quotas,
    Source,
    acquire,
)
from dante.modules.intelligence.contracts import context as c
from dante.modules.intelligence.contracts.context import (
    ContextStrategy,
    ContextStrategyKind,
    CoverageRequirement,
    InformationGuarantee,
    InformationNeed,
    InformationNeedOrigin,
    InformationNeedStatus,
    NeedCriticality,
    RealityScope,
    RealityScopeKind,
    SourceCurrentness,
)
from dante.modules.intelligence.contracts.references import (
    NativeRefBinding,
    ReferenceBindingRequirement,
)
from dante.modules.intelligence.contracts.semantic_query import (
    SemanticAggregate,
    SemanticQueryOutcome,
    SemanticQueryRequest,
    SemanticQueryStatus,
)
from tests.unit.modules.intelligence.fakes import ScriptedSemanticQueryGateway


def _need() -> InformationNeed:
    return InformationNeed(
        need_id=uuid7(),
        revision=1,
        requirement="total running distance in the bounded period",
        origin=InformationNeedOrigin.USER_EXPLICIT,
        purpose="ask_dante",
        reality_scope=RealityScope(kind=RealityScopeKind.CANONICAL_CURRENT),
        reference_requirement=ReferenceBindingRequirement.UNIQUE_IN_SCOPE,
        criticality=NeedCriticality.REQUIRED,
        coverage_requirement=CoverageRequirement.BOUNDED_COMPLETE,
        acceptable_source_semantics=("actual.realization",),
        freshness_requirement="current_at_query",
        coherence_requirement="single_statement",
        fidelity_requirement="exact_numeric",
        status=InformationNeedStatus.MISSING,
    )


def _strategy(need: InformationNeed) -> ContextStrategy:
    return ContextStrategy(
        strategy_id=uuid7(),
        need_id=need.need_id,
        kind=ContextStrategyKind.DETERMINISTIC_AGGREGATION,
        purpose=need.purpose,
        reality_scope=need.reality_scope,
        required_guarantee=InformationGuarantee.BOUNDED_COMPLETE,
        source_classes=("actual.realization",),
        permitted_transformations=(),
        exclusions=(),
        max_refinements=0,
    )


def test_semantic_query_request_binds_need_and_strategy() -> None:
    need = _need()
    wrong_strategy = _strategy(_need())
    with pytest.raises(ValueError, match="must target"):
        SemanticQueryRequest(
            query_id=uuid7(),
            work_id=uuid7(),
            work_revision=1,
            information_need=need,
            strategy=wrong_strategy,
            capability_contract_id="activity.query.distance:v1",
            purpose="ask_dante",
        )


@pytest.mark.asyncio
async def test_scripted_gateway_returns_typed_structured_outcome() -> None:
    need = _need()
    strategy = _strategy(need)
    query_id = uuid7()
    source = NativeRefBinding(native_ref=uuid7())
    outcome = SemanticQueryOutcome(
        query_id=query_id,
        status=SemanticQueryStatus.SUCCEEDED,
        payload=SemanticAggregate(metric="distance", value=42.0, unit="km"),
        achieved_guarantee=InformationGuarantee.BOUNDED_COMPLETE,
        source_bindings=(source,),
        currentness=SourceCurrentness.CURRENT,
        basis_refs=("query:actual-distance:v1",),
        coherence_evidence=("single_statement",),
        source_standing="canonical_owner_query",
    )
    gateway = ScriptedSemanticQueryGateway({query_id: outcome})
    request = SemanticQueryRequest(
        query_id=query_id,
        work_id=uuid7(),
        work_revision=1,
        information_need=need,
        strategy=strategy,
        capability_contract_id="activity.query.distance:v1",
        purpose="ask_dante",
    )

    result = await gateway.execute(request)

    assert result == outcome
    assert gateway.requests == [request]


@pytest.mark.asyncio
async def test_unscripted_gateway_is_not_integration_ready_not_db_bypass() -> None:
    need = _need()
    request = SemanticQueryRequest(
        query_id=uuid7(),
        work_id=uuid7(),
        work_revision=1,
        information_need=need,
        strategy=_strategy(need),
        capability_contract_id="missing.capability.query:v1",
        purpose="ask_dante",
    )
    gateway = ScriptedSemanticQueryGateway({})

    result = await gateway.execute(request)

    assert result.status is SemanticQueryStatus.NOT_INTEGRATION_READY
    assert result.payload is None


def test_non_success_semantic_outcome_cannot_carry_payload() -> None:
    with pytest.raises(ValueError, match="must not carry payload"):
        SemanticQueryOutcome(
            query_id=uuid7(),
            status=SemanticQueryStatus.UNSUPPORTED,
            payload=SemanticAggregate(metric="distance", value=42.0, unit="km"),
        )


NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _plan(count: int = 1, metric: str = "distance") -> EvidencePlan:
    actor, account = uuid7(), uuid7()
    needs = tuple(
        replace(_need(), subject_bindings=(str(actor),), temporal_scope_ref=str(uuid7()))
        for _ in range(count)
    )
    ids = tuple(n.need_id for n in needs)
    context = c.ContextPlan(
        uuid7(),
        1,
        uuid7(),
        1,
        "compare",
        needs[0].purpose,
        str(account),
        needs[0].reality_scope,
        "private",
        c.ContextResourceConstraints(20, 4096, 4096, 2),
        ids,
        protected_need_ids=ids,
        actor_binding=str(actor),
    )
    authority = Authority(
        account, actor, uuid7(), "private", uuid7(), NOW, NOW + timedelta(minutes=1)
    )
    sources = tuple(
        Source(
            SemanticQueryRequest(
                uuid7(), context.work_id, 1, n, _strategy(n), "aggregate", n.purpose
            ),
            uuid7(),
            uuid7(),
            b"current",
            InformationGuarantee.EXACT,
            Measure(
                metric,
                "km" if metric == "distance" else None,
                allow_count=metric != "distance",
                form=Form.COUNT if metric != "distance" else Form.VALUE,
            ),
            ("equivalent",),
            256,
            3,
        )
        for n in needs
    )
    return EvidencePlan(
        context, authority, sources, Quotas(4, 4, 2048, 12, 512), retry_unavailable=True
    )


def _outcome(plan: EvidencePlan, position: int = 0) -> SemanticQueryOutcome:
    s = plan.sources[position]
    return SemanticQueryOutcome(
        s.request.query_id,
        SemanticQueryStatus.SUCCEEDED,
        payload=SemanticAggregate(s.measure.metric, 0, s.measure.unit),
        achieved_guarantee=InformationGuarantee.BOUNDED_COMPLETE,
        source_bindings=(NativeRefBinding(s.source),),
        currentness=SourceCurrentness.CURRENT,
        basis_refs=(str(s.validation),),
        coherence_evidence=(str(plan.authority.cut),),
        source_standing="canonical_owner_query",
    )


class Reader:
    def __init__(self, *answers: SemanticQueryOutcome) -> None:
        self.available = iter(answers)
        self.calls: list[SemanticQueryRequest] = []

    async def execute(self, request: SemanticQueryRequest) -> SemanticQueryOutcome:
        self.calls.append(request)
        return next(self.available)


@pytest.mark.asyncio
@pytest.mark.parametrize("status", list(SemanticQueryStatus))
async def test_only_unsupported_uses_equivalent_authorized_capability(
    status: SemanticQueryStatus,
) -> None:
    plan = _plan()
    done = _outcome(plan)
    gateway = Reader(
        done
        if status is SemanticQueryStatus.SUCCEEDED
        else SemanticQueryOutcome(done.query_id, status),
        done,
    )
    result = await acquire(plan, gateway, lambda: plan, clock=lambda: NOW)
    expected = ["aggregate"]
    if status is SemanticQueryStatus.UNSUPPORTED:
        expected.append("equivalent")
    if status is SemanticQueryStatus.SOURCE_UNAVAILABLE:
        expected.append("aggregate")
    assert [r.capability_contract_id for r in gateway.calls] == expected
    for request in gateway.calls:
        assert replace(request, capability_contract_id="aggregate") == plan.sources[0].request
    if status in {SemanticQueryStatus.POLICY_BLOCKED, SemanticQueryStatus.NOT_INTEGRATION_READY}:
        assert not result.values
        assert not result.slices
        assert result.readiness.state is not c.ContextReadinessState.READY
    else:
        assert result.values == (done.payload,)
        assert result.readiness.state is c.ContextReadinessState.READY
        assert result.slices[0].advertised is InformationGuarantee.EXACT
        assert result.slices[0].achieved is InformationGuarantee.BOUNDED_COMPLETE


@pytest.mark.asyncio
async def test_joint_read_rechecks_scope_and_source_coverage_before_delivery() -> None:
    plan = _plan(2)
    a, b = _outcome(plan), _outcome(plan, 1)
    ready = await acquire(plan, Reader(a, b), lambda: plan, clock=lambda: NOW)
    assert ready.values == (a.payload, b.payload)
    assert tuple(s.source for s in ready.slices) == tuple(s.source for s in plan.sources)
    for wrong in (
        replace(b, source_bindings=a.source_bindings),
        replace(b, basis_refs=a.basis_refs),
        replace(b, coherence_evidence=("other",)),
        replace(b, currentness=SourceCurrentness.STALE),
        replace(b, achieved_guarantee=InformationGuarantee.BEST_EFFORT),
        replace(b, query_id=a.query_id),
        replace(b, limitations=("partial",)),
        replace(b, payload=SemanticAggregate("distance", 3, "mi")),
        replace(b, payload=SemanticAggregate("distance", True, "km")),
        replace(b, payload=SemanticAggregate("distance", float("inf"), "km")),
        replace(b, payload=SemanticAggregate("count", 42)),
    ):
        result = await acquire(plan, Reader(a, wrong), lambda: plan, clock=lambda: NOW)
        assert not result.values
        assert not result.slices
    first, second = plan.sources
    for change in (
        None,
        replace(plan, sources=(replace(first, revision=b"withdrawn"), second)),
        replace(plan, authority=replace(plan.authority, session=uuid7())),
        replace(plan, authority=replace(plan.authority, cut=uuid7())),
    ):
        gateway = Reader(a, b)

        def edited(
            after: EvidencePlan | None = change, reader: Reader = gateway
        ) -> EvidencePlan | None:
            return after if len(reader.calls) == 2 else plan

        result = await acquire(
            plan,
            gateway,
            edited,
            clock=lambda: NOW,
        )
        assert len(gateway.calls) == 2
        assert not result.values
        assert result.readiness.state is c.ContextReadinessState.STALE


@pytest.mark.asyncio
async def test_plan_refuses_incomplete_scope_unapproved_counts_and_spent_allowances() -> None:
    plan = _plan(metric="count")
    entry = plan.sources[0]
    done = _outcome(plan)
    assert (await acquire(plan, Reader(done), lambda: plan, clock=lambda: NOW)).values == (
        done.payload,
    )
    for altered in (
        replace(entry, measure=replace(entry.measure, allow_count=False)),
        replace(entry, request=replace(entry.request, work_id=uuid7())),
        replace(
            entry,
            request=replace(
                entry.request,
                information_need=replace(
                    entry.request.information_need, subject_bindings=(str(uuid7()),)
                ),
            ),
        ),
        replace(
            entry,
            request=replace(
                entry.request, strategy=replace(entry.request.strategy, source_classes=("other",))
            ),
        ),
        replace(entry, alternatives=("aggregate",)),
    ):
        with pytest.raises(ValueError, match="scope"):
            replace(plan, sources=(altered,))
    with pytest.raises(ValueError, match="scope"):
        replace(plan, sources=())
    for q in (
        replace(plan.quotas, calls=1),
        replace(plan.quotas, cost=5),
        replace(plan.quotas, bytes=1000),
    ):
        limited = replace(plan, quotas=q)
        gateway = Reader(SemanticQueryOutcome(done.query_id, SemanticQueryStatus.UNSUPPORTED), done)

        def active(p: EvidencePlan = limited) -> EvidencePlan:
            return p

        result = await acquire(limited, gateway, active, clock=lambda: NOW)
        assert len(gateway.calls) == 1
        assert not result.values
    blocked = Reader()
    assert not (
        await acquire(plan, blocked, lambda: plan, clock=lambda: plan.authority.deadline)
    ).values
    assert not blocked.calls
    for invalid in (-1, True, 0.5):
        result = await acquire(
            plan,
            Reader(replace(done, payload=SemanticAggregate("count", invalid))),
            lambda: plan,
            clock=lambda: NOW,
        )
        assert not result.values


@pytest.mark.asyncio
@pytest.mark.parametrize("form", list(Form))
@pytest.mark.parametrize("negate", [False, True])
async def test_claim_polarity_is_applied_only_after_owner_closure(form: Form, negate: bool) -> None:
    plan = _plan()
    entry = plan.sources[0]
    boolean = form in {Form.EXISTS, Form.UNIVERSAL, Form.COMPARISON}
    measure = Measure("criterion", None, allow_count=True, form=form, negated=negate)
    source = replace(entry, measure=measure)
    if negate and not boolean:
        with pytest.raises(ValueError, match="scope"):
            replace(plan, sources=(source,))
        return
    selected = replace(plan, sources=(source,))
    value = False if boolean else 15
    done = replace(_outcome(selected), payload=SemanticAggregate(measure.metric, value))
    result = await acquire(selected, Reader(done), lambda: selected, clock=lambda: NOW)
    assert result.values[0].value == (not value if negate else value)
    for guarantee in (
        InformationGuarantee.SAMPLED,
        InformationGuarantee.APPROXIMATE,
        InformationGuarantee.BEST_EFFORT,
    ):
        partial = await acquire(
            selected,
            Reader(replace(done, achieved_guarantee=guarantee)),
            lambda: selected,
            clock=lambda: NOW,
        )
        assert not partial.values


@pytest.mark.asyncio
async def test_sample_witness_and_historical_proofs_never_upgrade_their_scope() -> None:
    base = _plan()
    entry = base.sources[0]
    request = entry.request

    def restrict(coverage: CoverageRequirement, measure: Measure) -> EvidencePlan:
        info = replace(request.information_need, coverage_requirement=coverage)
        source = replace(entry, request=replace(request, information_need=info), measure=measure)
        return replace(base, sources=(source,))

    sample = restrict(
        CoverageRequirement.SAMPLE_ACCEPTABLE,
        replace(entry.measure, sample_criterion="owner_sample"),
    )
    done = _outcome(sample)
    assert not (await acquire(sample, Reader(done), lambda: sample, clock=lambda: NOW)).values
    reports = await acquire(
        sample,
        Reader(replace(done, limitations=("owner_sample",))),
        lambda: sample,
        clock=lambda: NOW,
    )
    assert reports.values == (done.payload,)
    assert reports.readiness.state is c.ContextReadinessState.PARTIAL_WITH_DECLARED_LIMITATION
    assert reports.readiness.limitations == ("owner_sample",)
    assert not reports.slices[0].closed
    with pytest.raises(ValueError, match="scope"):
        restrict(CoverageRequirement.SAMPLE_ACCEPTABLE, entry.measure)
    witness = Measure("predicate", None, form=Form.EXISTS)
    with pytest.raises(ValueError, match="scope"):
        restrict(CoverageRequirement.BEST_EFFORT, replace(witness, negated=True))
    search = restrict(CoverageRequirement.BEST_EFFORT, witness)
    for positive in (False, True):
        answer = replace(_outcome(search), payload=SemanticAggregate("predicate", positive))
        example = await acquire(search, Reader(answer), lambda: search, clock=lambda: NOW)
        assert bool(example.values) is positive

    scope = RealityScope(RealityScopeKind.MATERIAL_HISTORICAL, as_of=NOW - timedelta(days=1))
    past = replace(
        base,
        context=replace(base.context, reality_scope=scope),
        sources=(
            replace(
                entry,
                request=replace(
                    request,
                    information_need=replace(request.information_need, reality_scope=scope),
                    strategy=replace(request.strategy, reality_scope=scope),
                ),
            ),
        ),
    )
    reply = _outcome(past)
    assert not (await acquire(past, Reader(reply), lambda: past, clock=lambda: NOW)).values
    historical = replace(reply, currentness=SourceCurrentness.HISTORICAL)
    assert (await acquire(past, Reader(historical), lambda: past, clock=lambda: NOW)).values == (
        reply.payload,
    )
