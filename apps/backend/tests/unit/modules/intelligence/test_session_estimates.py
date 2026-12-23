"""One owner unit per contribution, current permissions and two time axes."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.chat.adaptation import declared
from dante.modules.intelligence.application.estimates import (
    Cohort,
    Guidance,
    Observation,
    Span,
    State,
    estimate,
    minutes,
)
from dante.modules.intelligence.application.evidence import EvidenceBundle, SourceSlice
from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee
from dante.modules.memory.rules import resolve
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule

NOW = datetime(2026, 1, 16, tzinfo=UTC)
DAY = timedelta(days=1)
GROUP = Cohort(uuid7(), uuid7(), uuid7(), uuid7(), uuid7(), "Europe/Rome", Span(NOW - 7 * DAY, NOW))
START = NOW - 2 * DAY


def row(n: int | None = None, state: State = State.COMPLETE) -> Observation:
    spans = () if n is None else (Span(START, START + timedelta(minutes=n)),)
    return Observation(uuid7(), 1, GROUP, START, NOW, state, "owner", (uuid7(),), spans, spans)


def proof(*refs: UUID) -> EvidenceBundle:
    source = SourceSlice(uuid7(), b"set", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True)
    ids = frozenset(refs)
    return EvidenceBundle(GROUP.revision, (source,), ids, frozenset(), ids, frozenset())


def test_complete_median_is_distinct_from_coverage_and_possible_frequency() -> None:
    rows = (
        *(row(n) for n in (30, 35, 40, 50, 60)),
        row(state=State.NOT_PERFORMED),
        row(state=State.UNVERIFIED),
    )
    full = proof(*(r.ref for r in rows), uuid7())
    result = estimate(GROUP, NOW, rows, population=full)
    assert result.typical == 40
    assert result.spread == (Fraction(30), Fraction(60))
    assert result.resolved == 6
    assert result.missing == 2
    assert result.coverage == Fraction(6, 8)
    assert result.completions == (5, 7)
    partial = estimate(GROUP, NOW, rows[:4])
    assert partial.typical == Fraction(75, 2)
    assert partial.observed == 4
    assert partial.coverage is None
    assert partial.completions == (4, None)


def test_same_session_on_two_devices_is_one_unit_while_separate_days_stay_distinct() -> None:
    session = row(30)
    following = START + DAY
    spans = (Span(following, following + timedelta(minutes=30)),)
    next_day = replace(row(30), event=following, active=spans, occupied=spans)
    population = proof(session.ref, next_day.ref)
    result = estimate(GROUP, NOW, (session, session, next_day), population=population)
    assert result.observed == 2
    assert result.active == 60
    assert result.coverage == 1
    assert result.completions == (2, 2)
    assert (
        estimate(
            GROUP, NOW, (session, session, next_day), withdrawn=frozenset(session.basis)
        ).observed
        == 1
    )


def test_new_estimate_does_not_replace_or_confirm_an_existing_rule() -> None:
    preference = Rule(
        weekly=False,
        dimension="minutes",
        generation=2,
        minutes=45,
        since_at=START,
        confirmed_at=START,
    )
    resolved = resolve([preference], NOW, NOW)
    measurement = estimate(GROUP, NOW, (row(25), row(30), row(35)))
    assert measurement.typical == 30
    assert declared(resolved).minutes == 45
    assert preference.confirmed_at == START
    assert preference.generation == 2
    assert declared(resolved, Guidance(15)).minutes == 15
    assert resolve([preference], NOW, NOW).values == (45, None)


def test_absent_open_and_unverified_are_not_measured_zero() -> None:
    rows = (
        row(0),
        row(state=State.NOT_PERFORMED),
        row(state=State.UNVERIFIED),
        row(state=State.OPEN),
        row(state=State.EXCLUDED),
    )
    result = estimate(GROUP, NOW, rows)
    assert result.typical == 0
    assert (result.observed, result.not_performed, result.missing, result.excluded) == (1, 1, 2, 1)
    planned = replace(rows[2], event=NOW + DAY)
    future = replace(GROUP, window=Span(NOW, NOW + 7 * DAY))
    later = estimate(future, NOW, (replace(planned, cohort=future),))
    assert later.typical is None
    assert later.missing == 0


def test_overlap_aliases_and_independent_child_time_do_not_inflate_personal_minutes() -> None:
    main = row(60)
    child = row(20)
    another = Span(START + timedelta(minutes=30), START + timedelta(minutes=50))
    other = replace(row(20), active=(another,), occupied=(another,))
    nested = replace(main, active=main.active + child.active + other.active)
    result = estimate(GROUP, NOW, (nested, nested))
    assert (result.active, result.occupied, result.observed) == (Fraction(60), Fraction(60), 1)
    assert estimate(GROUP, NOW, (child, other)).observed == 2
    assert estimate(GROUP, NOW, (child, other)).active == 40
    assert estimate(GROUP, NOW, (main, child, other)).active == 60
    with pytest.raises(ValueError, match="ambiguous"):
        estimate(GROUP, NOW, (main, nested))


def test_correction_moves_unit_without_rewriting_past_or_reviving_withdrawn_basis() -> None:
    old = row(20)
    other = replace(GROUP, window=Span(NOW - 14 * DAY, NOW - 7 * DAY), revision=uuid7())
    start = START - 7 * DAY
    spans = (Span(start, start + timedelta(minutes=45)),)
    new = replace(
        old, event=start, cohort=other, received=NOW + DAY, revision=2, active=spans, occupied=spans
    )
    rows = (new, old)
    assert estimate(GROUP, NOW, rows).typical == 20
    assert estimate(other, NOW, rows).typical is None
    assert estimate(GROUP, NOW + DAY, rows).typical is None
    assert estimate(other, NOW + DAY, rows).typical == 45
    assert estimate(GROUP, NOW, rows, withdrawn=frozenset(old.basis)).typical is None
    assert estimate(replace(GROUP, regime=uuid7()), NOW, rows).typical is None


def test_civil_repeated_hour_and_exact_microsecond_are_not_rounded() -> None:
    repeated = datetime(2026, 10, 25, 2, 30, tzinfo=ZoneInfo("Europe/Rome"))
    assert minutes((Span(repeated, repeated.replace(fold=1)),)) == 60
    assert minutes((Span(START, START + timedelta(microseconds=1)),)) == Fraction(1, 60_000_000)


def test_cold_start_and_per_field_explicit_override_do_not_need_history() -> None:
    current = Guidance(minutes=40)
    assert current.overlay(Guidance()) == current
    assert current.overlay(Guidance(60, "evening")) == Guidance(40, "evening")
    ban = Guidance(forbidden=frozenset({"evening"}))
    assert ban.overlay(Guidance(60, "evening")).period is None


def test_retired_member_invalidates_old_population_instead_of_becoming_missing() -> None:
    a, b = row(25), row(55)
    original = proof(a.ref, b.ref)
    assert estimate(GROUP, NOW, (a, b), population=original).typical == 40
    retired = replace(b, state=State.WITHDRAWN, active=(), occupied=(), revision=2)
    for result in (
        estimate(GROUP, NOW, (a, b, retired), population=original),
        estimate(GROUP, NOW, (a, b), withdrawn=frozenset(b.basis), population=original),
    ):
        assert result.typical == 25
        assert result.coverage is None
        assert result.missing == 0
    refreshed = replace(
        proof(a.ref), sources=(replace(original.sources[0], revision=b"rechecked"),)
    )
    result = estimate(GROUP, NOW, (a, b, retired), population=refreshed)
    assert result.coverage == 1
    assert result.observed == 1
