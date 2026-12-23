"""Independent witnesses for split work and the full fixed-target counterfactual."""

from dataclasses import replace
from datetime import datetime, timedelta
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.temporal import week_solver as week
from dante.modules.temporal.availability import Window
from dante.modules.temporal.course_plan import Problem, solve, verify

MIN = timedelta(minutes=1)
ZONE = "Europe/Rome"


def problem() -> Problem:
    starts = (
        datetime(2027, 1, d, h, tzinfo=ZoneInfo(ZONE))
        for d, h in ((12, 18), (15, 16), (16, 10), (17, 10))
    )
    slots = tuple(Window(s, s + n * MIN) for s, n in zip(starts, (70, 70, 50, 40), strict=True))
    return Problem(
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        ZONE,
        slots,
        120,
        30,
        60,
        10,
        prohibited=frozenset({0}),
        complete=True,
    )


def test_course_preserves_preparation_and_proves_minimum_peak_without_evening() -> None:
    p = problem()
    result = solve(p, seconds=1)
    assert result.status == "optimal"
    assert result.proven == ("peak", "sittings")
    w = result.witness
    assert w is not None
    assert (w.active, w.occupied, w.peak) == (120, 150, 50)
    assert [(s.end - s.active_at) // MIN for s in w.sittings] == [50, 40, 30]
    a, b, c = w.sittings
    with pytest.raises(ValueError, match="preparation"):
        verify(p, (a, replace(b, start=b.active_at), c))
    with pytest.raises(ValueError, match="resource"):
        verify(p, (a, b, b, c))
    with pytest.raises(ValueError, match="dose"):
        verify(p, (a, b))
    assert solve(replace(p, exact_count=2), seconds=1).status == "impossible"
    assert solve(replace(p, complete=False, exact_count=2), seconds=1).status == "unknown"
    assert solve(p, seconds=1e-10).status == "unknown"


def test_course_extension_threshold_and_repeated_windows_on_one_date() -> None:
    p = replace(problem(), preparation=15)
    last = p.slots[-1]
    for extra in range(6):
        end = replace(last, end=last.end + extra * MIN)
        variant = replace(p, slots=(*p.slots[:-1], end))
        result = solve(variant, seconds=1)
        if extra < 5:
            assert result.status == "impossible"
        else:
            assert result.witness
            assert [(s.end - s.active_at) // MIN for s in result.witness.sittings] == [55, 35, 30]
    assert (
        solve(replace(p, slots=(p.slots[0], p.slots[1], p.slots[1], p.slots[1])), seconds=1).status
        == "impossible"
    )
    with pytest.raises(ValueError, match="precision"):
        replace(p, slots=(replace(last, end=last.end + timedelta(seconds=1)),))


def test_fixed_target_leaves_every_other_move_available_even_when_more_expensive() -> None:
    # The new task can replace X or Y. Moving Y is worse on preferences.
    w = week.Week(
        (week.Day((607, 787)),),
        (
            week.Job(60, original=607),
            week.Job(60, original=667, prefer=(667, 727)),
            week.Job(60, only=(607, 727)),
        ),
    )
    proposal = week.audit(w, (727, 667, 607))
    assert week.necessity(w, proposal, 0, complete=True, seconds=1) == "avoidable"
    blocked = replace(w, jobs=(w.jobs[0], replace(w.jobs[1], only=(667, 727)), w.jobs[2]))
    assert week.necessity(blocked, proposal, 0, complete=True, seconds=1) == "necessary"
    assert week.necessity(blocked, proposal, 0, complete=False, seconds=1) == "unknown"
    assert week.necessity(blocked, proposal, 0, complete=True, seconds=1e-10) == "unknown"
    with pytest.raises(ValueError, match="witness"):
        week.necessity(blocked, replace(proposal, moves=0), 0, complete=True, seconds=1)
