"""Read-only simulations for an explicit goal over a closed recording inventory.

Only the trusted host may issue both decisions. No inferred duration, authority
to book, or assertion about why an earlier planner made a particular decision.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from fractions import Fraction
from time import monotonic
from typing import Literal
from uuid import UUID, uuid5

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.criteria import Bounds
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.intelligence.application.turn_graph import (
    Link,
    Relation,
    Revision,
    RevisionState,
    State,
)
from dante.modules.temporal.course_plan import (
    Neighborhood,
    Problem,
    Result,
    repair,
    solve,
    verified_return,
)

from .access import private_read
from .adaptation import Description, RecordingGrant, describe_recordings
from .facts import month_bounds
from .plan_method import MethodEvidence
from .programs import ProgramMatch, ProgramRequest, resolve
from .session_proof import session_total


@dataclass(frozen=True, slots=True, repr=False)
class SimulationGrant:
    decision: UUID
    algorithm: UUID
    recordings: RecordingGrant
    target: Problem
    neighborhood: Neighborhood | None = None
    method_evidence: MethodEvidence | None = None
    selection: ProgramRequest | None = None
    program: UUID | None = None
    # Existing issuers certify a total, never an interpretation of raw text.
    mode: Literal["total", "additional", "unspecified"] = "total"

    def __post_init__(self) -> None:
        cohort = self.recordings.request.cohort
        if (
            not isinstance(self.decision, UUID)
            or not isinstance(self.algorithm, UUID)
            or self.mode not in ("total", "additional", "unspecified")
            or self.decision == self.recordings.decision
            or self.target.owner != cohort.subject
            or self.target.method != cohort.method
            or self.target.zone != cohort.zone
        ):
            raise ValueError("incompatible simulation authority")


@dataclass(frozen=True, slots=True, repr=False)
class Simulation:
    proposal: Result
    algorithm: UUID
    reopened: bool
    kind: Literal["simulation"] = field(default="simulation", init=False)


@dataclass(frozen=True, slots=True, repr=False)
class DoseQuestion:
    """Ask the issuer for total vs additional. Carries no personal measurements."""

    decision: UUID


def _problem(grant: SimulationGrant, view: Description) -> Problem | DoseQuestion | None:
    """Only proven active minutes reduce an exact target. Never round a dose."""
    sample = view.result
    proof = view.request.population
    if (
        proof is None
        or not proof.covers(proof.support)
        or sample.expected is None
        or sample.expected != sample.resolved
        or sample.missing
        or sample.excluded
        or sample.interrupted
        or sample.active.denominator != 1
        or sample.active < 0
    ):
        return None
    if grant.mode == "unspecified" and sample.active:
        return DoseQuestion(grant.decision)
    remaining = Bounds(sample.active, sample.active).remaining(
        Fraction(grant.target.total), additional=grant.mode == "additional"
    )
    if remaining.low == 0:
        return None
    # Bind the derived problem to the authorized goal, calendar, method,
    # inventory, recording revisions and generation, even for an equal dose.
    revision = uuid5(
        grant.decision,
        repr(
            (
                "active-dose/v3",
                grant.mode,
                (
                    grant.program,
                    grant.selection.work,
                    grant.selection.source.source,
                    grant.selection.source.revision,
                    grant.selection.head,
                    grant.selection.revision,
                )
                if grant.selection
                else None,
                grant.algorithm,
                grant.target,
                grant.neighborhood,
                sample.cohort,
                view.basis,
                view.basis.versions,
                tuple(
                    (o.session, o.revision, o.capture.value, o.corrected)
                    for o in view.basis.origins
                ),
                sample.invalidators,
                remaining.low,
                tuple((source.source, source.revision) for source in proof.sources),
            )
        ),
    )
    return replace(grant.target, revision=revision, total=int(remaining.low))


def _solve_remaining(
    problem: Problem, deadline: float, neighborhood: Neighborhood | None
) -> Result:
    # Queueing for a worker consumes the same deadline as owner reads and verification.
    remaining = deadline - monotonic()
    if remaining <= 0:
        return Result("unknown")
    if neighborhood is not None:
        return repair(problem, neighborhood, seconds=remaining).result
    return solve(problem, seconds=remaining)


@dataclass(frozen=True, slots=True, repr=False)
class MonthlyGoal:
    """Trusted, read-only host decision for one corrected personal total."""

    decision: UUID
    algorithm: UUID
    session: UUID
    branch: UUID
    work: UUID
    revision: int
    aggregate: UUID
    proposal: UUID
    month: date
    target: Problem
    method_evidence: MethodEvidence | None = None

    def covers(self, ctx: DanteContext, change: Revision) -> bool:
        graph = change.graph
        turn = graph.intake
        refs = {self.aggregate, self.proposal}
        # Only a declared use of this total can subtract personal time. Invalidation
        # through an exclusion or a group is not evidence for that calculation.
        return (
            change.state is RevisionState.UPDATED
            and isinstance(self.decision, UUID)
            and isinstance(self.algorithm, UUID)
            and self.session == ctx.principal.auth_session_ref
            and turn.owner == ctx.principal.account_ref
            and self.target.owner == ctx.self_person_ref
            and self.target.zone == turn.zone == ctx.effective_zone_id
            and self.branch == turn.branch
            and self.work == turn.request
            and type(self.revision) is int
            and self.revision == turn.revision
            and type(self.month) is date
            and self.month.day == 1
            and 1 < self.month.year < 9999
            and refs <= change.invalidated
            and refs <= {part.ref for part in graph.parts}
            and graph.affected(frozenset({self.aggregate})) == change.invalidated
            and all(
                p.revision == self.revision
                and p.state is State.NEEDS_INPUT
                and p.reason == "basis_changed"
                for p in graph.parts
                if p.ref in refs
            )
            and {
                e
                for e in graph.links
                if e.kind is not Relation.REVISES
                and (
                    e.target in refs
                    or (e.source in refs and e.kind in (Relation.EXCLUDES, Relation.TOGETHER))
                )
            }
            == {Link(self.aggregate, self.proposal, Relation.REQUIRES)}
        )


def _bind_method[G: (MonthlyGoal, SimulationGrant)](grant: G, now: datetime) -> G | None:
    """Compare only the authorized edition, never an unrelated publication."""
    proof = grant.method_evidence
    if proof is None:
        return grant
    target = proof.bind(grant.target, "simulate_only", now)
    return replace(grant, target=target, method_evidence=None) if target is not None else None


async def recompute_month(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    change: Revision,
    month: date,
    aggregate: UUID,
    proposal: UUID,
    authorize: Callable[[AsyncSession], Awaitable[MonthlyGoal | None]],
    *,
    idle: int,
    seconds: float,
) -> Simulation | None:
    """Internal simulation only. The host checks the current branch and goal in each transaction."""
    if (
        change.state is not RevisionState.UPDATED
        or proposal not in change.invalidated
        or aggregate not in change.invalidated
        or type(idle) is not int
        or idle <= 0
    ):
        return None

    async def current(
        db: AsyncSession, original: MonthlyGoal | None, deadline: float
    ) -> tuple[MonthlyGoal, datetime, Problem] | None:
        grant = await authorize(db)
        if (
            not isinstance(grant, MonthlyGoal)
            or monotonic() >= deadline
            or (grant.month, grant.aggregate, grant.proposal) != (month, aggregate, proposal)
            or not grant.covers(ctx, change)
        ):
            return None
        left, right = month_bounds(month, grant.target.zone)
        async with private_read(db, ctx, idle, grant.work, ReadOperation.SESSIONS) as access:
            now = datetime.now(UTC)
            grant = _bind_method(grant, now)
            if grant is None or (original is not None and grant != original) or left >= now:
                return None
            total = await session_total(
                db, ctx, left, min(now, right), work=grant.work, access=access
            )
            if total is None or total.open_count:
                return None
            active, fraction = divmod(total.active, timedelta(minutes=1))
            if fraction or active >= grant.target.total:
                return None
            revision = uuid5(
                grant.decision,
                repr(
                    (
                        "personal-month/v1",
                        grant.work,
                        grant.branch,
                        grant.revision,
                        aggregate,
                        proposal,
                        month,
                        grant.algorithm,
                        grant.target,
                        total,
                    )
                ),
            )
            return (
                grant,
                now,
                replace(grant.target, revision=revision, total=grant.target.total - active),
            )

    result = await _run(factory, current, seconds)
    return result if isinstance(result, Simulation) else None


async def simulate(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    authorize: Callable[[], Awaitable[SimulationGrant | None]],
    *,
    seconds: float,
) -> Simulation | None:
    """A proposal-only caller cannot resolve a question on the user's behalf."""
    decision = await decide_simulation(factory, ctx, authorize, seconds=seconds)
    return decision if isinstance(decision, Simulation) else None


