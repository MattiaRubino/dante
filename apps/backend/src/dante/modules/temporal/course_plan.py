"""One personal resource, exact active minutes, preparation at the start of each sitting.

This is a read-only finite model. A solver outcome never authorizes adoption.
"""

from bisect import bisect_left
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from itertools import chain
from math import ulp
from time import monotonic
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from ortools.sat.python import cp_model as cp

from .availability import Window
from .plan_constraints import Itinerary, Resource, constrain_work, validate_supply, verify_occupancy

MINUTE = timedelta(minutes=1)


@dataclass(frozen=True, slots=True)
class Sitting:
    slot: int
    start: datetime
    active_at: datetime
    end: datetime


@dataclass(frozen=True, slots=True)
class Fixed:
    sitting: Sitting
    reason: Literal["owner", "protected", "active", "past", "outside_scope"]


@dataclass(frozen=True, slots=True)
class LoadLimit:
    """Bounds on residual active work in a group of slots, even across weeks."""

    slots: frozenset[int]
    maximum: int
    minimum: int = 0


@dataclass(frozen=True, slots=True)
class Neighborhood:
    """Only search restrictions. Permanent commitments belong to Problem."""

    frozen: tuple[Sitting, ...] = ()
    starts: tuple[datetime, ...] | None = None

    def __post_init__(self) -> None:
        if (
            type(self.frozen) is not tuple
            or any(type(s) is not Sitting for s in self.frozen)
            or (
                self.starts is not None
                and (
                    type(self.starts) is not tuple
                    or any(type(t) is not datetime for t in self.starts)
                )
            )
        ):
            raise ValueError("mutable search restrictions")


@dataclass(frozen=True, slots=True)
class Supply:
    """Owner projection. Signed elapsed minutes from the earliest slot, never wall minutes."""

    owner: UUID
    calendar: UUID
    method: UUID
    revision: UUID
    slots: tuple[Window, ...]
    resources: tuple[Resource, ...] = ()
    route: Itinerary | None = None
    blocked: tuple[tuple[int, int], ...] = ()  # sorted union of personal occupancy

    def __post_init__(self) -> None:
        if (
            not isinstance(self.revision, UUID)
            or not self.revision.int
            or type(self.slots) is not tuple
            or not 1 <= len(self.slots) <= 100
            or any(type(slot) is not Window for slot in self.slots)
        ):
            raise ValueError("invalid supply")
        if type(self.blocked) is not tuple or any(
            type(span) is not tuple
            or len(span) != 2
            or any(type(i) is not int or abs(i) > 2**31 - 1 for i in span)
            or span[0] >= span[1]
            or (index > 0 and self.blocked[index - 1][1] >= span[0])
            for index, span in enumerate(self.blocked)
        ):
            raise ValueError("invalid personal occupancy")
        validate_supply(self.resources, self.route, len(self.slots))

    @property
    def origin(self) -> datetime:
        return min(slot.start for slot in self.slots)


