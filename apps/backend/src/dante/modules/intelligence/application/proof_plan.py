"""Owner-bound aggregate queries. No model, catalog discovery or implicit permissions."""

import asyncio
import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from dante.modules.intelligence.contracts import context as c
from dante.modules.intelligence.contracts.references import NativeRefBinding
from dante.modules.intelligence.contracts.semantic_query import (
    SemanticAggregate,
    SemanticQueryGateway,
    SemanticQueryOutcome,
    SemanticQueryRequest,
    SemanticQueryStatus,
)

from .context_composition import evaluate_states
from .evidence import SourceSlice


@dataclass(frozen=True, slots=True)
class Authority:
    """A server-issued simultaneous read cut, including every dependency and withdrawal."""

    account: UUID
    actor: UUID
    session: UUID
    compartment: str
    cut: UUID
    as_of: datetime
    deadline: datetime

    def __post_init__(self) -> None:
        if (
            not all(isinstance(v, UUID) for v in (self.account, self.actor, self.session, self.cut))
            or self.as_of.utcoffset() is None
            or self.deadline.utcoffset() is None
        ):
            raise ValueError("invalid scope")
        object.__setattr__(self, "as_of", self.as_of.astimezone(UTC))
        object.__setattr__(self, "deadline", self.deadline.astimezone(UTC))
        if self.deadline <= self.as_of:
            raise ValueError("invalid scope")


@dataclass(frozen=True, slots=True)
class Quotas:
    sources: int
    calls: int
    bytes: int
    cost: int
    response_reserve: int

    def __post_init__(self) -> None:
        if (
            any(
                type(n) is not int or n < 1
                for n in (self.sources, self.calls, self.bytes, self.cost, self.response_reserve)
            )
            or self.response_reserve >= self.bytes
        ):
            raise ValueError("invalid quotas")


class Form(StrEnum):
    VALUE = "value"
    COUNT = "count"
    EXISTS = "exists"
    UNIVERSAL = "universal"
    MINIMUM = "minimum"
    MAXIMUM = "maximum"
    COMPARISON = "comparison"


@dataclass(frozen=True, slots=True)
class Measure:
    metric: str
    unit: str | None
    allow_count: bool = False
    form: Form = Form.VALUE
    negated: bool = False
    sample_criterion: str | None = None

    def scoped(self, coverage: c.CoverageRequirement) -> bool:
        if self.negated and self.form not in (Form.EXISTS, Form.UNIVERSAL, Form.COMPARISON):
            return False
        if self.form is Form.COUNT and not self.allow_count:
            return False
        if coverage is c.CoverageRequirement.SAMPLE_ACCEPTABLE:
            return isinstance(self.sample_criterion, str) and bool(self.sample_criterion.strip())
        if self.sample_criterion is not None:
            return False
        if coverage is c.CoverageRequirement.BEST_EFFORT:
            return self.form is Form.EXISTS and not self.negated
        return coverage in (
            c.CoverageRequirement.COMPLETE_REQUIRED,
            c.CoverageRequirement.BOUNDED_COMPLETE,
        )

    def accepts(self, value: SemanticAggregate) -> bool:
        if self.metric != value.metric or self.unit != value.unit or value.kind != "aggregate":
            return False
        n = value.value
        if self.form in (Form.EXISTS, Form.UNIVERSAL, Form.COMPARISON):
            return type(n) is bool
        if self.form is Form.COUNT:
            return self.allow_count and type(n) is int and n >= 0
        return type(n) is int or (type(n) is float and math.isfinite(n))