async def decide_simulation(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    authorize: Callable[[], Awaitable[SimulationGrant | None]],
    *,
    seconds: float,
) -> Simulation | DoseQuestion | None:
    """Refresh superseded work only under the same live simulation decision.

    Owner reads end before CP-SAT starts. A changed grant terminates the work.
    No unverified witness is returned, even after an apparent cache hit.
    """

    async def current(
        db: AsyncSession, original: SimulationGrant | None, deadline: float
    ) -> tuple[SimulationGrant, datetime, Problem | DoseQuestion] | None:
        grant = await authorize()
        if (
            not isinstance(grant, SimulationGrant)
            or monotonic() >= deadline
            or grant.target.owner != ctx.self_person_ref
        ):
            return None
        selection = grant.selection
        if selection is not None:
            if grant.program is None or grant.method_evidence is None:
                return None
            match = await resolve(db, ctx, selection, idle=grant.recordings.idle_seconds)
            if match != ProgramMatch(grant.program, grant.target.method):
                return None
        elif grant.program is not None:
            return None
        grant = _bind_method(grant, datetime.now(UTC))
        if grant is None or (original is not None and grant != original):
            return None
        description = await describe_recordings(
            db, ctx, grant.recordings.request, grant=grant.recordings
        )
        problem = _problem(grant, description)
        return (grant, description.result.as_of, problem) if problem is not None else None

    return await _run(factory, current, seconds)


