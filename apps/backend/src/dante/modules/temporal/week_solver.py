"""Joint, minute-precise scheduling over an already authorized civil-time snapshot.

No database or model access. The caller must guarantee complete coverage and
unambiguous civil times. Durations are indivisible. A day is a half-open window.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import ulp
from time import monotonic
from typing import Literal

from ortools.sat.python import cp_model as cp

from .plan_constraints import (
    CivilOccupancy,
    Itinerary,
    Resource,
    check_constraints,
    constrain,
    validate_constraints,
)

Span = tuple[int, int]
DAY = 1440
Status = Literal["optimal", "impossible", "timeout", "invalid"]


@dataclass(frozen=True)
class Job:
    minutes: int
    # None means mandatory. Larger optional ranks take precedence, without weights.
    priority: int | None = None
    only: Span = (0, DAY)
    prefer: Span | None = None
    allowed: tuple[int, ...] | None = None
    original: int | None = None
    after: int | None = None
    recovery: str = ""
    focused: bool = False
    forbidden: tuple[Span, ...] = field(default=(), repr=False)
    preferred_starts: tuple[Span | None, ...] = field(default=(), repr=False)

    preparation: int = field(default=0, repr=False)

    @property
    def duration(self) -> int:
        """Start means start of occupancy. Preparation is never active work."""
        return self.preparation + self.minutes


@dataclass(frozen=True)
class Day:
    window: Span
    occupied: tuple[Span, ...] = ()
    focus_used: int = 0
    civil: tuple[CivilOccupancy, ...] = field(default=(), repr=False)

    @property
    def busy(self) -> tuple[Span, ...]:
        return ((0, DAY),) if any(rule.blocking for rule in self.civil) else self.occupied


@dataclass(frozen=True)
class Week:
    days: tuple[Day, ...]
    jobs: tuple[Job, ...]
    gap: int = 0
    limit: int = DAY
    rest: int = 0
    focus_limit: int = 10
    free_days: int = 0
    resources: tuple[Resource, ...] = field(default=(), repr=False)
    route: Itinerary | None = field(default=None, repr=False)

    @property
    def requires_simulation(self) -> bool:
        return bool(
            self.resources
            or self.route
            or any(j.preparation for j in self.jobs)
            or any(day.civil for day in self.days)
        )


@dataclass(frozen=True)
class Option:
    starts: tuple[int | None, ...]
    loads: tuple[int, ...]
    free: tuple[int, ...]
    moves: int
    shift: int
    missed: int
    covered: tuple[int, ...]
    preparations: tuple[tuple[int, int, int], ...] = ()
    dependencies: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class Result:
    status: Status
    options: tuple[Option, ...] = ()
    compared: bool = False


def union(spans: tuple[Span, ...]) -> tuple[Span, ...]:
    if type(spans) is not tuple or any(type(s) is not tuple or len(s) != 2 for s in spans):
        raise ValueError("Invalid or mutable intervals")
    result: list[Span] = []
    for left, right in sorted(spans):
        if type(left) is not int or type(right) is not int or not 0 <= left < right <= DAY:
            raise ValueError("Invalid civil interval")
        if result and result[-1][1] >= left:
            left, previous = result.pop()
            right = max(previous, right)
        result.append((left, right))
    return tuple(result)


def validate(w: Week) -> None:
    if type(w.days) is not tuple or type(w.jobs) is not tuple:
        raise ValueError("mutable planning envelope")
    if not (
        all(type(n) is int for n in (w.gap, w.limit, w.rest, w.focus_limit, w.free_days))
        and 1 <= len(w.days) <= 7
        and 1 <= len(w.jobs) <= 10
        and 0 <= w.gap < DAY
        and 0 < w.limit <= DAY
        and 0 <= w.rest <= DAY
        and 0 <= w.focus_limit <= 10
        and 0 <= w.free_days <= len(w.days)
    ):
        raise ValueError("Invalid planning envelope")
    for day in w.days:
        if type(day.civil) is not tuple or any(
            type(c) is not CivilOccupancy or type(c.revision) is not str for c in day.civil
        ):
            raise ValueError("Invalid civil occupancy")
        union((day.window,))
        union(day.occupied)
        if any(not c.revision or type(c.blocking) is not bool for c in day.civil) or len(
            {c.revision for c in day.civil}
        ) != len(day.civil):
            raise ValueError("Invalid civil occupancy")
        if (
            type(day.focus_used) is not int
            or not 0 <= day.focus_used <= 2**31 - 1
            or len(day.occupied) > 256
        ):
            raise ValueError("Invalid coverage")
    for i, job in enumerate(w.jobs):
        if type(job.preferred_starts) is not tuple or (
            job.allowed is not None and type(job.allowed) is not tuple
        ):
            raise ValueError("mutable job")
        union((job.only,))
        union(job.forbidden)
        if job.preferred_starts and len(job.preferred_starts) != len(w.days):
            raise ValueError("Invalid daily start preference")
        for preferred in job.preferred_starts:
            if preferred is not None:
                union((preferred,))
        if job.prefer is not None:
            union((job.prefer,))
        if (
            type(job.minutes) is not int
            or type(job.preparation) is not int
            or type(job.focused) is not bool
            or any(
                type(n) is not int
                for n in (
                    job.original,
                    job.after,
                    job.priority,
                )
                if n is not None
            )
            or not 0 <= job.preparation <= DAY
            or not (1 <= job.minutes < DAY)
        ) or (
            job.allowed is not None
            and any(type(d) is not int or not 0 <= d < len(w.days) for d in job.allowed)
        ):
            raise ValueError("Invalid job")
        if job.priority is not None and (not 1 <= job.priority <= 10 or job.original is not None):
            raise ValueError("Cannot omit an existing obligation")
        if job.original is not None and not 0 <= job.original < DAY * len(w.days):
            raise ValueError("Outside scope")
        if job.after is not None and not 0 <= job.after < i:
            raise ValueError("Expected topological order")
    validate_constraints(w, DAY)


def ranks(w: Week) -> list[int]:
    return sorted({j.priority for j in w.jobs if j.priority is not None}, reverse=True)


def check(valid: bool) -> None:
    if not valid:
        raise ValueError("Unverified schedule")


def audit(w: Week, starts: tuple[int | None, ...]) -> Option:
    """Independent sweep. Never trust a solver status in place of this check."""
    validate(w)
    check(len(starts) == len(w.jobs))
    used = [list(union(day.busy)) for day in w.days]
    focus = [d.focus_used for d in w.days]
    recovery: dict[str, list[int]] = {}
    moves = shift = missed = 0
    hits = dict.fromkeys(ranks(w), 0)
    for job, start in zip(w.jobs, starts, strict=True):
        if start is None:
            check(job.priority is not None)
            continue
        check(type(start) is int)
        d, a = divmod(start, DAY)
        check(0 <= d < len(w.days))
        day = w.days[d]
        b = a + job.duration
        check(day.window[0] <= a < b <= day.window[1] and job.only[0] <= a < b <= job.only[1])
        check(job.allowed is None or d in job.allowed)
        check(all(b <= left or right <= a for left, right in job.forbidden))
        check(all(b + w.gap <= left or right + w.gap <= a for left, right in used[d]))
        used[d].append((a, b))
        if job.after is not None:
            before = starts[job.after]
            check(before is not None and before + w.jobs[job.after].duration <= start)
        if job.recovery:
            previous = recovery.setdefault(job.recovery, [])
            check(all(abs(d - e) > 1 for e in previous))
            previous.append(d)
        focus[d] += int(job.focused)
        if job.original is not None:
            moves += int(start != job.original)
            shift += abs(start - job.original)
        if job.priority is not None:
            hits[job.priority] += 1
        if job.prefer:
            missed += int(not (job.prefer[0] <= a and b <= job.prefer[1]))
        elif job.preferred_starts and (preferred := job.preferred_starts[d]):
            missed += int(not preferred[0] <= a < preferred[1])
    loads = []
    free = []
    for d, day in enumerate(w.days):
        loads.append(sum(b - a for a, b in used[d]))
        check(loads[-1] <= w.limit and focus[d] <= w.focus_limit)
        cursor, end = day.window
        longest = 0
        for a, b in sorted(used[d]):
            longest = max(longest, min(end, a) - cursor)
            cursor = max(cursor, b)
        free.append(max(longest, end - cursor))
        check(free[-1] >= w.rest)
    check(
        sum(n == day.window[1] - day.window[0] for n, day in zip(free, w.days, strict=True))
        >= w.free_days
    )
    check_constraints(w, starts)
    preparations = tuple(
        (i, t, t + w.jobs[i].preparation)
        for i, t in enumerate(starts)
        if t is not None and w.jobs[i].preparation
    )
    dependencies = tuple(
        (job.after, i)
        for i, job in enumerate(w.jobs)
        if starts[i] is not None and job.after is not None
    )
    return Option(
        starts,
        tuple(loads),
        tuple(free),
        moves,
        shift,
        missed,
        tuple(hits.values()),
        preparations,
        dependencies,
    )


def _also_balanced(w: Week, optimum: Option) -> bool:
    """Certify the reverse objective without changing rank coverage.

    On one day the set of empty days is fixed by the coverage counts.
    The minimum possible load is bounded below by the shortest jobs for
    each covered rank, ignoring feasibility. If the audited optimum attains
    that bound and misses no preference, putting peak and misses first
    cannot improve it. Moves, displacement and the start tie-break are
    already optimal among the remaining schedules.
    """
    if len(w.days) != 1 or optimum.missed:
        return False
    minimum = sum(b - a for a, b in union(w.days[0].busy))
    minimum += sum(job.duration for job in w.jobs if job.priority is None)
    for rank, count in zip(ranks(w), optimum.covered, strict=True):
        durations = sorted(job.duration for job in w.jobs if job.priority == rank)
        minimum += sum(durations[:count])
    return optimum.loads == (minimum,)


def solve(w: Week, *, seconds: float = 1.5) -> Result:
    return _solve(w, _deadline(seconds))


def _deadline(seconds: float) -> float:
    if isinstance(seconds, bool) or not 0 < seconds <= 3:
        raise ValueError("Invalid time budget")
    return monotonic() + seconds


def _solve(w: Week, deadline: float) -> Result:
    validate(w)
    primary = search(w, deadline, False)
    if not primary.options:
        return primary
    if primary.status == "optimal" and _also_balanced(w, primary.options[0]):
        return replace(primary, compared=True)
    second = search(w, deadline, True)
    if not second.options:
        return primary if second.status == "timeout" else Result("invalid")
    a, b = primary.options[0], second.options[0]
    # Reverse the flexible criteria only. Never trade a higher rank for a lower one.
    if a.covered != b.covered:
        return Result("invalid")

    def score(p: Option) -> tuple[int, ...]:
        empty = sum(n == d.window[1] - d.window[0] for n, d in zip(p.free, w.days, strict=True))
        return p.moves, p.shift, p.missed, max(p.loads), -empty

    def days_off(p: Option) -> tuple[int, ...]:
        return tuple(
            i for i, day in enumerate(w.days) if p.free[i] == day.window[1] - day.window[0]
        )

    distinct = score(a) != score(b) or days_off(a) != days_off(b)
    return Result("optimal", (a, b) if distinct else (a,), True)


def solve_if_needed(w: Week, target: int, *, seconds: float) -> Result:
    """Keep the original slot even at the expense of every soft objective.

    Only an infeasible fixed problem opens the second search. Both searches
    share one budget. The caller must attest coverage before using the result.
    """
    deadline = _deadline(seconds)
    validate(w)
    if type(target) is not int or not 0 <= target < len(w.jobs):
        raise ValueError("Invalid conditional search")
    job = w.jobs[target]
    if job.original is None:
        raise ValueError("Missing original placement")
    d, start = divmod(job.original, DAY)
    end = start + job.duration
    day = w.days[d]
    # A destination filter that omits the original slot cannot prove that
    # moving it is necessary. Keep this case outside the bounded profile.
    if (
        start < max(day.window[0], job.only[0])
        or end > min(day.window[1], job.only[1])
        or (job.allowed is not None and d not in job.allowed)
    ):
        return Result("invalid")
    fixed = replace(job, allowed=(d,), only=(start, end))
    pinned = replace(w, jobs=(*w.jobs[:target], fixed, *w.jobs[target + 1 :]))
    result = _solve(pinned, deadline)
    if result.status == "impossible":
        remaining = deadline - monotonic()
        if remaining <= 0:
            return Result("timeout")
        moving = _solve(w, deadline)
        for option in moving.options:
            check(option.starts[target] != job.original)
        return moving
    for option in result.options:
        check(option.starts[target] == job.original and audit(w, option.starts) == option)
    return result


@dataclass(frozen=True)
class Counterfactual:
    status: Literal["avoidable", "necessary", "unknown"]
    alternative: Option | None = None


def compare(
    w: Week,
    option: Option,
    *,
    complete: bool,
    seconds: float,
    target: int | None = None,
    exact_move: bool = False,
) -> Counterfactual:
    """No target tests keeping the calendar fixed. With X, keep X alone fixed
    or exclude just its proposed destination. Other authorized moves stay free.
    """
    if type(complete) is not bool or not 0 < seconds <= 3 or (exact_move and target is None):
        raise ValueError("invalid comparison")
    if target is not None and (
        type(target) is not int or not 0 <= target < len(w.jobs) or w.jobs[target].original is None
    ):
        raise ValueError("invalid target")
    deadline = _deadline(seconds)
    if audit(w, option.starts) != option:
        raise ValueError("invalid witness")
    if option.moves == 0 or (
        target is not None and option.starts[target] == w.jobs[target].original
    ):
        return Counterfactual("avoidable", option)
    pins = frozenset(
        i
        for i, j in enumerate(w.jobs)
        if j.original is not None and (target is None or i == target) and not exact_move
    )
    exclude = None
    if exact_move and target is not None:
        start = option.starts[target]
        if start is None:
            raise ValueError("invalid destination")
        exclude = (target, start)
    result = search(w, deadline, False, pins=pins, exclude=exclude)
    if result.options:
        alternative = result.options[0]
        check(all(alternative.starts[i] == w.jobs[i].original for i in pins))
        if exclude:
            check(alternative.starts[exclude[0]] != exclude[1])
        return Counterfactual("avoidable", alternative)
    return Counterfactual("necessary" if complete and result.status == "impossible" else "unknown")


def prove_bound(
    w: Week,
    option: Option,
    *,
    claim: Literal["minimum_moves", "unique"],
    complete: bool,
    seconds: float,
) -> Counterfactual:
    """Minimum counts moved existing identities. Uniqueness compares the full
    vector of starts by job, never just the score or the set of occupied days.
    """
    if (
        claim not in ("minimum_moves", "unique")
        or type(complete) is not bool
        or not 0 < seconds <= 3
    ):
        raise ValueError("invalid comparison")
    deadline = _deadline(seconds)
    if audit(w, option.starts) != option:
        raise ValueError("invalid witness")
    result = search(
        w,
        deadline,
        False,
        different=option if claim == "unique" else None,
        fewer_than=option.moves if claim == "minimum_moves" else None,
    )
    if result.options:
        other = result.options[0]
        check(other.starts != option.starts if claim == "unique" else other.moves < option.moves)
        return Counterfactual("avoidable", other)
    return Counterfactual("necessary" if complete and result.status == "impossible" else "unknown")


def necessity(
    w: Week, option: Option, target: int, *, complete: bool, seconds: float
) -> Literal["avoidable", "necessary", "unknown"]:
    return compare(w, option, target=target, complete=complete, seconds=seconds).status


def search(
    w: Week,
    deadline: float,
    balance_first: bool,
    *,
    pins: frozenset[int] = frozenset(),
    frozen: frozenset[int] = frozenset(),
    exclude: tuple[int, int] | None = None,
    different: Option | None = None,
    fewer_than: int | None = None,
) -> Result:
    if monotonic() >= deadline:
        return Result("timeout")
    m = cp.CpModel()
    starts = []
    present = []
    by_day: list[list[cp.IntVar]] = [[] for _ in w.days]
    intervals: list[list[cp.IntervalVar]] = [[] for _ in w.days]
    misses = []
    moves = []
    shifts = []
    # Equivalent independent jobs can always be assigned in input order. A
    # referenced job cannot be swapped, even if its own constraints coincide.
    referenced = {task.after for task in w.jobs if task.after is not None}
    equivalent: dict[Job, int] = {}
    occupancy = tuple(union(day.busy) for day in w.days)
    for i, j in enumerate(w.jobs):
        if monotonic() >= deadline:
            return Result("timeout")
        x = m.new_int_var(0, len(w.days) * DAY - 1, f"start{i}")
        starts.append(x)
        active = m.new_bool_var(f"active{i}")
        present.append(active)
        if (
            i not in referenced
            and j.original is None
            and not w.resources
            and w.route is None
            and different is None
        ):
            if j in equivalent:
                prev = equivalent[j]
                m.add_implication(active, present[prev])
                m.add(x >= starts[prev] + j.duration).only_enforce_if(active)
            equivalent[j] = i
        if j.priority is None:
            m.add(active == 1)
        m.add(x == 0).only_enforce_if(~active)
        if j.after is not None:
            m.add_implication(active, present[j.after])
            m.add(x >= starts[j.after] + w.jobs[j.after].duration).only_enforce_if(active)
        if j.original is not None:
            if exclude and exclude[0] == i:
                m.add(x != exclude[1])
            if i in pins or i in frozen:
                m.add(x == j.original)
            delta = m.new_int_var(0, len(w.days) * DAY, "")
            m.add_abs_equality(delta, x - j.original)
            moved = m.new_bool_var("")
            m.add(delta == 0).only_enforce_if(~moved)
            m.add(delta >= 1).only_enforce_if(moved)
            moves.append(moved)
            shifts.append(delta)
        choices = []
        forbidden = union(j.forbidden)
        for d, day in enumerate(w.days):
            if monotonic() >= deadline:
                return Result("timeout")
            on = m.new_bool_var("")
            by_day[d].append(on)
            choices.append(on)
            if j.allowed is not None and d not in j.allowed:
                m.add(on == 0)
                continue
            m.add(x >= d * DAY + max(day.window[0], j.only[0])).only_enforce_if(on)
            m.add(x + j.duration <= d * DAY + min(day.window[1], j.only[1])).only_enforce_if(on)
            intervals[d].append(
                m.new_optional_fixed_size_interval_var(x, j.duration + w.gap, on, "")
            )
            for left, right in occupancy[d]:
                earlier = m.new_bool_var("")
                m.add(x + j.duration + w.gap <= d * DAY + left).only_enforce_if([on, earlier])
                m.add(x >= d * DAY + right + w.gap).only_enforce_if([on, ~earlier])
            for left, right in forbidden:
                earlier = m.new_bool_var("")
                m.add(x + j.duration <= d * DAY + left).only_enforce_if([on, earlier])
                m.add(x >= d * DAY + right).only_enforce_if([on, ~earlier])
            preferred = j.prefer or (j.preferred_starts[d] if j.preferred_starts else None)
            if preferred:
                miss = m.new_bool_var("")
                m.add(miss <= on)
                m.add(x >= d * DAY + preferred[0]).only_enforce_if([on, ~miss])
                # Explicit windows contain the whole job. A remembered preference concerns its start.
                m.add(
                    x + (j.duration if j.prefer else 1) <= d * DAY + preferred[1]
                ).only_enforce_if([on, ~miss])
                misses.append(miss)
        m.add(sum(choices) == active)
    if not constrain(m, w, starts, present, deadline=deadline, day_minutes=DAY):
        return Result("timeout")
    peak = m.new_int_var(0, w.limit, "peak")
    empty = []
    for d, day in enumerate(w.days):
        on_day = by_day[d]
        fixed = occupancy[d]
        m.add_no_overlap(intervals[d])
        m.add(
            sum(j.duration * on_day[i] for i, j in enumerate(w.jobs)) + sum(b - a for a, b in fixed)
            <= peak
        )
        m.add(
            sum(on_day[i] for i, j in enumerate(w.jobs) if j.focused) + day.focus_used
            <= w.focus_limit
        )
        for tag in {j.recovery for j in w.jobs if j.recovery}:
            m.add(
                sum(
                    by_day[k][i]
                    for i, j in enumerate(w.jobs)
                    if j.recovery == tag
                    for k in range(d, min(d + 2, len(w.days)))
                )
                <= 1
            )
        lo, hi = day.window
        if not any(a < hi and b > lo for a, b in fixed):
            unused = m.new_bool_var("")
            m.add(sum(on_day) == 0).only_enforce_if(unused)
            empty.append(unused)
        if w.rest:
            # One continuous break inside the authorized window. It can include transition time.
            rest = m.new_int_var(d * DAY + lo, d * DAY + hi, "")
            m.add(rest + w.rest <= d * DAY + hi)
            real = [
                m.new_optional_fixed_size_interval_var(starts[i], j.duration, on_day[i], "")
                for i, j in enumerate(w.jobs)
            ]
            real.extend(m.new_fixed_size_interval_var(d * DAY + a, b - a, "") for a, b in fixed)
            m.add_no_overlap([*real, m.new_fixed_size_interval_var(rest, w.rest, "")])
    m.add(sum(empty) >= w.free_days)
    objectives = [
        -sum(present[i] for i, j in enumerate(w.jobs) if j.priority == rank) for rank in ranks(w)
    ]
    flexible = [sum(moves), sum(shifts), sum(misses), peak, -sum(empty)]
    if balance_first:
        flexible = (
            [peak, sum(misses), sum(moves), sum(shifts), -sum(empty)]
            if moves or misses
            else [-sum(empty), peak]
        )
    objectives.extend(flexible)
    objectives.append(sum(starts))
    if different is not None:
        # Exact identity-based signature, including the absence of an optional job.
        same: list[cp.LiteralT] = []
        for i, value in enumerate(different.starts):
            if value is None:
                same.append(~present[i])
            else:
                equal = m.new_bool_var("")
                m.add(starts[i] == value).only_enforce_if(equal)
                m.add(starts[i] != value).only_enforce_if([present[i], ~equal])
                m.add_implication(equal, present[i])
                same.append(equal)
        m.add_bool_or([~literal for literal in same])
    if fewer_than is not None:
        m.add(sum(moves) < fewer_than)
    if pins or exclude or different is not None or fewer_than is not None:
        # A feasibility certificate needs no preference optimization.
        objectives = [m.new_constant(0)]
    solver = cp.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = 0
    solver.parameters.absolute_gap_limit = 0
    solver.parameters.relative_gap_limit = 0
    proven_level = False
    for target in objectives:
        if isinstance(target, int):
            continue
        remaining = deadline - monotonic()
        if remaining <= 0:
            return Result("timeout")
        m.minimize(target)
        solver.parameters.max_time_in_seconds = remaining
        status = solver.solve(m)
        # A construction failure remains actionable even if the deadline just elapsed.
        if status == cp.MODEL_INVALID:
            return Result("invalid")
        if monotonic() >= deadline or status in (cp.UNKNOWN, cp.FEASIBLE):
            return Result("timeout")
        if status == cp.INFEASIBLE:
            return Result("invalid" if proven_level else "impossible")
        if status != cp.OPTIMAL:
            return Result("invalid")
        # Integral objectives are small. CP-SAT can expose a one-ULP
        # conversion error in the reported double (e.g. 3.0000000000000004).
        # OPTIMAL and zero configured gaps remain mandatory.
        cost = solver.value(target)
        if not abs(solver.best_objective_bound - cost) <= ulp(cost):
            return Result("invalid")
        m.add(target == cost)
        proven_level = True
    values = tuple(
        solver.value(x) if solver.value(p) else None for x, p in zip(starts, present, strict=True)
    )
    try:
        checked = audit(w, values)
    except ValueError:
        return Result("invalid")
    if any(checked.starts[i] != w.jobs[i].original for i in frozen):
        return Result("invalid")
    if monotonic() >= deadline:
        return Result("timeout")
    return Result("optimal", (checked,))
