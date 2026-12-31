"""Private C21 sizing studies over complete, bounded replay runs.

Correlate raw cases only in the evaluator. Neither the samples nor the output
are metric labels, admission thresholds or proof of service in production.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from fractions import Fraction
from uuid import UUID

from .cost_report import Evaluation
from .exposure import Result, Window, count


class Resource(StrEnum):
    QUEUE = "queue"
    CONNECTION_WAIT = "connection_wait"
    CONNECTION = "connection"
    CPU = "cpu"
    GPU = "gpu"
    MEMORY_BYTES = "memory_bytes"
    MODEL = "model"
    IO = "io"


class State(StrEnum):
    NATIVE = "native"
    COLD = "cold"
    WARM = "warm"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Span:
    """One simultaneous resource claim, offsets relative to request arrival."""

    resource: Resource
    start_ms: int
    end_ms: int
    units: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.resource, Resource)
            or not count(self.units)
            or count(self.start_ms) >= count(self.end_ms)
        ):
            raise ValueError("invalid_resource_interval")


@dataclass(frozen=True, slots=True, repr=False)
class Sample:
    evaluation: Evaluation
    owner: UUID
    environment: UUID
    arrived: datetime
    state: State
    spans: tuple[Span, ...]
    saturated: bool
    reconciled: bool
    first_useful_ms: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    recomputations: int | None = None

    def __post_init__(self) -> None:
        request = self.evaluation.sample
        if (
            not isinstance(self.state, State)
            or not isinstance(self.owner, UUID)
            or not isinstance(self.environment, UUID)
            or self.arrived.utcoffset() is None
            or type(self.saturated) is not bool
            or type(self.reconciled) is not bool
            or not isinstance(self.spans, tuple)
            or any(
                not isinstance(span, Span) or span.end_ms > request.elapsed_ms
                for span in self.spans
            )
            or (
                self.first_useful_ms is not None
                and count(self.first_useful_ms) > request.elapsed_ms
            )
        ):
            raise ValueError("invalid_capacity_sample")
        object.__setattr__(self, "arrived", self.arrived.astimezone(UTC))
        for value in (self.input_tokens, self.output_tokens, self.recomputations):
            if value is not None:
                count(value)
        if self.state is State.NATIVE and (
            request.attempts
            or self.input_tokens
            or self.output_tokens
            or any(span.resource is Resource.MODEL for span in self.spans)
        ):
            raise ValueError("inconsistent_native_work")


@dataclass(frozen=True, slots=True)
class Distribution:
    measured: int
    p50: int | None
    p95: int | None
    p99: int | None


def distribution(values: Iterable[int | None]) -> Distribution:
    ordered = sorted(x for x in values if x is not None)
    n = len(ordered)

    def rank(p: int) -> int | None:
        return ordered[(n * p - 1) // 100] if n else None

    return Distribution(n, rank(50), rank(95), rank(99))


@dataclass(frozen=True, slots=True)
class Occupancy:
    requests: int
    duration_ms: Distribution
    peak_units: int
    mean_units: Fraction


@dataclass(frozen=True, slots=True)
class Load:
    received: int
    ordinary_per_second: Fraction
    peak_per_second: Fraction
    largest_owner_share: Fraction
    outcomes: dict[Result, int]
    model_states: dict[State, int]
    saturated: int
    reconciled: int
    qualified_on_time: int
    first_useful_ms: Distribution
    qualified_ms: Distribution
    elapsed_ms: Distribution
    input_tokens: Distribution
    output_tokens: Distribution
    recomputations: Distribution
    resources: dict[Resource, Occupancy]


def _occupancy(intervals: list[tuple[int, Span]], requests: int, duration: int) -> Occupancy:
    changes: Counter[int] = Counter()
    occupied = 0
    for start, span in intervals:
        changes[start + span.start_ms * 1000] += span.units
        changes[start + span.end_ms * 1000] -= span.units
        occupied += (span.end_ms - span.start_ms) * span.units
    # Merge starts and ends at each instant before computing the peak.
    peak = active = 0
    for at in sorted(changes):
        active += changes[at]
        peak = max(peak, active)
    return Occupancy(
        requests,
        distribution(span.end_ms - span.start_ms for _, span in intervals),
        peak,
        Fraction(occupied * 1000, duration),
    )


def _population(rows: Iterable[Sample]) -> dict[UUID, Sample]:
    unique: dict[UUID, Sample] = {}
    scope = None
    for row in rows:
        key = row.evaluation.case
        request = row.evaluation.sample
        group = (row.environment, request.family, request.configuration)
        if scope is not None and group != scope:
            raise ValueError("mixed_capacity_study")
        scope = group
        if unique.setdefault(key, row) != row:
            raise ValueError("conflicting_capacity_sample")
    if not unique:
        raise ValueError("empty_capacity_study")
    return unique


def measure(rows: Iterable[Sample], window: Window, peak_interval: timedelta) -> Load:
    """One family/configuration/environment. The interval must cover the whole run."""
    batch = _population(rows).values()
    width = peak_interval // timedelta.resolution
    duration = (window.end - window.start) // timedelta.resolution
    if not 0 < width <= duration:
        raise ValueError("invalid_peak_interval")
    arrivals = []
    intervals: dict[Resource, list[tuple[int, Span]]] = defaultdict(list)
    measured: Counter[Resource] = Counter()
    for row in batch:
        start = (row.arrived - window.start) // timedelta.resolution
        if not 0 <= start < duration or start + row.evaluation.sample.elapsed_ms * 1000 > duration:
            raise ValueError("incomplete_capacity_window")
        arrivals.append(start)
        measured.update({span.resource for span in row.spans})
        for span in row.spans:
            intervals[span.resource].append((start, span))
    arrivals.sort()
    left = peak = 0
    for right, at in enumerate(arrivals):
        while at - arrivals[left] >= width:
            left += 1
        peak = max(peak, right - left + 1)
    n = len(batch)
    requests = [row.evaluation.sample for row in batch]
    qualified = [r for r in requests if r.result is Result.QUALIFIED]
    return Load(
        received=n,
        ordinary_per_second=Fraction(n * 1000000, duration),
        peak_per_second=Fraction(peak * 1000000, width),
        largest_owner_share=Fraction(max(Counter(row.owner for row in batch).values()), n),
        outcomes=dict(Counter(r.result for r in requests)),
        model_states=dict(Counter(row.state for row in batch)),
        saturated=sum(row.saturated for row in batch),
        reconciled=sum(row.reconciled for row in batch),
        qualified_on_time=sum(r.on_time for r in qualified),
        first_useful_ms=distribution(row.first_useful_ms for row in batch),
        qualified_ms=distribution(r.elapsed_ms for r in qualified),
        elapsed_ms=distribution(r.elapsed_ms for r in requests),
        input_tokens=distribution(row.input_tokens for row in batch),
        output_tokens=distribution(row.output_tokens for row in batch),
        recomputations=distribution(row.recomputations for row in batch),
        resources={k: _occupancy(v, measured[k], duration) for k, v in intervals.items()},
    )


def compare(
    baseline: Iterable[Sample],
    candidate: Iterable[Sample],
    window: Window,
    peak_interval: timedelta,
) -> tuple[Load, Load]:
    """Pair replay cases before aggregating. Same arrival trace and permissions."""
    first, second = _population(baseline), _population(candidate)
    if first.keys() != second.keys():
        raise ValueError("unpaired_capacity_study")
    for key, a in first.items():
        b = second[key]
        x, y = a.evaluation, b.evaluation
        if (a.owner, a.environment, a.arrived, x.sample.family, x.permissions) != (
            b.owner,
            b.environment,
            b.arrived,
            y.sample.family,
            y.permissions,
        ) or x.sample.configuration == y.sample.configuration:
            raise ValueError("incompatible_capacity_study")
    return measure(first.values(), window, peak_interval), measure(
        second.values(), window, peak_interval
    )
