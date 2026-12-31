"""Private management independent of the original conversation."""

from base64 import b64decode, urlsafe_b64encode
from datetime import UTC, datetime
from hashlib import sha256
from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.dependencies import get_auth_service
from dante.context.contracts import DanteContext
from dante.context.dependencies import require_mutating_dante_context
from dante.modules.chat.access import require_interactive
from dante.platform.credential_material import credential_material
from dante.platform.http.problem import ProblemError

from . import declarations as personal
from . import health_permission, period_choices
from . import targets as subjects
from .evidence import explanations
from .owner import (
    MemoryConflictError,
    MemoryResult,
    apply,
    locked,
    settings_receipt,
)
from .rules import Band, MemoryChange, SeriesKind, expiry, snapshot

router = APIRouter(prefix="/api/v1/memory", tags=["memory"])
Context = Annotated[DanteContext, Depends(require_mutating_dante_context)]


def _cursor(
    after: subjects.Key,
    ctx: DanteContext,
    revision: UUID | None,
    generation: int,
    week: datetime,
    boundary: datetime | None,
    material: bytes,
    search: str,
) -> str:
    # A position, never a capability. Authenticate and recheck inventory on
    # every page. Bind the fixed sort order, owner, scope and view to this cut.
    stamp = "|".join(
        map(
            str,
            (
                "memory-target-asc-v6",
                material.hex(),
                after,
                ctx.principal.account_ref,
                ctx.principal.auth_session_ref,
                ctx.self_person_ref,
                revision,
                generation,
                ctx.effective_zone_id,
                week.isoformat(),
                boundary.astimezone(UTC).isoformat() if boundary else None,
                search,
            ),
        )
    )
    return urlsafe_b64encode(
        after[0].bytes
        + bytes([subjects.KINDS.index(after[1])])
        + sha256(stamp.encode()).digest()[:31]
    ).decode("ascii")


class MemoryQuery(BaseModel):
    scope: Literal["chat", "personal"] = "personal"
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    cursor: str | None = Field(default=None, min_length=64, max_length=64)
    search: str = Field(default="", max_length=120, pattern=r"^[^\x00]*$")

    @field_validator("search")
    @classmethod
    def validate_search(cls, value: str) -> str:
        if credential_material(value):
            raise ValueError("invalid_search")
        return value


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
    pending: bool = False


class Exclusion(BaseModel):
    band: Band
    recorded: datetime
    origin: Literal["CHAT"] = "CHAT"


class MemoryEntry(BaseModel):
    target: UUID
    series: SeriesKind | None = Field(default=None, exclude_if=lambda value: value is None)
    name: str
    retired: bool
    fields: list[MemoryField]
    exclusions: list[Exclusion] = Field(default_factory=list)


class MemoryPage(BaseModel):
    revision: UUID | None
    generation: int
    paused: bool
    chat_summaries: bool = False
    declarations: personal.DeclarationPage | None = None
    deductions: list[period_choices.PeriodSuggestion] = Field(default_factory=list)
    zone: str
    week_end: datetime
    entries: list[MemoryEntry]
    more: str | None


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
    if q.scope == "chat":
        if q.cursor is not None or q.search:
            raise MemoryConflictError
        await db.refresh(owner, ["chat_summaries"])
        return MemoryPage(
            revision=owner.memory_revision,
            generation=owner.memory_generation,
            paused=owner.memory_paused is True,
            chat_summaries=owner.chat_summaries is True,
            zone=zone,
            week_end=week,
            entries=[],
            more=None,
        )
    search = " ".join(q.search.lower().split())
    after: subjects.Key | None = None
    if q.cursor is not None:
        try:
            token = b64decode(q.cursor, altchars=b"-_", validate=True)
            after = UUID(bytes=token[:16]), subjects.KINDS[token[16]]
        except ValueError, IndexError:
            raise MemoryConflictError from None
    targets, boundary, material = await subjects.inventory(db, owner, now, after, search)
    if after is not None:
        if (
            not targets
            or targets[0][:2] != after
            or q.cursor
            != _cursor(
                after,
                ctx,
                owner.memory_revision,
                owner.memory_generation,
                week,
                boundary,
                material,
                search,
            )
        ):
            raise MemoryConflictError
        targets = targets[1:]
    rows = await subjects.fields(db, owner, [(t[0], t[1]) for t in targets[:25]], now)
    grouped = subjects.by_subject(rows)
    visible = {
        (ref, series): snapshot(grouped.get((ref, series), []), now)
        for ref, series, _, _ in targets[:25]
    }
    # Trace only visible fields. Earlier versions and constraints are not
    # candidates for the optional adoption source on a profile card.
    tracked = [row for group in visible.values() for row in group.fields if row.origin == "CHAT"]
    links = await explanations(db, ctx, tracked) if tracked else set()
    entries = []
    for ref, series, name, retired in targets[:25]:
        display = visible[(ref, series)]
        use = display.effective
        fields = [
            MemoryField.model_validate(
                {
                    "dimension": r.dimension,
                    "weekly": r.weekly,
                    "minutes": r.minutes,
                    "period": r.period,
                    "masked": r.disposition == "MASK",
                    "zone": r.zone_id,
                    "since": r.since_at,
                    "pending": r.since_at > now,
                    "until": r.ends_at,
                    "recorded": r.confirmed_at,
                    "origin": r.origin,
                    "source_available": r.field_ref in links,
                    "effective": not retired
                    and not owner.memory_paused
                    and r in (use.minutes, use.period),
                }
            )
            for r in display.fields
        ]
        constraints = [
            Exclusion(band=band, recorded=rule.confirmed_at)
            for band, rule in display.excluded.items()
        ]
        entries.append(
            MemoryEntry(
                target=ref,
                series=series,
                name=name,
                retired=retired,
                fields=fields,
                exclusions=constraints,
            )
        )
    more = (
        _cursor(
            (targets[24][0], targets[24][1]),
            ctx,
            owner.memory_revision,
            owner.memory_generation,
            week,
            boundary,
            material,
            search,
        )
        if len(targets) > 25
        else None
    )
    return MemoryPage(
        declarations=None if after else await personal.inventory(db, owner),
        deductions=[] if after else await period_choices.suggestions(db, owner, now, zone),
        revision=owner.memory_revision,
        generation=owner.memory_generation,
        paused=owner.memory_paused is True,
        zone=zone,
        week_end=week,
        entries=entries,
        more=more,
    )


