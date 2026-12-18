"""Read-only product inbox derived from accepted owner/runtime state.

The inbox has no independent truth or generic resolution mutation. Each item
routes to its owning vertical: B10 Reconciliation or B10 Actual realization.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Annotated, Any, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import SQLAlchemyError

from dante.context.contracts import DanteContext
from dante.context.dependencies import require_dante_context
from dante.modules.temporal.decomposition_api import ActivityScheduleResponse
from dante.modules.temporal.home_read_plan import prepare_home_read
from dante.modules.temporal.objective_windows import PLACED
from dante.modules.temporal.session_panel_api import _bounds
from dante.platform.http.problem import ProblemError
from dante.platform.time import InvalidTimeZoneError, validate_iana_timezone

router = APIRouter(prefix="/api/v1/temporal", tags=["temporal"])
Context = Annotated[DanteContext, Depends(require_dante_context)]
ResolutionReason = Literal["reconciliation_open", "realization_review", "session_unstarted"]
ResolutionAction = Literal["open_reconciliation", "record_realization"]


class ResolutionQueueItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: ResolutionReason
    subject_kind: Literal["activity", "event", "occurrence"]
    subject_ref: UUID
    title: str
    summary: str
    effective_at: datetime
    reconciliation_ref: UUID | None
    outcome_ref: UUID | None
    purpose_code: str
    session_ref: UUID | None
    session_timing_material_state_ref: UUID | None
    actions: list[ResolutionAction]
    planned_schedule_ref: UUID | None = None


class ResolutionQueueResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ResolutionQueueItem]
    count: int


def _item(row: RowMapping) -> ResolutionQueueItem:
    values = dict(row)  # SQLAlchemy RowMapping -> ordinary validated payload.
    reason = values["reason_code"]
    if reason == "reconciliation_open":
        return ResolutionQueueItem(
            **values,
            summary="An accepted Outcome has an open reconciliation decision.",
            actions=["open_reconciliation"],
        )
    if reason == "realization_review":
        return ResolutionQueueItem(
            **values,
            summary=(
                "A past planned interval needs an explicit Reality decision."
                if values["purpose_code"] == "activity.policy.past_unstarted"
                else "The requested Reality review is ready."
            ),
            actions=["record_realization"],
        )
    raise ValueError("Unsupported resolution queue reason.")


_UNSTARTED_INPUT = text("""
    SELECT owner.*,
           COALESCE((
               SELECT jsonb_agg(jsonb_build_object(
                   'planned_schedule_ref',
                   dante.get_self_session_planned_schedule(:actor,attempt.session_ref),
                   'ended_at', attempt.ended_at
               ))
                 FROM dante.list_self_subject_sessions(:actor,owner.activity_ref) AS attempt
           ),'[]'::jsonb) AS historical_attempts
      FROM dante.list_self_session_panel_inputs(:actor) AS owner
