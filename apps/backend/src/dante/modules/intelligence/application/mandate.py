"""Operation-scoped authority for private effects. No DTO here is a credential.

Only owner adapters construct the two sides from the stored decision and the
protected read. This layer has no way to acquire authority, dispatch or retry.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from uuid import UUID

from dante.modules.intelligence.contracts.policy import PolicyDecisionOutcome

Verdict = PolicyDecisionOutcome


class Right(Enum):
    INSPECT = "inspect"
    SIMULATE = "simulate"
    PROPOSE = "propose"
    ACCEPT = "accept"
    MOVE = "move"
    REQUEST_RECEIPT = "request_receipt"
    READ_RECEIPT = "read_receipt"
    CHECK = "check"
    PUBLISH_WINDOW = "publish_window"
    STOP = "stop"
    INVERSE = "inverse"


class Level(Enum):
    SIMULATION = "A"
    EXACT = "B"
    DELEGATED = "C"
    INITIATIVE = "D"


@dataclass(frozen=True, slots=True, repr=False)
class Scope:
    account: UUID
    person: UUID
    work: UUID
    clause: UUID
    revision: int
    # Authenticated session for an interactive decision, worker for a lease.
    actor: UUID
    level: Level

    def valid(self) -> bool:
        return (
            type(self.revision) is int
            and self.revision > 0
            and all(
                isinstance(v, UUID) and v.int
                for v in (self.account, self.person, self.work, self.clause, self.actor)
            )
        )


@dataclass(frozen=True, slots=True, repr=False)
class Consequence:
    action: Right
    target: UUID
    recipient: tuple[UUID, UUID]
    # The private receipt depends on the committed placement, never vice versa.
    after: Right | None = None


@dataclass(frozen=True, slots=True, repr=False)
class ChangeSet:
    scope: Scope
    effects: tuple[Consequence, ...]

    def required(self) -> frozenset[Right] | None:
        """Only qualified shapes have a channel, data projection and owner protocol."""
        if not self.scope.valid() or not self.effects:
            return None
        first, *rest = self.effects
        recipient = self.scope.account, self.scope.person
        if (
            not isinstance(first.target, UUID)
            or not first.target.int
            or first.recipient != recipient
            or first.after is not None
        ):
            return None
        if self.scope.level is Level.EXACT and first.action is Right.MOVE:
            if not rest:
                return frozenset((Right.ACCEPT, Right.MOVE))
            if rest == [Consequence(Right.REQUEST_RECEIPT, first.target, recipient, Right.MOVE)]:
                return frozenset((Right.ACCEPT, Right.MOVE, Right.REQUEST_RECEIPT))
        if (
            self.scope.level is Level.DELEGATED
            and first.action is Right.PUBLISH_WINDOW
            and first.target == self.scope.work
            and not rest
        ):
            return frozenset((Right.CHECK, Right.PUBLISH_WINDOW))
        return None


def decide(
    *,
    approved: ChangeSet,
    current: ChangeSet,
    rights: frozenset[Right],
    protected: bool,
    at: datetime,
    deadlines: tuple[datetime | None, ...],
) -> Verdict:
    """One indivisible decision. Missing proof is never an empty set of prohibitions."""
    if protected is not True or approved != current or not deadlines or at.utcoffset() is None:
        return Verdict.DENY
    required = approved.required()
    if not required or not required <= rights:
        return Verdict.DENY
    instant = at.astimezone(UTC)
    for deadline in deadlines:
        if deadline is None or deadline.utcoffset() is None or instant >= deadline.astimezone(UTC):
            return Verdict.DENY
    return Verdict.ALLOW
