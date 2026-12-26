"""Local F08 decision boundary. No live producer, clinical payload or external projection.

The protected owner supplies already authorized operational evidence for one
versioned proposal. No decision here is a diagnosis or a safety guarantee.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive

from . import health_permission
from .rules import application

type Mode = Literal["point", "bounded", "continuous", "intermittent", "unknown_end"]
type Effect = Literal["incompatible", "compatible", "unproven", "conflict"]
type Result = Literal[
    "RESTRICTED",
    "STALE",
    "UNAVAILABLE",
    "UNKNOWN",
    "CONFLICT",
    "EXCLUDE",
    "NO_APPLICABLE_RULE",
    "NO_CONFLICT",
]


def _instant(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("unresolved_instant")
    return value.astimezone(UTC)


@dataclass(frozen=True, slots=True, repr=False)
class Proposal:
    """Server-resolved instants and versions, never parsed from a caller's prompt."""

    permission: UUID
    proposal_revision: UUID
    evidence_revision: UUID
    start: datetime
    end: datetime
    knowledge_revision: UUID | None = None

    def __post_init__(self) -> None:
        # Comparing equal-zone datetimes directly can collapse the two folds.
        object.__setattr__(self, "start", _instant(self.start))
        object.__setattr__(self, "end", _instant(self.end))
        if self.start >= self.end:
            raise ValueError("empty_interval")


@dataclass(frozen=True, slots=True, repr=False)
class Episode:
    """One owner-resolved dimension. Intermittent coverage uses one row per known span."""

    mode: Mode
    start: datetime
    end: datetime | None
    effect: Effect

    def __post_init__(self) -> None:
        if self.mode not in {"point", "bounded", "continuous", "intermittent", "unknown_end"}:
            raise ValueError("unknown_mode")
        if self.effect not in {"incompatible", "compatible", "unproven", "conflict"}:
            raise ValueError("unknown_effect")
        if (self.end is not None) != (self.mode in {"bounded", "intermittent"}):
            raise ValueError("invalid_bounds")
        start = _instant(self.start)
        if self.end is not None and start >= _instant(self.end):
            raise ValueError("empty_interval")

    def during(self, proposal: Proposal) -> Effect | None:
        # A measurement is never an interval constraint. A qualified owner
        # must independently establish any restriction derived from it.
        if self.mode == "point" or _instant(self.start) >= _instant(proposal.end):
            return None
        if self.mode == "unknown_end":
            return "unproven"
        if self.end is not None:
            span = application(proposal.start, proposal.end, self.start, self.end)
            if not span.overlaps:
                return None
        return self.effect


@dataclass(frozen=True, slots=True, repr=False)
class Snapshot:
    """No personal text. The producer resolves corrections and conflicts at its current cut."""

    account: UUID
    person: UUID
    proposal: Proposal
    complete: bool
    episodes: tuple[Episode, ...]


type ReadSnapshot = Callable[[AsyncSession, DanteContext, Proposal], Awaitable[Snapshot | None]]


async def assess(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    proposal: Proposal,
    *,
    purpose: str,
    recipient: str,
    read: ReadSnapshot,
) -> Result:
    """Check before selection and again immediately before use, in the consuming transaction.

    The reader must be local and protect the current evidence through use.
    A later transaction must call again with the original versions.
    """
    if purpose != "health_proposals" or recipient != "self":
        return "RESTRICTED"
    await require_interactive(db, ctx, idle)
    # Same owner lock as permission changes. A later grant never revives old work.
    await health_permission.require_grant(db, ctx, proposal.permission)
    snapshot = await read(db, ctx, proposal)
    await health_permission.require_grant(db, ctx, proposal.permission)
    await require_interactive(db, ctx, idle, lock=True)
    return evaluate(ctx, proposal, snapshot)


def evaluate(ctx: DanteContext, proposal: Proposal, snapshot: Snapshot | None) -> Result:
    """Apply the same decision table to a checked snapshot, alone or in a batch."""
    if snapshot is None:
        return "UNAVAILABLE"
    if snapshot.account != ctx.principal.account_ref or snapshot.person != ctx.self_person_ref:
        return "RESTRICTED"
    if snapshot.proposal != proposal:
        return "STALE"
    if snapshot.complete is not True:
        return "UNAVAILABLE"
    effects = {effect for row in snapshot.episodes if (effect := row.during(proposal)) is not None}
    if "incompatible" in effects:
        return "EXCLUDE"
    if "conflict" in effects:
        return "CONFLICT"
    if "unproven" in effects:
        return "UNKNOWN"
    return "NO_CONFLICT" if effects else "NO_APPLICABLE_RULE"
