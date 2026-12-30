"""C06-08. Request-local reconciliation and composition. No acquisition or admission ports."""

import json
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from ..contracts.context import (
    BasisManifest,
    ConsumerContext,
    ContextManifest,
    ContextPlan,
    ContextResourceConstraints,
    CoverageRequirement,
    ExposureState,
    InformationNeed,
    InformationNeedOrigin,
    InformationNeedStatus,
    NeedCriticality,
    RealityScope,
    RealityScopeKind,
)
from ..contracts.egress import EgressAttempt
from ..contracts.references import NativeRefBinding, ReferenceBindingRequirement
from .interpretation import View, prepare_view
from .interpretation_profiles import Profile
from .turn_graph import State
from .turn_policy import Decision, ResolvedIntent, minute_ceiling

type Result = Literal["WINDOW", "NO_WINDOW", "UNKNOWN", "DENIED"]
type Admission = Literal[
    "NOT_REQUESTED", "CONDITION_FALSE", "UNRESOLVED", "REFUSED", "ACCEPTED", "OUTCOME_UNKNOWN"
]
type Status = Literal["ACTIVE", "STOPPED", "EXPIRED", "FAILED", "REVOKED", "PUBLISHED"]
type Span = tuple[datetime, datetime]


@dataclass(frozen=True, slots=True)
class Context:
    plan: ContextPlan
    needs: tuple[InformationNeed, ...]
    decision: Decision = field(repr=False)
    consumer: str = field(default="local_chat_projection", init=False)


def plan_context(
    d: Decision, work: UUID, limits: ContextResourceConstraints, *, live: bool = False
) -> Context:
    """One protected need per requested part, including unresolved conditions."""
    graph = d.graph
    turn = graph.intake
    if tuple(p.goal for p in graph.parts) not in (("availability",), ("availability", "watch")):
        raise ValueError("outside_profile")
    frame = (
        RealityScope(RealityScopeKind.CANONICAL_CURRENT)
        if live
        else RealityScope(RealityScopeKind.SCENARIO, scenario_ref=str(work))
    )
    needs = tuple(
        InformationNeed(
            uuid7(),
            p.revision,
            p.goal,
            InformationNeedOrigin.USER_EXPLICIT,
            "answer_in_current_branch",
            frame,
            ReferenceBindingRequirement.EXACT_CANONICAL,
            NeedCriticality.REQUIRED,
            CoverageRequirement.COMPLETE_REQUIRED,
            ("own_calendar_snapshot",)
            if p.goal == "availability"
            else ("admission_receipt", "owner_state"),
            "recheck_at_publication",
            "same_revision_and_owner",
            "exact",
            InformationNeedStatus.POLICY_BLOCKED
            if p.state is State.BLOCKED
            else InformationNeedStatus.AMBIGUOUS_INTERPRETATION
            if p.state is State.NEEDS_INPUT
            else InformationNeedStatus.MISSING,
            subject_bindings=(str(turn.owner),),
            temporal_scope_ref=str(p.ref),
        )
        for p in graph.parts
    )
    ids = tuple(n.need_id for n in needs)
    plan = ContextPlan(
        uuid7(),
        1,
        work,
        turn.revision,
        "availability",
        "answer_in_current_branch",
        str(turn.owner),
        frame,
        str(turn.branch),
        limits,
        ids,
        protected_need_ids=ids,
        actor_binding=str(turn.owner),
    )
    return Context(plan, needs, d)


