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
    return DurationReport(
        len(cases),
        len(cases) - len(errors),
        sum(map(abs, errors), Fraction()) / len(errors) if errors else None,
        sum(x < 0 for x in errors),
    )


@dataclass(frozen=True, slots=True)
class Paired:
    eligible: int
    unsupported: int
    abstained: int
    neutral_matches: int
    adapted_matches: int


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
    eligible = neutral = adapted = abstained = 0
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
            or not vote(row)
            or len(row.offered) != 2
        ):
            continue
        result = rank_tie(
            row.offered, row.comparison, row.selected_at, policy, frontier, lambda: history
        )
        eligible += 1
        neutral += result.neutral[0] == row.selected
        adapted += result.deliver(frontier, row.selected_at)[0] == row.selected
        abstained += not result.support
    return Paired(eligible, len(holdout) - eligible, abstained, neutral, adapted)
