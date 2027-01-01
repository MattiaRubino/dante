"""One e1 receipt, one optional e2. All entry points run in caller-owned transactions."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import Literal
from uuid import UUID, uuid7

from sqlalchemy import func, select, text, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import load_only

from dante.context.contracts import DanteContext
from dante.modules.temporal.personal_plan import ProtectedPlanError, Source
from dante.modules.temporal.placement_read import (
    HistoricalPlacementSession,
    PlacementWindow,
    current_placement,
)
from dante.modules.temporal.plan_admission import PlanAdmissionBlockedError, ReviewedMove
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Row
from dante.platform.database.references import NativeRef
from dante.platform.http.problem import ProblemError
from dante.platform.time import resolve_local_time

from .access import require_interactive


@dataclass(frozen=True, slots=True, repr=False)
class CommittedMove:
    """Immutable native fact for independent retention. Never a dispatch or disclosure grant."""

    account: UUID
    person: UUID
    operation: str
    proposal: UUID
    placement: UUID
    schedule: UUID
    occurrence: UUID | None
    committed_at: datetime

    def __post_init__(self) -> None:
        if self.committed_at.utcoffset() is None:
            raise ProtectedPlanError

    @classmethod
    def from_receipt(cls, row: Row) -> CommittedMove:
        return cls(
            row.account_ref,
            row.self_person_ref,
            row.operation_id,
            row.proposal_ref,
            row.result_state,
            row.schedule_ref,
            row.occurrence_ref,
            row.committed_at,
        )


def historical_sessions(
    engine: AsyncEngine, *, verified: CommittedMove | None
) -> async_sessionmaker[AsyncSession]:
    """Trusted recovery host only, after containment and access checks.

    The caller independently verifies the retained commit for this operation.
    Never construct the witness from a request, a card or the copy being inspected.
    Use separate connections for accounting. Never serve ordinary traffic here.
    """
    if verified is not None and not isinstance(verified, CommittedMove):
        raise ProtectedPlanError
    return async_sessionmaker[AsyncSession](
        engine.execution_options(isolation_level="REPEATABLE READ", postgresql_readonly=True),
        class_=HistoricalPlacementSession,
        autobegin=False,
        expire_on_commit=False,
        info={"verified_move": verified},
    )


@dataclass(frozen=True, slots=True)
class Evidence:
    operation: str
    result: UUID
    notice: str
    card: UUID | None


def _evidence(row: Row) -> Evidence:
    return Evidence(row.operation_id, row.result_state, row.notice_state, row.card_ref)


async def now(db: AsyncSession) -> datetime:
    at: datetime = (await db.execute(text("SELECT clock_timestamp()"))).scalar_one()
    return at


def _digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


async def lookup(db: AsyncSession, ctx: DanteContext, turn: UUID, intent: str) -> Evidence | None:
    if isinstance(db, HistoricalPlacementSession):
        raise ProtectedPlanError
    row = await db.get(
        Row,
        (ctx.principal.account_ref, ctx.self_person_ref, f"chat:{turn}"),
        populate_existing=True,
    )
    if row is None:
        return None
    if row.intent_fingerprint != _digest(intent):
        raise ProtectedPlanError
    return _evidence(row)


async def attested_at(
    db: AsyncSession,
    account: UUID,
    person: UUID,
    operation: str,
    proposal: UUID,
    placement: UUID,
) -> datetime | None:
    """Compare chat or plan evidence without reading a placement, card or charge."""
    if not isinstance(db, HistoricalPlacementSession):
        raise ProtectedPlanError
    proof = db.info.get("verified_move")
    if not isinstance(proof, CommittedMove) or (
        proof.account,
        proof.person,
        proof.operation,
        proof.proposal,
        proof.placement,
    ) != (account, person, operation, proposal, placement):
        return None
    committed: datetime | None = await db.scalar(
        select(Row.committed_at).where(
            Row.account_ref == account,
            Row.self_person_ref == person,
            Row.operation_id == operation,
            Row.proposal_ref == proposal,
            Row.result_state == placement,
            Row.schedule_ref == proof.schedule,
            Row.occurrence_ref == proof.occurrence,
            Row.committed_at == proof.committed_at,
        )
    )
    return committed


async def committed_move(
    db: AsyncSession,
    owner: UUID,
    person: UUID,
    turn: UUID,
    proposal: UUID,
    placement: UUID,
    *,
    include_current: bool,
    viewer_zone: str | None,
) -> tuple[datetime | None, PlacementWindow | None]:
    """Resolve e1 before consulting the independently readable current placement."""
    if isinstance(db, HistoricalPlacementSession):
        return await attested_at(db, owner, person, f"chat:{turn}", proposal, placement), None
    receipt = (
        await db.execute(
            select(Row.committed_at, Row.schedule_ref, Row.occurrence_ref).where(
                Row.account_ref == owner,
                Row.self_person_ref == person,
                Row.operation_id == f"chat:{turn}",
                Row.proposal_ref == proposal,
                Row.result_state == placement,
            )
        )
    ).one_or_none()
    if receipt is None:
        return None, None
    current = None
    if include_current and receipt.occurrence_ref is not None:
        current = await current_placement(
            db,
            person,
            receipt.schedule_ref,
            occurrence=receipt.occurrence_ref,
            viewer_zone=viewer_zone,
        )
    return receipt.committed_at, current


async def record(
    db: AsyncSession,
    ctx: DanteContext,
    turn: UUID,
    proposal: UUID,
    intent: str,
    prior: Source,
    result: Source,
    notify: bool,
) -> Evidence:
    if isinstance(db, HistoricalPlacementSession):
        raise ProtectedPlanError
    zone = ctx.effective_zone_id
    left = resolve_local_time(result.start, zone)
    op = f"chat:{turn}"
    at = await now(db)
    if (
        not prior.occurrence
        or result.occurrence != prior.occurrence
        or result.schedule != prior.schedule
        or at >= min(left, resolve_local_time(prior.start, zone))
    ):
        raise ProtectedPlanError
    row = Row(
        account_ref=ctx.principal.account_ref,
        self_person_ref=ctx.self_person_ref,
        operation_id=op,
        native_operation=f"replan:{_digest(op)}:{prior.schedule}",
        proposal_ref=proposal,
        intent_fingerprint=_digest(intent),
        schedule_ref=result.schedule,
        occurrence_ref=prior.occurrence,
        prior_state=prior.state,
        result_state=result.state,
        zone_id=zone,
        committed_at=at,
        starts_at=left,
        ends_at=resolve_local_time(result.end, zone),
        notice_state="PENDING" if notify else "NONE",
        due_before=left if notify else None,
    )
    db.add(row)
    await db.flush()
    return _evidence(row)


@dataclass(frozen=True, slots=True)
class PlanNotice:
    """Explicit local receipt selected at decision time, never an HTTP input."""

    ctx: DanteContext
    idle: int
    delivery: Literal["atomic", "deferred"]
    panel: Literal["local", "independent"]

    def terms(self, owner: NativeRef) -> tuple[str, ...]:
        if (
            owner != self.ctx.self_person_ref
            or self.panel != "local"
            or self.delivery not in ("atomic", "deferred")
        ):
            raise PlanAdmissionBlockedError("No compatible private receipt transaction.")
        return (
            "plan-notice-v1",
            str(self.ctx.principal.account_ref),
            str(owner),
            self.ctx.effective_zone_id,
            self.delivery,
        )

    async def authorize(self, db: AsyncSession) -> None:
        if isinstance(db, HistoricalPlacementSession):
            raise PlanAdmissionBlockedError("Placement history incomplete.")
        await require_interactive(db, self.ctx, self.idle, lock=True)

    async def complete(
        self,
        db: AsyncSession,
        review: ReviewedMove,
        proposal: UUID,
        placement: UUID,
        fingerprint: str,
        *,
        replay: bool,
    ) -> None:
        if isinstance(db, HistoricalPlacementSession):
            raise PlanAdmissionBlockedError("Placement history incomplete.")
        account = self.ctx.principal.account_ref
        person = self.ctx.self_person_ref
        operation = f"plan:{proposal}"
        native = f"b12c-confirm:{review.operation_id}"
        immediate = self.delivery == "atomic"
        if replay:
            row = await db.get(Row, (account, person, operation), populate_existing=True)
            if (
                row is None
                or row.intent_fingerprint != fingerprint
                or row.proposal_ref != proposal
                or row.native_operation != native
                or row.schedule_ref != review.schedule_ref
                or row.prior_state != review.schedule_state_ref
                or row.result_state != placement
                or row.starts_at != review.starts_at
                or row.ends_at != review.ends_at
                or row.zone_id != self.ctx.effective_zone_id
                or row.notice_state == "NONE"
                or (immediate and row.notice_state != "PUBLISHED")
            ):
                raise ProtectedPlanError
        else:
            at = await now(db)
            if at >= review.starts_at:
                raise PlanAdmissionBlockedError("Private receipt deadline passed.")
            db.add(
                Row(
                    account_ref=account,
                    self_person_ref=person,
                    operation_id=operation,
                    native_operation=native,
                    proposal_ref=proposal,
                    intent_fingerprint=fingerprint,
                    schedule_ref=review.schedule_ref,
                    occurrence_ref=None,
                    prior_state=review.schedule_state_ref,
                    result_state=placement,
                    zone_id=self.ctx.effective_zone_id,
                    committed_at=at,
                    starts_at=review.starts_at,
                    ends_at=review.ends_at,
                    notice_state="PUBLISHED" if immediate else "PENDING",
                    due_before=review.starts_at,
                    card_ref=uuid7() if immediate else None,
                    published_at=at if immediate else None,
                )
            )
            await db.flush()
        await self.authorize(db)


def _settle_locked(row: Row, at: datetime, *, withdraw: bool = False) -> None:
    """One transition after locking the pending receipt and rechecking access."""
    if not row.due_before or at < row.committed_at:
        raise ProtectedPlanError
    if at >= row.due_before:
        row.notice_state = "EXPIRED"
    elif withdraw:
        row.notice_state = "WITHDRAWN"
    else:
        row.card_ref = uuid7()
        row.published_at = at
        row.notice_state = "PUBLISHED"


async def settle(
    db: AsyncSession, ctx: DanteContext, idle: int, operation: str, *, withdraw: bool = False
) -> Evidence:
    """Interactive, local and historical only. Lock before checking the exclusive deadline."""
    if isinstance(db, HistoricalPlacementSession):
        raise ProtectedPlanError
    await require_interactive(db, ctx, idle, lock=True)
    row = await db.get(
        Row,
        (ctx.principal.account_ref, ctx.self_person_ref, operation),
        with_for_update=True,
        populate_existing=True,
    )
    if not row:
        raise ProtectedPlanError
    await require_interactive(db, ctx, idle, lock=True)
    if row.notice_state == "PENDING":
        _settle_locked(row, await now(db), withdraw=withdraw)
        await db.flush()
        await require_interactive(db, ctx, idle, lock=True)
    return _evidence(row)


async def publish_requested(
    factory: async_sessionmaker[AsyncSession], ctx: DanteContext, idle: int, turn: UUID
) -> None:
    """Attempt just this turn's e2 after e1 commits, before returning the HTTP receipt.

    The durable obligation remains recoverable if this transaction is interrupted.
    Never surface a failure of e2 as a failed move or retry the native command.
    """
    try:
        async with asyncio.timeout(2):
            await _deliver(factory, ctx, idle, operation=f"chat:{turn}")
    except TimeoutError, SQLAlchemyError, ProblemError, ProtectedPlanError:
        logging.getLogger(__name__).warning("chat.move.notice.deferred")


async def recover(
    factory: async_sessionmaker[AsyncSession], ctx: DanteContext, idle: int
) -> tuple[Evidence, ...]:
    """Recover committed local obligations on authenticated reentry, without reading chat.
    A fresh transaction cannot see e1 before commit. No delivery over external channels.
    """
    return await _deliver(factory, ctx, idle, operation=None)


async def _deliver(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    idle: int,
    *,
    operation: str | None,
) -> tuple[Evidence, ...]:
    """Only panel recovery may consume other turns. Neither path waits for another publisher."""
    async with factory.begin() as db:
        if isinstance(db, HistoricalPlacementSession):
            return ()
        await require_interactive(db, ctx, idle, lock=True)
        # Lock and project the bounded batch once. Different workers skip rows
        # already in flight. All deadlines use one post-lock database instant.
        pending = (
            select(Row)
            .options(
                load_only(
                    Row.operation_id,
                    Row.result_state,
                    Row.notice_state,
                    Row.committed_at,
                    Row.due_before,
                    Row.card_ref,
                    raiseload=True,
                )
            )
            .where(
                Row.account_ref == ctx.principal.account_ref,
                Row.self_person_ref == ctx.self_person_ref,
                Row.notice_state == "PENDING",
            )
        )
        if operation is None:
            pending = pending.order_by(Row.due_before, Row.operation_id).limit(25)
        else:
            pending = pending.where(Row.operation_id == operation)
        rows = (await db.scalars(pending.with_for_update(skip_locked=True))).all()
        if not rows:
            return ()
        await require_interactive(db, ctx, idle, lock=True)
        at = await now(db)
        for row in rows:
            _settle_locked(row, at)
        await db.flush()
        await require_interactive(db, ctx, idle, lock=True)
        return tuple(_evidence(row) for row in rows)


@dataclass(frozen=True, slots=True)
class MoveCard:
    ref: UUID
    starts: datetime
    ends: datetime
    zone: str
    opened: datetime | None


async def cards(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    *,
    open_ref: UUID | None = None,
    before: UUID | None = None,
) -> tuple[MoveCard, ...]:
    if isinstance(db, HistoricalPlacementSession):
        return ()
    await require_interactive(db, ctx, idle, lock=True)
    filters = (
        Row.account_ref == ctx.principal.account_ref,
        Row.self_person_ref == ctx.self_person_ref,
        Row.notice_state == "PUBLISHED",
    )
    # No turn, operation identifier, subject or placement history in the panel.
    query = select(Row.card_ref, Row.starts_at, Row.ends_at, Row.zone_id, Row.opened_at).where(
        *filters
    )
    if open_ref is not None:
        query = query.where(Row.card_ref == open_ref).with_for_update()
    elif before is not None:
        query = query.where(Row.card_ref < before)
    rows = (await db.execute(query.order_by(Row.card_ref.desc()).limit(50))).all()
    await require_interactive(db, ctx, idle, lock=True)
    result = []
    for ref, starts, ends, zone, opened in rows:
        if ref is None:
            raise ProtectedPlanError
        if open_ref is not None and opened is None:
            opened = (
                await db.execute(
                    update(Row)
                    .where(*filters, Row.card_ref == ref, Row.opened_at.is_(None))
                    .values(opened_at=func.clock_timestamp())
                    .returning(Row.opened_at)
                )
            ).scalar_one()
            await require_interactive(db, ctx, idle, lock=True)
        result.append(MoveCard(ref, starts, ends, zone, opened))
    return tuple(result)


async def unread(db: AsyncSession, ctx: DanteContext, idle: int) -> int:
    if isinstance(db, HistoricalPlacementSession):
        return 0
    await require_interactive(db, ctx, idle, lock=True)
    count = (
        await db.execute(
            select(func.count())
            .select_from(Row)
            .where(
                Row.account_ref == ctx.principal.account_ref,
                Row.self_person_ref == ctx.self_person_ref,
                Row.notice_state == "PUBLISHED",
                Row.opened_at.is_(None),
            )
        )
    ).scalar_one()
    await require_interactive(db, ctx, idle, lock=True)
    return count
