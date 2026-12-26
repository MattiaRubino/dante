"""Read-only simulations for an explicit goal over a closed recording inventory.

Only the trusted host may issue both decisions. No inferred duration, authority
to book, or assertion about why an earlier planner made a particular decision.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from fractions import Fraction
from time import monotonic
from typing import Literal
from uuid import UUID, uuid5

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.criteria import Bounds
from dante.modules.temporal.course_plan import Neighborhood, Problem, Result, repair, solve, verify

from .adaptation import Description, RecordingGrant, describe_recordings


@dataclass(frozen=True, slots=True, repr=False)
class SimulationGrant:
    decision: UUID
    algorithm: UUID
    recordings: RecordingGrant
    target: Problem
    neighborhood: Neighborhood | None = None

    def __post_init__(self) -> None:
        cohort = self.recordings.request.cohort
        if (
            not isinstance(self.decision, UUID)
            or not isinstance(self.algorithm, UUID)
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


def _problem(grant: SimulationGrant, view: Description) -> Problem | None:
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
        or sample.active >= grant.target.total
    ):
        return None
    remaining = Bounds(sample.active, sample.active).remaining(
        Fraction(grant.target.total), additional=False
    )
    # Bind the derived problem to the authorized goal, calendar, method,
    # inventory, recording revisions and generation, even for an equal dose.
    revision = uuid5(
        grant.decision,
        repr(
            (
                "active-residual/v1",
                grant.algorithm,
                grant.target,
                grant.neighborhood,
                sample.cohort,
                view.basis,
                view.basis.versions,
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


async def simulate(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    authorize: Callable[[], Awaitable[SimulationGrant | None]],
    *,
    seconds: float,
) -> Simulation | None:
    """Refresh superseded work only under the same live simulation decision.

    Owner reads end before CP-SAT starts. A changed grant terminates the work.
    No unverified witness is returned, even after an apparent cache hit.
    """
    if isinstance(seconds, bool) or not 0 < seconds <= 3:
        raise ValueError("invalid simulation budget")
    deadline = monotonic() + seconds
    original = None
    previous_read = None
    pending: Problem | None = None
    candidate: Result | None = None
    reopened = False
    while monotonic() < deadline:
        grant = await authorize()
        if not isinstance(grant, SimulationGrant) or (original is not None and grant != original):
            return None
        original = grant
        if monotonic() >= deadline:
            return None
        try:
            async with factory.begin() as db:
                description = await describe_recordings(
                    db, ctx, grant.recordings.request, grant=grant.recordings
                )
                if previous_read is not None and description.result.as_of < previous_read:
                    return None
                previous_read = description.result.as_of
                current = _problem(grant, description)
                if current is None or monotonic() >= deadline:
                    return None
                if current == pending and candidate is not None:
                    witness = candidate.witness
                    if witness is None or verify(current, witness.sittings) != witness:
                        return None
                    return Simulation(candidate, grant.algorithm, reopened)
        except PermissionError:
            return None
        reopened = pending is not None
        pending = current
        candidate = await asyncio.to_thread(_solve_remaining, current, deadline, grant.neighborhood)
        if candidate.witness is None:
            return None
    return None
