"""Private-panel capability. The only Temporal operation is personal occupancy."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal, Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.attention import Route, panel_decision
from dante.modules.temporal.availability import (
    AvailabilityEvidence,
    Question,
    Status,
    Window,
    assess,
    assess_scheduled,
)

from . import authority
from .authority import Authority, Fence, WorkError
from .commands import Mandate
from .worker import Claim, Final, Observation, Worker, held


@dataclass(frozen=True, slots=True)
class Profile:
    """Independent switches. No authority is recovered from the application database."""

    cadence_minutes: int
    capacity: int
    controls: bool = False
    admit: bool = False
    check: bool = False
    publish: bool = False
    expose: bool = False
    source: Literal["AVAILABLE", "UNKNOWN", "REMOVED"] = "UNKNOWN"
    revoked: bool = False

    @property
    def ready(self) -> bool:
        return (
            all(
                x is True
                for x in (self.controls, self.admit, self.check, self.publish, self.expose)
            )
            and self.revoked is False
            and self.source == "AVAILABLE"
            and type(self.cadence_minutes) is int
            and 0 < self.cadence_minutes <= 1440
            and type(self.capacity) is int
            and 0 < self.capacity < 2**63
        )


class Policy(Authority, Protocol):
    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        """Local snapshot under the same owner fence. None target means new issuance."""
        ...


def question(start: datetime, end: datetime, seconds: int, zone: str) -> Question:
    if seconds % 60:
        raise WorkError("unsupported_duration")
    return Question(Window(start, end), seconds // 60, zone)


@dataclass(frozen=True, slots=True)
class Admission:
    ctx: DanteContext
    policy: Policy

    async def no_window(self, db: AsyncSession, fence: Fence, mandate: Mandate) -> bool:
        profile = self.policy.profile(fence, None)
        if (
            not profile.ready
            or profile.cadence_minutes * 60 != mandate.cadence
            or max(mandate.units, mandate.nodes, mandate.exams) > profile.capacity
        ):
            return False
        result = await assess(
            db,
            self.ctx,
            question(mandate.starts, mandate.ends, mandate.seconds, mandate.zone),
            until=min(fence.valid_until, mandate.deadline),
        )
        return (
            result.status == Status.NO_WINDOW
            and result.basis is not None
            and self.policy.profile(fence, None) == profile
        )


@dataclass(frozen=True, slots=True)
class _Grant:
    policy: Policy
    claim: Claim

    async def authorize(self, db: AsyncSession) -> tuple[UUID, UUID, Question, datetime]:
        _, w, _ = await held(db, self.policy, self.claim)
        f = self.claim.fence
        p = self.policy.profile(f, w.watch_ref)
        if p.revoked is not False or p.check is not True or p.source != "AVAILABLE":
            raise WorkError("unavailable")
        return (
            *f.owner.key,
            question(w.starts_at, w.ends_at, w.duration_seconds, w.zone),
            self.claim.until,
        )


def _sample(evidence: AvailabilityEvidence) -> Observation:
    if evidence.status == Status.WINDOW and evidence.first:
        return Observation("WINDOW", evidence.observed, evidence.first.start, evidence.first.end)
    return Observation(
        "NO_WINDOW" if evidence.status == Status.NO_WINDOW else "UNKNOWN", evidence.observed
    )


@dataclass(frozen=True, slots=True)
class Calendar:
    factory: async_sessionmaker[AsyncSession]
    policy: Policy

    async def observe(self, claim: Claim) -> Observation:
        async with self.factory.begin() as db:
            p = self.policy.profile(claim.fence, claim.watch)
            if p.revoked or not p.check or p.source != "AVAILABLE":
                return Observation("UNKNOWN", await authority.now(db))
            return _sample(await assess_scheduled(db, _Grant(self.policy, claim)))

    async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> Final:
        # A newly inserted blocker can invalidate a result even when none of the
        # originally observed placements changed. Recompute under the writer fence.
        p = self.policy.profile(claim.fence, claim.watch)
        evidence = None
        if p.revoked is False and p.check is True and p.source == "AVAILABLE":
            evidence = await assess_scheduled(db, _Grant(self.policy, claim))
        current = self.policy.profile(claim.fence, claim.watch)
        if current.revoked is True:
            return "REVOKED"
        if current.source == "REMOVED":
            return "SOURCE_REMOVED"
        if current != p or evidence is None:
            return Observation("UNKNOWN", await authority.now(db))
        if evidence.status == Status.WINDOW:
            decision = panel_decision(
                authorized=current.revoked is False,
                current=current == p,
                available=current.publish is True
                and current.expose is True
                and current.controls is True,
                now=await authority.now(db),
                limit=claim.until,
                one_shot=True,
            )
            if decision.route is not Route.PANEL:
                return Observation("UNKNOWN", evidence.observed)
        return _sample(evidence)


async def serve(
    factory: async_sessionmaker[AsyncSession],
    policy: Policy,
    fence: Fence,
    stop: asyncio.Event,
    *,
    lease: timedelta,
    poll: timedelta,
) -> None:
    """Explicit server lifecycle. Startup scans PostgreSQL even with no open browser."""
    if not timedelta() < poll < lease:
        raise WorkError("invalid_poll")
    runner = await Worker.start(factory, policy, fence)
    calendar = Calendar(factory, policy)
    while not stop.is_set():
        try:
            if await runner.run_once(lease, calendar) is not None:
                continue
        except WorkError as exc:
            if str(exc) not in {"lost_claim", "expired_claim", "unavailable"}:
                raise
        try:
            await asyncio.wait_for(stop.wait(), poll.total_seconds())
        except TimeoutError:
            continue
