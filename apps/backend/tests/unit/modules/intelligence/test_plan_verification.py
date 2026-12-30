"""Independent witnesses for split work and the full fixed-target counterfactual."""

from dataclasses import replace
from datetime import datetime, timedelta
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.week_intent import parse
from dante.modules.temporal import course_plan as split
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


def test_repair_releases_only_search_pins_and_preserves_a_protected_start() -> None:
    base = replace(problem(), total=110)
    a, b = base.slots[1:3]
    hold = split.Sitting(1, a.start + MIN, a.start + 11 * MIN, a.start + 61 * MIN)
    frozen = split.Sitting(2, b.start, b.start + 10 * MIN, b.start + 50 * MIN)
    p = replace(base, fixed=(split.Fixed(hold, "owner"),))
    # With 50 + 40 fixed, the last 20 minutes cannot fill a sitting.
    scope = split.Neighborhood(frozen=(frozen,))
    result = split.repair(p, scope, seconds=1)
    assert result.local.status == "unknown"
    assert result.joint is not None
    assert result.result.status == "optimal"
    w = result.result.witness
    assert w is not None
    assert w.sittings[0] == hold
    assert [s.slot for s in w.sittings] == [1, 2, 3]
    assert w.sittings[1] != frozen
    assert w.problem.fixed[0].reason == "owner"
    changed = replace(
        hold, start=hold.start - MIN, active_at=hold.active_at - MIN, end=hold.end - MIN
    )
    with pytest.raises(ValueError, match="fixed"):
        verify(p, (changed, *w.sittings[1:]))
    both = replace(p, fixed=(*p.fixed, split.Fixed(frozen, "protected")))
    assert solve(both, seconds=1).status == "impossible"
    with pytest.raises(ValueError, match="fixed"):
        replace(p, fixed=(split.Fixed(replace(hold, slot=0), "owner"),))
    with pytest.raises(ValueError, match="fixed"):
        split.repair(p, split.Neighborhood(frozen=(changed,)), seconds=1)


def test_partial_grid_cannot_prove_impossibility_or_global_optimality() -> None:
    start = datetime(2027, 1, 7, 10, 7, tzinfo=ZoneInfo(ZONE))
    slot = Window(start, start + 40 * MIN)
    p = replace(problem(), slots=(slot,), prohibited=frozenset(), total=30)
    coarse = split.Neighborhood(starts=(slot.start + 8 * MIN, slot.start + 23 * MIN))
    result = split.repair(p, coarse, seconds=1)
    assert result.local.status == "unknown"
    assert result.result.witness
    assert result.result.witness.sittings[0].start == slot.start
    hit = split.repair(p, split.Neighborhood(starts=(slot.start,)), seconds=1)
    assert hit.result.status == "feasible"
    assert hit.joint is None
    assert not hit.result.proven
    assert hit.result.witness == result.result.witness


def test_capacity_relaxation_is_per_civil_day_and_never_extends_partial_inventory() -> None:
    p = problem()
    p = replace(p, slots=(*p.slots, p.slots[1]), total=131)
    proof = split.capacity(p)
    assert proof.upper == 130
    assert proof.problem == p
    assert proof.impossible
    assert solve(p, seconds=1).status == "impossible"
    partial = replace(p, complete=False)
    assert not split.capacity(partial).impossible
    assert solve(partial, seconds=1).status == "unknown"
    assert split.capacity(replace(p, exact_count=2)).upper == 100
    threshold = replace(p, total=130)
    assert not split.capacity(threshold).impossible
    assert solve(threshold, seconds=1).witness


def test_shared_load_across_weeks_reopens_the_neighbor_and_is_reverified() -> None:
    base = problem()
    slots = tuple(
        Window(s.start + i * 7 * 1440 * MIN, s.end + i * 7 * 1440 * MIN)
        for i, s in enumerate((base.slots[1],) * 3)
    )
    cap = split.LoadLimit(frozenset({0, 1}), 60)
    p = replace(base, slots=slots, prohibited=frozenset(), limits=(cap,))
    scope = split.Neighborhood(starts=tuple(s.start for s in slots[:2]))
    result = split.repair(p, scope, seconds=1)
    assert result.local.status == "unknown"
    w = result.result.witness
    assert w
    assert w.sittings[-1].slot == 2
    assert verify(p, w.sittings) == w
    wrong = tuple(
        split.Sitting(i, s.start, s.start + 10 * MIN, s.end) for i, s in enumerate(slots[:2])
    )
    with pytest.raises(ValueError, match="load"):
        verify(p, wrong)
    limited = replace(p, limits=(cap, split.LoadLimit(frozenset({1, 2}), 50)))
    assert solve(limited, seconds=1).status == "impossible"
    assert solve(replace(limited, complete=False), seconds=1).status == "unknown"


