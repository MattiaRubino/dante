"""Private contact decisions. No transport, planner, or learned preferences here."""

from collections import Counter, defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, time, timedelta
from enum import StrEnum
from fractions import Fraction
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from dante.platform.time import (
    covered_duration,
    normalize_utc_instant,
    resolve_local_time,
    validate_iana_timezone,
)

from .automation import Cause
from .capacity import Schedule


def absolute_time(value: datetime) -> datetime:
    """Normalize an instant and reject a nonexistent input wall time."""
    instant = normalize_utc_instant(value)
    if instant.astimezone(value.tzinfo) != value:
        raise ValueError("nonexistent civil time")
    return instant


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

    def __post_init__(self) -> None:
        # Same-zone datetime equality ignores fold. Authority snapshots must
        # distinguish two grants with different absolute deadlines.
        if self.deadline.utcoffset() is not None:
            object.__setattr__(self, "deadline", absolute_time(self.deadline))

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
            now.utcoffset() is not None
            and any(self.origin is origin for origin in Origin)
            and self.owner == self.recipient == person
            and self.deadline.utcoffset() is not None
            and now.astimezone(UTC) < self.deadline.astimezone(UTC)
            and type(self.benefit) is int
            and self.benefit > 0
            and self.cause
            is (Cause.USER_COMMAND if self.origin is Origin.VISIT else Cause.EXTERNAL_CHANGE)
        )


def origin_permission(topic: UUID, origin: Origin) -> UUID:
    return uuid5(topic, origin.value)


class MentionKind(StrEnum):
    DECLARED = "declared"
    FOR_SELF = "for_self"
    FOR_OTHER = "for_other"
    EXAMPLE = "example"
    QUOTE = "quote"
    SYSTEM = "system"
    RELATION = "relation"


@dataclass(frozen=True, slots=True)
class Mention:
    """Canonical source root, including the complete ancestry of copies."""

    root: UUID
    kind: MentionKind
    ancestors: frozenset[UUID] = frozenset()
    generated: bool = False


@dataclass(frozen=True, slots=True)
class DiscoveryBasis:
    """Private, qualified owner projection. No inference or delivery privileges."""

    person: UUID
    occasion: UUID
    material: UUID
    policy: UUID
    generation: int
    until: datetime
    suppressed: bool
    conflict: bool
    mentions: tuple[Mention, ...]

    def __post_init__(self) -> None:
        if (
            self.until.utcoffset() is None
            or type(self.generation) is not int
            or self.generation < 1
            or type(self.mentions) is not tuple
            or not self.mentions
            or any(
                type(m) is not Mention
                or type(m.ancestors) is not frozenset
                or not isinstance(m.kind, MentionKind)
                or not all(isinstance(k, UUID) and k.int for k in (m.root, *m.ancestors))
                for m in self.mentions
            )
        ):
            raise ValueError("invalid discovery provenance")
        object.__setattr__(self, "until", self.until.astimezone(UTC))

    def references(self) -> Iterable[UUID]:
        for m in self.mentions:
            yield m.root
            yield from m.ancestors

    def direct(
        self,
        item: Opportunity,
        policy: UUID,
        generation: int | None,
        now: datetime,
        outputs: frozenset[UUID],
    ) -> frozenset[UUID]:
        # A self request can be relevant, but is not a declaration of interest.
        # This profile does not admit exploratory hypotheses.
        if (
            item.origin is not Origin.DISCOVERY
            or not item.eligible(self.person, now)
            or self.occasion != item.key
            or self.material != item.material
            or self.policy != policy
            or self.generation != generation
            or now >= self.until
            or self.suppressed is not False
            or self.conflict is not False
        ):
            return frozenset()
        # Resolve only known ancestors. An external root can still be vetoed
        # through outputs. Count repeated edges on both sides so every copy
        # must be justified, regardless of record order.
        roots = {m.root for m in self.mentions}
        children: dict[UUID, list[UUID]] = defaultdict(list)
        unresolved: Counter[UUID] = Counter()
        blocked: set[UUID] = set()
        for m in self.mentions:
            if (
                m.kind is not MentionKind.DECLARED
                or m.generated is not False
                or m.root in outputs
                or not m.ancestors.isdisjoint(outputs)
            ):
                blocked.add(m.root)
            for parent in m.ancestors:
                if parent in roots:
                    children[parent].append(m.root)
                    unresolved[m.root] += 1
        # Only a complete independent chain can release descendants. Cycles
        # and their dependants stay unresolved without recursive traversal.
        ready = [root for root in roots if root not in blocked and not unresolved[root]]
        direct: set[UUID] = set()
        while ready:
            root = ready.pop()
            direct.add(root)
            for child in children.get(root, ()):
                unresolved[child] -= 1
                if not unresolved[child] and child not in blocked:
                    ready.append(child)
        return frozenset(direct)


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
    try:
        now, limit = absolute_time(now), absolute_time(limit)
        if resume is not None:
            resume = absolute_time(resume)
    except ValueError, OverflowError:
        return Decision(Route.DROP, "uncertain_time")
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

    def until(self, now: datetime, exposure: timedelta = timedelta()) -> datetime | None:
        """Earliest safe start for a bounded exposure, including its last instant."""
        now = absolute_time(now)
        local = now.astimezone(ZoneInfo(self.zone))
        day = local.date()
        if self.start == self.end:
            raise ValueError("unresolved quiet interval")
        # Reject the entire affected boundary on overlaps or gaps.
        # Include the following quiet start when the whole delivery interval
        # must fit. Do not iterate over an unbounded forecast.
        resume = now
        for offset in (-1, 0, 1, 2):
            date = day + timedelta(days=offset)
            if date > (resume + exposure).astimezone(local.tzinfo).date():
                break
            left = resolve_local_time(
                datetime.combine(date, self.start), self.zone, disambiguation="reject"
            )
            right = resolve_local_time(
                datetime.combine(date + timedelta(days=int(self.end < self.start)), self.end),
                self.zone,
                disambiguation="reject",
            )
            if right <= resume:
                continue
            if resume + exposure < left:
                break
            if resume != now:
                raise ValueError("unproven quiet release")
            resume = right
        return resume if resume != now else None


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


