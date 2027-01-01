"""Private C21 sizing studies over complete, bounded replay runs.

Correlate raw cases only in the evaluator. Neither the samples nor the output
are metric labels, admission thresholds or proof of service in production.
"""

from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable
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


def _peak(changes: Counter[int]) -> int:
    # Merge starts and ends at each instant before computing the peak.
    peak = active = 0
    for at in sorted(changes):
        active += changes[at]
        peak = max(peak, active)
    return peak


def _occupancy(intervals: list[tuple[int, Span]], requests: int, duration: int) -> Occupancy:
    changes: Counter[int] = Counter()
    occupied = 0
    for start, span in intervals:
        changes[start + span.start_ms * 1000] += span.units
        changes[start + span.end_ms * 1000] -= span.units
        occupied += (span.end_ms - span.start_ms) * span.units
    return Occupancy(
        requests,
        distribution(span.end_ms - span.start_ms for _, span in intervals),
        _peak(changes),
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
    return _measure(_population(rows).values(), window, peak_interval)


def _measure(batch: Collection[Sample], window: Window, peak_interval: timedelta) -> Load:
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


def _check_pair(first: dict[UUID, Sample], second: dict[UUID, Sample]) -> None:
    if first.keys() != second.keys():
        raise ValueError("unpaired_capacity_study")
    for key, a in first.items():
        b = second[key]
        x, y = a.evaluation, b.evaluation
        if (
            (a.owner, a.environment, a.arrived, x.sample.family, x.permissions)
            != (
                b.owner,
                b.environment,
                b.arrived,
                y.sample.family,
                y.permissions,
            )
            or x.sample.configuration == y.sample.configuration
            or (a.state is b.state is State.NATIVE and x.work_units != y.work_units)
        ):
            raise ValueError("incompatible_capacity_study")


def compare(
    baseline: Iterable[Sample],
    candidate: Iterable[Sample],
    window: Window,
    peak_interval: timedelta,
) -> tuple[Load, Load]:
    """Pair replay cases before aggregating. Same arrival trace and permissions."""
    first, second = _population(baseline), _population(candidate)
    _check_pair(first, second)
    return _measure(first.values(), window, peak_interval), _measure(
        second.values(), window, peak_interval
    )


@dataclass(frozen=True, slots=True)
class NativeComparison:
    baseline: Load
    shared: Load
    paired_qualified_delta_ms: Distribution
    outcomes: dict[tuple[Result, Result], int]
    lost_on_time: int
    gained_on_time: int


@dataclass(frozen=True, slots=True)
class SharedStudy:
    native: dict[str, NativeComparison]
    added: dict[str, Load]
    overlapping_requests: dict[str, int]
    baseline_peaks: dict[Resource, int]
    shared_peaks: dict[Resource, int]
    simultaneous: dict[Resource, timedelta]


def _families(rows: Iterable[Sample]) -> dict[str, dict[UUID, Sample]]:
    groups: dict[str, dict[UUID, Sample]] = defaultdict(dict)
    cases: dict[UUID, Sample] = {}
    scope = None
    for row in rows:
        obs = row.evaluation.sample
        group = row.environment, obs.configuration
        if scope is not None and group != scope:
            raise ValueError("mixed_capacity_run")
        scope = group
        key = row.evaluation.case
        if cases.setdefault(key, row) != row:
            raise ValueError("conflicting_capacity_sample")
        groups[obs.family][key] = row
    if not groups:
        raise ValueError("empty_capacity_study")
    return dict(groups)


def _events(groups: Iterable[dict[UUID, Sample]], start: datetime) -> dict[Resource, Counter[int]]:
    events: dict[Resource, Counter[int]] = defaultdict(Counter)
    for group in groups:
        for row in group.values():
            offset = (row.arrived - start) // timedelta.resolution
            for span in row.spans:
                changes = events[span.resource]
                changes[offset + span.start_ms * 1000] += span.units
                changes[offset + span.end_ms * 1000] -= span.units
    return events


def _joint_peak(native: Counter[int], added: Counter[int]) -> tuple[int, timedelta]:
    """Wall time with simultaneous claims on both sides, independent of units."""
    left = right = peak = previous = shared = 0
    for at in sorted(native.keys() | added.keys()):
        if left and right:
            shared += at - previous
        left += native[at]
        right += added[at]
        peak = max(peak, left + right)
        previous = at
    return peak, timedelta(microseconds=shared)


def compare_shared(
    baseline: Iterable[Sample],
    candidate: Iterable[Sample],
    window: Window,
    peak_interval: timedelta,
) -> SharedStudy:
    """Compare native replay with additional families on one common arrival axis.

    Each run has one configuration and globally unique case keys. Match planned
    arrivals, including dispatch lag in elapsed time. Count request overlap
    separately from simultaneous resource use. A missed or unsuccessful
    completion stays in the load even when there is no paired latency delta.
    """
    before, after = _families(baseline), _families(candidate)
    if not before.keys() < after.keys():
        raise ValueError("unpaired_shared_study")
    native: dict[str, NativeComparison] = {}
    intervals: list[tuple[datetime, datetime]] = []
    for family, first in before.items():
        second = after[family]
        _check_pair(first, second)
        baseline_load = _measure(first.values(), window, peak_interval)
        shared_load = _measure(second.values(), window, peak_interval)
        deltas = []
        transitions: Counter[tuple[Result, Result]] = Counter()
        lost = gained = 0
        for key, row in first.items():
            current = second[key]
            if row.state is not State.NATIVE or current.state is not State.NATIVE:
                raise ValueError("expected_native_work")
            a, b = row.evaluation.sample, current.evaluation.sample
            transitions[a.result, b.result] += 1
            timely_before = a.result is Result.QUALIFIED and a.on_time
            timely_after = b.result is Result.QUALIFIED and b.on_time
            lost += timely_before and not timely_after
            gained += timely_after and not timely_before
            if a.result is b.result is Result.QUALIFIED:
                deltas.append(b.elapsed_ms - a.elapsed_ms)
            if b.elapsed_ms:
                intervals.append(
                    (current.arrived, current.arrived + timedelta(milliseconds=b.elapsed_ms))
                )
        native[family] = NativeComparison(
            baseline_load,
            shared_load,
            distribution(deltas),
            dict(transitions),
            lost,
            gained,
        )

    # Prefix maxima also cover a long request surrounding shorter ones.
    intervals.sort()
    starts: list[datetime] = []
    ends: list[datetime] = []
    for start, end in intervals:
        starts.append(start)
        ends.append(max(ends[-1], end) if ends else end)
    added: dict[str, Load] = {}
    overlaps: dict[str, int] = {}
    for family in sorted(after.keys() - before.keys()):
        batch = after[family].values()
        added[family] = _measure(batch, window, peak_interval)
        concurrent = 0
        for row in batch:
            duration = row.evaluation.sample.elapsed_ms
            idx = bisect_left(starts, row.arrived + timedelta(milliseconds=duration))
            if duration and idx and ends[idx - 1] > row.arrived:
                concurrent += 1
        if not concurrent:
            raise ValueError("no_shared_work")
        overlaps[family] = concurrent
    baseline_peaks = {
        r: _peak(events) for r, events in _events(before.values(), window.start).items()
    }
    common = _events((after[name] for name in native), window.start)
    extra = _events((after[name] for name in added), window.start)
    shared_peaks = {}
    simultaneous = {}
    for resource in common.keys() | extra.keys():
        shared_peaks[resource], simultaneous[resource] = _joint_peak(
            common[resource], extra[resource]
        )
    return SharedStudy(native, added, overlaps, baseline_peaks, shared_peaks, simultaneous)
