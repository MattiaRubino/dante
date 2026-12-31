"""One protected interval decision. Only a separate owner grant can release its predicate."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import Enum
from uuid import UUID, uuid7

from pydantic import UUID7, AwareDatetime, Field, PositiveInt, ValidationError

from dante.modules.intelligence.application.connector_boundary import (
    MissingCapabilityError,
    NeedsReconnectError,
    NotPermittedError,
    availability,
)
from dante.modules.intelligence.application.context_composition import evaluate_states
from dante.modules.intelligence.contracts import context as c
from dante.modules.intelligence.contracts.connector import Busy, Grant, Record, Scope, Window
from dante.modules.intelligence.contracts.context import ContextReadinessState
from dante.modules.intelligence.contracts.references import ReferenceBindingRequirement
from dante.modules.watches import authority
from dante.modules.watches.authority import WorkError

from .journal import Hub
from .synchronization import read_busy


class SlotPlan(Record):
    """Owner-issued work, never constructed from a tool or a chat payload.

    Decisive sources have independently binding blocks: no other source
    can cancel those occupations. The grant set is an ALL requirement.
    """

    work: UUID7
    need: UUID7
    revision: PositiveInt
    slot: Window
    owner: tuple[UUID, UUID]
    purpose: UUID
    grants: frozenset[Grant]
    deadline: AwareDatetime
    max_calls: PositiveInt
    max_intervals: PositiveInt
    max_bytes: PositiveInt
    decisive: frozenset[Scope] = frozenset()


class SlotSurface(Enum):
    PROPOSAL = "proposal"
    EXPLANATION = "explanation"
    NOTICE = "notice"


class SlotUse(Record):
    """Server-resolved target visible to this recipient, including its material revision."""

    target: UUID
    version: UUID
    recipient: UUID
    surface: SlotSurface


class SlotDisclosure(Record):
    """Owner approval for one aggregate, never a raw read or a delivery mandate."""

    ref: UUID7 = Field(repr=False)
    decision: SlotPlan = Field(repr=False)
    use: SlotUse = Field(repr=False)
    expires: AwareDatetime = Field(repr=False)
    # From the target owner's decision record, only when this condition was applied.
    applied_free: bool | None = Field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class SlotObservation:
    free: bool | None = None
    observed: datetime | None = None

    @property
    def state(self) -> ContextReadinessState:
        if self.free is None:
            return ContextReadinessState.INSUFFICIENT
        return ContextReadinessState.READY


@dataclass(frozen=True, slots=True, repr=False)
class SlotContext:
    """Single protected need, bound to this owner decision and to no other use."""

    decision: SlotPlan
    plan: c.ContextPlan
    need: c.InformationNeed
    strategy: c.ContextStrategy

    @classmethod
    def prepare(
        cls, decision: SlotPlan, *, plan_id: UUID | None = None, strategy_id: UUID | None = None
    ) -> SlotContext:
        decision = SlotPlan.model_validate(decision)
        scopes = frozenset(grant.scope for grant in decision.grants)
        if (
            not scopes
            or len(scopes) != len(decision.grants)
            or len(scopes) > decision.max_calls
            or not decision.decisive <= scopes
            or any(
                grant.owner != decision.owner
                or grant.purpose != decision.purpose
                or "busy" not in grant.operations
                for grant in decision.grants
            )
        ):
            raise WorkError("stale_plan")
        window = next(iter(scopes)).window
        if (
            decision.slot.start < window.start
            or decision.slot.end > window.end
            or any(scope.window != window for scope in scopes)
        ):
            raise WorkError("stale_plan")
        account, person = decision.owner
        scope = c.RealityScope(c.RealityScopeKind.OPEN_WORLD_ASSERTION)
        purpose = str(decision.purpose)
        # No model or token allocation. The positive schema bound uses the
        # byte limit as a conservative ceiling for this local projection.
        limits = c.ContextResourceConstraints(
            decision.max_intervals, decision.max_bytes, decision.max_bytes, 0
        )
        plan = c.ContextPlan(
            plan_id or uuid7(),
            decision.revision,
            decision.work,
            decision.revision,
            "observe_private_interval",
            purpose,
            str(account),
            scope,
            "self:private",
            limits,
            (decision.need,),
            protected_need_ids=(decision.need,),
            actor_binding=str(person),
        )
        need = c.InformationNeed(
            decision.need,
            decision.revision,
            "bounded_calendar_occupancy",
            c.InformationNeedOrigin.VERIFIER_REQUIRED,
            purpose,
            scope,
            ReferenceBindingRequirement.UNIQUE_IN_SCOPE,
            c.NeedCriticality.REQUIRED,
            c.CoverageRequirement.BOUNDED_COMPLETE,
            ("calendar.busy",),
            "observed_during_read",
            "common_instant_or_independent_block",
            "whole_interval",
            c.InformationNeedStatus.MISSING,
            subject_bindings=(str(person),),
            temporal_scope_ref=str(decision.need),
        )
        strategy = c.ContextStrategy(
            strategy_id or uuid7(),
            need.need_id,
            c.ContextStrategyKind.DIRECT_SOURCE_READ,
            purpose,
            scope,
            c.InformationGuarantee.BOUNDED_COMPLETE,
            need.acceptable_source_semantics,
            ("union_occupations", "project_slot"),
            (),
            0,
        )
        return cls(decision, plan, need, strategy)

    def verify(self, current: SlotPlan | None) -> None:
        if (
            current is None
            or self.strategy.required_guarantee is not c.InformationGuarantee.BOUNDED_COMPLETE
            or self.need.coverage_requirement is not c.CoverageRequirement.BOUNDED_COMPLETE
            or self
            != SlotContext.prepare(
                current, plan_id=self.plan.plan_id, strategy_id=self.strategy.strategy_id
            )
        ):
            raise WorkError("stale_plan")

    def release(
        self, answers: tuple[Busy, ...], start: datetime, at: datetime, current: SlotPlan | None
    ) -> SlotObservation:
        self.verify(current)
        if start.utcoffset() is None or at.utcoffset() is None:
            return SlotObservation()
        start, at = start.astimezone(UTC), at.astimezone(UTC)
        if (
            at < start
            or at >= self.decision.deadline
            or any(at >= grant.expires for grant in self.decision.grants)
        ):
            return SlotObservation()
        conclusion = _conclude(self.decision, start, at, answers)
        status = (
            c.InformationNeedStatus.SATISFIED
            if conclusion.free is not None
            else c.InformationNeedStatus.SOURCE_UNAVAILABLE
        )
        ready = evaluate_states(self.plan, (c.NeedReadiness(self.need.need_id, status),), now=at)
        return conclusion if ready.state is ContextReadinessState.READY else SlotObservation()


async def _cut(
    context: SlotContext, hubs: tuple[Hub, ...], current: Callable[[], SlotPlan | None]
) -> datetime:
    """One local owner lock. No adapter I/O and no exposure across grants."""
    first, *others = hubs
    async with first.transaction("busy") as tx:
        for hub in others:
            await hub.ensure_open(replace(tx, connection=hub.scope.link.connection), "busy")
        # Sample the authority again after all potentially blocking reads.
        at = await authority.now(tx.db)

        def authorized(sample: datetime) -> None:
            context.verify(current())
            if not at <= sample < context.decision.deadline:
                raise WorkError("expired_plan")
            for hub in hubs:
                if hub.policy.current(hub.fence.owner, hub.fence.epoch) != hub.fence:
                    raise WorkError("unproven_history")
                hub.resolve("busy", sample, "observed_busy", "bounded_free_if_complete")

        authorized(at)
        tx.protect(authorized)
        return at


def _conclude(
    plan: SlotPlan, start: datetime, at: datetime, answers: tuple[Busy, ...]
) -> SlotObservation:
    scopes = frozenset(g.scope for g in plan.grants)
    coverage = availability(scopes, next(iter(scopes)).window, answers, start, at)
    if not coverage.missing:
        return SlotObservation(coverage.free(plan.slot), answers[0].observed)
    # A partial response, missing calendar or incoherent cut cannot prove
    # freedom. Only the owner can declare a block independent of the gaps.
    witnesses = [
        a.observed
        for a in answers
        if a.scope in plan.decisive
        and a.complete
        and start <= a.observed <= at
        and any(w.start < plan.slot.end and plan.slot.start < w.end for w in a.intervals)
    ]
    return SlotObservation(False, max(witnesses)) if witnesses else SlotObservation()


async def observe_slot(
    plan: SlotPlan, hubs: tuple[Hub, ...], current: Callable[[], SlotPlan | None]
) -> SlotObservation:
    """Private, one-shot reread. The caller supplies the live owner plan.

    An empty inventory, a refused source and a missing capability have
    the same public limit. No source identity or count leaves this boundary.
    """
    try:
        context = SlotContext.prepare(plan)
        plan = context.decision
        if not hubs or len(hubs) != len(plan.grants):
            return SlotObservation()
        first = hubs[0]
        if frozenset(Grant.model_validate(h.grant) for h in hubs) != plan.grants or any(
            h.factory is not first.factory or h.fence != first.fence or h.scope != h.grant.scope
            for h in hubs
        ):
            return SlotObservation()

        def check(at: datetime) -> None:
            if at >= plan.deadline:
                raise WorkError("expired_plan")
            context.verify(current())

        start = await _cut(context, hubs, current)
        answers = []
        remaining = context.plan.resource_constraints.max_fragments
        octets = context.plan.resource_constraints.max_bytes

        def charge(intervals: int, size: int) -> None:
            nonlocal remaining, octets
            remaining -= intervals
            octets -= size
            if remaining < 0 or octets < 0:
                raise WorkError("coverage_budget")

        async with asyncio.timeout((plan.deadline - start).total_seconds()):
            for hub in hubs:
                try:
                    answer = await read_busy(hub, check=check, charge=charge)
                except TimeoutError, ConnectionError:
                    continue
                answers.append(answer)
            at = await _cut(context, hubs, current)
            return context.release(tuple(answers), start, at, current())
    except (
        TimeoutError,
        ConnectionError,
        WorkError,
        ValidationError,
        MissingCapabilityError,
        NeedsReconnectError,
        NotPermittedError,
    ):
        return SlotObservation()


async def slot_predicate(
    plan: SlotPlan,
    hubs: tuple[Hub, ...],
    use: SlotUse,
    current: Callable[[], SlotDisclosure | None],
) -> bool | None:
    """Resolve the target and aggregate rights together, independently of adapter access.

    The trusted owner returns None unless the target, use and exact question
    (including source combination) are still authorized. The output is scoped
    to this invocation. Never forward the private observation or its timestamp.
    """
    try:
        use = SlotUse.model_validate(use)
        initial = current()
        if initial is None:
            return None
        grant = SlotDisclosure.model_validate(initial)
        if grant.use != use or grant.decision != SlotPlan.model_validate(plan):
            return None
        if use.surface is SlotSurface.EXPLANATION and grant.applied_free is None:
            return None
        # Apply the tighter bound to adapter timeouts as well as final release.
        bounded = grant.decision.model_copy(
            update={"deadline": min(grant.decision.deadline, grant.expires)}
        )

        def live() -> SlotPlan | None:
            value = current()
            if value is None or SlotDisclosure.model_validate(value) != grant:
                return None
            return bounded

        observation = await observe_slot(bounded, hubs, live)
        if observation.free is None or (
            grant.applied_free is not None and grant.applied_free is not observation.free
        ):
            return None
        return observation.free if live() is not None else None
    except (
        ValidationError,
        WorkError,
        NotPermittedError,
        NeedsReconnectError,
        MissingCapabilityError,
    ):
        return None