class ContactStage(StrEnum):
    PUBLICATION = "publication"
    ACCEPTANCE = "acceptance"
    DELIVERY = "delivery"
    VISIBILITY = "visibility"


@dataclass(frozen=True, slots=True)
class Timing:
    """Certified worst-case critical paths up to and after the reservation.

    'before' excludes sampling wait. 'after' ends at the requested stage.
    No implied visibility from acceptance or publication.
    """

    required: ContactStage
    guaranteed: frozenset[ContactStage]
    before: timedelta | None
    after: timedelta | None
    margin: timedelta
    drift: timedelta | None
    choice: timedelta = timedelta()
    action: timedelta = timedelta()

    def schedule(self, end: datetime, *, inclusive: bool = False) -> Schedule | None:
        if (
            not isinstance(self.required, ContactStage)
            or not isinstance(self.guaranteed, frozenset)
            or not any(stage is self.required for stage in self.guaranteed)
            or self.drift is None
            or abs(self.drift) > self.margin
            or self.before is None
            or self.after is None
            or min(self.before, self.after, self.margin, self.choice, self.action) < timedelta()
            or ((self.choice or self.action) and self.required is not ContactStage.VISIBILITY)
        ):
            return None
        try:
            required_by = absolute_time(end) - self.choice - self.action
            return Schedule(required_by, self.before, self.after, self.margin, inclusive)
        except ValueError, OverflowError:
            return None

    def cutoff(self, end: datetime) -> datetime | None:
        """At reservation, preceding work and actual wait have already elapsed."""
        plan = self.schedule(end)
        if plan is None:
            return None
        try:
            return plan.deadline - plan.closing - plan.margin
        except OverflowError:
            return None


def admit_timing(
    item: Opportunity,
    person: UUID,
    policy: Limits,
    now: datetime,
    timing: Timing,
    *,
    sample_wait: timedelta,
    focus_until: datetime | None,
    urgent: bool,
    occupied: Iterable[tuple[UUID, datetime]] = (),
) -> Decision:
    """Feasibility only. Never reserves capacity or accepts a mandate."""
    plan = timing.schedule(item.deadline)
    cutoff = timing.cutoff(item.deadline)
    if plan is None or cutoff is None:
        return Decision(Route.DROP, "unproven_timing")
    try:
        now = absolute_time(now)
        if not plan.useful(now, wait=sample_wait):
            return Decision(Route.DROP, "no_margin")
        ready = now + sample_wait + plan.work
    except ValueError, OverflowError:
        return Decision(Route.DROP, "uncertain_time")
    result = interrupt(
        replace(item, deadline=cutoff),
        person,
        policy,
        ready,
        occupied,
        urgent=urgent,
        focus_until=focus_until,
        exposure=plan.closing,
    )
    if result.route is Route.INTERRUPT:
        return Decision(Route.RECHECK, "feasible", ready)
    return result


