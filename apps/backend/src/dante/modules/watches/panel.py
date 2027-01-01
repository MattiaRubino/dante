"""Private owner inventory. Commands commit independently of the original conversation."""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID, uuid5

from sqlalchemy import select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
from dante.modules.chat.availability import Historical, Terms
from dante.modules.chat.contracts import ChatOutcomeQuery, ReadPart
from dante.modules.intelligence.application.future_capacity import Grid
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
from dante.platform.database.mappings.watches import WatchRevisionRow as Revision

from . import authority, calendar_capacity, capacity
from .authority import Fence, Owner, WorkError, authorized, guard, lock_owner
from .availability import Admission, Policy, question
from .commands import Control, Mandate, Origin, Receipt, apply, issue
from .receipts import Proof, confirm_result, load_proofs, lookup, on_grid
from .sampling import RevisionChecks, progress, summarize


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


class Sampling(StrEnum):
    PUBLISHED = "published"
    INCOMPLETE = "incomplete"
    NO_MATCH_AT_CHECKS = "no_match_at_checks"
    UNRESOLVED = "unresolved"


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

    @property
    def sampling(self) -> Sampling:
        """A discrete grid can never establish that no opportunity occurred between checks."""
        if self.card is not None:
            return Sampling.PUBLISHED
        if self.missed or self.unknown or self.impaired or self.failure:
            return Sampling.INCOMPLETE
        if self.state == "EXPIRED":
            return Sampling.NO_MATCH_AT_CHECKS
        return Sampling.UNRESOLVED


class ContactFact(StrEnum):
    MONITORING = "monitoring"
    STOPPED = "stopped"
    REVOKED = "revoked"
    SOURCE_REMOVED = "source_removed"
    CAPACITY = "capacity"
    FAILED = "failed"
    DEADLINE = "deadline"
    PUBLISHED = "published"
    OPENING_RECORDED = "opening_recorded"


