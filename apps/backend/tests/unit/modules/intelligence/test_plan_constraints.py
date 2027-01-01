"""Cross-check finite planning against independent minute schedules and owner boundaries."""

from dataclasses import replace
from datetime import date
from itertools import permutations, product
from uuid import uuid7

import pytest

from dante.modules.chat.week import Snapshot, commands, verified_options
from dante.modules.intelligence.application.week_intent import parse
from dante.modules.temporal import week_solver as ws
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.modules.temporal.plan_constraints import (
    CivilOccupancy,
    Itinerary,
    Reservation,
    Resource,
    Stop,
    Transfer,
)


def itinerary(sites: tuple[str, ...], fixed: tuple[Stop, ...], *legs: Transfer) -> Itinerary:
    # Each unspecified pair in this fixture is a known zero-minute walk.
    pairs = {(a, b) for a, b in permutations((*sites, *(s.site for s in fixed)), 2)}
    costs = {(leg.origin, leg.destination): leg for leg in legs}
    return Itinerary(
        "route/1",
        sites,
        fixed,
        tuple(costs.get((a, b), Transfer(a, b, ((-500, 0),))) for a, b in sorted(pairs)),
    )


@pytest.mark.parametrize("start", [0, 607, 960, 1319])
@pytest.mark.parametrize(
    ("minutes", "buffer", "fits"), [(0, 0, True), (25, 5, True), (25, 6, False), (40, 0, False)]
)
def test_transfer_to_real_neighbor_includes_buffer(
    start: int, minutes: int, buffer: int, fits: bool
) -> None:
    end = start + 60
    stop = Stop(end + 30, end + 60, "B")
    route = itinerary(("A",), (stop,), Transfer("A", "B", ((0, minutes),), buffer))
    w = ws.Week((ws.Day((start, end), ((stop.start, stop.end),)),), (ws.Job(60),), route=route)
    if fits:
        assert ws.solve(w).options == (ws.audit(w, (start,)),)
    else:
        assert ws.solve(w).status == "impossible"
        with pytest.raises(ValueError, match="transfer"):
            ws.audit(w, (start,))


def test_absent_optional_stop_changes_the_actual_transfer_pair() -> None:
    route = itinerary(
        ("A", "B", "C"),
        (),
        Transfer("A", "C", ((0, 40),)),
        Transfer("A", "B", ((0, 5),)),
        Transfer("B", "C", ((0, 5),)),
    )
    jobs = (
        ws.Job(20, only=(0, 20)),
        ws.Job(10, priority=1, only=(25, 35)),
        ws.Job(20, only=(40, 60)),
    )
    w = ws.Week((ws.Day((0, 60)),), jobs, route=route)
    assert ws.solve(w).options == (ws.audit(w, (0, 25, 40)),)
    with pytest.raises(ValueError, match="transfer"):
        ws.audit(w, (0, None, 40))
    assert (
        ws.solve(replace(w, jobs=(jobs[0], replace(jobs[1], allowed=()), jobs[2]))).status
        == "impossible"
    )


def test_departure_threshold_and_edge_neighbors_across_days() -> None:
    route = itinerary(
        ("A", "B"),
        (Stop(-40, -20, "X"), Stop(2880, 2890, "Y")),
        Transfer("X", "A", ((-20, 20),)),
        Transfer("A", "B", ((-20, 80), (1440, 3))),
        Transfer("B", "Y", ((-20, 1417),)),
    )
    w = ws.Week(
        (ws.Day((1400, 1440)), ws.Day((0, 40))),
        (ws.Job(20, allowed=(0,)), ws.Job(20, allowed=(1,))),
        route=route,
    )
    assert ws.solve(w).options == (ws.audit(w, (1420, 1443)),)
    for proposal in ((1419, 1443), (1420, 1442), (1420, 1444)):
        with pytest.raises(ValueError, match="transfer"):
            ws.audit(w, proposal)
    with pytest.raises(ValueError, match="transfer inventory"):
        ws.solve(replace(w, route=replace(route, transfers=route.transfers[:-1])))
    with pytest.raises(ValueError, match="departure bands"):
        ws.solve(
            replace(
                w,
                route=replace(
                    route,
                    transfers=(replace(route.transfers[0], bands=((0, 1),)), *route.transfers[1:]),
                ),
            )
        )
    with pytest.raises(ValueError, match="Unmatched"):
        ws.solve(replace(w, days=(ws.Day((1400, 1440), ((1, 10),)), w.days[1])))


