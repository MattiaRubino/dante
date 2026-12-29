"""Extra constraints for a closed, minute-exact weekly snapshot.

All instants are signed minute offsets from the first day. Only the owner
can supply availability policy, exact departure bands and resource limits.
The verifier sweeps the actual itinerary without inspecting solver arcs.
"""

from __future__ import annotations

import itertools
from collections import defaultdict
from dataclasses import dataclass
from time import monotonic
from typing import TYPE_CHECKING

from ortools.sat.python import cp_model as cp

if TYPE_CHECKING:
    from .week_solver import Week


@dataclass(frozen=True, slots=True)
class CivilOccupancy:
    """One civil day of a date-span, qualified by its current source revision."""

    revision: str
    blocking: bool


@dataclass(frozen=True, slots=True)
class Reservation:
    start: int
    end: int
    units: int


@dataclass(frozen=True, slots=True)
class Resource:
    revision: str
    capacity: int
    demand: tuple[int, ...]  # by job, including its preparation
    reservations: tuple[Reservation, ...] = ()


@dataclass(frozen=True, slots=True)
class Stop:
    start: int
    end: int
    site: str


@dataclass(frozen=True, slots=True)
class Transfer:
    origin: str
    destination: str
    # Inclusive departure threshold, exact travel minutes. Last band is open-ended.
    bands: tuple[tuple[int, int], ...]
    buffer: int = 0


@dataclass(frozen=True, slots=True)
class Itinerary:
    revision: str
    sites: tuple[str, ...]  # by job
    fixed: tuple[Stop, ...]  # includes the relevant neighbors beyond either edge
    transfers: tuple[Transfer, ...]


def _integer(value: int) -> bool:
    return type(value) is int and abs(value) <= 2**31 - 1


def _check_capacity(resource: Resource, extra: tuple[Reservation, ...]) -> None:
    changes: dict[int, int] = defaultdict(int)
    for row in (*resource.reservations, *extra):
        changes[row.start] += row.units
        changes[row.end] -= row.units
    used = 0
    for instant in sorted(changes):
        used += changes[instant]
        if used > resource.capacity:
            raise ValueError("Exceeded resource capacity")


def validate_constraints(w: Week, day_minutes: int) -> None:
    if len(w.resources) > 32 or len({r.revision for r in w.resources}) != len(w.resources):
        raise ValueError("Invalid resource inventory")
    for resource in w.resources:
        if (
            not resource.revision
            or not _integer(resource.capacity)
            or resource.capacity <= 0
            or len(resource.demand) != len(w.jobs)
            or any(not _integer(n) or n < 0 for n in resource.demand)
            or len(resource.reservations) > 256
            or any(
                not all(_integer(i) for i in (r.start, r.end, r.units))
                or r.start >= r.end
                or r.units <= 0
                for r in resource.reservations
            )
        ):
            raise ValueError("Invalid resource")
        _check_capacity(resource, ())
    route = w.route
    if route is None:
        return
    if not route.revision or len(route.sites) != len(w.jobs) or len(route.fixed) + len(w.jobs) > 32:
        raise ValueError("Invalid itinerary inventory")
    sites = (*route.sites, *(s.site for s in route.fixed))
    if not all(sites) or any(
        not _integer(s.start) or not _integer(s.end) or s.start >= s.end for s in route.fixed
    ):
        raise ValueError("Invalid stop")
    fixed = sorted(route.fixed, key=lambda s: s.start)
    if any(a.end > b.start for a, b in itertools.pairwise(fixed)):
        raise ValueError("Overlapping fixed stops")
    # Omitting even one existing meeting could change the pair of actual neighbors.
    for d, day in enumerate(w.days):
        base = d * day_minutes
        within = sorted(
            (s.start - base, s.end - base)
            for s in fixed
            if s.start < base + day_minutes and s.end > base
        )
        if within != sorted(day.occupied):
            raise ValueError("Unmatched itinerary")
    pairs = {(a, b) for i, a in enumerate(sites) for j, b in enumerate(sites) if i != j}
    by_pair = {(t.origin, t.destination) for t in route.transfers}
    if not pairs <= by_pair or len(by_pair) != len(route.transfers) or len(by_pair) > 1024:
        raise ValueError("Incomplete transfer inventory")
    earliest = min([0, *(s.end for s in fixed)])
    for leg in route.transfers:
        if (
            not _integer(leg.buffer)
            or leg.buffer < 0
            or not 1 <= len(leg.bands) <= 32
            or any(
                not _integer(start)
                or not _integer(minutes)
                or minutes < 0
                or (start > earliest if i == 0 else start <= leg.bands[i - 1][0])
                for i, (start, minutes) in enumerate(leg.bands)
            )
        ):
            raise ValueError("Invalid departure bands")


