"""Criteria precede presentation. Uncertainty is not a hidden utility score."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from uuid import uuid7

import pytest

from dante.modules.chat.week import Snapshot, verified_options
from dante.modules.intelligence.application.adaptation_review import Forecast, durations
from dante.modules.intelligence.application.criteria import (
    Alternative,
    Bounds,
    Equivalence,
    Verdict,
    exact,
    frequency,
    order,
)
from dante.modules.intelligence.application.estimates import Cohort, Estimate, Span
from dante.modules.intelligence.application.week_intent import parse
from dante.modules.temporal import week_solver as ws

NOW = datetime(2026, 1, 16, tzinfo=UTC)
DAY = timedelta(days=1)
S = Equivalence(
    uuid7(), uuid7(), Fraction(120), "active minutes", uuid7(), uuid7(), uuid7(), uuid7()
)


def test_lexicographic_priority_reverses_tradeoff_without_erasing_other_plans() -> None:
    a = Alternative(uuid7(), S, (exact(1), exact(140)), 1)
    b = replace(a, ref=uuid7(), costs=(exact(0), exact(150)), neutral=2)
    c = replace(a, ref=uuid7(), costs=(exact(1), exact(160)), neutral=3)
    d = replace(a, ref=uuid7(), costs=(exact(0), exact(120)), residual=Fraction(20))
    maybe = replace(b, ref=uuid7(), status="conditional")
    excluded = replace(a, ref=uuid7(), status="excluded")
    menu = order((c, b, d, a, maybe, excluded))
    assert menu.verified == (b, a, c)
    assert menu.dominated == {c.ref}
    assert menu.partial == (d,)
    assert menu.conditional == (maybe,)
    assert menu.unavailable == (excluded.ref,)
    assert order((b, a)).verified == (b, a)
    time_first = order(tuple(replace(x, costs=x.costs[::-1]) for x in (b, a)))
    assert time_first.verified[0].ref == a.ref


@pytest.mark.parametrize("scale", [1, 60, 97])
@pytest.mark.parametrize("time_first", [False, True])
def test_extreme_alternatives_preserve_owner_cost_anchors(scale: int, time_first: bool) -> None:
    from itertools import permutations

    def plan(minutes: int, interruptions: int, position: int) -> Alternative:
        value = Fraction(minutes, scale)
        costs = (Bounds(value, value), exact(interruptions))
        return Alternative(uuid7(), S, costs if time_first else costs[::-1], position)

    a, b = plan(140, 2, 1), plan(150, 1, 2)
    baseline = order((b, a))
    assert baseline.verified == ((a, b) if time_first else (b, a))
    assert not baseline.dominated
    for extra in (plan(1, 10**6, 3), plan(10**6, 0, 3), plan(10**6, 10**6, 3)):
        for supplied in permutations((a, b, extra)):
            menu = order(supplied)
            pair = tuple(x for x in menu.verified if x.ref != extra.ref)
            assert pair == baseline.verified
            assert not menu.dominated.intersection((a.ref, b.ref))
            for item, minutes in ((a, 140), (b, 150)):
                time = item.costs[0 if time_first else 1]
                assert time == Bounds(Fraction(minutes, scale), Fraction(minutes, scale))


def test_exact_equivalence_keeps_owner_order_without_pairwise_dominance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.intelligence.application import criteria

    def unexpected(a: Alternative, b: Alternative) -> bool:
        pytest.fail("pairwise comparison within a proved equivalence")

    items = tuple(
        Alternative(uuid7(), S, (exact(1), exact(140)), i % 17, ("am", "pm")[i % 2])
        for i in range(512)
    )
    expected = tuple(sorted(items, key=lambda x: (x.neutral, x.ref)))
    monkeypatch.setattr(criteria, "dominates", unexpected)
    for source in (items, items[::-1]):
        menu = order(source)
        assert menu.verified == expected
        assert not menu.dominated
        assert not menu.conditional
        assert not menu.partial
        assert not menu.unavailable


def test_overlapping_costs_and_unknown_criteria_remain_incomparable() -> None:
    a = Alternative(uuid7(), S, (Bounds(Fraction(130), Fraction(155)),), 1)
    b = replace(a, ref=uuid7(), costs=(Bounds(Fraction(120), Fraction(140)),), neutral=2)
    c = replace(a, ref=uuid7(), costs=(None,), neutral=3)
    menu = order((c, b, a))
    assert not menu.dominated
    assert menu.verified == (a, b, c)
    assert order((b, c, a)) == menu


def test_exact_thresholds_and_unknown_denominators_do_not_imply_acceptance() -> None:
    cohort = Cohort(uuid7(), uuid7(), uuid7(), uuid7(), uuid7(), "UTC", Span(NOW - DAY, NOW))
    sample = Estimate(
        cohort,
        NOW,
        6,
        1,
        1,
        0,
        8,
        Fraction(40),
        (Fraction(40), Fraction(40)),
        Fraction(240),
        Fraction(240),
        (),
    )
    assert sample.coverage == Fraction(7, 8)
    assert frequency(sample, 6, closed=True).verdict == Verdict.YES
    unresolved = frequency(sample, 7, closed=True)
    assert unresolved.verdict == Verdict.UNKNOWN
    assert unresolved.accepted is None
    assert frequency(sample, 8, closed=True).verdict == Verdict.NO
    assert frequency(sample, 8, closed=False).verdict == Verdict.UNKNOWN
    assert frequency(replace(sample, expected=None), 8, closed=True).verdict == Verdict.UNKNOWN


def test_residual_and_additional_are_distinct_and_bounds_are_not_discrete_attestations() -> None:
    assert exact(40).remaining(Fraction(120), additional=False) == exact(80)
    assert exact(40).remaining(Fraction(120), additional=True) == exact(120)
    span = Bounds(Fraction(2), Fraction(4))
    assert span.within(Fraction(3), Fraction(3)) == Verdict.UNKNOWN
    assert (
        replace(span, possible=frozenset({Fraction(2), Fraction(4)})).within(
            Fraction(3), Fraction(3)
        )
        == Verdict.NO
    )
    assert Bounds(Fraction(301, 100), None).within(None, Fraction(3)) == Verdict.NO
    assert span.within(None, Fraction(4)) == Verdict.YES


def test_preview_recomputes_costs_before_numbering_and_never_promotes_a_bad_candidate() -> None:
    req = parse("Organizza da domani per 2 giorni dalle 9 alle 12: Inglese 45 minuti", NOW.date())
    day = ws.Day(req.window, ())
    week = ws.Week((day, day), (ws.Job(45),))
    snap = Snapshot(req, week, "basis", None)
    a = ws.audit(week, (540,))
    b = ws.audit(week, (540 + ws.DAY,))
    session = uuid7()
    assert verified_options(snap, (b, a), session, 2) == (b, a)
    with pytest.raises(ValueError, match="inconsistent plan"):
        verified_options(snap, (a, replace(b, moves=1)), session, 2)
    with pytest.raises(ValueError, match="inconsistent alternatives"):
        verified_options(snap, (a, a), session, 2)


def test_duration_report_counts_abstention_and_rejects_future_evidence() -> None:
    forecast = Forecast(uuid7(), NOW, NOW - DAY, NOW + DAY, Fraction(20), Fraction(35))
    second = replace(forecast, decision=uuid7(), minutes=Fraction(40))
    missing = replace(forecast, decision=uuid7(), minutes=None)
    report = durations((forecast, second, missing))
    assert (report.eligible, report.underestimated, report.abstained) == (3, 1, 1)
    assert report.mean_absolute_error == 10
    with pytest.raises(ValueError, match="future"):
        durations((replace(forecast, evidence_through=NOW + DAY),))
    with pytest.raises(ValueError, match="duplicate"):
        durations((forecast, forecast))


def test_duration_comparison_exposes_abstention_on_difficult_units() -> None:
    from dante.modules.intelligence.application.adaptation_review import compare_durations

    easy = Forecast(uuid7(), NOW, NOW - DAY, NOW + DAY, Fraction(25), Fraction(25))
    hard = replace(easy, decision=uuid7(), minutes=Fraction(30), actual=Fraction(90))
    better = replace(easy, decision=uuid7(), minutes=Fraction(50), actual=Fraction(40))
    reference = (easy, hard, better)
    selective = (replace(hard, minutes=None), replace(better, minutes=Fraction(30)), easy)
    result = compare_durations(reference, selective)
    assert result.reference.coverage == 1
    assert result.candidate.coverage == Fraction(2, 3)
    assert result.reference.mean_absolute_error == Fraction(70, 3)
    assert result.candidate.mean_absolute_error == 5
    assert result.common_reference.eligible == 2
    assert (
        result.common_reference.mean_absolute_error == result.common_candidate.mean_absolute_error
    )
    assert result.common_reference.underestimated == 0
    assert result.common_candidate.underestimation_rate == Fraction(1, 2)
    assert result.common_candidate.mean_shortfall == 10
    assert result == compare_durations(tuple(reversed(reference)), tuple(reversed(selective)))
    no_prediction = compare_durations(reference, tuple(replace(r, minutes=None) for r in reference))
    assert no_prediction.candidate.coverage == 0
    assert no_prediction.common_candidate.eligible == 0
    assert no_prediction.common_reference.mean_absolute_error is None
    assert no_prediction.candidate.underestimation_rate is None
    assert no_prediction.candidate.mean_shortfall is None
    assert compare_durations((), ()).reference.coverage is None

    for other in (
        selective[:-1],
        (*selective, hard),
        (*selective[:-1], replace(easy, actual=Fraction(26))),
        (*selective[:-1], replace(easy, predicted=NOW + timedelta(seconds=1))),
        (*selective[:-1], replace(easy, observed_at=NOW + 2 * DAY)),
        (*selective[:-1], replace(easy, evidence_through=NOW + DAY)),
    ):
        with pytest.raises(ValueError, match=r"unpaired|duplicate|future"):
            compare_durations(reference, other)


def test_sensitivity_uses_explicit_dimensions_without_calibrating_to_the_menu() -> None:
    from dante.modules.intelligence.application.criteria import CostAxis, break_even, weighted

    duration = CostAxis(uuid7(), Fraction(60), Fraction(1), Fraction(1))
    evening = CostAxis(uuid7(), Fraction(0), Fraction(1), Fraction(1))
    left = Alternative(uuid7(), S, (exact(140), exact(1)), 0)
    right = Alternative(uuid7(), S, (exact(150), exact(0)), 1)
    extreme = Alternative(uuid7(), S, (exact(10**8), exact(1)), 2)
    axes = (duration, evening)
    assert break_even(left, right, axes, evening.dimension) == 10
    assert break_even(right, left, axes, duration.dimension) == Fraction(1, 10)
    for penalty in (Fraction(99, 10), Fraction(10), Fraction(101, 10)):
        custom = (duration, replace(evening, weight=penalty))
        for options in ((right, left), (left, right, extreme)):
            menu = weighted(options, custom)
            assert menu.verified[:2] == ((left, right) if penalty <= 10 else (right, left))
            assert not menu.dominated.intersection((left.ref, right.ref))
    unknown = replace(left, costs=(exact(140), None))
    assert break_even(unknown, right, axes, evening.dimension) is None
    assert weighted((right, unknown), axes).verified == (unknown, right)
    with pytest.raises(ValueError, match="repeated"):
        weighted((left, right), (duration, duration))
    with pytest.raises(ValueError, match="incomparable"):
        break_even(left, replace(right, signature=None), axes, duration.dimension)


def test_reassessment_preserves_adopted_identity_without_acting_on_a_new_winner() -> None:
    from dante.modules.intelligence.application.criteria import DecisionView, reassess

    chosen = Alternative(uuid7(), S, (exact(12),), 1)
    other = Alternative(uuid7(), S, (exact(25),), 2)
    original = DecisionView(uuid7(), uuid7(), uuid7(), NOW, NOW + DAY, (chosen, other))
    plan = uuid7()
    after = replace(
        original,
        revision=uuid7(),
        known=NOW + DAY / 2,
        alternatives=(other, replace(chosen, costs=(exact(31),))),
    )
    updated = reassess(original, after, plan, chosen.ref, after.known)
    assert updated.menu.verified[0] == other
    assert updated.standing == "superseded"
    assert updated.adopted == plan
    assert updated.expired == original.revision
    assert original.alternatives == (chosen, other)
    for replacement in (
        (),
        (other,),
        (replace(chosen, status="excluded"),),
        (replace(chosen, signature=replace(S, goal=uuid7())),),
        (replace(chosen, costs=(None,)), other),
    ):
        result = reassess(
            original, replace(after, alternatives=replacement), plan, chosen.ref, after.known
        )
        assert result.standing == "unverified"
        assert result.adopted == plan
    for wrong in (replace(after, problem=uuid7()), replace(after, authority=uuid7()), original):
        with pytest.raises(ValueError, match="stale"):
            reassess(original, wrong, plan, chosen.ref, after.known)
    with pytest.raises(ValueError, match="stale"):
        reassess(original, after, plan, chosen.ref, after.until)
    with pytest.raises(ValueError, match="adoption"):
        reassess(original, after, plan, uuid7(), after.known)


def test_disjoint_equivalence_classes_skip_pair_comparisons(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.intelligence.application import criteria

    def forbidden(*args: object) -> bool:
        pytest.fail("unrelated goals must not enter the comparison graph")

    monkeypatch.setattr(criteria, "dominates", forbidden)
    items = tuple(
        Alternative(uuid7(), replace(S, goal=uuid7()), (exact(i),), i) for i in range(1024)
    )
    assert order(items[::-1]).verified == items


def test_stable_ranking_matches_independent_reference_across_mixed_classes() -> None:
    from itertools import permutations

    # Two independent goals, one unknown class, one genuine preference and a neutral tie.
    second = replace(S, goal=uuid7())
    items = (
        Alternative(uuid7(), S, (exact(5),), 0),
        Alternative(uuid7(), second, (exact(3),), 1),
        Alternative(uuid7(), S, (exact(2),), 2),
        Alternative(uuid7(), None, (exact(0),), 3),
        Alternative(uuid7(), second, (exact(2),), 4),
        Alternative(uuid7(), S, (exact(2),), 5),
    )
    for options in permutations(items):
        result = order(options)
        assert tuple(x.neutral for x in result.verified) == (2, 3, 4, 1, 5, 0)
        assert result.dominated == {items[0].ref, items[1].ref}


@pytest.mark.parametrize("dimensions", [1, 2])
def test_exact_frontier_matches_pairwise_order_with_ties_and_distinct_goals(
    dimensions: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    from itertools import product

    from dante.modules.intelligence.application import criteria

    def general(*args: object) -> None:
        return None

    signatures = (S, replace(S, goal=uuid7()), replace(S, method=uuid7()), None)
    samples: list[tuple[Alternative, ...]] = []
    for seed in range(9):
        source = tuple(
            Alternative(
                uuid7(), signature, tuple(exact(value) for value in values), (idx * 7 + seed) % 11
            )
            for idx, (signature, values) in enumerate(
                product(signatures, product((-3, 0, 1, 1, 5), repeat=dimensions))
            )
        )
        samples.extend((source, source[::-1]))
    with monkeypatch.context() as patch:
        patch.setattr(criteria, "_exact_frontier", general)
        reference = [order(items) for items in samples]

    def fail(*args: object) -> bool:
        pytest.fail("exact two-axis ranking must not build the pairwise graph")

    monkeypatch.setattr(criteria, "dominates", fail)
    for items, expected in zip(samples, reference, strict=True):
        assert order(items) == expected