@dataclass(frozen=True, slots=True)
class InterpreterProjection:
    """One exact interpretation request. Only wire may cross the boundary."""

    context: ConsumerContext
    view: View = field(repr=False)
    plan: ContextPlan = field(repr=False)
    segments: tuple[tuple[str, UUID], ...]

    def receipt(self, ctx: Context, attempt: EgressAttempt) -> ContextManifest:
        c = self.context
        p = ctx.plan
        intake = ctx.decision.graph.intake
        if (
            self.plan != p
            or c.purpose != "interpret_availability"
            or c.instruction_profile_ref != self.view.binding.composition
            or c.limitations != ("provider_internal_use_unobserved",)
            or self.view
            != prepare_view(
                intake,
                Profile.AVAILABILITY,
                self.view.binding.attempt,
                self.view.limits,
                allowed=True,
            )
            or (p.work_id, p.work_revision, p.plan_id, p.revision, p.privacy_compartment)
            != (c.work_id, c.work_revision, c.plan_id, c.plan_revision, c.privacy_compartment)
            or c.privacy_compartment != str(intake.branch)
            or p.principal_binding != str(intake.owner)
            or (attempt.work_id, attempt.work_revision, attempt.consumer_context_id)
            != (c.work_id, c.work_revision, c.context_id)
            or attempt.egress_attempt_id != self.view.binding.attempt
            or attempt.recipient_binding != c.consumer_id
            or attempt.purpose != c.purpose
            or attempt.projection_ref != self.view.binding.composition
            or attempt.created_at < intake.accepted
            or tuple(s.ref for s in intake.segments) != tuple(label for label, _ in self.segments)
            or c.fragment_ids != tuple(ref for _, ref in self.segments)
        ):
            raise ValueError("unbound_exposure")
        sent = attempt.exposure_state is not ExposureState.NOT_SENT
        return ContextManifest(
            uuid7(),
            c.context_id,
            p.work_id,
            p.work_revision,
            p.plan_id,
            p.revision,
            p.information_need_ids,
            c.fragment_ids if sent else (),
            (NativeRefBinding(c.work_id),) if sent else (),
            p.reality_scope,
            attempt.exposure_state,
            c.consumer_id,
            attempt.completed_at or attempt.created_at,
            representation_transform_refs=(
                f"egress:{attempt.egress_attempt_id}",
                self.view.binding.composition,
            )
            if sent
            else (),
            instruction_profile_ref=c.instruction_profile_ref,
            limitations=c.limitations,
        )


def interpreter_projection(ctx: Context, view: View, recipient: str) -> InterpreterProjection:
    """Bind the existing offline profile. No calendar data, history or tool results."""
    p = ctx.plan
    budget = p.resource_constraints
    intake = ctx.decision.graph.intake
    if (
        p.reality_scope.kind is not RealityScopeKind.SCENARIO
        or (p.principal_binding, p.privacy_compartment, p.work_revision)
        != (str(intake.owner), str(intake.branch), intake.revision)
        or view.binding.attempt.version != 7
        or view
        != prepare_view(
            intake, Profile.AVAILABILITY, view.binding.attempt, view.limits, allowed=True
        )
        or not intake.segments
        or len(intake.segments) > budget.max_fragments
        or len(view.wire) > min(budget.max_bytes, budget.max_estimated_tokens)
    ):
        raise ValueError("unbound_projection")
    consumer = ConsumerContext(
        uuid7(),
        p.work_id,
        p.work_revision,
        p.plan_id,
        p.revision,
        recipient,
        "interpret_availability",
        p.privacy_compartment,
        tuple(uuid7() for _ in intake.segments),
        instruction_profile_ref=view.binding.composition,
        limitations=("provider_internal_use_unobserved",),
    )
    segments = tuple(
        (s.ref, ref) for s, ref in zip(intake.segments, consumer.fragment_ids, strict=True)
    )
    return InterpreterProjection(consumer, view, p, segments)


@dataclass(frozen=True, slots=True)
class Call:
    work: UUID
    revision: int
    part: UUID
    need: UUID
    operation: UUID
    attempt: UUID
    basis: UUID
    query: ResolvedIntent
    source: str = field(default="own_calendar_snapshot", init=False)


def register_read(ctx: Context, operation: UUID, attempt: UUID, basis: UUID) -> Call:
    d = ctx.decision
    query = d.graph.parts[0]
    if not d.intent or (query.ref,) not in d.graph.ordered():
        raise ValueError("read_unavailable")
    return Call(
        ctx.plan.work_id,
        ctx.plan.work_revision,
        query.ref,
        ctx.needs[0].need_id,
        operation,
        attempt,
        basis,
        replace(d.intent, conditional_request=None),
    )


