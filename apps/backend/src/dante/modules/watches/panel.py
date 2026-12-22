"""Private owner inventory. Commands commit independently of the original conversation."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid5

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
from dante.modules.chat.availability import Historical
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

from .authority import Fence, Owner, WorkError, authorized, guard, lock_owner
from .availability import Admission, Policy, question
from .commands import Control, Mandate, Origin, Receipt, apply, issue
from .receipts import lookup


@dataclass(frozen=True, slots=True)
class Card:
    ref: UUID
    window: Window
    observed: datetime
    decided: datetime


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
        self, *, before: UUID | None = None, active: bool = False, limit: int = 20
    ) -> tuple[Item, ...]:
        if not 1 <= limit <= 100:
            raise WorkError("page")
        async with self.factory.begin() as db:
            await require_interactive(db, self.ctx, self.idle, stop=True)
            query = select(Watch.watch_ref).where(
                Watch.account_ref == self.owner.account, Watch.self_person_ref == self.owner.person
            )
            if active:
                query = query.where(Watch.state == "ACTIVE")
            if before:
                if not await db.get(Watch, (*self.owner.key, before)):
                    raise WorkError("missing")
                query = query.where(Watch.watch_ref < before)
            refs = (await db.scalars(query.order_by(Watch.watch_ref.desc()).limit(limit))).all()
            items = []
            for ref in refs:
                item = await self._item(db, ref)
                if not active or item.state == "ACTIVE":
                    items.append(item)
            return tuple(items)

    async def read(self, ref: UUID) -> Item:
        async with self.factory.begin() as db:
            return await self._item(db, ref)

    async def _item(self, db: AsyncSession, ref: UUID) -> Item:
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
                if (
                    c.state == "WINDOW"
                    and profile.expose
                    and not profile.revoked
                    and profile.source != "REMOVED"
                ):
                    await require_interactive(db, self.ctx, self.idle, lock=True)
                    pub = await db.get(Publication, (*f.owner.key, ref))
                    if not pub or pub.check_ref != c.check_ref:
                        raise WorkError("unproven_publication")
                    card = Card(
                        pub.card_ref,
                        Window(pub.window_start, pub.window_end),
                        c.observed_at,
                        pub.decided_at,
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
        )
