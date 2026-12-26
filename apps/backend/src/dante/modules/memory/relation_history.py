"""K05/K31/K33. Compile an authorized owner history for a single relationship.

Immutable replacements are complete values for a native compare-and-swap.
No historical selector grants access to data by itself.
"""

from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum
from operator import attrgetter
from uuid import UUID

from dante.modules.intelligence.application.estimates import Span, utc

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
        if not self.cut.complete or not current(self.cut, self.relation):
            raise PermissionError("history unavailable")

    def apply(
        self, change: Change, *, accepted: datetime, current: Authority, limit: int
    ) -> History:
        self._check(current)
        accepted = utc(accepted)
        count = len(self.versions)
        if change.expected < count and self.versions[change.expected].change == change:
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
