"""Private owner inventory. Commands commit independently of the original conversation."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from uuid import UUID, uuid5

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
from dante.modules.chat.availability import Historical, Terms
from dante.modules.chat.contracts import ChatOutcomeQuery, ReadPart
from dante.modules.temporal.availability import Status, Window, assess
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.mappings.watches import (
    PrivateWatchRow as Watch,
)
from dante.platform.database.mappings.watches import (
    WatchCheckRow as Check,
)
from dante.platform.database.mappings.watches import (
    WatchCommandRow as Command,
)
from dante.platform.database.mappings.watches import (
    WatchEpochRow as Epoch,
)
from dante.platform.database.mappings.watches import (
    WatchPublicationRow as Publication,
)
from dante.platform.database.mappings.watches import (
    WatchRevisionRow as Revision,
)

from . import authority
from .authority import Fence, Owner, WorkError, authorized, guard, lock_owner
from .availability import Admission, Policy, question
from .commands import Control, Mandate, Origin, Receipt, apply, issue
from .receipts import lookup


@dataclass(frozen=True, slots=True)
class Offer:
    id: UUID
    request: UUID
    clause: UUID
    terms: Terms


@dataclass(frozen=True, slots=True)
class Card:
    ref: UUID
    window: Window
    observed: datetime
    decided: datetime
    opened: datetime | None


@dataclass(frozen=True, slots=True)
class Item:
    ref: UUID
    state: str
    revision: int
    deadline: datetime
    span: Window
    zone: str
    seconds: int
    cadence: int
    last_valid: datetime
    following: datetime | None
    missed: int
    unknown: int
    impaired: bool
    failure: str | None
    card: Card | None


@dataclass(frozen=True, slots=True)
class CheckResult:
    status: Status
    observed: datetime
    first: Window | None


@dataclass(frozen=True, slots=True)
class Panel:
    factory: async_sessionmaker[AsyncSession]
    policy: Policy
    ctx: DanteContext
    idle: int

    @property
    def owner(self) -> Owner:
        return Owner(self.ctx.principal.account_ref, self.ctx.self_person_ref)

    async def _scope(
        self, db: AsyncSession, epoch: int | None = None, *, stop: bool = False
    ) -> tuple[Fence, datetime, datetime]:
        await require_interactive(db, self.ctx, self.idle, stop=stop)
        if epoch is None:
            epoch = await db.scalar(
                select(Epoch.epoch).where(
                    Epoch.account_ref == self.owner.account,
                    Epoch.self_person_ref == self.owner.person,
                    Epoch.state == "OPEN",
                )
            )
        f = self.policy.current(self.owner, epoch) if epoch is not None else None
        if not f or f.owner != self.owner or f.epoch != epoch:
            raise WorkError("missing")
        root = await guard(db, f, control=True)
        await lock_owner(db, self.owner)
        live = await require_interactive(db, self.ctx, self.idle, lock=True, stop=stop)
        now = await authorized(db, self.policy, f, root, control=True)
        return f, now, min(f.valid_until, root.ends_at, live.valid_until)

    async def opened(self, ref: UUID, card: UUID) -> datetime:
        """The verified card is immutable. Record only its first opening."""
        async with self.factory.begin() as db:
            item, initial = await self._item(db, ref)
            if not item.card or item.card.ref != card:
                raise WorkError("missing")
            w, fence, now, _ = await self._watch(db, ref)
            if fence != initial or not self.policy.profile(fence, ref).can_show_card:
                raise WorkError("missing")
            if now < item.card.decided:
                raise WorkError("unavailable")
            if w.opened_at is None:
                w.opened_at = now
            return w.opened_at

    def _visible(self, fence: Fence, ref: UUID, at: datetime) -> bool:
        if at >= fence.valid_until or self.policy.current(self.owner, fence.epoch) != fence:
            raise WorkError("unproven_history")
        return self.policy.profile(fence, ref).can_show_card

    async def unread(self) -> int:
        async with self.factory.begin() as db:
            await require_interactive(db, self.ctx, self.idle)
            pairs = (
                await db.execute(
                    select(Watch.watch_ref, Watch.epoch)
                    .join(
                        Publication,
                        (Publication.watch_ref == Watch.watch_ref)
                        & (Publication.account_ref == Watch.account_ref)
                        & (Publication.self_person_ref == Watch.self_person_ref),
                    )
                    .where(
                        Watch.account_ref == self.owner.account,
                        Watch.self_person_ref == self.owner.person,
                        Watch.state == "PUBLISHED",
                        Watch.opened_at.is_(None),
                    )
                )
            ).all()
            fences: dict[int, Fence] = {}
            for _, epoch in pairs:
                if epoch not in fences:
                    f, _, _ = await self._scope(db, epoch)
                    fences[epoch] = f
            await require_interactive(db, self.ctx, self.idle, lock=True)
            # Resolve visibility only after the final wait for the session lock.
            at = await authority.now(db)
            return sum(self._visible(fences[epoch], ref, at) for ref, epoch in pairs)

    async def cadence(self) -> int | None:
        """Advertise a profile only when the server can also accept and run it."""
        async with self.factory.begin() as db:
            try:
                f, at, _ = await self._scope(db)
                epoch = await guard(db, f)
                profile = self.policy.profile(f, None)
                if (
                    profile.ready
                    and profile.cadence_minutes == 15
                    and at + timedelta(minutes=profile.cadence_minutes)
                    < min(f.valid_until, epoch.ends_at)
                ):
                    return profile.cadence_minutes
            except WorkError:
                return None
        return None

    async def offers(self, before: UUID | None = None) -> tuple[list[Offer], UUID | None]:
        """Only live, unconfirmed conversation heads may propose a mandate."""
        async with self.factory.begin() as db:
            try:
                f, now, _ = await self._scope(db)
                epoch = await guard(db, f)
            except WorkError:
                return [], None
            profile = self.policy.profile(f, None)
            if not profile.ready:
                return [], None
            prior = (
                select(Command.envelope_ref)
                .where(
                    Command.account_ref == self.owner.account,
                    Command.self_person_ref == self.owner.person,
                    Command.turn_ref == Turn.turn_ref,
                    Command.kind == "CREATE",
                )
                .exists()
            )
            query = (
                select(
                    Conversation.client_ref,
                    Turn.turn_ref,
                    Turn.request_ref,
                    Turn.availability_receipt,
                )
                .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
                .where(
                    Conversation.account_ref == self.owner.account,
                    Conversation.head_ref == Turn.turn_ref,
                    Conversation.deleted.is_(False),
                    Conversation.archived.is_(False),
                    Turn.status == "completed",
                    Turn.availability_receipt.is_not(None),
                    prior.is_(False),
                )
            )
            if before is not None:
                query = query.where(Turn.turn_ref < before)
            rows = (await db.execute(query.order_by(Turn.turn_ref.desc()).limit(21))).all()
            result = []
            for chat, _, request, raw in rows[:20]:
                if not raw:
                    continue
                record = Historical.load(raw)
                terms, part = record.offer, record.conditional
                if (
                    terms
                    and part
                    and terms.cadence == profile.cadence_minutes
                    and terms.span.zone == self.ctx.effective_zone_id
                    and now + timedelta(minutes=terms.cadence) < terms.deadline <= epoch.ends_at
                    and (terms.deadline - now - timedelta.resolution)
                    // timedelta(minutes=terms.cadence)
                    <= profile.capacity
                ):
                    result.append(Offer(chat, request, part.clause, terms))
            await authorized(db, self.policy, f, epoch)
            return result, rows[19][1] if len(rows) > 20 else None

    async def confirm(self, q: ChatOutcomeQuery, clause: UUID) -> Receipt:
        """Explicit confirmation of a server-issued offer. Never parse a replay."""
        async with self.factory.begin() as db:
            f, at, until = await self._scope(db)
            row = (
                await db.execute(
                    select(Turn, Conversation.head_ref, Conversation.archived)
                    .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
                    .where(
                        Conversation.account_ref == self.owner.account,
                        Conversation.client_ref == q.id,
                        Conversation.deleted.is_(False),
                        Turn.request_ref == q.request,
                        Turn.status == "completed",
                    )
                    .with_for_update(read=True, of=(Conversation, Turn))
                )
            ).one_or_none()
            if row is None or not row[0].availability_receipt:
                raise WorkError("missing")
            turn, head, archived = row
            history = Historical.load(turn.availability_receipt)
            terms = history.offer
            if (
                not terms
                or not history.conditional
                or history.conditional.clause != clause
                or history.conditional.admission != "UNRESOLVED"
                or not isinstance(history.reading, ReadPart)
                or history.reading.result != "NO_WINDOW"
            ):
                raise WorkError("missing")
            old = await db.scalar(
                select(Command.envelope_ref).where(
                    Command.account_ref == f.owner.account,
                    Command.self_person_ref == f.owner.person,
                    Command.turn_ref == turn.turn_ref,
                    Command.kind == "CREATE",
                    Command.clause_ref == clause,
                )
            )
            if old:
                status = await lookup(db, self.policy, f.owner, old)
                return Receipt(status.watch, "ACCEPTED", 1, status.state)
            profile = self.policy.profile(f, None)
            if (
                archived
                or head != turn.turn_ref
                or not profile.ready
                or terms.cadence != profile.cadence_minutes
                or terms.span.zone != self.ctx.effective_zone_id
                or at + timedelta(minutes=terms.cadence) >= terms.deadline
            ):
                raise WorkError("unavailable")
            limit = profile.capacity
            mandate = Mandate(
                terms.span.start,
                terms.span.end,
                terms.minutes * 60,
                terms.span.zone,
                terms.deadline,
                terms.cadence * 60,
                limit,
                limit,
                limit,
            )
            origin = Origin(turn.turn_ref, q.request, clause)
            key = await issue(
                db, self.ctx, self.idle, self.policy, f, origin, mandate, min(until, terms.deadline)
            )
            return await apply(
                db,
                self.ctx,
                self.idle,
                self.policy,
                f,
                key,
                mandate,
                protected=Admission(self.ctx, self.policy),
            )

    async def _watch(
        self, db: AsyncSession, ref: UUID, *, stop: bool = False
    ) -> tuple[Watch, Fence, datetime, datetime]:
        await require_interactive(db, self.ctx, self.idle, stop=stop)
        key = (*self.owner.key, ref)
        w = await db.get(Watch, key)
        if w is None:
            raise WorkError("missing")
        f, now, until = await self._scope(db, w.epoch, stop=stop)
        await lookup(db, self.policy, self.owner, w.envelope_ref)
        return w, f, now, until

    async def control(self, request: UUID, action: Control) -> Receipt:
        async with self.factory.begin() as db:
            stop = action.deadline is None
            w, f, _, until = await self._watch(db, action.watch, stop=stop)
            if not stop and not self.policy.profile(f, action.watch).ready:
                raise WorkError("unavailable")
            cmd = await db.get(Command, (*f.owner.key, w.envelope_ref))
            if not cmd:
                raise WorkError("missing")
            # Bind a repeat to one intent even if the caller changes the target.
            origin = Origin(cmd.turn_ref, request, uuid5(f.owner.account, "panel:" + str(request)))
            key = await issue(db, self.ctx, self.idle, self.policy, f, origin, action, until)
            return await apply(db, self.ctx, self.idle, self.policy, f, key, action)

    async def refresh(self, ref: UUID) -> CheckResult:
        async with self.factory.begin() as db:
            w, f, _, _ = await self._watch(db, ref)
            profile = self.policy.profile(f, ref)
            if not profile.expose or profile.revoked or profile.source != "AVAILABLE":
                raise WorkError("unavailable")
            session = await require_interactive(db, self.ctx, self.idle)
            result = await assess(
                db,
                self.ctx,
                question(w.starts_at, w.ends_at, w.duration_seconds, w.zone),
                until=session.valid_until,
            )
            await lookup(db, self.policy, self.owner, w.envelope_ref)
            if self.policy.profile(f, ref) != profile:
                raise WorkError("unavailable")
            return CheckResult(result.status, result.observed, result.first)

    async def inventory(
        self,
        *,
        before: UUID | None = None,
        active: bool = False,
        limit: int = 20,
        section: str | None = None,
    ) -> tuple[Item, ...]:
        if not 1 <= limit <= 100:
            raise WorkError("page")
        async with self.factory.begin() as db:
            await require_interactive(db, self.ctx, self.idle, stop=True)
            query = select(Watch.watch_ref).where(
                Watch.account_ref == self.owner.account, Watch.self_person_ref == self.owner.person
            )
            if active or section == "monitoring":
                query = query.where(Watch.state == "ACTIVE")
            elif section == "notifications":
                query = query.where(Watch.state == "PUBLISHED")
            elif section == "history":
                query = query.where(Watch.state != "ACTIVE")
            if before:
                if not await db.get(Watch, (*self.owner.key, before)):
                    raise WorkError("missing")
                query = query.where(Watch.watch_ref < before)
            refs = (await db.scalars(query.order_by(Watch.watch_ref.desc()).limit(limit))).all()
            items = []
            for ref in refs:
                item, fence = await self._item(db, ref)
                if (active or section == "monitoring") and item.state != "ACTIVE":
                    continue
                items.append((item, fence))
            # Earlier items may lose exposure while another item is materialized.
            at = await authority.now(db)
            return tuple(
                replace(item, card=None)
                if item.card and (section == "history" or not self._visible(fence, item.ref, at))
                else item
                for item, fence in items
            )

    async def read(self, ref: UUID) -> Item:
        async with self.factory.begin() as db:
            item, _ = await self._item(db, ref)
            return item

    async def _item(self, db: AsyncSession, ref: UUID) -> tuple[Item, Fence]:
        w, f, now, _ = await self._watch(db, ref, stop=True)
        profile = self.policy.profile(f, ref)
        checks = (
            await db.scalars(
                select(Check)
                .where(
                    Check.account_ref == f.owner.account,
                    Check.self_person_ref == f.owner.person,
                    Check.watch_ref == ref,
                )
                .order_by(Check.slot)
            )
        ).all()
        revisions = (
            await db.scalars(
                select(Revision)
                .where(
                    Revision.account_ref == f.owner.account,
                    Revision.self_person_ref == f.owner.person,
                    Revision.watch_ref == ref,
                )
                .order_by(Revision.revision)
            )
        ).all()
        if len(revisions) != w.revision:
            raise WorkError("unproven_watch")
        card = None
        last = w.anchor_at
        following = None
        missed = unknown = 0
        step = timedelta(seconds=w.cadence_seconds)
        for c in checks:
            if c.state == "GAP":
                if c.missed_through is None:
                    raise WorkError("unproven_watch")
                missed += c.missed_through - c.slot + 1
            elif c.state == "UNKNOWN":
                unknown += 1
            elif c.state in {"DUE", "HELD"}:
                following = c.due_at
            elif c.state == "CANCELLED" and (c.revision < w.revision or w.state == "EXPIRED"):
                # A revision keeps all obligations already due under its predecessor.
                edge = revisions[c.revision].recorded_at if c.revision < w.revision else w.deadline
                edge = min(edge, revisions[c.revision - 1].deadline - timedelta.resolution)
                missed += max(0, (edge - c.due_at) // step + 1)
            elif c.observed_at and c.state in {"WINDOW", "NO_WINDOW"}:
                last = max(last, c.observed_at)
                if c.state == "WINDOW" and profile.can_show_card:
                    await require_interactive(db, self.ctx, self.idle, lock=True)
                    pub = await db.get(Publication, (*f.owner.key, ref))
                    if not pub or pub.check_ref != c.check_ref:
                        raise WorkError("unproven_publication")
                    card = Card(
                        pub.card_ref,
                        Window(pub.window_start, pub.window_end),
                        c.observed_at,
                        pub.decided_at,
                        w.opened_at,
                    )
        impaired = w.state == "ACTIVE" and (
            not profile.check
            or not profile.publish
            or not profile.expose
            or profile.revoked
            or profile.source != "AVAILABLE"
            or now >= w.deadline
            or (following is not None and following + step <= now)
        )
        await lookup(db, self.policy, f.owner, w.envelope_ref)
        if self.policy.profile(f, ref) != profile:
            raise WorkError("unavailable")
        return Item(
            ref,
            w.state,
            w.revision,
            w.deadline,
            Window(w.starts_at, w.ends_at),
            w.zone,
            w.duration_seconds,
            w.cadence_seconds,
            last,
            following,
            missed,
            unknown,
            impaired,
            w.failure,
            card,
        ), f
