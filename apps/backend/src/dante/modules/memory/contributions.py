"""Private, request-scoped evidence (K43/K44).

A quantity is not an identity. Keep production, classification and the
owner's subsequent permission to use a result separate. No write port.
"""

from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from .source_changes import Configuration
from zoneinfo import ZoneInfo

from sqlalchemy import select, text, true
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
from dante.modules.intelligence.application.estimates import Span, utc
from dante.modules.intelligence.application.timeline_intent import parse
from dante.modules.intelligence.application.turn_graph import Intake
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

from . import habits
from .admission import ActivityClaim
from .claims import direct_source
from .rules import MemoryChange, SeriesKind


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
    series: SeriesKind | None = None


@dataclass(frozen=True, slots=True, repr=False)
class Schedule:
    calendar: Basis
    schedule: UUID


@dataclass(frozen=True, slots=True, repr=False)
class Session:
    scope: Scope
    activity: UUID
    attempt: Attempt
    amount: timedelta | None


@dataclass(frozen=True, slots=True, repr=False)
class Field:
    tool: UUID
    version: UUID
    field: UUID
    stage: Stage
    unit: str

    def __post_init__(self) -> None:
        if (
            not all(isinstance(v, UUID) for v in (self.tool, self.version, self.field))
            or not isinstance(self.stage, Stage)
            or not isinstance(self.unit, str)
            or not self.unit.strip()
        ):
            raise ValueError("invalid producer field")


class Purpose(Enum):
    """Exclusive consumer of a field grant, in addition to the owner's per-request checks."""

    DURATION = "duration"
    MEASUREMENT = "measurement"
    PROJECTION = "projection"
    HEALTH_PROPOSAL = "health_proposal"


class Family(Enum):
    IDENTITY = "PK.F01"
    PRACTICE = "PK.F02"
    SKILL = "PK.F03"
    INTEREST = "PK.F04"
    PREFERENCE = "PK.F05"
    HABIT = "PK.F06"
    CONSTRAINT = "PK.F07"
    CONDITION = "PK.F08"
    RESOURCE = "PK.F09"
    AVAILABILITY = "PK.F10"


class Treatment(Enum):
    LOCAL = "local_task"
    HEALTH = "protected_proposal"
    DENY = "restricted"


@dataclass(frozen=True, slots=True, repr=False)
class ClassifiedField:
    field: Field
    family: Family
    treatment: Treatment


@dataclass(frozen=True, slots=True, repr=False)
class ToolPolicy:
    """Owner's private decision for one task. No retention or forwarding rights.

    Combined treatment must be attested independently, even when every
    individual field looks ordinary. The caller still verifies the live
    decision and native revisions on each use.
    """

    scope: Scope
    recipient: UUID
    purpose: Purpose
    version: UUID
    decision: UUID
    inputs: frozenset[ClassifiedField]
    combined: Treatment
    expires: datetime
    definition: Configuration | None = None

    def covers(self, scope: Scope, purpose: Purpose, fields: frozenset[Field]) -> bool:
        if (
            self.scope != scope
            or (self.definition is not None and purpose is not Purpose.PROJECTION)
            or self.recipient != scope.person
            or self.purpose is not purpose
            or not isinstance(self.version, UUID)
            or not isinstance(self.decision, UUID)
            or not isinstance(self.expires, datetime)
            or self.expires.utcoffset() is None
            or not isinstance(self.inputs, frozenset)
            or not fields
            or len(self.inputs) != len(fields)
            or any(
                not isinstance(i, ClassifiedField) or not isinstance(i.family, Family)
                for i in self.inputs
            )
            or frozenset(i.field for i in self.inputs) != fields
        ):
            return False
        if purpose is Purpose.HEALTH_PROPOSAL:
            return (
                len(fields) == 1
                and self.combined is Treatment.HEALTH
                and all(
                    i.family is Family.CONDITION and i.treatment is Treatment.HEALTH
                    for i in self.inputs
                )
            )
        if purpose is Purpose.DURATION and (
            len(fields) != 1 or any(i.family is not Family.PRACTICE for i in self.inputs)
        ):
            return False
        return self.combined is Treatment.LOCAL and all(
            i.treatment is Treatment.LOCAL for i in self.inputs
        )


def _now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True, repr=False)
class ToolGrant:
    scope: Scope
    fields: frozenset[Field]
    purpose: Purpose
    policy: ToolPolicy
    _covered: bool = field(init=False, repr=False, compare=False)

    def active(self, purpose: Purpose) -> bool:
        return self._covered and self.purpose is purpose and _now() < self.policy.expires

    def __post_init__(self) -> None:
        if (
            not isinstance(self.purpose, Purpose)
            or not isinstance(self.scope, Scope)
            or not isinstance(self.fields, frozenset)
            or any(not isinstance(field, Field) for field in self.fields)
        ):
            raise ValueError("invalid producer grant")
        # A grant cannot assign different meanings to one version of a column.
        if len({(f.tool, f.version, f.field) for f in self.fields}) != len(self.fields):
            raise ValueError("ambiguous producer field")
        object.__setattr__(
            self,
            "_covered",
            isinstance(self.policy, ToolPolicy)
            and self.policy.covers(self.scope, self.purpose, self.fields),
        )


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
    scope: Scope
    root: tuple[UUID, UUID, UUID]
    revision: int
    accepted: datetime
    zone: str
    locale: str
    segments: tuple[tuple[str, int, int], ...]
    activity: UUID | None
    series: SeriesKind | None