@dataclass(frozen=True, slots=True)
class Observation:
    call: Call
    result_ref: UUID
    observed: datetime
    expires: datetime
    complete: bool
    free: tuple[Span, ...] = field(repr=False)
    calendar_basis: BasisManifest | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class Match:
    call: Call
    proof: Observation | None
    status: InformationNeedStatus


def _same_call(expected: Call | None, actual: Call) -> bool:
    """Dataclass equality ignores folds and accepts True or 1.0 for revision 1."""
    if expected is None or expected != actual:
        return False
    for call in (expected, actual):
        if (
            type(call.revision) is not int
            or call.revision < 1
            or type(call.query.duration_minutes) is not int
            or call.query.duration_minutes <= 0
            or type(call.query.future_slot) is not bool
            or call.query.conditional_request is not None
        ):
            return False
    return (
        expected.query.window_start.fold == actual.query.window_start.fold
        and expected.query.window_end.fold == actual.query.window_end.fold
    )


def _same_snapshot(left: Observation, right: Observation) -> bool:
    # Dataclass equality alone equates True and 1, and ignores fold for
    # datetimes using the same zone. Those can change the published outcome.
    if left is right:
        return True
    if left != right or left.complete is not right.complete:
        return False
    if (
        left.calendar_basis is not None
        and right.calendar_basis is not None
        and left.calendar_basis.basis_valid_at.fold != right.calendar_basis.basis_valid_at.fold
    ):
        return False
    if left.observed.fold != right.observed.fold or left.expires.fold != right.expires.fold:
        return False
    return all(
        a.fold == x.fold and b.fold == y.fold
        for (a, b), (x, y) in zip(left.free, right.free, strict=True)
    )


def reconcile(calls: tuple[Call, ...], replies: tuple[Observation, ...]) -> tuple[Match, ...]:
    """One outstanding attempt per logical operation. Only exact repeats coalesce."""
    by_id = {c.attempt: c for c in calls}
    if len(by_id) != len(calls) or len({c.operation for c in calls}) != len(calls):
        raise ValueError("duplicate_call")
    found: dict[UUID, Observation] = {}
    results: dict[UUID, UUID] = {}
    conflicts: set[UUID] = set()
    for r in replies:
        key = r.call.attempt
        if not _same_call(by_id.get(key), r.call):
            continue
        # Index both identities even after a conflict. A later reply may
        # reuse this result for another attempt, in either arrival order.
        owner = results.setdefault(r.result_ref, key)
        previous = found.setdefault(key, r)
        if owner != key:
            conflicts.update((key, owner))
        elif not _same_snapshot(previous, r):
            conflicts.add(key)
    return tuple(
        Match(c, None, InformationNeedStatus.CONFLICTED)
        if c.attempt in conflicts
        else Match(
            c,
            found.get(c.attempt),
            InformationNeedStatus.SATISFIED
            if c.attempt in found
            else InformationNeedStatus.MISSING,
        )
        for c in calls
    )


@dataclass(frozen=True, slots=True)
class Reading:
    result: Result
    as_of: datetime
    status: InformationNeedStatus
    span: Span | None = None
    evidence: UUID | None = None


@dataclass(frozen=True, slots=True)
class Access:
    work: UUID
    revision: int
    owner: UUID
    branch: UUID
    basis: UUID
    visible: bool
    calendar: bool
    panel: bool


