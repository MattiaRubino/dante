"""Private, request-scoped duration evidence (K43/K44).

A quantity is not an identity. Keep production, classification and the
owner's subsequent permission to use a result separate. No write port.
"""

from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
from dante.modules.intelligence.application.estimates import Span, utc
from dante.modules.intelligence.application.timeline_intent import parse
from dante.modules.intelligence.application.turn_graph import Intake, Mode
from dante.modules.temporal.availability import Basis
from dante.modules.temporal.recording_evidence import (
    Attempt,
    RecordedWindow,
    Recordings,
    recorded_window,
)
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.time import covered_duration

from .admission import ActivityClaim


class Stage(Enum):
    PLAN = "plan"
    OPEN = "open"
    PERFORMED = "performed"
    OBSERVED = "observed"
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
class SampleKey:
    row: UUID
    incarnation: UUID
    execution: UUID
    slot: UUID
    revision: UUID

    def __post_init__(self) -> None:
        if not all(
            isinstance(v, UUID)
            for v in (self.row, self.incarnation, self.execution, self.slot, self.revision)
        ):
            raise ValueError("invalid measurement reference")


@dataclass(frozen=True, slots=True, repr=False)
class Sample:
    definition: Field
    key: SampleKey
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


def _session(activity: UUID, row: Attempt) -> tuple[Session, timedelta | None]:
    """Normalize once. Python's wall-clock equality can hide a changed fold."""
    begin = utc(row.start)
    if row.end is None:
        if row.active:
            raise ValueError("open measurement")
        return Session(
            activity, Attempt(row.session, row.schedule, row.revision, begin, None, ())
        ), None
    end = utc(row.end)
    if end <= begin or not row.active:
        raise ValueError("missing recording")
    amount = timedelta()
    left = begin
    active = []
    for a, b in row.active:
        a, b = utc(a), utc(b)
        if not left <= a <= b <= end:
            raise ValueError("invalid active interval")
        # Pauses touching an edge can leave an empty interval.
        if a < b:
            active.append((a, b))
            amount += b - a
        left = b
    attempt = Attempt(row.session, row.schedule, row.revision, begin, end, tuple(active))
    return Session(activity, attempt), amount


def session_groups(scope: Scope, cut: Recordings) -> dict[UUID, tuple[Duration, ...]]:
    """One linear pass across opportunities. A session has one native activity."""
    if cut.root.person != scope.person or not cut.covers_targets():
        raise PermissionError("missing recording basis")
    groups: dict[UUID, list[Duration]] = {ref: [] for ref in cut.attempts}
    seen: dict[UUID, Session] = {}
    for ref, attempts in cut.attempts.items():
        if attempts and ref in cut.skipped:
            raise ValueError("inconsistent attempt")
        for row in attempts:
            source, amount = _session(ref, row)
            if row.session in seen:
                if seen[row.session] != source:
                    raise ValueError("conflicting attempt")
                continue
            seen[row.session] = source
            stage = Stage.OPEN if amount is None else Stage.PERFORMED
            groups[ref].append(
                Duration(scope, source, (row.session,), row.revision, stage, amount, Use.NATIVE)
            )
    return {ref: tuple(values) for ref, values in groups.items()}


def sessions(scope: Scope, cut: Recordings, activity: UUID) -> tuple[Duration, ...]:
    """Read only the requested activity after validating the cut as a whole."""
    if activity not in cut.attempts:
        raise PermissionError("missing recording basis")
    return session_groups(scope, cut)[activity]


