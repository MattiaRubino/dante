"""Recovery pressure measured in resource microseconds per minute.

Independent resources may make progress in parallel. This reports a lower
bound, not an execution plan or a guarantee of deadline completion.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from uuid import UUID

from .exposure import count
from .sizing import Resource


@dataclass(frozen=True, slots=True)
class Rate:
    capacity: int
    controls: int
    reconciliation: int
    interactive: int
    incoming: int

    def __post_init__(self) -> None:
        if sum(count(x) for x in (self.controls, self.reconciliation, self.interactive)) > count(
            self.capacity
        ):
            raise ValueError("overcommitted_capacity")
        count(self.incoming)

    @property
    def remaining(self) -> int:
        return (
            self.capacity - self.controls - self.reconciliation - self.interactive - self.incoming
        )


@dataclass(frozen=True, slots=True)
class Backlog:
    pending: int
    age: timedelta | None
    slack: timedelta | None
    expired: int
    retained: int
    late: int
    service: tuple[tuple[Resource, int], ...] | None

    def __post_init__(self) -> None:
        for amount in (self.pending, self.expired, self.retained, self.late):
            count(amount)
        if self.pending or self.late:
            if (
                self.age is None
                or self.age < timedelta()
                or self.slack is None
                or (self.slack <= timedelta()) != bool(self.late)
            ):
                raise ValueError("invalid_queue_timing")
        elif self.age is not None or self.slack is not None:
            raise ValueError("unexpected_queue_timing")
        if self.service is not None:
            if not isinstance(self.service, tuple) or len(dict(self.service)) != len(self.service):
                raise ValueError("invalid_service")
            if bool(self.pending) != bool(self.service) or any(
                not isinstance(key, Resource) or not count(value) for key, value in self.service
            ):
                raise ValueError("invalid_service")


@dataclass(frozen=True, slots=True)
class Pressure:
    pending: int
    expired: int
    retained: int
    late: int
    oldest_wait: timedelta | None
    minimum_slack: timedelta | None
    service: dict[Resource, int]
    saturated: frozenset[Resource]
    unknown: int
    minimum_minutes: Fraction | None


def pressure(rows: Iterable[tuple[UUID, Backlog]], rates: Mapping[Resource, Rate]) -> Pressure:
    """Combine disjoint cohorts at one cut. Duplicate delivery counts once."""
    if any(
        not isinstance(key, Resource) or not isinstance(rate, Rate) for key, rate in rates.items()
    ):
        raise ValueError("invalid_rates")
    samples: dict[UUID, Backlog] = {}
    work: Counter[Resource] = Counter()
    for ref, queue in rows:
        if not isinstance(ref, UUID) or not isinstance(queue, Backlog):
            raise ValueError("invalid_cohort")
        if ref in samples:
            if samples[ref] != queue:
                raise ValueError("different_queue_sample")
            continue
        samples[ref] = queue
        if queue.service:
            work.update(dict(queue.service))
    values = samples.values()
    retained = sum(q.retained for q in values)
    late = sum(q.late for q in values)
    unknown = sum(q.pending for q in values if q.service is None)
    blocked = frozenset(r for r in work if r not in rates or rates[r].remaining <= 0)
    estimate = (
        None
        if retained or late or unknown or blocked
        else max(
            (Fraction(total, rates[r].remaining) for r, total in work.items()), default=Fraction()
        )
    )
    return Pressure(
        sum(q.pending for q in values),
        sum(q.expired for q in values),
        retained,
        late,
        max((q.age for q in values if q.age is not None), default=None),
        min((q.slack for q in values if q.slack is not None), default=None),
        dict(work),
        blocked,
        unknown,
        estimate,
    )


@dataclass(frozen=True, slots=True)
class Ramp:
    """Operator-authorized ceilings after successful verification, in UTC."""

    steps: tuple[tuple[datetime, int], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.steps, tuple) or not self.steps:
            raise ValueError("invalid_ramp")
        normalized: list[tuple[datetime, int]] = []
        for at, places in self.steps:
            if at.utcoffset() is None or not count(places):
                raise ValueError("invalid_ramp")
            at = at.astimezone(UTC)
            if normalized and (at <= normalized[-1][0] or places <= normalized[-1][1]):
                raise ValueError("invalid_ramp")
            normalized.append((at, places))
        object.__setattr__(self, "steps", tuple(normalized))

    def ceiling(self, at: datetime) -> int:
        if at.utcoffset() is None:
            raise ValueError("invalid_clock")
        now = at.astimezone(UTC)
        return next((places for start, places in reversed(self.steps) if start <= now), 0)
