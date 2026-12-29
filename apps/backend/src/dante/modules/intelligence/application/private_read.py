"""Private, interactive reads only. An allowed read never authorizes an effect."""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from types import MappingProxyType
from uuid import UUID

from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome


class ReadOperation(StrEnum):
    DAY = "timeline.day"
    ACTIVITIES = "timeline.activities"
    EVENTS = "timeline.events"
    CLARIFICATION = "chat.clarification"
    SESSIONS = "timeline.sessions"
    OBJECTIVES = "timeline.objectives"
    AVAILABILITY = "timeline.availability"
    RECEIPT = "chat.receipt"
    HISTORY = "chat.history"
    LIBRARY = "chat.library"


class Projection(StrEnum):
    DETAIL = "detail"
    OCCUPANCY = "occupancy"
    RECEIPT = "receipt"
    HISTORY = "history"
    EXCERPT = "excerpt"
    CLARIFICATION = "clarification"


@dataclass(frozen=True, slots=True)
class ReadContract:
    """Private, one-shot reads. Only a declared day source has a Temporal route."""

    projection: Projection
    day_source: str | None = None
    day_kinds: tuple[str, ...] = ()
    purpose: str = "ask_dante"
    destination: str = "home.private"
    revision: int = 1


_READS = MappingProxyType(
    {
        ReadOperation.DAY: ReadContract(
            Projection.DETAIL, "temporal.window", ("activity", "routine", "event")
        ),
        ReadOperation.EVENTS: ReadContract(Projection.DETAIL, "temporal.window", ("event",)),
        ReadOperation.ACTIVITIES: ReadContract(
            Projection.DETAIL, "temporal.window", ("activity", "routine")
        ),
        ReadOperation.SESSIONS: ReadContract(Projection.DETAIL, "temporal.sessions", ("session",)),
        ReadOperation.AVAILABILITY: ReadContract(Projection.OCCUPANCY, "temporal.window"),
        ReadOperation.OBJECTIVES: ReadContract(Projection.DETAIL),
        ReadOperation.RECEIPT: ReadContract(Projection.RECEIPT),
        ReadOperation.HISTORY: ReadContract(Projection.HISTORY),
        ReadOperation.LIBRARY: ReadContract(Projection.EXCERPT),
        ReadOperation.CLARIFICATION: ReadContract(Projection.CLARIFICATION),
    }
)


def contract(operation: ReadOperation) -> ReadContract | None:
    return _READS.get(operation) if isinstance(operation, ReadOperation) else None


def projection(operation: ReadOperation) -> Projection:
    profile = contract(operation)
    if profile is None:
        raise ValueError("unclassified operation")
    return profile.projection


@dataclass(frozen=True, slots=True, repr=False)
class SourcePolicy:
    """One current owner restriction. A missing or changed basis invalidates use."""

    revision: int
    allowed: frozenset[Projection]
    denied: frozenset[Projection] = frozenset()
    memory_revision: UUID | None = None
    preferences_revision: int | None = None

    def permits(self, view: Projection) -> bool:
        return (
            type(self.revision) is int
            and self.revision == 1
            and isinstance(self.allowed, frozenset)
            and isinstance(self.denied, frozenset)
            and (self.memory_revision is None or isinstance(self.memory_revision, UUID))
            and (
                self.preferences_revision is None
                or (type(self.preferences_revision) is int and self.preferences_revision > 0)
            )
            and all(isinstance(item, Projection) for item in self.allowed | self.denied)
            and view in self.allowed
            and view not in self.denied
        )


class ReadReason(StrEnum):
    ELIGIBLE = "eligible"
    NO_BASIS = "no_basis"
    EXPIRED = "expired"
    OUT_OF_SCOPE = "out_of_scope"
    STALE = "stale"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True, repr=False)
class InteractiveAccess:
    """Current projection from the owner, never a saved browser credential."""

    account: UUID
    session: UUID
    person: UUID
    valid_until: datetime
    sources: tuple[SourcePolicy, ...]


