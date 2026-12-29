"""Bounded comparison of repair strategies on an identical weekly problem.

An original placement is a baseline, not a protection. Real protections are
in Week and never released. Frozen indices only restrict the current pass.
No run authorizes a write or establishes necessity by majority vote.
"""

from dataclasses import dataclass
from time import monotonic
from typing import Literal

from . import week_solver as ws


@dataclass(frozen=True, slots=True)
class Trial:
    status: Literal["optimal", "feasible", "unknown", "impossible", "invalid"]
    option: ws.Option | None
    explored: tuple[frozenset[int], ...]
    first_verified_seconds: float | None = None
    proven: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Comparison:
    problem: ws.Week
    complete: bool
    seconds: float
    local: Trial
    progressive: Trial
    direct: Trial


def _cost(w: ws.Week, candidate: ws.Option) -> tuple[int, ...]:
    empty = sum(
        free == day.window[1] - day.window[0]
        for day, free in zip(w.days, candidate.free, strict=True)
    )
    return (
        *(-n for n in candidate.covered),
        candidate.moves,
        candidate.shift,
        candidate.missed,
        max(candidate.loads),
        -empty,
        sum(t for t in candidate.starts if t is not None),
    )


def _trial(
    w: ws.Week,
    passes: tuple[frozenset[int], ...],
    complete: bool,
    seconds: float,
    *,
    begin: float | None = None,
) -> Trial:
    if begin is None:
        begin = monotonic()
    deadline = begin + seconds
    checked = []
    best = None
    first = None
    for frozen in passes:
        if monotonic() >= deadline:
            break
        checked.append(frozen)
        result = ws.search(w, deadline, False, frozen=frozen)
        if result.status == "timeout":
            break
        if result.status == "impossible":
            if frozen:
                continue
            if best is not None:
                return Trial("invalid", None, tuple(checked))
            return Trial("impossible" if complete else "unknown", None, tuple(checked))
        if result.status != "optimal" or len(result.options) != 1:
            return Trial("invalid", None, tuple(checked))
        candidate = result.options[0]  # independently reconstructed in search
        if any(candidate.starts[i] != w.jobs[i].original for i in frozen):
            return Trial("invalid", None, tuple(checked))
        verified = monotonic()
        if verified >= deadline:
            break
        if first is None:
            first = verified - begin
        # The previous witness still fits this (strictly larger) space.
        if best is not None and _cost(w, candidate) > _cost(w, best):
            return Trial("invalid", None, tuple(checked))
        best = candidate
        if not frozen and complete:
            levels = (
                *(f"rank:{rank}" for rank in ws.ranks(w)),
                "moves",
                "shift",
                "missed",
                "peak",
                "empty",
                "starts",
            )
            return Trial("optimal", best, tuple(checked), first, levels)
    return Trial("feasible" if best else "unknown", best, tuple(checked), first)


def compare_repairs(
    w: ws.Week, neighborhoods: tuple[frozenset[int], ...], *, complete: bool, seconds: float
) -> Comparison:
    """Narrowest region alone, progressive release, then a separate joint run.

    Input validation is shared. Each independent trial has exactly one deadline
    for compilation, all objective levels and verification across its passes.
    """
    ws.validate(w)
    if (
        type(complete) is not bool
        or isinstance(seconds, bool)
        or not 0 < seconds <= 3
        or not neighborhoods
    ):
        raise ValueError("Invalid comparison")
    previous = frozenset(i for i, j in enumerate(w.jobs) if j.original is not None)
    for k, frozen in enumerate(neighborhoods):
        if (
            not isinstance(frozen, frozenset)
            or not frozen
            or any(type(i) is not int for i in frozen)
            or not frozen <= previous
            or (k and frozen == previous)
        ):
            raise ValueError("Invalid repair boundary")
        previous = frozen
    full: frozenset[int] = frozenset()
    return Comparison(
        w,
        complete,
        seconds,
        _trial(w, neighborhoods[:1], complete, seconds),
        _trial(w, (*neighborhoods, full), complete, seconds),
        _trial(w, (full,), complete, seconds),
    )


def _frontiers(w: ws.Week, changed: frozenset[int]) -> tuple[frozenset[int], ...]:
    """Grow the affected region one edge at a time. This graph controls only
    search order, never feasibility, permission or a proof of independence.
    """
    if (
        not isinstance(changed, frozenset)
        or not changed
        or any(type(i) is not int or not 0 <= i < len(w.jobs) for i in changed)
    ):
        raise ValueError("Invalid change set")
    # Include the released day as well as possible destinations. Even
    # non-overlapping jobs share daily peak, rest and free-day constraints.
    days = []
    for job in w.jobs:
        eligible = {
            d
            for d, day in enumerate(w.days)
            if (job.allowed is None or d in job.allowed)
            and max(day.window[0], job.only[0]) + job.duration <= min(day.window[1], job.only[1])
        }
        if job.original is not None:
            eligible.add(job.original // ws.DAY)
        days.append(eligible)
    neighbors = [set[int]() for _ in w.jobs]
    for i, job in enumerate(w.jobs):
        for j in range(i):
            other = w.jobs[j]
            if (
                job.after == j
                or days[i] & days[j]
                or w.route is not None
                or (job.priority is not None and job.priority == other.priority)
                or (
                    job.recovery
                    and job.recovery == other.recovery
                    and any(abs(a - b) <= 1 for a in days[i] for b in days[j])
                )
                or any(r.demand[i] and r.demand[j] for r in w.resources)
            ):
                neighbors[i].add(j)
                neighbors[j].add(i)
    active = set(changed)
    frontier = set(changed)
    original = {i for i, job in enumerate(w.jobs) if job.original is not None}
    passes: list[frozenset[int]] = []
    while frontier:
        frozen = frozenset(original - active)
        if not frozen:
            break
        if not passes or passes[-1] != frozen:
            passes.append(frozen)
        frontier = {j for i in frontier for j in neighbors[i]} - active
        active.update(frontier)
    # The global objective can still couple otherwise disconnected components.
    return (*passes, frozenset())


def repair_changed(w: ws.Week, changed: frozenset[int], *, complete: bool, seconds: float) -> Trial:
    """One budget covers validation, graph construction, expansion and final proof."""
    begin = monotonic()
    if type(complete) is not bool or isinstance(seconds, bool) or not 0 < seconds <= 3:
        raise ValueError("Invalid repair budget")
    ws.validate(w)
    return _trial(w, _frontiers(w, changed), complete, seconds, begin=begin)
