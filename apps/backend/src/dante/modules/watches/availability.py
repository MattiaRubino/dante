"""Private-panel capability. The only Temporal operation is personal occupancy."""

import asyncio
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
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
from .authority import Fence, WorkError
from .authority import Policy as Policy
from .authority import Profile as Profile
from .commands import Mandate
from .worker import Claim, Final, Observation, ReadNotStartedError, Worker, held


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
        request = question(mandate.starts, mandate.ends, mandate.seconds, mandate.zone)
        until = min(fence.valid_until, mandate.deadline)
        result = await assess(db, self.ctx, request, until=until)
        return (
            result.status == Status.NO_WINDOW
            and result.supports(self.ctx, request, until=until)
            and self.policy.profile(fence, None) == profile
        )


class _UncoveredError(WorkError):
    """The live envelope no longer covers the confirmed grid."""


@dataclass(frozen=True, slots=True)
class _Grant:
    policy: Policy
    claim: Claim
    closing: bool

    async def authorize(self, db: AsyncSession) -> tuple[UUID, UUID, Question, datetime]:
        epoch, w, check = await held(db, self.policy, self.claim)
        f = self.claim.fence
        p = self.policy.profile(f, w.watch_ref)
        if not p.covers(w, check.due_at):
            raise _UncoveredError("unavailable")
        until = self.claim.cutoff
        timing = self.claim.timing
        if timing.required:
            at = await authority.authorized(db, self.policy, f, epoch)
            if not self.closing:
                if until - at <= timing.work + timing.closing:
                    raise ReadNotStartedError("expired_claim")
                until -= timing.closing
            elif until - at <= timing.closing:
                raise WorkError("expired_claim")
        return (
            *f.owner.key,
            question(w.starts_at, w.ends_at, w.duration_seconds, w.zone),
            until,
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

    async def _read(
        self, db: AsyncSession, claim: Claim, profile: Profile, *, closing: bool = False
    ) -> AvailabilityEvidence | None:
        if not profile.can_fulfill:
            return None
        try:
            return await assess_scheduled(db, _Grant(self.policy, claim, closing))
        except _UncoveredError:
            return None

    async def observe(self, claim: Claim) -> Observation:
        async with self.factory.begin() as db:
            p = self.policy.profile(claim.fence, claim.watch)
            evidence = await self._read(db, claim, p)
            if evidence is None:
                return Observation("UNKNOWN", await authority.now(db))
            return _sample(evidence)

    async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> Final:
        # A newly inserted blocker can invalidate a result even when none of the
        # originally observed placements changed. Recompute under the writer fence.
        p = self.policy.profile(claim.fence, claim.watch)
        evidence = await self._read(db, claim, p, closing=True)
        current = self.policy.profile(claim.fence, claim.watch)
        if current.revoked is True:
            return "REVOKED"
        if current.source == "REMOVED":
            return "SOURCE_REMOVED"
        # Admission of future work is independent of this confirmed mandate.
        unchanged = replace(current, admit=p.admit) == p
        if not unchanged or evidence is None:
            return Observation("UNKNOWN", await authority.now(db))
        if evidence.status == Status.WINDOW:
            decision = panel_decision(
                authorized=current.revoked is False,
                current=unchanged,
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
            if await runner.run_once(lease, calendar, stopping=stop) is not None:
                continue
        except WorkError as exc:
            if str(exc) not in {"lost_claim", "expired_claim", "unavailable"}:
                raise
        try:
            await asyncio.wait_for(stop.wait(), poll.total_seconds())
        except TimeoutError:
            continue