def test_adjacency_requires_transfer_only_if_requested() -> None:
    jobs = (ws.Job(10, only=(1010, 1020)), ws.Job(10, only=(1020, 1030)))
    w = ws.Week((ws.Day((1010, 1030)),), jobs)
    assert ws.solve(w).status == "optimal"
    route = itinerary(("A", "B"), (), Transfer("A", "B", ((0, 15),)))
    assert ws.solve(replace(w, route=route)).status == "impossible"


def test_optional_preparation_and_dependency_exist_only_for_present_jobs() -> None:
    jobs = (ws.Job(25, preparation=5), ws.Job(15, preparation=5, after=0, priority=1))
    w = ws.Week((ws.Day((540, 589)),), jobs)
    (only,) = ws.solve(w).options
    assert only.starts == (540, None)
    assert only.loads == (30,)
    assert only.free == (19,)
    assert only.preparations == ((0, 540, 545),)
    assert not only.dependencies
    for stale in (
        replace(only, dependencies=((0, 1),)),
        replace(only, preparations=(*only.preparations, (1, 570, 575))),
    ):
        with pytest.raises(ValueError, match="invalid witness"):
            ws.compare(w, stale, complete=True, seconds=1)
    extended = replace(w, days=(ws.Day((540, 590)),))
    (both,) = ws.solve(extended).options
    assert both.starts == (540, 570)
    assert both.dependencies == ((0, 1),)
    assert both.loads == (50,)
    assert both.preparations == ((0, 540, 545), (1, 570, 575))
    with pytest.raises(ValueError, match="Unverified schedule"):
        ws.audit(extended, (540, 565))


def test_parallel_resource_limits_intersect_and_respect_earlier_reservations() -> None:
    rooms = Resource(
        "room", 4, (2, 0), (Reservation(-30, 20, 1), Reservation(-1, 15, 2), Reservation(15, 30, 1))
    )
    seats = Resource("seat", 1, (1, 0), (Reservation(0, 16, 1),))
    w = ws.Week(
        (ws.Day((0, 26)),), (ws.Job(8, preparation=2), ws.Job(10)), resources=(rooms, seats)
    )
    assert ws.solve(w).options == (ws.audit(w, (16, 0)),)
    with pytest.raises(ValueError, match="capacity"):
        ws.audit(w, (15, 0))
    assert ws.solve(replace(w, resources=(rooms,))).options == (
        ws.audit(replace(w, resources=(rooms,)), (15, 0)),
    )
    assert (
        ws.solve(replace(w, resources=(replace(rooms, capacity=3), seats))).status == "impossible"
    )
    for invalid in (
        replace(rooms, capacity=2),
        replace(rooms, demand=(1,)),
        replace(rooms, demand=(-1, 0)),
    ):
        with pytest.raises(ValueError, match="resource"):
            ws.solve(replace(w, resources=(invalid,)))


def test_nonblocking_civil_label_keeps_clock_occupancy_and_missing_policy_is_invalid() -> None:
    day = ws.Day((0, 60), ((0, 15),), civil=(CivilOccupancy("confirmed", False),))
    w = ws.Week((day,), (ws.Job(45),))
    assert ws.solve(w).options == (ws.audit(w, (15,)),)
    assert ws.solve(replace(w, days=(replace(day, civil=()),))).options == ws.solve(w).options
    busy = replace(day, civil=(*day.civil, CivilOccupancy("other", True)))
    assert ws.solve(replace(w, days=(busy,))).status == "impossible"
    with pytest.raises(ValueError, match="civil occupancy"):
        ws.solve(replace(w, days=(replace(day, civil=(CivilOccupancy("", False),)),)))


def test_exact_signature_includes_identity_and_absence_and_proofs_require_complete_scope() -> None:
    jobs = (ws.Job(30), ws.Job(30))
    w = ws.Week((ws.Day((0, 60)),), jobs)
    first = ws.audit(w, (0, 30))
    other = ws.prove_bound(w, first, claim="unique", complete=True, seconds=1)
    assert other.alternative == ws.audit(w, (30, 0))
    one = replace(w, jobs=(jobs[0], replace(jobs[1], after=0)))
    for complete, seconds, status in [
        (True, 1, "necessary"),
        (False, 1, "unknown"),
        (True, 1e-10, "unknown"),
    ]:
        result = ws.prove_bound(
            one, ws.audit(one, (0, 30)), claim="unique", complete=complete, seconds=seconds
        )
        assert result.status == status
    optional = replace(w, jobs=(ws.Job(60, priority=1),), route=itinerary(("A",), ()))
    assert ws.prove_bound(
        optional, ws.audit(optional, (0,)), claim="unique", complete=True, seconds=1
    ).alternative == ws.audit(optional, (None,))
    assert ws.prove_bound(
        optional, ws.audit(optional, (None,)), claim="unique", complete=True, seconds=1
    ).alternative == ws.audit(optional, (0,))


