"""Half-open windows for periodic capacity. No work lease is acquired here."""

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


@dataclass(frozen=True, slots=True, order=True)
class Outage:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        for key in ("start", "end"):
            at = getattr(self, key)
            if at.utcoffset() is None:
                raise ValueError("invalid_maintenance")
            object.__setattr__(self, key, at.astimezone(UTC))
        if self.end <= self.start:
            raise ValueError("invalid_maintenance")


@dataclass(frozen=True, slots=True)
class Grid:
    first: datetime
    end: datetime
    step: timedelta
    span: timedelta

    def __post_init__(self) -> None:
        for key in ("first", "end"):
            at = getattr(self, key)
            if at.utcoffset() is None:
                raise ValueError("invalid_grid")
            object.__setattr__(self, key, at.astimezone(UTC))
        if not timedelta() < self.span <= self.step or self.first >= self.end:
            raise ValueError("invalid_grid")

    def hits(self, outage: Outage) -> bool:
        # First slot with a finish strictly after the start of maintenance.
        offset = max(0, (outage.start - self.first - self.span) // self.step + 1)
        return offset * self.step < min(outage.end, self.end) - self.first


@dataclass(frozen=True, slots=True)
class Calendar:
    places: int
    per_owner: int
    commitments: tuple[tuple[Grid, bool], ...]

    def fits(self, request: Grid) -> bool:
        """All grids in a lane have one period, with independent UTC phases.

        Existing grids have started by the second requested position. From
        then on each overlap repeats or disappears. Only the first two
        windows need a sweep, independent of the number of repetitions.
        """
        if self.places < 1 or self.per_owner < 1:
            return False
        for offset in (timedelta(), request.step):
            if offset >= request.end - request.first:
                break
            at = request.first + offset
            all_changes: Counter[timedelta] = Counter()
            own_changes: Counter[timedelta] = Counter()
            for other, owned in self.commitments:
                if other.step != request.step or other.first - request.first > request.step:
                    return False
                # A position can intersect the preceding and the next slot.
                i = max(0, (at - other.first) // other.step)
                for k in (i, i + 1):
                    start = (other.first - at) + k * other.step
                    if start >= request.span or start >= other.end - at:
                        break
                    end = min(request.span, start + other.span)
                    start = max(start, timedelta())
                    if start < end:
                        all_changes[start] += 1
                        all_changes[end] -= 1
                        if owned:
                            own_changes[start] += 1
                            own_changes[end] -= 1
            total = own = 1
            for point in sorted(all_changes):
                total += all_changes[point]
                own += own_changes[point]
                if total > self.places or own > self.per_owner:
                    return False
        return True
