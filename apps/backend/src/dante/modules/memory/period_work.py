"""Deferred validation of one admitted plan choice. No proposal or domain writes."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID, uuid7

from sqlalchemy import and_, delete, func, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import load_only
from sqlalchemy.sql import ColumnElement

from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.mappings.chat import MemoryPeriodWorkRow as Work

from . import declarations, period_choices

_LEASE = timedelta(seconds=30)
_LIMIT = 3


@dataclass(frozen=True, slots=True, repr=False)
class Lease:
    turn: UUID
    chat: UUID
    account: UUID
    person: UUID
    event: UUID
    generation: int
    created: datetime
    token: UUID
    until: datetime


def enqueue(db: AsyncSession, owner: Owner, turn: Turn, event: UUID) -> None:
    """Only after the live owner and the presented choice were checked, in the same commit."""
    db.add(
        Work(
            turn_ref=turn.turn_ref,
            chat_ref=turn.chat_ref,
            account_ref=owner.account_ref,
            self_person_ref=owner.self_person_ref,
            event_ref=event,
            generation=owner.memory_generation,
            method=1,
            created_at=turn.created_at,
            expires_at=turn.created_at + period_choices.WINDOW,
            due_at=turn.created_at,
            attempts=0,
        )
    )


async def claim(db: AsyncSession) -> Lease | None:
    """Leave every busy row in the ordered index. Crashes consume an attempt."""
    result = (
        await db.execute(
            select(Work, func.clock_timestamp())
            .where(Work.due_at <= func.statement_timestamp())
            .order_by(Work.due_at, Work.created_at, Work.turn_ref)
            .limit(1)
            .with_for_update(skip_locked=True)
            .execution_options(populate_existing=True)
        )
    ).one_or_none()
    if result is None:
        return None
    row, now = result
    if row.expires_at <= now or row.attempts >= _LIMIT:
        # Bound cleanup even after downtime. Never sweep a leased row early.
        expired = (
            select(Work.turn_ref)
            .where(Work.due_at <= now, (Work.expires_at <= now) | (Work.attempts >= _LIMIT))
            .order_by(Work.due_at, Work.created_at, Work.turn_ref)
            .limit(64)
            .with_for_update(skip_locked=True)
        )
        await db.execute(
            delete(Work)
            .where(Work.turn_ref.in_(expired))
            .execution_options(synchronize_session=False)
        )
        return None
    token = uuid7()
    until = min(row.expires_at, now + _LEASE)
    row.attempts += 1
    row.lease_ref = token
    row.due_at = until
    return Lease(
        row.turn_ref,
        row.chat_ref,
        row.account_ref,
        row.self_person_ref,
        row.event_ref,
        row.generation,
        row.created_at,
        token,
        until,
    )


def _assignment(lease: Lease) -> ColumnElement[bool]:
    return and_(
        Work.turn_ref == lease.turn,
        Work.chat_ref == lease.chat,
        Work.account_ref == lease.account,
        Work.self_person_ref == lease.person,
        Work.generation == lease.generation,
        Work.created_at == lease.created,
        Work.event_ref == lease.event,
        Work.method == 1,
        Work.lease_ref == lease.token,
        Work.expires_at > func.clock_timestamp(),
    )


async def _current(db: AsyncSession, lease: Lease) -> Work | None:
    stmt = (
        select(Work)
        .where(_assignment(lease))
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def _read(
    db: AsyncSession, lease: Lease, *, publishing: bool
) -> period_choices.Witness | None:
    # Never wait for a user mutation. At publication the owner and live path
    # are stable until commit. No question, answer or unrelated chat is loaded.
    stmt = (
        select(Owner, func.clock_timestamp())
        .options(
            load_only(
                Owner.account_ref,
                Owner.self_person_ref,
                Owner.memory_generation,
                Owner.declaration_control,
                raiseload=True,
            )
        )
        .join(Conversation, Conversation.account_ref == Owner.account_ref)
        .where(
            Owner.account_ref == lease.account,
            Owner.self_person_ref == lease.person,
            Owner.memory_generation == lease.generation,
            Owner.memory_paused.is_not(True),
            Conversation.chat_ref == lease.chat,
            Conversation.deleted.is_(False),
            Conversation.archived.is_(False),
        )
        .execution_options(populate_existing=True)
    )
    if publishing:
        stmt = stmt.with_for_update(read=True, skip_locked=True)
    else:
        stmt = stmt.join(Work, Work.turn_ref == lease.turn).where(
            _assignment(lease),
            Work.proof.is_(None),
            Work.due_at == lease.until,
            Work.due_at > func.clock_timestamp(),
        )
    result = (await db.execute(stmt)).one_or_none()
    if result is None:
        return None
    owner, now = result
    policy = declarations.decode(owner.declaration_control)
    if not policy.allows_period_inference or (
        policy.periods_since and lease.created <= policy.periods_since
    ):
        return None
    if now >= lease.until or not now - period_choices.WINDOW < lease.created <= now:
        return None
    source = await period_choices.witness(
        db,
        owner,
        now,
        chat=lease.chat,
        turn=lease.turn,
        event=lease.event,
        created=lease.created,
        token=lease.token,
        until=lease.until,
    )
    if source and source.event == str(lease.event) and source.at == lease.created:
        return source
    return None


async def prepare(db: AsyncSession, lease: Lease) -> period_choices.Witness | None:
    return await _read(db, lease, publishing=False)


@dataclass(frozen=True, slots=True, repr=False)
class Check:
    lease: Lease
    digest: bytes


def evaluate(lease: Lease, source: period_choices.Witness) -> Check | None:
    """CPU-only work on the narrow snapshot, with no transaction open."""
    if source.turn != lease.turn or source.event != str(lease.event) or source.at != lease.created:
        return None
    if not source.decision(reuse=False):
        return None
    return Check(lease, source.fingerprint())


async def publish(db: AsyncSession, result: Check) -> bool:
    """One conditional publication is also the durable progress receipt."""
    lease = result.lease
    row = await _current(db, lease)
    if not row:
        return False
    if row.proof is not None:
        # Receipt acknowledgement is not fresh permission. It never writes.
        return row.proof == result.digest
    if row.due_at != lease.until:
        return False
    source = await _read(db, lease, publishing=True)
    if not source or source.fingerprint() != result.digest:
        return False
    # Check the database clock again after the branch walk, not transaction time.
    saved = await db.scalar(
        update(Work)
        .where(
            Work.turn_ref == lease.turn,
            Work.lease_ref == lease.token,
            Work.proof.is_(None),
            Work.due_at == lease.until,
            Work.due_at > func.clock_timestamp(),
        )
        .values(proof=result.digest, due_at=Work.expires_at)
        .execution_options(synchronize_session=False)
        .returning(Work.turn_ref)
    )
    return saved is not None


async def _discard(db: AsyncSession, lease: Lease) -> None:
    row = await _current(db, lease)
    if row and row.proof is None and row.due_at == lease.until:
        await db.execute(
            delete(Work).where(
                Work.turn_ref == lease.turn,
                Work.lease_ref == lease.token,
                Work.due_at > func.clock_timestamp(),
            )
        )


async def step(factory: async_sessionmaker[AsyncSession]) -> bool:
    async with factory.begin() as db:
        lease = await claim(db)
    if not lease:
        return False
    async with factory.begin() as db:
        source = await prepare(db, lease)
    checked = evaluate(lease, source) if source else None
    async with factory.begin() as db:
        if checked:
            await publish(db, checked)
        else:
            # Missing/withdrawn source or invalid evidence. Transport and
            # database exceptions instead leave the assignment recoverable.
            await _discard(db, lease)
    return True


@asynccontextmanager
async def running(factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[None]:
    async def work() -> None:
        while True:
            try:
                if await step(factory):
                    await asyncio.sleep(0)
                    continue
            except SQLAlchemyError, declarations.InvalidDecisionError:
                logging.getLogger(__name__).warning("memory.period_review.unavailable")
            await asyncio.sleep(5)

    task = asyncio.create_task(work())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
