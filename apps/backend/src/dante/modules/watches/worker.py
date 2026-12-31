"""Short claim and conclusion transactions. Computation runs between commits."""

import asyncio
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Literal, Protocol
from uuid import UUID, uuid7

from sqlalchemy import or_, select, true, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import aliased

from dante.modules.intelligence.application import mandate as auth
from dante.modules.intelligence.application.capacity import Admission, Demand, Schedule
from dante.platform.database.mappings.capacity import ExecutionSlotRow as Slot
from dante.platform.database.mappings.watches import (
    PrivateWatchRow as Watch,
)
from dante.platform.database.mappings.watches import (
    WatchCheckRow as Check,
)
from dante.platform.database.mappings.watches import WatchEpochRow as Epoch
from dante.platform.database.mappings.watches import (
    WatchPublicationRow as Publication,
)

from . import capacity
from .authority import Authority, Fence, Policy, WorkError, authorized, guard, lock_owner
from .queue import PublicationBus, Published, Signal, position, reserve, root
from .receipts import Proof, load_proofs
from .recovery import preflight


@dataclass(frozen=True, slots=True)
class Claim:
    fence: Fence
    watch: UUID
    revision: int
    check: UUID
    generation: int
    worker: UUID
    until: datetime
    permit: capacity.Permit | None = None

    def __post_init__(self) -> None:
        if self.until.utcoffset() is None or any(
            type(n) is not int or n <= 0 for n in (self.revision, self.generation)
        ):
            raise WorkError("bad_claim")
        object.__setattr__(self, "until", self.until.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class Observation:
    state: Literal["NO_WINDOW", "UNKNOWN", "WINDOW"]
    observed: datetime
    start: datetime | None = None
    end: datetime | None = None

    def __post_init__(self) -> None:
        if (
            self.state not in ("NO_WINDOW", "UNKNOWN", "WINDOW")
            or self.observed.utcoffset() is None
        ):
            raise WorkError("bad_observation")
        object.__setattr__(self, "observed", self.observed.astimezone(UTC))
        if self.state == "WINDOW":
            if (
                self.start is None
                or self.end is None
                or self.start.utcoffset() is None
                or self.end.utcoffset() is None
                or self.end.astimezone(UTC) <= self.start.astimezone(UTC)
            ):
                raise WorkError("bad_window")
            object.__setattr__(self, "start", self.start.astimezone(UTC))
            object.__setattr__(self, "end", self.end.astimezone(UTC))
        elif self.start is not None or self.end is not None:
            raise WorkError("unexpected_window")


type Final = Observation | Literal["REVOKED", "SOURCE_REMOVED", "EXPIRED"]


class Protection(Protocol):
    async def verify(
        self, db: AsyncSession, claim: Claim, observation: Observation
    ) -> bool | Final:
        """Revalidate mandate, channel and exact Temporal basis under local protection."""
        ...


def release(c: Check, state: str) -> None:
    c.state = state
    c.worker_ref = None
    c.lease_until = None


async def _cancel_group(
    db: AsyncSession, account: UUID, person: UUID, refs: tuple[UUID, ...]
) -> None:
    await db.execute(
        update(Check)
        .where(
            Check.account_ref == account,
            Check.self_person_ref == person,
            Check.watch_ref.in_(refs),
            Check.state.in_(("DUE", "HELD")),
        )
        .values(
            state="CANCELLED", worker_ref=None, lease_until=None, generation=Check.generation + 1
        )
    )


async def cancel_pending(db: AsyncSession, w: Watch) -> None:
    await _cancel_group(db, w.account_ref, w.self_person_ref, (w.watch_ref,))


async def _checkpoint(
    db: AsyncSession,
    authority: Authority,
    fence: Fence,
    epoch: Epoch,
    until: datetime | None = None,
) -> datetime:
    """Recheck against database time after the last potentially blocking write."""
    await db.flush()
    at = await authorized(db, authority, fence, epoch)
    if until is not None and at >= until:
        raise WorkError("expired_claim")
    return at


async def claim(
    factory: async_sessionmaker[AsyncSession],
    authority: Authority,
    f: Fence,
    worker: UUID,
    lease: timedelta,
) -> Claim | None:
    """Scan persisted due work after process loss. Never infer a job from a turn."""
    acquired = await _claim(factory, authority, f, worker, lease)
    return acquired[0] if acquired else None


async def _claim(
    factory: async_sessionmaker[AsyncSession],
    authority: Authority,
    f: Fence,
    worker: UUID,
    lease: timedelta,
) -> tuple[Claim, float] | None:
    """Pair the durable lease with a local cancellation deadline, never a grant."""
    if lease <= timedelta():
        raise WorkError("invalid_lease")
    async with factory.begin() as db:
        epoch = await guard(db, f)
        await lock_owner(db, f.owner)
        at = await authorized(db, authority, f, epoch)
        # Bound cleanup under the owner lock. An overdue cohort must not
        # hide a still useful observation until the next polling round.
        expired = (
            await db.scalars(
                select(Watch)
                .where(
                    Watch.account_ref == f.owner.account,
                    Watch.self_person_ref == f.owner.person,
                    Watch.epoch == f.epoch,
                    Watch.state == "ACTIVE",
                    Watch.deadline <= at,
                )
                .order_by(Watch.deadline, Watch.watch_ref)
                .limit(64)
                .with_for_update(skip_locked=True)
            )
        ).all()
        if expired:
            for retired in expired:
                retired.state = "EXPIRED"
            await _cancel_group(db, *f.owner.key, tuple(w.watch_ref for w in expired))
            at = await authorized(db, authority, f, epoch)
        earlier = aliased(Check)
        pending = (
            select(earlier.check_ref)
            .where(
                earlier.account_ref == Check.account_ref,
                earlier.self_person_ref == Check.self_person_ref,
                earlier.watch_ref == Check.watch_ref,
                earlier.revision == Check.revision,
                earlier.slot < Check.slot,
                earlier.state.in_(("DUE", "HELD")),
            )
            .correlate(Check)
            .exists()
        )
        # A retained execution cannot be reclaimed by lease expiry alone.
        # Exclude it before LIMIT, but keep it in the predecessor check above.
        # The pool lock still serializes the final admission against races.
        boundary = capacity.configured(authority)
        unoccupied = (
            ~select(Slot.attempt)
            .where(Slot.scope == boundary.scope, Slot.attempt == Check.check_ref)
            .correlate(Check)
            .exists()
            if boundary is not None
            else true()
        )
        pair = (
            await db.execute(
                select(Watch, Check)
                .join(
                    Check,
                    (Check.account_ref == Watch.account_ref)
                    & (Check.self_person_ref == Watch.self_person_ref)
                    & (Check.watch_ref == Watch.watch_ref)
                    & (Check.revision == Watch.revision),
                )
                .where(
                    Watch.account_ref == f.owner.account,
                    Watch.self_person_ref == f.owner.person,
                    Watch.epoch == f.epoch,
                    Watch.state == "ACTIVE",
                    Watch.deadline > at,
                    pending.is_(False),
                    unoccupied,
                    or_(
                        (Check.state == "DUE") & (Check.due_at <= at),
                        (Check.state == "HELD") & (Check.lease_until <= at),
                    ),
                )
                .order_by(Watch.deadline, Check.due_at, Check.check_ref)
                .limit(1)
                .with_for_update(skip_locked=True)
            )
        ).one_or_none()
        if pair is None:
            return None
        w, c = pair
        # Start before the database clock sample. Network and commit latency
        # consume the local budget instead of extending the observation.
        started = asyncio.get_running_loop().time()
        at = await authorized(db, authority, f, epoch)
        if at >= w.deadline:
            w.state = "EXPIRED"
            await cancel_pending(db, w)
            await _checkpoint(db, authority, f, epoch)
            return None
        until = min(w.deadline, epoch.ends_at, f.valid_until, at + lease)
        permit = None
        if capacity.configured(authority) != boundary:
            raise WorkError("unknown_capacity_policy")
        if boundary is not None:
            demand = Demand(
                c.check_ref,
                f.owner.account,
                Schedule(w.deadline, timedelta(), timedelta(), timedelta()),
                0,
                0,
                0,
            )
            grant = await capacity.reserve(db, boundary, demand, worker, until, skip_locked=True)
            if grant is Admission.TOO_LARGE:
                raise WorkError("incompatible_capacity")
            if isinstance(grant, Admission):
                return None
            permit = grant
        c.generation += 1
        c.worker_ref = worker
        c.lease_until = until
        c.state = "HELD"
        token = Claim(
            f, w.watch_ref, w.revision, c.check_ref, c.generation, worker, c.lease_until, permit
        )
        await _checkpoint(db, authority, f, epoch, until)
        return token, started + (token.until - at).total_seconds()


async def held(
    db: AsyncSession, authority: Authority, claim: Claim, *, closing: bool = False
) -> tuple[Epoch, Watch, Check]:
    f = claim.fence
    permit = claim.permit
    if capacity.configured(authority) != (permit.boundary if permit else None):
        raise WorkError("lost_claim")
    if permit is not None and (
        permit.worker != claim.worker
        or permit.attempt != claim.check
        or permit.owner != f.owner.account
        or permit.until != claim.until
    ):
        raise WorkError("lost_claim")
    epoch = await guard(db, f)
    await lock_owner(db, f.owner)
    w = await root(db, f.owner, claim.watch)
    c = await db.get(Check, (*f.owner.key, claim.watch, claim.check), with_for_update=True)
    if (
        not c
        or w.state != "ACTIVE"
        or w.epoch != f.epoch
        or w.revision != claim.revision
        or c.revision != claim.revision
        or (c.state, c.generation, c.worker_ref, c.lease_until)
        != ("HELD", claim.generation, claim.worker, claim.until)
    ):
        raise WorkError("lost_claim")
    at = await authorized(db, authority, f, epoch)
    if at >= min(claim.until, w.deadline) and not (closing and at >= w.deadline):
        raise WorkError("expired_claim")
    return epoch, w, c


async def renew(
    factory: async_sessionmaker[AsyncSession], authority: Authority, claim: Claim, lease: timedelta
) -> Claim:
    """Replace the current lease token only while valid. Do not revive an expired claim."""
    if lease <= timedelta():
        raise WorkError("invalid_lease")
    async with factory.begin() as db:
        epoch, w, c = await held(db, authority, claim)
        at = await authorized(db, authority, claim.fence, epoch)
        end = min(at + lease, w.deadline, epoch.ends_at, claim.fence.valid_until)
        if claim.permit is not None:
            raise WorkError("invalid_renewal")
        if at >= claim.until or end <= claim.until:
            raise WorkError("invalid_renewal")
        c.lease_until = end
        await _checkpoint(db, authority, claim.fence, epoch, claim.until)
        return replace(claim, until=end)


def _permit_card(authority: Authority, claim: Claim, mandate: Proof, at: datetime) -> None:
    """Check the issued destination and the live rights, even after a flush wait."""
    f = claim.fence
    w = mandate.watch
    clause = mandate.commands[0].clause_ref
    original = auth.Scope(
        *mandate.recipient.key,
        w.watch_ref,
        clause,
        mandate.revisions[-1].revision,
        claim.worker,
        auth.Level.DELEGATED,
    )
    current = auth.Scope(
        *f.owner.key, claim.watch, clause, claim.revision, claim.worker, auth.Level.DELEGATED
    )

    def publication(scope: auth.Scope, recipient: tuple[UUID, UUID]) -> auth.ChangeSet:
        return auth.ChangeSet(
            scope, (auth.Consequence(auth.Right.PUBLISH_WINDOW, scope.work, recipient),)
        )

    # A lease and a valid observation identify work, not permission to publish it.
    if not isinstance(authority, Policy):
        raise WorkError("stale_publication")
    profile = authority.profile(f, claim.watch)
    rights = set()
    if profile.check is True and profile.source == "AVAILABLE" and profile.revoked is False:
        rights.add(auth.Right.CHECK)
    if profile.publish is True and profile.expose is True and profile.controls is True:
        rights.add(auth.Right.PUBLISH_WINDOW)

    if (
        auth.decide(
            approved=publication(original, mandate.recipient.key),
            current=publication(current, (w.account_ref, w.self_person_ref)),
            rights=frozenset(rights),
            protected=mandate.card is None and w.epoch == f.epoch,
            at=at,
            deadlines=(w.deadline, claim.until, f.valid_until),
        )
        is not auth.Verdict.ALLOW
    ):
        raise WorkError("stale_publication")


async def finish(
    factory: async_sessionmaker[AsyncSession],
    authority: Authority,
    claim: Claim,
    observation: Observation,
    protection: Protection,
    *,
    bus: PublicationBus | None = None,
) -> str:
    """An old worker cannot advance even when it still has a valid computation."""
    f = claim.fence
    event: Published | None = None
    async with factory.begin() as db:
        epoch, w, c = await held(db, authority, claim, closing=True)
        proof: bool | Final = "EXPIRED"
        if await authorized(db, authority, f, epoch) < w.deadline:
            proof = await protection.verify(db, claim, observation)
        if claim.permit is not None and not await capacity.current(db, claim.permit):
            raise WorkError("lost_claim")
        at = await authorized(db, authority, f, epoch)
        if at >= w.deadline:
            w.state = "EXPIRED"
            await cancel_pending(db, w)
            await _checkpoint(db, authority, f, epoch)
            return w.state
        if at >= claim.until:
            raise WorkError("expired_claim")
        if proof in ("REVOKED", "SOURCE_REMOVED"):
            w.state = "REVOKED" if proof == "REVOKED" else "FAILED"
            w.failure = "SOURCE_REMOVED" if w.state == "FAILED" else None
            await cancel_pending(db, w)
            await _checkpoint(db, authority, f, epoch, claim.until)
            return w.state
        if isinstance(proof, Observation):
            # A fresh protected evaluation supersedes speculative computation.
            observation = proof
        elif proof is not True:
            raise WorkError("unverified_basis")
        if at >= min(claim.until, w.deadline) or not c.due_at <= observation.observed <= at:
            raise WorkError("expired_claim")
        # A late check proves only the actual instant. Preserve missed grid positions.
        last = (observation.observed - w.anchor_at) // timedelta(seconds=w.cadence_seconds)
        if last > c.slot:
            release(c, "GAP")
            c.missed_through = last - 1
            await db.execute(
                update(Check)
                .where(
                    Check.account_ref == w.account_ref,
                    Check.self_person_ref == w.self_person_ref,
                    Check.watch_ref == w.watch_ref,
                    Check.revision == w.revision,
                    Check.slot > c.slot,
                    Check.slot < last,
                    Check.state == "DUE",
                )
                .values(state="CANCELLED")
            )
            gap = await reserve(db, w, Signal(w.watch_ref, c.check_ref, w.revision, last, 1))
            if gap.check is None:
                w.state = "FAILED"
                w.failure = "CAPACITY"
                await cancel_pending(db, w)
                await _checkpoint(db, authority, f, epoch, claim.until)
                return w.state
            current = await db.get(
                Check, (*f.owner.key, w.watch_ref, gap.check), with_for_update=True
            )
            if not current or current.state != "DUE":
                raise WorkError("contested_check")
            c = current
        release(c, observation.state)
        c.observed_at = observation.observed
        if observation.state == "WINDOW":
            start, end = observation.start, observation.end
            if (
                start is None
                or end is None
                or not w.starts_at <= start < end <= w.ends_at
                or (end - start).total_seconds() < w.duration_seconds
            ):
                raise WorkError("outside_mandate")
            # Reconstruct the approved private destination even for an already
            # leased job. A failed read rolls back the observation and any gap.
            mandate = (await load_proofs(db, f.owner, {w.watch_ref: f.epoch}, at))[w.watch_ref]
            # Recovery of a skipped position can itself have waited on SQL.
            at = await authorized(db, authority, f, epoch)
            if at >= min(w.deadline, claim.until):
                raise WorkError("expired_claim")
            _permit_card(authority, claim, mandate, at)
            event = Published(w.watch_ref, uuid7())
            db.add(
                Publication(
                    account_ref=mandate.recipient.account,
                    self_person_ref=mandate.recipient.person,
                    watch_ref=w.watch_ref,
                    check_ref=c.check_ref,
                    card_ref=event.card,
                    window_start=start,
                    window_end=end,
                    decided_at=at,
                )
            )
            w.state = "PUBLISHED"
            await db.flush()
            await cancel_pending(db, w)
            _permit_card(authority, claim, mandate, await authorized(db, authority, f, epoch))
        else:
            following = c.slot + 1
            if position(w, following) < w.deadline:
                next_check = await reserve(
                    db, w, Signal(w.watch_ref, c.check_ref, w.revision, following, 1)
                )
                if next_check.check is None:
                    w.state = "FAILED"
                    w.failure = "CAPACITY"
                    await cancel_pending(db, w)
            await _checkpoint(db, authority, f, epoch, claim.until)
            # After the last grid instant only the deadline sweep may expire it.
        state = w.state
    # The card and receipt are already durable. Delivery can neither replay
    # the observation nor retract it, even if a listener lost visibility.
    if event is not None and bus is not None and isinstance(authority, Policy):
        try:
            await bus.emit(factory, authority, f, event)
        except WorkError, SQLAlchemyError:
            bus.decisions["WITHHELD"] += 1
    return state


class Verifier(Protection, Protocol):
    async def observe(self, claim: Claim) -> Observation:
        """Evaluate outside the queue transaction, without dispatch rights."""
        ...


@dataclass(frozen=True, slots=True)
class Worker:
    """One bounded iteration, explicitly started by an authorized composition."""

    factory: async_sessionmaker[AsyncSession]
    authority: Authority
    fence: Fence
    identity: UUID

    @classmethod
    async def start(
        cls,
        factory: async_sessionmaker[AsyncSession],
        authority: Authority,
        f: Fence,
    ) -> Worker:
        async with factory.begin() as db:
            await preflight(db, authority, f)
        # A local revocation may have arrived while committing the read.
        if authority.current(f.owner, f.epoch) != f:
            raise WorkError("unproven_history")
        return cls(factory, authority, f, uuid7())

    async def run_once(
        self, lease: timedelta, verifier: Verifier, *, bus: PublicationBus | None = None
    ) -> str | None:
        acquired = await _claim(self.factory, self.authority, self.fence, self.identity, lease)
        if acquired is None:
            return None
        held, deadline = acquired
        clock = asyncio.get_running_loop().time
        # Expiration removes progress rights, not physical occupancy. A
        # native observation that returned (even late) has actually stopped.
        # An interrupted observation without that evidence remains held.
        observed = False
        started = False
        try:
            if self.authority.current(self.fence.owner, self.fence.epoch) != self.fence:
                raise WorkError("unproven_history")
            if clock() >= deadline:
                raise WorkError("expired_claim")
            timer = asyncio.timeout_at(deadline)
            try:
                async with timer:
                    started = True
                    result = await verifier.observe(held)
                    observed = True
            except TimeoutError as error:
                if not timer.expired():
                    raise
                raise WorkError("expired_claim") from error
            if timer.expired() or clock() >= deadline:
                raise WorkError("expired_claim")
            return await finish(self.factory, self.authority, held, result, verifier, bus=bus)
        finally:
            if held.permit is not None and (observed or not started):
                async with self.factory.begin() as db:
                    await capacity.release(db, held.permit, confirmed=True)
