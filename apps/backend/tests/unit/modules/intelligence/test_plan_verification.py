"""Independent witnesses for split work and the full fixed-target counterfactual."""

from dataclasses import replace
from datetime import datetime, timedelta
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.week_intent import parse
from dante.modules.temporal import week_solver as week
from dante.modules.temporal.availability import Window
from dante.modules.temporal.course_plan import Problem, solve, verify

MIN = timedelta(minutes=1)
ZONE = "Europe/Rome"


def test_preferred_start_and_forbidden_overlap_have_independent_witnesses() -> None:
    job = week.Job(30, preferred_starts=((360, 720),), forbidden=((1080, 1440),))
    plan = week.Week((week.Day((705, 1110)),), (job,))
    assert week.audit(plan, (705,)).missed == 0
    assert week.audit(plan, (720,)).missed == 1
    assert week.audit(plan, (1050,)).missed == 1
    assert week.solve(plan).options[0].missed == 0
    with pytest.raises(ValueError, match="Unverified schedule"):
        week.audit(plan, (1051,))
    late = replace(plan, days=(week.Day((1065, 1095)),))
    assert week.solve(late).status == "impossible"
    assert week.solve(replace(late, jobs=(replace(job, forbidden=()),))).options[0].missed == 1
    assert week.solve(replace(plan, days=(week.Day((1050, 1080)),))).status == "optimal"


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


def test_conditional_week_keeps_target_even_at_the_cost_of_optional_work() -> None:
    w = week.Week(
        (week.Day((540, 660)),),
        (week.Job(60, original=540), week.Job(60, only=(540, 600), priority=10)),
    )
    assert week.solve(w).options[0].starts == (600, 540)
    result = week.solve_if_needed(w, 0, seconds=1)
    assert result.options == (week.audit(w, (540, None)),)
    required = replace(w, jobs=(w.jobs[0], replace(w.jobs[1], priority=None)))
    moved = week.solve_if_needed(required, 0, seconds=1)
    assert moved.options == (week.audit(required, (600, 540)),)
    assert week.necessity(required, moved.options[0], 0, complete=True, seconds=1) == "necessary"
    assert week.solve_if_needed(required, 0, seconds=1e-10).status == "timeout"
    narrowed = replace(w, jobs=(replace(w.jobs[0], only=(600, 660)), w.jobs[1]))
    assert week.solve_if_needed(narrowed, 0, seconds=1).status == "invalid"


def test_saved_duration_request_never_implies_a_move_or_repetition() -> None:
    today = datetime(2090, 3, 7, tzinfo=ZoneInfo(ZONE)).date()
    prefix = "Organizza da domani per 5 giorni dalle 9 alle 11: "
    for task in ("Inglese", "Inglese con la durata preferita", "English with preferred duration"):
        (item,) = parse(prefix + task, today).items
        assert item.minutes == 0
        assert not item.source
        assert not item.event
    assert parse(prefix + "Inglese 20 minuti", today).items[0].minutes == 20
    for invalid in (
        "evento Inglese",
        "Inglese ogni giorno",
        "sposta Inglese",
        "Inglese per 0 minuti",
    ):
        with pytest.raises(ValueError, match=r"title|duration"):
            parse(prefix + invalid, today)


def test_conditional_move_requires_one_unambiguous_existing_target() -> None:
    today = datetime(2090, 3, 7, tzinfo=ZoneInfo(ZONE)).date()
    prefix = "Organizza oggi dalle 9 alle 11: Palestra 60 minuti"
    move = ", sposta Inglese di oggi solo se necessario"
    assert parse(prefix, today).protected_move is None
    assert parse(prefix + move, today).protected_move == 1
    en = "Simulate plan today from 9 to 11: move English on today only if strictly needed"
    assert parse(en, today).protected_move == 0
    assert not parse(en, today).items[0].single_instance
    assert parse(en.replace("move ", "move only "), today).items[0].single_instance
    with pytest.raises(ValueError, match="single instance"):
        parse(prefix + ", sposta solo Inglese di oggi", today)
    for extra in (" solo se necessario", move * 2, move + " solo se necessario", move + " x 2"):
        with pytest.raises(ValueError, match=r"condition|title|move|scope"):
            parse(prefix + extra, today)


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


def test_any_change_target_and_precise_transformation_have_different_proofs() -> None:
    w = week.Week(
        (week.Day((607, 787)),),
        (week.Job(60, original=607), week.Job(60, original=667), week.Job(60, only=(607, 727))),
    )
    option = week.audit(w, (727, 667, 607))
    assert week.compare(w, option, complete=True, seconds=1).status == "necessary"
    alt = week.compare(w, option, target=0, complete=False, seconds=1)
    assert alt.status == "avoidable"
    assert alt.alternative == week.audit(w, (607, 727, 667))
    multi = week.Week(
        (week.Day((607, 787)),), (week.Job(60, original=607), week.Job(60, only=(607, 667)))
    )
    moved = week.audit(multi, (667, 607))
    assert week.necessity(multi, moved, 0, complete=True, seconds=1) == "necessary"
    different = week.compare(multi, moved, target=0, exact_move=True, complete=True, seconds=1)
    assert different.alternative
    assert different.alternative.starts[0] not in (607, 667)
    one = replace(multi, days=(week.Day((607, 727)),))
    with pytest.raises(ValueError, match="invalid witness"):
        week.compare(one, moved, target=0, exact_move=True, complete=True, seconds=1)
    assert (
        week.compare(
            one, week.audit(one, moved.starts), target=0, exact_move=True, complete=True, seconds=1
        ).status
        == "necessary"
    )


def test_transition_margin_and_optional_predecessor_cannot_be_ignored() -> None:
    day = week.Day((960, 1080), ((1050, 1110),))
    meeting = week.Job(60, only=(960, 1020))
    assert week.solve(week.Week((day,), (meeting,), gap=25)).status == "optimal"
    for gap in (40, 25 + 10):
        assert week.solve(week.Week((day,), (meeting,), gap=gap)).status == "impossible"
    optional = week.Week((day,), (week.Job(10, priority=1), week.Job(20, after=0)))
    with pytest.raises(ValueError, match="Unverified"):
        week.audit(optional, (None, 995))
