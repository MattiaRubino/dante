"""Private management independent of the original conversation."""

from datetime import UTC, datetime
from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.dependencies import get_auth_service
from dante.context.contracts import DanteContext
from dante.context.dependencies import require_mutating_dante_context
from dante.modules.chat.access import require_interactive
from dante.platform.http.problem import ProblemError

from .evidence import explanations
from .owner import MemoryConflictError, MemoryResult, apply, inventory, locked, selected_rules
from .rules import MemoryChange, expiry, layers, resolve

router = APIRouter(prefix="/api/v1/memory", tags=["memory"])
Context = Annotated[DanteContext, Depends(require_mutating_dante_context)]


class MemoryCursor(BaseModel):
    model_config = ConfigDict(extra="forbid")
    after: UUID
    revision: UUID | None
    generation: int
    week_end: datetime


class MemoryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cursor: MemoryCursor | None = None


class MemoryField(BaseModel):
    dimension: Literal["minutes", "period"]
    weekly: bool
    minutes: int | None
    period: Literal["morning", "afternoon", "evening"] | None
    masked: bool
    zone: str
    since: datetime
    until: datetime | None
    recorded: datetime
    origin: Literal["CHAT", "LEGACY", "SETTINGS"]
    source_available: bool
    effective: bool


class MemoryEntry(BaseModel):
    target: UUID
    name: str
    retired: bool
    fields: list[MemoryField]


class MemoryPage(BaseModel):
    revision: UUID | None
    generation: int
    paused: bool
    zone: str
    week_end: datetime
    entries: list[MemoryEntry]
    more: MemoryCursor | None


def conflict() -> ProblemError:
    return ProblemError(
        status=409,
        code="memory.conflict",
        category="memory",
        title="Memory changed",
        detail="Read the current inventory before deciding again.",
    )


def factory(request: Request) -> async_sessionmaker[AsyncSession]:
    return cast(
        async_sessionmaker[AsyncSession], request.app.state.database_runtime.session_factory
    )


async def page(db: AsyncSession, ctx: DanteContext, q: MemoryQuery, now: datetime) -> MemoryPage:
    owner = await locked(db, ctx)
    zone = ctx.effective_zone_id
    week = expiry(now, zone)
    cursor = q.cursor
    if cursor and (
        (cursor.revision, cursor.generation, cursor.week_end)
        != (owner.memory_revision, owner.memory_generation, week)
        or not await inventory(db, owner, now, target=cursor.after)
    ):
        raise MemoryConflictError
    targets = await inventory(db, owner, now, after=cursor.after if cursor else None, limit=26)
    rows = await selected_rules(db, owner, [t[0] for t in targets[:25]], now, inspect=True)
    links = await explanations(db, ctx, rows)
    entries = []
    for ref, name, retired in targets[:25]:
        fields = []
        relevant = [row for row in rows if row.target_ref == ref]
        use = resolve(relevant, now, now)
        for _, r in sorted(layers(relevant, now, now).items()):
            fields.append(
                MemoryField.model_validate(
                    {
                        "dimension": r.dimension,
                        "weekly": r.weekly,
                        "minutes": r.minutes,
                        "period": r.period,
                        "masked": r.disposition == "MASK",
                        "zone": r.zone_id,
                        "since": r.since_at,
                        "until": r.ends_at,
                        "recorded": r.confirmed_at,
                        "origin": r.origin,
                        "source_available": r.field_ref in links,
                        "effective": not retired
                        and not owner.memory_paused
                        and r in (use.minutes, use.period),
                    }
                )
            )
        entries.append(MemoryEntry(target=ref, name=name, retired=retired, fields=fields))
    more = (
        MemoryCursor(
            after=targets[24][0],
            generation=owner.memory_generation,
            revision=owner.memory_revision,
            week_end=week,
        )
        if len(targets) > 25
        else None
    )
    return MemoryPage(
        revision=owner.memory_revision,
        generation=owner.memory_generation,
        paused=owner.memory_paused is True,
        zone=zone,
        week_end=week,
        entries=entries,
        more=more,
    )


@router.post("/list", operation_id="memoryList")
async def listing(q: MemoryQuery, request: Request, ctx: Context) -> MemoryPage:
    idle = get_auth_service(request).session_idle_seconds
    try:
        async with factory(request).begin() as db:
            await require_interactive(db, ctx, idle)
            await locked(db, ctx)
            result = await page(db, ctx, q, datetime.now(UTC))
            await require_interactive(db, ctx, idle, lock=True)
            return result
    except MemoryConflictError:
        raise conflict() from None


@router.post("/change", operation_id="memoryApply")
async def change(q: MemoryChange, request: Request, ctx: Context) -> MemoryResult:
    idle = get_auth_service(request).session_idle_seconds
    try:
        async with factory(request).begin() as db:
            await require_interactive(db, ctx, idle)
            await locked(db, ctx)
            await require_interactive(db, ctx, idle, lock=True)
            result = await apply(db, ctx, q, datetime.now(UTC))
            await require_interactive(db, ctx, idle, lock=True)
            return result
    except MemoryConflictError:
        raise conflict() from None
