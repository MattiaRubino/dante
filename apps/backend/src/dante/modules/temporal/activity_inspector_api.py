"""Self-scoped post-create Activity metadata and removal."""

from __future__ import annotations

import asyncio
import hashlib
import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from dante.context.contracts import DanteContext
from dante.context.dependencies import require_dante_context, require_mutating_dante_context
from dante.modules.temporal.authoring import planned_session_name
from dante.modules.temporal.home_read_plan import prepare_home_read
from dante.platform.database.references import NativeRef
from dante.platform.http.problem import ProblemError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/temporal/activities", tags=["temporal"])
ReadContext = Annotated[DanteContext, Depends(require_dante_context)]
WriteContext = Annotated[DanteContext, Depends(require_mutating_dante_context)]


class ActivityProfileResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activity_ref: UUID
    title: str
    description: str | None
    location: str | None
    color_code: str | None
    revision: int


class ActivityProfileChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=0)
    title: str = Field(min_length=1, max_length=300)
    description: str | None = None
    location: str | None = None
    color_code: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")


class ActivitySessionAttemptImpact(BaseModel):
    session_ref: UUID
    planned_schedule_ref: UUID | None
    timing_material_state_ref: UUID
    status: str


class ActivitySessionImpactResponse(BaseModel):
    activity_ref: UUID
    fingerprint: str
    recording_fingerprint: str
    attempts: list[ActivitySessionAttemptImpact]


_SESSION_IMPACT = text("""
    WITH owned AS MATERIALIZED (
        SELECT activity_ref
          FROM dante.get_self_activity_profile(:actor,:activity)
    )
    SELECT sessions.session_ref,
           sessions.timing_material_state_ref,
           dante.get_self_session_planned_schedule(:actor, sessions.session_ref)
               AS planned_schedule_ref,
           CASE WHEN sessions.ended_at IS NOT NULL THEN 'conclusa'
                WHEN runtime.paused THEN 'in pausa'
                ELSE 'in corso'
           END AS status
      FROM owned
      JOIN LATERAL dante.list_self_subject_sessions(:actor,owned.activity_ref)
           AS sessions ON true
      LEFT JOIN LATERAL dante.get_self_session_runtime_metrics(
          :actor,sessions.session_ref,sessions.timing_material_state_ref
      ) AS runtime ON true
     ORDER BY sessions.session_ref
""")


@router.get(
    "/{activity_ref}/session-impact",
    response_model=ActivitySessionImpactResponse,
    operation_id="temporal_get_self_activity_session_impact",
)
async def get_self_activity_session_impact(
    activity_ref: UUID,
    context: ReadContext,
    request: Request,
    response: Response,
) -> ActivitySessionImpactResponse:
    """Authoritative attempt snapshot for a future Keep/Delete/Cancel admission.

    This read does not authorize mutations: the write must verify the token
    again inside its transaction against the same owner-scoped Session rows.
    """
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await prepare_home_read(session)
            owner = await session.scalar(
                text("SELECT activity_ref FROM dante.get_self_activity_profile(:actor,:activity)"),
                {"actor": context.self_person_ref, "activity": activity_ref},
            )
            if owner is None:
                raise ProblemError(
                    status=404,
                    code="temporal.activity_profile.not_found",
                    category="not_found",
                    title="Activity unavailable",
                    detail="Activity unavailable in self scope.",
                )
            rows = (
                (
                    await session.execute(
                        _SESSION_IMPACT,
                        {"actor": context.self_person_ref, "activity": activity_ref},
                    )
                )
                .mappings()
                .all()
            )
            recording_fingerprint = await session.scalar(
                text("SELECT dante.get_self_activity_recording_impact_hash(:actor,:activity)"),
                {"actor": context.self_person_ref, "activity": activity_ref},
            )
    except SQLAlchemyError as exc:
        raise _unavailable() from exc
    attempts = [ActivitySessionAttemptImpact.model_validate(dict(row)) for row in rows]
    digest = hashlib.sha256(
        ";".join(
            f"{row.session_ref}:{row.timing_material_state_ref}:{row.status}" for row in attempts
        ).encode("utf-8")
    ).hexdigest()
    return ActivitySessionImpactResponse(
        activity_ref=activity_ref,
        fingerprint=digest,
        recording_fingerprint=recording_fingerprint,
        attempts=attempts,
    )


class ActivityRetirementCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)


class ActivityRetirementResponse(BaseModel):
    activity_ref: UUID
    replayed: bool


def _problem(exc: DBAPIError) -> ProblemError:
    constraint = getattr(getattr(getattr(exc, "orig", None), "diag", None), "constraint_name", None)
    if constraint == "activity_profile_unavailable":
        return ProblemError(
            status=404,
            code="temporal.activity_profile.not_found",
            category="not_found",
            title="Activity unavailable",
            detail="Activity unavailable in self scope.",
        )
    if constraint == "activity_profile_active_session":
        return ProblemError(
            status=409,
            code="temporal.activity_profile.active_session",
            category="conflict",
            title="Session active",
            detail="End the active Session before deleting the Activity.",
        )
    if constraint == "activity_profile_recorded_truth":
        return ProblemError(
            status=409,
            code="temporal.activity_profile.recorded_truth",
            category="conflict",
            title="Historical Activity",
            detail="Correct the factual record: it cannot be deleted.",
        )
    if constraint in ("activity_profile_stale", "activity_profile_operation_reused"):
        return ProblemError(
            status=409,
            code="temporal.activity_profile.conflict",
            category="conflict",
            title="Activity changed",
            detail="Refresh and retry the Activity change.",
        )
    if constraint == "activity_profile_invalid":
        return ProblemError(
            status=422,
            code="temporal.activity_profile.invalid",
            category="validation",
            title="Invalid Activity",
            detail="Check the edited Activity fields.",
        )
    return _unavailable()


def _unavailable() -> ProblemError:
    return ProblemError(
        status=503,
        code="temporal.activity_profile.unavailable",
        category="service",
        title="Activity unavailable",
        detail="The Activity operation could not be completed.",
        retryable=True,
    )


class ActivitySessionAttemptDeleteCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_session_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


@router.delete(
    "/{activity_ref}/session-attempts/{session_ref}",
    status_code=204,
    operation_id="temporal_delete_self_activity_session_attempt",
)
async def delete_self_activity_session_attempt(
    activity_ref: UUID,
    session_ref: UUID,
    body: ActivitySessionAttemptDeleteCommand,
    context: WriteContext,
    request: Request,
    response: Response,
) -> None:
    """Remove exactly one owned factual attempt after a fresh impact read."""
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
            await session.scalar(
                text("""
                    SELECT dante.delete_self_activity_session_attempt(
                        :actor,:activity,:session,:fingerprint
                    )
                """),
                {
                    "actor": context.self_person_ref,
                    "activity": activity_ref,
                    "session": session_ref,
                    "fingerprint": body.expected_session_fingerprint,
                },
            )
    except DBAPIError as exc:
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "activity_main_session_has_recorded_children":
            raise ProblemError(
                status=409,
                code="temporal.activity_session.children_recorded",
                category="conflict",
                title="Recorded internal Sessions remain",
                detail="Delete recorded internal Sessions before the main Session.",
            ) from exc
        if constraint in (
            "activity_lifecycle_unavailable",
            "activity_lifecycle_session_unavailable",
        ):
            raise ProblemError(
                status=404,
                code="temporal.activity_session.not_found",
                category="not_found",
                title="Session unavailable",
                detail="Session unavailable in this Activity.",
            ) from exc
        if (
            constraint == "activity_lifecycle_stale"
            or getattr(exc.orig, "sqlstate", None) == "40001"
        ):
            raise ProblemError(
                status=409,
                code="temporal.activity_session.conflict",
                category="conflict",
                title="Session changed",
                detail="Refresh the recorded Sessions before deleting.",
            ) from exc
        raise _unavailable() from exc
    except SQLAlchemyError as exc:
        raise _unavailable() from exc


