"""Private request projections. No background collection or inferred adoptions."""

from dataclasses import dataclass, field, replace
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.choices import Frontier
from dante.modules.intelligence.application.estimates import (
    Cohort,
    Estimate,
    Guidance,
    Observation,
    Span,
    State,
    estimate,
    utc,
)
from dante.modules.intelligence.application.evidence import EvidenceBundle
from dante.modules.memory import contributions, declarations, targets
from dante.modules.memory.owner import locked
from dante.modules.memory.rules import Resolution, resolve
from dante.modules.temporal.availability_guard import Root
from dante.modules.temporal.recording_evidence import Recordings, recordings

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


@dataclass(frozen=True, slots=True)
class Basis:
    decision: UUID
    session: UUID
    account: UUID
    generation: int
    root: Root
    versions: tuple[tuple[UUID, str], ...] = field(repr=False)


@dataclass(frozen=True, slots=True)
class Description:
    request: Review = field(repr=False)
    basis: Basis = field(repr=False)
    result: Estimate = field(repr=False)


def _read(
    source: Recordings,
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


async def describe_recordings(
    db: AsyncSession, ctx: DanteContext, request: Review, *, grant: RecordingGrant | None = None
) -> Description:
    if (
        not isinstance(grant, RecordingGrant)
        or grant.account != ctx.principal.account_ref
        or grant.session != ctx.principal.auth_session_ref
        or type(grant.idle_seconds) is not int
        or grant.idle_seconds <= 0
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
    await _check_access(db, ctx, grant, publishing=False)
    source = await recordings(db, ctx, refs)
    now = await _check_access(db, ctx, grant, publishing=True)
    basis = Basis(
        grant.decision,
        grant.session,
        owner.account_ref,
        owner.memory_generation,
        source.root,
        source.versions,
    )
    scope = contributions.Scope(
        owner.account_ref, ctx.self_person_ref, owner.memory_generation, grant.decision
    )
    groups = contributions.session_groups(scope, source)
    if groups.keys() != refs:
        raise PermissionError("recording basis unavailable")
    rows = tuple(
        _read(source, groups[ref], request, ref, at, now, scope)
        for ref, at in request.opportunities
    )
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
    db: AsyncSession, ctx: DanteContext, controls: Frontier | None
) -> Frontier | None:
    """Intersect the separate family grant with current personal memory controls.

    Acquire before reading any episodes and again for delivery. A resume,
    edit or erasure cannot validate a result computed on an earlier generation.
    """
    if (
        controls is None
        or not controls.permitted
        or controls.comparison.subject != ctx.self_person_ref
    ):
        return None
    owner = await locked(db, ctx)
    if owner.memory_paused:
        return None
    group = await declarations.load(db, owner)
    if group.periods_blocked or group.periods_rejected:
        return None
    # A configured activity's explicit period always has precedence over
    # a cached tie-break, independently of its language or model revision.
    now = await db.scalar(select(func.clock_timestamp()))
    if now is None:
        return None
    if controls.comparison.activity is not None:
        rows = await targets.activity_periods(db, owner, {controls.comparison.activity}, now)
        if resolve(rows, now, now).period is not None:
            return None
    since = max(controls.since, group.periods_since) if group.periods_since else controls.since
    return replace(controls, memory_generation=owner.memory_generation, since=since)
