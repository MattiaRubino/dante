"""Shared Reality review policy and bounded Activity/Event Objectives."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal
from time import perf_counter
from typing import Annotated, Literal, Self
from uuid import UUID, uuid7

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.context.dependencies import require_dante_context, require_mutating_dante_context
from dante.modules.temporal.home_read_plan import prepare_home_read
from dante.modules.temporal.objective_measurements import (
    DURATION_UNIT,
    SESSION_MEASURE,
    validate_measurement,
)
from dante.modules.temporal.objective_windows import PLACED
from dante.platform.http.problem import ProblemError

router = APIRouter(prefix="/api/v1/temporal", tags=["temporal"])
logger = logging.getLogger(__name__)
Context = Annotated[DanteContext, Depends(require_dante_context)]
MutatingContext = Annotated[DanteContext, Depends(require_mutating_dante_context)]

RealitySubjectKind = Literal["activity", "event", "occurrence"]
ObjectiveSubjectKind = Literal["activity", "event", "occurrence"]
RealityMode = Literal["manual", "review_on_end", "auto_confirm_outcome"]
ObjectiveKind = Literal["boolean", "quantity", "qualitative", "range"]
ObjectiveVerificationMode = Literal["none", "review_on_end"]
ComparatorCode = Literal["eq", "gte", "lte", "between"]
AssessmentCode = Literal["satisfied", "partial", "not_satisfied", "unknown", "indeterminate"]


def _fingerprint(value: Mapping[str, object]) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()


def _subject_collection(kind: RealitySubjectKind) -> str:
    return {
        "activity": "activities",
        "event": "events",
        "occurrence": "occurrences",
    }[kind]


def _problem(exc: DBAPIError, *, noun: str) -> ProblemError:
    diagnostic = getattr(exc.orig, "diag", None)
    constraint = getattr(diagnostic, "constraint_name", None)
    if constraint in {
        "reality_review_policy_owner_unavailable",
        "temporal_objective_unavailable",
    }:
        return ProblemError(
            status=404,
            code=f"temporal.{noun}.unavailable",
            category="not_found",
            title=f"{noun.replace('_', ' ').title()} unavailable",
            detail="The requested subject is unavailable in this self scope.",
            retryable=False,
        )
    if constraint in {
        "reality_review_policy_operation_reused",
        "reality_review_policy_current_conflict",
        "temporal_objective_operation_reused",
        "temporal_objective_result_operation_reused",
        "temporal_objective_definition_operation_reused",
        "temporal_objective_definition_stale",
        "temporal_objective_definition_observation_incompatible",
        "temporal_objective_result_stale",
        "temporal_objective_series_operation_reused",
        "temporal_objective_series_stale",
        "temporal_objective_series_future_conflict",
        "temporal_objective_retirement_stale",
        "temporal_objective_retirement_recorded",
        "temporal_objective_recording_stale",
        "temporal_objective_recording_locked",
    }:
        return ProblemError(
            status=409,
            code=f"temporal.{noun}.conflict",
            category="conflict",
            title=f"{noun.replace('_', ' ').title()} conflict",
            detail="The command conflicts with current canonical state.",
            retryable=False,
        )
    if constraint in {
        "reality_review_policy_invalid",
        "temporal_objective_invalid",
        "temporal_objective_shape_invalid",
        "temporal_objective_result_invalid",
        "temporal_objective_result_shape_invalid",
        "temporal_objective_definition_invalid",
        "temporal_objective_series_unsupported",
        "temporal_objective_result_correction_requires_fact",
        "temporal_objective_retirement_invalid",
        "temporal_objective_retirement_source_unsupported",
        "temporal_objective_recording_invalid",
    }:
        return ProblemError(
            status=422,
            code=f"temporal.{noun}.invalid",
            category="validation",
            title=f"Invalid {noun.replace('_', ' ')}",
            detail="The submitted command is outside the accepted product contract.",
            retryable=False,
        )
    return ProblemError(
        status=409,
        code=f"temporal.{noun}.persistence",
        category="conflict",
        title=f"{noun.replace('_', ' ').title()} rejected",
        detail="The command could not be persisted safely.",
        retryable=False,
    )


class RealityPolicyCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: str = Field(min_length=1, max_length=200)
    mode_code: RealityMode
    expected_state_ref: UUID | None = None


class RealityPolicyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject_kind: RealitySubjectKind
    subject_native_ref: UUID
    state_ref: UUID | None
    mode_code: RealityMode
    replayed: bool = False


_OPENS_AT = text(PLACED + "SELECT min(opens_at) FROM placed WHERE kind=:kind AND ref=:subject")  # noqa: S608 - fixed SQL fragments


def _invalid_measure(detail: str) -> ProblemError:
    return ProblemError(
        status=422,
        code="temporal.objective.measure",
        category="validation",
        title="Misura non valida",
        detail=detail,
    )


async def validate_session_sources(session: AsyncSession, actor: UUID, activity: UUID) -> None:
    slots = await session.scalars(
        text("""
    SELECT unit_code FROM dante.list_self_temporal_objectives(:actor,'activity',:activity)
    WHERE unit_code LIKE '@dante/v1/session/%'
    """),
        {"actor": actor, "activity": activity},
    )
    linked = {int(m[2]) for code in slots if (m := SESSION_MEASURE.fullmatch(code))}
    if not linked:
        return
    allowed = set(
        await session.scalars(
            text("""
        SELECT presentation_order FROM dante.get_self_activity_schedule_roles(
            :actor, CAST(ARRAY[:activity] AS uuid[])) WHERE role_code='planned'
        UNION ALL SELECT 0 FROM dante.get_self_activity_execution_policy(:actor,:activity)
            WHERE mode_code IN ('live','record_and_live')
        """),
            {"actor": actor, "activity": activity},
        )
    )
    if linked - allowed:
        raise _invalid_measure("Riassegna prima gli obiettivi collegati alla Sessione.")


_FUTURE_INPUT = text(
    PLACED  # noqa: S608 - fixed placement query
    + """
    SELECT EXISTS(
        SELECT 1 FROM (
            SELECT kind,ref FROM placed GROUP BY kind,ref HAVING min(opens_at)>CURRENT_TIMESTAMP
        ) future
        CROSS JOIN LATERAL dante.list_self_temporal_objectives(:actor,future.kind,future.ref) item
        WHERE item.objective_ref=:objective
    )
    """
)


async def _check_manual_input(
    session: AsyncSession, actor: UUID, zone: str, objective: UUID, value: Decimal | None
) -> None:
    unit = await session.scalar(
        text(
            "SELECT unit_code FROM dante.get_self_temporal_objective_definition(:actor,:objective)"
        ),
        {"actor": actor, "objective": objective},
    )
    if unit and SESSION_MEASURE.fullmatch(unit):
        raise _invalid_measure("Correggi la registrazione della Sessione associata.")
    if unit == DURATION_UNIT and (value is None or value < 0 or value != value.to_integral_value()):
        raise _invalid_measure("Inserisci una durata in secondi interi non negativi.")
    if await session.scalar(
        _FUTURE_INPUT,
        {
            "actor": actor,
            "zone": zone,
            "objective": objective,
        },
    ):
        raise _invalid_measure("Puoi registrare il risultato dall'inizio programmato.")


class _ObjectiveDefinitionFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: str = Field(min_length=1, max_length=200)
    label: str = Field(min_length=1, max_length=300)
    result_kind: ObjectiveKind
    comparator_code: ComparatorCode | None = None
    target_value: Decimal | None = None
    target_min: Decimal | None = None
    target_max: Decimal | None = None
    unit_code: str | None = Field(default=None, max_length=40)
    presentation_order: int = Field(ge=0, le=999)

    @model_validator(mode="after")
    def validate_shape(self) -> Self:
        # The materializer reserves this namespace for canonical Objective
        # template lineage. Public authoring must never forge its authority.
        if self.operation_id.startswith("b14:objective:"):
            raise ValueError("Objective materialization operation ids are reserved")
        if self.label != self.label.strip():
            raise ValueError("label must be trimmed")
        if self.unit_code is not None and (
            self.unit_code != self.unit_code.strip() or not self.unit_code
        ):
            raise ValueError("unit_code must be trimmed non-empty text")
        validate_measurement(
            self.unit_code,
            self.result_kind,
            self.comparator_code,
            self.target_value,
            self.target_min,
            self.target_max,
        )
        if self.result_kind in {"boolean", "qualitative"}:
            if any(
                value is not None
                for value in (
                    self.comparator_code,
                    self.target_value,
                    self.target_min,
                    self.target_max,
                    self.unit_code,
                )
            ):
                raise ValueError("boolean/qualitative Objective cannot carry a numeric target")
            return self
        if self.result_kind == "quantity":
            if (
                self.comparator_code not in {"eq", "gte", "lte"}
                or self.target_value is None
                or self.target_min is not None
                or self.target_max is not None
            ):
                raise ValueError("quantity Objective requires comparator and target_value")
            return self
        if (
            self.comparator_code != "between"
            or self.target_value is not None
            or self.target_min is None
            or self.target_max is None
            or self.target_min >= self.target_max
        ):
            raise ValueError("range Objective requires ordered target_min/target_max")
        return self


class ObjectiveCreateCommand(_ObjectiveDefinitionFields):
    """Creation defaults to no user-facing review; revised definitions may omit a change."""

    verification_mode: ObjectiveVerificationMode = "none"


class ObjectiveResponse(BaseModel):
    input_opens_at: datetime | None = None
    model_config = ConfigDict(extra="forbid")

    verification_mode: ObjectiveVerificationMode = "none"
    verification_revision: int = 0
    objective_ref: UUID
    label: str
    result_kind: ObjectiveKind
    comparator_code: ComparatorCode | None
    target_value: Decimal | None
    target_min: Decimal | None
    target_max: Decimal | None
    unit_code: str | None
    presentation_order: int
    observation_ref: UUID | None = None
    observed_boolean: bool | None = None
    observed_numeric: Decimal | None = None
    qualitative_code: str | None = None
    evaluation_state_ref: UUID | None = None
    assessment_code: AssessmentCode | None = None
    replayed: bool = False


class ObjectiveResultCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: str = Field(min_length=1, max_length=200)
    observed_boolean: bool | None = None
    observed_numeric: Decimal | None = None
    qualitative_code: str | None = Field(default=None, max_length=120)
    assessment_code: AssessmentCode | None = None


class ObjectiveDefinitionStateResponse(BaseModel):
    """Current user-visible definition of the SAME logical Objective."""

    model_config = ConfigDict(extra="forbid")
    verification_mode: ObjectiveVerificationMode = "none"
    verification_revision: int = 0
    objective_ref: UUID
    definition_revision: int
    label: str
    result_kind: ObjectiveKind
    comparator_code: ComparatorCode | None
    target_value: Decimal | None
    target_min: Decimal | None
    target_max: Decimal | None
    unit_code: str | None
    presentation_order: int
    evaluation_state_ref: UUID | None


class ObjectiveDefinitionReviseCommand(_ObjectiveDefinitionFields):
    expected_revision: int = Field(ge=0)
    verification_mode: ObjectiveVerificationMode | None = None
    expected_verification_revision: int | None = Field(default=None, ge=0)
    scope_code: Literal["only_this", "this_and_following"] = "only_this"
    expected_source_revision: int | None = Field(default=None, ge=0)
    expected_recurrence_state_ref: UUID | None = None


class ObjectiveSeriesStateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_native_ref: UUID
    occurrence_ref: UUID
    template_slot: int
    source_revision: int
    recurrence_state_ref: UUID | None


class ObjectiveDefinitionReviseResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    objective_ref: UUID
    definition_revision: int
    source_revision: int | None = None
    evaluation_state_ref: UUID | None
    assessment_code: AssessmentCode | None
    replayed: bool


class ObjectiveBatchRevision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective_ref: UUID
    change: ObjectiveDefinitionReviseCommand


class ObjectiveBatchRetirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective_ref: UUID
    operation_id: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=0)


class ObjectiveResultCorrectionCommand(ObjectiveResultCommand):
    expected_evaluation_state_ref: UUID


class ObjectiveRecordedResultDeletionCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_evaluation_state_ref: UUID


class ObjectiveRecordedResultDeletionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective_ref: UUID
    removed_observations: int


class ObjectiveBatchRecordingDeletion(ObjectiveRecordedResultDeletionCommand):
    objective_ref: UUID


class ObjectiveBatchCorrection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    objective_ref: UUID
    change: ObjectiveResultCorrectionCommand


class ActivityObjectiveBatchCommand(BaseModel):
    """One transaction for all Objective edits submitted by the Activity editor."""

    model_config = ConfigDict(extra="forbid")

    add: list[ObjectiveCreateCommand] = Field(default_factory=list, max_length=100)
    revise: list[ObjectiveBatchRevision] = Field(default_factory=list, max_length=100)
    retire: list[ObjectiveBatchRetirement] = Field(default_factory=list, max_length=100)

    delete_recordings: list[ObjectiveBatchRecordingDeletion] = Field(
        default_factory=list, max_length=100
    )
    corrections: list[ObjectiveBatchCorrection] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def distinct_targets(self) -> ActivityObjectiveBatchCommand:
        refs = [
            *(x.objective_ref for x in self.revise),
            *(x.objective_ref for x in self.retire),
            *(x.objective_ref for x in self.delete_recordings),
            *(x.objective_ref for x in self.corrections),
        ]
        if len(self.add) + len(refs) > 100:
            raise ValueError("At most 100 Objective edits are supported.")
        if len(refs) != len(set(refs)):
            raise ValueError("Only one edit per Objective is allowed.")
        operations = [
            *(item.operation_id for item in self.add),
            *(item.change.operation_id for item in self.revise),
            *(item.change.operation_id for item in self.corrections),
            *(item.operation_id for item in self.retire),
        ]
        if len(operations) != len(set(operations)):
            raise ValueError("Objective operations must have unique replay identifiers.")
        return self


class ObjectiveResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective_ref: UUID
    observation_ref: UUID
    evaluation_state_ref: UUID
    assessment_code: AssessmentCode
    replayed: bool = False


async def _reality_get(
    kind: RealitySubjectKind,
    subject_ref: UUID,
    context: Context,
    request: Request,
) -> RealityPolicyResponse:
    try:
        async with (
            request.app.state.database_runtime.session_factory() as session,
            session.begin(),
        ):
            row = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.get_self_reality_review_policy("
                            ":actor,:kind,:subject)"
                        ),
                        {
                            "actor": context.self_person_ref,
                            "kind": kind,
                            "subject": subject_ref,
                        },
                    )
                )
                .mappings()
                .one_or_none()
            )
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.reality_policy.unavailable",
            category="service",
            title="Reality policy unavailable",
            detail="The Reality policy could not be read safely.",
            retryable=True,
        ) from exc
    if row is None:
        raise ProblemError(
            status=404,
            code="temporal.reality_policy.unavailable",
            category="not_found",
            title="Reality policy unavailable",
            detail="The requested subject is unavailable in this self scope.",
            retryable=False,
        )
    return RealityPolicyResponse(
        subject_kind=kind,
        subject_native_ref=subject_ref,
        state_ref=row["state_ref"],
        mode_code=row["mode_code"],
    )


async def _reality_set(
    kind: RealitySubjectKind,
    subject_ref: UUID,
    payload: RealityPolicyCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> RealityPolicyResponse:
    intent = {
        "version": 1,
        "subject_kind": kind,
        "subject_native_ref": str(subject_ref),
        "mode_code": payload.mode_code,
        "expected_state_ref": (
            None if payload.expected_state_ref is None else str(payload.expected_state_ref)
        ),
    }
    try:
        async with (
            request.app.state.database_runtime.session_factory() as session,
            session.begin(),
        ):
            row = (
                (
                    await session.execute(
                        text("""
                        SELECT * FROM dante.set_self_reality_review_policy(
                            :actor,:operation,:fingerprint,:kind,:subject,
                            :state,:mode,:expected
                        )
                    """),
                        {
                            "actor": context.self_person_ref,
                            "operation": payload.operation_id,
                            "fingerprint": _fingerprint(intent),
                            "kind": kind,
                            "subject": subject_ref,
                            "state": uuid7(),
                            "mode": payload.mode_code,
                            "expected": payload.expected_state_ref,
                        },
                    )
                )
                .mappings()
                .one()
            )
    except DBAPIError as exc:
        raise _problem(exc, noun="reality_policy") from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.reality_policy.unavailable",
            category="service",
            title="Reality policy unavailable",
            detail="The Reality policy could not be persisted safely.",
            retryable=True,
        ) from exc
    response.status_code = 200 if row["replayed"] else 201
    response.headers["Cache-Control"] = "no-store"
    return RealityPolicyResponse(
        subject_kind=kind,
        subject_native_ref=subject_ref,
        state_ref=row["state_ref"],
        mode_code=row["mode_code"],
        replayed=bool(row["replayed"]),
    )


@router.get(
    "/activities/{subject_ref}/reality-policy",
    response_model=RealityPolicyResponse,
    operation_id="temporal_get_activity_reality_policy",
)
async def get_activity_reality_policy(
    subject_ref: UUID, context: Context, request: Request
) -> RealityPolicyResponse:
    return await _reality_get("activity", subject_ref, context, request)


@router.post(
    "/activities/{subject_ref}/reality-policy",
    response_model=RealityPolicyResponse,
    operation_id="temporal_set_activity_reality_policy",
)
async def set_activity_reality_policy(
    subject_ref: UUID,
    payload: RealityPolicyCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> RealityPolicyResponse:
    return await _reality_set("activity", subject_ref, payload, context, request, response)


@router.get(
    "/events/{subject_ref}/reality-policy",
    response_model=RealityPolicyResponse,
    operation_id="temporal_get_event_reality_policy",
)
async def get_event_reality_policy(
    subject_ref: UUID, context: Context, request: Request
) -> RealityPolicyResponse:
    return await _reality_get("event", subject_ref, context, request)


@router.post(
    "/events/{subject_ref}/reality-policy",
    response_model=RealityPolicyResponse,
    operation_id="temporal_set_event_reality_policy",
)
async def set_event_reality_policy(
    subject_ref: UUID,
    payload: RealityPolicyCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> RealityPolicyResponse:
    return await _reality_set("event", subject_ref, payload, context, request, response)


@router.get(
    "/occurrences/{subject_ref}/reality-policy",
    response_model=RealityPolicyResponse,
    operation_id="temporal_get_occurrence_reality_policy",
)
async def get_occurrence_reality_policy(
    subject_ref: UUID, context: Context, request: Request
) -> RealityPolicyResponse:
    return await _reality_get("occurrence", subject_ref, context, request)


@router.post(
    "/occurrences/{subject_ref}/reality-policy",
    response_model=RealityPolicyResponse,
    operation_id="temporal_set_occurrence_reality_policy",
)
async def set_occurrence_reality_policy(
    subject_ref: UUID,
    payload: RealityPolicyCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> RealityPolicyResponse:
    return await _reality_set("occurrence", subject_ref, payload, context, request, response)


def _objective_intent(
    payload: ObjectiveCreateCommand | ObjectiveDefinitionReviseCommand,
) -> dict[str, object]:
    """Retain prior fingerprints when optional verification was not supplied."""
    data: dict[str, object] = payload.model_dump(mode="json")
    if data.get("verification_mode") is None or (
        not isinstance(payload, ObjectiveDefinitionReviseCommand)
        and data.get("verification_mode") == "none"
    ):
        data.pop("verification_mode", None)
    if data.get("expected_verification_revision") is None:
        data.pop("expected_verification_revision", None)
    return data


async def _set_objective_verification_in_session(
    session: AsyncSession,
    *,
    actor: UUID,
    objective_ref: UUID,
    operation_id: str,
    verification_mode: ObjectiveVerificationMode,
    expected_revision: int,
) -> None:
    """A save's Objective and verification write share the same transaction."""
    verification_op = "verify:" + hashlib.sha256(operation_id.encode()).hexdigest()
    await session.execute(
        text(
            "SELECT * FROM dante.set_self_objective_verification("
            ":actor,:objective,:operation,:fingerprint,:expected,:mode)"
        ),
        {
            "actor": actor,
            "objective": objective_ref,
            "operation": verification_op,
            "fingerprint": _fingerprint(
                {
                    "objective_ref": str(objective_ref),
                    "operation_id": operation_id,
                    "expected_revision": expected_revision,
                    "verification_mode": verification_mode,
                }
            ),
            "expected": expected_revision,
            "mode": verification_mode,
        },
    )