""")


def _unstarted_session_items(
    records: list[Any], now: datetime, zone_id: str
) -> list[ResolutionQueueItem]:
    """Derive never-started review without inventing execution facts.

    Before the first main Play, expired plans need review. While a main
    Session is open (including pause), review is suspended. A real main
    Stop makes unresolved named children reviewable immediately, even before
    the plan ends. Without a real main Stop the accepted plan must have ended.
    No missing timing is converted into explicit non-performance.
    """
    zone = ZoneInfo(zone_id)
    result: list[ResolutionQueueItem] = []
    for owner in records:
        schedules = [ActivityScheduleResponse.model_validate(row) for row in owner["schedules"]]
        intervals = [schedule for schedule in schedules if schedule.role_code == "interval"]
        if not intervals:
            intervals = [
                schedule for schedule in schedules if schedule.role_code in {None, "envelope"}
            ]
        bounds = [_bounds(schedule, zone) for schedule in intervals]
        plan_expired = bool(bounds) and all(
            bound is not None and bound[1] <= now for bound in bounds
        )
        plan_ended_at = (
            max(bound[1] for bound in bounds if bound is not None) if plan_expired else None
        )
        history = owner["historical_attempts"]
        main_enabled = owner["mode_code"] in {"live", "record_and_live"}
        main_attempts = [attempt for attempt in history if attempt["planned_schedule_ref"] is None]
        if main_enabled and any(attempt.get("ended_at") is None for attempt in main_attempts):
            # Play/Pause is an open real Session. No "mai avviata" notices
            # while children can still be started under their active main.
            continue
        stopped_at = [
            datetime.fromisoformat(str(attempt["ended_at"]))
            for attempt in main_attempts
            if attempt.get("ended_at") is not None
        ]
        stopped_at = [value for value in stopped_at if value <= now]
        last_main_stop = max(stopped_at) if main_enabled and stopped_at else None
        effective_at = last_main_stop or plan_ended_at
        if effective_at is None:
            continue
        attempted = {
            UUID(str(attempt["planned_schedule_ref"]))
            if attempt["planned_schedule_ref"] is not None
            else None
            for attempt in history
        }
        candidates: list[tuple[UUID | None, str]] = []
        if main_enabled and not main_attempts and plan_ended_at is not None:
            candidates.append((None, "Sessione attività"))
        candidates.extend(
            (schedule.schedule_ref, schedule.display_name or "Sessione interna")
            for schedule in schedules
            if schedule.role_code == "planned"
        )
        for planned_ref, name in candidates:
            if planned_ref in attempted:
                continue
            result.append(
                ResolutionQueueItem(
                    reason_code="session_unstarted",
                    subject_kind="activity",
                    subject_ref=UUID(str(owner["activity_ref"])),
                    title=str(owner["title"]),
                    summary=f"{name} · non registrata",
                    effective_at=effective_at,
                    reconciliation_ref=None,
                    outcome_ref=None,
                    purpose_code="activity.session.unstarted",
                    session_ref=None,
                    session_timing_material_state_ref=None,
                    planned_schedule_ref=planned_ref,
                    actions=[],
                )
            )
    return result


@router.get(
    "/resolution-queue",
    response_model=ResolutionQueueResponse,
    operation_id="temporal_list_resolution_queue",
)
async def list_resolution_queue(request: Request, context: Context) -> ResolutionQueueResponse:
    """Derived current product work, never inferred failure from time passage.

    A past planned Activity without execution may enter Reality review only
    under explicit review/auto policy, or Objective review when an Objective
    awaits assessment. A separately typed read-only item shows every enabled
    Unstarted Sessions after plan expiry or real main Stop; no child
    is inferred complete just because its main has an execution history.
    Absence of Actual never means that the subject did not happen.
    """
    try:
        async with (
            request.app.state.database_runtime.session_factory() as session,
            session.begin(),
        ):
            await prepare_home_read(session)
            rows = (
                (
                    await session.execute(
                        text(
                            "SELECT queue.* FROM dante.list_self_resolution_queue("
                            ":self_person_ref,:effective_zone_id) AS queue "
                            "WHERE queue.reason_code <> 'objective_review' AND (queue.subject_kind <> 'activity' OR NOT EXISTS ("
                            "SELECT 1 FROM dante.activity_intention AS activity "
                            "WHERE activity.activity_ref=queue.subject_ref "
                            "AND activity.self_person_ref=:self_person_ref "
                            "AND activity.retired_at IS NOT NULL))"
                        ),
                        {
                            "self_person_ref": context.self_person_ref,
                            "effective_zone_id": context.effective_zone_id,
                        },
                    )
                )
                .mappings()
                .all()
            )
            items = [_item(row) for row in rows]
            session_inputs = (
                (await session.execute(_UNSTARTED_INPUT, {"actor": context.self_person_ref}))
                .mappings()
                .all()
            )
            items.extend(
                _unstarted_session_items(
                    list(session_inputs), datetime.now(UTC), context.effective_zone_id
                )
            )
            marks = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.list_self_session_not_performed(:actor)"),
                        {"actor": context.self_person_ref},
                    )
                )
                .mappings()
                .all()
            )
            resolved = {
                (str(mark["activity_ref"]), str(mark["planned_schedule_ref"])) for mark in marks
            }
            items = [
                item
                for item in items
                if item.reason_code != "session_unstarted"
                or (str(item.subject_ref), str(item.planned_schedule_ref)) not in resolved
            ]
            items.sort(key=lambda item: item.effective_at, reverse=True)
    except (SQLAlchemyError, ValueError) as exc:
        raise ProblemError(
            status=503,
            code="temporal.resolution_queue.unavailable",
            category="service",
            title="Resolution queue unavailable",
            detail="The canonical resolution queue could not be read.",
            retryable=True,
        ) from exc

    return ResolutionQueueResponse(items=items, count=len(items))


# B14 Home rail: independent history and pending Objective work, not B10 inbox.
class FinishedWorkItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_kind: Literal["activity", "event"]
    subject_ref: UUID
    title: str
    session_ref: UUID | None
    started_at: datetime | None
    ended_at: datetime
    record_kind: Literal["session_ended", "realization_occurred"]


class ObjectiveWorkItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective_ref: UUID
    subject_kind: Literal["activity", "event", "occurrence"]
    subject_ref: UUID
    subject_title: str
    schedule_ref: UUID
    view_date: date
    label: str
    result_kind: Literal["boolean", "quantity", "qualitative", "range"]
    presentation_order: int
    draft_revision: int | None
    draft_updated_at: datetime | None


class ChronologyCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schedule_ref: UUID
    end_local_at: datetime
    view_date: date


class ChronologyCandidatePage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ChronologyCandidate]
    next_end_local_at: datetime | None
    next_schedule_ref: UUID | None


_OBJECTIVE_WORK = text(
    PLACED  # noqa: S608 - fixed placement query, all inputs are bound
    + """
    , latest AS (
        SELECT DISTINCT ON (kind,ref) *
          FROM placed
         WHERE end_key IS NOT NULL
         ORDER BY kind,ref,coalesce(instant_end,timezone(CAST(:zone AS text), end_key)) DESC,
                  schedule_ref DESC
    )
    SELECT obj.objective_ref,l.kind AS subject_kind,l.ref AS subject_ref,
           l.title AS subject_title,l.schedule_ref,
           (l.end_key - interval '1 microsecond')::date AS view_date,
           obj.label,obj.result_kind,obj.presentation_order,
           draft.revision AS draft_revision,draft.updated_at AS draft_updated_at
      FROM latest l
     CROSS JOIN LATERAL dante.list_self_temporal_objectives(:actor,l.kind,l.ref) obj
      LEFT JOIN dante.list_self_objective_input_drafts(:actor) draft
        ON draft.objective_ref=obj.objective_ref
     WHERE coalesce(l.instant_end,timezone(CAST(:zone AS text),l.end_key)) <= :now
       AND obj.observation_ref IS NULL
       AND coalesce(obj.unit_code,'') NOT LIKE '@dante/v1/session/%'
     ORDER BY l.end_key DESC,l.ref,obj.presentation_order,obj.objective_ref
     LIMIT :limit OFFSET :offset
