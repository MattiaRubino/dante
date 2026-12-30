"""Private request projections. No background collection or inferred adoptions."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.choices import (
    Comparison,
    Episode,
    Frontier,
    Policy,
    rank_tie,
)
from dante.modules.intelligence.application.criteria import Alternative, comparable, order
from dante.modules.intelligence.application.estimates import (
    Acquisition,
    Cohort,
    Estimate,
    Guidance,
    Observation,
    Span,
    State,
    Trace,
    estimate,
    utc,
)
from dante.modules.intelligence.application.evidence import EvidenceBundle
from dante.modules.memory import contributions, declarations, targets
from dante.modules.memory.owner import locked
from dante.modules.memory.rules import Resolution, exclusions, overlaps_exclusion, period_decided
from dante.modules.temporal.availability_guard import Root
from dante.modules.temporal.recording_evidence import RecordingOrigin, Recordings, recordings

from .access import current_access


def declared(rule: Resolution, current: Guidance | None = None) -> Guidance:
    return (current or Guidance()).overlay(Guidance(*rule.values))


@dataclass(frozen=True, slots=True)
class Review:
    """Requested opportunities, one Activity per unit, never title matching.

    A scheduled instant locates an unresolved unit. A recorded attempt moves
    the contribution to its actual start. It never uses the planned duration.
    """

    cohort: Cohort
    opportunities: tuple[tuple[UUID, datetime], ...]
    expires: datetime
    population: EvidenceBundle | None = None

    def __post_init__(self) -> None:
        # A civil hour can occur twice. Equality of grants must compare instants.
        object.__setattr__(self, "expires", utc(self.expires))
        object.__setattr__(
            self, "opportunities", tuple((ref, utc(at)) for ref, at in self.opportunities)
        )


@dataclass(frozen=True, slots=True)
class Interruption:
    """Final owner assessment of one opportunity, not a pause or a short recording."""

    ref: UUID
    recording: str = field(repr=False)
    root: UUID
    revision: UUID
    received: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "received", utc(self.received))


@dataclass(frozen=True, slots=True, repr=False)
class Outcomes:
    """Owner-authorized snapshot for this exact private recording review only."""

    account: UUID
    subject: UUID
    session: UUID
    generation: int
    decision: UUID
    request: Review
    policy: UUID
    revision: UUID
    starts: datetime
    expires: datetime
    items: tuple[Interruption, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "starts", utc(self.starts))
        object.__setattr__(self, "expires", utc(self.expires))


@dataclass(frozen=True, slots=True)
class RecordingGrant:
    """Current trusted host decision for one private estimate, never a client input.

    The caller must supply the live decision again at delivery. No inference
    from a preference, an unset pause, a previous result or a comparison grant.
    """

    decision: UUID
    account: UUID
    session: UUID
    generation: int
    idle_seconds: int
    request: Review = field(repr=False)
    outcomes: Outcomes | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class Basis:
    decision: UUID
    session: UUID
    account: UUID
    generation: int
    root: Root
    versions: tuple[tuple[UUID, str], ...] = field(repr=False)
    origins: tuple[RecordingOrigin, ...] = field(repr=False)
    outcomes: Outcomes | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class Description:
    request: Review = field(repr=False)
    basis: Basis = field(repr=False)
    result: Estimate = field(repr=False)


def _read(
    source: Recordings,
    lineage: dict[UUID, Trace],
    evidence: tuple[contributions.Duration, ...],
    request: Review,
    ref: UUID,
    expected: datetime,
    now: datetime,
    scope: contributions.Scope,
) -> Observation:
    rows = [
        item.origin.attempt for item in evidence if isinstance(item.origin, contributions.Session)
    ]
    main = [r for r in rows if r.schedule is None]
    state = State.NOT_PERFORMED if ref in source.skipped else State.UNVERIFIED
    origin = "declaration" if ref in source.skipped else "expected"
    active: tuple[Span, ...] = ()
    occupied: tuple[Span, ...] = ()
    event = expected
    if rows:
        event = min(r.start for r in rows)
        origin = "temporal"
        if any(r.end is None for r in rows):
            state = State.OPEN
        elif main:
            # Named parts alone never attest completion of the main opportunity.
            state = State.COMPLETE
            active = contributions.practice(scope, evidence)
            occupied = tuple(Span(r.start, r.end) for r in rows if r.end is not None)
    return Observation(
        ref,
        1,
        request.cohort,
        event,
        now,
        state,
        origin,
        tuple(r.revision for r in rows),
        active,
        occupied,
        tuple(lineage[r.session] for r in rows),
    )


async def _check_access(
    db: AsyncSession, ctx: DanteContext, grant: RecordingGrant, *, publishing: bool
) -> datetime:
    access = await current_access(db, ctx.principal, grant.idle_seconds, publishing=publishing)
    now: datetime | None = await db.scalar(select(func.clock_timestamp()))
    if (
        not access
        or not access.sources
        or access.person != ctx.self_person_ref
        or now is None
        or now >= access.valid_until
        or now >= grant.request.expires
    ):
        raise PermissionError("recording basis unavailable")
    return now


def _admit_outcomes(grant: RecordingGrant, now: datetime) -> None:
    data = grant.outcomes
    if data is None:
        return
    if (
        data.subject != grant.request.cohort.subject
        or data.session != grant.session
        or data.account != grant.account
        or type(data.generation) is not int
        or data.generation != grant.generation
        or (data.request.population is not None and not data.request.population.valid)
        or data.decision != grant.decision
        or data.request != grant.request
        or not isinstance(data.policy, UUID)
        or not isinstance(data.revision, UUID)
        or not data.starts <= now < data.expires
        or not isinstance(data.items, tuple)
        or len(data.items) > len(grant.request.opportunities)
    ):
        raise PermissionError("outcome basis unavailable")


def _combine(rows: tuple[Observation, ...], basis: Basis, now: datetime) -> tuple[Observation, ...]:
    data = basis.outcomes
    if data is None:
        return rows
    # Native timing is authoritative even when the outcome changes. Never
    # count a second opportunity for the originating assessment or a replica.
    versions = dict(basis.versions)
    items = {item.ref: item for item in data.items}
    if (
        len(items) != len(data.items)
        or not items.keys() <= versions.keys()
        or len({i.root for i in data.items}) != len(items)
        or len({i.revision for i in data.items}) != len(items)
    ):
        raise PermissionError("outcome basis unavailable")
    result = []
    for row in rows:
        item = items.get(row.ref)
        if item is None:
            result.append(row)
            continue
        if (
            item.recording != versions[row.ref]
            or not isinstance(item.root, UUID)
            or not isinstance(item.revision, UUID)
            or item.received > now
            or row.state not in (State.COMPLETE, State.UNVERIFIED)
            or row.event > item.received
            or any(s.end > item.received for s in row.occupied)
            or (row.basis and row.state == State.UNVERIFIED)
        ):
            raise PermissionError("outcome basis unavailable")
        result.append(
            replace(
                row,
                state=State.INTERRUPTED,
                origin="attested",
                basis=(*row.basis, item.root, item.revision, data.revision, data.policy),
            )
        )
    return tuple(result)


async def describe_recordings(
    db: AsyncSession, ctx: DanteContext, request: Review, *, grant: RecordingGrant | None = None
) -> Description:
    if (
        not isinstance(grant, RecordingGrant)
        or grant.account != ctx.principal.account_ref
        or grant.session != ctx.principal.auth_session_ref
        or type(grant.idle_seconds) is not int
        or grant.idle_seconds <= 0
        # Compare only typed immutable inventories. In particular 1 == True
        # must not preserve a count right across reauthorization.
        or (request.population is not None and not request.population.valid)
        or (
            grant.request is not request
            and grant.request.population is not None
            and not grant.request.population.valid
        )
        or grant.request != request
        or type(grant.generation) is not int
        or not isinstance(grant.decision, UUID)
        or ctx.self_person_ref != request.cohort.subject
        or request.cohort.zone != ctx.effective_zone_id
    ):
        raise PermissionError("recording basis unavailable")
    owner = await locked(db, ctx)
    refs = frozenset(r for r, _ in request.opportunities)
    if (
        owner.memory_paused
        or grant.generation != owner.memory_generation
        or not refs
        or len(refs) != len(request.opportunities)
    ):
        raise PermissionError("recording basis unavailable")
    _admit_outcomes(grant, await _check_access(db, ctx, grant, publishing=False))
    source = await recordings(db, ctx, refs, include_origins=True)
    now = await _check_access(db, ctx, grant, publishing=True)
    _admit_outcomes(grant, now)
    basis = Basis(
        grant.decision,
        grant.session,
        owner.account_ref,
        owner.memory_generation,
        source.root,
        source.versions,
        source.origins,
        grant.outcomes,
    )
    scope = contributions.Scope(
        owner.account_ref, ctx.self_person_ref, owner.memory_generation, grant.decision
    )
    groups = contributions.session_groups(scope, source)
    if groups.keys() != refs:
        raise PermissionError("recording basis unavailable")
    lineage = {
        o.session: Trace(
            o.session, o.revision, o.session, Acquisition(o.capture.value), o.corrected
        )
        for o in source.origins
    }
    if (
        len(lineage) != len(source.origins)
        or len(lineage) != sum(len(items) for items in groups.values())
        or any(
            row.session not in lineage or lineage[row.session].version != row.revision
            for attempts in source.attempts.values()
            for row in attempts
        )
    ):
        raise PermissionError("recording lineage unavailable")
    rows = tuple(
        _read(source, lineage, groups[ref], request, ref, at, now, scope)
        for ref, at in request.opportunities
    )
    rows = _combine(rows, basis, now)
    # A proof including another window, a retired member or a unit that has
    # moved cannot close the denominator of this projection.
    live = frozenset(
        r.ref
        for r in rows
        if request.cohort.window.start <= utc(r.event) < request.cohort.window.end
        and utc(r.event) <= now
    )
    proof = request.population
    if proof and proof.support != live:
        proof = None
    return Description(request, basis, estimate(request.cohort, now, rows, population=proof))


async def recheck(
    db: AsyncSession, ctx: DanteContext, prior: Description, current: RecordingGrant | None
) -> Estimate | None:
    """Reject changed authority before consulting any inputs of the prior extraction."""
    if (
        not isinstance(current, RecordingGrant)
        or current.decision != prior.basis.decision
        or current.session != prior.basis.session
        or current.account != prior.basis.account
        or current.generation != prior.basis.generation
        or current.outcomes != prior.basis.outcomes
    ):
        return None
    try:
        updated = await describe_recordings(db, ctx, prior.request, grant=current)
    except PermissionError:
        return None
    if updated.basis != prior.basis:
        return None
    return updated.result


async def current_frontier(
    db: AsyncSession,
    ctx: DanteContext,
    controls: Frontier | None,
    *,
    slots: tuple[Span, ...] = (),
) -> Frontier | None:
    """Intersect the separate family grant with current personal memory controls.

    Acquire before reading any episodes and again for delivery. A resume,
    edit or erasure cannot validate a result computed on an earlier generation.
    """
    if (
        controls is None
        or not controls.authorized
        or controls.comparison.subject != ctx.self_person_ref
    ):
        return None
    owner = await locked(db, ctx)
    if owner.memory_paused or (
        controls.memory_generation is not None
        and controls.memory_generation != owner.memory_generation
    ):
        return None
    group = await declarations.load(db, owner)
    if not group.allows_period_inference:
        return None
    # A configured activity's explicit period always has precedence over
    # a cached tie-break, independently of its language or model revision.
    now = await db.scalar(select(func.clock_timestamp()))
    if now is None:
        return None
    if controls.comparison.activity is not None:
        rows = await targets.comparison_periods(db, owner, controls.comparison.activity, now)
        if rows is None:
            return None
        # A declaration or mask applies at the proposed start, not at
        # ranking time. A hard exclusion applies to the whole placement.
        if slots and any(s.start < now or s.start >= s.end for s in slots):
            return None
        if rows:
            if period_decided(rows, (s.start for s in slots) if slots else (now,), now):
                return None
            # Explicit bans take effect immediately, independently of
            # optional weekly or scheduled soft preferences.
            bans = frozenset(exclusions(rows, now, now))
            # A grant-only read has no placement to veto. Delivery of an
            # activity requires the complete placement tuple in _admitted.
            if bans and any(
                overlaps_exclusion(s.start, s.end, bans, ctx.effective_zone_id) for s in slots
            ):
                return None
    since = max(controls.since, group.periods_since) if group.periods_since else controls.since
    return replace(controls, memory_generation=owner.memory_generation, since=since)


@dataclass(frozen=True, slots=True, repr=False)
class GroupGrant:
    """Live grant for one planner-certified group. No production policy by default."""

    decision: UUID
    account: UUID
    session: UUID
    idle_seconds: int
    options: tuple[Alternative, ...]
    policy: Policy
    controls: Frontier
    limit: int
    # Same order as the certified alternatives. Generic comparisons
    # have no temporal target and cannot import placements.
    placements: tuple[Span, ...] = field(default=(), repr=False)
    zone: str | None = None


def _admitted(
    grant: GroupGrant, ctx: DanteContext, options: tuple[Alternative, ...], comparison: Comparison
) -> bool:
    return not (
        grant.options != options
        or not isinstance(grant.placements, tuple)
        or (
            (
                grant.zone != ctx.effective_zone_id
                or len(grant.placements) != len(options)
                or any(not isinstance(s, Span) or s.start >= s.end for s in grant.placements)
            )
            if comparison.activity is not None
            else (bool(grant.placements) or grant.zone is not None)
        )
        or grant.account != ctx.principal.account_ref
        or grant.session != ctx.principal.auth_session_ref
        or not isinstance(grant.decision, UUID)
        or type(grant.idle_seconds) is not int
        or grant.idle_seconds <= 0
        or type(grant.limit) is not int
        or grant.limit <= 0
        or grant.policy.qualified is not True
        or grant.policy.comparison != comparison
        or grant.controls.comparison != comparison
        or not grant.controls.authorized
        or grant.controls.policy != grant.policy.revision
    )


async def deliver_group(
    db: AsyncSession,
    ctx: DanteContext,
    options: tuple[Alternative, ...],
    comparison: Comparison,
    authorize: Callable[[], Awaitable[GroupGrant | None]],
    history: Callable[[GroupGrant], Awaitable[tuple[Episode, ...]]],
) -> tuple[UUID, ...]:
    """Private tie-break only. Neither K36 observations nor agenda data are a grant.

    The host supplies its current authorization and a complete bounded read
    of the exact population revision. Reacquire before exposing the order.
    """
    neutral = tuple(x.ref for x in order(options).verified)
    if (
        not comparable(options)
        or comparison.subject != ctx.self_person_ref
        or any(
            not x.signature
            or x.signature.method != comparison.method
            or x.feature not in comparison.features
            for x in options
        )
    ):
        return neutral
    grant = await authorize()
    if grant is None or not _admitted(grant, ctx, options, comparison):
        return neutral
    access = await current_access(db, ctx.principal, grant.idle_seconds, publishing=False)
    now = await db.scalar(select(func.clock_timestamp()))
    if (
        not access
        or not access.sources
        or access.person != comparison.subject
        or now is None
        or now >= access.valid_until
        or not grant.policy.valid.start <= now < grant.policy.valid.end
        or utc(grant.controls.since) > now
    ):
        return neutral
    before = await current_frontier(db, ctx, grant.controls, slots=grant.placements)
    if not before or utc(before.since) > now:
        return neutral
    rows = await history(grant)
    if len(rows) > grant.limit or any(r.comparison != comparison for r in rows):
        return neutral
    ranked = rank_tie(options, comparison, now, grant.policy, before, lambda: rows)
    if not ranked.support:
        return neutral
    latest = await authorize()
    if latest is None or not _admitted(latest, ctx, options, comparison) or latest != grant:
        return neutral
    current = await current_frontier(db, ctx, grant.controls, slots=grant.placements)
    access = await current_access(db, ctx.principal, grant.idle_seconds, publishing=True)
    end = await db.scalar(select(func.clock_timestamp()))
    if (
        not access
        or not access.sources
        or access.person != comparison.subject
        or end is None
        or end >= access.valid_until
    ):
        return neutral
    return ranked.deliver(current, end)
