"""Bounded CP-SAT selection keeps solver outcomes distinct."""

import pytest

from dante.modules.temporal.plan_candidate_solver import select_nearby_indices


def test_nearest_distinct_stable_tie_break() -> None:
    allowed = tuple(index for index in range(97) if index != 48)
    assert select_nearby_indices(allowed).indices == (47, 49, 46)
    assert select_nearby_indices(allowed).indices == (47, 49, 46)
    assert select_nearby_indices(allowed).status == "OPTIMAL"


def test_empty_model_is_infeasible_only_with_no_allowed_slot() -> None:
    assert select_nearby_indices(()).status == "INFEASIBLE"
    assert select_nearby_indices((52,)).indices == (52,)
    assert select_nearby_indices((52,)).status == "OPTIMAL"


@pytest.mark.parametrize("allowed", [(49, 48), (48, 48), (-1,), (97,)])
def test_reject_invalid_grid(allowed: tuple[int, ...]) -> None:
    with pytest.raises(ValueError, match="Candidate grid indices are invalid"):
        select_nearby_indices(allowed)


def test_joint_search_keeps_the_fourth_slot_and_audits_minutes() -> None:
    from dante.modules.temporal.week_solver import Day, Job, Week, audit, solve

    w = Week((Day((541, 661)),), (Job(30), Job(90, only=(541, 631))))
    answer = solve(w)
    assert answer.status == "optimal"
    assert answer.options[0].starts == (631, 541)
    for proposal in ((541, 541), (630, 541), (632, 541), (631, None)):
        with pytest.raises(ValueError, match="Unverified schedule"):
            audit(w, proposal)


def test_compare_stability_and_balance_without_dropping_a_priority() -> None:
    from dante.modules.temporal.week_solver import Day, Job, Week, solve

    w = Week(
        (Day((540, 660), ((480, 510), (490, 530))), Day((540, 660))),
        (
            Job(60, original=540),
            Job(60, priority=2, allowed=(0,)),
            Job(70, priority=1, allowed=(0,)),
        ),
    )
    result = solve(w)
    assert result.compared
    stable, balanced = result.options
    assert stable.covered == balanced.covered == (1, 0)
    assert stable.moves == 0
    assert balanced.moves == 1
    assert stable.loads == (170, 0)
    assert balanced.loads == (110, 60)


def test_day_capacity_rest_recovery_and_precedence() -> None:
    from dataclasses import replace

    from dante.modules.temporal.week_solver import Day, Job, Week, solve

    day = Day((600, 720))
    w = Week(
        (day, day, day),
        (
            Job(45, recovery="A"),
            Job(45, recovery="A", after=0),
            Job(60, focused=True, allowed=(0,), after=0),
        ),
        gap=15,
        free_days=1,
    )
    assert solve(w).options[0].starts == (600, 3480, 660)
    for variant in (
        replace(w, gap=16),
        replace(w, days=(day, day)),
        replace(w, rest=16),
        replace(w, limit=104),
        replace(w, days=(replace(day, focus_used=1), day, day), focus_limit=1),
    ):
        assert solve(variant).status == "impossible"
    fragmented = Week((Day((0, 120), ((30, 60), (90, 120))),), (Job(10),), rest=40)
    assert solve(fragmented).status == "impossible"
    assert solve(replace(fragmented, rest=30)).status == "optimal"
    assert solve(w, seconds=1e-10).status == "timeout"
    with pytest.raises(ValueError, match="Invalid planning envelope"):
        solve(replace(w, days=(day,) * 8))


def test_joint_optimum_matches_an_independent_exhaustive_search() -> None:
    from itertools import product

    from dante.modules.temporal.week_solver import Day, Job, Week, solve

    for size, gap in product(range(4, 10), range(3)):
        w = Week((Day((0, size)),), (Job(3, prefer=(2, 6)), Job(2, priority=1)), gap=gap)
        scores = [
            (int(y is None), int(x < 2 or x + 3 > 6), x + (y or 0))
            for x in range(size - 2)
            for y in [None, *range(size - 1)]
            if y is None or x + 3 + gap <= y or y + 2 + gap <= x
        ]
        result = solve(w).options[0]
        assert (1 - result.covered[0], result.missed, sum(t or 0 for t in result.starts)) == min(
            scores
        )


def test_equivalent_slots_do_not_make_referenced_jobs_interchangeable() -> None:
    from dante.modules.temporal.week_solver import Day, Job, Week, solve

    w = Week((Day((600, 690)),), (Job(30), Job(30), Job(30, only=(630, 660), after=1)))
    assert solve(w).options[0].starts == (660, 600, 630)
    repeated = Week((Day((540, 720)),) * 2, (Job(60), Job(60)))
    balanced, compact = solve(repeated).options
    assert balanced.loads == (60, 60)
    assert compact.loads == (120, 0)


@pytest.mark.parametrize("invalid", [False, True])
def test_interrupted_and_invalid_search_are_distinct_even_at_deadline(
    monkeypatch: pytest.MonkeyPatch, invalid: bool
) -> None:
    from ortools.sat.python import cp_model as cp

    from dante.modules.temporal import week_solver as week

    original = cp.CpSolver.solve
    clock = 0.0
    observed: list[cp.CpSolverStatus] = []

    def interrupted(self: cp.CpSolver, model: cp.CpModel) -> cp.CpSolverStatus:
        nonlocal clock
        # Run OR-Tools itself with an invalid model or a zero search budget.
        if invalid:
            model.new_int_var(2, 1, "empty_domain")
        else:
            self.parameters.max_time_in_seconds = 0
        result = original(self, model)
        observed.append(result)
        clock += 4
        return result

    monkeypatch.setattr(cp.CpSolver, "solve", interrupted)
    monkeypatch.setattr(week, "monotonic", lambda: clock)
    grid = select_nearby_indices((1, 42))
    joint = week.solve(week.Week((week.Day((480, 600)),), (week.Job(40),)))
    assert observed == [cp.MODEL_INVALID if invalid else cp.UNKNOWN] * 2
    assert grid.status == ("MODEL_INVALID" if invalid else "UNKNOWN")
    assert joint.status == ("invalid" if invalid else "timeout")
    assert not grid.indices
    assert not joint.options
