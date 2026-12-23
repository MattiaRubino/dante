"""Private contact decisions. No transport, planner, or learned preferences here."""

from collections import Counter, defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from enum import StrEnum
from fractions import Fraction
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from dante.platform.time import resolve_local_time

from .automation import Cause


class Origin(StrEnum):
    VISIT = "visit"
    REVIEW = "review"
    DISCOVERY = "discovery"


@dataclass(frozen=True, slots=True)
class Opportunity:
    """One canonical target per period. Source aliases must be resolved upstream."""

    owner: UUID
    recipient: UUID
    topic: UUID
    target: UUID
    period: UUID
    material: UUID
    origin: Origin
    cause: Cause
    cause_ref: UUID
    deadline: datetime
    benefit: int

    @property
    def key(self) -> UUID:
        return uuid5(
            self.owner,
            f"personal-opportunity:v1:{self.recipient}:{self.topic}:{self.target}:{self.period}",
        )

    @property
    def permission(self) -> UUID:
        return origin_permission(self.topic, self.origin)

    def eligible(self, person: UUID, now: datetime) -> bool:
        return (
            any(self.origin is origin for origin in Origin)
            and self.owner == self.recipient == person
            and self.deadline.utcoffset() is not None
            and now < self.deadline
            and type(self.benefit) is int
            and self.benefit > 0
            and self.cause
            is (Cause.USER_COMMAND if self.origin is Origin.VISIT else Cause.EXTERNAL_CHANGE)
        )


def origin_permission(topic: UUID, origin: Origin) -> UUID:
    return uuid5(topic, origin.value)


class Route(StrEnum):
    DROP = "DROP"
    RECHECK = "RECHECK"
    DEFER = "DEFER"
    PANEL = "PANEL"
    DIGEST = "DIGEST"
    INTERRUPT = "INTERRUPT"


@dataclass(frozen=True, slots=True)
class Decision:
    route: Route
    reason: str
    retry: datetime | None = None


def panel_decision(
    *,
    authorized: bool,
    current: bool,
    available: bool,
    now: datetime,
    limit: datetime,
    dismissed: bool = False,
    resume: datetime | None = None,
    published: bool = False,
    one_shot: bool = False,
) -> Decision:
    """Requested deposits never compete for the optional interruption pool."""
    if not authorized or dismissed:
        return Decision(Route.DROP, "suppressed")
    if now >= limit:
        return Decision(Route.DROP, "expired")
    if one_shot and published:
        return Decision(Route.DROP, "consumed")
    if resume and now < resume:
        return (
            Decision(Route.DEFER, "later", resume)
            if resume < limit
            else Decision(Route.DROP, "expired")
        )
    if not available or not current:
        return Decision(Route.RECHECK, "uncertain")
    return Decision(Route.PANEL, "existing" if published else "publish")


@dataclass(frozen=True, slots=True)
class Quiet:
    start: time
    end: time
    zone: str

    def until(self, now: datetime) -> datetime | None:
        local = now.astimezone(ZoneInfo(self.zone))
        day = local.date()
        if self.start == self.end:
            raise ValueError("unresolved quiet interval")
        # Reject the entire affected boundary on overlaps or gaps.
        for date in (day - timedelta(days=1), day):
            left = resolve_local_time(
                datetime.combine(date, self.start), self.zone, disambiguation="reject"
            )
            right = resolve_local_time(
                datetime.combine(date + timedelta(days=int(self.end < self.start)), self.end),
                self.zone,
                disambiguation="reject",
            )
            if left <= now < right:
                return right
        return None


@dataclass(frozen=True, slots=True)
class Limits:
    revision: UUID
    topic: UUID
    window: timedelta
    separation: timedelta
    personal: int
    per_topic: int
    quiet: Quiet | None = None

    def __post_init__(self) -> None:
        if (
            self.window <= timedelta()
            or self.separation < timedelta()
            or any(type(n) is not int or n < 0 for n in (self.personal, self.per_topic))
        ):
            raise ValueError("invalid limits")


def interrupt(
    item: Opportunity,
    person: UUID,
    policy: Limits | None,
    now: datetime,
    occupied: Iterable[tuple[UUID, datetime]],
    *,
    urgent: bool,
    focus_until: datetime | None,
) -> Decision:
    if (
        policy is None
        or policy.topic != item.topic
        or urgent is not True
        or not item.eligible(person, now)
        or not policy.personal
        or not policy.per_topic
    ):
        return Decision(Route.DROP, "not_permitted")
    try:
        quiet = policy.quiet.until(now) if policy.quiet else None
    except ValueError, KeyError, OverflowError:
        return Decision(Route.DROP, "uncertain_time")
    earliest = max(now, focus_until or now, quiet or now)
    slots = sorted((at, topic) for topic, at in occupied)
    if slots:
        earliest = max(earliest, slots[-1][0] + policy.separation)
    for count, times in (
        (policy.personal, [t for t, _ in slots]),
        (policy.per_topic, [t for t, k in slots if k == item.topic]),
    ):
        if len(times) >= count:
            earliest = max(earliest, times[-count] + policy.window)
    if earliest >= item.deadline:
        return Decision(Route.DROP, "no_margin")
    if earliest > now:
        return Decision(Route.DEFER, "attention", earliest)
    return Decision(Route.INTERRUPT, "reserve")


def digest(
    items: Iterable[Opportunity], person: UUID, now: datetime, *, last_topic: UUID | None = None
) -> tuple[Opportunity, ...]:
    """Fail closed on conflicting snapshots. Rotate only among equivalent priorities."""
    candidates: dict[UUID, Opportunity] = {}
    uncertain = set()
    for item in items:
        if not item.eligible(person, now):
            continue
        old = candidates.setdefault(item.key, item)
        if (old.material, old.deadline, old.benefit) != (
            item.material,
            item.deadline,
            item.benefit,
        ):
            uncertain.add(item.key)
    groups: dict[tuple[datetime, int], dict[UUID, deque[Opportunity]]] = defaultdict(
        lambda: defaultdict(deque)
    )
    for key in sorted(candidates.keys() - uncertain):
        item = candidates[key]
        groups[item.deadline.astimezone(UTC), -item.benefit][item.topic].append(item)
    ordered = []
    for priority in sorted(groups):
        queues = groups[priority]
        topics = deque(sorted(queues))
        if last_topic is not None and last_topic in topics:
            topics.rotate(-topics.index(last_topic) - 1)
        while topics:
            topic = topics.popleft()
            ordered.append(queues[topic].popleft())
            if queues[topic]:
                topics.append(topic)
    return tuple(ordered)


class Evidence(StrEnum):
    TIMELY = "timely"
    LATE = "late"
    MISSED = "missed"
    UNKNOWN = "unknown"


def coverage(outcomes: Iterable[Evidence]) -> tuple[Fraction, Fraction, int] | None:
    counts = Counter(outcomes)
    total = counts.total()
    if not total:
        return None
    proven = counts[Evidence.TIMELY]
    unknown = counts[Evidence.UNKNOWN]
    return Fraction(proven, total), Fraction(proven + unknown, total), unknown