"""
)

_CHRONOLOGY_CANDIDATES = text(
    PLACED  # noqa: S608 - fixed placement query, all inputs are bound
    + """
    SELECT schedule_ref, end_key AS end_local_at,
           (end_key - interval '1 microsecond')::date AS view_date
      FROM placed
     WHERE end_key IS NOT NULL AND end_key <= :now_local
       AND (CAST(:before_end AS timestamp) IS NULL OR
            (end_key,schedule_ref) < (CAST(:before_end AS timestamp),CAST(:before_ref AS uuid)))
     ORDER BY end_key DESC,schedule_ref DESC
     LIMIT :batch
"""
)


@router.get(
    "/home/chronology-candidates",
    response_model=ChronologyCandidatePage,
    operation_id="temporal_list_home_chronology_candidates",
)
async def list_home_chronology_candidates(
    request: Request,
    context: Context,
    response: Response,
    before_end_local_at: datetime | None = None,
    before_schedule_ref: UUID | None = None,
    limit: int = 40,
    view_zone_id: Annotated[str | None, Query(include_in_schema=False)] = None,
) -> ChronologyCandidatePage:
    response.headers["Cache-Control"] = "no-store"
    if (
        not 1 <= limit <= 100
        or (before_end_local_at is None) != (before_schedule_ref is None)
        or (before_end_local_at is not None and before_end_local_at.tzinfo is not None)
    ):
        raise ProblemError(
            status=422,
            code="temporal.home.invalid_chronology_cursor",
            category="validation",
            title="Invalid chronology cursor",
            detail="Richiedi una pagina valida dello storico.",
        )
    try:
        if view_zone_id is not None:
            validate_iana_timezone(view_zone_id)
        zone_id = view_zone_id or context.effective_zone_id
    except InvalidTimeZoneError as exc:
        raise ProblemError(
            status=400,
            code="temporal.home.invalid_chronology_zone",
            category="validation",
            title="Invalid chronology viewing timezone",
            detail="Scegli un fuso orario valido.",
        ) from exc
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            rows = (
                (
                    await session.execute(
                        _CHRONOLOGY_CANDIDATES,
                        {
                            "actor": context.self_person_ref,
                            "zone": zone_id,
                            "now_local": datetime.now(ZoneInfo(zone_id)).replace(tzinfo=None),
                            "before_end": before_end_local_at,
                            "before_ref": before_schedule_ref,
                            "batch": limit + 1,
                        },
                    )
                )
                .mappings()
                .all()
            )
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.home.chronology_unavailable",
            category="service",
            title="Chronology unavailable",
            detail="Cronologia non disponibile.",
            retryable=True,
        ) from exc
    items = [ChronologyCandidate.model_validate(dict(row)) for row in rows[:limit]]
    last = items[-1] if len(rows) > limit else None
    return ChronologyCandidatePage(
        items=items,
        next_end_local_at=last.end_local_at if last else None,
        next_schedule_ref=last.schedule_ref if last else None,
    )


@router.get(
    "/home/finished-work",
    response_model=list[FinishedWorkItem],
    operation_id="temporal_list_home_finished_work",
)
async def list_home_finished_work(
    request: Request,
    context: Context,
    response: Response,
    limit: int = 40,
) -> list[FinishedWorkItem]:
    response.headers["Cache-Control"] = "no-store"
    if not 1 <= limit <= 100:
        raise ProblemError(
            status=422,
            code="temporal.home.invalid_limit",
            category="validation",
            title="Invalid limit",
            detail="Richiedi da 1 a 100 elementi.",
        )
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            rows = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.list_self_home_finished_work(:actor,:limit)"),
                        {"actor": context.self_person_ref, "limit": limit},
                    )
                )
                .mappings()
                .all()
            )
            return [FinishedWorkItem.model_validate(dict(row)) for row in rows]
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.home.finished_unavailable",
            category="service",
            title="Finished work unavailable",
            detail="Storico conclusi non disponibile.",
            retryable=True,
        ) from exc


@router.get(
    "/home/objective-work",
    response_model=list[ObjectiveWorkItem],
    operation_id="temporal_list_home_objective_work",
)
async def list_home_objective_work(
    request: Request,
    context: Context,
    response: Response,
    limit: int = 40,
    offset: int = 0,
) -> list[ObjectiveWorkItem]:
    response.headers["Cache-Control"] = "no-store"
    if not 1 <= limit <= 100 or offset < 0:
        raise ProblemError(
            status=422,
            code="temporal.home.invalid_limit",
            category="validation",
            title="Invalid limit",
            detail="Richiedi da 1 a 100 Obiettivi.",
        )
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await prepare_home_read(session)
            rows = (
                (
                    await session.execute(
                        _OBJECTIVE_WORK,
                        {
                            "actor": context.self_person_ref,
                            "zone": context.effective_zone_id,
                            "now": datetime.now(UTC),
                            "limit": limit,
                            "offset": offset,
                        },
                    )
                )
                .mappings()
                .all()
            )
            return [ObjectiveWorkItem.model_validate(dict(row)) for row in rows]
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.home.objectives_unavailable",
            category="service",
            title="Objective work unavailable",
            detail="Obiettivi da valutare non disponibili.",
            retryable=True,
        ) from exc
