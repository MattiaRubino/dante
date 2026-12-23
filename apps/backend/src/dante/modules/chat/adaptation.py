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
from dante.modules.memory import declarations
from dante.modules.memory.owner import locked, selected_rules
from dante.modules.memory.rules import Resolution, resolve
from dante.modules.temporal.availability_guard import Root
from dante.modules.temporal.recording_evidence import Recordings, recordings


def declared(rule: Resolution, current: Guidance | None = None) -> Guidance:
    return (current or Guidance()).overlay(Guidance(*rule.values))


@dataclass(frozen=True, slots=True)
class Review:
    """Owner-approved opportunities, one Activity per unit, never title matching.

    A scheduled instant locates an unresolved unit. A recorded attempt moves
    the contribution to its actual start. It never uses the planned duration.
    """

    cohort: Cohort
    opportunities: tuple[tuple[UUID, datetime], ...]
    expires: datetime
    population: EvidenceBundle | None = None


@dataclass(frozen=True, slots=True)
class Basis:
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
    source: Recordings, request: Review, ref: UUID, expected: datetime, now: datetime
) -> Observation:
    rows = source.attempts[ref]
    if ref in source.skipped and rows:
        raise ValueError("inconsistent attempt")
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
            active = tuple(Span(a, b) for r in rows for a, b in r.active)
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


async def describe_recordings(db: AsyncSession, ctx: DanteContext, request: Review) -> Description:
    owner = await locked(db, ctx)
    refs = frozenset(r for r, _ in request.opportunities)
    if (
        owner.memory_paused
        or ctx.self_person_ref != request.cohort.subject
        or request.cohort.zone != ctx.effective_zone_id
        or len(refs) != len(request.opportunities)
    ):
        raise PermissionError("recording basis unavailable")
    source = await recordings(db, ctx, refs)
    now = await db.scalar(select(func.clock_timestamp()))
    if now is None or now >= utc(request.expires):
        raise PermissionError("recording basis unavailable")
    basis = Basis(owner.account_ref, owner.memory_generation, source.root, source.versions)
    rows = tuple(_read(source, request, ref, at, now) for ref, at in request.opportunities)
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
    db: AsyncSession, ctx: DanteContext, prior: Description, current: Review | None
) -> Estimate | None:
    """Reacquire current permission and population in the delivery transaction."""
    if (
        current is None
        or current != prior.request
        or ctx.principal.account_ref != prior.basis.account
    ):
        return None
    # Reacquire before consulting any inputs of the previous extraction.
    # A pause followed by resume must not trigger even a speculative reread.
    owner = await locked(db, ctx)
    if owner.memory_paused or owner.memory_generation != prior.basis.generation:
        return None
    try:
        updated = await describe_recordings(db, ctx, current)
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
        rows = await selected_rules(db, owner, [controls.comparison.activity], now)
        if resolve(rows, now, now).period is not None:
            return None
    since = max(controls.since, group.periods_since) if group.periods_since else controls.since
    return replace(controls, memory_generation=owner.memory_generation, since=since)
