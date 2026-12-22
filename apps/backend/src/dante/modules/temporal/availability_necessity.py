"""Exact interval predicate for an explicitly finite set of authorized moves.

Only answers whether X must move *within this problem*. Not a command, a
claim that a destination is unique, or a proof for a sampled time grid.
"""

from dataclasses import dataclass
from enum import StrEnum
from itertools import product
from uuid import UUID

from .availability import AvailabilityEvidence, Question, Window, first_window


@dataclass(frozen=True, slots=True)
class Freedom:
    schedule: UUID
    destinations: tuple[Window, ...]


@dataclass(frozen=True, slots=True)
class Problem:
    calendar: AvailabilityEvidence
    job: Question
    target: UUID
    movable: tuple[Freedom, ...]
    # The native owner must attest the full finite domain. If other
    # freedoms, rules or sequence-dependent transfers exist, do not infer
    # infeasibility from this interval model.
    exact_domain: bool
    method_revision: UUID


class Necessity(StrEnum):
    FIXED_FEASIBLE = "fixed_feasible"
    MUST_MOVE = "must_move"
    NO_SOLUTION = "no_solution"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Finding:
    problem: Problem
    status: Necessity
    changes: tuple[tuple[UUID, Window], ...] = ()
    slot: Window | None = None


def compare(problem: Problem, *, limit: int) -> Finding:
    """Run outside the transaction. Revalidate the basis and method on return."""
    unknown = Finding(problem, Necessity.UNKNOWN)
    proof = problem.calendar
    basis = proof.basis
    if not proof.complete or not basis or not problem.exact_domain or limit < 1:
        return unknown
    span = basis.request.span
    job = problem.job
    if (
        job.zone != basis.request.zone
        or job.span.start - job.after < span.start
        or job.span.end + job.before > span.end
    ):
        return unknown
    original = {o.schedule: o.interval for o in basis.occupied}
    ids = tuple(f.schedule for f in problem.movable)
    if (
        len(original) != len(basis.occupied)
        or len(set(ids)) != len(ids)
        or problem.target not in ids
        or not set(ids) <= original.keys()
    ):
        return unknown
    options = []
    for f in problem.movable:
        old = original[f.schedule]
        for new in f.destinations:
            if (
                new.end - new.start != old.end - old.start
                or new.start < span.start
                or new.end > span.end
            ):
                return unknown
        options.append((old, *f.destinations))
    witness = None
    for index, combo in enumerate(product(*options)):
        if index >= limit:
            return unknown
        changes = {k: v for k, v in zip(ids, combo, strict=True) if original[k] != v}
        current = original | changes
        if any(
            moved.start < other.end and other.start < moved.end
            for key, moved in changes.items()
            for ref, other in current.items()
            if key != ref
        ):
            continue
        slot = first_window(job, tuple(current.values()))
        if slot is None:
            continue
        if problem.target not in changes:
            return Finding(problem, Necessity.FIXED_FEASIBLE, tuple(changes.items()), slot)
        if witness is None:
            witness = Finding(problem, Necessity.MUST_MOVE, tuple(changes.items()), slot)
    return witness or Finding(problem, Necessity.NO_SOLUTION)