async def _apply_series_verification_in_session(
    session: AsyncSession,
    *,
    actor: UUID,
    objective_ref: UUID,
    operation_id: str,
    verification_mode: ObjectiveVerificationMode,
) -> None:
    await session.execute(
        text(
            "SELECT dante.apply_self_objective_verification_series("
            ":actor,:objective,:operation,:mode)"
        ),
        {
            "actor": actor,
            "objective": objective_ref,
            "operation": operation_id,
            "mode": verification_mode,
        },
    )


async def _create_objective(
    kind: ObjectiveSubjectKind,
    subject_ref: UUID,
    payload: ObjectiveCreateCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveResponse:
    linked = SESSION_MEASURE.fullmatch(payload.unit_code or "")
    if linked and kind != "activity":
        raise _invalid_measure("Solo le Attività possono avere obiettivi di Sessione.")
    objective_ref = uuid7()
    intent = {
        "version": 1,
        "subject_kind": kind,
        "subject_native_ref": str(subject_ref),
        **_objective_intent(payload),
    }
    try:
        async with (
            request.app.state.database_runtime.session_factory() as session,
            session.begin(),
        ):
            row = (
                (
                    await session.execute(
                        text("""
                        SELECT * FROM dante.create_self_temporal_objective(
                            :actor,:operation,:fingerprint,:objective,:kind,:subject,
                            :label,:result_kind,:comparator,:target_value,:target_min,
                            :target_max,:unit,:presentation_order
                        )
                    """),
                        {
                            "actor": context.self_person_ref,
                            "operation": payload.operation_id,
                            "fingerprint": _fingerprint(intent),
                            "objective": objective_ref,
                            "kind": kind,
                            "subject": subject_ref,
                            "label": payload.label,
                            "result_kind": payload.result_kind,
                            "comparator": payload.comparator_code,
                            "target_value": payload.target_value,
                            "target_min": payload.target_min,
                            "target_max": payload.target_max,
                            "unit": payload.unit_code,
                            "presentation_order": payload.presentation_order,
                        },
                    )
                )
                .mappings()
                .one()
            )
            if payload.verification_mode != "none":
                await _set_objective_verification_in_session(
                    session,
                    actor=context.self_person_ref,
                    objective_ref=row["objective_ref"],
                    operation_id=payload.operation_id,
                    verification_mode=payload.verification_mode,
                    expected_revision=0,
                )
            state = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.get_self_objective_verification(:actor,:objective)"
                        ),
                        {"actor": context.self_person_ref, "objective": row["objective_ref"]},
                    )
                )
                .mappings()
                .one()
            )
            row = {
                **dict(row),
                "verification_mode": state["mode_code"],
                "verification_revision": state["verification_revision"],
            }
            if linked:
                await validate_session_sources(session, context.self_person_ref, subject_ref)
    except DBAPIError as exc:
        raise _problem(exc, noun="objective") from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective.unavailable",
            category="service",
            title="Objective unavailable",
            detail="The Objective could not be persisted safely.",
            retryable=True,
        ) from exc
    response.status_code = 200 if row["replayed"] else 201
    response.headers["Cache-Control"] = "no-store"
    return ObjectiveResponse(**dict(row))