@dataclass(frozen=True, slots=True)
class Problem:
    revision: UUID
    owner: UUID
    method: UUID
    calendar: UUID
    zone: str
    slots: tuple[Window, ...]
    total: int
    minimum: int
    maximum: int
    preparation: int
    exact_count: int | None = None
    prohibited: frozenset[int] = frozenset()
    complete: bool = False
    fixed: tuple[Fixed, ...] = ()
    limits: tuple[LoadLimit, ...] = ()
    supply: Supply | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        zone = ZoneInfo(self.zone)
        if (
            type(self.slots) is not tuple
            or type(self.fixed) is not tuple
            or type(self.prohibited) is not frozenset
            or type(self.limits) is not tuple
            or any(type(slot) is not Window for slot in self.slots)
            or any(type(f) is not Fixed or type(f.sitting) is not Sitting for f in self.fixed)
            or any(type(limit) is not LoadLimit for limit in self.limits)
        ):
            raise ValueError("mutable problem")
        if self.supply is not None and (
            type(self.supply) is not Supply
            or self.supply.owner != self.owner
            or self.supply.method != self.method
            or self.supply.calendar != self.calendar
            or self.supply.slots != self.slots
        ):
            raise ValueError("incompatible supply")
        if (
            type(self.complete) is not bool
            or (self.exact_count is not None and type(self.exact_count) is not int)
            or any(type(i) is not int for i in self.prohibited)
            or not 0 < len(self.slots) <= 100
            or not 1 <= self.minimum <= self.maximum <= 1440
            or not 0 <= self.preparation <= 1440
            or not 1 <= self.total <= 144000
            or (self.exact_count is not None and not 1 <= self.exact_count <= 100)
            or not self.prohibited <= set(range(len(self.slots)))
        ):
            raise ValueError("invalid course")
        if any(
            type(n) is not int for n in (self.total, self.minimum, self.maximum, self.preparation)
        ):
            raise ValueError("integer minutes only")
        if any(
            not isinstance(key, UUID)
            for key in (self.revision, self.owner, self.calendar, self.method)
        ):
            raise ValueError("invalid problem identity")
        for cap in self.limits:
            if (
                not cap.slots
                or type(cap.maximum) is not int
                or type(cap.minimum) is not int
                or not isinstance(cap.slots, frozenset)
                or not 0 <= cap.minimum <= cap.maximum
                or any(type(i) is not int or not 0 <= i < len(self.slots) for i in cap.slots)
            ):
                raise ValueError("invalid load limit")
        for slot in self.slots:
            if any(t.second or t.microsecond for t in (slot.start, slot.end)):
                raise ValueError("precision loss")
            if (
                slot.start.astimezone(zone).date()
                != (slot.end - timedelta(microseconds=1)).astimezone(zone).date()
            ):
                raise ValueError("multi-day slot")
        if any(
            h.reason not in ("owner", "protected", "active", "past", "outside_scope")
            for h in self.fixed
        ):
            raise ValueError("invalid fixed reason")
        _pins(self, ())


def _pins(problem: Problem, frozen: tuple[Sitting, ...]) -> dict[int, Sitting]:
    result: dict[int, Sitting] = {}
    zone = ZoneInfo(problem.zone)
    used: set[date] = set()
    for s in (*(h.sitting for h in problem.fixed), *frozen):
        if (
            type(s.slot) is not int
            or not 0 <= s.slot < len(problem.slots)
            or s.slot in problem.prohibited
            or any(
                t.utcoffset() != timedelta() or t.second or t.microsecond
                for t in (s.start, s.active_at, s.end)
            )
        ):
            raise ValueError("invalid fixed scope")
        slot = problem.slots[s.slot]
        day = slot.start.astimezone(zone).date()
        if (
            day in used
            or not slot.start <= s.start <= s.active_at < s.end <= slot.end
            or s.active_at - s.start != problem.preparation * MINUTE
            or not problem.minimum <= (s.end - s.active_at) // MINUTE <= problem.maximum
        ):
            raise ValueError("invalid fixed sitting")
        used.add(day)
        result[s.slot] = s
    return result


@dataclass(frozen=True, slots=True)
class Capacity:
    problem: Problem
    upper: int

    @property
    def impossible(self) -> bool:
        return self.problem.complete and self.upper < self.problem.total


