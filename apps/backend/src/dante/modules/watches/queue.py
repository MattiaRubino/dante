"""One local consumer for a private watch. The check itself is the durable due item."""

from collections import Counter
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from uuid import UUID, uuid7

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.intelligence.application.automation import (
    Budget,
    Cause,
    History,
    Node,
    Rules,
    assess,
)
from dante.platform.database.mappings.watches import (
    PrivateWatchRow as Watch,
)
from dante.platform.database.mappings.watches import (
    WatchCheckRow as Check,
)
from dante.platform.database.mappings.watches import (
    WatchConsumptionRow as Consumption,
)

from .authority import Authority, Fence, Owner, Policy, WorkError, authorized, guard, lock_owner
from .receipts import load_proofs


@dataclass(frozen=True, slots=True)
class Signal:
    watch: UUID
    cause: UUID
    revision: int
    slot: int
    units: int

    def __post_init__(self) -> None:
        if any(
            type(n) is not int or not 0 < n < 2**63 for n in (self.revision, self.slot, self.units)
        ):
            raise WorkError("invalid_position")


@dataclass(frozen=True, slots=True)
class Decision:
    result: str
    check: UUID | None


async def root(db: AsyncSession, owner: Owner, watch: UUID) -> Watch:
    row = await db.get(Watch, (*owner.key, watch), with_for_update=True, populate_existing=True)
    if row is None:
        raise WorkError("missing")
    return row


def position(watch: Watch, slot: int) -> datetime:
    try:
        return watch.anchor_at + timedelta(seconds=watch.cadence_seconds * slot)
    except OverflowError as exc:
        raise WorkError("invalid_position") from exc


@dataclass(frozen=True, slots=True)
class Ceiling:
    """Optional producer's current limits may only narrow its share of a root."""

    nodes: int
    units: int

    def __post_init__(self) -> None:
        if any(type(n) is not int or n < 0 for n in (self.nodes, self.units)):
            raise WorkError("invalid_ceiling")


async def reserve(db: AsyncSession, w: Watch, s: Signal, live: Ceiling | None = None) -> Decision:
    """Caller owns the root lock. Flush in FK order, never commit here."""
    if s.watch != w.watch_ref:
        raise WorkError("wrong_root")
    scope = (w.account_ref, w.self_person_ref, w.watch_ref)
    prior = await db.get(Consumption, (*scope, s.cause))
    if prior:
        if (prior.revision, prior.slot, prior.units) != (s.revision, s.slot, s.units):
            raise WorkError("cause_conflict")
        return Decision(prior.decision, prior.check_ref)
    due = position(w, s.slot)
    if w.state != "ACTIVE" or w.revision != s.revision or due >= w.deadline:
        raise WorkError("ineligible")
    if w.exams >= w.exam_limit:
        return Decision("SCAN_CLOSED", None)
    existing = await db.scalar(
        select(Check).where(
            Check.account_ref == w.account_ref,
            Check.self_person_ref == w.self_person_ref,
            Check.watch_ref == w.watch_ref,
            Check.revision == s.revision,
            Check.slot == s.slot,
        )
    )
    if existing is not None and existing.units != s.units:
        raise WorkError("consequence_conflict")
    nodes = min(w.node_limit, live.nodes) if live else w.node_limit
    units = min(w.unit_limit, live.units) if live else w.unit_limit
    w.exams += 1
    winner: UUID | None
    if existing:
        result, winner = "LINKED", existing.check_ref
    elif w.nodes >= nodes or s.units > units - w.units:
        result, winner = "LIMIT", None
    else:
        result, winner = "RESERVED", uuid7()
        w.nodes += 1
        w.units += s.units
        db.add(
            Check(
                account_ref=w.account_ref,
                self_person_ref=w.self_person_ref,
                watch_ref=s.watch,
                check_ref=winner,
                revision=s.revision,
                slot=s.slot,
                due_at=due,
                units=s.units,
                state="DUE",
                generation=0,
            )
        )
        await db.flush()
    db.add(
        Consumption(
            account_ref=w.account_ref,
            self_person_ref=w.self_person_ref,
            watch_ref=s.watch,
            cause_ref=s.cause,
            revision=s.revision,
            slot=s.slot,
            units=s.units,
            decision=result,
            check_ref=winner,
        )
    )
    await db.flush()
    return Decision(result, winner)


@asynccontextmanager
async def _admission(
    db: AsyncSession, authority: Authority, f: Fence, watch: UUID
) -> AsyncIterator[Watch]:
    epoch = await guard(db, f)
    await lock_owner(db, f.owner)
    w = await root(db, f.owner, watch)
    at = await authorized(db, authority, f, epoch)
    if w.epoch != f.epoch or at >= w.deadline:
        raise WorkError("stale_mandate")
    yield w
    if await authorized(db, authority, f, epoch) >= w.deadline:
        raise WorkError("stale_mandate")


async def consume(
    db: AsyncSession, authority: Authority, f: Fence, s: Signal, *, live: Ceiling
) -> Decision:
    """For an authorized local continuation only. Never accept model/transport identifiers."""
    async with _admission(db, authority, f, s.watch) as w:
        return await reserve(db, w, s, live)


@dataclass(frozen=True, slots=True)
class Cursor:
    """Owner position in one immutable, already authorized candidate sequence."""

    watch: UUID
    revision: int
    position: int = 0