@router.post("/list", operation_id="memoryList")
async def listing(q: MemoryQuery, request: Request, response: Response, ctx: Context) -> MemoryPage:
    response.headers["Cache-Control"] = "no-store"
    idle = get_auth_service(request).session_idle_seconds
    try:
        async with factory(request).begin() as db:
            await require_interactive(db, ctx, idle)
            await locked(db, ctx)
            result = await page(db, ctx, q, datetime.now(UTC))
            await require_interactive(db, ctx, idle, lock=True)
            return result
    except MemoryConflictError, personal.InvalidDecisionError:
        raise conflict() from None


@router.post("/change", operation_id="memoryApply")
async def change(
    q: MemoryChange, request: Request, response: Response, ctx: Context
) -> MemoryResult:
    response.headers["Cache-Control"] = "no-store"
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


@router.post("/change/receipt", operation_id="memoryChangeReceipt")
async def read_change_receipt(
    q: MemoryChange, request: Request, response: Response, ctx: Context
) -> MemoryResult:
    response.headers["Cache-Control"] = "no-store"
    idle = get_auth_service(request).session_idle_seconds
    try:
        async with factory(request).begin() as db:
            await require_interactive(db, ctx, idle)
            result = await settings_receipt(db, ctx, q)
            await require_interactive(db, ctx, idle, lock=True)
            return result
    except MemoryConflictError:
        raise conflict() from None


@router.post("/health/permission/receipt", operation_id="healthPermissionReceipt")
async def read_permission_receipt(
    q: health_permission.HealthPermissionChoice, request: Request, response: Response, ctx: Context
) -> health_permission.HealthPermissionState:
    response.headers["Cache-Control"] = "no-store"
    idle = get_auth_service(request).session_idle_seconds
    try:
        async with factory(request).begin() as db:
            await require_interactive(db, ctx, idle)
            result = await health_permission.decision_receipt(db, ctx, q)
            await require_interactive(db, ctx, idle, lock=True)
            return result
    except MemoryConflictError:
        raise conflict() from None


class HealthPermissionQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purpose: Literal["health_proposals"]


@router.post("/health/permission", operation_id="healthPermissionRead")
async def health_permission_read(
    q: HealthPermissionQuery, request: Request, response: Response, ctx: Context
) -> health_permission.HealthPermissionState:
    response.headers["Cache-Control"] = "no-store"
    idle = get_auth_service(request).session_idle_seconds
    try:
        async with factory(request).begin() as db:
            await require_interactive(db, ctx, idle)
            result = await health_permission.state(db, ctx)
            await require_interactive(db, ctx, idle, lock=True)
            return result
    except MemoryConflictError:
        raise conflict() from None


@router.post("/health/permission/decide", operation_id="healthPermissionDecide")
async def health_permission_decide(
    q: health_permission.HealthPermissionChoice, request: Request, response: Response, ctx: Context
) -> health_permission.HealthPermissionState:
    response.headers["Cache-Control"] = "no-store"
    idle = get_auth_service(request).session_idle_seconds
    try:
        async with factory(request).begin() as db:
            await require_interactive(db, ctx, idle)
            await locked(db, ctx)
            await require_interactive(db, ctx, idle, lock=True)
            result = await health_permission.decide(db, ctx, q, datetime.now(UTC))
            await require_interactive(db, ctx, idle, lock=True)
            return result
    except MemoryConflictError:
        raise conflict() from None