def test_minimum_changes_does_not_identify_which_calendar_entry_must_move() -> None:
    w = ws.Week(
        (ws.Day((0, 90)),),
        (ws.Job(30, original=0), ws.Job(30, original=30), ws.Job(30, only=(0, 60))),
    )
    two = ws.audit(w, (30, 60, 0))
    result = ws.prove_bound(w, two, claim="minimum_moves", complete=False, seconds=1)
    assert result.alternative
    assert result.alternative.moves == 1
    best = result.alternative
    assert (
        ws.prove_bound(w, best, claim="minimum_moves", complete=True, seconds=1).status
        == "necessary"
    )
    for i in range(2):
        assert ws.necessity(w, best, i, complete=True, seconds=1) == "avoidable"


def test_extended_simulation_cannot_become_a_home_command() -> None:
    req = parse(
        "Organizza da domani per 2 giorni dalle 9 alle 12: Ceramica 45 minuti", date(2027, 1, 1)
    )
    day = ws.Day(req.window)
    w = ws.Week((day, day), (ws.Job(45, preparation=10),))
    snap = Snapshot(req, w, "snapshot", None)
    option = ws.audit(w, (540,))
    with pytest.raises(ValueError, match="invalid preview"):
        verified_options(snap, (option,), uuid7(), 1)
    with pytest.raises(ProtectedPlanError):
        commands(snap, option)


def test_complete_minute_enumeration_varies_route_capacity_and_preparation_together() -> None:
    for size, prep, travel, cut in product((4, 6, 8), (0, 1), (0, 2), (0, 3)):
        schedule = itinerary(
            ("A", "B"), (), Transfer("A", "B", ((0, travel),)), Transfer("B", "A", ((0, 1),))
        )
        demand = Resource("asset", 1, (1, 0), (Reservation(-1, cut, 1),))
        w = ws.Week(
            (ws.Day((0, size)),),
            (ws.Job(2, preparation=prep), ws.Job(2)),
            resources=(demand,),
            route=schedule,
        )
        feasible = [
            (x, y)
            for x in range(cut, size - 1 - prep)
            for y in range(size - 1)
            if x + 2 + prep + travel <= y or y + 3 <= x
        ]
        result = ws.solve(w)
        if feasible:
            assert result.options[0].starts in feasible
            assert sum(t for t in result.options[0].starts if t is not None) == min(
                map(sum, feasible)
            )
        else:
            assert result.status == "impossible"


