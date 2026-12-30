"""Bind a complete authorized native occupancy read to a finite plan."""

from dataclasses import replace
from uuid import UUID, uuid5

from .availability import Basis, Window
from .course_plan import MINUTE, Problem, Supply
from .plan_constraints import Stop


def project_period(
    problem: Problem,
    basis: Basis,
    identity: tuple[object, ...],
    locations: tuple[tuple[UUID, UUID, str], ...] = (),
    closures: tuple[Window, ...] = (),
) -> Problem | None:
    span = basis.request.span
    if any(w.start < span.start or w.end > span.end for w in problem.slots):
        return None
    original = problem.supply
    route = original.route if original else None
    sites = {(schedule, state): site for schedule, state, site in locations}
    if len(sites) != len(locations) or (route is None and sites):
        return None
    if route and len(sites) != len(basis.occupied):
        return None
    origin = min(w.start for w in problem.slots)
    occupied = list(original.blocked if original else ())
    for closure in closures:
        a, rem_a = divmod(closure.start - origin, MINUTE)
        b, rem_b = divmod(closure.end - origin, MINUTE)
        if (
            rem_a
            or rem_b
            or max(abs(a), abs(b)) > 2**31 - 1
            or not span.start <= closure.start < closure.end <= span.end
        ):
            return None
        occupied.append((a, b))
    stops = []
    for block in basis.occupied:
        a, rem_a = divmod(block.interval.start - origin, MINUTE)
        b, rem_b = divmod(block.interval.end - origin, MINUTE)
        if rem_a or rem_b or max(abs(a), abs(b)) > 2**31 - 1:
            return None
        occupied.append((a, b))
        if route:
            site = sites.pop((block.schedule, block.state), None)
            if not site:
                return None
            stops.append(Stop(a, b, site))
    if route and (sites or frozenset(stops) != frozenset(route.fixed)):
        return None
    union: list[tuple[int, int]] = []
    for left, right in sorted(occupied):
        if union and left <= union[-1][1]:
            start, end = union.pop()
            union.append((start, max(end, right)))
        else:
            union.append((left, right))
    # Bind identities before merging. Equal occupancy does not imply equal authority.
    revision = uuid5(
        problem.revision,
        repr(
            (
                "personal-period/v1",
                identity,
                basis,
                tuple(row.subject for row in basis.occupied),
            )
        ),
    )
    supply = original or Supply(
        problem.owner, problem.calendar, problem.method, revision, problem.slots
    )
    return replace(problem, revision=revision, supply=replace(supply, blocked=tuple(union)))
