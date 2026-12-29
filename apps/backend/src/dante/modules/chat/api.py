"""Authenticated same-origin chat API. Keep text, titles and search terms out of URLs."""

from typing import Annotated, cast
from uuid import UUID, uuid7

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.dependencies import get_auth_service
from dante.context.contracts import DanteContext
from dante.context.dependencies import require_mutating_dante_context
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.memory.owner import chat_result
from dante.modules.watches.api import for_owner
from dante.platform.config.settings import Environment
from dante.platform.database.runtime import commit_outcome_unknown, writable_primary
from dante.platform.http.problem import ProblemError

from . import presentation
from .access import private_read, require_interactive
from .contracts import (
    ChatChange,
    ChatLibrary,
    ChatOutcomeQuery,
    ChatOutcomeV1,
    ChatPage,
    ChatQuery,
    ChatReceipt,
    ChatSend,
    ChatWindow,
    PresentationV1,
    problem,
)
from .diagnostics import Signal, record
from .history import change, library, outcome, window
from .ledger import recover
from .move_receipt import publish_requested
from .service import admit, complete, replay_committed

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])
Context = Annotated[DanteContext, Depends(require_mutating_dante_context)]


def sessions(request: Request) -> async_sessionmaker[AsyncSession]:
    return cast(
        async_sessionmaker[AsyncSession], request.app.state.database_runtime.session_factory
    )


@router.post("/library", operation_id="chatLibrary")
async def search_chat(q: ChatQuery, request: Request, ctx: Context) -> ChatLibrary:
    async with sessions(request).begin() as db:
        idle = get_auth_service(request).session_idle_seconds
        async with private_read(db, ctx, idle, uuid7(), ReadOperation.LIBRARY):
            return await library(db, ctx.principal.account_ref, q)


def _outcome_enabled(request: Request) -> bool:
    return request.app.state.settings.env in {Environment.LOCAL, Environment.UAT, Environment.DEV}


def _advertise_outcome(request: Request, response: Response) -> None:
    if _outcome_enabled(request):
        response.headers["X-Dante-Chat-Outcome"] = "1"
        response.headers["X-Dante-Move-Current"] = "1"


@router.post("/outcome", operation_id="chatTurnOutcome", response_model_exclude_unset=True)
async def read_outcome(q: ChatOutcomeQuery, request: Request, ctx: Context) -> ChatOutcomeV1:
    if not _outcome_enabled(request):
        raise problem("missing", 404)
    async with sessions(request).begin() as db:
        idle = get_auth_service(request).session_idle_seconds
        async with private_read(db, ctx, idle, uuid7(), ReadOperation.RECEIPT):
            return await outcome(
                db,
                ctx.principal.account_ref,
                q,
                person=ctx.self_person_ref,
                viewer_zone=ctx.effective_zone_id,
                authority=getattr(request.app.state, "watch_authority", None),
            )


def _surface(request: Request) -> UUID | None:
    if not request.scope.get("headers"):
        return None
    raw = request.headers.get("X-Dante-Chat-Surface")
    if not raw or not _outcome_enabled(request):
        return None
    try:
        return UUID(raw)
    except ValueError as exc:
        raise problem("conflict") from exc


@router.post("/presented", operation_id="chatViewPresented", status_code=204)
async def presented(q: PresentationV1, request: Request, ctx: Context) -> Response:
    if not _outcome_enabled(request):
        raise problem("missing", 404)
    if _surface(request) != q.surface_ref:
        raise problem("conflict")
    async with sessions(request).begin() as db:
        await presentation.acknowledge(db, ctx, get_auth_service(request).session_idle_seconds, q)
    return Response(status_code=204)


@router.post(
    "/window",
    operation_id="chatWindow",
    dependencies=[Depends(_advertise_outcome)],
    response_model_exclude_unset=True,
)
async def read_chat(q: ChatWindow, request: Request, ctx: Context) -> ChatPage:
    async with sessions(request).begin() as db:
        idle = get_auth_service(request).session_idle_seconds
        async with private_read(db, ctx, idle, uuid7(), ReadOperation.HISTORY):
            await recover(db, ctx.principal.account_ref)
            return await window(
                db,
                ctx.principal.account_ref,
                q,
                session=ctx.principal.auth_session_ref,
                ctx=ctx,
                surface=_surface(request),
                idle=idle,
            )


@router.post("/change", operation_id="chatChange")
async def update_chat(q: ChatChange, request: Request, ctx: Context) -> ChatReceipt:
    async with sessions(request).begin() as db:
        idle = get_auth_service(request).session_idle_seconds
        await require_interactive(db, ctx, idle, stop=q.action == "stop")
        receipt = await change(db, ctx.principal.account_ref, q)
        await require_interactive(db, ctx, idle, lock=True, stop=q.action == "stop")
        return receipt


@router.post("/send", operation_id="chatSend")
async def send(
    q: ChatSend, request: Request, ctx: Context, tasks: BackgroundTasks, response: Response
) -> ChatReceipt:
    env = request.app.state.settings.env
    if env not in {Environment.LOCAL, Environment.UAT, Environment.DEV}:
        raise problem("disabled", 503)
    factory = sessions(request)
    notifications = for_owner(request, ctx)
    cadence = await notifications.cadence() if notifications else None
    idle = get_auth_service(request).session_idle_seconds
    # The second transaction can only read a committed receipt. Retrying
    # admission could execute a different or previously uncommitted command.
    uncertain: DBAPIError | None = None
    job = None
    for recovery in (False, True):
        ready_to_commit = False
        try:
            async with factory.begin() as db:
                if recovery:
                    if uncertain is not None and not await writable_primary(db):
                        raise uncertain
                    receipt = await replay_committed(db, ctx, q, idle)
                    # No new work on replay. A not-yet-dispatched original job
                    # survives only a proven commit of its own running turn.
                    if (
                        uncertain is None
                        or receipt.state != "running"
                        or job is None
                        or job.turn != receipt.turn
                    ):
                        job = None
                else:
                    receipt, job = await admit(
                        db,
                        ctx.principal,
                        q,
                        idle,
                        identity=ctx,
                        watch_cadence=cadence,
                        notices_available=notifications is not None,
                        surface=_surface(request),
                        require_display=_outcome_enabled(request),
                    )
                memory_sync = (
                    receipt.state == "completed"
                    and receipt.turn is not None
                    and not receipt.timeline_changed
                    and await chat_result(
                        db, ctx.principal.account_ref, ctx.self_person_ref, receipt.turn
                    )
                )
                ready_to_commit = True
            break
        except ProblemError as exc:
            if uncertain is not None and exc.code == "chat.conflict":
                # Missing proof after a disconnect is not a definitive refusal.
                raise uncertain from None
            raise
        except DBAPIError as exc:
            if uncertain is not None:
                raise
            if not recovery and ready_to_commit and commit_outcome_unknown(exc):
                uncertain = exc
                continue
            if getattr(exc.orig, "sqlstate", None) not in {"40001", "40P01"}:
                raise
            if recovery:
                raise problem("conflict") from exc
    if memory_sync:
        response.headers["X-Dante-Chat-Sync"] = "memory"
    if receipt.timeline_changed:
        record(Signal.CHANGE_RECEIPT)
        if notifications is not None and receipt.turn is not None:
            await publish_requested(factory, ctx, notifications.idle, receipt.turn)
    if job:
        tasks.add_task(complete, factory, job)
    return receipt
