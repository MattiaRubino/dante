"""K05/K31/K33. Compile an authorized owner history for a single relationship.

Immutable replacements are complete values for a native compare-and-swap.
No historical selector grants access to data by itself.
"""

from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from enum import Enum
from operator import attrgetter
from uuid import UUID

from dante.modules.intelligence.application.estimates import Span, utc
from dante.platform.time import local_day_utc_bounds

from .source_identity import Cut, Key


class Basis(Enum):
    SELF_ASSESSMENT = "self"
    REPORTED_RESULT = "reported"
    VERIFIED_RESULT = "verified"
    RELATION = "relation"


@dataclass(frozen=True, slots=True, repr=False)
class Relation:
    subject: Key
    predicate: UUID
    target: Key
    basis: Basis

    def __post_init__(self) -> None:
        if not isinstance(self.predicate, UUID) or not isinstance(self.basis, Basis):
            raise ValueError("invalid relationship")


@dataclass(frozen=True, slots=True, repr=False)
class Decision:
    proof: UUID
    affirmed: bool

    def __post_init__(self) -> None:
        if type(self.affirmed) is not bool or not isinstance(self.proof, UUID):
            raise ValueError("invalid decision")


@dataclass(frozen=True, slots=True, repr=False)
class Change:
    request: UUID
    expected: int
    span: Span
    decision: Decision | None  # loss of coverage, never an implicit negative

    def __post_init__(self) -> None:
        if (
            self.span.start >= self.span.end
            or not isinstance(self.request, UUID)
            or type(self.expected) is not int
            or self.expected < 0
            or (self.decision is not None and not isinstance(self.decision, Decision))
        ):
            raise ValueError("invalid correction")


@dataclass(frozen=True, slots=True, repr=False)
class Segment:
    span: Span
    decision: Decision


@dataclass(frozen=True, slots=True, repr=False)
class Version:
    accepted: datetime
    change: Change
    segments: tuple[Segment, ...]

    def at(self, instant: datetime) -> Decision | None:
        t = utc(instant)
        index = bisect_right(self.segments, t, key=attrgetter("span.start")) - 1
        if index >= 0 and t < self.segments[index].span.end:
            return self.segments[index].decision
        return None


def _correct(before: tuple[Segment, ...], change: Change) -> tuple[Segment, ...]:
    start, end = change.span.start, change.span.end
    if not before:
        if change.expected != 0 or change.decision is None:
            raise ValueError("missing coverage")
        return (Segment(change.span, change.decision),)
    # Only replace proven coverage. A gap needs a new, independently authorized admission.
    first = bisect_right(before, start, key=attrgetter("span.end"))
    if first == len(before) or before[first].span.start > start:
        raise ValueError("missing coverage")
    last = first
    while before[last].span.end < end:
        if last + 1 == len(before) or before[last].span.end != before[last + 1].span.start:
            raise ValueError("missing coverage")
        last += 1
    left, right = before[first], before[last]
    parts = []
    if left.span.start < start:
        parts.append(Segment(Span(left.span.start, start), left.decision))
    if change.decision is not None:
        parts.append(Segment(change.span, change.decision))
    if end < right.span.end:
        parts.append(Segment(Span(end, right.span.end), right.decision))
    return (*before[:first], *parts, *before[last + 1 :])


type Authority = Callable[[Cut, Relation], bool]


@dataclass(frozen=True, slots=True, repr=False)
class History:
    relation: Relation
    cut: Cut
    versions: tuple[Version, ...] = ()

    def _check(self, current: Authority) -> None:
        if not self.cut.complete or current(self.cut, self.relation) is not True:
            raise PermissionError("history unavailable")

    def apply(
        self, change: Change, *, accepted: datetime, current: Authority, limit: int
    ) -> History:
        self._check(current)
        accepted = utc(accepted)
        count = len(self.versions)
        if change.expected < count and self.versions[change.expected].change == change:
            self._check(current)
            return self
        if (
            change.expected != count
            or type(limit) is not int
            or count >= limit
            or (count and accepted < self.versions[-1].accepted)
            or any(v.change.request == change.request for v in self.versions)
        ):
            raise ValueError("stale or conflicting revision")
        segments = _correct(self.versions[-1].segments if count else (), change)
        result = replace(self, versions=(*self.versions, Version(accepted, change, segments)))
        self._check(current)
        return result

    def read(
        self, t: datetime, *, known: datetime, current: Authority, revision: int | None = None
    ) -> Decision | None:
        self._check(current)
        n = bisect_right(self.versions, utc(known), key=attrgetter("accepted"))
        if revision is not None:
            if type(revision) is not int or revision < 0 or revision > len(self.versions):
                raise ValueError("unknown revision")
            n = min(n, revision)
        value = self.versions[n - 1].at(t) if n else None
        self._check(current)
        return value


def resolve(
    histories: tuple[History, ...],
    relation: Relation,
    cut: Cut,
    t: datetime,
    *,
    known: datetime,
    current: Authority,
) -> Decision | None:
    """Never borrow another predicate, item, subject or attestation class."""
    match = None
    for history in histories:
        if history.relation != relation or history.cut != cut:
            continue
        if match is not None and history != match:
            raise ValueError("conflicting histories")
        match = history
    return match.read(t, known=known, current=current) if match is not None else None


@dataclass(frozen=True, slots=True, repr=False)
class Position:
    """Revision of one exclusive producer key. Equal timestamps do not imply equal cuts."""

    cut: Cut
    relation: Relation
    revision: int

    def __post_init__(self) -> None:
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError("invalid revision")


