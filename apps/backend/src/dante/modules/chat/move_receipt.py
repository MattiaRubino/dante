"""One e1 receipt, one optional e2. All entry points run in caller-owned transactions."""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from uuid import UUID, uuid7

from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.temporal.personal_plan import ProtectedPlanError, Source
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Row
from dante.platform.http.problem import ProblemError
from dante.platform.time import resolve_local_time

from .access import require_interactive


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


async def committed_at(
    db: AsyncSession,
    owner: UUID,
    person: UUID,
    turn: UUID,
    proposal: UUID,
    placement: UUID,
) -> datetime | None:
    """Read e1 only. A later placement or notice cannot change this historical fact."""
    committed: datetime | None = await db.scalar(
        select(Row.committed_at).where(
            Row.account_ref == owner,
            Row.self_person_ref == person,
            Row.operation_id == f"chat:{turn}",
            Row.proposal_ref == proposal,
            Row.result_state == placement,
        )
    )
    return committed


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


async def settle(
    db: AsyncSession, ctx: DanteContext, idle: int, operation: str, *, withdraw: bool = False
) -> Evidence:
    """Interactive, local and historical only. Lock before checking the exclusive deadline."""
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
        at = await now(db)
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
        await db.flush()
    return _evidence(row)


async def publish_requested(
    factory: async_sessionmaker[AsyncSession], ctx: DanteContext, idle: int, turn: UUID
) -> None:
    """Attempt just this turn's e2 after e1 commits, before returning the HTTP receipt.

    The durable obligation remains recoverable if this transaction is interrupted.
    Never surface a failure of e2 as a failed move or retry the native command.
    """
    try:
        async with asyncio.timeout(2), factory.begin() as db:
            await require_interactive(db, ctx, idle, lock=True)
            operation = await db.scalar(
                select(Row.operation_id).where(
                    Row.account_ref == ctx.principal.account_ref,
                    Row.self_person_ref == ctx.self_person_ref,
                    Row.operation_id == f"chat:{turn}",
                    Row.notice_state == "PENDING",
                )
            )
            if operation:
                await settle(db, ctx, idle, operation)
    except TimeoutError, SQLAlchemyError, ProblemError, ProtectedPlanError:
        logging.getLogger(__name__).warning("chat.move.notice.deferred")


async def recover(
    factory: async_sessionmaker[AsyncSession], ctx: DanteContext, idle: int
) -> tuple[Evidence, ...]:
    """Recover committed local obligations on authenticated reentry, without reading chat.
    A fresh transaction cannot see e1 before commit. No delivery over external channels.
    """
    async with factory.begin() as db:
        await require_interactive(db, ctx, idle, lock=True)
        operations = (
            await db.scalars(
                select(Row.operation_id)
                .where(
                    Row.account_ref == ctx.principal.account_ref,
                    Row.self_person_ref == ctx.self_person_ref,
                    Row.notice_state == "PENDING",
                )
                .order_by(Row.due_before, Row.operation_id)
                .limit(25)
                .with_for_update(skip_locked=True)
            )
        ).all()
        return tuple([await settle(db, ctx, idle, operation) for operation in operations])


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
    await require_interactive(db, ctx, idle, lock=True)
    query = select(Row).where(
        Row.account_ref == ctx.principal.account_ref,
        Row.self_person_ref == ctx.self_person_ref,
        Row.notice_state == "PUBLISHED",
    )
    if open_ref:
        query = query.where(Row.card_ref == open_ref).with_for_update()
    elif before:
        query = query.where(Row.card_ref < before)
    rows = (
        await db.scalars(
            query.order_by(Row.card_ref.desc()).limit(50).execution_options(populate_existing=True)
        )
    ).all()
    await require_interactive(db, ctx, idle, lock=True)
    result = []
    for row in rows:
        if not row.card_ref:
            raise ProtectedPlanError
        if open_ref and not row.opened_at:
            row.opened_at = await now(db)
            await db.flush()
        result.append(
            MoveCard(row.card_ref, row.starts_at, row.ends_at, row.zone_id, row.opened_at)
        )
    return tuple(result)


async def unread(db: AsyncSession, ctx: DanteContext, idle: int) -> int:
    await require_interactive(db, ctx, idle, lock=True)
    return (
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