def capacity(problem: Problem) -> Capacity:
    """Relax pins and shared ceilings. At most one sitting fits per local date."""
    days: dict[date, int] = {}
    zone = ZoneInfo(problem.zone)
    for i, slot in enumerate(problem.slots):
        if i in problem.prohibited:
            continue
        day = slot.start.astimezone(zone).date()
        value = min(problem.maximum, (slot.end - slot.start) // MINUTE - problem.preparation)
        if value >= problem.minimum:
            days[day] = max(value, days.get(day, 0))
    return Capacity(problem, sum(sorted(days.values(), reverse=True)[: problem.exact_count]))


@dataclass(frozen=True, slots=True)
class Horizon:
    """Necessary conditions for a single method. Never a placement witness."""

    upper: int
    # For each group, bound active minutes inside and outside it separately.
    groups: tuple[tuple[int, int], ...]
    inconsistent: bool


def horizon(problem: Problem, *, deadline: float | None = None) -> Horizon:
    """Aggregate across civil dates without treating duplicate slots as extra days.

    A required minimum in S must be attainable within S. At most the
    authorized maximum plus capacity outside S can contribute globally.
    Taking a minimum across cuts does not double-subtract overlapping limits.
    """
    zone = ZoneInfo(problem.zone)
    fixed = {s.sitting.start.astimezone(zone).date(): s.sitting for s in problem.fixed}
    available = []
    for i, slot in enumerate(problem.slots):
        if i in problem.prohibited:
            continue
        day = slot.start.astimezone(zone).date()
        if pin := fixed.get(day):
            if pin.slot != i:
                continue
            minutes = (pin.end - pin.active_at) // MINUTE
        else:
            minutes = min(problem.maximum, (slot.end - slot.start) // MINUTE - problem.preparation)
        if minutes >= problem.minimum:
            available.append((i, day, minutes))

    def bound(members: frozenset[int] | None, inside: bool = True) -> int:
        best: dict[date, int] = {}
        for index, day, value in available:
            if members is None or (index in members) == inside:
                best[day] = max(best.get(day, 0), value)
        return sum(sorted(best.values(), reverse=True)[: problem.exact_count])

    upper = bound(None)
    inconsistent = False
    groups = []
    for limit in problem.limits:
        if deadline is not None and monotonic() >= deadline:
            raise TimeoutError
        upto = bound(limit.slots)
        outside = bound(limit.slots, False)
        groups.append((upto, outside))
        upper = min(upper, limit.maximum + outside)
        if upto < limit.minimum or problem.total < limit.minimum:
            inconsistent = True
    return Horizon(upper, tuple(groups), inconsistent or upper < problem.total)


@dataclass(frozen=True, slots=True)
class Witness:
    problem: Problem
    sittings: tuple[Sitting, ...]
    active: int
    occupied: int
    peak: int


@dataclass(frozen=True, slots=True)
class SearchEvidence:
    """Facts from compilation and proven objective bounds, kept at the solver boundary."""

    witness: Witness
    restrictions: Neighborhood | None
    excluded: frozenset[frozenset[date]]
    bounds: tuple[tuple[str, int], ...]
    counted_by_dose: bool = False


@dataclass(frozen=True, slots=True)
class Result:
    status: Literal["optimal", "feasible", "impossible", "unknown", "invalid"]
    witness: Witness | None = None
    proven: tuple[str, ...] = ()
    first_verified_seconds: float | None = field(default=None, compare=False)
    excluded_days: frozenset[frozenset[date]] = frozenset()
    restricted_to: Neighborhood | None = None
    evidence: SearchEvidence | None = field(default=None, repr=False, compare=False)


def verify(problem: Problem, rows: tuple[Sitting, ...]) -> Witness:
    """Reconstruct elapsed time separately from CP variables and objective values."""
    zone = ZoneInfo(problem.zone)
    if type(rows) is not tuple or any(type(row) is not Sitting for row in rows):
        raise ValueError("mutable witness")
    used = set()
    active = occupied = peak = 0
    for s in rows:
        if (
            type(s.slot) is not int
            or s.slot in problem.prohibited
            or not 0 <= s.slot < len(problem.slots)
        ):
            raise ValueError("slot outside scope")
        slot = problem.slots[s.slot]
        day = slot.start.astimezone(zone).date()
        if day in used or any(
            t.utcoffset() != timedelta() or t.second or t.microsecond
            for t in (s.start, s.active_at, s.end)
        ):
            raise ValueError("resource or precision")
        if not (
            slot.start <= s.start <= s.active_at < s.end <= slot.end
            and s.active_at - s.start == problem.preparation * MINUTE
        ):
            raise ValueError("unverified preparation or placement")
        value = (s.end - s.active_at) // MINUTE
        if not problem.minimum <= value <= problem.maximum:
            raise ValueError("method violation")
        used.add(day)
        active += value
        peak = max(peak, value)
        occupied += (s.end - s.start) // MINUTE
    by_slot = {s.slot: s for s in rows}
    if any(by_slot.get(h.sitting.slot) != h.sitting for h in problem.fixed):
        raise ValueError("fixed sitting changed")
    for cap in problem.limits:
        actual = sum((s.end - s.active_at) // MINUTE for s in rows if s.slot in cap.slots)
        if actual < cap.minimum:
            raise ValueError("missing required active work")
        if actual > cap.maximum:
            raise ValueError("shared load exceeded")
    if active != problem.total or (
        problem.exact_count is not None and len(rows) != problem.exact_count
    ):
        raise ValueError("wrong dose")
    if problem.supply:
        supply = problem.supply
        origin = supply.origin
        for sitting in rows:
            left = (sitting.start - origin) // MINUTE
            right = (sitting.end - origin) // MINUTE
            index = bisect_left(supply.blocked, (right,))
            if index and supply.blocked[index - 1][1] > left:
                raise ValueError("personal occupancy conflict")
        verify_occupancy(
            supply.resources,
            supply.route,
            tuple((s.slot, (s.start - origin) // MINUTE, (s.end - origin) // MINUTE) for s in rows),
        )
    return Witness(problem, rows, active, occupied, peak)


@dataclass(frozen=True, slots=True)
class _Budget:
    start: float
    end: float


def _deadline(seconds: float) -> _Budget:
    if isinstance(seconds, bool) or not 0 < seconds <= 3:
        raise ValueError("invalid budget")
    start = monotonic()
    return _Budget(start, start + seconds)


def solve(problem: Problem, *, seconds: float) -> Result:
    return _search(problem, _deadline(seconds))


def _days(witness: Witness) -> frozenset[date]:
    zone = ZoneInfo(witness.problem.zone)
    return frozenset(s.start.astimezone(zone).date() for s in witness.sittings)


def alternative(problem: Problem, previous: tuple[Witness, ...], *, seconds: float) -> Result:
    """Exclude entire civil-day signatures. The result is scoped to the remaining set."""
    deadline = _deadline(seconds)
    if not previous or any(
        w.problem != problem or verify(problem, w.sittings) != w for w in previous
    ):
        raise ValueError("invalid variant basis")
    excluded = frozenset(map(_days, previous))
    return replace(_search(problem, deadline, exclude=excluded), excluded_days=excluded)


@dataclass(frozen=True, slots=True)
class Repair:
    neighborhood: Neighborhood
    local: Result
    joint: Result | None
    expansions: tuple[Result, ...] = ()

    @property
    def result(self) -> Result:
        return self.joint or (self.expansions[-1] if self.expansions else self.local)


def _expand(
    problem: Problem, initial: Neighborhood, *, deadline: float | None = None
) -> tuple[Neighborhood, ...]:
    """Release connected layers of temporary pins. A grid is a different
    restriction: remove it in the joint pass, never treat it as a new calendar.
    """
    if len(initial.frozen) < 2:
        return ()
    zone = ZoneInfo(problem.zone)
    by_day: dict[date, set[int]] = {}
    for i, slot in enumerate(problem.slots):
        by_day.setdefault(slot.start.astimezone(zone).date(), set()).add(i)
    links = [set[int]() for _ in problem.slots]
    for group in chain(by_day.values(), (limit.slots for limit in problem.limits)):
        if deadline is not None and monotonic() >= deadline:
            return ()
        for i in group:
            links[i].update(group)
    frozen = {row.slot for row in initial.frozen}
    open_slots = set(range(len(links))) - frozen - problem.prohibited
    steps = []
    while frozen:
        release = {neighbor for i in open_slots for neighbor in links[i]} & frozen
        if not release or release == frozen:
            break
        frozen.difference_update(release)
        open_slots = release
        steps.append(replace(initial, frozen=tuple(s for s in initial.frozen if s.slot in frozen)))
    return tuple(steps)


def verified_return(
    problem: Problem,
    candidate: Result,
    initial: Neighborhood | None,
    *,
    excluded: frozenset[frozenset[date]] = frozenset(),
) -> bool:
    """An alternative requires the exact exclusions independently supplied by the consumer."""
    witness = candidate.witness
    scope = candidate.restricted_to
    if (
        candidate.status not in ("feasible", "optimal")
        or witness is None
        or candidate.excluded_days != excluded
        or (excluded and scope is not None)
        or witness.problem != problem
        or candidate.proven not in ((), ("peak",), ("peak", "sittings"))
        or (candidate.status == "optimal") != (len(candidate.proven) == 2)
        or (candidate.proven and (not problem.complete or scope is not None))
    ):
        return False
    evidence = candidate.evidence
    objectives = (("peak", witness.peak), ("sittings", len(witness.sittings)))
    if (
        evidence is None
        or evidence.witness != witness
        or evidence.restrictions != scope
        or evidence.excluded != candidate.excluded_days
        or evidence.bounds != objectives[: len(candidate.proven)]
        or (
            evidence.counted_by_dose
            and (
                candidate.status != "optimal"
                or witness.peak <= 0
                or (len(witness.sittings) - 1) * witness.peak >= problem.total
            )
        )
    ):
        return False
    try:
        if verify(problem, witness.sittings) != witness or _days(witness) in excluded:
            return False
        if scope is not None:
            if initial is None or (scope != initial and scope not in _expand(problem, initial)):
                return False
            pins = _pins(problem, scope.frozen)
            if any(row not in witness.sittings for row in pins.values()):
                return False
            if scope.starts is not None and any(
                s.slot not in pins and s.start not in scope.starts for s in witness.sittings
            ):
                return False
    except ValueError:
        return False
    return True


def repair(problem: Problem, neighborhood: Neighborhood, *, seconds: float) -> Repair:
    """Seek feasibility, relaxing only temporary restrictions within one deadline."""
    deadline = _deadline(seconds)
    local = _search(problem, deadline, local=neighborhood)
    if local.status != "unknown" or monotonic() >= deadline.end:
        return Repair(neighborhood, local, None)
    expanded: list[Result] = []
    for step in _expand(problem, neighborhood, deadline=deadline.end):
        if monotonic() >= deadline.end:
            return Repair(neighborhood, local, None, tuple(expanded))
        outcome = _search(problem, deadline, local=step)
        expanded.append(outcome)
        if outcome.status != "unknown":
            return Repair(neighborhood, local, None, tuple(expanded))
    joint = _search(problem, deadline) if monotonic() < deadline.end else None
    return Repair(neighborhood, local, joint, tuple(expanded))


@dataclass(frozen=True, slots=True)
class Comparison:
    progressive: Repair
    direct: Result


def compare_search(problem: Problem, neighborhood: Neighborhood, *, seconds: float) -> Comparison:
    """Independent runs on the same input and budget. Never combine negative votes."""
    return Comparison(
        repair(problem, neighborhood, seconds=seconds), solve(problem, seconds=seconds)
    )


def _constrained_starts(
    m: cp.CpModel,
    problem: Problem,
    supply: Supply,
    pins: dict[int, Sitting],
    grid: list[datetime] | None,
    values: list[cp.IntVar],
    choices: list[cp.IntVar],
    deadline: float,
) -> list[cp.IntVar] | None:
    """A later start can be essential when a resource frees up or a travel band changes."""
    origin = supply.origin
    minimum = problem.minimum + problem.preparation
    offsets = []
    bounds = []
    for i, slot in enumerate(problem.slots):
        if monotonic() >= deadline:
            return None
        first = (slot.start - origin) // MINUTE
        stop = (slot.end - origin) // MINUTE
        last = stop - minimum
        if i in pins:
            start = (pins[i].start - origin) // MINUTE
            offset = m.new_constant(start)
        elif last < first:
            m.add(choices[i] == 0)
            offset = m.new_constant(first)
        elif grid is None:
            offset = m.new_int_var(first, last, "")
        else:
            allowed = [
                (t - origin) // MINUTE
                for t in grid[bisect_left(grid, slot.start) : bisect_left(grid, slot.end)]
                if t + minimum * MINUTE <= slot.end
            ]
            if not allowed:
                m.add(choices[i] == 0)
            offset = m.new_int_var_from_domain(cp.Domain.from_values(allowed or [first]), "")
        m.add(offset + values[i] + problem.preparation <= stop).only_enforce_if(choices[i])
        offsets.append(offset)
        bounds.append((first + minimum, max(first + minimum, stop)))
    lengths = tuple(x + problem.preparation for x in values)
    if supply.blocked:
        personal = [m.new_fixed_size_interval_var(a, b - a, "") for a, b in supply.blocked]
        for i, offset in enumerate(offsets):
            if monotonic() >= deadline:
                return None
            personal.append(
                m.new_optional_interval_var(
                    offset, lengths[i], m.new_int_var(*bounds[i], ""), choices[i], ""
                )
            )
        m.add_no_overlap(personal)
    if not constrain_work(
        m,
        supply.resources,
        supply.route,
        offsets,
        choices,
        lengths,
        [minimum] * len(offsets),
        bounds,
        deadline,
    ):
        return None
    return offsets


def _search(
    problem: Problem,
    deadline: _Budget,
    *,
    local: Neighborhood | None = None,
    exclude: frozenset[frozenset[date]] = frozenset(),
) -> Result:
    pins = _pins(problem, local.frozen if local else ())
    grid = None
    if local and local.starts is not None:
        if any(t.utcoffset() != timedelta() or t.second or t.microsecond for t in local.starts):
            raise ValueError("invalid grid")
        grid = sorted(set(local.starts))
    if monotonic() >= deadline.end:
        return Result("unknown")
    if local is None and problem.complete:
        try:
            insufficient = (
                horizon(problem, deadline=deadline.end).inconsistent
                if problem.fixed or problem.limits
                else capacity(problem).impossible
            )
        except TimeoutError:
            return Result("unknown")
        if monotonic() >= deadline.end:
            return Result("unknown")
        if insufficient:
            return Result("impossible")
    complete = problem.complete and local is None
    starts = []
    m = cp.CpModel()
    zone = ZoneInfo(problem.zone)
    values = []
    choices = []
    days: dict[date, list[cp.IntVar]] = {}
    peak = m.new_int_var(0, problem.maximum, "peak")
    for pos, slot in enumerate(problem.slots):
        y = m.new_bool_var(f"present{pos}")
        x = m.new_int_var(0, problem.maximum, f"active{pos}")
        choices.append(y)
        values.append(x)
        days.setdefault(slot.start.astimezone(zone).date(), []).append(y)
        if pos in problem.prohibited:
            m.add(y == 0)
        m.add(x >= problem.minimum * y)
        m.add(x <= problem.maximum * y)
        start = slot.start
        if pos in pins:
            fixed = pins[pos]
            start = fixed.start
            m.add(y == 1)
            m.add(x == (fixed.end - fixed.active_at) // MINUTE)
        elif grid is not None:
            index = bisect_left(grid, start)
            if index == len(grid) or grid[index] >= slot.end:
                m.add(y == 0)
            else:
                start = grid[index]
        starts.append(start)
        m.add(x + problem.preparation * y <= (slot.end - start) // MINUTE)
        m.add(peak >= x)
    # Without shared resources the earliest allowed instant preserves both objectives.
    offsets = None
    if problem.supply:
        offsets = _constrained_starts(
            m, problem, problem.supply, pins, grid, values, choices, deadline.end
        )
        if offsets is None:
            return Result("unknown")
        origin = problem.supply.origin
    for group in days.values():
        m.add_at_most_one(group)
    for cap in problem.limits:
        if monotonic() >= deadline.end:
            return Result("unknown")
        if cap.minimum > problem.total:
            return Result("impossible" if complete else "unknown")
        m.add_linear_constraint(
            sum(values[i] for i in sorted(cap.slots)), cap.minimum, min(cap.maximum, problem.total)
        )
    for dates in exclude:
        # Either skip a previously used date or choose a new one.
        m.add(
            sum(1 - sum(group) if day in dates else sum(group) for day, group in days.items()) >= 1
        )
    m.add(sum(values) == problem.total)
    if problem.supply:
        # One sitting per local day. These necessary bounds do not assume any
        # particular placement, resource or completeness of the inventory.
        count_limit = min(len(days), problem.exact_count or len(days))
        floor = (problem.total + count_limit - 1) // count_limit
        m.add(peak >= floor)
        # Try the theoretical lower bound first, without excluding longer work.
        if problem.minimum <= floor <= problem.maximum:
            m.add_hint(peak, floor)
        m.add(sum(choices) >= (problem.total + problem.maximum - 1) // problem.maximum)
    if problem.exact_count is not None:
        m.add(sum(choices) == problem.exact_count)
    solver = cp.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    solver.parameters.absolute_gap_limit = 0
    solver.parameters.relative_gap_limit = 0
    bounds: list[tuple[str, int]] = []
    counted_by_dose = False
    witness = None
    first_verified = None
    for label, objective in (("peak", peak), ("sittings", sum(choices))):
        remaining = deadline.end - monotonic()
        if remaining <= 0:
            break
        m.minimize(objective)
        solver.parameters.max_time_in_seconds = remaining
        status = solver.solve(m)
        if monotonic() >= deadline.end:
            break
        if status == cp.INFEASIBLE:
            if witness is not None:
                return Result("invalid")
            return Result("impossible" if complete else "unknown")
        if status == cp.UNKNOWN:
            break
        if status not in (cp.OPTIMAL, cp.FEASIBLE):
            return Result("invalid")
        if offsets is not None:
            starts = [origin + solver.value(v) * MINUTE for v in offsets]
        rows = tuple(
            Sitting(
                i,
                start,
                start + problem.preparation * MINUTE,
                start + (problem.preparation + solver.value(values[i])) * MINUTE,
            )
            for i, start in enumerate(starts)
            if solver.value(choices[i])
        )
        try:
            checked = verify(problem, rows)
        except ValueError:
            return Result("invalid")
        if (
            (witness is not None and checked.peak != witness.peak)
            or _days(checked) in exclude
            or any(pin not in rows for pin in pins.values())
            or (grid is not None and any(s.slot not in pins and s.start not in grid for s in rows))
        ):
            return Result("invalid")
        verified_at = monotonic()
        if verified_at >= deadline.end:
            break
        witness = checked
        if first_verified is None:
            first_verified = verified_at - deadline.start
        if local is not None:
            return Result(
                "feasible",
                witness,
                first_verified_seconds=first_verified,
                restricted_to=local,
                evidence=SearchEvidence(witness, local, exclude, ()),
            )
        cost = witness.peak if label == "peak" else len(rows)
        if (
            status != cp.OPTIMAL
            or not abs(solver.best_objective_bound - cost) <= ulp(cost)
            or cost != solver.value(objective)
        ):
            break
        bounds.append((label, round(solver.best_objective_bound)))
        m.add(objective == cost)
        if label == "peak" and offsets is not None:
            required = (problem.total + cost - 1) // cost
            # The verified witness attains a count lower bound independent
            # of the resource search. No second route search is then needed.
            if len(rows) == required and monotonic() < deadline.end:
                counted_by_dose = complete
                bounds.append(("sittings", required))
                break
            # OR-Tools leaves this no-argument mutator unannotated.
            m.clear_hints()  # type: ignore[no-untyped-call]
            m.add(sum(choices) >= required)
            for x, present in zip(values, choices, strict=True):
                m.add(x <= cost * present)
    if witness is None:
        return Result("unknown")
    proof = tuple(bounds) if complete else ()
    return Result(
        "optimal" if len(proof) == 2 else "feasible",
        witness,
        tuple(name for name, _ in proof),
        first_verified,
        evidence=SearchEvidence(witness, None, exclude, proof, counted_by_dose),
    )
