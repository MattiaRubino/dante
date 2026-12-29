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


def _trial(w: ws.Week, passes: tuple[frozenset[int], ...], complete: bool, seconds: float) -> Trial:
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