@dataclass(frozen=True, slots=True, repr=False)
class WatchExplanation:
    """Evidence about an admitted watch. No calendar contents, technical IDs or display claims."""

    revision: int
    deadline: datetime
    contact: ContactFact
    sampling: Sampling
    missed: int
    unknown: int
    impaired: bool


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
            item, initial = await self._single(db, ref)
            if not item.card or item.card.ref != card:
                raise WorkError("missing")
            w, fence, now, _ = await self._watch(db, ref)
            if fence != initial or not self.policy.profile(fence, ref).can_show_card:
                raise WorkError("missing")
            if now < item.card.decided:
                raise WorkError("unavailable")
            if w.opened_at is None:
                w.opened_at = now
                await db.flush()
            # A blocked UPDATE must not turn a withdrawn card into a read receipt.
            await self._validate_delivery(db, (fence,), since=now, stop=False)
            if not self.policy.profile(fence, ref).can_show_card:
                raise WorkError("missing")
            return w.opened_at

    async def _validate_delivery(
        self, db: AsyncSession, fences: Iterable[Fence], *, since: datetime, stop: bool
    ) -> None:
        live = await require_interactive(db, self.ctx, self.idle, lock=True, stop=stop)
        at = await authority.now(db)
        if not since <= at < live.valid_until or not all(
            authority.permits_at(self.policy, fence, at) for fence in fences
        ):
            raise WorkError("unproven_history")

    async def unread(self) -> int:
        async with self.factory.begin() as db:
            await require_interactive(db, self.ctx, self.idle)
            pending = (
                Watch.account_ref == self.owner.account,
                Watch.self_person_ref == self.owner.person,
                Watch.state == "PUBLISHED",
                Watch.opened_at.is_(None),
            )
            # Discover barriers only. An opening can commit while we wait for the owner.
            epochs = await db.scalars(
                select(Watch.epoch).where(*pending).distinct().order_by(Watch.epoch)
            )
            fences: dict[int, Fence] = {}
            since = None
            for epoch in epochs:
                fences[epoch], since, _ = await self._scope(db, epoch)
            if since is None:
                await require_interactive(db, self.ctx, self.idle, lock=True)
                return 0
            pairs = await db.execute(
                select(Watch.watch_ref, Watch.epoch)
                .join(
                    Publication,
                    (Publication.watch_ref == Watch.watch_ref)
                    & (Publication.account_ref == Watch.account_ref)
                    & (Publication.self_person_ref == Watch.self_person_ref),
                )
                .join_from(Publication, Check)
                .join_from(Check, Revision)
                .where(
                    *pending,
                    on_grid(),
                    Check.revision == Watch.revision,
                    Check.state == "WINDOW",
                    Check.observed_at <= Publication.decided_at,
                    Publication.decided_at < Watch.deadline,
                )
            )
            await self._validate_delivery(db, fences.values(), since=since, stop=False)
            total = 0
            for ref, epoch in pairs:
                if epoch not in fences:
                    raise WorkError("unproven_history")
                total += self.policy.profile(fences[epoch], ref).can_show_card
            return total

    async def cadence(self) -> int | None:
        """Advertise a profile only when the server can also accept and run it."""
        async with self.factory.begin() as db:
            try:
                f, start, until = await self._scope(db)
                epoch = await guard(db, f)
                at = await authorized(db, self.policy, f, epoch)
                if not start <= at < until:
                    return None
                profile = self.policy.profile(f, None)
                boundary = capacity.configured(self.policy)
                required = boundary.timing.required if boundary else timedelta()
                if (
                    profile.ready
                    and profile.cadence_minutes == 15
                    and min(f.valid_until, epoch.ends_at)
                    - at
                    - timedelta(minutes=profile.cadence_minutes)
                    > required
                ):
                    return profile.cadence_minutes
            except WorkError:
                return None
        return None

    async def offers(self, before: UUID | None = None) -> tuple[list[Offer], UUID | None]:
        """Only live, unconfirmed conversation heads may propose a mandate."""
        async with self.factory.begin() as db:
            try:
                f, now, until = await self._scope(db)
                epoch = await guard(db, f)
            except WorkError:
                return [], None
            profile = self.policy.profile(f, None)
            if not profile.ready:
                return [], None
            boundary = capacity.configured(self.policy)
            calendar = None
            if boundary and boundary.reserved_us:
                try:
                    calendar = await calendar_capacity.snapshot(
                        db, boundary, self.owner.account, now
                    )
                except WorkError:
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
                    Turn.chat_ref,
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
            # Recompute the useful grid after the last SQL wait. A delayed
            # read can lose its final check even though the mandate is still live.
            checked = await authorized(db, self.policy, f, epoch)
            if not now <= checked < until or self.policy.profile(f, None) != profile:
                return [], None
            now = checked
            result = []
            for chat, branch, turn, request, raw in rows[:20]:
                if not raw:
                    continue
                record = Historical.load(raw)
                terms, part = record.offer, record.conditional
                if (
                    terms
                    and part
                    and record.matches(branch, turn, request)
                    and record.can_issue(f)
                    and terms.cadence == profile.cadence_minutes
                    and terms.span.zone == self.ctx.effective_zone_id
                    and now + timedelta(minutes=terms.cadence) < terms.deadline <= epoch.ends_at
                    and capacity.grid_fits(
                        self.policy,
                        f,
                        first=now + timedelta(minutes=terms.cadence),
                        step=timedelta(minutes=terms.cadence),
                        deadline=terms.deadline,
                        now=now,
                    )
                    and (terms.deadline - now - timedelta.resolution)
                    // timedelta(minutes=terms.cadence)
                    <= profile.capacity
                    and (
                        calendar is None
                        or (
                            boundary is not None
                            and calendar.fits(
                                Grid(
                                    now + timedelta(minutes=terms.cadence),
                                    terms.deadline,
                                    timedelta(minutes=terms.cadence),
                                    boundary.timing.required,
                                )
                            )
                        )
                    )
                ):
                    result.append(Offer(chat, request, part.clause, terms))
            return result, rows[19][2] if len(rows) > 20 else None

    async def confirm(self, q: ChatOutcomeQuery, clause: UUID) -> Receipt:
        """Explicit confirmation of a server-issued offer. Never parse a replay."""
        async with authority.write_transaction(self.factory) as db:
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
            if history.origin and not history.matches(turn.chat_ref, turn.turn_ref, q.request):
                raise WorkError("unavailable")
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
                if (
                    status.request != q.request
                    or status.turn != turn.turn_ref
                    or not history.ingress
                    or history.ingress.epoch != status.epoch
                    or not status.matches_offer(
                        clause,
                        terms.span.start,
                        terms.span.end,
                        terms.minutes * 60,
                        terms.span.zone,
                        terms.deadline,
                        terms.cadence * 60,
                    )
                ):
                    raise WorkError("unproven_watch")
                return Receipt(status.watch, "ACCEPTED", 1, status.state)
            profile = self.policy.profile(f, None)
            if (
                not history.origin
                or not history.can_issue(f)
                or archived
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
            result = await apply(
                db,
                self.ctx,
                self.idle,
                self.policy,
                f,
                key,
                mandate,
                protected=Admission(self.ctx, self.policy),
            )
            await confirm_result(db, f, key, origin, mandate, result)
            return result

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
        async with authority.write_transaction(self.factory) as db:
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
            result = await apply(db, self.ctx, self.idle, self.policy, f, key, action)
            await confirm_result(db, f, key, origin, action, result)
            return result

    async def refresh(self, ref: UUID) -> CheckResult:
        async with self.factory.begin() as db:
            w, f, _, _ = await self._watch(db, ref)
            profile = self.policy.profile(f, ref)
            if not profile.expose or profile.revoked or profile.source != "AVAILABLE":
                raise WorkError("unavailable")
            session = await require_interactive(db, self.ctx, self.idle)
            request = question(w.starts_at, w.ends_at, w.duration_seconds, w.zone)
            result = await assess(db, self.ctx, request, until=session.valid_until)
            await lookup(db, self.policy, self.owner, w.envelope_ref)
            if self.policy.profile(f, ref) != profile:
                raise WorkError("unavailable")
            if result.complete and not result.supports(
                self.ctx, request, until=session.valid_until
            ):
                return CheckResult(Status.UNKNOWN, await authority.now(db), None)
            return CheckResult(
                result.status, result.observed, result.first if result.complete else None
            )

    async def inventory(
        self,
        *,
        before: UUID | None = None,
        active: bool = False,
        limit: int = 20,
        section: str | None = None,
    ) -> tuple[Item, ...]:
        if (
            type(limit) is not int
            or not 1 <= limit <= 100
            or section not in {None, "monitoring", "notifications", "history"}
            or (active and section not in {None, "monitoring"})
        ):
            raise WorkError("page")
        async with self.factory.begin() as db:
            await require_interactive(db, self.ctx, self.idle, stop=True)
            query = select(Watch.watch_ref, Watch.epoch).where(
                Watch.account_ref == self.owner.account, Watch.self_person_ref == self.owner.person
            )
            if active or section == "monitoring":
                query = query.where(Watch.state == "ACTIVE")
            elif section == "notifications":
                query = query.where(Watch.state == "PUBLISHED")
            elif section == "history":
                query = query.where(Watch.state != "ACTIVE")
            if before is not None:
                anchor = await db.scalar(
                    query.with_only_columns(Watch.anchor_at).where(Watch.watch_ref == before)
                )
                if anchor is None:
                    raise WorkError("missing")
                query = query.where(tuple_(Watch.anchor_at, Watch.watch_ref) < (anchor, before))
            roots = await db.execute(
                query.order_by(Watch.anchor_at.desc(), Watch.watch_ref.desc()).limit(limit)
            )
            epochs = dict(roots.tuples().all())
            return tuple(item for item, _ in await self._page(db, epochs, section, active=active))

    async def _page(
        self,
        db: AsyncSession,
        epochs: dict[UUID, int],
        section: str | None,
        *,
        active: bool = False,
    ) -> tuple[tuple[Item, Fence], ...]:
        if not epochs:
            return ()
        fences: dict[int, Fence] = {}
        for epoch in sorted(set(epochs.values())):
            fences[epoch], _, _ = await self._scope(db, epoch, stop=True)
        at = await authority.now(db)
        proofs = await load_proofs(db, self.owner, epochs, at)
        stats = await progress(db, self.owner, tuple(epochs), at)
        if section != "history" and any(
            p.card and self.policy.profile(fences[p.watch.epoch], ref).can_show_card
            for ref, p in proofs.items()
        ):
            await require_interactive(db, self.ctx, self.idle, lock=True)
        items = []
        at = await authority.now(db)
        for ref, epoch in epochs.items():
            item, fence = self._item(
                proofs[ref], stats, fences[epoch], at, history=section == "history"
            )
            if (
                ((active or section == "monitoring") and item.state != "ACTIVE")
                or (section == "history" and item.state == "ACTIVE")
                or (section == "notifications" and item.state != "PUBLISHED")
            ):
                continue
            items.append((item, fence))
        # Earlier items may lose exposure while another item is materialized.
        await self._validate_delivery(
            db, fences.values(), since=at, stop=not any(i.card for i, _ in items)
        )
        return tuple(
            (
                replace(item, card=None)
                if item.card and not self.policy.profile(fence, item.ref).can_show_card
                else item,
                fence,
            )
            for item, fence in items
        )

    async def _single(self, db: AsyncSession, ref: UUID) -> tuple[Item, Fence]:
        await require_interactive(db, self.ctx, self.idle, stop=True)
        epoch = await db.scalar(
            select(Watch.epoch).where(
                Watch.account_ref == self.owner.account,
                Watch.self_person_ref == self.owner.person,
                Watch.watch_ref == ref,
            )
        )
        if epoch is None:
            raise WorkError("missing")
        (pair,) = await self._page(db, {ref: epoch}, None)
        return pair

    async def read(self, ref: UUID) -> Item:
        async with self.factory.begin() as db:
            item, _ = await self._single(db, ref)
            return item

    async def explain(self, ref: UUID) -> WatchExplanation | None:
        """Read current authorized evidence without opening, resampling or extending a watch."""
        async with self.factory.begin() as db:
            item, _ = await self._single(db, ref)
            if item.state == "PUBLISHED":
                if item.card is None:
                    return None
                contact = (
                    ContactFact.OPENING_RECORDED
                    if item.card.opened is not None
                    else ContactFact.PUBLISHED
                )
            elif item.state == "FAILED":
                contact = {
                    "CAPACITY": ContactFact.CAPACITY,
                    "SOURCE_REMOVED": ContactFact.SOURCE_REMOVED,
                }.get(item.failure or "", ContactFact.FAILED)
            else:
                contact = {
                    "ACTIVE": ContactFact.MONITORING,
                    "STOPPED": ContactFact.STOPPED,
                    "REVOKED": ContactFact.REVOKED,
                    "EXPIRED": ContactFact.DEADLINE,
                }[item.state]
            return WatchExplanation(
                item.revision,
                item.deadline,
                contact,
                item.sampling,
                item.missed,
                item.unknown,
                item.impaired,
            )

    def _item(
        self,
        proof: Proof,
        checks: dict[tuple[UUID, int], RevisionChecks],
        f: Fence,
        now: datetime,
        *,
        history: bool,
    ) -> tuple[Item, Fence]:
        w = proof.watch
        ref = w.watch_ref
        profile = self.policy.profile(f, ref)
        last, following, missed, unknown = summarize(proof, checks)
        card = None
        pub = proof.card
        if pub and not history and profile.can_show_card:
            observation = proof.observation
            if not observation or not observation.observed_at:
                raise WorkError("unproven_publication")
            card = Card(
                pub.card_ref,
                Window(pub.window_start, pub.window_end),
                observation.observed_at,
                pub.decided_at,
                w.opened_at,
            )
        step = timedelta(seconds=w.cadence_seconds)
        pending = following
        # A check in progress already paid the start cost. Evaluate only
        # positions that would still need to acquire fresh capacity.
        if pending is not None:
            held_until = checks[ref, w.revision].held_until
            if held_until is not None and held_until > now:
                pending = pending + step if w.deadline - pending > step else None
        impaired = w.state == "ACTIVE" and (
            (
                pending is not None
                and not capacity.grid_fits(
                    self.policy, f, first=pending, step=step, deadline=w.deadline, now=now
                )
            )
            or not capacity.matches(w, capacity.configured(self.policy))
            or not profile.covers(w, following)
            or now >= w.deadline
            or (following is not None and following + step <= now)
        )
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
