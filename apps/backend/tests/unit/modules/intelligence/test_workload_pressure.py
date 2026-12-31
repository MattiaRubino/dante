"""Disjoint resource work, pressure limits and recovery pacing."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.pressure import Backlog, Ramp, Rate, pressure
from dante.modules.intelligence.application.sizing import Resource


def test_pressure_combines_work_per_resource_with_no_double_count_or_false_clearance() -> None:
    cpu, io = Resource.CPU, Resource.IO
    rates = {cpu: Rate(20, 1, 3, 5, 7), io: Rate(100, 5, 7, 5, 3)}
    a = Backlog(2, timedelta(minutes=2), timedelta(minutes=30), 0, 0, 0, ((cpu, 20), (io, 2)))
    b = Backlog(100, timedelta(minutes=7), timedelta(minutes=13), 3, 0, 0, ((cpu, 1), (io, 170)))
    x, y = uuid7(), uuid7()
    mixed = pressure([(x, a), (y, b), (x, a)], rates)
    assert mixed.service == {cpu: 21, io: 172}
    assert mixed.minimum_minutes == Fraction(21, 4)
    assert (mixed.oldest_wait, mixed.minimum_slack, mixed.expired) == (b.age, b.slack, 3)
    assert mixed.pending == 102
    for incoming in (11, 12):
        stalled = pressure([(x, a)], {**rates, cpu: replace(rates[cpu], incoming=incoming)})
        assert stalled.saturated == {cpu}
        assert stalled.minimum_minutes is None
    assert pressure([(x, a)], {cpu: rates[cpu]}).minimum_minutes is None
    for change in (
        replace(a, retained=1),
        replace(a, late=1, slack=timedelta()),
        replace(a, service=None),
    ):
        assert pressure([(x, change)], rates).minimum_minutes is None
    with pytest.raises(ValueError, match="different_queue_sample"):
        pressure([(x, a), (x, b)], rates)
    with pytest.raises(ValueError, match="overcommitted_capacity"):
        Rate(10, 4, 3, 4, 0)
    assert pressure([], rates).minimum_minutes == 0


def test_progression_never_opens_early_or_accepts_an_ambiguous_schedule() -> None:
    at = datetime(2027, 1, 1, tzinfo=UTC)
    later = at + timedelta(seconds=30)
    ramp = Ramp(((at, 1), (later, 6)))
    assert ramp.ceiling(at - timedelta.resolution) == 0
    assert ramp.ceiling(at) == 1
    assert ramp.ceiling(later) == 6
    for invalid in (((at, 2), (later, 1)), ((at, 2), (at, 3)), ((at, 0),), ()):
        with pytest.raises(ValueError, match="invalid_ramp"):
            Ramp(invalid)