async def _list_objectives(
    kind: ObjectiveSubjectKind,
    subject_ref: UUID,
    context: Context,
    request: Request,
) -> list[ObjectiveResponse]:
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
                            "SELECT item.*, mode.mode_code AS verification_mode, "
                            "mode.verification_revision "
                            "FROM dante.list_self_temporal_objectives("
                            ":actor,:kind,:subject) item "
                            "CROSS JOIN LATERAL dante.get_self_objective_verification("
                            ":actor,item.objective_ref) mode"
                        ),
                        {
                            "actor": context.self_person_ref,
                            "kind": kind,
                            "subject": subject_ref,
                        },
                    )
                )
                .mappings()
                .all()
            )
            opens_at = (
                await session.scalar(
                    _OPENS_AT,
                    {
                        "actor": context.self_person_ref,
                        "zone": context.effective_zone_id,
                        "kind": kind,
                        "subject": subject_ref,
                    },
                )
                if rows
                else None
            )
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective.unavailable",
            category="service",
            title="Objectives unavailable",
            detail="Objectives could not be read safely.",
            retryable=True,
        ) from exc
    return [ObjectiveResponse(**dict(row), input_opens_at=opens_at) for row in rows]


@router.post(
    "/activities/{subject_ref}/objectives",
    response_model=ObjectiveResponse,
    operation_id="temporal_create_activity_objective",
)
async def create_activity_objective(
    subject_ref: UUID,
    payload: ObjectiveCreateCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveResponse:
    return await _create_objective("activity", subject_ref, payload, context, request, response)


@router.get(
    "/activities/{subject_ref}/objectives",
    response_model=list[ObjectiveResponse],
    operation_id="temporal_list_activity_objectives",
)
async def list_activity_objectives(
    subject_ref: UUID, context: Context, request: Request
) -> list[ObjectiveResponse]:
    return await _list_objectives("activity", subject_ref, context, request)


async def apply_activity_objective_edits_in_session(
    session: AsyncSession,
    *,
    actor: UUID,
    subject_ref: UUID,
    payload: ActivityObjectiveBatchCommand,
    effective_zone_id: str,
) -> list[ObjectiveResponse]:
    """Apply all Objective changes in the caller's serializable transaction."""
    return await _apply_objective_edits_in_session(
        session,
        actor=actor,
        subject_ref=subject_ref,
        subject_kind="activity",
        payload=payload,
        effective_zone_id=effective_zone_id,
    )


async def apply_event_objective_edits_in_session(
    session: AsyncSession,
    *,
    actor: UUID,
    subject_ref: UUID,
    payload: ActivityObjectiveBatchCommand,
    effective_zone_id: str,
) -> list[ObjectiveResponse]:
    """Apply one-off Event Objective edits inside the enclosing Event Save.

    The caller owns the Event transaction and locks its aggregate before this
    method; a recurring Event source is refused even if the batch is empty.
    """
    if any(
        revision.change.scope_code != "only_this"
        or revision.change.expected_source_revision is not None
        or revision.change.expected_recurrence_state_ref is not None
        for revision in payload.revise
    ):
        raise ProblemError(
            status=422,
            code="temporal.event_edit.objective_scope",
            category="validation",
            title="Ambito obiettivo non valido",
            detail="Un Evento singolo non accetta modifiche di obiettivi della serie.",
        )
    recurrence = await session.execute(
        text("SELECT 1 FROM dante.get_self_event_recurrence(:actor,:source) LIMIT 1"),
        {"actor": actor, "source": subject_ref},
    )
    if recurrence.first() is not None:
        raise ProblemError(
            status=409,
            code="temporal.event_edit.recurring_source",
            category="conflict",
            title="Istanza ricorrente richiesta",
            detail="Seleziona un'istanza e il suo ambito di modifica.",
        )
    return await _apply_objective_edits_in_session(
        session,
        actor=actor,
        subject_ref=subject_ref,
        subject_kind="event",
        payload=payload,
        effective_zone_id=effective_zone_id,
    )


async def apply_event_occurrence_objective_edits_in_session(
    session: AsyncSession,
    *,
    actor: UUID,
    subject_ref: UUID,
    payload: ActivityObjectiveBatchCommand,
    effective_zone_id: str,
) -> list[ObjectiveResponse]:
    """Edit the selected Event instance's own Objectives in its aggregate transaction."""
    if any(
        revision.change.scope_code != "only_this"
        or revision.change.expected_source_revision is not None
        or revision.change.expected_recurrence_state_ref is not None
        for revision in payload.revise
    ):
        raise ProblemError(
            status=422,
            code="temporal.event_edit.objective_scope",
            category="validation",
            title="Ambito obiettivo non valido",
            detail="L'obiettivo dell'istanza accetta solo modifiche locali.",
        )
    return await _apply_objective_edits_in_session(
        session,
        actor=actor,
        subject_ref=subject_ref,
        subject_kind="occurrence",
        payload=payload,
        effective_zone_id=effective_zone_id,
    )


async def _apply_objective_edits_in_session(
    session: AsyncSession,
    *,
    actor: UUID,
    subject_ref: UUID,
    subject_kind: Literal["activity", "event", "occurrence"],
    payload: ActivityObjectiveBatchCommand,
    effective_zone_id: str,
) -> list[ObjectiveResponse]:
    """Apply a validated owner's Objective batch without committing it."""
    existing = set(
        (
            await session.scalars(
                text("""
        SELECT objective_ref FROM dante.list_self_temporal_objectives(
            :actor,:kind,:subject)
    """),
                {"actor": actor, "kind": subject_kind, "subject": subject_ref},
            )
        ).all()
    )
    for ref in [
        *(x.objective_ref for x in payload.revise),
        *(x.objective_ref for x in payload.corrections),
        *(x.objective_ref for x in payload.delete_recordings),
    ]:
        if ref not in existing:
            raise ProblemError(
                status=409,
                code="temporal.objective_edit.stale",
                category="conflict",
                title="Obiettivo cambiato",
                detail="Un obiettivo è stato modificato. Riapri Modifica e riprova.",
            )
    for deletion in payload.delete_recordings:
        await _delete_recorded_objective_result_in_session(
            session, actor, deletion.objective_ref, deletion
        )
    for correction in payload.corrections:
        await _correct_objective_result_in_session(
            session, actor, correction.objective_ref, correction.change, effective_zone_id
        )
    for revision in payload.revise:
        # The privileged capability takes the same Objective row lock used
        # by result recording; a concurrent confirmation cannot sneak in.
        await session.execute(
            text("SELECT dante.assert_self_temporal_objective_unrecorded(:actor,:objective)"),
            {"actor": actor, "objective": revision.objective_ref},
        )
        change = revision.change
        intent = {
            "version": 1,
            "objective_ref": str(revision.objective_ref),
            **_objective_intent(change),
        }
        if change.scope_code == "this_and_following":
            if change.expected_source_revision is None:
                raise ProblemError(
                    status=422,
                    code="temporal.objective_edit.series_required",
                    category="validation",
                    title="Origine ricorrente mancante",
                    detail="Ricarica la provenienza dell'obiettivo ricorrente.",
                )
            statement = (
                "SELECT * FROM dante.accept_self_objective_series_edit("
                ":actor,:objective,:operation,:fingerprint,:expected,"
                ":source_expected,:recurrence_expected,:zone,:label,:kind,"
                ":comparator,:target,:minimum,:maximum,:unit,:ordering,:evaluation)"
            )
        else:
            statement = (
                "SELECT * FROM dante.revise_self_temporal_objective_definition("
                ":actor,:operation,:fingerprint,:objective,:expected,"
                ":label,:kind,:comparator,:target,:minimum,:maximum,"
                ":unit,:ordering,:evaluation)"
            )
        accepted = (
            (
                await session.execute(
                    text(statement),
                    {
                        "actor": actor,
                        "objective": revision.objective_ref,
                        "operation": change.operation_id,
                        "fingerprint": _fingerprint(intent),
                        "expected": change.expected_revision,
                        "source_expected": change.expected_source_revision,
                        "recurrence_expected": change.expected_recurrence_state_ref,
                        "zone": effective_zone_id,
                        "label": change.label,
                        "kind": change.result_kind,
                        "comparator": change.comparator_code,
                        "target": change.target_value,
                        "minimum": change.target_min,
                        "maximum": change.target_max,
                        "unit": change.unit_code,
                        "ordering": change.presentation_order,
                        "evaluation": uuid7(),
                    },
                )
            )
            .mappings()
            .one()
        )
        if change.verification_mode is not None:
            if change.scope_code == "this_and_following":
                await _apply_series_verification_in_session(
                    session,
                    actor=actor,
                    objective_ref=revision.objective_ref,
                    operation_id=change.operation_id,
                    verification_mode=change.verification_mode,
                )
            else:
                current = (
                    (
                        await session.execute(
                            text(
                                "SELECT * FROM dante.get_self_objective_verification("
                                ":actor,:objective)"
                            ),
                            {"actor": actor, "objective": revision.objective_ref},
                        )
                    )
                    .mappings()
                    .one()
                )
                if (
                    change.expected_verification_revision is not None
                    and current["verification_revision"] != change.expected_verification_revision
                    and not accepted["replayed"]
                ):
                    raise ProblemError(
                        status=409,
                        code="temporal.objective.verification_stale",
                        category="conflict",
                        title="Verifica obiettivo modificata",
                        detail="Riapri Modifica per aggiornare l'obiettivo.",
                    )
                if current["mode_code"] != change.verification_mode:
                    await _set_objective_verification_in_session(
                        session,
                        actor=actor,
                        objective_ref=revision.objective_ref,
                        operation_id=change.operation_id,
                        verification_mode=change.verification_mode,
                        expected_revision=(
                            change.expected_verification_revision
                            if change.expected_verification_revision is not None
                            else current["verification_revision"]
                        ),
                    )
    for retirement in payload.retire:
        await session.execute(
            text("""
            SELECT * FROM dante.retire_self_temporal_objective(
                :actor,:objective,:operation,:fingerprint,:expected)
        """),
            {
                "actor": actor,
                "objective": retirement.objective_ref,
                "operation": retirement.operation_id,
                "fingerprint": _fingerprint(
                    {
                        "version": 1,
                        "objective_ref": str(retirement.objective_ref),
                        "operation_id": retirement.operation_id,
                        "expected_revision": retirement.expected_revision,
                    }
                ),
                "expected": retirement.expected_revision,
            },
        )
    for addition in payload.add:
        if subject_kind == "occurrence":
            statement = """
                SELECT * FROM dante.create_self_occurrence_objective(
                    :actor,:operation,:fingerprint,:objective,:subject,
                    :label,:kind,:comparator,:target,:minimum,:maximum,:unit,:ordering)
            """
        else:
            statement = """
                SELECT * FROM dante.create_self_temporal_objective(
                    :actor,:operation,:fingerprint,:objective,:subject_kind,:subject,
                    :label,:kind,:comparator,:target,:minimum,:maximum,:unit,:ordering)
            """
        created = (
            (
                await session.execute(
                    text(statement),
                    {
                        "actor": actor,
                        "operation": addition.operation_id,
                        "fingerprint": _fingerprint(
                            {
                                "version": 1,
                                "subject_kind": subject_kind,
                                "subject_native_ref": str(subject_ref),
                                **_objective_intent(addition),
                            }
                        ),
                        "objective": uuid7(),
                        "subject_kind": subject_kind,
                        "subject": subject_ref,
                        "label": addition.label,
                        "kind": addition.result_kind,
                        "comparator": addition.comparator_code,
                        "target": addition.target_value,
                        "minimum": addition.target_min,
                        "maximum": addition.target_max,
                        "unit": addition.unit_code,
                        "ordering": addition.presentation_order,
                    },
                )
            )
            .mappings()
            .one()
        )
        if addition.verification_mode != "none":
            await _set_objective_verification_in_session(
                session,
                actor=actor,
                objective_ref=created["objective_ref"],
                operation_id=addition.operation_id,
                verification_mode=addition.verification_mode,
                expected_revision=0,
            )
    # Use the same plan as the Inspector for the batch readback. The caller
    # retains its transaction and the setting expires at commit or rollback.
    await prepare_home_read(session)
    rows = (
        (
            await session.execute(
                text("""
        SELECT item.*, mode.mode_code AS verification_mode,
               mode.verification_revision
          FROM dante.list_self_temporal_objectives(
              :actor,:subject_kind,:subject) item
         CROSS JOIN LATERAL dante.get_self_objective_verification(
              :actor,item.objective_ref) mode
    """),
                {"actor": actor, "subject_kind": subject_kind, "subject": subject_ref},
            )
        )
        .mappings()
        .all()
    )
    if subject_kind != "activity" and any(
        SESSION_MEASURE.fullmatch(row["unit_code"] or "") for row in rows
    ):
        raise _invalid_measure("Solo le Attività possono avere obiettivi di Sessione.")
    return [ObjectiveResponse(**dict(row)) for row in rows]


@router.put(
    "/activities/{subject_ref}/objective-edits",
    response_model=list[ObjectiveResponse],
    operation_id="temporal_apply_activity_objective_edits",
)
async def apply_activity_objective_edits(
    subject_ref: UUID,
    payload: ActivityObjectiveBatchCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> list[ObjectiveResponse]:
    """Commit all Objective additions, revisions and retirements atomically.

    This boundary deliberately owns Objectives only. Core Activity settings
    remain separately revision-guarded by their established domain owners.
    """
    actor = context.self_person_ref
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
            objectives = await apply_activity_objective_edits_in_session(
                session,
                actor=actor,
                subject_ref=subject_ref,
                payload=payload,
                effective_zone_id=context.effective_zone_id,
            )
            await validate_session_sources(session, actor, subject_ref)
    except DBAPIError as exc:
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "temporal_objective_retirement_recorded":
            raise ProblemError(
                status=409,
                code="temporal.objective_edit.recorded",
                category="conflict",
                title="Obiettivo con risultati",
                detail="L'obiettivo ha risultati registrati: non può essere eliminato.",
            ) from exc
        if constraint == "temporal_objective_retirement_source_unsupported":
            raise ProblemError(
                status=422,
                code="temporal.objective_edit.recurring",
                category="validation",
                title="Obiettivo ricorrente",
                detail="La rimozione di un obiettivo generato da una ricorrenza "
                "richiede una modifica della sorgente della serie.",
            ) from exc
        raise _problem(exc, noun="objective") from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective_edit.unavailable",
            category="service",
            title="Salvataggio obiettivi non disponibile",
            detail="Non è stato possibile salvare gli obiettivi. Riprova.",
            retryable=True,
        ) from exc
    response.headers["Cache-Control"] = "no-store"
    return objectives


@router.post(
    "/events/{subject_ref}/objectives",
    response_model=ObjectiveResponse,
    operation_id="temporal_create_event_objective",
)
async def create_event_objective(
    subject_ref: UUID,
    payload: ObjectiveCreateCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveResponse:
    return await _create_objective("event", subject_ref, payload, context, request, response)


@router.get(
    "/events/{subject_ref}/objectives",
    response_model=list[ObjectiveResponse],
    operation_id="temporal_list_event_objectives",
)
async def list_event_objectives(
    subject_ref: UUID, context: Context, request: Request
) -> list[ObjectiveResponse]:
    return await _list_objectives("event", subject_ref, context, request)


@router.get(
    "/occurrences/{subject_ref}/objectives",
    response_model=list[ObjectiveResponse],
    operation_id="temporal_list_occurrence_objectives",
)
async def list_occurrence_objectives(
    subject_ref: UUID, context: Context, request: Request
) -> list[ObjectiveResponse]:
    return await _list_objectives("occurrence", subject_ref, context, request)


@router.get(
    "/objectives/{objective_ref}/definition",
    response_model=ObjectiveDefinitionStateResponse,
    operation_id="temporal_get_objective_definition",
)
async def get_objective_definition(
    objective_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> ObjectiveDefinitionStateResponse:
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text(
                            "SELECT definition.*, mode.mode_code AS verification_mode, "
                            "mode.verification_revision FROM "
                            "dante.get_self_temporal_objective_definition("
                            ":actor,:objective) definition "
                            "CROSS JOIN LATERAL dante.get_self_objective_verification("
                            ":actor,definition.objective_ref) mode"
                        ),
                        {"actor": context.self_person_ref, "objective": objective_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective.definition_read_unavailable",
            category="service",
            title="Objective definition unavailable",
            detail="Could not read the current Objective definition.",
            retryable=True,
        ) from exc
    if row is None:
        raise ProblemError(
            status=404,
            code="temporal.objective.unavailable",
            category="not_found",
            title="Objective unavailable",
            detail="Objective not found in self scope.",
        )
    response.headers["Cache-Control"] = "no-store"
    return ObjectiveDefinitionStateResponse(**dict(row))


@router.get(
    "/objectives/{objective_ref}/series-state",
    response_model=ObjectiveSeriesStateResponse | None,
    operation_id="temporal_get_objective_series_state",
)
async def get_objective_series_state(
    objective_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> ObjectiveSeriesStateResponse | None:
    """Only template-generated Objectives have a canonical following scope."""
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.get_self_objective_series_state(:actor,:objective)"
                        ),
                        {"actor": context.self_person_ref, "objective": objective_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective.series_read_unavailable",
            category="service",
            title="Objective series unavailable",
            detail="Could not verify the Objective's recurrence origin.",
            retryable=True,
        ) from exc
    response.headers["Cache-Control"] = "no-store"
    return ObjectiveSeriesStateResponse(**dict(row)) if row is not None else None


@router.put(
    "/objectives/{objective_ref}/definition",
    response_model=ObjectiveDefinitionReviseResponse,
    operation_id="temporal_revise_objective_definition",
)
async def revise_objective_definition(
    objective_ref: UUID,
    payload: ObjectiveDefinitionReviseCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveDefinitionReviseResponse:
    intent = {
        "version": 1,
        "objective_ref": str(objective_ref),
        **_objective_intent(payload),
    }
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await session.execute(
                text("SELECT dante.assert_self_temporal_objective_unrecorded(:actor,:objective)"),
                {"actor": context.self_person_ref, "objective": objective_ref},
            )
            if payload.scope_code == "this_and_following":
                if payload.expected_source_revision is None:
                    raise ProblemError(
                        status=422,
                        code="temporal.objective.series_revision_required",
                        category="validation",
                        title="Objective series state required",
                        detail="Reload the canonical recurring Objective state before saving.",
                    )
                statement = (
                    "SELECT * FROM dante.accept_self_objective_series_edit("
                    ":actor,:objective,:operation,:fingerprint,:expected,"
                    ":source_expected,:recurrence_expected,:zone,:label,:kind,"
                    ":comparator,:target,:minimum,:maximum,:unit,:ordering,:evaluation)"
                )
            else:
                statement = (
                    "SELECT * FROM dante.revise_self_temporal_objective_definition("
                    ":actor,:operation,:fingerprint,:objective,:expected,"
                    ":label,:kind,:comparator,:target,:minimum,:maximum,"
                    ":unit,:ordering,:evaluation)"
                )
            row = (
                (
                    await session.execute(
                        text(statement),
                        {
                            "actor": context.self_person_ref,
                            "operation": payload.operation_id,
                            "fingerprint": _fingerprint(intent),
                            "objective": objective_ref,
                            "expected": payload.expected_revision,
                            "source_expected": payload.expected_source_revision,
                            "recurrence_expected": payload.expected_recurrence_state_ref,
                            "zone": context.effective_zone_id,
                            "label": payload.label,
                            "kind": payload.result_kind,
                            "comparator": payload.comparator_code,
                            "target": payload.target_value,
                            "minimum": payload.target_min,
                            "maximum": payload.target_max,
                            "unit": payload.unit_code,
                            "ordering": payload.presentation_order,
                            "evaluation": uuid7(),
                        },
                    )
                )
                .mappings()
                .one()
            )
            if payload.verification_mode is not None:
                if payload.scope_code == "this_and_following":
                    await _apply_series_verification_in_session(
                        session,
                        actor=context.self_person_ref,
                        objective_ref=objective_ref,
                        operation_id=payload.operation_id,
                        verification_mode=payload.verification_mode,
                    )
                else:
                    current = (
                        (
                            await session.execute(
                                text(
                                    "SELECT * FROM dante.get_self_objective_verification("
                                    ":actor,:objective)"
                                ),
                                {"actor": context.self_person_ref, "objective": objective_ref},
                            )
                        )
                        .mappings()
                        .one()
                    )
                    if (
                        payload.expected_verification_revision is not None
                        and current["verification_revision"]
                        != payload.expected_verification_revision
                        and not row["replayed"]
                    ):
                        raise ProblemError(
                            status=409,
                            code="temporal.objective.verification_stale",
                            category="conflict",
                            title="Verifica obiettivo modificata",
                            detail="Riapri Modifica per aggiornare l'obiettivo.",
                        )
                    if current["mode_code"] != payload.verification_mode:
                        await _set_objective_verification_in_session(
                            session,
                            actor=context.self_person_ref,
                            objective_ref=objective_ref,
                            operation_id=payload.operation_id,
                            verification_mode=payload.verification_mode,
                            expected_revision=(
                                payload.expected_verification_revision
                                if payload.expected_verification_revision is not None
                                else current["verification_revision"]
                            ),
                        )
    except DBAPIError as exc:
        raise _problem(exc, noun="objective_definition") from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective.definition_write_unavailable",
            category="service",
            title="Objective definition unavailable",
            detail="Definition could not be persisted.",
            retryable=True,
        ) from exc
    response.headers["Cache-Control"] = "no-store"
    return ObjectiveDefinitionReviseResponse(**dict(row))


async def _correct_objective_result_in_session(
    session: AsyncSession,
    actor: UUID,
    objective_ref: UUID,
    payload: ObjectiveResultCorrectionCommand,
    effective_zone_id: str,
) -> ObjectiveResultResponse:
    intent = {
        "version": 1,
        "objective_ref": str(objective_ref),
        "operation_id": payload.operation_id,
        "observed_boolean": payload.observed_boolean,
        "observed_numeric": payload.observed_numeric,
        "qualitative_code": payload.qualitative_code,
        "assessment_code": payload.assessment_code,
        "expected_evaluation_state_ref": str(payload.expected_evaluation_state_ref)
        if payload.expected_evaluation_state_ref is not None
        else None,
    }
    await _check_manual_input(
        session, actor, effective_zone_id, objective_ref, payload.observed_numeric
    )
    row = (
        (
            await session.execute(
                text(
                    "SELECT * FROM dante.correct_self_temporal_objective_result("
                    ":actor,:operation,:fingerprint,:objective,:observation,:state,"
                    ":boolean,:numeric,:qualitative,:assessment,:expected)"
                ),
                {
                    "actor": actor,
                    "operation": payload.operation_id,
                    "fingerprint": _fingerprint(intent),
                    "objective": objective_ref,
                    "observation": uuid7(),
                    "state": uuid7(),
                    "boolean": payload.observed_boolean,
                    "numeric": payload.observed_numeric,
                    "qualitative": payload.qualitative_code,
                    "assessment": payload.assessment_code,
                    "expected": payload.expected_evaluation_state_ref,
                },
            )
        )
        .mappings()
        .one()
    )
    return ObjectiveResultResponse(**dict(row))


@router.post(
    "/objectives/{objective_ref}/correction",
    response_model=ObjectiveResultResponse,
    operation_id="temporal_correct_objective_result",
)
async def correct_objective_result(
    objective_ref: UUID,
    payload: ObjectiveResultCorrectionCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveResultResponse:
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            result = await _correct_objective_result_in_session(
                session, context.self_person_ref, objective_ref, payload, context.effective_zone_id
            )
    except DBAPIError as exc:
        raise _problem(exc, noun="objective_result") from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective.correction_unavailable",
            category="service",
            title="Objective correction unavailable",
            detail="Corrected result could not be persisted.",
            retryable=True,
        ) from exc
    response.headers["Cache-Control"] = "no-store"
    return result


@router.post(
    "/objectives/{objective_ref}/result",
    response_model=ObjectiveResultResponse,
    operation_id="temporal_record_objective_result",
)
async def record_objective_result(
    objective_ref: UUID,
    payload: ObjectiveResultCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveResultResponse:
    intent = {
        "version": 1,
        "objective_ref": str(objective_ref),
        **payload.model_dump(mode="json"),
    }
    try:
        async with (
            request.app.state.database_runtime.session_factory() as session,
            session.begin(),
        ):
            await _check_manual_input(
                session,
                context.self_person_ref,
                context.effective_zone_id,
                objective_ref,
                payload.observed_numeric,
            )
            row = (
                (
                    await session.execute(
                        text("""
                        SELECT * FROM dante.record_self_temporal_objective_result(
                            :actor,:operation,:fingerprint,:objective,:observation,:state,
                            :observed_boolean,:observed_numeric,:qualitative,:assessment
                        )
                    """),
                        {
                            "actor": context.self_person_ref,
                            "operation": payload.operation_id,
                            "fingerprint": _fingerprint(intent),
                            "objective": objective_ref,
                            "observation": uuid7(),
                            "state": uuid7(),
                            "observed_boolean": payload.observed_boolean,
                            "observed_numeric": payload.observed_numeric,
                            "qualitative": payload.qualitative_code,
                            "assessment": payload.assessment_code,
                        },
                    )
                )
                .mappings()
                .one()
            )
    except DBAPIError as exc:
        raise _problem(exc, noun="objective_result") from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective_result.unavailable",
            category="service",
            title="Objective result unavailable",
            detail="The Objective result could not be persisted safely.",
            retryable=True,
        ) from exc
    response.status_code = 200 if row["replayed"] else 201
    response.headers["Cache-Control"] = "no-store"
    return ObjectiveResultResponse(**dict(row))


# B14 result workspace. A saved input is NOT a canonical Observation.
class ObjectiveInputDraftPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    observed_boolean: bool | None = None
    observed_numeric: Decimal | None = None
    qualitative_code: str | None = Field(default=None, max_length=120)
    assessment_code: AssessmentCode | None = None

    @model_validator(mode="after")
    def exactly_one_value(self) -> ObjectiveInputDraftPayload:
        values = (
            self.observed_boolean is not None,
            self.observed_numeric is not None,
            self.qualitative_code is not None,
        )
        if sum(values) != 1:
            raise ValueError("Inserisci un solo valore da confermare.")
        if self.observed_numeric is not None and not self.observed_numeric.is_finite():
            raise ValueError("Il valore deve essere finito.")
        if self.qualitative_code is not None and (
            not self.qualitative_code.strip() or len(self.qualitative_code.strip()) > 120
        ):
            raise ValueError("Valutazione non valida.")
        return self


class ObjectiveInputDraftSave(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: str = Field(min_length=1, max_length=200)
    expected_revision: int | None = Field(default=None, ge=1)
    input: ObjectiveInputDraftPayload


class ObjectiveInputDraftView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    objective_ref: UUID
    payload: ObjectiveInputDraftPayload
    revision: int
    confirmed_at: datetime | None
    updated_at: datetime


class ObjectiveInputConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=1)


def _objective_input_problem(exc: DBAPIError) -> ProblemError:
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if constraint == "objective_input_unavailable":
        return ProblemError(
            status=404,
            code="temporal.objective_input.unavailable",
            category="not_found",
            title="Objective input unavailable",
            detail="Obiettivo o valore non disponibile.",
        )
    if constraint == "objective_input_stale":
        return ProblemError(
            status=409,
            code="temporal.objective_input.stale",
            category="conflict",
            title="Objective input changed",
            detail="Valore modificato o già confermato. Aggiorna e riprova.",
        )
    if constraint == "objective_input_invalid":
        return ProblemError(
            status=422,
            code="temporal.objective_input.invalid",
            category="validation",
            title="Invalid Objective input",
            detail="Il valore inserito non è valido.",
        )
    return _problem(exc, noun="objective_input")


@router.get(
    "/objective-inputs",
    response_model=list[ObjectiveInputDraftView],
    operation_id="temporal_list_objective_input_drafts",
)
async def list_objective_input_drafts(
    context: Context,
    request: Request,
    response: Response,
) -> list[ObjectiveInputDraftView]:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            rows = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.list_self_objective_input_drafts(:actor)"),
                        {"actor": context.self_person_ref},
                    )
                )
                .mappings()
                .all()
            )
            return [ObjectiveInputDraftView.model_validate(dict(row)) for row in rows]
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective_input.read_unavailable",
            category="service",
            title="Objective inputs unavailable",
            detail="Impossibile leggere i valori non confermati.",
            retryable=True,
        ) from exc


