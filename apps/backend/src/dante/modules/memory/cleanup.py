"""Private copy handles. A locator never authorizes a read or a transmission."""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid7

from sqlalchemy import and_, delete, func, insert, literal, or_, select, tuple_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import MemoryCopyRow as Copy
from dante.platform.observability.phases import Axis
from dante.platform.observability.phases import observe as phase_signal

from .owner import MemoryConflictError, locked


class Surface(StrEnum):
    PREPARATION = "PREPARATION"
    EXPORT = "EXPORT"
    EXTERNAL = "EXTERNAL"


@dataclass(frozen=True, slots=True, repr=False)
class Handle:
    account: UUID
    person: UUID
    ref: UUID
    recipient: UUID
    policy: UUID
    surface: Surface
    generation: int
    until: datetime

    @classmethod
    def from_row(cls, row: Copy) -> Handle:
        return cls(
            row.account_ref,
            row.self_person_ref,
            row.copy_ref,
            row.recipient_ref,
            row.policy_ref,
            Surface(row.surface),
            row.generation,
            row.expires_at,
        )


async def register(
    db: AsyncSession,
    owner: tuple[UUID, UUID],
    generation: int,
    surface: Surface,
    recipient: UUID,
    policy: UUID,
    until: datetime,
    now: datetime,
) -> Handle:
    """Only under the owner's lock. No payload, source text or network address."""
    account, person = owner
    if (
        type(generation) is not int
        or generation < 1
        or not isinstance(surface, Surface)
        or not all(isinstance(v, UUID) for v in (account, person, recipient, policy))
        or until.utcoffset() is None
        or now.utcoffset() is None
        or now >= until
        or (surface is Surface.EXPORT and recipient != person)
    ):
        raise MemoryConflictError
    current = await db.scalar(
        select(Owner.memory_generation)
        .where(
            Owner.account_ref == account,
            Owner.self_person_ref == person,
            Owner.memory_paused.is_not(True),
        )
        .with_for_update(read=True)
    )
    if current != generation:
        raise MemoryConflictError
    ref = uuid7()
    await db.execute(
        insert(Copy).values(
            account_ref=account,
            self_person_ref=person,
            copy_ref=ref,
            generation=generation,
            surface=surface.value,
            recipient_ref=recipient,
            policy_ref=policy,
            expires_at=until,
        )
    )
    return Handle(account, person, ref, recipient, policy, surface, generation, until)


async def _exact(db: AsyncSession, h: Handle) -> Copy | None:
    row = await db.get(Copy, (h.account, h.person, h.ref), populate_existing=True)
    return row if row and Handle.from_row(row) == h else None


async def _consume(db: AsyncSession, h: Handle) -> bool:
    # Immutable rows. A concurrent claimant can win only once, without an UPDATE grant.
    removed = await db.scalar(
        delete(Copy)
        .where(
            Copy.account_ref == h.account,
            Copy.self_person_ref == h.person,
            Copy.copy_ref == h.ref,
            Copy.recipient_ref == h.recipient,
            Copy.surface == h.surface.value,
            Copy.policy_ref == h.policy,
            Copy.generation == h.generation,
            Copy.expires_at == h.until,
        )
        .returning(Copy.copy_ref)
        .execution_options(synchronize_session=False)
    )
    return removed == h.ref


async def consume_preparation(
    db: AsyncSession,
    h: Handle,
    owner: tuple[UUID, UUID],
    generation: int | None,
    recipient: UUID,
    policy: UUID,
    now: datetime,
) -> bool:
    """Consume only within the locked, revalidated catalog transaction."""
    if (
        h.surface is not Surface.PREPARATION
        or (h.account, h.person) != owner
        or h.recipient != recipient
    ):
        return False
    if not await _consume(db, h):
        return False
    return h.generation == generation and h.policy == policy and now < h.until


