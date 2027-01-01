"""Short claim and conclusion transactions. Computation runs between commits."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Literal, Protocol
from uuid import UUID, uuid7

from sqlalchemy import false, func, or_, select, true, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import aliased

from dante.modules.intelligence.application import mandate as auth
from dante.modules.intelligence.application.capacity import Admission, Demand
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
from dante.platform.observability.phases import Axis
from dante.platform.observability.phases import observe as phase_signal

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

    @property
    def timing(self) -> capacity.Timing:
        return self.permit.boundary.timing if self.permit else capacity.Timing()

    @property
    def cutoff(self) -> datetime:
        return self.until - self.timing.margin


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


@asynccontextmanager
async def _within(deadline: float | None) -> AsyncIterator[None]:
    """Bound checkout, lock waits and commits. Never translate a nested timeout."""
    timer = asyncio.timeout_at(deadline)
    try:
        async with timer:
            yield
    except TimeoutError as error:
        if not timer.expired():
            raise
        raise WorkError("expired_claim") from error


async def _claim(
    factory: async_sessionmaker[AsyncSession],
    authority: Authority,
    f: Fence,
    worker: UUID,
    lease: timedelta,
    stopping: asyncio.Event | None = None,
) -> tuple[Claim, float] | None:
    """Pair the durable lease with a local cancellation deadline, never a grant."""
    if lease <= timedelta():
        raise WorkError("invalid_lease")
    boundary = capacity.configured(authority)
    timing = boundary.timing if boundary else capacity.Timing()
    if lease <= timing.required or (stopping and stopping.is_set()):
        return None
    clock = asyncio.get_running_loop().time
    end = clock() + lease.total_seconds()
    async with _within(end - timing.required.total_seconds()), factory.begin() as db:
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
        limit = min(f.valid_until, epoch.ends_at)
        if boundary is not None:
            limit = boundary.available_until(at, limit)
        if limit - at <= timing.required:
            return None
        unoccupied = (
            ~select(Slot.attempt)
            .where(Slot.scope == boundary.scope, Slot.attempt == Check.check_ref)
            .correlate(Check)
            .exists()
            if boundary is not None
            else true()
        )
        # A late predecessor from another mandate must not hide a
        # currently reserved position for this same account.
        priority = []
        if timing.required:
            phase = func.date_bin(Watch.cadence_seconds * timedelta(seconds=1), at, Watch.anchor_at)
            priority.append(
                (Watch.execution_scope.is_not(None) & (phase > at - timing.required)).desc()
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
                    Watch.deadline > at + timing.required,
                    or_(
                        Watch.execution_scope.is_(None),
                        (Watch.execution_scope == boundary.scope)
                        & (Watch.execution_revision == boundary.revision)
                        & (Watch.reserved_us == boundary.reserved_us)
                        if boundary
                        else false(),
                    ),
                    pending.is_(False),
                    unoccupied,
                    or_(
                        (Check.state == "DUE") & (Check.due_at <= at),
                        (Check.state == "HELD") & (Check.lease_until <= at),
                    ),
                )
                .order_by(*priority, Watch.deadline, Check.due_at, Check.check_ref)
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
        until = min(w.deadline, limit)
        left = end - started
        if left <= timing.required.total_seconds() or (stopping and stopping.is_set()):
            return None
        # The durable lease starts at the authoritative sample. Local waits
        # shorten the execution budget without changing recovery identity.
        if until - at <= timing.required:
            return None
        if until - at > lease:
            until = at + lease
        schedule = timing.schedule(until)
        permit = None
        if capacity.configured(authority) != boundary:
            raise WorkError("unknown_capacity_policy")
        if boundary is not None:
            demand = Demand(
                c.check_ref,
                f.owner.account,
                schedule,
                0,
                0,
                0,
            )
            grant = await capacity.reserve(
                db,
                boundary,
                demand,
                worker,
                until,
                skip_locked=True,
                watch=(f.owner.person, w.watch_ref),
                cadence=timedelta(seconds=w.cadence_seconds),
            )
            if grant is Admission.TOO_LARGE:
                raise WorkError("incompatible_capacity")
            if isinstance(grant, Admission):
                # A busy turn can now persist a ticket. Never commit it after
                # losing this owner's authority, profile or useful start.
                if grant is Admission.BUSY:
                    phase_signal(Axis.CAPACITY, "saturated")
                    checked = await authorized(db, authority, f, epoch)
                    if checked < at or not schedule.useful(checked):
                        raise WorkError("expired_claim")
                    if capacity.configured(authority) != boundary:
                        raise WorkError("unknown_capacity_policy")
                    if stopping and stopping.is_set():
                        raise WorkError("unavailable")
                return None
            permit = grant
        c.generation += 1
        if c.generation > 1:
            phase_signal(Axis.AUTHORITY, "reclaimed")
        c.worker_ref = worker
        c.lease_until = until
        c.state = "HELD"
        token = Claim(
            f, w.watch_ref, w.revision, c.check_ref, c.generation, worker, c.lease_until, permit
        )
        checked = await _checkpoint(db, authority, f, epoch, until)
        if stopping and stopping.is_set():
            raise WorkError("unavailable")
        if checked < at or not schedule.useful(checked):
            raise WorkError("expired_claim")
        if capacity.configured(authority) != boundary:
            raise WorkError("unknown_capacity_policy")
        return token, min(end, started + (until - at).total_seconds())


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
        or not capacity.matches(w, capacity.configured(authority))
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


def _permit_card(
    authority: Authority, claim: Claim, mandate: Proof, due: datetime, at: datetime
) -> None:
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
    if not isinstance(authority, Policy) or capacity.configured(authority) != (
        claim.permit.boundary if claim.permit else None
    ):
        raise WorkError("stale_publication")
    profile = authority.profile(f, claim.watch)
    if not profile.covers(w, due):
        raise WorkError("stale_publication")
    rights = frozenset({auth.Right.CHECK, auth.Right.PUBLISH_WINDOW})

    if (
        auth.decide(
            approved=publication(original, mandate.recipient.key),
            current=publication(current, (w.account_ref, w.self_person_ref)),
            rights=rights,
            protected=mandate.card is None and w.epoch == f.epoch,
            at=at,
            deadlines=(
                w.deadline,
                claim.cutoff,
                f.valid_until,
            ),
        )
        is not auth.Verdict.ALLOW
    ):
        raise WorkError("stale_publication")


@asynccontextmanager
async def _committed_check() -> AsyncIterator[list[str]]:
    """Publish only after a successful transaction, including early exits."""
    facts: list[str] = []
    yield facts
    phase_signal(Axis.PROMISE, "check")
    for fact in facts:
        if fact in {"gap", "observed", "source_removed", "capacity"}:
            phase_signal(Axis.OCCASION, fact)
        else:
            if fact == "published":
                phase_signal(Axis.PROMISE, "publication")
            phase_signal(Axis.CONTACT, fact)


async def finish(
    factory: async_sessionmaker[AsyncSession],
    authority: Authority,
    claim: Claim,
    observation: Observation,
    protection: Protection,
    *,
    bus: PublicationBus | None = None,
    local_end: float | None = None,
) -> str:
    """An old worker cannot advance even when it still has a valid computation."""
    f = claim.fence
    event: Published | None = None
    timing = claim.timing
    cutoff = claim.cutoff
    deadline = None if local_end is None else local_end - timing.margin.total_seconds()
    async with _committed_check() as facts, _within(deadline), factory.begin() as db:
        epoch, w, c = await held(db, authority, claim, closing=True)
        proof: bool | Final = "EXPIRED"
        before = await authorized(db, authority, f, epoch)
        if before < w.deadline:
            if cutoff - before <= timing.closing or (
                deadline is not None
                and asyncio.get_running_loop().time() + timing.closing.total_seconds() >= deadline
            ):
                raise WorkError("expired_claim")
            proof = await protection.verify(db, claim, observation)
        if capacity.configured(authority) != (claim.permit.boundary if claim.permit else None):
            raise WorkError("lost_claim")
        if claim.permit is not None and not await capacity.current(db, claim.permit):
            raise WorkError("lost_claim")
        at = await authorized(db, authority, f, epoch)
        if at >= w.deadline:
            w.state = "EXPIRED"
            facts.append("expired")
            await cancel_pending(db, w)
            await _checkpoint(db, authority, f, epoch)
            return w.state
        if at >= cutoff:
            raise WorkError("expired_claim")
        if proof in ("REVOKED", "SOURCE_REMOVED"):
            w.state = "REVOKED" if proof == "REVOKED" else "FAILED"
            w.failure = "SOURCE_REMOVED" if w.state == "FAILED" else None
            facts.append(proof.lower())
            await cancel_pending(db, w)
            await _checkpoint(db, authority, f, epoch, cutoff)
            return w.state
        if isinstance(proof, Observation):
            # A fresh protected evaluation supersedes speculative computation.
            observation = proof
        elif proof is not True:
            raise WorkError("unverified_basis")
        if at >= min(cutoff, w.deadline) or not c.due_at <= observation.observed <= at:
            raise WorkError("expired_claim")
        # A late check proves only the actual instant. Preserve missed grid positions.
        last = (observation.observed - w.anchor_at) // timedelta(seconds=w.cadence_seconds)
        if last > c.slot:
            facts.append("gap")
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
                facts.extend(("capacity", "failed"))
                w.state = "FAILED"
                w.failure = "CAPACITY"
                await cancel_pending(db, w)
                await _checkpoint(db, authority, f, epoch, cutoff)
                return w.state
            current = await db.get(
                Check, (*f.owner.key, w.watch_ref, gap.check), with_for_update=True
            )
            if not current or current.state != "DUE":
                raise WorkError("contested_check")
            c = current
        facts.extend(("observed", observation.state.lower()))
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
            if at >= min(w.deadline, cutoff):
                raise WorkError("expired_claim")
            _permit_card(authority, claim, mandate, c.due_at, at)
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
            _permit_card(
                authority,
                claim,
                mandate,
                c.due_at,
                await _checkpoint(db, authority, f, epoch),
            )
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
            await _checkpoint(db, authority, f, epoch, cutoff)
            # After the last grid instant only the deadline sweep may expire it.
        if deadline is not None and asyncio.get_running_loop().time() >= deadline:
            raise WorkError("expired_claim")
        state = w.state
        if event is not None:
            facts.append("published")
        elif state == "FAILED":
            facts.extend(("capacity", "failed"))
    # The card and receipt are already durable. Delivery can neither replay
    # the observation nor retract it, even if a listener lost visibility.
    if event is not None and bus is not None and isinstance(authority, Policy):
        try:
            await bus.emit(factory, authority, f, event)
        except WorkError, SQLAlchemyError:
            bus.decisions["WITHHELD"] += 1
    return state


class ReadNotStartedError(WorkError):
    """The native verifier proves it refused the read before execution."""


class Verifier(Protection, Protocol):
    async def observe(self, claim: Claim) -> Observation:
        """Evaluate outside the queue transaction, without dispatch rights."""
        ...


async def _check_start(
    db: AsyncSession, authority: Authority, token: Claim, timing: capacity.Timing
) -> None:
    epoch, _, _ = await held(db, authority, token)
    if token.permit is None or not await capacity.current(db, token.permit):
        raise WorkError("lost_claim")
    sample = await authorized(db, authority, token.fence, epoch)
    if not timing.schedule(token.until).useful(sample):
        raise WorkError("expired_claim")


@dataclass(frozen=True, slots=True)
class Worker:
    """One bounded iteration, explicitly started by an authorized composition."""

    factory: async_sessionmaker[AsyncSession]
    authority: Authority
    fence: Fence
    identity: UUID
    boundary: capacity.Boundary | None

    @classmethod
    async def start(
        cls,
        factory: async_sessionmaker[AsyncSession],
        authority: Authority,
        f: Fence,
    ) -> Worker:
        boundary = capacity.configured(authority)
        async with factory.begin() as db:
            await preflight(db, authority, f)
        # A local revocation may have arrived while committing the read.
        if authority.current(f.owner, f.epoch) != f:
            raise WorkError("unproven_history")
        if boundary != capacity.configured(authority):
            raise WorkError("unknown_capacity_policy")
        return cls(factory, authority, f, uuid7(), boundary)

    @classmethod
    async def resume_assignment(
        cls,
        factory: async_sessionmaker[AsyncSession],
        authority: Authority,
        previous: Fence,
    ) -> Worker:
        """Recover a lost handoff response without allocating a generation or a claim."""
        current = authority.current(previous.owner, previous.epoch)
        if (
            current is None
            or current.generation <= previous.generation
            or (current.owner, current.epoch, current.history, current.version)
            != (previous.owner, previous.epoch, previous.history, previous.version)
        ):
            raise WorkError("unproven_history")
        # start independently checks the primary, live grant and outstanding debt,
        # then rechecks the grant after commit. Never infer authority from a row.
        return await cls.start(factory, authority, current)

    async def run_once(
        self,
        lease: timedelta,
        verifier: Verifier,
        *,
        bus: PublicationBus | None = None,
        stopping: asyncio.Event | None = None,
    ) -> str | None:
        if self.boundary != capacity.configured(self.authority):
            raise WorkError("unknown_capacity_policy")
        acquired = await _claim(
            self.factory, self.authority, self.fence, self.identity, lease, stopping
        )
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
            boundary = held.permit.boundary if held.permit else None
            if boundary != self.boundary or capacity.configured(self.authority) != boundary:
                raise WorkError("unknown_capacity_policy")
            timing = held.timing
            latest = deadline - timing.required.total_seconds()
            if held.permit and timing.required:
                # A lease can still be valid when the useful start is lost.
                async with _within(latest), self.factory.begin() as db:
                    await _check_start(db, self.authority, held, timing)
            if stopping and stopping.is_set():
                raise WorkError("unavailable")
            if clock() >= latest:
                raise WorkError("expired_claim")
            stop_read = deadline - (timing.closing + timing.margin).total_seconds()
            async with _within(stop_read):
                started = True
                try:
                    result = await verifier.observe(held)
                except ReadNotStartedError:
                    started = False
                    raise
                observed = True
            if clock() >= stop_read:
                raise WorkError("expired_claim")
            return await finish(
                self.factory, self.authority, held, result, verifier, bus=bus, local_end=deadline
            )
        finally:
            if held.permit is not None and (observed or not started):
                # Cleanup is an independent control operation. A timeout does
                # not establish release and must never authorize a replacement.
                async with _within(clock() + lease.total_seconds()), self.factory.begin() as db:
                    await capacity.release(db, held.permit, confirmed=True)