async def _run[G: (MonthlyGoal, SimulationGrant)](
    factory: async_sessionmaker[AsyncSession],
    read: Callable[
        [AsyncSession, G | None, float],
        Awaitable[tuple[G, datetime, Problem | DoseQuestion] | None],
    ],
    seconds: float,
) -> Simulation | DoseQuestion | None:
    if isinstance(seconds, bool) or not 0 < seconds <= 3:
        raise ValueError("invalid simulation budget")
    deadline = monotonic() + seconds
    original = None
    previous_read = None
    pending: Problem | DoseQuestion | None = None
    candidate: Result | None = None
    reopened = False
    while monotonic() < deadline:
        try:
            async with factory.begin() as db:
                snapshot = await read(db, original, deadline)
                if snapshot is None or monotonic() >= deadline:
                    return None
                grant, as_of, current = snapshot
                if previous_read is not None and as_of < previous_read:
                    return None
                original = grant
                previous_read = as_of
                if isinstance(current, DoseQuestion):
                    if pending == current:
                        return current
                    pending = current
                    candidate = None
                    continue
                if current == pending and candidate is not None:
                    restriction = grant.neighborhood if isinstance(grant, SimulationGrant) else None
                    if (
                        not verified_return(current, candidate, restriction)
                        or monotonic() >= deadline
                    ):
                        return None
                    return Simulation(candidate, grant.algorithm, reopened)
        except PermissionError:
            return None
        reopened = pending is not None
        pending = current
        neighborhood = grant.neighborhood if isinstance(grant, SimulationGrant) else None
        candidate = await asyncio.to_thread(_solve_remaining, current, deadline, neighborhood)
        if candidate.witness is None:
            return None
    return None