async def pending(
    db: AsyncSession, ctx: DanteContext, *, idle: int, now: datetime
) -> frozenset[Surface]:
    """Internal owner diagnostics, including during pause. Never count unrelated owners."""
    await require_interactive(db, ctx, idle, stop=True)
    owner = await locked(db, ctx)
    query = (
        select(
            Copy.surface,
            func.count(),
            func.min(Copy.expires_at),
            func.bool_or(Copy.generation != owner.memory_generation),
        )
        .where(
            Copy.account_ref == owner.account_ref,
            Copy.self_person_ref == owner.self_person_ref,
            or_(
                Copy.generation != owner.memory_generation,
                Copy.expires_at <= now,
                literal(owner.memory_paused is True),
            ),
        )
        .group_by(Copy.surface)
    )
    await require_interactive(db, ctx, idle, lock=True, stop=True)
    rows = (await db.execute(query)).all()
    phase_signal(Axis.RESIDUAL, sum(count for _, count, _, _ in rows))
    if not rows:
        phase_signal(Axis.WITHDRAWAL, "clear")
    for _, _, expiry, changed in rows:
        if owner.memory_paused:
            phase_signal(Axis.WITHDRAWAL, "paused")
        if changed:
            phase_signal(Axis.WITHDRAWAL, "superseded")
        if expiry <= now:
            phase_signal(Axis.WITHDRAWAL, "expired")
        # A generation change does not reveal the time of the withdrawal.
        phase_signal(Axis.LAG, int((now - expiry).total_seconds()) if expiry <= now else None)
    return frozenset(Surface(surface) for surface, _, _, _ in rows)


async def acknowledge(
    db: AsyncSession, ctx: DanteContext, h: Handle, *, idle: int, verified: Callable[[Handle], bool]
) -> bool:
    """A trusted recipient attestation for this copy only. No outbound call."""
    await require_interactive(db, ctx, idle, stop=True)
    owner = await locked(db, ctx)
    if h.surface is not Surface.EXTERNAL or (owner.account_ref, owner.self_person_ref) != (
        h.account,
        h.person,
    ):
        raise MemoryConflictError
    row = await _exact(db, h)
    if row is None:
        return False
    await require_interactive(db, ctx, idle, lock=True, stop=True)
    if verified(h) is not True:
        phase_signal(Axis.WITHDRAWAL, "conflict")
        raise MemoryConflictError
    return await _consume(db, h)


async def retire(
    db: AsyncSession,
    *,
    limit: int,
    drop: Callable[[Handle], None],
    instances: frozenset[UUID] = frozenset(),
    now: datetime | None = None,
) -> int:
    """Discard local material first. Rollback or worker death leaves retryable handles."""
    if type(limit) is not int or not 1 <= limit <= 512:
        raise ValueError("invalid cleanup batch")
    stale = or_(
        Copy.generation != Owner.memory_generation,
        Owner.memory_paused.is_(True),
        Copy.expires_at <= (now if now is not None else func.statement_timestamp()),
    )
    query = (
        select(Copy.account_ref, Copy.self_person_ref, Copy.copy_ref)
        .join(
            Owner,
            and_(
                Owner.account_ref == Copy.account_ref, Owner.self_person_ref == Copy.self_person_ref
            ),
        )
        .where(
            or_(
                Copy.surface == Surface.EXPORT.value,
                and_(Copy.surface == Surface.PREPARATION.value, Copy.recipient_ref.in_(instances)),
            ),
            stale,
        )
        .order_by(Copy.surface, Copy.expires_at, Copy.copy_ref)
        .limit(limit)
    )
    retired = (
        delete(Copy)
        .where(tuple_(Copy.account_ref, Copy.self_person_ref, Copy.copy_ref).in_(query))
        .returning(Copy)
        .execution_options(synchronize_session=False)
    )
    rows = (await db.scalars(retired)).all()
    for row in rows:
        drop(Handle.from_row(row))
    return len(rows)


@asynccontextmanager
async def running(
    factory: async_sessionmaker[AsyncSession], *, consumers: dict[UUID, Callable[[Handle], None]]
) -> AsyncIterator[None]:
    """No client polling. One bounded batch per transaction and no network calls."""
    instances = frozenset(consumers)

    def drop(h: Handle) -> None:
        if h.surface is Surface.PREPARATION:
            consumers[h.recipient](h)

    async def work() -> None:
        while True:
            count = 0
            try:
                async with factory.begin() as db:
                    count = await retire(db, limit=64, drop=drop, instances=instances)
            except SQLAlchemyError:
                phase_signal(Axis.WITHDRAWAL, "unavailable")
                logging.getLogger(__name__).warning("memory.cleanup.unavailable")
            await asyncio.sleep(0 if count == 64 else 5)

    task = asyncio.create_task(work())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