type Barrier = Callable[[tuple[Position, ...], datetime], bool]


def coordinated(
    histories: tuple[History, ...],
    positions: tuple[Position, ...],
    t: datetime,
    *,
    known: datetime,
    current: Authority,
    synchronized: Barrier,
    limit: int,
) -> tuple[Decision | None, ...] | None:
    """An unavailable population is distinct from a synchronized gap in coverage."""
    k = utc(known)
    if type(limit) is not int or not 0 < len(positions) == len(histories) <= limit:
        return None
    root = positions[0].cut
    indexed = {(h.cut, h.relation): h for h in histories}
    if (
        len(indexed) != len(positions)
        or len({p.relation for p in positions}) != len(positions)
        or any(
            not p.cut.complete
            or p.cut.scope != root.scope
            or p.cut.purpose != root.purpose
            or (p.cut, p.relation) not in indexed
            or p.revision != len(indexed[p.cut, p.relation].versions)
            for p in positions
        )
        or synchronized(positions, k) is not True
    ):
        return None
    values = tuple(
        indexed[p.cut, p.relation].read(t, known=k, current=current, revision=p.revision)
        for p in positions
    )
    if (
        any(current(p.cut, p.relation) is not True for p in positions)
        or synchronized(positions, k) is not True
    ):
        return None
    return values


def commit_change(
    history: History,
    command: Change,
    *,
    accepted: datetime,
    current: Authority,
    limit: int,
    compare_and_swap: Callable[[Position, History], bool],
) -> int:
    """Inside the owner's transaction. Return the original revision, never old content."""
    candidate = history.apply(command, accepted=accepted, current=current, limit=limit)
    if candidate is not history:
        expected = Position(history.cut, history.relation, command.expected)
        if compare_and_swap(expected, candidate) is not True:
            raise ValueError("concurrent change")
    candidate._check(current)
    return command.expected + 1


class Coverage(Enum):
    OUTSIDE = "outside"
    POSSIBLE = "possible"
    CONTAINED = "contained"


def month_coverage(year: int, month: int, zone: str, window: Span) -> Coverage:
    """Only membership in the whole civil month is known. Never synthesize an instant."""
    first = date(year, month, 1)
    following = date(year + int(month == 12), month % 12 + 1, 1)
    start = local_day_utc_bounds(first, zone)[0]
    end = local_day_utc_bounds(following, zone)[0]
    if window.start == window.end or window.end <= start or end <= window.start:
        return Coverage.OUTSIDE
    if window.start <= start and window.end >= end:
        return Coverage.CONTAINED
    return Coverage.POSSIBLE


@dataclass(frozen=True, slots=True, repr=False)
class Footprint:
    """Dependency keys include identity groups, dimensions and source proofs."""

    keys: frozenset[UUID]
    span: Span  # equal endpoints identify one observation

    def __post_init__(self) -> None:
        if (
            not isinstance(self.keys, frozenset)
            or not self.keys
            or any(not isinstance(key, UUID) for key in self.keys)
        ):
            raise ValueError("missing dependency keys")


@dataclass(frozen=True, slots=True, repr=False)
class Invalidation:
    # None means that the projection has lost its trace. Empty is a proven no-op.
    changes: tuple[Footprint, ...] | None

    @classmethod
    def from_correction(
        cls, history: History, *, current: Authority, keys: frozenset[UUID] | None
    ) -> Invalidation:
        """Include lost proofs even when the new version is an uncovered gap."""
        history._check(current)
        if not keys or not history.versions:
            return cls(None)
        change = history.versions[-1].change
        relation = history.relation
        touched = {relation.predicate, relation.subject.native, relation.target.native, *keys}
        if change.decision:
            touched.add(change.decision.proof)
        if len(history.versions) > 1:
            previous = history.versions[-2].segments
            start = bisect_right(previous, change.span.start, key=attrgetter("span.end"))
            for i in range(start, len(previous)):
                if previous[i].span.start >= change.span.end:
                    break
                touched.add(previous[i].decision.proof)
        history._check(current)
        return cls((Footprint(frozenset(touched), change.span),))

    def _affected(self, keys: frozenset[UUID], overlaps: Callable[[Span], bool]) -> bool:
        return (
            self.changes is None
            or not keys
            or any(
                not keys.isdisjoint(effect.keys) and overlaps(effect.span)
                for effect in self.changes
            )
        )

    def rolling(self, keys: frozenset[UUID], end: datetime, width: timedelta) -> bool:
        if width <= timedelta(0):
            raise ValueError("invalid window")
        t = utc(end)
        return self._affected(keys, lambda s: s.start <= t and t - s.end < width)

    def civil(self, keys: frozenset[UUID], day: date, zone: str) -> bool:
        a, b = local_day_utc_bounds(day, zone)
        return self._affected(
            keys, lambda s: s.start < b and (s.start >= a if s.start == s.end else s.end > a)
        )

    def cumulative(
        self, keys: frozenset[UUID], at: datetime, *, equivalent: datetime | None = None
    ) -> bool:
        # Only an owner-proved convergence after ALL relevant changes can end the range.
        t = utc(at)
        until = utc(equivalent) if equivalent is not None else None
        return self._affected(
            keys,
            lambda s: (
                s.start <= t and (until is None or t < until or until <= s.start or until < s.end)
            ),
        )