@router.put(
    "/objectives/{objective_ref}/input-draft",
    response_model=ObjectiveInputDraftView,
    operation_id="temporal_save_objective_input_draft",
)
async def save_objective_input_draft(
    objective_ref: UUID,
    payload: ObjectiveInputDraftSave,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveInputDraftView:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await _check_manual_input(
                session,
                context.self_person_ref,
                context.effective_zone_id,
                objective_ref,
                payload.input.observed_numeric,
            )
            row = (
                (
                    await session.execute(
                        text("""
                SELECT * FROM dante.save_self_objective_input_draft(
                    :actor,:objective,:operation,:revision,CAST(:payload AS jsonb))
            """),
                        {
                            "actor": context.self_person_ref,
                            "objective": objective_ref,
                            "operation": payload.operation_id,
                            "revision": payload.expected_revision,
                            "payload": json.dumps(
                                payload.input.model_dump(mode="json", exclude_none=True)
                            ),
                        },
                    )
                )
                .mappings()
                .one()
            )
            return ObjectiveInputDraftView.model_validate(dict(row))
    except DBAPIError as exc:
        raise _objective_input_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective_input.save_unavailable",
            category="service",
            title="Objective input unavailable",
            detail="Impossibile salvare il valore senza confermarlo.",
            retryable=True,
        ) from exc