@dataclass(frozen=True, slots=True, repr=False)
class ExportField:
    target: UUID
    series: str | None
    dimension: str
    value: str | int
    unit: str
    zone: str
    origin: str
    recorded: datetime
    since: datetime
    until: datetime | None


async def prepare(
    db: AsyncSession,
    ctx: DanteContext,
    *,
    idle: int,
    policy: UUID,
    until: datetime,
    clock: Callable[[], datetime],
    current: Callable[[UUID], bool],
) -> Handle:
    """Synthetic self-export rehearsal. Stage only a locator, never a payload."""
    await require_interactive(db, ctx, idle)
    owner = await locked(db, ctx)
    if current(policy) is not True:
        raise MemoryConflictError
    await require_interactive(db, ctx, idle, lock=True)
    return await register(
        db,
        (owner.account_ref, owner.self_person_ref),
        owner.memory_generation,
        Surface.EXPORT,
        owner.self_person_ref,
        policy,
        until,
        clock(),
    )


async def deliver(
    db: AsyncSession,
    ctx: DanteContext,
    h: Handle,
    *,
    idle: int,
    clock: Callable[[], datetime],
    current: Callable[[UUID], bool],
    page_limit: int,
) -> tuple[ExportField, ...]:
    """Read only current ordinary preference fields for the self. No file or provider."""
    from . import targets
    from .rules import expiry, resolve

    await require_interactive(db, ctx, idle)
    owner = await locked(db, ctx)
    if (
        type(page_limit) is not int
        or page_limit < 1
        or h.surface is not Surface.EXPORT
        or (owner.account_ref, owner.self_person_ref) != (h.account, h.person)
        or h.recipient != owner.self_person_ref
        or owner.memory_paused
        or h.generation != owner.memory_generation
        or current(h.policy) is not True
    ):
        raise MemoryConflictError
    row = await _exact(db, h)
    at = clock()
    if not row or at >= h.until:
        raise MemoryConflictError
    output = []
    after: targets.Key | None = None
    basis: bytes | None = None
    valid_until = min(h.until, expiry(at, ctx.effective_zone_id))
    for _ in range(page_limit):
        if current(h.policy) is not True or not at <= clock() < valid_until:
            raise MemoryConflictError
        items, boundary, material = await targets.inventory(db, owner, at, after, "")
        if basis is not None and basis != material:
            raise MemoryConflictError
        basis = material
        if after is not None:
            if not items or items[0][:2] != after:
                raise MemoryConflictError
            items = items[1:]
        if boundary is not None:
            valid_until = min(valid_until, boundary)
        keys = [(ref, kind) for ref, kind, _, retired in items[:25] if not retired]
        grouped = targets.by_subject(await targets.fields(db, owner, keys, at))
        for ref, kind in keys:
            active = resolve(grouped.get((ref, kind), []), at, at)
            for field in (active.minutes, active.period):
                if not field or field.disposition != "SET":
                    continue
                value = field.minutes if field.minutes is not None else field.period
                if value is None:
                    raise MemoryConflictError
                output.append(
                    ExportField(
                        ref,
                        kind,
                        field.dimension,
                        value,
                        "min" if field.minutes is not None else "period",
                        field.zone_id,
                        field.origin,
                        field.confirmed_at,
                        field.since_at,
                        field.ends_at,
                    )
                )
        if len(items) <= 25:
            break
        after = items[24][0], items[24][1]
    else:
        raise MemoryConflictError
    await require_interactive(db, ctx, idle, lock=True)
    if current(h.policy) is not True or not at <= clock() < valid_until:
        raise MemoryConflictError
    async with db.begin_nested():
        if not await _consume(db, h):
            raise MemoryConflictError
        if current(h.policy) is not True or not at <= clock() < valid_until:
            raise MemoryConflictError
    return tuple(output)