@dataclass(frozen=True, slots=True)
class Source:
    """One mandatory owner. Only the owner may bind equivalent implementations.

    validation identifies the exact predicate, scope, revision and adopted edition.
    The capability enforces its response ceiling before returning a result.
    """

    request: SemanticQueryRequest
    source: UUID
    validation: UUID
    revision: bytes = field(repr=False)
    advertised: c.InformationGuarantee
    measure: Measure
    alternatives: tuple[str, ...]
    max_bytes: int
    max_cost: int

    def admitted(self, context: c.ContextPlan, authority: Authority) -> bool:
        r = self.request
        need, strategy = r.information_need, r.strategy
        routes = (r.capability_contract_id, *self.alternatives)
        strong = {c.InformationGuarantee.EXACT, c.InformationGuarantee.BOUNDED_COMPLETE}
        return (
            isinstance(self.source, UUID)
            and self.source.version == 7
            and isinstance(self.validation, UUID)
            and isinstance(self.revision, bytes)
            and bool(self.revision)
            and isinstance(self.advertised, c.InformationGuarantee)
            and self.advertised in strong
            and type(self.max_bytes) is int
            and self.max_bytes > 0
            and type(self.max_cost) is int
            and self.max_cost > 0
            and isinstance(self.measure, Measure)
            and isinstance(self.measure.form, Form)
            and type(self.measure.negated) is bool
            and type(self.measure.allow_count) is bool
            and bool(self.measure.metric.strip())
            and self.measure.scoped(need.coverage_requirement)
            and isinstance(self.alternatives, tuple)
            and isinstance(need.subject_bindings, tuple)
            and isinstance(need.target_bindings, tuple)
            and isinstance(need.acceptable_source_semantics, tuple)
            and isinstance(strategy.source_classes, tuple)
            and type(need.revision) is int
            and len(set(routes)) == len(routes)
            and all(isinstance(v, str) and v.strip() for v in routes)
            and r.work_id == context.work_id
            and type(r.work_revision) is int
            and r.work_revision == context.work_revision
            and r.purpose == context.purpose
            and need.purpose == strategy.purpose == r.purpose
            and need.reality_scope == context.reality_scope == strategy.reality_scope
            and need.subject_bindings == (str(authority.actor),)
            and need.status is c.InformationNeedStatus.MISSING
            and need.temporal_scope_ref is not None
            and isinstance(need.coverage_requirement, c.CoverageRequirement)
            and strategy.kind is c.ContextStrategyKind.DETERMINISTIC_AGGREGATION
            and isinstance(strategy.required_guarantee, c.InformationGuarantee)
            and strategy.required_guarantee in strong
            and (
                strategy.required_guarantee is not c.InformationGuarantee.EXACT
                or self.advertised is c.InformationGuarantee.EXACT
            )
            and need.interpretation_frame == context.interpretation_frame
            and (
                need.reality_scope.kind is c.RealityScopeKind.CANONICAL_CURRENT
                or (
                    need.reality_scope.kind is c.RealityScopeKind.MATERIAL_HISTORICAL
                    and need.reality_scope.as_of is not None
                    and need.reality_scope.as_of <= authority.as_of
                )
            )
            and strategy.exclusions == context.exclusions
            and not strategy.permitted_transformations
            and len(strategy.source_classes) == 1
            and strategy.source_classes[0] in need.acceptable_source_semantics
        )

    @property
    def limitations(self) -> tuple[str, ...]:
        return (self.measure.sample_criterion,) if self.measure.sample_criterion else ()

    def accepts(self, answer: SemanticQueryOutcome, cut: UUID) -> bool:
        return (
            answer.query_id == self.request.query_id
            and answer.status is SemanticQueryStatus.SUCCEEDED
            and answer.currentness
            is (
                c.SourceCurrentness.HISTORICAL
                if self.request.information_need.reality_scope.kind
                is c.RealityScopeKind.MATERIAL_HISTORICAL
                else c.SourceCurrentness.CURRENT
            )
            and answer.source_standing == "canonical_owner_query"
            and answer.source_bindings == (NativeRefBinding(self.source),)
            and answer.basis_refs == (str(self.validation),)
            and answer.coherence_evidence == (str(cut),)
            and answer.limitations == self.limitations
            and isinstance(answer.achieved_guarantee, c.InformationGuarantee)
            and (
                answer.achieved_guarantee is self.request.strategy.required_guarantee
                or answer.achieved_guarantee is c.InformationGuarantee.EXACT
            )
            and isinstance(answer.payload, SemanticAggregate)
            and self.measure.accepts(answer.payload)
            and (
                self.request.information_need.coverage_requirement
                is not c.CoverageRequirement.BEST_EFFORT
                or answer.payload.value is True
            )
            and (
                type(answer.payload.value) is not int
                or answer.payload.value.bit_length() <= self.max_bytes * 4
            )
            and len(repr(answer.payload).encode("utf-8")) <= self.max_bytes
        )


@dataclass(frozen=True, slots=True)
class EvidencePlan:
    """ALL over the mandatory sources, ANY only within a single owner's validated route."""

    context: c.ContextPlan
    authority: Authority
    sources: tuple[Source, ...]
    quotas: Quotas
    retry_unavailable: bool = False

    def __post_init__(self) -> None:
        ctx, a = self.context, self.authority
        ids = tuple(s.request.information_need.need_id for s in self.sources)
        if (
            ctx.principal_binding != str(a.account)
            or ctx.actor_binding != str(a.actor)
            or ctx.privacy_compartment != a.compartment
            or ctx.represented_party_binding is not None
            or ctx.unresolved_reference_need_ids
            or ctx.exclusions
            or type(self.retry_unavailable) is not bool
            or not isinstance(self.sources, tuple)
            or not self.sources
            or len(self.sources) > min(self.quotas.sources, ctx.resource_constraints.max_fragments)
            or len({s.validation for s in self.sources}) != len(ids)
            or len({s.request.query_id for s in self.sources}) != len(ids)
            or len(set(ids)) != len(ids)
            or ids != ctx.information_need_ids
            or set(ids) != set(ctx.protected_need_ids)
            or any(not s.admitted(ctx, a) for s in self.sources)
        ):
            raise ValueError("invalid source scope")