@router.post(
    "/objectives/{objective_ref}/confirm-input",
    response_model=ObjectiveResultResponse,
    operation_id="temporal_confirm_objective_input_draft",
)
async def confirm_objective_input_draft(
    objective_ref: UUID,
    payload: ObjectiveInputConfirm,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveResultResponse:
    """One SQL transaction: CAS draft→accepted Result; no phantom confirmation."""
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            # PostgreSQL has exclusive ownership/row lock in the confirming
            # DEFINER capability. The fingerprint is derived from the SAME
            # staged fields used by the canonical Objective Result function.
            drafts = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.list_self_objective_input_drafts(:actor)"),
                        {"actor": context.self_person_ref},
                    )
                )
                .mappings()
                .all()
            )
            draft = next(
                (row for row in drafts if row["objective_ref"] == objective_ref),
                None,
            )
            if draft is None:
                raise ProblemError(
                    status=404,
                    code="temporal.objective_input.unavailable",
                    category="not_found",
                    title="Objective input unavailable",
                    detail="Prima inserisci un valore.",
                )
            values = ObjectiveInputDraftPayload.model_validate(draft["payload"])
            await _check_manual_input(
                session,
                context.self_person_ref,
                context.effective_zone_id,
                objective_ref,
                values.observed_numeric,
            )
            fingerprint = _fingerprint(
                {
                    "version": 1,
                    "objective_ref": str(objective_ref),
                    "operation_id": payload.operation_id,
                    **values.model_dump(mode="json"),
                }
            )
            row = (
                (
                    await session.execute(
                        text("""
                SELECT * FROM dante.confirm_self_objective_input_draft(
                    :actor,:objective,:revision,:operation,:fingerprint,
                    :observation,:evaluation)
            """),
                        {
                            "actor": context.self_person_ref,
                            "objective": objective_ref,
                            "revision": payload.expected_revision,
                            "operation": payload.operation_id,
                            "fingerprint": fingerprint,
                            "observation": uuid7(),
                            "evaluation": uuid7(),
                        },
                    )
                )
                .mappings()
                .one()
            )
        return ObjectiveResultResponse.model_validate(dict(row))
    except DBAPIError as exc:
        raise _objective_input_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective_input.confirm_unavailable",
            category="service",
            title="Objective confirmation unavailable",
            detail="Conferma non riuscita. Il valore provvisorio rimane salvato.",
            retryable=True,
        ) from exc