class SlotHistory:
    """Index one owner snapshot once for all topics and both decision barriers."""

    __slots__ = ("_personal", "_topics")

    def __init__(self, rows: Iterable[tuple[UUID, datetime]]) -> None:
        self._personal: list[datetime] = []
        self._topics: dict[UUID, list[datetime]] = defaultdict(list)
        for instant, topic in sorted((absolute_time(stamp), key) for key, stamp in rows):
            self._personal.append(instant)
            self._topics[topic].append(instant)

    def earliest(self, policy: Limits, now: datetime) -> datetime:
        result = now
        if self._personal:
            if self._personal[-1] > now:
                raise ValueError("clock_regressed")
            result = max(result, self._personal[-1] + policy.separation)
        for count, times in (
            (policy.personal, self._personal),
            (policy.per_topic, self._topics.get(policy.topic, [])),
        ):
            if len(times) >= count:
                result = max(result, times[-count] + policy.window)
        return result


def interrupt(
    item: Opportunity,
    person: UUID,
    policy: Limits | None,
    now: datetime,
    occupied: Iterable[tuple[UUID, datetime]] | SlotHistory,
    *,
    urgent: bool,
    focus_until: datetime | None,
    exposure: timedelta = timedelta(),
) -> Decision:
    if (
        exposure < timedelta()
        or policy is None
        or policy.topic != item.topic
        or urgent is not True
        or not item.eligible(person, now)
        or not policy.personal
        or not policy.per_topic
    ):
        return Decision(Route.DROP, "not_permitted")
    if focus_until is not None and focus_until.utcoffset() is None:
        return Decision(Route.DROP, "uncertain_time")
    try:
        now = absolute_time(now)
        earliest = max(now, absolute_time(focus_until)) if focus_until else now
    except ValueError, OverflowError:
        return Decision(Route.DROP, "uncertain_time")
    try:
        history = occupied if isinstance(occupied, SlotHistory) else SlotHistory(occupied)
        earliest = max(earliest, history.earliest(policy, now))
    except ValueError, OverflowError:
        return Decision(Route.DROP, "uncertain_time")
    # Focus and slot limits can themselves push the first possible
    # delivery into a quiet interval that was not active at admission.
    if policy.quiet:
        try:
            earliest = policy.quiet.until(earliest, exposure) or earliest
        except ValueError, KeyError, OverflowError:
            return Decision(Route.DROP, "uncertain_time")
    if earliest >= item.deadline.astimezone(UTC):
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
        if (old.material, old.deadline.astimezone(UTC), old.benefit) != (
            item.material,
            item.deadline.astimezone(UTC),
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
    return coverage_bounds(counts[Evidence.TIMELY], counts[Evidence.UNKNOWN], counts.total())


def coverage_bounds(proven: int, unknown: int, total: int) -> tuple[Fraction, Fraction, int] | None:
    """Same denominator for owner-side aggregates and event-by-event reports."""
    if not 0 <= proven <= proven + unknown <= total:
        raise ValueError("invalid_population")
    if not total:
        return None
    return Fraction(proven, total), Fraction(proven + unknown, total), unknown


@dataclass(frozen=True, slots=True)
class CoverageFact:
    """An authoritative interval [start,end), or a point observation when equal."""

    condition: UUID
    start: datetime
    end: datetime
    received: datetime
    value: bool | None

    def __post_init__(self) -> None:
        for name in ("start", "end", "received"):
            instant = getattr(self, name)
            object.__setattr__(self, name, absolute_time(instant))
        if (
            self.start > self.end
            or self.end > self.received
            or (self.value is not None and type(self.value) is not bool)
        ):
            raise ValueError("invalid observation")


def observed_at(
    condition: UUID, instant: datetime, known: datetime, facts: Iterable[CoverageFact]
) -> bool | None:
    """Only direct evidence for this instant. No interpolation between samples."""
    instant, known = absolute_time(instant), absolute_time(known)
    if instant > known:
        return None
    outcome = None
    for fact in facts:
        if fact.condition != condition or fact.received > known:
            continue
        if not (fact.start <= instant < fact.end or fact.start == instant == fact.end):
            continue
        if fact.value is None or (outcome is not None and outcome != fact.value):
            return None
        outcome = fact.value
    return outcome


def sustained(
    condition: UUID, start: datetime, end: datetime, known: datetime, facts: Iterable[CoverageFact]
) -> bool | None:
    """Only proved intervals can establish continuous truth on a completed window."""
    start, end, known = (absolute_time(t) for t in (start, end, known))
    if not start < end <= known:
        raise ValueError("invalid observation period")
    intervals = []
    gap = counterexample = False
    for fact in facts:
        if fact.condition != condition or fact.received > known:
            continue
        if fact.start == fact.end:
            if not start <= fact.start < end:
                continue
        elif fact.start >= end or fact.end <= start:
            continue
        if fact.value is False:
            counterexample = True
        elif fact.value is None:
            gap = True
        elif fact.start < fact.end:
            intervals.append((max(start, fact.start), min(end, fact.end)))
    if gap:
        return None
    if counterexample:
        return False
    return True if covered_duration(intervals) == end - start else None


@dataclass(frozen=True, slots=True)
class StateChange:
    """One position in a certified transition log, never a polling sample."""

    epoch: UUID
    position: int
    fact: CoverageFact


def recovered_entries(
    initial: StateChange, through: int, known: datetime, changes: Iterable[StateChange]
) -> tuple[StateChange, ...] | None:
    """Replay (initial, through] from one authoritative snapshot. None means incomplete.

    Receipt order is immaterial. A corrected history requires a fresh snapshot,
    never a last-writer-wins choice between conflicting positions.
    """
    if (
        known.utcoffset() is None
        or type(through) is not int
        or type(initial.position) is not int
        or not 0 <= initial.position <= through
    ):
        return None
    known = absolute_time(known)
    first = initial.fact
    if first.start != first.end or first.received > known or first.value is None:
        return None
    positions: dict[int, StateChange] = {}
    for change in changes:
        fact = change.fact
        if (
            change.epoch != initial.epoch
            or type(change.position) is not int
            or not initial.position < change.position <= through
            or fact.condition != first.condition
            or fact.start != fact.end
            or fact.received > known
            or fact.value is None
            or positions.setdefault(change.position, change) != change
        ):
            return None
    if len(positions) != through - initial.position:
        return None
    previous = first
    entries = []
    for pos in range(initial.position + 1, through + 1):
        row = positions[pos]
        if row.fact.start < previous.start:
            return None
        if row.fact.value and not previous.value:
            entries.append(row)
        previous = row.fact
    return tuple(entries)


@dataclass(frozen=True, slots=True)
class PeriodCursor:
    """Owner-certified boundary before the first period under consideration."""

    person: UUID
    series: UUID
    topic: UUID
    through: int
    boundary: datetime
    rule: UUID
    zone: str


@dataclass(frozen=True, slots=True)
class CivilPeriod:
    """An assigned logical period. The source resolves the civil rule and its folds."""

    position: int
    start: datetime
    end: datetime
    rule: UUID
    zone: str
    candidate: Opportunity
    replaces: tuple[UUID, str] | None = None


def periodic_digest(
    cursor: PeriodCursor, through: int, periods: Iterable[CivilPeriod], now: datetime
) -> tuple[Opportunity, ...] | None:
    """Qualify a closed sequence before normal arbitration. No scheduling or delivery.

    The issuer owns the immutable ordinal, zone and explicit rule handover.
    Material revisions and absolute instants must never mint a second logical slot.
    """
    if (
        type(through) is not int
        or type(cursor.through) is not int
        or not 0 <= cursor.through <= through
    ):
        return None
    previous = cursor.rule, cursor.zone
    rows: dict[int, CivilPeriod] = {}
    try:
        now = absolute_time(now)
        boundary = absolute_time(cursor.boundary)
        validate_iana_timezone(cursor.zone)
        if boundary > now:
            return None
        for period in periods:
            item = period.candidate
            if (
                type(period.position) is not int
                or not cursor.through < period.position <= through
                or item.owner != cursor.person
                or item.recipient != cursor.person
                or item.target != cursor.series
                or item.topic != cursor.topic
            ):
                return None
            validate_iana_timezone(period.zone)
            normalized = replace(
                period,
                start=absolute_time(period.start),
                end=absolute_time(period.end),
                candidate=replace(
                    item,
                    deadline=absolute_time(item.deadline),
                    period=uuid5(cursor.series, f"civil-period:v1:{period.position}"),
                ),
            )
            if rows.setdefault(period.position, normalized) != normalized:
                return None
    except ValueError, KeyError, OverflowError:
        return None
    if len(rows) != through - cursor.through:
        return None
    for pos in range(cursor.through + 1, through + 1):
        row = rows.get(pos)
        if row is None or row.start != boundary or not row.start < row.end <= now:
            return None
        current = row.rule, row.zone
        if row.replaces != (previous if current != previous else None):
            return None
        previous = current
        boundary = row.end
    return digest((r.candidate for r in rows.values()), cursor.person, now)