@dataclass(frozen=True, slots=True)
class Result:
    readiness: c.ContextReadiness
    values: tuple[SemanticAggregate, ...] = field(default=(), repr=False)
    slices: tuple[SourceSlice, ...] = field(default=(), repr=False)


def _clock() -> datetime:
    return datetime.now(UTC)


async def acquire(
    plan: EvidencePlan,
    gateway: SemanticQueryGateway,
    current: Callable[[], EvidencePlan | None],
    *,
    clock: Callable[[], datetime] = _clock,
) -> Result:
    """One attempt per bound capability, plus at most one permitted retry per owner.

    Rebuild the whole authorization after I/O. No need identities, counts,
    metadata or partial values from a failed read cross into a public reply.
    """
    status = c.InformationNeedStatus
    states = dict.fromkeys(plan.context.information_need_ids, status.MISSING)

    def result() -> Result:
        return Result(
            evaluate_states(
                plan.context, tuple(c.NeedReadiness(k, v) for k, v in states.items()), now=clock()
            )
        )

    def live() -> bool:
        try:
            fresh = current()
        except ConnectionError, TimeoutError:
            return False
        return (
            isinstance(fresh, EvidencePlan)
            and plan == fresh
            and plan.authority.as_of <= clock() < plan.authority.deadline
        )

    limits = plan.quotas
    calls, cost = limits.calls, limits.cost
    refinements = plan.context.resource_constraints.max_refinements
    remaining = (
        min(limits.bytes, plan.context.resource_constraints.max_bytes) - limits.response_reserve
    )
    staged: list[SemanticAggregate] = []
    slices: list[SourceSlice] = []
    for s in plan.sources:
        ref = s.request.information_need.need_id
        retry = plan.retry_unavailable
        routes = iter((s.request.capability_contract_id, *s.alternatives))
        route = next(routes)
        while True:
            if not live():
                states[ref] = status.STALE
                return result()
            left = (plan.authority.deadline - clock()).total_seconds()
            if left <= 0 or not calls or remaining < s.max_bytes or cost < s.max_cost:
                return result()
            calls -= 1
            remaining -= s.max_bytes
            cost -= s.max_cost
            request = replace(s.request, capability_contract_id=route)
            try:
                async with asyncio.timeout(left):
                    answer = await gateway.execute(request)
            except TimeoutError, ConnectionError:
                answer = SemanticQueryOutcome(
                    request.query_id, SemanticQueryStatus.SOURCE_UNAVAILABLE
                )
            if (
                not isinstance(answer, SemanticQueryOutcome)
                or answer.query_id != request.query_id
                or not isinstance(answer.status, SemanticQueryStatus)
            ):
                states[ref] = status.STALE
                return result()
            if answer.status is SemanticQueryStatus.UNSUPPORTED:
                alternative = next(routes, None)
                if alternative is not None and refinements:
                    refinements -= 1
                    route = alternative
                    continue
            if answer.status is SemanticQueryStatus.SOURCE_UNAVAILABLE and retry and refinements:
                refinements -= 1
                retry = False
                continue
            if answer.status is SemanticQueryStatus.POLICY_BLOCKED:
                states[ref] = status.POLICY_BLOCKED
                return result()
            if (
                not s.accepts(answer, plan.authority.cut)
                or not isinstance(answer.payload, SemanticAggregate)
                or answer.achieved_guarantee is None
            ):
                states[ref] = status.SOURCE_UNAVAILABLE
                return result()
            part = SourceSlice(
                s.source,
                s.revision,
                s.advertised,
                answer.achieved_guarantee,
                True,
                allow_count=s.measure.allow_count,
            )
            if not part.closed:
                return result()
            # Owner evaluates the positive predicate. Negate only a checked
            # Boolean on its entire requested universe, never an omitted row.
            staged.append(
                replace(answer.payload, value=not answer.payload.value)
                if s.measure.negated
                else answer.payload
            )
            slices.append(
                replace(part, achieved=c.InformationGuarantee.SAMPLED) if s.limitations else part
            )
            states[ref] = status.SATISFIED
            break
    if not live():
        states = dict.fromkeys(states, status.STALE)
        return result()
    outcome = result()
    if outcome.readiness.evaluated_at >= plan.authority.deadline:
        states = dict.fromkeys(states, status.STALE)
        return result()
    if outcome.readiness.state is not c.ContextReadinessState.READY:
        return outcome
    # Exactness inside an explicitly sampled universe never extends to the population.
    limits_used = tuple(label for s in plan.sources for label in s.limitations)
    if limits_used:
        readiness = evaluate_states(
            plan.context,
            outcome.readiness.need_states,
            now=outcome.readiness.evaluated_at,
            limitations=limits_used,
        )
        outcome = Result(readiness)
    return replace(outcome, values=tuple(staged), slices=tuple(slices))
