"""Paired, time-separated diagnostics. These reports cannot promote a policy."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from fractions import Fraction
from uuid import UUID

from .choices import Cause, Comparison, Episode, Frontier, Policy, rank_tie, vote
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


class Exclusion(StrEnum):
    UNAVAILABLE = "unavailable"
    FORCED = "forced"
    DEFAULT = "default"
    AUTOMATIC = "automatic"
    ABSTAINED = "abstained"
    CHANGED = "changed"
    REPEATED = "repeated"
    MISSING_SELECTION = "missing_selection"
    UNSUPPORTED = "unsupported"


def _exclusion(row: Episode) -> Exclusion:
    """One reason per authorized exclusion, without inferring an unobserved intent."""
    if not row.typed:
        return Exclusion.UNSUPPORTED
    if row.cause is Cause.FORCED:
        return Exclusion.FORCED
    if row.cause is Cause.DEFAULT or row.default is not None:
        return Exclusion.DEFAULT
    if row.cause in (Cause.AUTOMATIC, Cause.SERVICE):
        return Exclusion.AUTOMATIC
    if row.cause is Cause.ABSTAINED:
        return Exclusion.ABSTAINED
    if row.cause is Cause.COPY:
        return Exclusion.REPEATED
    if row.changed:
        return Exclusion.CHANGED
    if row.selected is None:
        return Exclusion.MISSING_SELECTION
    return Exclusion.UNSUPPORTED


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
    exclusions: tuple[tuple[Exclusion, int], ...]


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
    excluded: Counter[Exclusion] = Counter()
    # Every comparison uses the same fixed history. Only the aggregate
    # strata need sorting, not all the individual holdout records.
    for row in holdout:
        if utc(row.selected_at) < utc(cut) or row.decision in decisions or row.root in roots:
            raise ValueError("leaking episode")
        decisions.add(row.decision)
        roots.add(row.root)
        if (
            row.comparison != frontier.comparison
            or row.decision in frontier.removed
            or row.root in frontier.removed
            or not frontier.authorized
            or utc(row.selected_at) < utc(frontier.since)
            or row.actor != frontier.comparison.subject
            or row.view.audience != frontier.comparison.subject
            or row.cause is Cause.WITHDRAWN
        ):
            excluded[Exclusion.UNAVAILABLE] += 1
            continue
        observed = vote(row)
        if observed is None or len(row.offered) != 2:
            excluded[_exclusion(row)] += 1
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
        tuple(sorted(excluded.items())),
    )


@dataclass(frozen=True, slots=True, repr=False)
class Plan:
    """Predeclared by the review owner. The reference is the rollback target.

    Thresholds are exact. No defaults, persistence or promotion authority.
    """

    comparison: Comparison
    policy: UUID
    reference: UUID
    planned: datetime
    cut: datetime
    through: datetime
    history_roots: frozenset[UUID]
    minimum_coverage: Fraction
    duration_gain: Fraction
    shortfall_tolerance: Fraction
    agreement_gain: Fraction

    def __post_init__(self) -> None:
        if (
            not utc(self.planned) < utc(self.cut) < utc(self.through)
            or not isinstance(self.policy, UUID)
            or not isinstance(self.reference, UUID)
            or self.reference == self.policy
            or not 0 < self.minimum_coverage <= 1
            or not 0 < self.agreement_gain <= 1
            or self.duration_gain <= 0
            or self.shortfall_tolerance < 0
        ):
            raise ValueError("invalid review plan")


class Outcome(StrEnum):
    PENDING = "pending"
    IGNORED = "ignored"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CORRECTED = "corrected"


@dataclass(frozen=True, slots=True, repr=False)
class Proposal:
    """One opportunity including those not displayed. Silence is not a rejection."""

    comparison: Comparison
    decision: UUID
    root: UUID
    eligible: datetime
    shown: datetime | None
    outcome: Outcome
    responded: datetime | None
    vetoed: bool = False
    automatic: bool = False


@dataclass(frozen=True, slots=True, repr=False)
class Prediction:
    comparison: Comparison
    root: UUID
    reference: Forecast
    candidate: Forecast


@dataclass(frozen=True, slots=True)
class Funnel:
    eligible: int
    hidden: int
    shown: int
    pending: int
    ignored: int
    accepted: int
    rejected: int
    corrected: int
    after_veto: int
    automatic: int


@dataclass(frozen=True, slots=True)
class FamilyReport:
    durations: DurationComparison
    proposals: Funnel
    choices: Paired
    stops: tuple[str, ...]


def _funnel(items: tuple[Proposal, ...], through: datetime) -> Funnel:
    counts: Counter[Outcome] = Counter()
    hidden = vetoed = automatic = 0
    for item in items:
        if type(item.vetoed) is not bool or type(item.automatic) is not bool:
            raise ValueError("invalid proposal flags")
        if not isinstance(item.outcome, Outcome) or (
            (item.responded is None) != (item.outcome == Outcome.PENDING)
        ):
            raise ValueError("invalid proposal outcome")
        automatic += item.automatic
        if item.shown is None:
            if item.responded is not None:
                raise ValueError("response without exposure")
            hidden += 1
            continue
        if not utc(item.eligible) <= utc(item.shown) <= through or (
            item.responded is not None and not utc(item.shown) <= utc(item.responded) <= through
        ):
            raise ValueError("invalid proposal order")
        counts[item.outcome] += 1
        vetoed += item.vetoed
    return Funnel(
        len(items),
        hidden,
        len(items) - hidden,
        counts[Outcome.PENDING],
        counts[Outcome.IGNORED],
        counts[Outcome.ACCEPTED],
        counts[Outcome.REJECTED],
        counts[Outcome.CORRECTED],
        vetoed,
        automatic,
    )


def _duration_stop(pair: DurationComparison, plan: Plan) -> bool:
    # Coverage loss may not masquerade as an improvement. Compare actual
    # matched errors and both frequency and severity of shortfalls.
    baseline, candidate = pair.common_reference, pair.common_candidate
    return (
        pair.candidate.coverage is None
        or pair.reference.coverage is None
        or pair.candidate.coverage < max(plan.minimum_coverage, pair.reference.coverage)
        or baseline.mean_absolute_error is None
        or candidate.mean_absolute_error is None
        or baseline.mean_absolute_error - candidate.mean_absolute_error < plan.duration_gain
        or baseline.underestimation_rate is None
        or candidate.underestimation_rate is None
        or candidate.underestimation_rate > baseline.underestimation_rate
        or (candidate.mean_shortfall or 0) - (baseline.mean_shortfall or 0)
        > plan.shortfall_tolerance
    )


def _choice_stop(pair: Paired, plan: Plan) -> bool:
    if not pair.eligible or pair.eligible - pair.abstained < pair.eligible * plan.minimum_coverage:
        return True
    # A single period cannot carry the observed difference. Check both
    # positions separately as well as each leave-one-period-out comparison.
    periods: Counter[UUID] = Counter()
    gains: Counter[UUID] = Counter()
    positions: Counter[int] = Counter()
    for item in pair.strata:
        periods[item.period] += item.eligible
        delta = item.adapted_only - item.neutral_only
        gains[item.period] += delta
        positions[item.first] += delta
    advantage = pair.adapted_only - pair.neutral_only
    return (
        len(periods) < 2
        or min(positions[1], positions[-1]) <= 0
        or advantage < pair.eligible * plan.agreement_gain
        or any(
            gains[p] < 0 or advantage - gains[p] < (pair.eligible - n) * plan.agreement_gain
            for p, n in periods.items()
        )
    )


def review_family(
    plan: Plan,
    predictions: tuple[Prediction, ...],
    proposals: tuple[Proposal, ...],
    history: tuple[Episode, ...],
    holdout: tuple[Episode, ...],
    policy: Policy,
    frontier: Frontier,
) -> FamilyReport:
    """Review already authorized samples. Never collect observations or enable E2."""
    if (
        policy.revision != plan.policy
        or policy.comparison != plan.comparison
        or frontier.comparison != plan.comparison
        or frontier.policy != plan.policy
    ):
        raise ValueError("unpaired policy")
    roots = set(plan.history_roots)
    decisions = set()
    for row in history:
        if row.comparison != plan.comparison:
            raise ValueError("mixed family")
        roots.add(row.root)
        decisions.add(row.decision)

    def admit(q: Comparison, root: UUID, decision: UUID, at: datetime) -> None:
        if (
            q != plan.comparison
            or root in roots
            or decision in decisions
            or not utc(plan.cut) <= utc(at) <= utc(plan.through)
        ):
            raise ValueError("leaking unit")
        roots.add(root)
        decisions.add(decision)

    for trial in predictions:
        # Inventory equivalence alone cannot detect two predictions swapped
        # across roots. Each pair belongs to exactly one observed decision.
        if trial.reference.decision != trial.candidate.decision:
            raise ValueError("unpaired observation")
        admit(trial.comparison, trial.root, trial.reference.decision, trial.reference.predicted)
        if utc(trial.reference.observed_at) > utc(plan.through):
            raise ValueError("unknown observation")
    for item in proposals:
        admit(item.comparison, item.root, item.decision, item.eligible)
    for row in holdout:
        admit(row.comparison, row.root, row.decision, row.selected_at)
        if utc(row.received) > utc(plan.through):
            raise ValueError("future decision")
    paired = compare_durations(
        tuple(p.reference for p in predictions), tuple(p.candidate for p in predictions)
    )
    funnel = _funnel(proposals, utc(plan.through))
    choices = compare(history, holdout, plan.cut, policy, frontier)
    stops = []
    if _duration_stop(paired, plan):
        stops.append("duration")
    if not funnel.shown or funnel.after_veto or funnel.automatic:
        stops.append("proposal")
    if policy.qualified is not True or _choice_stop(choices, plan):
        stops.append("choice")
    return FamilyReport(paired, funnel, choices, tuple(stops))
