"""One binary comparison per independent manual decision. No policy is installed."""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from fractions import Fraction
from uuid import UUID

from .criteria import Alternative, comparable, order
from .estimates import Span, utc
from .turn_graph import DisplayAck, PresentedView, ordinal


@dataclass(frozen=True, slots=True)
class Comparison:
    subject: UUID
    family: UUID
    method: UUID
    regime: UUID
    question: UUID
    features: tuple[str, str]
    activity: UUID | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.features, tuple)
            or len(self.features) != 2
            or len(set(self.features)) != 2
            or not all(k.strip() for k in self.features)
        ):
            raise ValueError("binary comparison required")


@dataclass(frozen=True, slots=True)
class Policy:
    revision: UUID
    comparison: Comparison
    valid: Span
    history: timedelta
    episodes: int
    periods: int
    margin: Fraction
    qualified: bool = False

    def __post_init__(self) -> None:
        if (
            self.history <= timedelta()
            or self.episodes < 2
            or self.periods < 2
            or not 0 < self.margin <= 1
        ):
            raise ValueError("insufficient policy")


@dataclass(frozen=True, slots=True)
class Frontier:
    """Reacquire even for empty populations before presenting a ranking."""

    comparison: Comparison
    population: UUID
    policy: UUID
    revocation: int
    permitted: bool
    since: datetime
    removed: frozenset[UUID] = frozenset()
    memory_generation: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "since", utc(self.since))

    @property
    def authorized(self) -> bool:
        # Validate before comparing snapshots. True == 1, set == frozenset
        # and a repeated local time are not authorization equivalences.
        return (
            self.permitted is True
            and isinstance(self.population, UUID)
            and isinstance(self.policy, UUID)
            and type(self.revocation) is int
            and self.revocation >= 0
            and isinstance(self.removed, frozenset)
            and (
                self.memory_generation is None
                or (type(self.memory_generation) is int and self.memory_generation >= 0)
            )
        )


class Cause(StrEnum):
    MANUAL = "manual"
    DEFAULT = "default"
    FORCED = "forced"
    AUTOMATIC = "automatic"
    WITHDRAWN = "withdrawn"
    ABSTAINED = "abstained"
    SERVICE = "service"
    COPY = "copy"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Episode:
    # IDs, safe classes and provenance only. No proposal text or agenda payload.
    decision: UUID
    revision: int
    root: UUID
    comparison: Comparison
    actor: UUID
    period: UUID
    selected_at: datetime
    received: datetime
    cause: Cause
    view: PresentedView
    acknowledgements: tuple[DisplayAck, ...] = field(repr=False)
    eligibility: UUID
    exposure_policy: UUID
    offered: tuple[Alternative, ...] = field(repr=False)
    feasible: frozenset[UUID]
    selected: UUID | None
    independent: bool
    default: UUID | None = None
    changed: bool = False

    def __post_init__(self) -> None:
        if self.revision < 1 or utc(self.received) < utc(self.selected_at):
            raise ValueError("invalid episode")
        object.__setattr__(self, "received", utc(self.received))
        object.__setattr__(self, "selected_at", utc(self.selected_at))

    @property
    def typed(self) -> bool:
        return (
            type(self.revision) is int
            and isinstance(self.cause, Cause)
            and isinstance(self.exposure_policy, UUID)
            and type(self.changed) is bool
            and type(self.independent) is bool
            and isinstance(self.feasible, frozenset)
            and isinstance(self.offered, tuple)
            and isinstance(self.acknowledgements, tuple)
        )


@dataclass(frozen=True, slots=True)
class Vote:
    decision: UUID
    period: UUID
    side: int
    first: int
    selected_at: datetime


def vote(row: Episode) -> Vote | None:
    """Resolve both members from the same authorized display at decision time."""
    view = row.view
    q = row.comparison
    if (
        not row.typed
        or row.actor != q.subject
        or view.audience != q.subject
        or view.expires.utcoffset() is None
        or view.work != row.decision
        or view.basis != row.eligibility
        or row.changed
        or not row.independent
        or row.cause != Cause.MANUAL
        or row.default is not None
        or row.selected is None
        or row.selected not in row.feasible
        or not row.acknowledgements
        or any(a.view.expires.utcoffset() is None for a in row.acknowledgements)
    ):
        return None
    by_id = {x.ref: x for x in row.offered}
    if len(by_id) != len(row.offered) or not (set(view.options) | row.feasible) <= by_id.keys():
        return None
    ack = next((a for a in row.acknowledgements if a.view == view), None)
    if not ack or row.selected not in ack.displayed:
        return None
    chosen = by_id[row.selected]
    if (
        not chosen.signature
        or chosen.signature.method != q.method
        or chosen.feature not in q.features
    ):
        return None
    # Compare one declared dimension; unrelated items are never counted as losses.
    pair = tuple(by_id[k] for k in ack.displayed if k in by_id and by_id[k].feature in q.features)
    if len(pair) != 2 or not comparable(pair):
        return None
    for option in pair:
        if (
            ordinal(
                view,
                row.acknowledgements,
                ack.displayed.index(option.ref) + 1,
                row.selected_at,
                permitted=row.feasible,
            )
            != option.ref
        ):
            return None
    return Vote(
        row.decision,
        row.period,
        1 if chosen.feature == q.features[0] else -1,
        1 if pair[0].feature == q.features[0] else -1,
        utc(row.selected_at),
    )