def test_schedule_repair_trials_keep_real_protections_and_count_false_negatives() -> None:
    """Replay with pytest --log-cli-level=INFO for per-case metrics. Oracle does not call CP-SAT."""
    import json
    import logging

    from dante.modules.temporal.week_repair import compare_repairs

    trials = []
    for size, delay, pinned in product(range(8, 13), (0, 1, 2), (False, True)):
        # A protected preparation at the left edge, a second existing job at
        # minute 3, then a requirement for precisely its former slot. The
        # adjacent day has an exception and a lower-priority dependent task.
        jobs = (
            ws.Job(
                2, preparation=1, original=0, only=(0, 3) if pinned else (0, size), allowed=(0,)
            ),
            ws.Job(3, original=3, allowed=(0,)),
            ws.Job(3, only=(3, 6), allowed=(0,)),
            ws.Job(2, after=2, priority=4, allowed=(1,)),
        )
        room = Resource("shared", 1, (0, 1, 0, 1), (Reservation(6, 6 + delay, 1),) if delay else ())
        w = ws.Week((ws.Day((0, size)), ws.Day((0, 5), ((0, 3),))), jobs, resources=(room,))
        # Count alternatives and minimize moved identities, displacement and
        # last-resort tie-break. All optimal plans include the fourth task.
        oracle = {
            (x, y, 3, 1443): (int(x != 0) + int(y != 3), abs(x) + abs(y - 3), x + y)
            for x in range(size - 2)
            for y in range(size - 2)
            if (not pinned or x == 0)
            and (x == 0 or x >= 6)
            and (y == 0 or y >= 6 + delay)
            and abs(x - y) >= 3
        }
        optimum = min(oracle.values(), default=None)
        result = compare_repairs(w, (frozenset({0, 1}), frozenset({0})), complete=True, seconds=1)
        assert result.local.status == "unknown"
        assert not result.local.proven
        assert result.progressive.explored == (frozenset({0, 1}), frozenset({0}), frozenset())
        assert result.direct.explored == (frozenset(),)
        for label, trial in (
            ("local", result.local),
            ("progressive", result.progressive),
            ("direct", result.direct),
        ):
            witness = trial.option
            # The minute oracle also binds identities. An equal score is not
            # evidence that a different placement satisfies the constraints.
            trials.append(
                {
                    "strategy": label,
                    "rank_complete_solutions": len(oracle),
                    "size": size,
                    "delay": delay,
                    "pinned": pinned,
                    "status": trial.status,
                    "false_impossible": bool(oracle) and trial.status == "impossible",
                    "illegal": bool(witness and witness.starts not in oracle),
                    "avoidable_moves": witness.moves - optimum[0] if witness and optimum else None,
                    "affected_people": int(witness.moves > 0) if witness else None,
                    "priority_covered": witness.covered if witness else None,
                    "moves": witness.moves if witness else None,
                    "shift": witness.shift if witness else None,
                    "first": trial.first_verified_seconds,
                    "levels": len(trial.proven),
                }
            )
            if label == "local":
                continue
            if not oracle:
                assert trial.status == "impossible"
                assert not witness
                continue
            assert trial.status == "optimal"
            assert trial.first_verified_seconds is not None
            assert 0 <= trial.first_verified_seconds < result.seconds
            assert trial.proven == ("rank:4", "moves", "shift", "missed", "peak", "empty", "starts")
            assert witness
            assert witness == ws.audit(w, witness.starts)
            assert witness.starts[2:] == (3, 1443)
            assert witness.covered == (1,)
            assert (
                witness.moves,
                witness.shift,
                sum(n for n in witness.starts[:2] if n is not None),
            ) == optimum
            if pinned:
                assert witness.starts[0] == 0
                assert witness.preparations == ((0, 0, 1),)
    assert len(trials) == 90
    assert not any(t["false_impossible"] or t["illegal"] or t["avoidable_moves"] for t in trials)
    logging.getLogger(__name__).info("weekly comparison %s", json.dumps(trials))


def test_counterexample_to_a_required_move_after_reopening_only_the_other_job() -> None:
    from dante.modules.temporal.week_repair import compare_repairs

    jobs = (ws.Job(30, original=480), ws.Job(30, original=510), ws.Job(30, only=(480, 540)))
    w = ws.Week((ws.Day((480, 570)),), jobs)
    frozen = (frozenset({0, 1}), frozenset({0}))
    restricted = compare_repairs(w, frozen, complete=True, seconds=1)
    assert restricted.local.status == "unknown"
    proposed = ws.audit(w, (540, 510, 480))
    disproof = ws.compare(w, proposed, target=0, complete=True, seconds=1)
    assert disproof.status == "avoidable"
    assert disproof.alternative == ws.audit(w, (480, 540, 510))
    protected = replace(w, jobs=(replace(jobs[0], only=(480, 510)), *jobs[1:]))
    guarded = compare_repairs(protected, frozen, complete=True, seconds=1)
    assert guarded.local.status == "unknown"
    assert guarded.progressive.option == guarded.direct.option == disproof.alternative
    for invalid in ((), frozen[::-1], (frozenset({2}),), frozen * 2):
        with pytest.raises(ValueError, match="Invalid"):
            compare_repairs(w, invalid, complete=True, seconds=1)


def test_limited_repairs_do_not_upgrade_local_coverage_or_reset_the_clock() -> None:
    from dante.modules.temporal.week_repair import compare_repairs

    w = ws.Week((ws.Day((1, 61)),), (ws.Job(30, original=1), ws.Job(30)))
    bounds = (frozenset({0}),)
    answer = compare_repairs(w, bounds, complete=False, seconds=1)
    for trial in (answer.local, answer.progressive, answer.direct):
        assert trial.status == "feasible"
        assert trial.option == ws.audit(w, (1, 31))
        assert not trial.proven
    impossible = replace(w, days=(ws.Day((1, 60)),))
    for plan, seconds in ((impossible, 1), (w, 1e-10)):
        trial_set = compare_repairs(plan, bounds, complete=False, seconds=seconds)
        for trial in (trial_set.local, trial_set.progressive, trial_set.direct):
            assert trial.status == "unknown"
            assert trial.option is None
            assert not trial.proven


