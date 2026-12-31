"""Offline C22 reports. No raw cases or request identities leave the comparison."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from uuid import UUID

from .exposure import Balance, Cohort, Observation, Result, Window, count, summarize
from .service_report import Finding, Obligation, Qualification, Report, Stage, report


@dataclass(frozen=True, slots=True, repr=False)
class Evaluation:
    """One final accounting snapshot per case and strategy, including failed work."""

    case: UUID
    permissions: frozenset[str]
    tariff: str
    cause: str
    estimate: int
    maximum: int
    work_units: int
    sample: Observation

    def __post_init__(self) -> None:
        if (
            not isinstance(self.case, UUID)
            or not isinstance(self.permissions, frozenset)
            or any(not isinstance(p, str) or not p.strip() for p in self.permissions)
            or not self.tariff.strip()
            or not self.cause.strip()
            or count(self.estimate) > count(self.maximum)
        ):
            raise ValueError("invalid_evaluation")
        count(self.work_units)

    @property
    def certain(self) -> int:
        return self.sample.local_nano + self.sample.provider.confirmed

    @property
    def upper(self) -> int:
        return self.sample.local_nano + self.sample.provider.total


@dataclass(frozen=True, slots=True)
class Variance:
    samples: int
    minimum_delta: int
    maximum_delta: int
    breached: int
    at_risk: int


@dataclass(frozen=True, slots=True)
class Comparison:
    baseline: Cohort
    candidate: Cohort
    estimates: dict[tuple[str, str, str], Variance]
    improved: int
    worsened: int
    tariff_changes: int
    latency_delta_ms: int
    avoided_units: int
    added_units: int
    additional_cost: tuple[int, int]

    @property
    def cost_per_net_gain(self) -> tuple[Fraction, Fraction] | None:
        gain = self.improved - self.worsened
        if gain <= 0:
            return None
        low, high = self.additional_cost
        return Fraction(low, gain), Fraction(high, gain)


def _index(rows: Iterable[Evaluation]) -> dict[UUID, Evaluation]:
    result = {}
    configuration = None
    for row in rows:
        if row.case in result or (
            configuration is not None and configuration != row.sample.configuration
        ):
            raise ValueError("mixed_or_duplicate_strategy")
        configuration = row.sample.configuration
        result[row.case] = row
    return result


def compare(
    baseline: Iterable[Evaluation], candidate: Iterable[Evaluation]
) -> dict[str, Comparison]:
    """Pair before grouping. Both strategies must cover the whole population."""
    left, right = _index(baseline), _index(candidate)
    if left.keys() != right.keys():
        raise ValueError("unpaired_population")
    families: dict[str, list[tuple[Evaluation, Evaluation]]] = defaultdict(list)
    for key, a in left.items():
        b = right[key]
        if (
            a.permissions != b.permissions
            or a.sample.family != b.sample.family
            or a.sample.configuration == b.sample.configuration
        ):
            raise ValueError("incomparable_strategies")
        families[a.sample.family].append((a, b))
    return {family: _compare_group(pairs) for family, pairs in families.items()}


def _compare_group(pairs: list[tuple[Evaluation, Evaluation]]) -> Comparison:
    estimates: dict[tuple[str, str, str], Variance] = {}
    improved = worsened = changed = latency = avoided = added = low = high = 0
    for a, b in pairs:
        for row in (a, b):
            key = row.sample.configuration, row.tariff, row.cause
            prev = estimates.get(key, Variance(0, 0, 0, 0, 0))
            estimates[key] = Variance(
                prev.samples + 1,
                prev.minimum_delta + row.certain - row.estimate,
                prev.maximum_delta + row.upper - row.estimate,
                prev.breached + (row.certain > row.maximum),
                prev.at_risk + (row.certain <= row.maximum < row.upper),
            )
        before = a.sample.result is Result.QUALIFIED
        after = b.sample.result is Result.QUALIFIED
        improved += after and not before
        worsened += before and not after
        changed += a.tariff != b.tariff
        latency += b.sample.elapsed_ms - a.sample.elapsed_ms
        avoided += max(0, a.work_units - b.work_units)
        added += max(0, b.work_units - a.work_units)
        low += b.certain - a.upper
        high += b.upper - a.certain
    groups = summarize(row.sample for pair in pairs for row in pair)
    first, second = pairs[0]
    family = first.sample.family
    return Comparison(
        groups[family, first.sample.configuration],
        groups[family, second.sample.configuration],
        estimates,
        improved,
        worsened,
        changed,
        latency,
        avoided,
        added,
        (low, high),
    )


@dataclass(frozen=True, slots=True, repr=False)
class PromiseCost:
    """Owner totals for one work and deadline window, including checks without events."""

    work: UUID
    period: Window
    provider: Balance
    checks: int
    observation: int
    restarts: int
    delivery: int

    def __post_init__(self) -> None:
        if self.provider.opening or not isinstance(self.work, UUID):
            raise ValueError("invalid_promise_cost")
        for value in (self.checks, self.observation, self.restarts, self.delivery):
            count(value)


@dataclass(frozen=True, slots=True)
class PromiseReport:
    coverage: dict[Stage, Report]
    provider: Balance
    local_nano: int
    due: int
    kept: int
    unresolved: int
    cost_per_kept: tuple[Fraction, Fraction] | None


def promises(
    obligations: Iterable[Obligation],
    facts: Iterable[Finding],
    costs: Iterable[PromiseCost],
    *,
    period: Window,
    as_of: datetime,
    complete: bool,
    heartbeat: bool,
) -> PromiseReport:
    """A promise is kept only if all its due stages were timely in this window."""
    members: dict[UUID, list[Obligation]] = defaultdict(list)
    evidence: dict[UUID, list[Finding]] = defaultdict(list)
    for item in obligations:
        if period.start <= item.deadline < period.end:
            members[item.work].append(item)
    for fact in facts:
        if period.start <= fact.obligation.deadline < period.end:
            evidence[fact.obligation.work].append(fact)
    totals: dict[UUID, PromiseCost] = {}
    for row in costs:
        if row.period != period or row.work in totals:
            raise ValueError("ambiguous_cost")
        totals[row.work] = row
    if members.keys() != totals.keys() or not evidence.keys() <= members.keys():
        raise ValueError("unmatched_cost_population")

    def coverage(items: Iterable[Obligation], findings: Iterable[Finding]) -> dict[Stage, Report]:
        return {
            stage: report(
                items,
                findings,
                stage=stage,
                start=period.start,
                end=period.end,
                as_of=as_of,
                complete=complete,
                heartbeat=heartbeat,
            )
            for stage in Stage
        }

    combined = coverage(
        tuple(x for group in members.values() for x in group),
        tuple(x for group in evidence.values() for x in group),
    )
    due = kept = local = unresolved = 0
    provider = Balance()
    for work, items in members.items():
        stages = coverage(items, evidence[work])
        if any(s.due for s in stages.values()):
            due += 1
            if all(s.due == s.timely for s in stages.values()):
                kept += 1
            elif not any(s.missed or s.late for s in stages.values()):
                unresolved += 1
        cost = totals[work]
        local += cost.checks + cost.observation + cost.restarts + cost.delivery
        provider += cost.provider
    measured = all(s.status is not Qualification.INCOMPLETE for s in combined.values())
    bounds = (
        (
            Fraction(local + provider.confirmed, kept + unresolved),
            Fraction(local + provider.total, kept),
        )
        if kept and measured
        else None
    )
    return PromiseReport(combined, provider, local, due, kept, unresolved, bounds)