@router.get(
    "/{activity_ref}/profile",
    response_model=ActivityProfileResponse,
    operation_id="temporal_get_self_activity_profile",
)
async def get_self_activity_profile(
    activity_ref: UUID,
    context: ReadContext,
    request: Request,
    response: Response,
) -> ActivityProfileResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.get_self_activity_profile(:actor,:activity)"),
                        {"actor": context.self_person_ref, "activity": NativeRef(activity_ref)},
                    )
                )
                .mappings()
                .one_or_none()
            )
    except SQLAlchemyError as exc:
        raise _unavailable() from exc
    if row is None:
        raise ProblemError(
            status=404,
            code="temporal.activity_profile.not_found",
            category="not_found",
            title="Activity unavailable",
            detail="Activity unavailable in self scope.",
        )
    return ActivityProfileResponse(
        **{key: row[key] for key in ActivityProfileResponse.model_fields}
    )


@router.put(
    "/{activity_ref}/profile",
    response_model=ActivityProfileResponse,
    operation_id="temporal_revise_self_activity_profile",
)
async def revise_self_activity_profile(
    activity_ref: UUID,
    body: ActivityProfileChange,
    context: WriteContext,
    request: Request,
    response: Response,
) -> ActivityProfileResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.revise_self_activity_profile("
                            ":actor,:activity,:operation,:revision,:title,:description,:location,:color)"
                        ),
                        {
                            "actor": context.self_person_ref,
                            "activity": NativeRef(activity_ref),
                            "operation": body.operation_id,
                            "revision": body.expected_revision,
                            "title": body.title.strip(),
                            "description": body.description.strip() or None
                            if body.description
                            else None,
                            "location": body.location.strip() or None if body.location else None,
                            "color": body.color_code.upper() if body.color_code else None,
                        },
                    )
                )
                .mappings()
                .one()
            )
    except DBAPIError as exc:
        raise _problem(exc) from exc
    except SQLAlchemyError as exc:
        raise _unavailable() from exc
    return ActivityProfileResponse(
        **{key: row[key] for key in ActivityProfileResponse.model_fields}
    )


@router.post(
    "/{activity_ref}/retire",
    response_model=ActivityRetirementResponse,
    operation_id="temporal_retire_self_activity",
)
async def retire_self_activity(
    activity_ref: UUID,
    body: ActivityRetirementCommand,
    context: WriteContext,
    request: Request,
    response: Response,
) -> ActivityRetirementResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            replayed = await session.scalar(
                text("SELECT dante.retire_self_activity(:actor,:activity,:operation)"),
                {
                    "actor": context.self_person_ref,
                    "activity": NativeRef(activity_ref),
                    "operation": body.operation_id,
                },
            )
    except DBAPIError as exc:
        raise _problem(exc) from exc
    except SQLAlchemyError as exc:
        raise _unavailable() from exc
    return ActivityRetirementResponse(activity_ref=activity_ref, replayed=bool(replayed))


class ActivityHardDeleteCommand(BaseModel):
    """One confirmed, irreversible lifecycle delete with an attempts CAS token."""

    model_config = ConfigDict(extra="forbid")
    expected_session_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")


class ActivityHardDeleteResponse(BaseModel):
    activity_ref: UUID
    deleted_rows: int


