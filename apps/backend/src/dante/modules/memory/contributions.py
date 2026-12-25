"""Private, request-scoped duration evidence (K43/K44).

A quantity is not an identity. Keep production, classification and the
owner's subsequent permission to use a result separate. No write port.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import timedelta
from enum import Enum
from uuid import UUID
from zoneinfo import ZoneInfo

from dante.modules.intelligence.application.estimates import Span, utc
from dante.modules.intelligence.application.timeline_intent import parse
from dante.modules.intelligence.application.turn_graph import Intake, Mode
from dante.modules.temporal.availability import Basis
from dante.modules.temporal.recording_evidence import Attempt, Recordings

from .admission import ActivityClaim


class Stage(Enum):
    PLAN = "plan"
    OPEN = "open"
    PERFORMED = "performed"
    PREFERENCE = "preference"


class Use(Enum):
    TASK = "task"
    NATIVE = "native"
    # The caller still needs the personal owner's authorization.
    OWNER_REVIEW = "owner_review"


@dataclass(frozen=True, slots=True, repr=False)
class Scope:
    account: UUID
    person: UUID
    generation: int
    work: UUID

    def __post_init__(self) -> None:
        if (
            type(self.generation) is not int
            or self.generation < 0
            or not all(isinstance(x, UUID) for x in (self.account, self.person, self.work))
        ):
            raise ValueError("invalid scope")


@dataclass(frozen=True, slots=True, repr=False)
class Chat:
    turn: UUID
    source: Intake
    # Resolved only by the activity owner after checking for namesakes.
    activity: UUID | None = None


@dataclass(frozen=True, slots=True, repr=False)
class Schedule:
    calendar: Basis
    schedule: UUID


@dataclass(frozen=True, slots=True, repr=False)
class Session:
    activity: UUID
    attempt: Attempt


@dataclass(frozen=True, slots=True, repr=False)
class Field:
    tool: UUID
    version: UUID
    field: UUID
    stage: Stage
    unit: str


@dataclass(frozen=True, slots=True, repr=False)
class ToolGrant:
    scope: Scope
    fields: frozenset[Field]


@dataclass(frozen=True, slots=True, repr=False)
class Sample:
    definition: Field
    row: UUID
    revision: UUID
    execution: UUID
    author: UUID
    subject: UUID
    value: int


@dataclass(frozen=True, slots=True, repr=False)
class MessageBasis:
    activity: UUID | None
    locale: str
    segments: tuple[tuple[str, int, int], ...]


@dataclass(frozen=True, slots=True, repr=False)
class PlanBasis:
    interval: Span


@dataclass(frozen=True, slots=True, repr=False)
class Duration:
    scope: Scope
    origin: MessageBasis | PlanBasis | Session | Sample
    root: tuple[UUID, ...]
    revision: UUID | int
    stage: Stage
    amount: timedelta | None
    maximum: Use

    @property
    def family(self) -> str | None:
        if self.stage is Stage.PREFERENCE:
            return "PK.F05"
        if self.stage is Stage.PERFORMED:
            return "PK.F02"
        return None


def chat(scope: Scope, origin: Chat) -> Duration | None:
    t = origin.source
    if (
        t.owner != scope.account
        or not t.segments
        or any(s.mode is not Mode.DIRECT or s.revision != t.revision for s in t.segments)
    ):
        return None
    root = (t.branch, origin.turn, t.request)
    basis = MessageBasis(
        origin.activity, t.locale, tuple((s.ref, s.start, len(s.text)) for s in t.segments)
    )
    if origin.activity is None:
        request = parse(t.text, t.accepted.astimezone(ZoneInfo(t.zone)).date())
        if not request or not request.duration:
            return None
        return Duration(
            scope,
            basis,
            root,
            t.revision,
            Stage.PLAN,
            timedelta(minutes=request.duration),
            Use.TASK,
        )
    claim = ActivityClaim.from_source(t)
    if not claim or claim.erase:
        return None
    values = [
        f.minutes
        for f in claim.fields
        if f.operation == "SET" and f.dimension == "minutes" and f.minutes is not None
    ]
    if len(values) != 1:
        return None
    return Duration(
        scope,
        basis,
        root,
        t.revision,
        Stage.PREFERENCE,
        timedelta(minutes=values[0]),
        Use.OWNER_REVIEW,
    )


def planned(scope: Scope, source: Schedule) -> Duration | None:
    basis = source.calendar
    if (
        basis.account != scope.account
        or not basis.roots
        or any(root.person != scope.person for root in basis.roots)
    ):
        return None
    entries = [row for row in basis.occupied if row.schedule == source.schedule]
    if len(entries) != 1:
        return None
    row = entries[0]
    root = (row.schedule, row.occurrence) if row.occurrence else (row.schedule,)
    return Duration(
        scope,
        PlanBasis(Span(row.interval.start, row.interval.end)),
        root,
        row.state,
        Stage.PLAN,
        utc(row.interval.end) - utc(row.interval.start),
        Use.NATIVE,
    )


def sessions(scope: Scope, cut: Recordings, activity: UUID) -> tuple[Duration, ...]:
    """Only take current attempts from the owner's authenticated cut."""
    if (
        cut.root.person != scope.person
        or activity not in cut.attempts
        or not any(ref == activity for ref, _ in cut.versions)
    ):
        raise PermissionError("missing recording basis")
    result = []
    for row in cut.attempts[activity]:
        origin = Session(activity, row)
        if row.end is None:
            if row.active:
                raise ValueError("open measurement")
            result.append(
                Duration(scope, origin, (row.session,), row.revision, Stage.OPEN, None, Use.NATIVE)
            )
            continue
        left = utc(row.start)
        end = utc(row.end)
        if end <= left or not row.active:
            raise ValueError("missing recording")
        amount = timedelta()
        for a, b in row.active:
            if not left <= utc(a) <= utc(b) <= end:
                raise ValueError("invalid active interval")
            amount += utc(b) - utc(a)
            left = utc(b)
        result.append(
            Duration(
                scope, origin, (row.session,), row.revision, Stage.PERFORMED, amount, Use.NATIVE
            )
        )
    return distinct(scope, result)