async def _delete_recorded_objective_result_in_session(
    session: AsyncSession,
    actor: UUID,
    objective_ref: UUID,
    payload: ObjectiveRecordedResultDeletionCommand,
) -> ObjectiveRecordedResultDeletionResponse:
    row = (
        (
            await session.execute(
                text(
                    "SELECT * FROM dante.delete_self_temporal_objective_recording("
                    ":actor,:objective,:expected)"
                ),
                {
                    "actor": actor,
                    "objective": objective_ref,
                    "expected": payload.expected_evaluation_state_ref,
                },
            )
        )
        .mappings()
        .one()
    )
    return ObjectiveRecordedResultDeletionResponse(**dict(row))


@router.post(
    "/objectives/{objective_ref}/delete-recording",
    response_model=ObjectiveRecordedResultDeletionResponse,
    operation_id="temporal_delete_recorded_objective_result",
)
async def delete_recorded_objective_result(
    objective_ref: UUID,
    payload: ObjectiveRecordedResultDeletionCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ObjectiveRecordedResultDeletionResponse:
    """Physically remove this Objective's accepted Observation/Evaluation graph.

    Explicit destructive action, independent of editor Save. The Objective
    and its definition survive. CAS rejects any concurrent correction.
    """
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
            result = await _delete_recorded_objective_result_in_session(
                session, context.self_person_ref, objective_ref, payload
            )
    except DBAPIError as exc:
        raise _problem(exc, noun="objective_recording") from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.objective_recording.delete_unavailable",
            category="service",
            title="Objective recording deletion unavailable",
            detail="La registrazione non è stata eliminata. Riprova.",
            retryable=True,
        ) from exc
    response.headers["Cache-Control"] = "no-store"
    return result


