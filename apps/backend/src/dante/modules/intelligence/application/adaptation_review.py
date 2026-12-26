"""Paired, time-separated diagnostics. These reports cannot promote a policy."""

from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction
from uuid import UUID

from .choices import Episode, Frontier, Policy, rank_tie, vote
from .estimates import utc


@dataclass(frozen=True, slots=True)
class Forecast:
    decision: UUID
    predicted: datetime
    evidence_through: datetime
    observed_at: datetime
    minutes: Fraction | None
    actual: Fraction


@dataclass(frozen=True, slots=True)
class DurationReport:
    eligible: int
    abstained: int
    mean_absolute_error: Fraction | None
    underestimated: int
    mean_shortfall: Fraction | None

    @property
    def predicted(self) -> int:
        return self.eligible - self.abstained

    @property
    def coverage(self) -> Fraction | None:
        return Fraction(self.predicted, self.eligible) if self.eligible else None

    @property
    def underestimation_rate(self) -> Fraction | None:
        return Fraction(self.underestimated, self.predicted) if self.predicted else None


def durations(cases: tuple[Forecast, ...]) -> DurationReport:
    if len({c.decision for c in cases}) != len(cases):
        raise ValueError("duplicate unit")
    errors = []
    for c in cases:
        if not utc(c.evidence_through) <= utc(c.predicted) < utc(c.observed_at):
            raise ValueError("future evidence")
        if c.actual < 0 or (c.minutes is not None and c.minutes < 0):
            raise ValueError("invalid duration")
        if c.minutes is not None:
            errors.append(c.minutes - c.actual)
    shortfalls = [-x for x in errors if x < 0]
    return DurationReport(
        len(cases),
        len(cases) - len(errors),
        sum(map(abs, errors), Fraction()) / len(errors) if errors else None,
        len(shortfalls),
        sum(shortfalls, Fraction()) / len(shortfalls) if shortfalls else None,
    )


@dataclass(frozen=True, slots=True)
class DurationComparison:
    reference: DurationReport
    candidate: DurationReport
    common_reference: DurationReport
    common_candidate: DurationReport


def compare_durations(
    reference: tuple[Forecast, ...], candidate: tuple[Forecast, ...]
) -> DurationComparison:
    """Compare complete inventories first, then the common predicted units.

    An omitted unit is not an abstention. Each side must explicitly retain
    it with minutes=None. Even abstained units require the same observation.
    """
    left, right = durations(reference), durations(candidate)
    by_id = {c.decision: c for c in candidate}
    if len(reference) != len(candidate):
        raise ValueError("unpaired inventories")
    shared_left, shared_right = [], []
    for case in reference:
        other = by_id.get(case.decision)
        if (
            other is None
            or case.actual != other.actual
            or utc(case.predicted) != utc(other.predicted)
            or utc(case.observed_at) != utc(other.observed_at)
        ):
            raise ValueError("unpaired observation")
        if case.minutes is not None and other.minutes is not None:
            shared_left.append(case)
            shared_right.append(other)
    return DurationComparison(
        left, right, durations(tuple(shared_left)), durations(tuple(shared_right))
    )


@dataclass(frozen=True, slots=True)
class Stratum:
    period: UUID
    first: int
    eligible: int
    abstained: int
    neutral_matches: int
    adapted_matches: int
    neutral_only: int
    adapted_only: int


@dataclass(frozen=True, slots=True)
class Paired:
    eligible: int
    unsupported: int
    abstained: int
    neutral_matches: int
    adapted_matches: int
    neutral_only: int
    adapted_only: int
    strata: tuple[Stratum, ...]


def compare(
    history: tuple[Episode, ...],
    holdout: tuple[Episode, ...],
    cut: datetime,
    policy: Policy,
    frontier: Frontier,
) -> Paired:
    """Compare first suggestions on identical binary sets. No causal inference."""
    decisions = {r.decision for r in history}
    roots = {r.root for r in history}
    if any(utc(r.received) >= utc(cut) for r in history):
        raise ValueError("future history")
    groups: dict[tuple[UUID, int], Stratum] = {}
    for row in holdout:
        if utc(row.selected_at) < utc(cut) or row.decision in decisions or row.root in roots:
            raise ValueError("leaking episode")
        decisions.add(row.decision)
        roots.add(row.root)
        if (
            row.comparison != frontier.comparison
            or row.decision in frontier.removed
            or row.root in frontier.removed
            or not frontier.permitted
            or utc(row.selected_at) < utc(frontier.since)
            or not (observed := vote(row))
            or len(row.offered) != 2
        ):
            continue
        result = rank_tie(
            row.offered, row.comparison, row.selected_at, policy, frontier, lambda: history
        )
        key = (observed.period, observed.first)
        prior = groups.get(key) or Stratum(*key, 0, 0, 0, 0, 0, 0)
        neutral = result.neutral[0] == row.selected
        adapted = result.deliver(frontier, row.selected_at)[0] == row.selected
        groups[key] = Stratum(
            *key,
            prior.eligible + 1,
            prior.abstained + int(not result.support),
            prior.neutral_matches + neutral,
            prior.adapted_matches + adapted,
            prior.neutral_only + (neutral and not adapted),
            prior.adapted_only + (adapted and not neutral),
        )
    strata = tuple(groups[key] for key in sorted(groups))
    eligible = sum(s.eligible for s in strata)
    return Paired(
        eligible,
        len(holdout) - eligible,
        sum(s.abstained for s in strata),
        sum(s.neutral_matches for s in strata),
        sum(s.adapted_matches for s in strata),
        sum(s.neutral_only for s in strata),
        sum(s.adapted_only for s in strata),
        strata,
    )