def tool(
    scope: Scope,
    definition: Field,
    read: Callable[[Scope, Field], Sample | None],
    *,
    grant: ToolGrant,
) -> Duration | None:
    """Trusted owner callback, no default source, connector or inference rights."""
    if (
        scope != grant.scope
        or definition not in grant.fields
        or definition.stage not in {Stage.PLAN, Stage.PERFORMED}
        or definition.unit not in {"minutes", "seconds"}
    ):
        return None
    sample = read(scope, definition)
    if (
        not sample
        or sample.definition != definition
        or sample.subject != scope.person
        or sample.author != scope.person
        or type(sample.value) is not int
        or sample.value <= 0
    ):
        return None
    try:
        amount = timedelta(seconds=sample.value * (60 if definition.unit == "minutes" else 1))
    except OverflowError:
        return None
    root = (definition.tool, definition.field, sample.row, sample.execution)
    return Duration(scope, sample, root, sample.revision, definition.stage, amount, Use.TASK)


def distinct(scope: Scope, items: Iterable[Duration]) -> tuple[Duration, ...]:
    """Same version is inert. Two revisions require a fresh authorized read."""
    current: dict[tuple[type, tuple[UUID, ...]], Duration] = {}
    for item in items:
        if item.scope != scope:
            raise PermissionError("stale contribution")
        key = (type(item.origin), item.root)
        if current.setdefault(key, item) != item:
            raise ValueError("conflicting contribution")
    return tuple(current.values())


def practice(scope: Scope, items: Iterable[Duration]) -> tuple[Span, ...]:
    """Only native closed sessions contribute intervals for recorded practice.

    Consumers use the union of intervals. Overlapping parts, or corroborating
    statements and measurements, never increase the registered duration.
    """
    return tuple(
        Span(a, b)
        for item in distinct(scope, items)
        if isinstance(item.origin, Session)
        and item.stage is Stage.PERFORMED
        and item.origin.attempt.end is not None
        for a, b in item.origin.attempt.active
    )