@dataclass(frozen=True, slots=True)
class Page:
    decisions: tuple[Decision, ...]
    following: Cursor | None
    scan_closed: bool


async def consume_page(
    db: AsyncSession,
    authority: Authority,
    f: Fence,
    cursor: Cursor,
    candidate: Callable[[int], Signal | None],
    *,
    page_size: int,
    live: Ceiling,
) -> Page:
    """Bounded local enumeration under the same root lock as a single continuation.

    The owner supplies a pure indexed reader, without I/O, and advances the
    cursor only after commit. Replay is by durable cause, never by position.
    """
    if any(type(n) is not int or not 0 < n < 2**63 for n in (cursor.revision, page_size)) or (
        type(cursor.position) is not int or not 0 <= cursor.position < 2**63
    ):
        raise WorkError("invalid_position")
    async with _admission(db, authority, f, cursor.watch) as w:
        if w.revision != cursor.revision or w.state != "ACTIVE":
            raise WorkError("stale_mandate")
        decisions: list[Decision] = []
        index = cursor.position
        # Always bound duplicate deliveries as well. Do not fetch a lookahead
        # item to determine whether there would have been one more candidate.
        for _ in range(min(page_size, w.exam_limit)):
            if w.exams >= w.exam_limit:
                break
            if index >= 2**63 - 1:
                raise WorkError("invalid_position")
            signal = candidate(index)
            if signal is None:
                return Page(tuple(decisions), None, False)
            if signal.revision != cursor.revision:
                raise WorkError("stale_mandate")
            decisions.append(await reserve(db, w, signal, live))
            index += 1
        closed = w.exams >= w.exam_limit
        return Page(
            tuple(decisions),
            None if closed else Cursor(cursor.watch, cursor.revision, index),
            closed,
        )


# The native grid is a continuation, never an optional child rule.
# One producer and one private effect. Native observations are separately
# metered by the watch owner, not additional cross-rule activations.
_PUBLISHED = Budget(1, 0, 1, 1, 1, 0, 0, 0, 0)
PUBLICATION_RULES = Rules(
    1,
    frozenset({"watch"}),
    (),
    frozenset({(Cause.USER_COMMAND, "watch")}),
    frozenset(),
    _PUBLISHED,
)


@dataclass(frozen=True, slots=True)
class PublicationReview:
    reason: str
    recipient: str | None


@dataclass(frozen=True, slots=True)
class PublicationOrigin:
    event: UUID
    history: History
    checked_at: datetime

    def review(self, target: str) -> PublicationReview:
        """Installed profile v1 has no dispatch capability."""
        return review_publication(self, target, pinned=PUBLICATION_RULES, current=PUBLICATION_RULES)


def review_publication(
    origin: PublicationOrigin, target: str, *, pinned: Rules, current: Rules
) -> PublicationReview:
    """Pure review of a one-effect local recipient. No queue or mandate mutation."""
    reason = assess(
        pinned,
        current,
        origin.history,
        target,
        "published",
        Budget(1, 1, 1, 1, 1, 0, 0, 0, 0),
        origin.checked_at,
    )
    return PublicationReview(reason, pinned.canonical(target) if reason == "ELIGIBLE" else None)


async def publication_origin(
    db: AsyncSession,
    policy: Policy,
    f: Fence,
    watch: UUID,
    card: UUID,
) -> PublicationOrigin:
    """Resolve the actual producer inside a guarded transaction, ignoring transport identity."""
    epoch = await guard(db, f)
    await lock_owner(db, f.owner)
    at = await authorized(db, policy, f, epoch)
    proof = (await load_proofs(db, f.owner, {watch: f.epoch}, at))[watch]
    at = await authorized(db, policy, f, epoch)
    if not proof.card or proof.card.card_ref != card or not policy.profile(f, watch).can_show_card:
        raise WorkError("unproven_publication")
    root_ref = proof.commands[0].envelope_ref
    history = History(
        root_ref,
        Cause.USER_COMMAND,
        (Node(root_ref, watch, None, "watch", "command"),),
        _PUBLISHED,
        min(proof.watch.deadline, epoch.ends_at, f.valid_until),
        proven=True,
        authorized=True,
    )
    return PublicationOrigin(card, history, at)


@dataclass(frozen=True, slots=True)
class Published:
    """Only immutable references cross the local event boundary."""

    watch: UUID
    card: UUID


@dataclass(frozen=True, slots=True)
class PublicationBus:
    """Local post-commit routing. No installed downstream actions in this profile.

    Subscription names come from the host, never from a published card. No
    references enter the counters. Re-delivery always reloads the producer.
    """

    targets: frozenset[str]
    decisions: Counter[str] = field(default_factory=Counter, init=False, compare=False, repr=False)

    async def emit(
        self,
        factory: async_sessionmaker[AsyncSession],
        policy: Policy,
        fence: Fence,
        event: Published,
    ) -> tuple[PublicationReview, ...]:
        if not self.targets:
            return ()
        async with factory.begin() as db:
            origin = await publication_origin(db, policy, fence, event.watch, event.card)
            results = tuple(origin.review(target) for target in sorted(self.targets))
            if any(r.recipient is not None for r in results):
                # A new edge requires its own admission, authority and durable consumer.
                raise WorkError("unqualified_consumer")
        self.decisions.update(r.reason for r in results)
        return results