def _reading(ctx: Context, current: Access, matched: Match | None, now: datetime) -> Reading | None:
    d = ctx.decision
    if d.alert_unavailable:
        # The prerequisite failed before any calendar authorization was requested.
        return None
    if current.calendar is not True or d.graph.parts[0].state is State.BLOCKED:
        return Reading("DENIED", now, InformationNeedStatus.POLICY_BLOCKED)
    if not matched or not d.intent:
        return None
    call = matched.call
    if not _same_call(register_read(ctx, call.operation, call.attempt, current.basis), call):
        return Reading("UNKNOWN", now, InformationNeedStatus.STALE)
    r = matched.proof
    if not r or matched.status is not InformationNeedStatus.SATISFIED:
        return Reading("UNKNOWN", now, matched.status)
    if (
        not _same_call(call, r.call)
        or r.observed.utcoffset() is None
        or r.expires.utcoffset() is None
        or not (
            d.graph.intake.accepted.astimezone(UTC)
            <= r.observed.astimezone(UTC)
            <= now
            < r.expires.astimezone(UTC)
        )
    ):
        return Reading("UNKNOWN", now, InformationNeedStatus.STALE)
    unknown = Reading("UNKNOWN", now, InformationNeedStatus.PARTIAL)
    if r.complete is not True or len(r.free) > ctx.plan.resource_constraints.max_fragments:
        return unknown
    if ctx.plan.reality_scope.kind is RealityScopeKind.CANONICAL_CURRENT:
        basis = r.calendar_basis
        if (
            basis is None
            or basis.basis_id != call.basis
            or type(basis.work_revision) is not int
            or (basis.work_id, basis.work_revision) != (call.work, call.revision)
            or basis.reality_scope != ctx.plan.reality_scope
            or basis.basis_valid_at.utcoffset() is None
            or basis.basis_valid_at.astimezone(UTC) != r.observed.astimezone(UTC)
            or not basis.source_bindings
            or str(call.attempt) not in basis.dependency_refs
            or str(r.result_ref) not in basis.dependency_refs
        ):
            return unknown
    # Local projection only. Never drop a fragment to meet the limit.
    limits = ctx.plan.resource_constraints
    size = len(
        json.dumps(
            [[a.isoformat(), b.isoformat()] for a, b in r.free], separators=(",", ":")
        ).encode()
    )
    if size > min(limits.max_bytes, limits.max_estimated_tokens):
        return unknown
    q = call.query
    # Owner contract: sorted, disjoint, clipped intervals. Check the entire
    # snapshot before making any claim, including a positive witness.
    start = q.window_start.astimezone(UTC)
    end = q.window_end.astimezone(UTC)
    previous = start
    floor = max(start, now.astimezone(UTC)) if q.future_slot else start
    if floor >= end:
        return unknown
    left = floor
    unrepresentable = False
    duration = timedelta(minutes=q.duration_minutes)
    zone = ZoneInfo(q.zone)
    witness = None
    for a, b in r.free:
        if a.utcoffset() is None or b.utcoffset() is None:
            return unknown
        x, y = a.astimezone(UTC), b.astimezone(UTC)
        if not previous <= x < y <= end:
            return unknown
        if x != previous:
            left = max(floor, x)
        if witness is None and y - left >= duration:
            candidate = minute_ceiling(left) if q.future_slot else left
            if candidate + duration <= y:
                witness = (candidate.astimezone(zone), (candidate + duration).astimezone(zone))
            else:
                unrepresentable = True
        previous = y
    # A minute-only response must neither round into busy time nor deny
    # an exact fit that would require displaying seconds.
    if unrepresentable and witness is None:
        return unknown
    return Reading(
        "WINDOW" if witness else "NO_WINDOW",
        r.observed,
        InformationNeedStatus.SATISFIED,
        witness,
        r.result_ref,
    )


@dataclass(frozen=True, slots=True)
class WatchState:
    ref: UUID
    revision: int
    status: Status
    deadline: datetime
    cadence_minutes: int
    as_of: datetime
    expires: datetime
    surface: str
    max_publications: int


@dataclass(frozen=True, slots=True)
class Receipt:
    work: UUID
    revision: int
    part: UUID
    owner: UUID
    received: datetime
    outcome: Literal["ACCEPTED", "REFUSED", "OUTCOME_UNKNOWN"]
    ref: UUID | None = None
    current: WatchState | None = None


@dataclass(frozen=True, slots=True)
class Outcome:
    reading: Reading | None
    admission: Admission
    reason: str
    current: WatchState | None = None


