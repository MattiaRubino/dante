"""Separate private notification and suggestion APIs for the authenticated owner."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from dante.auth.dependencies import get_auth_service
from dante.context.contracts import DanteContext
from dante.context.dependencies import require_mutating_dante_context
from dante.modules.chat import move_receipt
from dante.modules.chat.contracts import ChatOutcomeQuery
from dante.modules.intelligence.application.attention import Origin as SuggestionOrigin
from dante.platform.config.settings import Environment
from dante.platform.http.problem import ProblemError
from dante.platform.time import resolve_local_time

from .authority import WorkError
from .commands import Control, Receipt
from .panel import CheckResult, Item, Offer, Panel
from .runtime import WatchRuntime
from .suggestions import SuggestionPage, Suggestions

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])
Context = Annotated[DanteContext, Depends(require_mutating_dante_context)]


class NotificationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NotificationQuery(NotificationInput):
    section: Literal["notifications", "monitoring", "history"]
    before: UUID | None = None
    offers_before: UUID | None = None
    moves_before: UUID | None = None


class NotificationPage(BaseModel):
    moves: list[move_receipt.MoveCard] = Field(default_factory=list)
    more_moves: UUID | None = None
    items: list[Item]
    offers: list[Offer]
    more: UUID | None
    more_offers: UUID | None


class ConfirmWatch(NotificationInput):
    id: UUID
    request: UUID
    clause: UUID


class WatchTarget(NotificationInput):
    ref: UUID


class StopWatch(WatchTarget):
    request: UUID
    revision: int = Field(gt=0, strict=True)


class ReviseWatch(StopWatch):
    local_deadline: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}$")


def _problem(reason: str, status: int) -> ProblemError:
    return ProblemError(
        status=status,
        code="watch." + reason,
        category="watch",
        title="Notification unavailable",
        detail="Check the current watch state.",
    )


@contextmanager
def _boundary() -> Iterator[None]:
    try:
        yield
    except WorkError as exc:
        reason = str(exc)
        if reason == "missing":
            raise _problem("missing", 404) from None
        if reason in {
            "condition_unverified",
            "revision_conflict",
            "capacity",
            "terminal",
            "no_future_check",
            "invalid_deadline",
            "intent_conflict",
        }:
            raise _problem(reason, 409) from None
        raise _problem("unavailable", 503) from None


def for_owner(request: Request, ctx: DanteContext) -> Panel | None:
    runtime = cast(WatchRuntime | None, getattr(request.app.state, "watch_authority", None))
    if runtime is None or request.app.state.settings.env not in {
        Environment.LOCAL,
        Environment.UAT,
        Environment.DEV,
    }:
        return None
    return Panel(
        request.app.state.database_runtime.session_factory,
        runtime,
        ctx,
        get_auth_service(request).session_idle_seconds,
    )


def _require(request: Request, ctx: Context) -> Panel:
    panel = for_owner(request, ctx)
    if panel is None:
        raise _problem("unavailable", 503)
    return panel


OwnerPanel = Annotated[Panel, Depends(_require)]


@router.post("/list", operation_id="notificationList")
async def listing(q: NotificationQuery, request: Request, ctx: Context) -> NotificationPage:
    service = for_owner(request, ctx)
    if service is None:
        return NotificationPage(items=[], offers=[], more=None, more_offers=None)
    with _boundary():
        moves: tuple[move_receipt.MoveCard, ...] = ()
        if q.section == "notifications":
            await move_receipt.recover(service.factory, ctx, service.idle)
            async with service.factory.begin() as db:
                moves = await move_receipt.cards(db, ctx, service.idle, before=q.moves_before)
        watches = await service.inventory(before=q.before, section=q.section, limit=21)
        offers: list[Offer] = []
        cursor = None
        if q.section == "monitoring":
            offers, cursor = await service.offers(q.offers_before)
        return NotificationPage(
            moves=list(moves[:20]),
            more_moves=moves[19].ref if len(moves) > 20 else None,
            items=[w for w in watches[:20] if q.section != "notifications" or w.card is not None],
            offers=offers,
            more=watches[19].ref if len(watches) > 20 else None,
            more_offers=cursor,
        )


@router.post("/confirm", operation_id="notificationConfirm")
async def confirm(q: ConfirmWatch, service: OwnerPanel) -> Receipt:
    with _boundary():
        return await service.confirm(ChatOutcomeQuery(id=q.id, request=q.request), q.clause)


@router.post("/stop", operation_id="notificationStop")
async def stop(q: StopWatch, service: OwnerPanel) -> Receipt:
    with _boundary():
        return await service.control(q.request, Control(q.ref, q.revision))


@router.post("/revise", operation_id="notificationRevise")
async def revise(q: ReviseWatch, service: OwnerPanel) -> Receipt:
    with _boundary():
        item = await service.read(q.ref)
        try:
            deadline = resolve_local_time(datetime.fromisoformat(q.local_deadline), item.zone)
        except ValueError, OverflowError:
            raise _problem("invalid_deadline", 422) from None
        return await service.control(q.request, Control(q.ref, q.revision, deadline))


@router.post("/refresh", operation_id="notificationRefresh")
async def refresh(q: WatchTarget, service: OwnerPanel) -> CheckResult:
    with _boundary():
        return await service.refresh(q.ref)


class OpenNotification(WatchTarget):
    card: UUID


class NotificationBadge(BaseModel):
    unread: int = Field(ge=0)


async def _badge(service: Panel) -> NotificationBadge:
    await move_receipt.recover(service.factory, service.ctx, service.idle)
    async with service.factory.begin() as db:
        count = await move_receipt.unread(db, service.ctx, service.idle)
    return NotificationBadge(unread=count + await service.unread())


@router.post("/open-move", operation_id="notificationMoveOpen")
async def open_move(q: WatchTarget, service: OwnerPanel) -> NotificationBadge:
    with _boundary():
        async with service.factory.begin() as db:
            if not await move_receipt.cards(db, service.ctx, service.idle, open_ref=q.ref):
                raise WorkError("missing")
        return await _badge(service)


@router.post("/badge", operation_id="notificationBadge")
async def badge(request: Request, ctx: Context) -> NotificationBadge:
    with _boundary():
        service = for_owner(request, ctx)
        return await _badge(service) if service else NotificationBadge(unread=0)


@router.post("/open", operation_id="notificationOpen")
async def opened(q: OpenNotification, service: OwnerPanel) -> NotificationBadge:
    with _boundary():
        await service.opened(q.ref, q.card)
        return await _badge(service)


suggestion_router = APIRouter(prefix="/api/v1/suggestions", tags=["suggestions"])


type SuggestionSubject = Literal["courses", "interests"]


class SuggestionTopic(NotificationInput):
    topic: SuggestionSubject
    version: UUID | None
    policy_ref: UUID | None
    origins: list[SuggestionOrigin] = Field(max_length=3)


class SuggestionResponse(NotificationInput):
    topic: SuggestionSubject
    ref: UUID
    version: UUID
    action: Literal["dismiss", "later"]
    local_until: str | None = Field(
        default=None, pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}$"
    )


def _instance(panel: Panel, topic: SuggestionSubject) -> Suggestions | None:
    runtime = panel.policy
    if not isinstance(runtime, WatchRuntime) or not any(
        f.owner == panel.owner for f in runtime.grants
    ):
        return None
    return runtime.interests if topic == "interests" else runtime.suggestions


def _suggestions(panel: Panel, topic: SuggestionSubject) -> Suggestions:
    service = _instance(panel, topic)
    if service is None:
        raise _problem("unavailable", 503)
    return service


@suggestion_router.post("/visit", operation_id="suggestionVisit")
async def suggestion_list(
    request: Request, ctx: Context, topic: SuggestionSubject
) -> SuggestionPage:
    service = for_owner(request, ctx)
    if service is None or _instance(service, topic) is None:
        return SuggestionPage(None, None, (), ())
    return await suggestion_visit(service, topic)


@suggestion_router.post("/preferences", operation_id="suggestionPreferences")
async def suggestion_preferences(
    request: Request, ctx: Context, topic: SuggestionSubject
) -> SuggestionPage:
    service = for_owner(request, ctx)
    if service is None or _instance(service, topic) is None:
        return SuggestionPage(None, None, (), ())
    with _boundary():
        return await _suggestions(service, topic).preferences(service)


async def suggestion_visit(
    service: OwnerPanel, topic: SuggestionSubject = "courses"
) -> SuggestionPage:
    # Only the explicit visit can present cards. Badge and watch listing never call it.
    with _boundary():
        return await _suggestions(service, topic).visit(service)


@suggestion_router.post("/topic", operation_id="suggestionTopicChange", status_code=204)
async def suggestion_topic(q: SuggestionTopic, service: OwnerPanel) -> None:
    with _boundary():
        await _suggestions(service, q.topic).switch(
            service, q.version, frozenset(q.origins), q.policy_ref
        )


@suggestion_router.post("/respond", operation_id="suggestionRespond", status_code=204)
async def suggestion_respond(q: SuggestionResponse, service: OwnerPanel) -> None:
    with _boundary():
        await _suggestions(service, q.topic).respond(
            service, q.ref, q.version, q.action, q.local_until
        )