def test_weekly_comparison_with_shared_calendar_and_ten_interdependent_jobs() -> None:
    """Seven civil days. Only one of the baseline appointments must change."""
    import json
    import logging

    from dante.modules.temporal.week_repair import compare_repairs

    for blocked_day, initial, travel in product((1, 3, 5), (510, 627), (0, 9)):
        days = tuple(
            ws.Day(
                (initial, initial + 150),
                ((initial + 90, initial + 110),) if d == blocked_day else (),
            )
            for d in range(7)
        )
        fixed = Stop(blocked_day * ws.DAY + initial + 90, blocked_day * ws.DAY + initial + 110, "E")
        baseline = tuple(
            ws.Job(25, original=d * ws.DAY + initial, allowed=(d,), preparation=5) for d in range(7)
        )
        jobs = (
            *baseline,
            ws.Job(30, allowed=(blocked_day,), only=(initial, initial + 30)),
            ws.Job(30, after=7, allowed=(blocked_day + 1,), priority=7),
            ws.Job(25, after=8, allowed=(6,), priority=1),
        )
        route = itinerary(
            (*("B",) * 7, "A", "B", "B"), (fixed,), Transfer("A", "B", ((0, travel),))
        )
        start = fixed.start - 60
        w = ws.Week(
            days,
            jobs,
            route=route,
            resources=(
                Resource(
                    "trainer",
                    2,
                    (1,) * 10,
                    (Reservation(start, start + 4, 2), Reservation(start + 4, start + 60, 1)),
                ),
            ),
        )
        locked = frozenset(range(7))
        result = compare_repairs(w, (locked, locked - {blocked_day}), complete=True, seconds=2)
        assert result.local.status == "unknown"
        for label, trial in (("progressive", result.progressive), ("direct", result.direct)):
            assert trial.status == "optimal"
            chosen = trial.option
            assert chosen
            assert chosen == ws.audit(w, chosen.starts)
            assert chosen.covered == (1, 1)
            assert chosen.moves == 1
            # Earliest free minute after the new task, the reservation and the trip.
            assert chosen.shift == 30 + max(4, travel)
            assert chosen.starts[blocked_day] == start + max(4, travel)
            assert chosen.starts[7] == start - 30
            assert len(chosen.preparations) == 7
            assert ws.necessity(w, chosen, blocked_day, complete=True, seconds=1) == "necessary"
            logging.getLogger(__name__).info(
                "full week %s",
                json.dumps(
                    {
                        "strategy": label,
                        "first": trial.first_verified_seconds,
                        "moves": chosen.moves,
                        "shift": chosen.shift,
                        "levels": len(trial.proven),
                        "day": blocked_day,
                        "start": initial,
                        "travel": travel,
                    }
                ),
            )


def test_deadline_inside_transfer_compilation_discards_partial_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.temporal import plan_constraints

    w = ws.Week((ws.Day((10, 20)),), (ws.Job(5), ws.Job(5)), route=itinerary(("A", "B"), ()))
    monkeypatch.setattr(plan_constraints, "monotonic", lambda: float("inf"))
    assert ws.solve(w).status == "timeout"
    assert (
        ws.prove_bound(w, ws.audit(w, (10, 15)), claim="unique", complete=True, seconds=1).status
        == "unknown"
    )


def test_changed_job_reopens_only_linked_layers_before_global_proof() -> None:
    from dante.modules.temporal.week_repair import repair_changed

    days = (ws.Day((480, 600)),) * 5
    jobs = (
        ws.Job(30, original=480, allowed=(0,)),
        ws.Job(30, original=1920, allowed=(1,), after=0),
        ws.Job(30, original=3360, allowed=(2,)),
        ws.Job(30, original=4800, allowed=(3,)),
        ws.Job(30, original=6240, allowed=(4,)),
        ws.Job(30, only=(480, 510), allowed=(0,)),
    )
    resources = (Resource("place", 1, (0, 1, 1, 0, 0, 0)),)
    plan = ws.Week(days, jobs, resources=resources)
    seed = frozenset({5})
    trial = repair_changed(plan, seed, complete=True, seconds=1)
    assert trial.explored == tuple(
        map(frozenset, ((0, 1, 2, 3, 4), (1, 2, 3, 4), (2, 3, 4), (3, 4), ()))
    )
    assert trial.option == ws.audit(plan, (510, 1920, 3360, 4800, 6240, 480))
    assert trial.status == "optimal"
    partial = repair_changed(plan, seed, complete=False, seconds=1)
    assert partial.status == "feasible"
    assert not partial.proven
    disconnected = repair_changed(replace(plan, resources=()), seed, complete=True, seconds=1)
    assert disconnected.explored == (*trial.explored[:3], frozenset())
    assert disconnected.option == trial.option
    changed = replace(plan, route=itinerary(("A",) * 6, ()))
    assert repair_changed(changed, seed, complete=True, seconds=1).explored == (
        trial.explored[0],
        frozenset(),
    )
    for bad in (frozenset(), frozenset({-1}), frozenset({6})):
        with pytest.raises(ValueError, match="change set"):
            repair_changed(plan, bad, complete=True, seconds=1)


