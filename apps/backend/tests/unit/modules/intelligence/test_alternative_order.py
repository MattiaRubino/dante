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