def _message(scope: Scope, origin: Chat) -> MessageBasis | None:
    """Rebuild boundaries on the exact authorized text. Never retain the text."""
    t = origin.source
    if (
        t.owner != scope.account
        or not all(isinstance(v, UUID) for v in (origin.turn, t.branch, t.request))
        or (origin.activity is not None and not isinstance(origin.activity, UUID))
        or (
            origin.series is not None
            and (origin.activity is None or origin.series not in ("routine", "event"))
        )
        or not direct_source(t)
    ):
        return None
    return MessageBasis(
        scope,
        (t.branch, origin.turn, t.request),
        t.revision,
        t.accepted.astimezone(UTC),
        t.zone,
        t.locale,
        tuple((s.ref, s.start, len(s.text)) for s in t.segments),
        origin.activity,
        origin.series,
    )


@dataclass(frozen=True, slots=True, repr=False)
class Preference:
    basis: MessageBasis
    claim: ActivityClaim

    @property
    def family(self) -> str | None:
        # A cancellation or erasure is a control, never a new preference.
        return "PK.F05" if any(f.operation == "SET" for f in self.claim.fields) else None

    def permits(self, command: MemoryChange) -> bool:
        return (
            self.basis.scope.work == command.request
            and self.basis.activity == command.target
            and self.basis.series == command.series
            and self.basis.zone == command.zone
            and command.inference is None
            and command.release is None
            and command.current_since is None
            and self.claim.permits(command)
        )


def preference(scope: Scope, origin: Chat) -> Preference | None:
    """The owner still resolves the subject and verifies the live turn under lock."""
    if origin.activity is None or not (basis := _message(scope, origin)):
        return None
    claim = ActivityClaim.from_source(origin.source)
    return Preference(basis, claim) if claim else None


@dataclass(frozen=True, slots=True, repr=False)
class Habit:
    basis: MessageBasis
    declarations: habits.Bundle
    includes_preference: bool = False
    family = "PK.F06"


def habit(scope: Scope, origin: Chat, *, has_parent: bool = False) -> Habit | None:
    if origin.activity is not None or not (basis := _message(scope, origin)):
        return None
    claims = habits.bundle(origin.source.text)
    joint = None if claims else habits.combined(origin.source.text, has_parent=has_parent)
    if joint:
        claims = joint.times
    if not claims or claims.conflict:
        return None
    return Habit(basis, claims, joint is not None)


@dataclass(frozen=True, slots=True, repr=False)
class PlanBasis:
    scope: Scope
    root: tuple[UUID, ...]
    revision: UUID
    interval: Span


@dataclass(frozen=True, slots=True, repr=False)
class MessageTime:
    basis: MessageBasis
    amount: timedelta


@dataclass(frozen=True, slots=True, repr=False)
class Measurement:
    grant: ToolGrant
    scope: Scope
    sample: Sample
    amount: timedelta
    # Request-local producer check. Excluded from equality: every copy
    # must pass independently before deduplication.
    current: Callable[[Measurement], bool] = field(compare=False)

    def verify(self) -> None:
        if (
            self.grant.scope != self.scope
            or self.sample.definition not in self.grant.fields
            or self.sample.subject != self.scope.person
            or self.sample.author != self.scope.person
            or not self.grant.active(Purpose.DURATION)
            or self.current(self) is not True
            or not self.grant.active(Purpose.DURATION)
        ):
            raise PermissionError("stale contribution")