def test_distinct_days_survive_equal_scores_and_stale_variants_are_rejected() -> None:
    p = replace(problem(), total=60, exact_count=1, prohibited=frozenset())
    first = solve(p, seconds=1)
    assert first.witness
    second = split.alternative(p, (first.witness,), seconds=1)
    assert second.witness
    first_day = first.witness.sittings[0].start.astimezone(ZoneInfo(ZONE)).date()
    assert second.excluded_days == frozenset({frozenset({first_day})})
    assert first.witness.peak == second.witness.peak
    assert first.witness.sittings[0].slot != second.witness.sittings[0].slot
    assert split.alternative(p, (first.witness, second.witness), seconds=1).status == "impossible"
    with pytest.raises(ValueError, match="variant"):
        split.alternative(replace(p, revision=uuid7()), (first.witness,), seconds=1)
    with pytest.raises(ValueError, match="variant"):
        split.alternative(p, (replace(first.witness, active=1),), seconds=1)
    one = replace(p, slots=(p.slots[1], p.slots[1]))
    only = solve(one, seconds=1).witness
    assert only
    assert split.alternative(one, (only,), seconds=1).status == "impossible"


def test_secondary_feasible_solution_cannot_claim_both_objectives(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ortools.sat.python import cp_model as solver

    real = solver.CpSolver.solve
    calls = 0

    def feasible(self: solver.CpSolver, model: solver.CpModel) -> solver.CpSolverStatus:
        nonlocal calls
        calls += 1
        status = real(self, model)
        assert status == solver.OPTIMAL
        return status if calls == 1 else solver.FEASIBLE

    monkeypatch.setattr(solver.CpSolver, "solve", feasible)
    p = problem()
    outcome = solve(p, seconds=1)
    assert calls == 2
    assert outcome.status == "feasible"
    assert outcome.proven == ("peak",)
    assert outcome.witness
    assert outcome.witness == verify(p, outcome.witness.sittings)


def test_exhausted_repair_and_joint_budgets_are_two_unknowns() -> None:
    p = problem()
    runs = split.compare_search(p, split.Neighborhood(starts=()), seconds=1e-10)
    assert runs.progressive.result.status == "unknown"
    assert runs.direct.status == "unknown"
    assert not runs.progressive.result.witness
    assert not runs.direct.proven


@pytest.mark.parametrize("zone", ["UTC", "Europe/Rome", "Pacific/Kiritimati"])
def test_split_search_matches_exhaustive_doses_across_shared_limits(zone: str) -> None:
    from itertools import product

    # Independent exhaustive enumeration. The first two slots are one local day.
    start = datetime(2027, 3, 28, 8, tzinfo=ZoneInfo(zone))
    capacities = (2, 3, 3, 2)
    slots = tuple(
        Window(start + delta, start + delta + (n + 1) * MIN)
        for n, delta in zip(
            capacities, (timedelta(), 60 * MIN, timedelta(days=1), timedelta(days=8)), strict=True
        )
    )
    for total, limit, count in product(range(1, 10), (2, 5), (None, 2)):
        problem_case = replace(
            problem(),
            slots=slots,
            zone=zone,
            prohibited=frozenset(),
            minimum=2,
            maximum=3,
            preparation=1,
            total=total,
            limits=(split.LoadLimit(frozenset({1, 3}), limit),),
            exact_count=count,
        )
        scores = [
            (max(values), sum(v > 0 for v in values))
            for values in product(*[(0, *range(2, n + 1)) for n in capacities])
            if sum(values) == total
            and not (values[0] and values[1])
            and values[1] + values[3] <= limit
            and (count is None or sum(v > 0 for v in values) == count)
        ]
        runs = split.compare_search(
            problem_case, split.Neighborhood(starts=(slots[0].start,)), seconds=1
        )
        if not scores:
            assert runs.direct.status == runs.progressive.result.status == "impossible"
            continue
        assert not split.capacity(problem_case).impossible
        assert runs.direct.status == "optimal"
        assert runs.direct.first_verified_seconds is not None
        assert runs.progressive.result.first_verified_seconds is not None
        assert 0 <= runs.direct.first_verified_seconds <= 1
        assert 0 <= runs.progressive.result.first_verified_seconds <= 1
        optimum = runs.direct.witness
        assert optimum
        assert (optimum.peak, len(optimum.sittings)) == min(scores)
        candidate = runs.progressive.result.witness
        assert candidate
        assert (candidate.peak, len(candidate.sittings)) in scores
        assert verify(problem_case, candidate.sittings) == candidate


@pytest.mark.parametrize("expire_on", [1, 2])
def test_late_solver_reply_cannot_add_an_unverified_level(
    monkeypatch: pytest.MonkeyPatch, expire_on: int
) -> None:
    from ortools.sat.python import cp_model as solver

    now = 0.0
    calls = 0
    real = solver.CpSolver.solve

    def delayed(self: solver.CpSolver, model: solver.CpModel) -> solver.CpSolverStatus:
        nonlocal calls, now
        calls += 1
        result = real(self, model)
        assert result == solver.OPTIMAL
        if calls == expire_on:
            now = 1.0
        return result

    monkeypatch.setattr(split, "monotonic", lambda: now)
    monkeypatch.setattr(solver.CpSolver, "solve", delayed)
    result = solve(problem(), seconds=1)
    if expire_on == 1:
        assert result.status == "unknown"
        assert result.witness is None
    else:
        assert result.status == "feasible"
        assert result.witness
        assert result.proven == ("peak",)


@pytest.mark.parametrize(
    "extra",
    [
        (),
        (week.Job(29, priority=1),),
        (week.Job(15, priority=2), week.Job(25, priority=2)),
    ],
)
def test_one_day_reuses_a_proven_optimum_without_a_second_search(
    monkeypatch: pytest.MonkeyPatch,
    extra: tuple[week.Job, ...],
) -> None:
    from time import monotonic

    plan = week.Week(
        (week.Day((480, 820), ((490, 505), (500, 510))),),
        (week.Job(41, original=650), week.Job(36, only=(650, 686)), *extra),
    )
    reverse = week.search(plan, monotonic() + 3, True)
    assert reverse.status == "optimal"
    seen = []
    search = week.search

    def trace(w: week.Week, deadline: float, balance_first: bool) -> week.Result:
        seen.append(balance_first)
        return search(w, deadline, balance_first)

    monkeypatch.setattr(week, "search", trace)
    result = week.solve(plan)
    assert result.compared
    assert seen == [False]
    (option,) = result.options
    (other,) = reverse.options
    assert week.audit(plan, option.starts) == option
    assert replace(option, starts=other.starts, free=other.free) == other
    assert sum(x or 0 for x in option.starts) == sum(x or 0 for x in other.starts)


def test_second_search_is_required_when_the_first_does_not_prove_balance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day = week.Day((540, 660))
    # A preference can justify moving. Optional jobs at one rank can have
    # unequal loads, even if they cover the same number of tasks.
    cases = (
        week.Week((day,), (week.Job(30, original=540, prefer=(600, 660)),)),
        week.Week(
            (day,),
            (
                week.Job(30, original=540),
                week.Job(90, priority=1),
                week.Job(40, priority=1, only=(540, 580)),
            ),
        ),
        week.Week((day, day), (week.Job(25), week.Job(20))),
    )
    original = week.search

    def interrupt(plan: week.Week, deadline: float, balance_first: bool) -> week.Result:
        if balance_first:
            return week.Result("timeout")
        return original(plan, deadline, False)

    for plan in cases:
        full = week.solve(plan)
        assert full.compared
        assert len(full.options) == 2
        with monkeypatch.context() as patch:
            patch.setattr(week, "search", interrupt)
            result = week.solve(plan)
            assert result.options == full.options[:1]
            assert not result.compared


@pytest.mark.parametrize(
    ("minimum", "maximum", "preparation", "count"),
    [(30, 60, 10, 3), (37, 57, 3, 3), (22, 83, 0, None)],
)
def test_method_revision_controls_all_feasible_sittings(
    minimum: int, maximum: int, preparation: int, count: int | None
) -> None:
    from dante.modules.chat.plan_method import MethodEvidence
    from dante.modules.intelligence.application.evidence import (
        Adoption,
        Effect,
        MethodClause,
        Need,
        Predicate,
        Reading,
        SourceSlice,
        evaluate,
    )
    from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee

    p = replace(problem(), minimum=1, maximum=100, preparation=0, prohibited=frozenset())
    at = p.slots[0].start
    until = p.slots[-1].end
    now = at - timedelta(days=1)
    source, edition, decision = uuid7(), uuid7(), uuid7()

    def clause(value: int) -> MethodClause:
        return MethodClause(
            uuid7(),
            uuid7(),
            Effect.METHOD,
            at,
            now,
            minimum=value,
            maximum=maximum,
            preparation=preparation,
            exact_count=count,
        )

    old = clause(20)
    current = replace(clause(minimum), replaces=frozenset({old.ref}))
    adoption = Adoption(source, edition, decision, at, until, now, frozenset({current.ref}))
    need = Need(
        uuid7(),
        p.owner,
        p.method,
        "simulate_only",
        frozenset({source}),
        at,
        now,
        Predicate.METHOD,
        (adoption,),
    )
    cut = SourceSlice(source, b"set", Guarantee.EXACT, Guarantee.EXACT, True, edition=edition)
    active = Reading(need, cut, (old, current))
    latest = Reading(need, replace(cut, edition=uuid7()), (clause(50),))
    proof = MethodEvidence(p.revision, need, (active, latest))
    bound = proof.bind(p, "simulate_only", now)
    assert bound
    assert (bound.minimum, bound.maximum, bound.preparation, bound.exact_count) == (
        minimum,
        maximum,
        preparation,
        count,
    )
    assert bound.revision != p.revision
    assert (
        replace(proof, readings=(replace(latest, facts=(clause(42),)), active)).bind(
            p, "simulate_only", now
        )
        == bound
    )
    solved = solve(bound, seconds=1)
    assert solved.witness
    assert verify(bound, solved.witness.sittings) == solved.witness
    for altered in (
        replace(proof, readings=(latest,)),
        replace(
            proof,
            readings=(
                replace(active, facts=(old, current, replace(clause(30), effective=at + MIN))),
            ),
        ),
        replace(proof, readings=(replace(active, facts=(old,)),)),
        replace(proof, readings=(replace(active, facts=(old, current, clause(23))),)),
        replace(
            proof,
            readings=(
                replace(active, facts=(old, current, replace(clause(40), effective=until - MIN))),
            ),
        ),
        replace(proof, readings=(replace(active, source=replace(cut, exhausted=False)),)),
        replace(proof, problem=uuid7()),
    ):
        assert altered.bind(p, "simulate_only", now) is None
    for invalid in (
        replace(p, method=uuid7()),
        replace(p, owner=uuid7()),
        replace(p, slots=(*p.slots[:-1], Window(p.slots[-1].start, until + MIN))),
        replace(p, minimum=maximum + 1),
    ):
        assert proof.bind(invalid, "simulate_only", now) is None
    assert proof.bind(p, "private_panel", now) is None
    assert proof.bind(p, "simulate_only", now - MIN) is None
    protected = proof.bind(replace(p, preparation=15), "simulate_only", now)
    assert protected
    assert protected.preparation == 15
    # Two independent owner readings must attest the same cut and terms.
    other = replace(current, ref=uuid7(), root=uuid7(), replaces=frozenset())
    second = Adoption(uuid7(), uuid7(), uuid7(), at, until, now, frozenset({other.ref}))
    joint = replace(need, sources=frozenset((source, second.source)), adoptions=(second, adoption))
    left = replace(active, need=joint)
    right = Reading(joint, replace(cut, source=second.source, edition=second.edition), (other,))
    pair = replace(proof, need=joint, readings=(left, right))
    assert pair.bind(p, "simulate_only", now) is None
    joined = replace(pair, coherent=True).bind(p, "simulate_only", now)
    assert joined
    assert joined.revision != bound.revision
    assert (
        replace(pair, coherent=True, readings=(right, left)).bind(p, "simulate_only", now) == joined
    )
    for conflict in (
        replace(other, minimum=minimum + 1),
        replace(other, replaces=frozenset({current.ref})),
    ):
        rival = replace(right, facts=(conflict,))
        assert not evaluate(joint, (left, rival), coherent=True).complete
        for readings in ((left, rival), (rival, left)):
            assert (
                replace(pair, coherent=True, readings=readings).bind(p, "simulate_only", now)
                is None
            )


def test_aggregate_cuts_never_remove_a_feasible_distribution_across_weeks() -> None:
    from itertools import product

    # Two alternatives on the first date, followed by two weekly milestones.
    at = problem().slots[1].start
    slots = tuple(
        Window(at + offset * MIN, at + (offset + 5) * MIN)
        for offset in (0, 15, 7 * 1440, 14 * 1440)
    )
    p = replace(problem(), slots=slots, prohibited=frozenset(), minimum=2, maximum=4, preparation=1)
    fixed = split.Sitting(1, slots[1].start, slots[1].start + MIN, slots[1].start + 3 * MIN)
    for total, required, allowed, pin in product(range(2, 14), (0, 3, 7), (4, 7), (False, True)):
        limits = (
            split.LoadLimit(frozenset({0, 1, 2}), 8, required),
            split.LoadLimit(frozenset({2, 3}), allowed),
        )
        work = replace(
            p, total=total, limits=limits, fixed=(split.Fixed(fixed, "owner"),) if pin else ()
        )
        candidates = [
            values
            for values in product((0, 2, 3, 4), repeat=4)
            if sum(values) == total
            and (not pin or values[1] == 2)
            and not (values[0] and values[1])
            and required <= sum(values[:3]) <= 8
            and sum(values[2:]) <= allowed
        ]
        cut = split.horizon(work)
        result = solve(work, seconds=1)
        if candidates:
            assert not cut.inconsistent
            assert cut.upper >= total
            assert result.witness
            assert result.status == "optimal"
            assert result.witness.peak == min(map(max, candidates))
            assert result.witness == verify(work, result.witness.sittings)
        else:
            assert result.status == "impossible"
            assert solve(replace(work, complete=False), seconds=1).status == "unknown"
    # Enough minutes in aggregate, but the daily minimum rules out one minute.
    granular = replace(p, total=1)
    assert not split.horizon(granular).inconsistent
    assert solve(granular, seconds=1).status == "impossible"
    with pytest.raises(ValueError, match="load limit"):
        replace(p, limits=(split.LoadLimit(frozenset({0}), 1, 2),))


def test_required_active_work_cannot_be_replaced_by_preparation_or_later_work() -> None:
    p = replace(problem(), total=60, exact_count=1)
    one = solve(p, seconds=1)
    assert one.witness
    first = one.witness.sittings[0]
    assert first.slot == 1
    deadline = replace(p, limits=(split.LoadLimit(frozenset({1}), 70, 61),))
    with pytest.raises(ValueError, match="missing required"):
        verify(deadline, (first,))
    assert solve(deadline, seconds=1).status == "impossible"
    # A shifted milestone forces a real change, even at the same dose and peak.
    other = replace(
        problem(),
        prohibited=frozenset(),
        exact_count=1,
        total=60,
        limits=(split.LoadLimit(frozenset({0}), 60, 60),),
    )
    candidate = split.repair(other, split.Neighborhood(frozen=(first,)), seconds=1)
    assert candidate.local.status == "unknown"
    assert candidate.result.witness
    assert candidate.result.witness.sittings[0].slot == 0


def test_repair_expands_across_milestones_without_breaking_remaining_pins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = problem()
    slots = tuple(
        Window(
            base.slots[1].start + timedelta(days=7 * i), base.slots[1].end + timedelta(days=7 * i)
        )
        for i in range(3)
    )
    plan = replace(
        base,
        slots=slots,
        prohibited=frozenset(),
        minimum=10,
        maximum=50,
        total=80,
        preparation=5,
        limits=(
            split.LoadLimit(frozenset({0, 1}), 60, 60),
            split.LoadLimit(frozenset({0}), 50, 45),
        ),
    )
    a = split.Sitting(1, slots[1].start, slots[1].start + 5 * MIN, slots[1].start + 35 * MIN)
    b = split.Sitting(2, slots[2].start + MIN, slots[2].start + 6 * MIN, slots[2].start + 26 * MIN)
    initial = split.Neighborhood(frozen=(a, b))
    run = split.repair(plan, initial, seconds=1)
    assert run.local.status == "unknown"
    assert run.joint is None
    (step,) = run.expansions
    assert step.restricted_to == split.Neighborhood(frozen=(b,))
    assert step.witness
    assert step.witness.sittings[-1] == b
    assert a not in step.witness.sittings
    assert not step.proven
    assert split.verified_return(plan, step, initial)
    assert not split.verified_return(plan, step, None)
    assert not split.verified_return(replace(plan, revision=uuid7()), step, initial)
    for wrong in (
        replace(step, proven=("peak",)),
        replace(step, restricted_to=None),
        replace(step, restricted_to=None, status="optimal", proven=("peak", "sittings")),
        replace(step, status="impossible"),
        replace(step, restricted_to=initial),
        replace(step, restricted_to=split.Neighborhood(starts=())),
        replace(step, excluded_days=frozenset({frozenset()})),
        replace(step, witness=replace(step.witness, active=90)),
    ):
        assert not split.verified_return(plan, wrong, initial)
    # A true protection on the connected day cannot be dropped during expansion.
    protected = replace(plan, fixed=(split.Fixed(a, "protected"),))
    assert (
        split.repair(protected, split.Neighborhood(frozen=(b,)), seconds=1).result.status
        == "impossible"
    )

    # Expiry while aggregating an otherwise contradictory model is inconclusive.
    clock = iter((0.0, 0.0, 1.0))
    monkeypatch.setattr(split, "monotonic", lambda: next(clock))
    assert solve(protected, seconds=1).status == "unknown"


def test_feasible_distributions_under_personal_load_and_optional_route() -> None:
    from datetime import UTC
    from itertools import product

    from dante.modules.temporal.plan_constraints import Itinerary, Reservation, Resource, Transfer

    day = datetime(2027, 4, 6, 9, tzinfo=UTC)
    slots = tuple(Window(day + i * 1440 * MIN, day + (i * 1440 + 6) * MIN) for i in range(3))
    base = Problem(uuid7(), uuid7(), uuid7(), uuid7(), "UTC", slots, 4, 1, 4, 1, complete=True)
    # The second sitting can be absent. Travel from 0 to 2 then has its own cost.
    sites = ("A", "B", "C")
    pieces = [None, *((start, n) for start in range(5) for n in range(1, 5) if start + 1 + n <= 6)]
    for delay, quantity in product((0, 2878, 2882), range(2, 10)):
        route = Itinerary(
            "route",
            sites,
            (),
            tuple(
                Transfer(a, b, ((0, delay if (a, b) == ("A", "C") else 0),))
                for a, b in product(sites, repeat=2)
                if a != b
            ),
        )
        stock = split.Supply(
            base.owner,
            base.calendar,
            base.method,
            uuid7(),
            slots,
            (Resource("seat", 1, (1, 1, 0), (Reservation(1442, 1446, 1),)),),
            route,
            ((-2, 1), (2880, 2882)),
        )
        problem = replace(base, total=quantity, supply=stock)
        costs = set()
        for first, second, third in product(pieces, repeat=3):
            values = [p[1] for p in (first, second, third) if p]
            if sum(values) != quantity or (first and first[0] < 1) or (third and third[0] < 2):
                continue
            if second and sum(second) + 1 > 2:
                continue
            if first and third and not second and sum(first) + 1 + delay > 2880 + third[0]:
                continue
            costs.add((max(values), len(values)))
        result = solve(problem, seconds=1)
        if not costs:
            assert result.status == "impossible"
            continue
        assert result.status == "optimal"
        proof = result.witness
        assert proof
        assert (proof.peak, len(proof.sittings)) == min(costs)
        assert result.evidence
        if result.evidence.counted_by_dose:
            assert (len(proof.sittings) - 1) * proof.peak < quantity
        assert split.verified_return(problem, result, None)
        assert not split.verified_return(
            problem, replace(result, status="feasible", proven=()), None
        )
        edited = replace(problem, supply=replace(stock, blocked=((-2, 6), (2880, 2882))))
        if proof.sittings[0].slot == 0:
            with pytest.raises(ValueError, match="personal occupancy"):
                verify(edited, proof.sittings)