def test_dependency_expansion_obeys_recovery_and_never_relaxes_real_constraints() -> None:
    from dante.modules.temporal.week_repair import repair_changed

    days = (ws.Day((0, 60)),) * 4
    first = ws.Job(30, original=0, allowed=(0,), recovery="team")
    second = ws.Job(30, original=1440, allowed=(1, 2), recovery="team")
    last = ws.Job(30, original=4320, allowed=(3,))
    w = ws.Week(days, (first, second, last))
    result = repair_changed(w, frozenset({0}), complete=True, seconds=1)
    assert result.explored == (frozenset({1, 2}), frozenset({2}), frozenset())
    assert result.option == ws.audit(w, (0, 2880, 4320))
    fixed = replace(w, jobs=(first, replace(second, allowed=(1,)), last))
    assert repair_changed(fixed, frozenset({0}), complete=True, seconds=1).status == "impossible"
    assert repair_changed(fixed, frozenset({0}), complete=False, seconds=1).status == "unknown"
    late = repair_changed(w, frozenset({0}), complete=True, seconds=1e-10)
    assert late.status == "unknown"
    assert not late.explored


def test_weekly_compilation_cannot_weaken_a_clause_even_if_a_solution_survives() -> None:
    req = parse(
        "Plan from tomorrow for 2 days from 9 to 12: Studio 30 minutes, Lab 45 minutes optional priority 3 only 9-11 after 1 focus nonconsecutive by 2027-01-02, gap 5 minutes, rest 15 minutes, max 120 minutes per day, focus 2 per day",
        date(2027, 1, 1),
    )
    first = ws.Job(30)
    second = ws.Job(
        45, priority=3, only=(540, 660), after=0, focused=True, recovery="lab", allowed=(0,)
    )
    plan = ws.Week(
        (ws.Day(req.window),) * 2, (first, second), gap=5, rest=15, limit=120, focus_limit=2
    )
    snap = Snapshot(req, plan, "baseline", None)
    starts = (540, 580)
    item = ws.audit(plan, starts)
    assert verified_options(snap, (item,), uuid7(), 1) == (item,)
    for other in (
        replace(plan, gap=0),
        replace(plan, rest=0),
        replace(plan, limit=300),
        replace(plan, focus_limit=10),
        replace(plan, days=(ws.Day((480, 720)), plan.days[1])),
        replace(plan, days=(plan.days[0], ws.Day(req.window, ((720, 780),)))),
        *(
            replace(plan, jobs=(first, changed_job))
            for changed_job in (
                replace(second, priority=2),
                replace(second, only=(0, 1440)),
                replace(second, minutes=40),
                replace(second, after=None),
                replace(second, focused=False),
                replace(second, recovery=""),
                replace(second, allowed=None),
                replace(second, prefer=(540, 600)),
            )
        ),
    ):
        changed = replace(snap, week=other)
        candidate = ws.audit(other, starts)
        with pytest.raises(ValueError, match="clause"):
            verified_options(changed, (candidate,), uuid7(), 1)
        with pytest.raises(ProtectedPlanError):
            commands(changed, candidate)


def test_unproven_civil_inputs_never_change_a_weekly_proposal() -> None:
    req = parse("Plan from tomorrow for 2 days from 9 to 12: Lab 30 minutes", date(2027, 1, 1))
    for job in (
        ws.Job(30, forbidden=((1080, 1440),)),
        ws.Job(30, preferred_starts=(None, (360, 720))),
    ):
        model = ws.Week((ws.Day(req.window),) * 2, (job,))
        snap = Snapshot(req, model, "base", None)
        feasible = ws.audit(model, (540,))
        with pytest.raises(ValueError, match="clause"):
            verified_options(snap, (feasible,), uuid7(), 1)
        with pytest.raises(ProtectedPlanError):
            commands(snap, feasible)