def compose(
    ctx: Context,
    current: Access,
    now: datetime,
    matched: Match | None = None,
    receipt: Receipt | None = None,
) -> Outcome | None:
    """Revalidate at publication. Absence of a receipt never establishes acceptance."""
    d = ctx.decision
    turn = d.graph.intake
    if current.visible is not True or type(current.revision) is not int or now.utcoffset() is None:
        return None
    # A local clock can repeat. Compare all publication boundaries by instant.
    now = now.astimezone(UTC)
    accepted = turn.accepted.astimezone(UTC)
    if now < accepted or (current.work, current.revision, current.owner, current.branch) != (
        ctx.plan.work_id,
        turn.revision,
        turn.owner,
        turn.branch,
    ):
        return None
    read = _reading(ctx, current, matched, now)
    w = d.part("watch")
    if w is None:
        return Outcome(read, "NOT_REQUESTED", "absent")
    if current.panel is not True:
        return Outcome(read, "UNRESOLVED", "withheld")
    if receipt is not None:
        if (
            type(receipt.revision) is not int
            or (receipt.work, receipt.revision, receipt.part, receipt.owner)
            != (
                current.work,
                current.revision,
                w.ref,
                turn.owner,
            )
            or (
                receipt.received.utcoffset() is None
                or not accepted <= receipt.received.astimezone(UTC) <= now
            )
        ):
            return Outcome(read, "OUTCOME_UNKNOWN", "reconcile")
        if receipt.outcome == "REFUSED" and receipt.current is None and receipt.ref is None:
            return Outcome(read, "REFUSED", "refused")
        if receipt.outcome != "ACCEPTED" or receipt.ref is None:
            return Outcome(read, "OUTCOME_UNKNOWN", "reconcile")
        state = receipt.current
        monitor = d.intent.conditional_request if d.intent else None
        if (
            not state
            or state.ref != receipt.ref
            or type(state.revision) is not int
            or state.revision < 1
            or state.as_of.utcoffset() is None
            or state.expires.utcoffset() is None
            or not receipt.received.astimezone(UTC)
            <= state.as_of.astimezone(UTC)
            <= now
            < state.expires.astimezone(UTC)
            or state.status
            not in {"ACTIVE", "STOPPED", "FAILED", "REVOKED", "EXPIRED", "PUBLISHED"}
            or state.deadline.utcoffset() is None
            or not monitor
            or monitor.publish_before.utcoffset() is None
            or state.deadline.astimezone(UTC) != monitor.publish_before.astimezone(UTC)
            or type(state.cadence_minutes) is not int
            or state.cadence_minutes != d.cadence_minutes
            or state.surface != monitor.surface
            or type(state.max_publications) is not int
            or state.max_publications != monitor.max_publications
            or (state.status == "ACTIVE" and now >= state.deadline.astimezone(UTC))
            or (
                state.status == "EXPIRED"
                and state.as_of.astimezone(UTC) < state.deadline.astimezone(UTC)
            )
        ):
            return Outcome(read, "ACCEPTED", "history_only")
        return Outcome(read, "ACCEPTED", "verified", state)
    if w.state is State.SUPERSEDED:
        return Outcome(read, "NOT_REQUESTED", "withdrawn")
    # A decisive prohibition stands independently of whether a slot is free.
    # Capacity, an unavailable profile and elapsed checks matter only if monitoring is needed.
    if w.state is State.BLOCKED and w.reason == "access":
        return Outcome(read, "REFUSED", "access")
    if read and read.result == "WINDOW" and d.condition_known:
        return Outcome(read, "CONDITION_FALSE", "window")
    if read and read.result == "UNKNOWN":
        return Outcome(read, "UNRESOLVED", "incomplete")
    if w.state is State.BLOCKED or (read and read.result == "DENIED"):
        return Outcome(read, "REFUSED", "access")
    if not d.condition_known and w.reason != "observation":
        return Outcome(read, "UNRESOLVED", "condition")
    if not read:
        return Outcome(read, "UNRESOLVED", "incomplete")
    return Outcome(read, "UNRESOLVED", w.reason)