# B14 hard deletion is a distinct authority from ordinary Objective edits.
# These routes use one serializable SQL capability and never issue table DELETE.
TemporalHardDeleteScope = Literal[
    "activity_instance",
    "activity_series",
    "event_once",
    "event_instance",
    "event_series",
]
_HARD_DELETE_SERIALIZATION_ATTEMPTS = 4
_HARD_DELETE_RETRY_BASE_SECONDS = 0.5


def _hard_delete_serialization_reason(exc: DBAPIError) -> str:
    """Log a bounded diagnostic category, never PostgreSQL's raw error text."""
    diagnostic = getattr(getattr(exc, "orig", None), "diag", None)
    message = getattr(diagnostic, "message_primary", "") or ""
    if message.startswith("could not serialize access due to read/write dependencies"):
        return "read_write_dependency"
    if message.startswith("could not serialize access due to concurrent update"):
        return "concurrent_update"
    if message.startswith("could not serialize access due to concurrent delete"):
        return "concurrent_delete"
    return "other"


def _hard_delete_serialization_origin(exc: DBAPIError) -> str:
    """Retain only a routine name and line, never SQL or bound values."""
    diagnostic = getattr(getattr(exc, "orig", None), "diag", None)
    context = getattr(diagnostic, "context", "") or ""
    match = re.search(r"PL/pgSQL function (?:dante\.)?([a-z_]+)\([^\n]*?\) line (\d+)", context)
    return f"{match.group(1)}:{match.group(2)}" if match else "unknown"