def test_weekly_move_requires_the_whole_original_placement() -> None:
    req = parse(
        "Plan from tomorrow for 2 days from 9 to 16: move Studio on 2027-01-02", date(2027, 1, 1)
    )
    job = ws.Job(45, original=600)
    week = ws.Week((ws.Day(req.window),) * 2, (job,))
    schedule = uuid7()
    snap = Snapshot(req, week, "base", schedule, inventory=((schedule, uuid7(), 0, 600, 645),))
    candidate = ws.audit(week, (700,))
    assert len(commands(snap, candidate)) == 1
    for altered in (replace(job, original=601), replace(job, minutes=44)):
        model = replace(week, jobs=(altered,))
        other = replace(snap, week=model)
        with pytest.raises(ProtectedPlanError):
            commands(other, ws.audit(model, (700,)))


def test_split_work_checks_every_minute_for_capacity_and_real_transfer_neighbors() -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.temporal import course_plan as plan
    from dante.modules.temporal.availability import Window

    minute = timedelta(minutes=1)
    start = datetime(2027, 2, 9, 10, tzinfo=UTC)
    for width, prep, cut, threshold, extra in product((5, 7), (0, 1), (1, 3), (4, 7), (0, 2)):
        slot = Window(start, start + width * minute)
        base = plan.Problem(
            uuid7(), uuid7(), uuid7(), uuid7(), "UTC", (slot,), 2, 1, 3, prep, complete=True
        )
        rooms = Resource("room", 3, (2,), (Reservation(-1, cut, 2), Reservation(cut, width, 1)))
        route = itinerary(
            ("desk",),
            (Stop(-8, -1, "road"), Stop(width, width + 2, "next")),
            Transfer("road", "desk", ((-1, 2),), buffer=1),
            Transfer("desk", "next", ((-1, extra), (threshold, 0))),
        )
        supply = plan.Supply(
            base.owner, base.calendar, base.method, uuid7(), base.slots, (rooms,), route
        )
        request = replace(base, supply=supply)
        valid = set()
        for i in range(width):
            end = i + prep + 2
            row = plan.Sitting(
                0, start + i * minute, start + (i + prep) * minute, start + end * minute
            )
            if i >= max(2, cut) and end + (extra if end < threshold else 0) <= width:
                valid.add(i)
                assert plan.verify(request, (row,)).active == 2
            else:
                with pytest.raises(ValueError, match=r"capacity|transfer|placement"):
                    plan.verify(request, (row,))
        result = plan.solve(request, seconds=1)
        if not valid:
            assert result.status == "impossible"
            assert plan.solve(replace(request, complete=False), seconds=1).status == "unknown"
            continue
        assert result.status == "optimal"
        assert result.witness
        assert (result.witness.sittings[0].start - start) // minute in valid
        assert plan.verified_return(request, result, None)
        assert not plan.verified_return(
            replace(request, supply=replace(supply, revision=uuid7())), result, None
        )


def test_split_proposal_respects_pins_grid_and_owner_scope_across_a_fold() -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.temporal import course_plan as plan
    from dante.modules.temporal.availability import Window

    start = datetime(2027, 10, 31, 0, 15, tzinfo=UTC)
    minute = timedelta(minutes=1)
    slot = Window(start, start + 120 * minute)
    base = plan.Problem(
        uuid7(), uuid7(), uuid7(), uuid7(), "Europe/Rome", (slot,), 30, 15, 45, 10, complete=True
    )
    supply = plan.Supply(
        base.owner,
        base.calendar,
        base.method,
        uuid7(),
        base.slots,
        (Resource("seat", 1, (1,), (Reservation(-60, 51, 1),)),),
    )
    filtered = replace(base, supply=supply)
    grid = plan.Neighborhood(starts=(start, start + 60 * minute))
    restricted = plan.repair(filtered, grid, seconds=1).result
    assert restricted.witness
    assert not restricted.proven
    assert restricted.restricted_to == grid
    assert restricted.witness.sittings[0].start == start + 60 * minute
    blocked = plan.Sitting(0, start, start + 10 * minute, start + 40 * minute)
    fixed = replace(filtered, fixed=(plan.Fixed(blocked, "owner"),))
    assert plan.solve(fixed, seconds=1).status == "impossible"
    for altered in (
        replace(supply, owner=uuid7()),
        replace(supply, method=uuid7()),
        replace(supply, calendar=uuid7()),
        replace(supply, slots=(Window(start, slot.end + minute),)),
    ):
        with pytest.raises(ValueError, match="supply"):
            replace(base, supply=altered)


