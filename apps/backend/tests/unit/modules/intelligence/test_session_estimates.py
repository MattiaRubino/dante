"""One owner unit per contribution, current permissions and two time axes."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.chat.adaptation import declared
from dante.modules.intelligence.application import criteria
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


@pytest.mark.parametrize("observations", [(), (17,), (19, 42, 127)])
def test_population_requires_consistent_sources_and_all_mandatory_members(
    observations: tuple[int, ...],
) -> None:
    rows = tuple(row(n) for n in observations)
    full = proof(*(r.ref for r in rows))
    (source,) = full.sources
    revised = replace(source, revision=b"revised")
    for invalid in (
        replace(full, required=full.required | {uuid7()}),
        replace(full, sources=(source, revised)),
        replace(full, sources=(revised, source)),
        replace(full, sources=(replace(source, allow_count=False),)),
        replace(full, sources=(replace(source, exhausted=False),)),
        replace(full, sources=()),
    ):
        result = estimate(GROUP, NOW, rows, population=invalid)
        assert result == estimate(GROUP, NOW, rows)
        assert result.completions == (len(rows), None)
        assert (
            criteria.frequency(result, len(rows) + 1, closed=True).verdict
            == criteria.Verdict.UNKNOWN
        )
    for valid in (full, replace(full, sources=(source, source)), replace(full, sources=(revised,))):
        result = estimate(GROUP, NOW, rows, population=valid)
        assert result.expected == len(rows)
        assert criteria.frequency(result, len(rows) + 1, closed=True).verdict == criteria.Verdict.NO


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


def test_only_attested_final_interruptions_resolve_outcome_without_completing() -> None:
    from dante.modules.intelligence.application.criteria import Verdict, frequency

    closed = tuple(row(n) for n in (20, 25, 30, 45, 80))
    interruption = row(state=State.INTERRUPTED)
    rows = (*closed, row(state=State.NOT_PERFORMED), interruption, row(state=State.UNVERIFIED))
    full = proof(*(r.ref for r in rows))
    result = estimate(GROUP, NOW, rows, population=full)
    assert (result.typical, result.spread) == (Fraction(30), (Fraction(20), Fraction(80)))
    assert (result.observed, result.not_performed, result.interrupted, result.missing) == (
        5,
        1,
        1,
        1,
    )
    assert result.coverage == Fraction(7, 8)
    assert result.completions == (5, 6)
    assert frequency(result, 7, closed=True).verdict == Verdict.NO
    assert frequency(result, 6, closed=True).verdict == Verdict.UNKNOWN
    running = replace(interruption, state=State.OPEN, revision=2)
    unresolved = estimate(GROUP, NOW, (*rows, running), population=full)
    assert unresolved.coverage == Fraction(6, 8)
    assert unresolved.completions == (5, 7)
    assert (unresolved.opened, unresolved.interrupted) == (1, 0)
    assert unresolved.typical == result.typical
    incomplete = estimate(GROUP, NOW, rows)
    assert incomplete.typical == result.typical
    assert incomplete.coverage is None
    assert incomplete.completions == (5, None)
    assert frequency(incomplete, 7, closed=True).verdict == Verdict.UNKNOWN

    # A partial recording outside the completed intervals contributes only to time.
    practice = Span(START + DAY, START + DAY + timedelta(minutes=11))
    elapsed = Span(START + DAY, START + DAY + timedelta(minutes=16))
    measured = replace(
        interruption, revision=2, event=practice.start, active=(practice,), occupied=(elapsed,)
    )
    revised = estimate(GROUP, NOW, (*rows, measured, measured), population=full)
    assert revised.active == result.active + 11
    assert revised.occupied == result.occupied + 16
    assert revised.typical == result.typical
    assert revised.completions == result.completions
    assert revised.coverage == result.coverage
    withdrawn = estimate(
        GROUP, NOW, (*rows, measured), population=full, withdrawn=frozenset(measured.basis)
    )
    assert withdrawn.coverage is None
    assert not withdrawn.interrupted
    assert withdrawn.active == result.active
    with pytest.raises(ValueError, match="interruption needs a final outcome"):
        replace(interruption, basis=())
    with pytest.raises(ValueError, match="incomplete recording evidence"):
        replace(measured, occupied=())
    with pytest.raises(ValueError, match="partial attempt is not complete"):
        replace(measured, state=State.OPEN)


def test_open_unverified_absent_declined_and_measured_zero_stay_distinct() -> None:
    rows = (
        row(0),
        row(state=State.NOT_PERFORMED),
        row(state=State.OPEN),
        row(state=State.UNVERIFIED),
    )
    full = proof(*(r.ref for r in rows), uuid7())
    result = estimate(GROUP, NOW, rows, population=full)
    assert result.observed == 1
    assert result.typical == 0
    assert result.not_performed == 1
    assert (result.opened, result.unverified, result.absent, result.missing) == (1, 1, 1, 3)
    assert result.coverage == Fraction(2, 5)
    unknown = estimate(GROUP, NOW, rows[1:])
    assert unknown.typical is None
    assert unknown.absent is None
    assert unknown.missing == 2


def test_overlapping_activity_attribution_is_not_personal_elapsed_time() -> None:
    first = row(60)
    shifted = Span(START + timedelta(minutes=30), START + timedelta(minutes=90))
    second = replace(row(60), event=shifted.start, active=(shifted,), occupied=(shifted,))
    individual = [estimate(GROUP, NOW, (r,)) for r in (first, second)]
    assert sum(r.active for r in individual) == 120
    for sequence in ((first, second), (second, first, second)):
        joined = estimate(GROUP, NOW, sequence)
        assert (joined.active, joined.occupied, joined.observed, joined.typical) == (
            Fraction(90),
            Fraction(90),
            2,
            Fraction(60),
        )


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
    for order in ((old, new), (new, old), (old, new, old)):
        left = estimate(GROUP, NOW + DAY, order, population=proof(old.ref))
        assert not left.observed
        assert left.coverage is None
        assert left.active == 0
        assert estimate(other, NOW + DAY, order).active == 45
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


@pytest.mark.parametrize(
    "day", [datetime(2027, 3, 28, tzinfo=UTC), datetime(2027, 10, 31, tzinfo=UTC)]
)
@pytest.mark.parametrize("width", [1, 7, 23, 60, 120])
def test_execution_pages_preserve_elapsed_time_across_civil_clock_changes(
    day: datetime, width: int
) -> None:
    from dante.modules.temporal.availability_guard import Root
    from dante.modules.temporal.recording_evidence import (
        Attempt,
        RecordingPage,
        Recordings,
        measure_pages,
    )

    zone = ZoneInfo("Europe/Rome")
    ref = uuid7()
    end = day + timedelta(hours=2)
    root = Root(uuid7(), 1, 1, 1, 1)

    def stamp(n: int) -> datetime:
        return (day + timedelta(minutes=n)).astimezone(zone)

    main = Attempt(
        uuid7(),
        None,
        uuid7(),
        stamp(-5),
        stamp(125),
        ((stamp(-5), stamp(50)), (stamp(65), stamp(125))),
    )
    child = Attempt(uuid7(), uuid7(), uuid7(), stamp(45), stamp(55), ((stamp(45), stamp(55)),))
    running = Attempt(uuid7(), None, uuid7(), stamp(100), None, ())
    pages = []
    for offset in range(0, 120, width):
        stop = min(120, offset + width)
        rows = [
            a
            for a in (running, child, main)
            if a.start.astimezone(UTC) < stamp(stop).astimezone(UTC)
            and (a.end is None or a.end.astimezone(UTC) > stamp(offset).astimezone(UTC))
        ]
        cut = Recordings(root, ((ref, "v1"),), {ref: rows}, frozenset())
        pages.append(RecordingPage(stamp(offset), stamp(stop), cut))
    result = measure_pages(pages, stamp(0), stamp(120), end + DAY)
    assert result.closed == 2
    assert result.opened == 1
    from dante.modules.temporal.recording_evidence import recorded_window

    all_rows = Recordings(root, ((ref, "v1"),), {ref: [running, child, main]}, frozenset())
    basis = recorded_window(all_rows, stamp(0), stamp(120), end + DAY)
    assert basis.as_of == end + DAY
    assert basis.start == day
    assert basis.end == end
    assert basis.closed == 2
    assert basis.opened == 1
    assert basis.active == timedelta(minutes=110)
    assert basis.final is None
    assert basis.versions == all_rows.versions
    assert basis.root == root
    finished = recorded_window(
        replace(all_rows, attempts={ref: [child, main]}), stamp(0), stamp(120), end + DAY
    )
    assert finished.final == basis.active
    assert str(ref) not in repr(basis)
    # Subtract 15 minutes of pause, restore only the independent 5 minutes
    # when the child is active and the parent is paused.
    assert minutes(tuple(Span(a, b) for a, b in result.intervals)) == 110
    with pytest.raises(ValueError, match="incomplete recording coverage"):
        measure_pages(pages[:-1], stamp(0), stamp(120), end + DAY)


def test_duplicate_attempt_cannot_change_fold_with_the_same_clock_and_revision() -> None:
    from dante.modules.temporal.availability_guard import Root
    from dante.modules.temporal.recording_evidence import (
        Attempt,
        RecordingPage,
        Recordings,
        measure_pages,
    )

    start = datetime(2027, 10, 31, tzinfo=UTC)
    end = start + timedelta(hours=2)
    ref = uuid7()
    zone = ZoneInfo("Europe/Rome")
    edge = (start + timedelta(minutes=30)).astimezone(zone)
    attempt = Attempt(uuid7(), None, uuid7(), start, end, ((start, edge),))
    original = Recordings(
        Root(uuid7(), 1, 1, 1, 1), ((ref, "same"),), {ref: [attempt]}, frozenset()
    )
    boundary = start + timedelta(hours=1)
    first = RecordingPage(start, boundary, original)

    def later(stamp: datetime) -> RecordingPage:
        duplicate = replace(attempt, active=((start, stamp),))
        return RecordingPage(boundary, end, replace(original, attempts={ref: [duplicate]}))

    same = measure_pages((first, later(edge.astimezone(UTC))), start, end, end)
    assert same.closed == 1
    assert same.intervals == ((start, start + timedelta(minutes=30)),)
    with pytest.raises(ValueError, match="conflicting attempt"):
        measure_pages((first, later(edge.replace(fold=1))), start, end, end)


def test_assignment_groups_share_recording_identity_and_compare_instants() -> None:
    from dante.modules.memory import contributions as c
    from dante.modules.temporal.availability_guard import Root
    from dante.modules.temporal.recording_evidence import Attempt, Recordings

    scope = c.Scope(uuid7(), uuid7(), 1, uuid7())
    root = Root(scope.person, 1, 1, 1, 1)
    first, second, session, revision = uuid7(), uuid7(), uuid7(), uuid7()
    zone = ZoneInfo("Europe/Rome")

    def attempt(fold: int) -> Attempt:
        left = datetime(2027, 10, 31, 2, 15, tzinfo=zone, fold=fold)
        right = left.replace(minute=35)
        return Attempt(session, None, revision, left, right, ((left, right),))

    original = attempt(0)
    cut = Recordings(
        root, ((first, "a"), (second, "b")), {first: [original, original], second: []}, frozenset()
    )
    rows = c.session_groups(scope, cut)
    assert rows[second] == ()
    assert len(rows[first]) == 1
    assert rows[first][0].amount == timedelta(minutes=20)
    other = c.sessions(scope, replace(cut, attempts={first: [attempt(1)], second: []}), first)
    with pytest.raises(ValueError, match="conflicting"):
        c.practice(scope, (*rows[first], *other))
    for attempts in (
        {first: [original], second: [original]},
        {first: [original, attempt(1)], second: []},
    ):
        with pytest.raises(ValueError, match="conflicting"):
            c.session_groups(scope, replace(cut, attempts=attempts))
    with pytest.raises(PermissionError):
        c.session_groups(scope, replace(cut, versions=((first, "a"), (first, "a"))))
    from dante.modules.temporal.recording_evidence import recorded_window

    skipped = replace(cut, skipped=frozenset({first}))
    with pytest.raises(ValueError, match="inconsistent"):
        c.session_groups(scope, skipped)
    left = original.start.astimezone(UTC)
    right = left + timedelta(days=1)
    with pytest.raises(ValueError, match="inconsistent"):
        recorded_window(skipped, left, right, right)
    partial = replace(cut, partial_marks=frozenset({first}))
    assert recorded_window(partial, left, right, right).active == timedelta(minutes=20)
    assert c.session_groups(scope, partial) == rows


def test_routine_start_uses_first_real_candidate_across_gaps_and_checkpoint_windows() -> None:
    from datetime import date, time

    from dante.modules.temporal.occurrence import RecurrenceHistoryEntry
    from dante.modules.temporal.recurrence import CalendarRecurrence
    from dante.modules.temporal.series_progress import _first_start

    zone = "Europe/Rome"
    spec = CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="open",
        expected_occurrence_count=None,
        effective_from=date(2027, 3, 28),
        effective_until=None,
        pattern_code="daily",
        interval_count=1,
        clock_basis_code="named_zone",
        zone_id=zone,
        pattern_anchor_date=None,
        wall_times=(time(2, 30),),
        weekdays=(),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy="skip_civil_candidate",
        ambiguous_local_time_policy="earlier",
    )

    def start_of(rule: CalendarRecurrence) -> datetime | None:
        return _first_start((RecurrenceHistoryEntry(uuid7(), NOW, None, rule),), zone)

    assert start_of(spec) == datetime(2027, 3, 29, 0, 30, tzinfo=UTC)
    assert start_of(replace(spec, wall_times=())) is None
    assert (
        start_of(replace(spec, range_kind="until_boundary", effective_until=date(2027, 3, 29)))
        is None
    )
    distant = replace(
        spec,
        pattern_code="weekly_weekdays",
        weekdays=(1,),
        pattern_anchor_date=date(2027, 3, 22),
        interval_count=16,
    )
    assert start_of(distant) == datetime(2027, 7, 12, 0, 30, tzinfo=UTC)


def test_goal_credits_need_current_attribution_and_do_not_multiply_personal_time() -> None:
    session = row(30)
    a, b = uuid7(), uuid7()
    first = criteria.Credit(a, GROUP, session.ref, 1, session.basis)
    second = replace(first, goal=b)
    result = criteria.attribute(GROUP, NOW, (session, session), (first, second, second))
    assert dict(result.goals) == {a: 30, b: 30}
    assert result.personal == 30
    assert criteria.attribute(GROUP, NOW, (session,), (second, first)) == result
    for denied in (
        replace(second, cohort=replace(GROUP, subject=uuid7())),
        replace(second, revision=2),
        replace(second, basis=(uuid7(),)),
    ):
        with pytest.raises(ValueError, match="credit"):
            criteria.attribute(GROUP, NOW, (session,), (first, denied))
    with pytest.raises(ValueError, match="credit"):
        criteria.attribute(GROUP, NOW, (session,), (first,), withdrawn=frozenset(session.basis))
    changed = replace(session, revision=2, basis=(uuid7(),), received=NOW + DAY)
    assert criteria.attribute(GROUP, NOW, (session, changed), (first, second)) == result
    with pytest.raises(ValueError, match="credit"):
        criteria.attribute(GROUP, NOW + DAY, (changed, session), (first, second))


@pytest.mark.parametrize("required", [1, 3, 7])
def test_frequency_cannot_borrow_completions_from_another_window(required: int) -> None:
    later = replace(GROUP, window=Span(NOW, NOW + 7 * DAY), revision=uuid7())
    cutoff = later.window.end
    rows = tuple(row(10) for _ in range(2 * required))
    left = estimate(GROUP, cutoff, rows, population=proof(*(r.ref for r in rows)))
    right = estimate(later, cutoff, (), population=replace(proof(), need=later.revision))
    windows = (GROUP, later)
    report = criteria.frequency_by_window(windows, (right, left), required)
    assert report.verdict == criteria.Verdict.NO
    assert report.satisfied == 1
    extra = tuple(
        replace(
            row(10),
            cohort=later,
            event=NOW,
            received=cutoff,
            active=(Span(NOW, NOW + timedelta(minutes=10)),),
            occupied=(Span(NOW, NOW + timedelta(minutes=10)),),
        )
        for _ in range(required)
    )
    complete = estimate(
        later,
        cutoff,
        extra,
        population=replace(proof(*(r.ref for r in extra)), need=later.revision),
    )
    assert (
        criteria.frequency_by_window(windows, (complete, left), required).verdict
        == criteria.Verdict.YES
    )
    assert [r.measure.low for r in report.windows] == [2 * required, 0]
    assert all(r.accepted is None for r in report.windows)
    # Omitted, open and unbounded are not equivalent to a proven zero.
    assert (
        criteria.frequency_by_window(windows, (left,), required).verdict == criteria.Verdict.UNKNOWN
    )
    for other in (replace(right, expected=None), replace(right, as_of=NOW)):
        first = replace(left, as_of=other.as_of)
        assert (
            criteria.frequency_by_window(windows, (first, other), required).verdict
            == criteria.Verdict.UNKNOWN
        )
    for invalid in (
        (left, left),
        (left, replace(right, as_of=NOW)),
        (left, replace(right, cohort=replace(later, subject=uuid7()))),
        (left, replace(right, invalidators=left.invalidators)),
    ):
        with pytest.raises(ValueError, match="window"):
            criteria.frequency_by_window(windows, invalid, required)
    with pytest.raises(ValueError, match="window"):
        criteria.frequency_by_window((GROUP, GROUP), (left,), required)


def test_cumulative_readings_require_explicit_restarts_and_same_unit() -> None:
    counter = uuid7()

    def reading(i: int, value: int) -> criteria.Reading:
        return criteria.Reading(
            counter, "km", uuid7(), 1, START + i * timedelta(minutes=1), NOW, Fraction(value)
        )

    start, a, b, c = (reading(i, n) for i, n in enumerate((0, 40, 60, 75)))
    result = criteria.cumulative(start, (c, b, a, b), NOW)
    assert result.increments == tuple(map(Fraction, (40, 20, 15)))
    assert result.total == 75
    reset = reading(4, 7)
    with pytest.raises(ValueError, match="reset"):
        criteria.cumulative(start, (a, b, c, reset), NOW)
    fresh = replace(reset, restart=Fraction(2))
    assert criteria.cumulative(start, (a, b, c, fresh), NOW).total == 80
    # A reset can be real even if the next reading exceeds the old value.
    assert criteria.cumulative(a, (replace(b, restart=Fraction(5)),), NOW).total == 55
    correction = replace(c, revision=2, received=NOW + DAY, value=Fraction(145, 2))
    assert criteria.cumulative(start, (a, correction, c, b), NOW) == result
    assert criteria.cumulative(start, (a, correction, c, b), NOW + DAY).total == Fraction(145, 2)
    for invalid in (
        replace(c, unit="mi"),
        replace(c, counter=uuid7()),
        replace(c, value=Fraction(73)),
        replace(c, ref=uuid7()),
    ):
        with pytest.raises(ValueError, match="counter"):
            criteria.cumulative(start, (a, b, c, invalid), NOW)


def test_observation_identity_compares_event_and_receipt_as_instants() -> None:
    from typing import Any

    repeated = datetime(2026, 10, 25, 2, 30, tzinfo=ZoneInfo("Europe/Rome"))
    later = repeated.replace(fold=1)
    group = replace(GROUP, window=Span(repeated - DAY, repeated + DAY))
    original = replace(row(None, State.UNVERIFIED), cohort=group, event=repeated, received=repeated)
    equivalent = replace(
        original, event=repeated.astimezone(UTC), received=repeated.astimezone(UTC)
    )
    assert original == equivalent
    for changed in (
        replace(original, received=later),
        replace(original, event=later, received=later),
    ):
        for pair in ((original, changed), (changed, original)):
            with pytest.raises(ValueError, match="ambiguous revision"):
                estimate(group, later, pair)
            assert estimate(group, repeated, pair).unverified == 1
    raw: Any = State.COMPLETE.value
    with pytest.raises(ValueError, match="missing state, origin or revision"):
        replace(row(15), revision=True)
    with pytest.raises(ValueError, match="missing state, origin or revision"):
        replace(row(15), state=raw)


@pytest.mark.parametrize("size", [0, 1, 4])
def test_withdrawn_inventory_never_establishes_a_denominator(size: int) -> None:
    rows = tuple(row(15 + i) for i in range(size))
    inventory = proof(*(item.ref for item in rows), uuid7())
    sources = (*inventory.sources, replace(inventory.sources[0], source=uuid7()))
    inventory = replace(inventory, sources=sources)
    assert estimate(GROUP, NOW, rows, population=inventory).expected == size + 1
    for source in sources:
        actual = estimate(
            GROUP, NOW, rows, population=inventory, withdrawn=frozenset({source.source})
        )
        assert actual == estimate(GROUP, NOW, rows)
        assert actual.completions == (size, None)
        assert actual.coverage is None


def test_certified_recording_copies_retain_origins_without_extra_minutes() -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.estimates import Acquisition, Trace

    fact = row(23)
    root = uuid7()
    version = fact.basis[0]
    population = proof(fact.ref)
    for kind in Acquisition:
        main = Trace(root, version, root, kind, False)
        copied = Trace(root, version, uuid7(), Acquisition.IMPORT, False)
        original = replace(fact, lineage=(main,))
        replica = replace(fact, lineage=(copied,))
        for order in permutations((original, replica, replica)):
            result = estimate(GROUP, NOW, order, population=population)
            assert result.observed == 1
            assert result.active == 23
            assert result.coverage == 1
            assert result.lineage == ((fact.ref, tuple(sorted((main, copied)))),)
            assert estimate(GROUP, NOW, order, withdrawn=frozenset({copied.source})).lineage == (
                (fact.ref, (main,)),
            )
            for withdrawn in (root, version):
                lost = estimate(
                    GROUP, NOW, order, population=population, withdrawn=frozenset({withdrawn})
                )
                assert not lost.observed
                assert not lost.lineage
                assert lost.expected is None
        for incompatible in (
            replace(replica, lineage=(replace(copied, root=uuid7()),)),
            replace(original, lineage=(replace(main, corrected=True),)),
            replace(replica, lineage=(replace(copied, corrected=True),)),
            replace(replica, event=START + timedelta(seconds=1)),
            fact,
        ):
            with pytest.raises(ValueError, match="ambiguous"):
                estimate(GROUP, NOW, (original, incompatible))
            fixed = replace(original, revision=2)
            assert estimate(GROUP, NOW, (original, incompatible, fixed)).observed == 1
    with pytest.raises(ValueError, match="lineage"):
        replace(fact, lineage=(replace(main, version=uuid7()),))
    with pytest.raises(ValueError, match="lineage"):
        estimate(GROUP, NOW, (original, replace(original, ref=uuid7())))
    independent = replace(fact, ref=uuid7(), basis=(uuid7(),))
    assert estimate(GROUP, NOW, (original, independent)).observed == 2
