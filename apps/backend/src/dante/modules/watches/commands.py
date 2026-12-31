"""Server issuance, replay and owner control. Caller owns the PostgreSQL transaction."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID, uuid7

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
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
    WatchRevisionRow as Revision,
)

from . import calendar_capacity, capacity
from .authority import Authority, Fence, Policy, WorkError, authorized, guard, lock_owner
from .capacity import grid_fits
from .mandates import Control as Control
from .mandates import Mandate as Mandate
from .mandates import intent as intent
from .mandates import kind as kind
from .queue import Signal, position, reserve, root
from .receipts import lookup


class ProtectedRead(Protocol):
    async def no_window(self, db: AsyncSession, fence: Fence, mandate: Mandate) -> bool:
        """Stabilize the owner basis until commit. Unknown or partial must return False."""
        ...


@dataclass(frozen=True, slots=True)
class Origin:
    turn: UUID
    request: UUID
    clause: UUID


@dataclass(frozen=True, slots=True)
class Receipt:
    watch: UUID
    original: str
    revision: int
    current: str


async def _interactive(
    db: AsyncSession, ctx: DanteContext, idle: int, f: Fence, *, stop: bool
) -> None:
    if (ctx.principal.account_ref, ctx.self_person_ref) != f.owner.key:
        raise WorkError("missing")
    await lock_owner(db, f.owner)
    await require_interactive(db, ctx, idle, lock=True, stop=stop)


async def _live_turn(db: AsyncSession, f: Fence, turn: UUID, request: UUID) -> UUID | None:
    """Lock only the original identity. A receipt can outlive a retired source."""
    ref: UUID | None = await db.scalar(
        select(Turn.turn_ref)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .where(
            Conversation.account_ref == f.owner.account,
            Turn.turn_ref == turn,
            Turn.request_ref == request,
            Turn.status != "deleted",
            Conversation.deleted.is_(False),
        )
        .with_for_update(read=True, of=(Conversation, Turn))
    )
    return ref


async def issue(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    authority: Authority,
    f: Fence,
    origin: Origin,
    action: Mandate | Control,
    expires: datetime,
) -> UUID:
    """Issue only for a server-resolved command. A server retry never refreshes its expiry."""
    stop = kind(action) == "STOP"
    epoch = await guard(db, f, control=stop)
    await _interactive(db, ctx, idle, f, stop=stop)
    at = await authorized(db, authority, f, epoch, control=stop)
    prior = await db.scalar(
        select(Command)
        .execution_options(populate_existing=True)
        .where(
            Command.account_ref == f.owner.account,
            Command.self_person_ref == f.owner.person,
            Command.kind == kind(action),
            Command.request_ref == origin.request,
            Command.clause_ref == origin.clause,
        )
    )
    if prior:
        # Historical identity only. Applying it still requires the original epoch.
        if prior.turn_ref != origin.turn or prior.intent != intent(action):
            raise WorkError("intent_conflict")
        # A retained command permits replay only if it was already adopted.
        if (
            isinstance(action, Mandate)
            and not await _live_turn(db, f, origin.turn, origin.request)
            and not await db.scalar(
                select(Revision.watch_ref).where(
                    Revision.account_ref == f.owner.account,
                    Revision.self_person_ref == f.owner.person,
                    Revision.envelope_ref == prior.envelope_ref,
                )
            )
        ):
            raise WorkError("missing")
        await authorized(db, authority, f, epoch, control=stop)
        return prior.envelope_ref
    if isinstance(action, Control):
        # The original turn is only an opaque FK. Never require a live chat,
        # consult deleted text or derive authority from it for panel actions.
        source = await db.scalar(
            select(Command.turn_ref)
            .join(
                Watch,
                (Watch.account_ref == Command.account_ref)
                & (Watch.self_person_ref == Command.self_person_ref)
                & (Watch.envelope_ref == Command.envelope_ref),
            )
            .where(
                Watch.account_ref == f.owner.account,
                Watch.self_person_ref == f.owner.person,
                Watch.epoch == f.epoch,
                Watch.watch_ref == action.watch,
                Command.kind == "CREATE",
                Command.turn_ref == origin.turn,
            )
        )
    else:
        source = await _live_turn(db, f, origin.turn, origin.request)
    if source is None:
        raise WorkError("missing")
    at = await authorized(db, authority, f, epoch, control=stop)
    if expires.utcoffset() is None or not at < expires <= epoch.ends_at:
        raise WorkError("expired_envelope")
    envelope = uuid7()
    db.add(
        Command(
            account_ref=f.owner.account,
            self_person_ref=f.owner.person,
            envelope_ref=envelope,
            kind=kind(action),
            epoch=f.epoch,
            request_ref=origin.request,
            turn_ref=origin.turn,
            clause_ref=origin.clause,
            intent=intent(action),
            issued_at=at,
            expires_at=expires,
        )
    )
    await db.flush()
    if await authorized(db, authority, f, epoch, control=stop) >= expires:
        raise WorkError("expired_envelope")
    return envelope


async def apply(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    authority: Authority,
    f: Fence,
    envelope: UUID,
    action: Mandate | Control,
    *,
    protected: ProtectedRead | None = None,
) -> Receipt:
    """Return only through a committing owner. Lost acknowledgement uses this same key."""
    epoch = await guard(db, f, control=True)
    stop = kind(action) == "STOP"
    await _interactive(db, ctx, idle, f, stop=stop)
    cmd = await db.get(Command, (*f.owner.key, envelope), populate_existing=True)
    if not cmd or cmd.epoch != f.epoch:
        raise WorkError("missing")
    if cmd.intent != intent(action) or cmd.kind != kind(action):
        raise WorkError("intent_conflict")
    prior = await db.scalar(
        select(Revision).where(
            Revision.account_ref == f.owner.account,
            Revision.self_person_ref == f.owner.person,
            Revision.envelope_ref == envelope,
        )
    )
    if prior:
        status = await lookup(db, authority, f.owner, envelope)
        return Receipt(status.watch, prior.decision, prior.revision, status.state)
    if epoch.state != "OPEN" and not stop:
        raise WorkError("retired_epoch")
    at = await authorized(db, authority, f, epoch, control=stop)
    if not cmd.issued_at <= at < cmd.expires_at:
        raise WorkError("expired_envelope")
    boundary = capacity.configured(authority)
    if isinstance(action, Mandate):
        if not await _live_turn(db, f, cmd.turn_ref, cmd.request_ref):
            raise WorkError("missing")
        if protected is None or await protected.no_window(db, f, action) is not True:
            raise WorkError("condition_unverified")
        at = await authorized(db, authority, f, epoch)
        if at >= cmd.expires_at or not at < action.deadline <= epoch.ends_at:
            raise WorkError("expired_envelope")
        w = Watch(
            account_ref=f.owner.account,
            self_person_ref=f.owner.person,
            watch_ref=uuid7(),
            epoch=f.epoch,
            envelope_ref=envelope,
            revision=1,
            state="ACTIVE",
            starts_at=action.starts,
            ends_at=action.ends,
            duration_seconds=action.seconds,
            zone=action.zone,
            anchor_at=at,
            cadence_seconds=action.cadence,
            deadline=action.deadline,
            node_limit=action.nodes,
            unit_limit=action.units,
            exam_limit=action.exams,
            nodes=0,
            units=0,
            exams=0,
        )
        if boundary and boundary.reserved_us:
            if boundary.timing.required > timedelta(seconds=w.cadence_seconds):
                raise WorkError("capacity")
            w.execution_scope = boundary.scope
            w.execution_revision = boundary.revision
            w.reserved_us = boundary.reserved_us
        first = 1
        decision = "ACCEPTED"
        db.add(w)
    else:
        w = await root(db, f.owner, action.watch)
        at = await authorized(db, authority, f, epoch, control=stop)
        if w.epoch != f.epoch or at >= cmd.expires_at:
            raise WorkError("expired_envelope")
        if w.state != "ACTIVE":
            if stop:
                current = await lookup(db, authority, f.owner, w.envelope_ref)
                return Receipt(w.watch_ref, "ALREADY_TERMINAL", current.revision, current.state)
            raise WorkError("terminal")
        if w.revision != action.expected:
            raise WorkError("revision_conflict")
        first = (at - w.anchor_at) // timedelta(seconds=w.cadence_seconds) + 1
        if action.deadline is not None:
            if at >= w.deadline or not at < action.deadline <= min(w.starts_at, epoch.ends_at):
                raise WorkError("invalid_deadline")
            w.deadline = action.deadline
            decision = "REVISED"
        else:
            w.state = "STOPPED"
            decision = "STOPPED"
        await db.execute(
            update(Check)
            .where(
                Check.account_ref == w.account_ref,
                Check.self_person_ref == w.self_person_ref,
                Check.watch_ref == w.watch_ref,
                Check.state.in_(("DUE", "HELD")),
            )
            .values(
                state="CANCELLED",
                worker_ref=None,
                lease_until=None,
                generation=Check.generation + 1,
            )
        )
        w.revision += 1
    await db.flush()
    db.add(
        Revision(
            account_ref=w.account_ref,
            self_person_ref=w.self_person_ref,
            watch_ref=w.watch_ref,
            revision=w.revision,
            envelope_ref=envelope,
            decision=decision,
            recorded_at=at,
            deadline=w.deadline,
        )
    )
    await db.flush()
    if not stop:
        if position(w, first) >= w.deadline:
            raise WorkError("no_future_check")
        # Half-open grid. The protected admission read is already complete.
        # Each future native observation reserves one local check, never a model call.
        last = (w.deadline - w.anchor_at - timedelta.resolution) // timedelta(
            seconds=w.cadence_seconds
        )
        if last - first + 1 > min(
            w.node_limit - w.nodes, w.unit_limit - w.units, w.exam_limit - w.exams
        ):
            raise WorkError("capacity")
        receipt = await reserve(db, w, Signal(w.watch_ref, envelope, w.revision, first, 1))
        if receipt.check is None:
            raise WorkError("capacity")
        await calendar_capacity.book(db, boundary, w, position(w, first), at)
    checked_at = await authorized(db, authority, f, epoch, control=stop)
    if not stop and capacity.configured(authority) != boundary:
        raise WorkError("capacity")
    if not stop and checked_at >= min(cmd.expires_at, w.deadline):
        raise WorkError("expired_envelope")
    if not stop and not grid_fits(
        authority,
        f,
        first=position(w, first),
        step=timedelta(seconds=w.cadence_seconds),
        deadline=w.deadline,
        now=checked_at,
    ):
        raise WorkError("capacity")
    if not stop and isinstance(authority, Policy):
        profile = authority.profile(f, w.watch_ref)
        if not profile.ready or profile.cadence_minutes * 60 != w.cadence_seconds:
            raise WorkError("unavailable")
        if not profile.covers(w, position(w, first)):
            raise WorkError("capacity")
    return Receipt(w.watch_ref, decision, w.revision, w.state)