def independent(
    rows: tuple[Episode, ...], frontier: Frontier, at: datetime, history: timedelta
) -> tuple[Vote, ...]:
    """Resolve newest revisions before eligibility. An exclusion cannot revive an earlier vote."""
    if not frontier.authorized:
        return ()
    now = utc(at)
    latest: dict[UUID, Episode] = {}
    ambiguous: set[UUID] = set()
    retired = set(frontier.removed)
    excluded_roots: set[UUID] = set()
    for row in rows:
        if utc(row.received) > now:
            continue
        key = row.decision
        # A new estimator or a replay with a different decision ID cannot
        # turn a historical constraint into a voluntary exposure.
        if row.cause in (Cause.WITHDRAWN, Cause.FORCED, Cause.AUTOMATIC, Cause.SERVICE):
            excluded_roots.add(row.root)
            retired.add(key)
        elif row.root in frontier.removed:
            retired.add(key)
        old = latest.get(key)
        if old is None or old.revision < row.revision:
            latest[key] = row
            ambiguous.discard(key)
        elif old.revision == row.revision and (not row.typed or not old.typed):
            ambiguous.add(key)
        elif old.revision == row.revision and old != row:
            # Distinct device receipts of the same choice are one decision.
            if (
                old.selected != row.selected
                or old.root != row.root
                or old.comparison != row.comparison
                or old.selected_at != row.selected_at
                or old.eligibility != row.eligibility
                or old.exposure_policy != row.exposure_policy
                or vote(old) != vote(row)
            ):
                ambiguous.add(key)
    # The rolling horizon is (now - history, now]. An authorization
    # applies from its own inclusive instant, independently of expiry.
    since = utc(frontier.since)
    expired = now - history
    candidates = [
        r
        for k, r in latest.items()
        if k not in retired
        and k not in ambiguous
        and r.root not in excluded_roots
        and r.comparison == frontier.comparison
        and expired < utc(r.selected_at) <= now
        and utc(r.selected_at) >= since
    ]
    accepted = [(row.root, v) for row in candidates if (v := vote(row)) is not None]
    counts = Counter(root for root, _ in accepted)
    return tuple(v for root, v in accepted if counts[root] == 1)


def direction(votes: tuple[Vote, ...], policy: Policy) -> int:
    """Leave-one-out checks from exact sufficient counts in linear time."""
    n = len(votes)
    periods = Counter(v.period for v in votes)
    if n < policy.episodes or len(periods) < policy.periods:
        return 0
    delta = sum(v.side for v in votes)
    if not delta:
        return 0
    sign = 1 if delta > 0 else -1
    advantage = abs(delta)
    if advantage < n * policy.margin or advantage - 1 < (n - 1) * policy.margin:
        return 0
    by_period: Counter[UUID] = Counter()
    positions: Counter[int] = Counter()
    for v in votes:
        by_period[v.period] += sign * v.side
        positions[v.first] += sign * v.side
    if positions[1] <= 0 or positions[-1] <= 0:
        return 0
    for period, count in periods.items():
        margin = by_period[period]
        if margin < 0 or advantage - margin < (n - count) * policy.margin:
            return 0
    return sign


@dataclass(frozen=True, slots=True)
class Ranking:
    neutral: tuple[UUID, ...]
    ordered: tuple[UUID, ...]
    frontier: Frontier | None = field(default=None, repr=False)
    valid: Span | None = None
    support: tuple[UUID, ...] = field(default=(), repr=False)

    def deliver(self, current: Frontier | None, at: datetime) -> tuple[UUID, ...]:
        if (
            current is None
            or not current.authorized
            or current != self.frontier
            or not self.valid
            or not self.valid.start <= utc(at) < self.valid.end
        ):
            return self.neutral
        return self.ordered


def rank_tie(
    options: tuple[Alternative, ...],
    comparison: Comparison,
    at: datetime,
    policy: Policy | None,
    frontier: Frontier | None,
    read: Callable[[], tuple[Episode, ...]],
) -> Ranking:
    neutral = tuple(x.ref for x in order(options).verified)
    fallback = Ranking(neutral, neutral)
    now = utc(at)
    if (
        not comparable(options)
        or any(
            x.feature not in comparison.features
            or not x.signature
            or x.signature.method != comparison.method
            for x in options
        )
        or not policy
        or policy.qualified is not True
        or policy.comparison != comparison
        or not policy.valid.start <= now < policy.valid.end
        or not frontier
        or not frontier.authorized
        or frontier.policy != policy.revision
        or frontier.comparison != comparison
        or now < utc(frontier.since)
    ):
        return fallback
    rows = read()
    votes = independent(rows, frontier, now, policy.history)
    sign = direction(votes, policy)
    if not sign:
        return fallback
    winner = comparison.features[0 if sign > 0 else 1]
    favoured = {x.ref for x in options if x.feature == winner}
    refs = tuple(sorted(neutral, key=lambda ref: ref not in favoured))
    support = tuple(sorted(v.decision for v in votes))
    # Never carry a tie-break beyond the earliest contributing expiry.
    end = min(policy.valid.end, min(v.selected_at for v in votes) + policy.history)
    if end <= now:
        return fallback
    return Ranking(neutral, refs, frontier, Span(now, end), support)