@dataclass(frozen=True, slots=True, repr=False)
class Duration:
    """Identity, stage and rights follow the producer and cannot be set by consumers."""

    origin: MessageTime | PlanBasis | Session | Measurement

    @property
    def scope(self) -> Scope:
        item = self.origin
        return item.basis.scope if isinstance(item, MessageTime) else item.scope

    @property
    def root(self) -> tuple[UUID, ...]:
        item = self.origin
        if isinstance(item, MessageTime):
            return item.basis.root
        if isinstance(item, PlanBasis):
            return item.root
        if isinstance(item, Session):
            return (item.attempt.session,)
        column, key = item.sample.definition, item.sample.key
        return (column.tool, column.field, key.row, key.incarnation, key.execution, key.slot)

    @property
    def revision(self) -> UUID | int:
        item = self.origin
        if isinstance(item, MessageTime):
            return item.basis.revision
        if isinstance(item, PlanBasis):
            return item.revision
        if isinstance(item, Session):
            return item.attempt.revision
        return item.sample.key.revision

    @property
    def stage(self) -> Stage:
        item = self.origin
        if isinstance(item, MessageTime):
            return Stage.PREFERENCE if item.basis.activity is not None else Stage.PLAN
        if isinstance(item, PlanBasis):
            return Stage.PLAN
        if isinstance(item, Session):
            return Stage.OPEN if item.attempt.end is None else Stage.PERFORMED
        return item.sample.definition.stage

    @property
    def amount(self) -> timedelta | None:
        item = self.origin
        if isinstance(item, PlanBasis):
            return utc(item.interval.end) - utc(item.interval.start)
        if isinstance(item, Measurement):
            item.verify()
        return item.amount

    @property
    def maximum(self) -> Use:
        if isinstance(self.origin, (Session, PlanBasis)):
            return Use.NATIVE
        if self.stage is Stage.PREFERENCE:
            return Use.OWNER_REVIEW
        return Use.TASK

    @property
    def family(self) -> str | None:
        if self.stage is Stage.PREFERENCE:
            return "PK.F05"
        if self.stage is Stage.PERFORMED:
            return "PK.F02"
        return None


def chat(scope: Scope, origin: Chat) -> Duration | None:
    if origin.activity is None:
        if not (basis := _message(scope, origin)):
            return None
        request = parse(origin.source.text, basis.accepted.astimezone(ZoneInfo(basis.zone)).date())
        if not request or not request.duration:
            return None
        return Duration(MessageTime(basis, timedelta(minutes=request.duration)))
    proposal = preference(scope, origin)
    if not proposal or not proposal.family:
        return None
    values = [
        f.minutes
        for f in proposal.claim.fields
        if f.operation == "SET" and f.dimension == "minutes" and f.minutes is not None
    ]
    if len(values) != 1:
        return None
    return Duration(MessageTime(proposal.basis, timedelta(minutes=values[0])))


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
    return Duration(PlanBasis(scope, root, row.state, Span(row.interval.start, row.interval.end)))


def _session(scope: Scope, activity: UUID, row: Attempt) -> Session:
    """Normalize once. Python's wall-clock equality can hide a changed fold."""
    begin = utc(row.start)
    if row.end is None:
        if row.active:
            raise ValueError("open measurement")
        return Session(
            scope, activity, Attempt(row.session, row.schedule, row.revision, begin, None, ()), None
        )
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
    return Session(scope, activity, attempt, amount)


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
            source = _session(scope, ref, row)
            if row.session in seen:
                if seen[row.session] != source:
                    raise ValueError("conflicting attempt")
                continue
            seen[row.session] = source
            groups[ref].append(Duration(source))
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
    current: Callable[[ToolGrant, Field, SampleKey], bool],
) -> Duration | None:
    """Trusted owner callback, no default source, connector or inference rights."""
    if (
        not grant.active(Purpose.DURATION)
        or scope != grant.scope
        or definition not in grant.fields
        or definition.stage not in {Stage.PLAN, Stage.PERFORMED}
        or definition.unit not in {"minutes", "seconds"}
        or current(grant, definition, expected) is not True
        or not grant.active(Purpose.DURATION)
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
    if (
        not grant.active(Purpose.DURATION)
        or current(grant, definition, expected) is not True
        or not grant.active(Purpose.DURATION)
    ):
        return None

    def recheck(item: Measurement) -> bool:
        return (
            item.grant is grant
            and item.scope == scope
            and item.sample is sample
            and item.amount == amount
            and current(grant, definition, expected) is True
        )

    return Duration(Measurement(grant, scope, sample, amount, recheck))


def distinct(scope: Scope, items: Iterable[Duration]) -> tuple[Duration, ...]:
    """Same version is inert. Two revisions require a fresh authorized read."""
    current: dict[tuple[type, tuple[UUID, ...]], Duration] = {}
    for item in items:
        if item.scope != scope:
            raise PermissionError("stale contribution")
        if isinstance(item.origin, Measurement):
            item.origin.verify()
        key = (type(item.origin), item.root)
        if current.setdefault(key, item) != item:
            raise ValueError("conflicting contribution")
    for item in current.values():
        if isinstance(item.origin, Measurement):
            item.origin.verify()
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
    db: AsyncSession, ctx: DanteContext, scope: Scope, *, idle: int, require_enabled: bool = False
) -> AsyncIterator[None]:
    """The owner generation stays stable, while logout may still win during the read."""
    await require_interactive(db, ctx, idle)
    if scope.person != ctx.self_person_ref or scope.account != ctx.principal.account_ref:
        raise PermissionError("unavailable contribution")
    generation = await db.scalar(
        select(Owner.memory_generation)
        .where(
            Owner.account_ref == scope.account,
            Owner.self_person_ref == scope.person,
            Owner.memory_paused.is_not(True) if require_enabled else true(),
        )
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
        or current(statement) is not True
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
    if current(statement) is not True:
        raise PermissionError("unavailable practice")
    return result
