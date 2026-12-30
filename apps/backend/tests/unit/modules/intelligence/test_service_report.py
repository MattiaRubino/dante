"""Closed service cohorts and independent observation populations."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from itertools import permutations, product
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.service_report import (
    ActivitySample,
    Exclusion,
    Finding,
    Obligation,
    Population,
    Qualification,
    Report,
    Stage,
    population,
    report,
)

START = datetime(2027, 10, 31, 0, 30, tzinfo=UTC)
END = START + timedelta(hours=1)
STEP = timedelta(microseconds=1)


def test_overlapping_pages_do_not_multiply_work_or_confuse_attempts_with_reads() -> None:
    work, a, b, c, r, s = (uuid7() for _ in range(6))
    first = ActivitySample(work, (a, b), (r,))
    second = ActivitySample(work, (b, c), (r, s))
    for parts in permutations((first, second, first)):
        assert population(parts) == Population(1, 3, 2)
    assert population((first, second, ActivitySample(uuid7(), (a,), (s,)))) == Population(2, 4, 3)
    assert population(()) == Population(0, 0, 0)


@pytest.mark.parametrize(("complete", "heartbeat"), list(product((False, True), repeat=2)))
def test_no_due_work_and_missing_telemetry_are_orthogonal(
    *, complete: bool, heartbeat: bool
) -> None:
    item = Obligation(uuid7(), uuid7(), Stage.PUBLICATION, END)
    facts = (item, replace(item, occasion=uuid7(), deadline=START - STEP))
    empty = report(
        facts,
        (),
        stage=Stage.PUBLICATION,
        start=START,
        end=END,
        as_of=END,
        complete=complete,
        heartbeat=heartbeat,
    )
    assert empty.status is (Qualification.NOT_APPLICABLE if complete else Qualification.INCOMPLETE)
    assert empty.bounds is None
    assert empty.due == 0
    assert empty.check_telemetry is not heartbeat


@pytest.mark.parametrize("stage", list(Stage))
def test_deadline_cohort_preserves_unknowns_and_rebuilds_without_double_counting(
    stage: Stage,
) -> None:
    local = ZoneInfo("Europe/Rome")
    assert START.astimezone(local).fold == 0
    assert END.astimezone(local).fold == 1
    work = uuid7()
    stages = tuple(Stage)
    first = Obligation(work, uuid7(), stage, START.astimezone(local))
    late, missed, unknown, withdrawn = (
        replace(first, occasion=uuid7(), deadline=END - STEP) for _ in range(4)
    )
    withdrawn = replace(withdrawn, excluded=Exclusion.STOPPED)
    others = tuple(replace(first, stage=other) for other in stages if other != stage)
    entries = (first, first, late, missed, unknown, withdrawn, withdrawn, *others)
    seen = Finding(first, 1, START, START - STEP)
    delayed = Finding(late, 1, END, late.deadline)
    absent = Finding(missed, 1, END, None, missed=True)
    proof = Finding(unknown, 2, END + STEP, START)
    old = Finding(unknown, 1, END, None)

    def measure(as_of: datetime, *, complete: bool = True) -> Report:
        return report(
            entries,
            (proof, seen, old, delayed, absent, seen, proof),
            stage=stage,
            start=START.astimezone(local),
            end=END.astimezone(local),
            as_of=as_of,
            complete=complete,
            heartbeat=True,
        )

    original = measure(END)
    assert original.status is Qualification.MEASURED
    assert original.excluded == ((Exclusion.STOPPED, 1),)
    assert (
        original.due,
        original.timely,
        original.late,
        original.missed,
        original.unknown,
    ) == (4, 1, 1, 1, 1)
    assert original.bounds == (Fraction(1, 4), Fraction(1, 2))
    corrected = measure(END + STEP)
    assert corrected.due == original.due
    assert corrected.unknown == 0
    assert corrected.bounds == (Fraction(1, 2), Fraction(1, 2))
    assert measure(END) == original
    assert measure(END + STEP, complete=False).bounds is None


def test_unknown_evidence_never_fills_an_inventory_gap_or_crosses_a_stage() -> None:
    item = Obligation(uuid7(), uuid7(), Stage.PUBLICATION, START)
    hidden = replace(item, stage=Stage.VISIBILITY)
    proof = Finding(item, 1, START, START - STEP)

    def read(items: tuple[Obligation, ...], facts: tuple[Finding, ...]) -> Report:
        return report(
            items,
            facts,
            start=START,
            end=END,
            stage=Stage.VISIBILITY,
            as_of=END,
            complete=True,
            heartbeat=False,
        )

    result = read((hidden,), (proof,))
    assert result.bounds == (Fraction(0), Fraction(1))
    assert result.unknown == 1
    assert result.check_telemetry
    published = replace(proof, obligation=hidden)
    with pytest.raises(ValueError, match="unmatched_obligation"):
        read((), (published,))
    with pytest.raises(ValueError, match="conflicting_obligation"):
        read((hidden, replace(hidden, deadline=END)), ())
    with pytest.raises(ValueError, match="conflicting_revision"):
        read((hidden,), (published, replace(published, happened=None)))
    for early in (START - STEP, START - timedelta(days=1)):
        with pytest.raises(ValueError, match="invalid_finding"):
            Finding(item, 1, early, None, missed=True)
        with pytest.raises(ValueError, match="invalid_finding"):
            Finding(item, 1, early, START)
    with pytest.raises(ValueError, match="invalid_finding"):
        Finding(replace(item, excluded=Exclusion.SUPERSEDED), 1, END, START)
    with pytest.raises(ValueError, match="invalid_window"):
        report(
            (item,),
            (),
            start=START,
            end=END,
            stage=item.stage,
            as_of=END - STEP,
            complete=True,
            heartbeat=True,
        )