def _hard_delete_serialization_edge(exc: DBAPIError) -> str:
    """Identify the FK edge in the failing graph query without logging row values."""
    diagnostic = getattr(getattr(exc, "orig", None), "diag", None)
    context = getattr(diagnostic, "context", "") or ""
    match = re.search(
        r"FROM ((?:dante\.)?[a-z_]+) AS child\s+JOIN "
        r"((?:dante\.)?[a-z_]+) AS parent",
        context,
    )
    if match:
        return "->".join(f"dante.{name.removeprefix('dante.')}" for name in match.groups())
    match = re.search(
        r"FROM ((?:dante\.)?[a-z_]+) AS address\s+JOIN "
        r"((?:dante\.)?[a-z_]+) AS item",
        context,
    )
    return (
        "->".join(f"dante.{name.removeprefix('dante.')}" for name in match.groups())
        if match
        else "unknown"
    )


class TemporalHardDeletePreview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requested_ref: UUID
    scope: TemporalHardDeleteScope
    fingerprint: str


class TemporalHardDeleteCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: TemporalHardDeleteScope
    expected_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class TemporalHardDeleteResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requested_ref: UUID
    scope: TemporalHardDeleteScope
    deleted_rows: int


def _hard_delete_problem(exc: DBAPIError) -> ProblemError:
    diagnostic = getattr(getattr(exc, "orig", None), "diag", None)
    constraint = getattr(diagnostic, "constraint_name", None)
    if getattr(exc.orig, "sqlstate", None) == "40001":
        return ProblemError(
            status=503,
            code="temporal.hard_delete.unavailable",
            category="service",
            title="Eliminazione non disponibile",
            detail="La cancellazione atomica non è stata completata; riprova.",
            retryable=True,
        )
    if constraint == "temporal_hard_unavailable":
        return ProblemError(
            status=404,
            code="temporal.hard_delete.not_found",
            category="not_found",
            title="Elemento non disponibile",
            detail="La ricorrenza o l'elemento non appartiene più a questo profilo.",
        )
    if constraint in {"temporal_hard_stale", "pk_occurrence_skip", "uq_occurrence_skip_operation"}:
        return ProblemError(
            status=409,
            code="temporal.hard_delete.stale",
            category="conflict",
            title="Dati modificati",
            detail="La serie o le sue istanze sono cambiate: ricarica prima di eliminare.",
        )
    if constraint == "temporal_hard_invalid_scope":
        return ProblemError(
            status=422,
            code="temporal.hard_delete.scope_invalid",
            category="validation",
            title="Selezione non valida",
            detail="La modalità di eliminazione richiesta non è supportata.",
        )
    return ProblemError(
        status=409,
        code="temporal.hard_delete.rejected",
        category="conflict",
        title="Eliminazione non completata",
        detail="La cancellazione atomica non è stata accettata; nessun elemento è stato eliminato.",
    )


@router.get(
    "/hard-deletion/{requested_ref}/preview",
    response_model=TemporalHardDeletePreview,
    operation_id="temporal_preview_hard_deletion",
)
async def preview_temporal_hard_deletion(
    requested_ref: UUID,
    scope: TemporalHardDeleteScope,
    context: Context,
    request: Request,
    response: Response,
) -> TemporalHardDeletePreview:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            # Whole Activity series compile a costly graph fingerprint on every preview.
            if scope == "activity_series":
                await session.execute(text("SET LOCAL jit = off"))
            fingerprint = await session.scalar(
                text(
                    "SELECT dante.get_self_temporal_hard_delete_fingerprint("
                    ":actor,:requested_ref,:scope)"
                ),
                {
                    "actor": context.self_person_ref,
                    "requested_ref": requested_ref,
                    "scope": scope,
                },
            )
    except DBAPIError as exc:
        raise _hard_delete_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.hard_delete.unavailable",
            category="service",
            title="Anteprima non disponibile",
            detail="Non è stato possibile verificare la cancellazione.",
            retryable=True,
        ) from exc
    if fingerprint is None:
        raise ProblemError(
            status=404,
            code="temporal.hard_delete.not_found",
            category="not_found",
            title="Elemento non disponibile",
            detail="L'elemento non è più presente.",
        )
    return TemporalHardDeletePreview(
        requested_ref=requested_ref, scope=scope, fingerprint=fingerprint
    )


@router.delete(
    "/hard-deletion/{requested_ref}",
    response_model=TemporalHardDeleteResult,
    operation_id="temporal_apply_hard_deletion",
)
async def apply_temporal_hard_deletion(
    requested_ref: UUID,
    body: TemporalHardDeleteCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> TemporalHardDeleteResult:
    response.headers["Cache-Control"] = "no-store"
    try:
        for attempt in range(_HARD_DELETE_SERIALIZATION_ATTEMPTS):
            attempt_started = perf_counter()
            try:
                async with (
                    request.app.state.database_runtime.session_factory() as session,
                    session.begin(),
                ):
                    await session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
                    # Recompute the same fingerprint inside every serializable attempt.
                    if body.scope == "activity_series":
                        await session.execute(text("SET LOCAL jit = off"))
                    deleted_rows = await session.scalar(
                        text(
                            "SELECT dante.delete_self_temporal_hard("
                            ":actor,:requested_ref,:scope,:fingerprint)"
                        ),
                        {
                            "actor": context.self_person_ref,
                            "requested_ref": requested_ref,
                            "scope": body.scope,
                            "fingerprint": body.expected_fingerprint,
                        },
                    )
                logger.info(
                    "temporal.hard_delete.accepted scope=%s attempt=%d "
                    "duration_ms=%d deleted_rows=%d",
                    body.scope,
                    attempt + 1,
                    round((perf_counter() - attempt_started) * 1000),
                    deleted_rows or 0,
                )
                break
            except DBAPIError as exc:
                if getattr(exc.orig, "sqlstate", None) == "40001":
                    logger.warning(
                        "temporal.hard_delete.serialization_abort scope=%s attempt=%d "
                        "duration_ms=%d reason=%s origin=%s edge=%s",
                        body.scope,
                        attempt + 1,
                        round((perf_counter() - attempt_started) * 1000),
                        _hard_delete_serialization_reason(exc),
                        _hard_delete_serialization_origin(exc),
                        _hard_delete_serialization_edge(exc),
                    )
                if (
                    getattr(exc.orig, "sqlstate", None) != "40001"
                    or attempt + 1 == _HARD_DELETE_SERIALIZATION_ATTEMPTS
                ):
                    raise
                # Only a completely rolled-back serialization failure is
                # retryable; the same fingerprint is checked on each attempt.
                await asyncio.sleep(_HARD_DELETE_RETRY_BASE_SECONDS * (2**attempt))
    except DBAPIError as exc:
        logger.warning(
            "temporal.hard_delete.db_error sqlstate=%s constraint=%s",
            getattr(exc.orig, "sqlstate", None),
            getattr(getattr(exc.orig, "diag", None), "constraint_name", None),
        )
        raise _hard_delete_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.hard_delete.unavailable",
            category="service",
            title="Eliminazione non disponibile",
            detail="Non è stato possibile confermare una cancellazione atomica.",
            retryable=True,
        ) from exc
    return TemporalHardDeleteResult(
        requested_ref=requested_ref, scope=body.scope, deleted_rows=deleted_rows or 0
    )


class EventDeletionOccurrenceChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    occurrence_ref: UUID
    schedule_ref: UUID | None
    display_label: str


@router.get(
    "/events/{event_ref}/deletion-occurrences",
    response_model=list[EventDeletionOccurrenceChoice],
    operation_id="temporal_list_event_deletion_occurrences",
)
async def list_event_deletion_occurrences(
    event_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> list[EventDeletionOccurrenceChoice]:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            rows = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.list_self_event_deletion_occurrences("
                            ":actor,:event)"
                        ),
                        {"actor": context.self_person_ref, "event": event_ref},
                    )
                )
                .mappings()
                .all()
            )
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.event_deletion.unavailable",
            category="service",
            title="Occorrenze non disponibili",
            detail="Non è possibile selezionare con sicurezza un'istanza Event.",
            retryable=True,
        ) from exc
    return [EventDeletionOccurrenceChoice.model_validate(dict(row)) for row in rows]
