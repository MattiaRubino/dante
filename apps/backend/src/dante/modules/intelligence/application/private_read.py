"""Private, interactive reads only. An allowed read never authorizes an effect."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome


class ReadOperation(StrEnum):
    DAY = "timeline.day"
    ACTIVITIES = "timeline.activities"
    EVENTS = "timeline.events"
    CLARIFICATION = "chat.clarification"
    SESSIONS = "timeline.sessions"
    AVAILABILITY = "timeline.availability"
    RECEIPT = "chat.receipt"
    HISTORY = "chat.history"
    LIBRARY = "chat.library"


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


@dataclass(frozen=True, slots=True, repr=False)
class ReadDecision:
    request: PrivateRead
    boundary: PolicyBoundary
    evaluated_at: datetime
    valid_until: datetime | None
    reason: ReadReason

    @property
    def outcome(self) -> PolicyDecisionOutcome:
        if self.reason is ReadReason.ELIGIBLE:
            return PolicyDecisionOutcome.ALLOW
        return PolicyDecisionOutcome.DENY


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
    if (
        not isinstance(request.operation, ReadOperation)
        or type(request.policy_revision) is not int
        or request.policy_revision != 1
        or request.purpose != "ask_dante"
        or request.destination != "home.private"
        or (
            boundary is not PolicyBoundary.CONTEXT_EXPOSURE
            and boundary is not PolicyBoundary.PUBLICATION
        )
    ):
        reason = ReadReason.UNSUPPORTED
    elif current is None:
        reason = ReadReason.NO_BASIS
    elif (
        request.account != current.account
        or request.session != current.session
        or request.subject != current.person
        or request.recipient != current.person
    ):
        reason = ReadReason.OUT_OF_SCOPE
    elif (
        now.utcoffset() is None
        or current.valid_until.utcoffset() is None
        or now >= current.valid_until
    ):
        reason = ReadReason.EXPIRED
    elif boundary is PolicyBoundary.PUBLICATION:
        if (
            admission is None
            or admission.boundary is not PolicyBoundary.CONTEXT_EXPOSURE
            or admission.outcome is not PolicyDecisionOutcome.ALLOW
            or admission.request != request
            or admission.valid_until is None
            or admission.evaluated_at.utcoffset() is None
            or admission.valid_until.utcoffset() is None
            or now < admission.evaluated_at
            or now >= admission.valid_until
        ):
            reason = ReadReason.STALE
        else:
            limit = min(admission.valid_until, current.valid_until)
            reason = ReadReason.ELIGIBLE
    elif admission is not None:
        reason = ReadReason.UNSUPPORTED
    else:
        reason = ReadReason.ELIGIBLE
    return ReadDecision(request, boundary, now, limit, reason)