@router.delete(
    "/{activity_ref}",
    response_model=ActivityHardDeleteResponse,
    operation_id="temporal_delete_self_activity_hard",
)
async def delete_self_activity_hard(
    activity_ref: UUID,
    body: ActivityHardDeleteCommand,
    context: WriteContext,
    request: Request,
    response: Response,
) -> ActivityHardDeleteResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        for attempt in range(3):
            try:
                async with (
                    request.app.state.database_runtime.session_factory() as session,
                    session.begin(),
                ):
                    await session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
                    deleted = await session.scalar(
                        text(
                            "SELECT dante.delete_self_activity_hard(:actor,:activity,:fingerprint)"
                        ),
                        {
                            "actor": context.self_person_ref,
                            "activity": activity_ref,
                            "fingerprint": body.expected_session_fingerprint,
                        },
                    )
                break
            except DBAPIError as exc:
                if getattr(exc.orig, "sqlstate", None) != "40001" or attempt == 2:
                    raise
                # The transaction rolled back. Recheck the original CAS token
                # in a fresh transaction; genuine stale state remains a 409.
                await asyncio.sleep(0.025 * (2**attempt))
    except DBAPIError as exc:
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "activity_lifecycle_unavailable":
            raise ProblemError(
                status=404,
                code="temporal.activity_lifecycle.not_found",
                category="not_found",
                title="Activity unavailable",
                detail="L'attività non è più disponibile.",
            ) from exc
        if constraint in {"activity_lifecycle_stale", "activity_lifecycle_named_unavailable"}:
            raise ProblemError(
                status=409,
                code="temporal.activity_lifecycle.stale",
                category="conflict",
                title="Session state changed",
                detail="Le Sessioni sono cambiate: ricarica prima di confermare.",
            ) from exc
        if constraint == "activity_lifecycle_recurring_scope_required":
            raise ProblemError(
                status=409,
                code="temporal.activity_lifecycle.recurring_scope_required",
                category="conflict",
                title="Recurring Activity scope required",
                detail="Questa attività appartiene a una ricorrenza. Scegli l'istanza o la serie nella modifica della ricorrenza.",
            ) from exc
        # Keep the public 503 generic; log only safe database diagnostics.
        # This distinguishes an unmapped constraint from permission or SQL
        # defects without leaking SQL parameters, Activity identity or titles.
        logger.error(
            "activity.hard_delete.unexpected_db_error sqlstate=%s constraint=%s",
            getattr(exc.orig, "sqlstate", None),
            constraint,
        )
        raise _unavailable() from exc
    except SQLAlchemyError as exc:
        logger.error(
            "activity.hard_delete.unexpected_sqlalchemy_error type=%s",
            type(exc).__name__,
        )
        raise _unavailable() from exc
    return ActivityHardDeleteResponse(activity_ref=activity_ref, deleted_rows=deleted or 0)


class PlannedSessionNameChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_name: str | None = Field(default=None, max_length=300)
    name: str | None = Field(default=None, max_length=300)


class PlannedSessionNameResponse(BaseModel):
    schedule_ref: UUID
    display_name: str | None
    replayed: bool


@router.put(
    "/{activity_ref}/planned-sessions/{schedule_ref}/name",
    response_model=PlannedSessionNameResponse,
    operation_id="temporal_revise_self_planned_session_name",
)
async def revise_self_planned_session_name(
    activity_ref: UUID,
    schedule_ref: UUID,
    body: PlannedSessionNameChange,
    context: WriteContext,
    request: Request,
    response: Response,
) -> PlannedSessionNameResponse:
    response.headers["Cache-Control"] = "no-store"
    if body.name is not None and (body.name != body.name.strip() or not body.name):
        raise ProblemError(
            status=422,
            code="temporal.activity_planned_name.invalid",
            category="validation",
            title="Invalid planned Session name",
            detail="The planned Session name must be trimmed or omitted.",
        )
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            name = body.name
            if name is None:
                order = await session.scalar(
                    text("""
                    SELECT presentation_order
                      FROM dante.get_self_activity_schedule_roles(
                          :actor, CAST(ARRAY[:activity] AS uuid[]))
                     WHERE role_code='planned' AND schedule_ref=:schedule
                    """),
                    {
                        "actor": context.self_person_ref,
                        "activity": NativeRef(activity_ref),
                        "schedule": schedule_ref,
                    },
                )
                if order is not None:
                    name = planned_session_name(None, order)
            row = (
                (
                    await session.execute(
                        text("""
                SELECT * FROM dante.revise_self_planned_session_name(
                    :actor,:activity,:schedule,:expected,:name)
            """),
                        {
                            "actor": context.self_person_ref,
                            "activity": NativeRef(activity_ref),
                            "schedule": schedule_ref,
                            "expected": body.expected_name,
                            "name": name,
                        },
                    )
                )
                .mappings()
                .one()
            )
    except DBAPIError as exc:
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "activity_planned_name_unavailable":
            raise ProblemError(
                status=404,
                code="temporal.activity_planned_name.not_found",
                category="not_found",
                title="Planned Session unavailable",
                detail="No such planned Session belongs to this Activity.",
            ) from exc
        if constraint == "activity_planned_name_stale":
            raise ProblemError(
                status=409,
                code="temporal.activity_planned_name.stale",
                category="conflict",
                title="Planned Session changed",
                detail="Reload the current planned Session before renaming.",
            ) from exc
        raise _problem(exc) from exc
    except SQLAlchemyError as exc:
        raise _unavailable() from exc
    return PlannedSessionNameResponse(**row)
