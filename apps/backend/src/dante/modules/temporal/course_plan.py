"""One personal resource, exact active minutes, preparation at the start of each sitting.

This is a read-only finite model. A solver outcome never authorizes adoption.
"""

from bisect import bisect_left
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from math import ulp
from time import monotonic
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from ortools.sat.python import cp_model as cp

from .availability import Window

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
    """One active-minute ceiling over the supplied slots, even across weeks."""

    slots: frozenset[int]
    maximum: int


@dataclass(frozen=True, slots=True)
class Neighborhood:
    """Only search restrictions. Permanent commitments belong to Problem."""

    frozen: tuple[Sitting, ...] = ()
    starts: tuple[datetime, ...] | None = None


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

    def __post_init__(self) -> None:
        zone = ZoneInfo(self.zone)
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
                or cap.maximum < 0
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
class Witness:
    problem: Problem
    sittings: tuple[Sitting, ...]
    active: int
    occupied: int
    peak: int


@dataclass(frozen=True, slots=True)
class Result:
    status: Literal["optimal", "feasible", "impossible", "unknown", "invalid"]
    witness: Witness | None = None
    proven: tuple[str, ...] = ()
    first_verified_seconds: float | None = field(default=None, compare=False)
    excluded_days: frozenset[frozenset[date]] = frozenset()


def verify(problem: Problem, rows: tuple[Sitting, ...]) -> Witness:
    """Reconstruct elapsed time separately from CP variables and objective values."""
    zone = ZoneInfo(problem.zone)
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
        if sum((s.end - s.active_at) // MINUTE for s in rows if s.slot in cap.slots) > cap.maximum:
            raise ValueError("shared load exceeded")
    if active != problem.total or (
        problem.exact_count is not None and len(rows) != problem.exact_count
    ):
        raise ValueError("wrong dose")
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

    @property
    def result(self) -> Result:
        return self.joint or self.local


def repair(problem: Problem, neighborhood: Neighborhood, *, seconds: float) -> Repair:
    """Seek feasibility, relaxing only temporary restrictions within one deadline."""
    deadline = _deadline(seconds)
    local = _search(problem, deadline, local=neighborhood)
    joint = None
    if local.status == "unknown" and monotonic() < deadline.end:
        joint = _search(problem, deadline)
    return Repair(neighborhood, local, joint)


@dataclass(frozen=True, slots=True)
class Comparison:
    progressive: Repair
    direct: Result


def compare_search(problem: Problem, neighborhood: Neighborhood, *, seconds: float) -> Comparison:
    """Independent runs on the same input and budget. Never combine negative votes."""
    return Comparison(
        repair(problem, neighborhood, seconds=seconds), solve(problem, seconds=seconds)
    )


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
    if local is None and capacity(problem).impossible:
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
    # For unpinned sittings on distinct dates, the earliest allowed start
    # preserves every objective and shared active-minute ceiling.
    for group in days.values():
        m.add_at_most_one(group)
    for cap in problem.limits:
        m.add(sum(values[i] for i in sorted(cap.slots)) <= min(cap.maximum, problem.total))
    for dates in exclude:
        # Either skip a previously used date or choose a new one.
        m.add(
            sum(1 - sum(group) if day in dates else sum(group) for day, group in days.items()) >= 1
        )
    m.add(sum(values) == problem.total)
    if problem.exact_count is not None:
        m.add(sum(choices) == problem.exact_count)
    solver = cp.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    solver.parameters.absolute_gap_limit = 0
    solver.parameters.relative_gap_limit = 0
    proven = []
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
            return Result("feasible", witness, first_verified_seconds=first_verified)
        cost = witness.peak if label == "peak" else len(rows)
        if (
            status != cp.OPTIMAL
            or not abs(solver.best_objective_bound - cost) <= ulp(cost)
            or cost != solver.value(objective)
        ):
            break
        proven.append(label)
        m.add(objective == cost)
    if witness is None:
        return Result("unknown")
    if not complete:
        return Result("feasible", witness, first_verified_seconds=first_verified)
    return Result(
        "optimal" if len(proven) == 2 else "feasible", witness, tuple(proven), first_verified
    )