@dataclass(frozen=True, slots=True, repr=False)
class PrivateRead:
    """One server-resolved use. No provider, worker, delegate or arbitrary recipient."""

    work: UUID
    operation: ReadOperation
    account: UUID
    session: UUID
    subject: UUID
    recipient: UUID
    purpose: str = "ask_dante"
    destination: str = "home.private"
    policy_revision: int = 1

    def classified(self) -> bool:
        profile = contract(self.operation)
        return (
            profile is not None
            and type(self.policy_revision) is int
            and self.policy_revision == profile.revision
            and self.purpose == profile.purpose
            and self.destination == profile.destination
            and all(
                isinstance(value, UUID)
                for value in (self.work, self.account, self.session, self.subject, self.recipient)
            )
        )


@dataclass(frozen=True, slots=True, repr=False)
class ReadDecision:
    request: PrivateRead
    boundary: PolicyBoundary
    evaluated_at: datetime
    valid_until: datetime | None
    reason: ReadReason
    sources: tuple[SourcePolicy, ...] = ()

    @property
    def outcome(self) -> PolicyDecisionOutcome:
        if self.reason is ReadReason.ELIGIBLE:
            return PolicyDecisionOutcome.ALLOW
        return PolicyDecisionOutcome.DENY

    def permits_use(self, expected: PrivateRead, now: datetime) -> bool:
        """Check the original grant at use time, independently of the query's as-of date."""
        return (
            self.boundary is PolicyBoundary.CONTEXT_EXPOSURE
            and self.outcome is PolicyDecisionOutcome.ALLOW
            and self.request == expected
            and self.request.classified()
            and expected.classified()
            and expected.subject == expected.recipient
            and bool(self.sources)
            and all(s.permits(projection(expected.operation)) for s in self.sources)
            and self.valid_until is not None
            and self.evaluated_at.utcoffset() is not None
            and self.valid_until.utcoffset() is not None
            and now.utcoffset() is not None
            and self.evaluated_at.astimezone(UTC)
            <= now.astimezone(UTC)
            < self.valid_until.astimezone(UTC)
        )


def decide_read(
    request: PrivateRead,
    boundary: PolicyBoundary,
    current: InteractiveAccess | None,
    now: datetime,
    *,
    admission: ReadDecision | None = None,
) -> ReadDecision:
    """Intersect the current session with the original scope at each material use."""
    limit = current.valid_until if current else None
    if not request.classified() or (
        boundary is not PolicyBoundary.CONTEXT_EXPOSURE
        and boundary is not PolicyBoundary.PUBLICATION
    ):
        reason = ReadReason.UNSUPPORTED
    elif current is None or not current.sources:
        reason = ReadReason.NO_BASIS
    elif (
        any(not source.permits(projection(request.operation)) for source in current.sources)
        or request.account != current.account
        or request.session != current.session
        or request.subject != current.person
        or request.recipient != current.person
    ):
        reason = ReadReason.OUT_OF_SCOPE
    elif (
        now.utcoffset() is None
        or current.valid_until.utcoffset() is None
        or now.astimezone(UTC) >= current.valid_until.astimezone(UTC)
    ):
        reason = ReadReason.EXPIRED
    elif boundary is PolicyBoundary.PUBLICATION:
        if (
            admission is None
            or admission.valid_until is None
            or not admission.permits_use(request, now)
            or admission.sources != current.sources
        ):
            reason = ReadReason.STALE
        else:
            limit = min(
                admission.valid_until, current.valid_until, key=lambda dt: dt.astimezone(UTC)
            )
            reason = ReadReason.ELIGIBLE
    elif admission is not None:
        reason = ReadReason.UNSUPPORTED
    else:
        reason = ReadReason.ELIGIBLE
    return ReadDecision(request, boundary, now, limit, reason, current.sources if current else ())