def test_midnight_route_keeps_whole_stops_and_compares_day_intersections() -> None:
    route = itinerary(
        ("A",),
        (Stop(-15, 20, "X"), Stop(1420, 1470, "Y"), Stop(2840, 3000, "Z")),
        Transfer("Y", "A", ((0, 5),)),
    )
    w = ws.Week(
        (ws.Day((0, 1440), ((0, 20), (1420, 1440))), ws.Day((0, 1440), ((0, 30), (1400, 1440)))),
        (ws.Job(20, allowed=(1,)),),
        route=route,
    )
    assert ws.audit(w, (1475,))
    with pytest.raises(ValueError, match="transfer"):
        ws.audit(w, (1474,))
    with pytest.raises(ValueError, match="Unmatched"):
        ws.solve(replace(w, days=(w.days[0], replace(w.days[1], occupied=((0, 29), (1400, 1440))))))
    with pytest.raises(ValueError, match="mutable"):
        ws.solve(replace(w, jobs=(replace(w.jobs[0], allowed=[1]),)))  # type: ignore[arg-type]


def test_acceptance_reconstructs_both_positions_even_for_a_valid_selection() -> None:
    from dante.modules.chat.change_basis import Bundle, Step
    from dante.modules.chat.week import Choice, Proposal, review_choices

    req = parse("Plan from tomorrow for 2 days from 9 to 12: Studio 30 minutes", date(2027, 1, 1))
    w = ws.Week((ws.Day(req.window),) * 2, (ws.Job(30),))
    snap = Snapshot(req, w, "week", None)
    owner, actor, session = uuid7(), uuid7(), uuid7()

    def choice(start: int) -> Choice:
        (change,) = commands(snap, ws.audit(w, (start,)))
        step = Step(change=change, subject=None, stamp="basis", summary="review")
        return Choice(
            starts=(start,),
            bundle=Bundle(
                state="pending",
                owner=owner,
                actor=actor,
                session=session,
                revision=2,
                zone="UTC",
                steps=(step,),
            ),
        )

    a, b = choice(540), choice(1980)
    offer = Proposal(stamp="week", choices=(a, b))
    checked = review_choices(snap, offer, 2)
    assert tuple(option.starts for option in checked) == (a.starts, b.starts)
    for wrong in (
        a,
        b.model_copy(update={"starts": (1981,)}),
        b.model_copy(update={"bundle": a.bundle}),
        *(
            b.model_copy(update={"bundle": b.bundle.model_copy(update=edit)})
            for edit in (
                {"actor": uuid7()},
                {"session": uuid7()},
                {"owner": uuid7()},
                {"zone": "Asia/Seoul"},
                {"revision": 1},
                {"state": "applied"},
                {"steps": ()},
            )
        ),
    ):
        with pytest.raises(ProtectedPlanError):
            review_choices(snap, offer.model_copy(update={"choices": (a, wrong)}), 2)
    with pytest.raises(ProtectedPlanError):
        review_choices(snap, offer.model_copy(update={"stamp": "old"}), 2)


def test_route_compilation_keeps_the_worst_possible_bypass(monkeypatch: pytest.MonkeyPatch) -> None:
    from typing import Any

    from ortools.sat.python import cp_model as solver

    calls = 0
    original = solver.CpModel.add_circuit

    def counted(self: solver.CpModel, *args: Any, **kwargs: Any) -> Any:
        nonlocal calls
        calls += 1
        return original(self, *args, **kwargs)

    monkeypatch.setattr(solver.CpModel, "add_circuit", counted)

    def week(latest: int, buffer: int) -> ws.Week:
        return ws.Week(
            (ws.Day((0, 120)),),
            (
                ws.Job(10, only=(0, 10)),
                ws.Job(10, priority=1, only=(20, 30)),
                ws.Job(10, only=(40, 50)),
            ),
            route=itinerary(
                ("A", "B", "C"), (), Transfer("A", "C", ((0, 0), (10, latest)), buffer)
            ),
        )

    for latest, buffer in ((9, 1), (10, 0), (0, 10)):
        assert ws.solve(week(latest, buffer)).options
    assert calls == 0
    assert ws.solve(week(10, 1)).options
    assert calls > 0
    # Without the optional visit A -> C is the real leg, with departure exactly at 10.
    blocked = week(30, 1)
    assert ws.audit(blocked, (0, 20, 40))
    with pytest.raises(ValueError, match="transfer"):
        ws.audit(blocked, (0, None, 40))
