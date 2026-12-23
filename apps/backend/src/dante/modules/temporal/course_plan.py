"""One personal resource, exact active minutes, preparation at the start of each sitting.

This is a read-only finite model. A solver outcome never authorizes adoption.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import ulp
from time import monotonic
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from ortools.sat.python import cp_model as cp

from .availability import Window

MINUTE = timedelta(minutes=1)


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
        for slot in self.slots:
            if any(t.second or t.microsecond for t in (slot.start, slot.end)):
                raise ValueError("precision loss")
            if (
                slot.start.astimezone(zone).date()
                != (slot.end - timedelta(microseconds=1)).astimezone(zone).date()
            ):
                raise ValueError("multi-day slot")


@dataclass(frozen=True, slots=True)
class Sitting:
    slot: int
    start: datetime
    active_at: datetime
    end: datetime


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
    if active != problem.total or (
        problem.exact_count is not None and len(rows) != problem.exact_count
    ):
        raise ValueError("wrong dose")
    return Witness(problem, rows, active, occupied, peak)


def solve(problem: Problem, *, seconds: float) -> Result:
    if not 0 < seconds <= 3:
        raise ValueError("invalid budget")
    deadline = monotonic() + seconds
    m = cp.CpModel()
    zone = ZoneInfo(problem.zone)
    values = []
    choices = []
    days: dict[object, list[cp.IntVar]] = {}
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
        m.add(x + problem.preparation * y <= (slot.end - slot.start) // MINUTE)
        m.add(peak >= x)
    # With one sitting per civil date and no internal constraints, shifting
    # a sitting to the start of its slot preserves every permitted objective.
    for group in days.values():
        m.add_at_most_one(group)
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
    for label, objective in (("peak", peak), ("sittings", sum(choices))):
        remaining = deadline - monotonic()
        if remaining <= 0:
            break
        m.minimize(objective)
        solver.parameters.max_time_in_seconds = remaining
        status = solver.solve(m)
        if status == cp.INFEASIBLE:
            if witness is not None:
                return Result("invalid")
            return Result("impossible" if problem.complete else "unknown")
        if status == cp.UNKNOWN:
            break
        if status not in (cp.OPTIMAL, cp.FEASIBLE):
            return Result("invalid")
        rows = tuple(
            Sitting(
                i,
                s.start,
                s.start + problem.preparation * MINUTE,
                s.start + (problem.preparation + solver.value(values[i])) * MINUTE,
            )
            for i, s in enumerate(problem.slots)
            if solver.value(choices[i])
        )
        witness = verify(problem, rows)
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
    if not problem.complete:
        return Result("feasible", witness)
    return Result("optimal" if len(proven) == 2 else "feasible", witness, tuple(proven))