def check_constraints(w: Week, starts: tuple[int | None, ...]) -> None:
    for resource in w.resources:
        _check_capacity(
            resource,
            tuple(
                Reservation(start, start + w.jobs[i].duration, resource.demand[i])
                for i, start in enumerate(starts)
                if start is not None and resource.demand[i]
            ),
        )
    route = w.route
    if route is None:
        return
    visits = list(route.fixed)
    visits.extend(
        Stop(start, start + w.jobs[i].duration, route.sites[i])
        for i, start in enumerate(starts)
        if start is not None
    )
    visits.sort(key=lambda s: s.start)
    travel = {(t.origin, t.destination): t for t in route.transfers}
    for prev, nxt in itertools.pairwise(visits):
        leg = travel[prev.site, nxt.site]
        minutes = next(value for threshold, value in reversed(leg.bands) if threshold <= prev.end)
        if prev.end + minutes + leg.buffer > nxt.start:
            raise ValueError("Insufficient transfer time")


def constrain(
    m: cp.CpModel,
    w: Week,
    starts: list[cp.IntVar],
    present: list[cp.IntVar],
    *,
    deadline: float,
    day_minutes: int,
) -> bool:
    """False discards the entire partial model when compilation exceeds budget."""
    for resource in w.resources:
        if monotonic() >= deadline:
            return False
        intervals = [
            m.new_fixed_size_interval_var(r.start, r.end - r.start, "")
            for r in resource.reservations
        ]
        demands = [r.units for r in resource.reservations]
        for i, n in enumerate(resource.demand):
            if n:
                intervals.append(
                    m.new_optional_fixed_size_interval_var(
                        starts[i], w.jobs[i].duration, present[i], ""
                    )
                )
                demands.append(n)
        if intervals:
            m.add_cumulative(intervals, demands, resource.capacity)
    route = w.route
    if route is None:
        return True
    # Node zero breaks the cycle into a path. Positive durations order it
    # chronologically. An absent optional job contributes only a self-loop.
    nodes: list[tuple[cp.LinearExpr | int, cp.LinearExpr | int, str]] = [
        (start, start + w.jobs[i].duration, route.sites[i]) for i, start in enumerate(starts)
    ]
    nodes.extend((s.start, s.end, s.site) for s in route.fixed)
    arcs: list[tuple[int, int, cp.LiteralT]] = [(i, i, ~on) for i, on in enumerate(present, 1)]
    if not route.fixed:
        empty = m.new_bool_var("")
        m.add(sum(present) == 0).only_enforce_if(empty)
        arcs.append((0, 0, empty))
    travel = {(t.origin, t.destination): t for t in route.transfers}
    # Conservative extrema omit only impossible arcs, never a feasible minute.
    bounds = [
        (
            min(job.allowed or (0,)) * day_minutes + job.only[0],
            max(job.allowed or (len(w.days) - 1,)) * day_minutes + job.only[1],
        )
        for job in w.jobs
    ]
    bounds.extend((s.start, s.end) for s in route.fixed)
    for i, (_, end, origin) in enumerate(nodes, 1):
        depart_lo, depart_hi = bounds[i - 1]
        if i <= len(w.jobs):
            depart_lo += w.jobs[i - 1].duration
        else:
            depart_lo = depart_hi
        arcs.extend(((0, i, m.new_bool_var("")), (i, 0, m.new_bool_var(""))))
        for j, (start, _, destination) in enumerate(nodes, 1):
            if monotonic() >= deadline:
                return False
            latest = (
                bounds[j - 1][1] - w.jobs[j - 1].duration if j <= len(w.jobs) else bounds[j - 1][0]
            )
            if i == j or depart_lo > latest:
                continue
            leg = travel[origin, destination]
            for k, (lower, minutes) in enumerate(leg.bands):
                if lower > depart_hi:
                    break
                if k + 1 < len(leg.bands) and leg.bands[k + 1][0] <= depart_lo:
                    continue
                if max(depart_lo, lower) + minutes + leg.buffer > latest:
                    continue
                edge = m.new_bool_var("")
                arcs.append((i, j, edge))
                m.add(end >= lower).only_enforce_if(edge)
                if k + 1 < len(leg.bands):
                    m.add(end < leg.bands[k + 1][0]).only_enforce_if(edge)
                m.add(start >= end + minutes + leg.buffer).only_enforce_if(edge)
    m.add_circuit(arcs)
    return True