def tool(
    scope: Scope,
    definition: Field,
    read: Callable[[Scope, Field], Sample | None],
    *,
    grant: ToolGrant,
    expected: SampleKey,
    current: Callable[[Scope, Field, SampleKey], bool],
) -> Duration | None:
    """Trusted owner callback, no default source, connector or inference rights."""
    if (
        scope != grant.scope
        or definition not in grant.fields
        or definition.stage not in {Stage.PLAN, Stage.PERFORMED}
        or definition.unit not in {"minutes", "seconds"}
        or current(scope, definition, expected) is not True
    ):
        return None
    sample = read(scope, definition)
    if (
        not sample
        or sample.definition != definition
        or sample.key != expected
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
    if current(scope, definition, expected) is not True:
        return None
    root = (
        definition.tool,
        definition.field,
        expected.row,
        expected.incarnation,
        expected.execution,
        expected.slot,
    )
    return Duration(scope, sample, root, expected.revision, definition.stage, amount, Use.TASK)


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


@dataclass(frozen=True, slots=True, repr=False)
class Attendance:
    """A trusted person's participation cut, never an Event Actual or a response to an invitation."""

    scope: Scope
    event: UUID
    actual_state: UUID
    revision: UUID
    visits: tuple[Span, ...]


@dataclass(frozen=True, slots=True, repr=False)
class Participation:
    expected: str | None
    occurred: bool | None
    attended: timedelta | None
    basis: UUID | None


@asynccontextmanager
async def authorized_scope(
    db: AsyncSession, ctx: DanteContext, scope: Scope, *, idle: int
) -> AsyncIterator[None]:
    """The owner generation stays stable, while logout may still win during the read."""
    await require_interactive(db, ctx, idle)
    if scope.person != ctx.self_person_ref or scope.account != ctx.principal.account_ref:
        raise PermissionError("unavailable contribution")
    generation = await db.scalar(
        select(Owner.memory_generation)
        .where(Owner.account_ref == scope.account, Owner.self_person_ref == scope.person)
        .with_for_update(read=True)
    )
    if generation != scope.generation:
        raise PermissionError("unavailable contribution")
    yield
    await require_interactive(db, ctx, idle, lock=True)


async def participation(
    db: AsyncSession,
    ctx: DanteContext,
    scope: Scope,
    event: UUID,
    *,
    idle: int,
    proof: Attendance | None = None,
) -> Participation:
    """Internal, authorized read. No personal attendance producer is enabled by default."""
    async with authorized_scope(db, ctx, scope, idle=idle):
        # Read both native facets in a single snapshot. An invitee may be someone else.
        row = (
            await db.execute(
                text("""
            SELECT p.requirement_code, a.realization_occurred, a.material_state_ref
            FROM dante.event_expectation e
            LEFT JOIN LATERAL dante.list_self_event_expected_participation(:actor,e.event_ref) p
                ON p.participant_person_ref=:actor
            LEFT JOIN LATERAL dante.get_self_subject_actual(:actor,'event',e.event_ref) a ON TRUE
            WHERE e.self_person_ref=:actor AND e.event_ref=:event
        """),
                {"actor": scope.person, "event": event},
            )
        ).one_or_none()
        if not row:
            raise PermissionError("unavailable participation")
        if proof is None:
            return Participation(row.requirement_code, row.realization_occurred, None, None)
        if (
            proof.scope != scope
            or proof.event != event
            or row.realization_occurred is not True
            or proof.actual_state != row.material_state_ref
            or not isinstance(proof.revision, UUID)
            or not proof.visits
            or any(span.end <= span.start for span in proof.visits)
        ):
            raise PermissionError("unavailable participation")
        return Participation(
            row.requirement_code,
            True,
            covered_duration((span.start, span.end) for span in proof.visits),
            proof.revision,
        )


@dataclass(frozen=True, slots=True, repr=False)
class ReportedPractice:
    """An already admitted statement, never a request to record a session."""

    scope: Scope
    activity: UUID
    source: UUID
    revision: UUID
    period: Span
    duration: timedelta


@dataclass(frozen=True, slots=True, repr=False)
class PracticeComparison:
    reported: ReportedPractice
    measurement: RecordedWindow


def compare_practice(
    scope: Scope,
    statement: ReportedPractice,
    cut: Recordings,
    period: Span,
    *,
    now: datetime,
    current: Callable[[ReportedPractice], bool],
) -> PracticeComparison:
    """Two origins and two windows. No additive or qualification operation."""
    if (
        statement.scope != scope
        or cut.root.person != scope.person
        or cut.attempts.keys() != {statement.activity}
        or not current(statement)
    ):
        raise PermissionError("unavailable practice")
    if (
        not all(
            isinstance(v, UUID) for v in (statement.source, statement.revision, statement.activity)
        )
        or statement.period.start >= statement.period.end
        or statement.duration < timedelta()
    ):
        raise ValueError("invalid statement")
    result = PracticeComparison(statement, recorded_window(cut, period.start, period.end, now))
    if not current(statement):
        raise PermissionError("unavailable practice")
    return result
