"""Cross-check the compressed calendar against actual discrete occupancy."""

from datetime import UTC, datetime, timedelta
from random import Random
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.future_capacity import Calendar, Grid, Outage

NOW = datetime(2027, 10, 31, 0, 50, tzinfo=UTC)
TICK = timedelta(microseconds=1)


def test_periodic_peak_matches_expansion_across_offsets_durations_and_owner_limits() -> None:
    random = Random(471)  # noqa: S311 - repeatable calendar samples only
    for _ in range(1500):
        step = random.randint(1, 17)
        count = random.randint(1, 9)
        width = random.randint(1, step)
        places = random.randint(1, 4)
        limit = random.randint(1, 4)
        commitments = []
        usage = [0] * (step * count)
        own = [0] * (step * count)
        for _ in range(random.randrange(9)):
            offset = random.randint(-10 * step, step)
            span = random.randint(1, step)
            end = offset + step * random.randint(1, 19)
            same = random.choice((True, False))
            other = Grid(NOW + offset * TICK, NOW + end * TICK, step * TICK, span * TICK)
            commitments.append((other, same))
            for start in range(offset, end, step):
                for i in range(max(0, start), min(start + span, len(usage))):
                    usage[i] += 1
                    own[i] += int(same)
        expected = all(
            usage[i] < places and own[i] < limit for i in range(len(usage)) if i % step < width
        )
        request = Grid(NOW, NOW + step * count * TICK, step * TICK, width * TICK)
        assert Calendar(places, limit, tuple(commitments)).fits(request) is expected


def test_outage_and_grid_edges_use_instants_and_preserve_the_repeated_hour() -> None:
    zone = ZoneInfo("Europe/Rome")
    step = timedelta(minutes=15)
    grid = Grid(NOW.astimezone(zone), NOW + step * 5, step, timedelta(seconds=11))
    for k in range(-1, 7):
        start = NOW + k * step
        for offset in (-11_000_000, -1, 0, 10_999_999, 11_000_000):
            at = start + offset * TICK
            blackout = Outage(at.astimezone(zone), (at + TICK).astimezone(zone))
            assert grid.hits(blackout) == (0 <= k < 5 and 0 <= offset < 11_000_000)
    assert grid.hits(Outage(NOW - step, NOW + step))
    with pytest.raises(ValueError, match="invalid_maintenance"):
        Outage(NOW, NOW)
    with pytest.raises(ValueError, match="invalid_grid"):
        Grid(NOW, NOW + step, step, step + TICK)


def test_calendar_never_expands_a_long_horizon_or_guesses_an_unknown_lane() -> None:
    grid = Grid(NOW, datetime.max.replace(tzinfo=UTC), timedelta(seconds=1), TICK)
    other = Grid(NOW + TICK, grid.end, grid.step, TICK)
    assert Calendar(1, 1, ((other, True),)).fits(grid)
    assert not Calendar(1, 1, ((grid, False),)).fits(grid)
    assert not Calendar(2, 2, ((Grid(NOW, grid.end, 2 * grid.step, TICK), False),)).fits(grid)
