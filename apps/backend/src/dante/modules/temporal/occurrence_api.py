"""Typed B06-C transport for canonical Occurrence commands and reads."""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import asdict
from datetime import date, datetime, time
from typing import Annotated, Literal
from uuid import UUID, uuid7

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from dante.context.contracts import DanteContext
from dante.context.dependencies import require_dante_context, require_mutating_dante_context
from dante.modules.temporal.api import (
    SchedulePlacementRequest,
    TemporalScheduleApplicationDependency,
    _placement_from_request,
)
from dante.modules.temporal.authoring import named_planned_session_template
from dante.modules.temporal.availability_guard import UnprotectedError, lock_roots, restartable
from dante.modules.temporal.event import _read_event_in_session
from dante.modules.temporal.event_api import (
    EventAtomicPlacementLockChange,
    EventAtomicReminderChange,
    EventAtomicScheduleChange,
    EventResponse,
)
from dante.modules.temporal.event_api import (
    _placement_from_request as _event_placement_from_request,
)
from dante.modules.temporal.life_area import create_life_area_in_session
from dante.modules.temporal.occurrence import (
    CalendarCoordinate,
    CyclicCoordinate,
    ElapsedCoordinate,
    OccurrenceAlreadySkippedError,
    OccurrenceApplication,
    OccurrenceCheckpointLimitError,
    OccurrenceInputError,
    OccurrenceMaterializedConflictError,
    OccurrenceOperationReuseError,
    OccurrencePersistenceError,
    OccurrenceSourceInactiveError,
    OccurrenceSourceNotFoundError,
    OccurrenceView,
    OccurrenceWindowCheckpoint,
    _occurrence,
)
from dante.modules.temporal.occurrence_edit_inventory import (
    OccurrenceEditInventoryApplication,
    OccurrenceEditInventoryLimitError,
)
from dante.modules.temporal.occurrence_edit_scope import EditScopeInputError
from dante.modules.temporal.reality_objective_api import (
    ActivityObjectiveBatchCommand,
    RealityPolicyCommand,
    apply_event_occurrence_objective_edits_in_session,
)
from dante.modules.temporal.reality_objective_api import (
    _fingerprint as reality_fingerprint,
)
from dante.modules.temporal.recurrence import CalendarRecurrence, RecurrenceInputError
from dante.modules.temporal.recurrence_api import CalendarRecurrenceRequest, _spec
from dante.modules.temporal.recurring_series_edit import (
    RecurringSeriesEditApplication,
    RecurringSeriesEditConflictError,
)
from dante.modules.temporal.recurring_series_reconciliation import SeriesReconciliationError
from dante.modules.temporal.recurring_structure_policy import (
    RecurringStructurePolicyApplication,
    RecurringStructurePolicyError,
)
from dante.modules.temporal.recurring_structure_preview import StructuralSeriesPreviewError
from dante.modules.temporal.routine_occurrence_materialization import (
    RoutineOccurrenceMaterializationApplication,
)
from dante.modules.temporal.schedule import (
    AbsoluteIntervalPlacement,
    CoarseLocalPeriodPlacement,
    DateSpanPlacement,
    FloatingLocalIntervalPlacement,
    NamedZoneLocalIntervalPlacement,
    ScheduleInputError,
    ScheduleNotFoundError,
    ScheduleOperationIdReuseError,
    SchedulePersistenceError,
    SchedulePlacement,
    SchedulePlacementLockedError,
    ScheduleRevisionConflictError,
    revise_schedule_in_session,
)
from dante.modules.temporal.schedule_reminder import (
    ScheduleReminderApplication,
    ScheduleReminderConflictError,
    ScheduleReminderInputError,
    ScheduleReminderNotFoundError,
    ScheduleReminderPersistenceError,
)
from dante.modules.temporal.world_links import WorldChange, WorldLinks
from dante.platform.database.references import MaterialStateRef, NativeRef, ScopedRecordRef
from dante.platform.http.problem import ProblemError
from dante.platform.observability.logging import log_event

_LOGGER = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/temporal", tags=["temporal"])
Context = Annotated[DanteContext, Depends(require_dante_context)]
MutatingContext = Annotated[DanteContext, Depends(require_mutating_dante_context)]


class OccurrenceCheckpointRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    start_date: date
    end_date_exclusive: date
    effective_zone_id: str = Field(min_length=1, max_length=200)


class OccurrenceWindowCheckpointRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    start_date: date
    end_date_exclusive: date


class OccurrenceWindowCheckpointResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_date: date
    end_date_exclusive: date
    effective_zone_id: str
    source_count: int = Field(ge=0)
    occurrence_count: int = Field(ge=0)
    replayed_source_count: int = Field(ge=0)


class ExplicitExtraOccurrenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)


class SkipOccurrenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    reason: str | None = Field(default=None, max_length=500)


class EstablishOccurrenceScheduleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    placement: SchedulePlacementRequest


class OccurrenceDateSpanSchedulePlacementResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["date_span"] = "date_span"
    start_date: date
    end_date_exclusive: date


class OccurrenceFloatingSchedulePlacementResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["floating_local_interval"] = "floating_local_interval"
    starts_local_at: datetime
    ends_local_at: datetime


class OccurrenceNamedZoneSchedulePlacementResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["named_zone_local_interval"] = "named_zone_local_interval"
    starts_local_at: datetime
    ends_local_at: datetime
    zone_id: str
    resolved_start_at: datetime
    resolved_end_at: datetime


class OccurrenceAbsoluteSchedulePlacementResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["absolute_interval"] = "absolute_interval"
    starts_at: datetime
    ends_at: datetime


class OccurrenceCoarseSchedulePlacementResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["coarse_local_period"] = "coarse_local_period"
    local_date: date
    period: Literal["morning", "afternoon", "evening"]


OccurrenceSchedulePlacementResponse = Annotated[
    OccurrenceDateSpanSchedulePlacementResponse
    | OccurrenceFloatingSchedulePlacementResponse
    | OccurrenceNamedZoneSchedulePlacementResponse
    | OccurrenceAbsoluteSchedulePlacementResponse
    | OccurrenceCoarseSchedulePlacementResponse,
    Field(discriminator="kind"),
]


class OccurrenceScheduleResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    occurrence_ref: UUID
    schedule_ref: UUID
    placement_material_state_ref: UUID
    placement: OccurrenceSchedulePlacementResponse
    replayed: bool = False


class CalendarOccurrenceCoordinate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    family_code: Literal["calendar_wall_clock"] = "calendar_wall_clock"
    generated_date: date
    generated_wall_time: time | None = None
    clock_basis_code: Literal["floating_local", "named_zone", "absolute_utc"]
    zone_id: str | None = Field(default=None, min_length=1, max_length=200)
    resolved_at: datetime | None = None


class ElapsedOccurrenceCoordinate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    family_code: Literal["elapsed_interval"] = "elapsed_interval"
    expected_at: datetime


class QuotaOccurrenceCoordinate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    family_code: Literal["quota_per_period"] = "quota_per_period"
    period_start_date: date
    period_end_date_exclusive: date
    frame_code: Literal["floating_local", "named_zone", "absolute_utc"]
    zone_id: str | None = Field(default=None, min_length=1, max_length=200)


class CyclicOccurrenceCoordinate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    family_code: Literal["cyclic_positional"] = "cyclic_positional"
    generated_date: date
    position_index: int = Field(ge=0)


OccurrenceCoordinateResponse = Annotated[
    CalendarOccurrenceCoordinate
    | ElapsedOccurrenceCoordinate
    | QuotaOccurrenceCoordinate
    | CyclicOccurrenceCoordinate,
    Field(discriminator="family_code"),
]


class OccurrenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    occurrence_ref: UUID
    source_native_ref: UUID
    governing_recurrence_state_ref: UUID | None
    origin_code: Literal["recurrence_generated", "explicit_extra"]
    coordinate: OccurrenceCoordinateResponse | None
    skipped: bool
    skip_reason: str | None
    skipped_at: datetime | None


class OccurrenceEditInventoryResponse(BaseModel):
    """Self-owned, fully enumerated *materialized* instances, not write permission."""

    model_config = ConfigDict(extra="forbid")
    selected_occurrence_ref: UUID
    source_native_ref: UUID
    captured_at: datetime
    occurrences: list[OccurrenceResponse]
    materialized_only: Literal[True] = True
    apply_authorized: Literal[False] = False


class ScopedProfileEditCommand(BaseModel):
    """One authoritative metadata edit with selected-anchor semantics."""

    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=0)
    expected_recurrence_state_ref: UUID | None
    scope_code: Literal["only_this", "this_and_following", "from_next"]
    profile_patch: dict[str, str | None] = Field(min_length=1, max_length=4)
    expected_preview_fingerprint: str | None = Field(default=None, min_length=32, max_length=32)


class ScopedProfileEditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int
    source_native_ref: UUID
    selected_occurrence_ref: UUID
    target_occurrence_refs: list[UUID]
    excluded_occurrence_refs: list[UUID] = Field(default_factory=list)
    accepted_at: datetime
    replayed: bool


class RecurringSeriesEditCommand(BaseModel):
    worlds: WorldChange | None = None
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=0)
    expected_recurrence_state_ref: UUID
    scope_code: Literal["this_and_following", "from_next"]
    recurrence: CalendarRecurrenceRequest
    structure_snapshot: dict[str, object] = Field(min_length=1)
    profile_patch: dict[str, str | None] | None = None
    expected_preview_fingerprint: str | None = Field(default=None, min_length=64, max_length=64)

    @model_validator(mode="after")
    def named_sessions(self) -> RecurringSeriesEditCommand:
        template = self.structure_snapshot.get("activity_template")
        if isinstance(template, dict):
            self.structure_snapshot = {
                **self.structure_snapshot,
                "activity_template": named_planned_session_template(template),
            }
        agenda = self.structure_snapshot.get("agenda_parts")
        if isinstance(agenda, list) and all(isinstance(part, str) for part in agenda):
            self.structure_snapshot = {
                **self.structure_snapshot,
                "agenda_parts": [
                    part.strip() or f"Scaletta {index}"
                    for index, part in enumerate(agenda, start=1)
                ],
            }
        return self


class RecurringSeriesEditResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_native_ref: UUID
    recurrence_state_ref: UUID
    superseded_count: int
    protected_count: int
    preserved_occurrence_ref: UUID | None
    replayed: bool


class ScopedProfileEditStateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    selected_occurrence_ref: UUID
    source_native_ref: UUID
    edit_revision: int
    recurrence_state_ref: UUID | None
    current_profile_patch: dict[str, str | None]


class EventOccurrenceParticipant(BaseModel):
    model_config = ConfigDict(extra="forbid")

    person_ref: UUID | Literal["self"]
    requirement_code: Literal["required", "optional"]


class EventOccurrenceNewLifeArea(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    color_code: str | None = Field(default=None, pattern=r"^#[0-9A-F]{6}$")

    @model_validator(mode="after")
    def valid_name(self) -> EventOccurrenceNewLifeArea:
        if self.name != self.name.strip() or not self.name.strip():
            raise ValueError("Life Area name must be nonempty and trimmed.")
        return self


class EventOccurrenceLocalStructure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agenda_parts: list[str] = Field(max_length=100)
    life_area_ref: UUID | None
    expected_participants: list[EventOccurrenceParticipant] = Field(max_length=100)
    new_life_area: EventOccurrenceNewLifeArea | None = None

    @model_validator(mode="after")
    def distinct_area_intent(self) -> EventOccurrenceLocalStructure:
        if self.new_life_area is not None and self.life_area_ref is not None:
            raise ValueError("Select an existing Life Area or create a new one, not both.")
        return self


class EventOccurrenceLocalEditCommand(BaseModel):
    worlds: WorldChange | None = None
    model_config = ConfigDict(extra="forbid")

    operation_id: str = Field(min_length=1, max_length=140)
    expected_revision: int = Field(ge=0)
    expected_recurrence_state_ref: UUID | None
    profile_patch: dict[str, str | None] = Field(default_factory=dict, max_length=4)
    structure: EventOccurrenceLocalStructure
    schedule: EventAtomicScheduleChange | None = None
    placement_lock: EventAtomicPlacementLockChange | None = None
    reminder: EventAtomicReminderChange | None = None
    reality: RealityPolicyCommand | None = None
    objectives: ActivityObjectiveBatchCommand | None = None


class ScopedProfileEditProtectedOccurrence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    occurrence_ref: UUID
    reason: Literal["registration", "skipped", "local_change", "legacy_unknown"]
    expected_at: datetime


class RecurringSeriesEditPreviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_native_ref: UUID
    owner_kind: Literal["routine", "event"]
    selected_occurrence_ref: UUID
    target_occurrence_refs: list[UUID]
    protected_occurrences: list[ScopedProfileEditProtectedOccurrence]
    new_expected_count: int
    fingerprint: str


class RecurringSeriesSourceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_native_ref: UUID
    owner_kind: Literal["routine", "event"]
    edit_revision: int
    recurrence_state_ref: UUID
    recurrence: CalendarRecurrenceRequest
    structure_snapshot: dict[str, object]
    title: str
    selected_date: date
    description: str | None
    location: str | None
    color_code: str | None
    remaining_including_selected: int | None
    remaining_after_selected: int | None


class ScopedProfileEditPreviewResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_native_ref: UUID
    edit_revision: int
    recurrence_state_ref: UUID | None
    selected_protection: Literal["registration", "skipped", "local_change", "legacy_unknown"] | None
    target_occurrence_refs: list[UUID]
    protected_occurrences: list[ScopedProfileEditProtectedOccurrence]
    fingerprint: str


class MaterializedActivityOriginResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activity_ref: UUID
    occurrence_ref: UUID | None


class OccurrenceCheckpointResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_native_ref: UUID
    start_date: date
    end_date_exclusive: date
    effective_zone_id: str
    occurrences: list[OccurrenceResponse]
    accepted_at: datetime
    replayed: bool


class OccurrenceMutationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    occurrence: OccurrenceResponse
    accepted_at: datetime
    replayed: bool


class StructuralExclusionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation_id: str = Field(min_length=1, max_length=200)
    governing_recurrence_state_ref: UUID
    coordinate: Annotated[
        CalendarOccurrenceCoordinate | ElapsedOccurrenceCoordinate | CyclicOccurrenceCoordinate,
        Field(discriminator="family_code"),
    ]


class StructuralExclusionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    exclusion_ref: UUID
    source_native_ref: UUID
    governing_recurrence_state_ref: UUID
    coordinate: (
        CalendarOccurrenceCoordinate | ElapsedOccurrenceCoordinate | CyclicOccurrenceCoordinate
    )
    accepted_at: datetime
    replayed: bool


def _application(request: Request) -> OccurrenceApplication:
    return OccurrenceApplication(request.app.state.database_runtime.session_factory)


Application = Annotated[OccurrenceApplication, Depends(_application)]


def _materialization_application(
    request: Request,
) -> RoutineOccurrenceMaterializationApplication:
    return RoutineOccurrenceMaterializationApplication(
        request.app.state.database_runtime.session_factory
    )


MaterializationApplication = Annotated[
    RoutineOccurrenceMaterializationApplication, Depends(_materialization_application)
]
_Errors = (
    OccurrenceInputError,
    OccurrenceOperationReuseError,
    OccurrenceSourceNotFoundError,
    OccurrenceAlreadySkippedError,
    OccurrenceMaterializedConflictError,
    OccurrenceCheckpointLimitError,
    OccurrencePersistenceError,
    OccurrenceSourceInactiveError,
    OccurrenceEditInventoryLimitError,
)


def _problem(exc: Exception) -> ProblemError:
    if isinstance(exc, OccurrenceEditInventoryLimitError):
        return ProblemError(
            status=422,
            code="temporal.occurrence.edit_inventory_limit",
            category="validation",
            title="Recurrence edit inventory too large",
            detail=str(exc),
        )
    if isinstance(exc, OccurrenceInputError):
        return ProblemError(
            status=422,
            code="temporal.occurrence.invalid_input",
            category="validation",
            title="Occurrence command rejected",
            detail=str(exc),
        )
    if isinstance(exc, OccurrenceCheckpointLimitError):
        return ProblemError(
            status=422,
            code="temporal.occurrence.checkpoint_limit",
            category="validation",
            title="Occurrence checkpoint is too dense",
            detail=str(exc),
        )
    if isinstance(exc, OccurrenceOperationReuseError):
        return ProblemError(
            status=409,
            code="temporal.occurrence.operation_id_reused",
            category="conflict",
            title="Occurrence operation id reused",
            detail="Use a fresh operation id for a different intent.",
        )
    if isinstance(exc, OccurrenceAlreadySkippedError):
        return ProblemError(
            status=409,
            code="temporal.occurrence.already_skipped",
            category="conflict",
            title="Occurrence already skipped",
            detail="Skip is an immutable disposition, not a delete or source cancellation.",
        )
    if isinstance(exc, OccurrenceMaterializedConflictError):
        return ProblemError(
            status=409,
            code="temporal.occurrence.exclusion_materialized",
            category="conflict",
            title="Occurrence is already materialized",
            detail="Use the one-Occurrence skip/exception path; structural exclusion is pre-generation only.",
        )
    if isinstance(exc, OccurrenceSourceNotFoundError):
        return ProblemError(
            status=404,
            code="temporal.occurrence.unavailable",
            category="not_found",
            title="Occurrence unavailable",
            detail="The source or Occurrence is not available in this account.",
        )
    if isinstance(exc, OccurrenceSourceInactiveError):
        return ProblemError(
            status=409,
            code="temporal.occurrence.source_inactive",
            category="conflict",
            title="Routine is not active",
            detail="Resume the Routine before creating future or extra Occurrences.",
        )
    return ProblemError(
        status=503,
        code="temporal.occurrence.persistence_unavailable",
        category="service",
        title="Occurrence persistence unavailable",
        detail="Canonical Occurrence state could not be read or written.",
        retryable=True,
    )


def _response(value: OccurrenceView) -> OccurrenceResponse:
    payload = asdict(value)
    return OccurrenceResponse(**payload)


def _domain_coordinate(
    value: CalendarOccurrenceCoordinate | ElapsedOccurrenceCoordinate | CyclicOccurrenceCoordinate,
) -> CalendarCoordinate | ElapsedCoordinate | CyclicCoordinate:
    if isinstance(value, CalendarOccurrenceCoordinate):
        return CalendarCoordinate(**value.model_dump())
    if isinstance(value, ElapsedOccurrenceCoordinate):
        return ElapsedCoordinate(**value.model_dump())
    return CyclicCoordinate(**value.model_dump())


async def _checkpoint(
    owner: Literal["routine", "event"],
    source_ref: UUID,
    payload: OccurrenceCheckpointRequest,
    context: DanteContext,
    application: OccurrenceApplication,
    response: Response,
) -> OccurrenceCheckpointResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        value = await application.checkpoint(
            owner=owner,
            self_person_ref=context.self_person_ref,
            source_ref=source_ref,
            operation_id=payload.operation_id,
            start_date=payload.start_date,
            end_date_exclusive=payload.end_date_exclusive,
            effective_zone_id=payload.effective_zone_id,
        )
        return OccurrenceCheckpointResponse(
            source_native_ref=value.source_native_ref,
            start_date=value.start_date,
            end_date_exclusive=value.end_date_exclusive,
            effective_zone_id=value.effective_zone_id,
            occurrences=[_response(item) for item in value.occurrences],
            accepted_at=value.accepted_at,
            replayed=value.replayed,
        )
    except _Errors as exc:
        raise _problem(exc) from exc


@router.post(
    "/routines/{routine_ref}/occurrences/checkpoint",
    response_model=OccurrenceCheckpointResponse,
    operation_id="temporal_checkpoint_routine_occurrences",
)
async def checkpoint_routine_occurrences(
    routine_ref: UUID,
    payload: OccurrenceCheckpointRequest,
    context: MutatingContext,
    application: Application,
    response: Response,
) -> OccurrenceCheckpointResponse:
    return await _checkpoint("routine", routine_ref, payload, context, application, response)


@router.post(
    "/events/{event_ref}/occurrences/checkpoint",
    response_model=OccurrenceCheckpointResponse,
    operation_id="temporal_checkpoint_event_occurrences",
)
async def checkpoint_event_occurrences(
    event_ref: UUID,
    payload: OccurrenceCheckpointRequest,
    context: MutatingContext,
    application: Application,
    response: Response,
) -> OccurrenceCheckpointResponse:
    return await _checkpoint("event", event_ref, payload, context, application, response)


@router.post(
    "/occurrences/checkpoint",
    response_model=OccurrenceWindowCheckpointResponse,
    operation_id="temporal_checkpoint_occurrence_window",
)
async def checkpoint_occurrence_window(
    payload: OccurrenceWindowCheckpointRequest,
    context: MutatingContext,
    materialization: MaterializationApplication,
    response: Response,
) -> OccurrenceWindowCheckpointResponse:
    """Checkpoint sources and apply recurring Activity Schedule/Reminder policy."""
    response.headers["Cache-Control"] = "no-store"
    try:
        value: OccurrenceWindowCheckpoint = await materialization.checkpoint_window(
            self_person_ref=context.self_person_ref,
            operation_id=payload.operation_id,
            start_date=payload.start_date,
            end_date_exclusive=payload.end_date_exclusive,
            effective_zone_id=context.effective_zone_id,
        )
        return OccurrenceWindowCheckpointResponse(**asdict(value))
    except _Errors as exc:
        raise _problem(exc) from exc


def _schedule_placement_response(
    placement: SchedulePlacement,
) -> OccurrenceSchedulePlacementResponse:
    if isinstance(placement, DateSpanPlacement):
        return OccurrenceDateSpanSchedulePlacementResponse(
            start_date=placement.start_date,
            end_date_exclusive=placement.end_date_exclusive,
        )
    if isinstance(placement, FloatingLocalIntervalPlacement):
        return OccurrenceFloatingSchedulePlacementResponse(
            starts_local_at=placement.starts_local_at,
            ends_local_at=placement.ends_local_at,
        )
    if isinstance(placement, NamedZoneLocalIntervalPlacement):
        if placement.resolved_start_at is None or placement.resolved_end_at is None:
            raise ValueError("accepted named-zone placement is unresolved")
        return OccurrenceNamedZoneSchedulePlacementResponse(
            starts_local_at=placement.starts_local_at,
            ends_local_at=placement.ends_local_at,
            zone_id=placement.zone_id,
            resolved_start_at=placement.resolved_start_at,
            resolved_end_at=placement.resolved_end_at,
        )
    if isinstance(placement, AbsoluteIntervalPlacement):
        return OccurrenceAbsoluteSchedulePlacementResponse(
            starts_at=placement.starts_at,
            ends_at=placement.ends_at,
        )
    if isinstance(placement, CoarseLocalPeriodPlacement):
        return OccurrenceCoarseSchedulePlacementResponse(
            local_date=placement.local_date,
            period=placement.period,
        )
    raise TypeError(f"unsupported accepted Schedule placement: {type(placement).__name__}")


@router.post(
    "/occurrences/{occurrence_ref}/schedule",
    response_model=OccurrenceScheduleResponse,
    status_code=201,
    operation_id="temporal_establish_occurrence_schedule",
)
async def establish_occurrence_schedule(
    occurrence_ref: UUID,
    payload: EstablishOccurrenceScheduleRequest,
    context: MutatingContext,
    application: TemporalScheduleApplicationDependency,
    response: Response,
) -> OccurrenceScheduleResponse:
    """Attach one accepted shared Schedule placement to a canonical Occurrence."""
    response.headers["Cache-Control"] = "no-store"
    try:
        placement = _placement_from_request(payload.placement)
        value = await application.establish_schedule(
            self_person_ref=context.self_person_ref,
            operation_id=payload.operation_id,
            subject_native_ref=NativeRef(occurrence_ref),
            placement=placement,
        )
    except ScheduleInputError as exc:
        raise ProblemError(
            status=422,
            code="temporal.occurrence.schedule_invalid",
            category="validation",
            title="Invalid Occurrence Schedule",
            detail=str(exc),
        ) from exc
    except ScheduleNotFoundError as exc:
        raise ProblemError(
            status=404,
            code="temporal.occurrence.unavailable",
            category="not_found",
            title="Occurrence unavailable",
            detail="The Occurrence is unavailable in the current self scope.",
        ) from exc
    except ScheduleOperationIdReuseError as exc:
        raise ProblemError(
            status=409,
            code="temporal.occurrence.schedule_operation_id_reused",
            category="conflict",
            title="Occurrence Schedule operation conflict",
            detail="Use a new operation id for a different Schedule intent.",
        ) from exc
    except SchedulePersistenceError as exc:
        raise ProblemError(
            status=503,
            code="temporal.occurrence.schedule_unavailable",
            category="service",
            title="Occurrence Schedule unavailable",
            detail="Canonical Occurrence Schedule state could not be persisted.",
            retryable=True,
        ) from exc
    if value.replayed:
        response.status_code = 200
    return OccurrenceScheduleResponse(
        occurrence_ref=value.subject_native_ref,
        schedule_ref=value.schedule_ref,
        placement_material_state_ref=value.material_state_ref,
        placement=_schedule_placement_response(value.placement),
        replayed=value.replayed,
    )


async def _extra(
    owner: Literal["routine", "event"],
    source_ref: UUID,
    payload: ExplicitExtraOccurrenceRequest,
    context: DanteContext,
    application: OccurrenceApplication,
    response: Response,
) -> OccurrenceMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        value = await application.create_extra(
            owner=owner,
            self_person_ref=context.self_person_ref,
            source_ref=source_ref,
            operation_id=payload.operation_id,
        )
        return OccurrenceMutationResponse(
            occurrence=_response(value.occurrence),
            accepted_at=value.accepted_at,
            replayed=value.replayed,
        )
    except _Errors as exc:
        raise _problem(exc) from exc


@router.post(
    "/routines/{routine_ref}/occurrences/extra",
    response_model=OccurrenceMutationResponse,
    operation_id="temporal_create_routine_extra_occurrence",
)
async def create_routine_extra_occurrence(
    routine_ref: UUID,
    payload: ExplicitExtraOccurrenceRequest,
    context: MutatingContext,
    application: Application,
    response: Response,
) -> OccurrenceMutationResponse:
    return await _extra("routine", routine_ref, payload, context, application, response)


@router.post(
    "/events/{event_ref}/occurrences/extra",
    response_model=OccurrenceMutationResponse,
    operation_id="temporal_create_event_extra_occurrence",
)
async def create_event_extra_occurrence(
    event_ref: UUID,
    payload: ExplicitExtraOccurrenceRequest,
    context: MutatingContext,
    application: Application,
    response: Response,
) -> OccurrenceMutationResponse:
    return await _extra("event", event_ref, payload, context, application, response)


@router.get(
    "/occurrences/{occurrence_ref}",
    response_model=OccurrenceResponse,
    operation_id="temporal_get_occurrence",
)
async def get_occurrence(
    occurrence_ref: UUID, context: Context, application: Application, response: Response
) -> OccurrenceResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        return _response(
            await application.get(
                self_person_ref=context.self_person_ref, occurrence_ref=occurrence_ref
            )
        )
    except _Errors as exc:
        raise _problem(exc) from exc


@router.get(
    "/occurrences/{occurrence_ref}/edit-inventory",
    response_model=OccurrenceEditInventoryResponse,
    operation_id="temporal_get_occurrence_edit_inventory",
)
async def get_occurrence_edit_inventory(
    occurrence_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> OccurrenceEditInventoryResponse:
    """Do not infer that as-yet-unmaterialized future occurrences are covered."""

    response.headers["Cache-Control"] = "no-store"
    application = OccurrenceEditInventoryApplication(
        request.app.state.database_runtime.session_factory
    )
    try:
        view = await application.read(
            self_person_ref=context.self_person_ref,
            selected_occurrence_ref=occurrence_ref,
        )
    except _Errors as exc:
        raise _problem(exc) from exc
    return OccurrenceEditInventoryResponse(
        selected_occurrence_ref=view.selected_occurrence_ref,
        source_native_ref=view.source_native_ref,
        captured_at=view.captured_at,
        occurrences=[_response(item) for item in view.occurrences],
    )


def _scoped_edit_problem(exc: DBAPIError) -> ProblemError:
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if constraint == "occurrence_edit_unavailable":
        return ProblemError(
            status=404,
            code="temporal.recurrence_edit.unavailable",
            category="not_found",
            title="Occurrence unavailable",
            detail="The selected Occurrence is unavailable in this account.",
        )
    if constraint in {
        "pk_occurrence_profile_edit",
        "occurrence_edit_stale",
        "occurrence_edit_recurrence_stale",
        "occurrence_edit_future_conflict",
        "occurrence_edit_preview_stale",
        "occurrence_edit_selected_facts",
        "schedule_placement_lock_stale",
        "schedule_placement_lock_schedule_unavailable",
    }:
        return ProblemError(
            status=409,
            code="temporal.recurrence_edit.conflict",
            category="conflict",
            title="Recurring edit conflict",
            detail="The recurring source or a protected future instance changed. Reload and review.",
        )
    if constraint in {
        "occurrence_edit_invalid",
        "occurrence_edit_invalid_patch",
        "occurrence_edit_invalid_zone",
        "occurrence_edit_unresolved_zone",
        "occurrence_edit_unordered_coordinate",
        "occurrence_edit_dst_gap",
        "occurrence_edit_not_generated",
        "recurrence_edit_inventory_limit",
    }:
        return ProblemError(
            status=422,
            code="temporal.recurrence_edit.invalid",
            category="validation",
            title="Recurring edit cannot be applied",
            detail="The requested scope or coordinate cannot be safely accepted.",
        )
    return ProblemError(
        status=503,
        code="temporal.recurrence_edit.persistence_unavailable",
        category="service",
        title="Recurring edit unavailable",
        detail="The scoped edit could not be completed safely.",
        retryable=True,
    )


@router.get(
    "/occurrences/{occurrence_ref}/profile-edit-state",
    response_model=ScopedProfileEditStateResponse,
    operation_id="temporal_get_occurrence_profile_edit_state",
)
async def get_occurrence_profile_edit_state(
    occurrence_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> ScopedProfileEditStateResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.get_self_occurrence_edit_revision(:actor,:occ)"),
                        {"actor": context.self_person_ref, "occ": occurrence_ref},
                    )
                )
                .mappings()
                .one()
            )
            patch = await session.scalar(
                text("SELECT dante.get_self_occurrence_profile_patch(:actor,:occ)"),
                {"actor": context.self_person_ref, "occ": occurrence_ref},
            )
    except DBAPIError as exc:
        raise _scoped_edit_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise ProblemError(
            status=503,
            code="temporal.recurrence_edit.read_failed",
            category="service",
            title="Recurring edit read unavailable",
            detail="Could not read recurring edit state.",
            retryable=True,
        ) from exc
    return ScopedProfileEditStateResponse(
        selected_occurrence_ref=occurrence_ref,
        source_native_ref=row["source_native_ref"],
        edit_revision=int(row["edit_revision"]),
        recurrence_state_ref=row["recurrence_state_ref"],
        current_profile_patch={
            key: value for key, value in (patch or {}).items() if key != "event_local"
        },
    )


@router.post(
    "/occurrences/{occurrence_ref}/event-local-edit",
    response_model=ScopedProfileEditResponse,
    operation_id="temporal_accept_event_occurrence_local_edit",
)
async def accept_event_occurrence_local_edit(
    occurrence_ref: UUID,
    body: EventOccurrenceLocalEditCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ScopedProfileEditResponse:
    """One owner-checked revision of selected Event metadata and local policy."""
    response.headers["Cache-Control"] = "no-store"
    # A checkpoint can commit between the first read and the source gate.
    # Retry only a confirmed transaction abort, never a lost response or a
    # stale user revision. Each attempt rechecks ownership and the full CAS.
    for attempt in range(3):
        try:
            return await _event_local_edit_once(occurrence_ref, body, context, request)
        except ProblemError as exc:
            if attempt == 2 or not restartable(exc):
                raise
            await asyncio.sleep(0.025 * (2**attempt))
    raise AssertionError("Unreachable retry state.")


async def _event_local_edit_once(
    occurrence_ref: UUID,
    body: EventOccurrenceLocalEditCommand,
    context: DanteContext,
    request: Request,
) -> ScopedProfileEditResponse:
    actor = context.self_person_ref
    patch = body.profile_patch
    color_code = patch.get("color_code")
    if not set(patch).issubset({"title", "description", "location", "color_code"}):
        raise _problem(OccurrenceInputError("Invalid Event metadata patch."))
    if (
        ("title" in patch and (not patch["title"] or patch["title"] != patch["title"].strip()))
        or any(
            value is not None and (not value or value != value.strip())
            for key, value in patch.items()
            if key in {"description", "location"}
        )
        or (
            color_code is not None
            and (
                len(color_code) != 7
                or not color_code.startswith("#")
                or any(ch not in "0123456789ABCDEF" for ch in color_code[1:])
            )
        )
    ):
        raise _problem(OccurrenceInputError("Invalid Event metadata patch."))
    if any(
        not item or item != item.strip() or len(item) > 1000 for item in body.structure.agenda_parts
    ):
        raise _problem(OccurrenceInputError("Invalid Event Agenda."))
    people = [str(item.person_ref) for item in body.structure.expected_participants]
    if len(people) != len(set(people)):
        raise _problem(OccurrenceInputError("Duplicate Event participant."))
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
            occurrence = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.get_self_occurrence(:actor,:occurrence)"),
                        {"actor": actor, "occurrence": occurrence_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if occurrence is None or occurrence["skipped"]:
                raise RecurringSeriesEditConflictError("Event instance is unavailable.")
            if (
                await _read_event_in_session(
                    session,
                    self_person_ref=actor,
                    event_ref=NativeRef(occurrence["source_native_ref"]),
                )
                is None
            ):
                raise RecurringSeriesEditConflictError("Event source is unavailable.")
            if occurrence["governing_recurrence_state_ref"] != body.expected_recurrence_state_ref:
                # A converted first Event remains one physical, editable
                # Occurrence (and keeps its original Schedule) across
                # series-state revisions. Its generated state is historical;
                # the browser's edit context correctly uses the CURRENT
                # source recurrence state instead. Admit this difference only
                # through the owner-scoped first-Occurrence binding. The
                # canonical acceptance function below still rechecks the
                # expected current state/revision atomically under source lock.
                first_linked = await session.scalar(
                    text(
                        "SELECT EXISTS("
                        "SELECT 1 FROM "
                        "dante.get_self_event_recurring_first_by_occurrence("
                        ":actor,:occurrence) AS linked "
                        "WHERE linked.source_event_ref=:source)"
                    ),
                    {
                        "actor": actor,
                        "occurrence": occurrence_ref,
                        "source": occurrence["source_native_ref"],
                    },
                )
                if not first_linked:
                    raise RecurringSeriesEditConflictError("Event recurrence changed.")
            protection = await session.scalar(
                text("SELECT dante.get_self_occurrence_edit_protection(:actor,:occurrence)"),
                {"actor": actor, "occurrence": occurrence_ref},
            )
            if protection == "registration":
                raise RecurringSeriesEditConflictError(
                    "Recorded Event instance cannot change its local structure."
                )
            source_ref = occurrence["source_native_ref"]
            await session.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
                {"key": f"dante:recurrence-materialization:{source_ref}"},
            )
            await lock_roots(session, actor)
            available = {
                str(row[0])
                for row in (
                    await session.execute(
                        text("SELECT person_ref FROM dante.list_self_person_referents(:actor)"),
                        {"actor": actor},
                    )
                ).all()
            }
            available.add("self")
            if any(person not in available for person in people):
                raise RecurringSeriesEditConflictError("Event participant is unavailable.")
            if body.structure.life_area_ref is not None:
                area = await session.scalar(
                    text(
                        "SELECT life_area_ref FROM dante.list_self_life_areas(:actor) "
                        "WHERE life_area_ref=:area"
                    ),
                    {"actor": actor, "area": body.structure.life_area_ref},
                )
                if area is None:
                    raise RecurringSeriesEditConflictError("Event Life Area is unavailable.")
            # Event-local assignment and new area must commit or roll back
            # together with the Occurrence profile, schedule and objectives.
            local = body.structure.model_dump(mode="json", exclude={"new_life_area"})
            if body.structure.new_life_area is not None:
                new_area = body.structure.new_life_area
                area_ref = await create_life_area_in_session(
                    session,
                    actor=actor,
                    operation_id=body.operation_id,
                    name=new_area.name,
                    color_code=new_area.color_code,
                )
                local["life_area_ref"] = str(area_ref)
            target_schedule = (
                body.schedule.schedule_ref
                if body.schedule is not None
                else body.reminder.schedule_ref
                if body.reminder is not None
                else body.placement_lock.schedule_ref
                if body.placement_lock is not None
                else None
            )
            if target_schedule is not None:
                owned_schedule = await session.scalar(
                    text(
                        "SELECT dante.is_self_event_occurrence_schedule("
                        ":actor,:occurrence,:schedule)"
                    ),
                    {
                        "actor": actor,
                        "schedule": target_schedule,
                        "occurrence": occurrence_ref,
                    },
                )
                if (
                    not owned_schedule
                    or (
                        body.schedule is not None
                        and body.reminder is not None
                        and body.schedule.schedule_ref != body.reminder.schedule_ref
                    )
                    or (
                        body.placement_lock is not None
                        and body.placement_lock.schedule_ref != target_schedule
                    )
                ):
                    raise RecurringSeriesEditConflictError("Event instance Schedule changed.")
            accepted = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.accept_self_occurrence_profile_edit("
                            ":actor,:selected,:operation,:expected,:recurrence,'only_this',"
                            ":zone,CAST(:patch AS jsonb))"
                        ),
                        {
                            "actor": actor,
                            "selected": occurrence_ref,
                            "operation": body.operation_id,
                            "expected": body.expected_revision,
                            "recurrence": body.expected_recurrence_state_ref,
                            "zone": context.effective_zone_id,
                            "patch": json.dumps({**patch, "event_local": local}, sort_keys=True),
                        },
                    )
                )
                .mappings()
                .one()
            )
            if accepted["replayed"]:
                return ScopedProfileEditResponse(**dict(accepted))

            if body.worlds is not None:
                await WorldLinks(session, context.principal.account_ref, actor).edit(
                    "occurrence", occurrence_ref, body.worlds
                )

            async def configure_reminder(change: EventAtomicReminderChange) -> None:
                await ScheduleReminderApplication(
                    request.app.state.database_runtime.session_factory
                ).configure(
                    self_person_ref=actor,
                    schedule_ref=ScopedRecordRef(change.schedule_ref),
                    operation_id=f"{body.operation_id}:reminder",
                    expected_material_state_ref=(
                        MaterialStateRef(change.expected_state_ref)
                        if change.expected_state_ref is not None
                        else None
                    ),
                    enabled=change.enabled,
                    lead_minutes=change.lead_minutes,
                    session=session,
                )

            if body.reminder is not None and not body.reminder.enabled:
                await configure_reminder(body.reminder)
            if body.placement_lock is not None and not body.placement_lock.locked:
                await session.execute(
                    text(
                        "SELECT * FROM dante.set_self_schedule_placement_lock("
                        ":actor,:schedule,false,:revision)"
                    ),
                    {
                        "actor": actor,
                        "schedule": body.placement_lock.schedule_ref,
                        "revision": body.placement_lock.expected_revision,
                    },
                )
            if body.schedule is not None:
                await revise_schedule_in_session(
                    session,
                    self_person_ref=actor,
                    operation_id=f"{body.operation_id}:schedule",
                    schedule_ref=ScopedRecordRef(body.schedule.schedule_ref),
                    expected_material_state_ref=MaterialStateRef(
                        body.schedule.expected_material_state_ref
                    ),
                    placement=_event_placement_from_request(body.schedule.placement),
                )
            if body.reminder is not None and body.reminder.enabled:
                await configure_reminder(body.reminder)
            if body.placement_lock is not None and body.placement_lock.locked:
                await session.execute(
                    text(
                        "SELECT * FROM dante.set_self_schedule_placement_lock("
                        ":actor,:schedule,true,:revision)"
                    ),
                    {
                        "actor": actor,
                        "schedule": body.placement_lock.schedule_ref,
                        "revision": body.placement_lock.expected_revision,
                    },
                )
            if body.reality is not None:
                change = body.reality
                intent = {
                    "version": 1,
                    "subject_kind": "occurrence",
                    "subject_native_ref": str(occurrence_ref),
                    "mode_code": change.mode_code,
                    "expected_state_ref": (
                        str(change.expected_state_ref)
                        if change.expected_state_ref is not None
                        else None
                    ),
                }
                await session.execute(
                    text(
                        "SELECT * FROM dante.set_self_reality_review_policy("
                        ":actor,:operation,:fingerprint,'occurrence',:subject,:state,:mode,:expected)"
                    ),
                    {
                        "actor": actor,
                        "operation": f"{body.operation_id}:reality",
                        "fingerprint": reality_fingerprint(intent),
                        "subject": occurrence_ref,
                        "state": uuid7(),
                        "mode": change.mode_code,
                        "expected": change.expected_state_ref,
                    },
                )
            if body.objectives is not None:
                await apply_event_occurrence_objective_edits_in_session(
                    session,
                    actor=actor,
                    subject_ref=occurrence_ref,
                    payload=body.objectives,
                    effective_zone_id=context.effective_zone_id,
                )
            return ScopedProfileEditResponse(**dict(accepted))
    except DBAPIError as exc:
        raise _scoped_edit_problem(exc) from exc
    except (SQLAlchemyError, UnprotectedError) as exc:
        raise _series_problem(exc) from exc
    except RecurringSeriesEditConflictError as exc:
        raise _series_problem(exc) from exc
    except (ScheduleInputError, ScheduleReminderInputError) as exc:
        raise ProblemError(
            status=422,
            code="temporal.event_edit.invalid_change",
            category="validation",
            title="Invalid Event change",
            detail=str(exc),
        ) from exc
    except (
        ScheduleNotFoundError,
        ScheduleOperationIdReuseError,
        SchedulePlacementLockedError,
        ScheduleRevisionConflictError,
        ScheduleReminderConflictError,
        ScheduleReminderNotFoundError,
    ) as exc:
        raise ProblemError(
            status=409,
            code="temporal.event_edit.conflict",
            category="conflict",
            title="Event changed",
            detail="Reload the selected Event instance before saving.",
        ) from exc
    except (SchedulePersistenceError, ScheduleReminderPersistenceError) as exc:
        raise ProblemError(
            status=503,
            code="temporal.event_edit.unavailable",
            category="service",
            title="Event unavailable",
            detail="The selected Event edit could not be saved.",
            retryable=True,
        ) from exc


@router.get(
    "/occurrences/{occurrence_ref}/profile-edit-preview",
    response_model=ScopedProfileEditPreviewResponse,
    operation_id="temporal_get_occurrence_profile_edit_preview",
)
async def get_occurrence_profile_edit_preview(
    occurrence_ref: UUID,
    scope_code: Literal["only_this", "this_and_following", "from_next"],
    context: Context,
    request: Request,
    response: Response,
) -> ScopedProfileEditPreviewResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.get_self_occurrence_profile_edit_preview("
                            ":actor,:selected,:scope,:zone)"
                        ),
                        {
                            "actor": context.self_person_ref,
                            "selected": occurrence_ref,
                            "scope": scope_code,
                            "zone": context.effective_zone_id,
                        },
                    )
                )
                .mappings()
                .one()
            )
    except DBAPIError as exc:
        raise _scoped_edit_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise _problem(OccurrencePersistenceError()) from exc
    return ScopedProfileEditPreviewResponse(**dict(row))


@router.get(
    "/activities/{activity_ref}/recurrence-origin",
    response_model=MaterializedActivityOriginResponse,
    operation_id="temporal_get_materialized_activity_occurrence",
)
async def get_materialized_activity_occurrence(
    activity_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> MaterializedActivityOriginResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            owned = await session.scalar(
                text("SELECT activity_ref FROM dante.get_self_activity_profile(:actor,:activity)"),
                {"actor": context.self_person_ref, "activity": activity_ref},
            )
            if owned is None:
                raise OccurrenceSourceNotFoundError()
            origin = await session.scalar(
                text("SELECT dante.get_self_materialized_activity_occurrence(:actor,:activity)"),
                {"actor": context.self_person_ref, "activity": activity_ref},
            )
    except OccurrenceSourceNotFoundError as exc:
        raise _problem(exc) from exc
    except DBAPIError as exc:
        raise _scoped_edit_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise _problem(OccurrencePersistenceError()) from exc
    return MaterializedActivityOriginResponse(
        activity_ref=activity_ref,
        occurrence_ref=origin,
    )


@router.post(
    "/occurrences/{occurrence_ref}/profile-edit",
    response_model=ScopedProfileEditResponse,
    operation_id="temporal_accept_occurrence_profile_edit",
)
async def accept_occurrence_profile_edit(
    occurrence_ref: UUID,
    body: ScopedProfileEditCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> ScopedProfileEditResponse:
    """One atomic source-lock/CAS operation, never a client supplied target list."""
    response.headers["Cache-Control"] = "no-store"
    patch = body.profile_patch
    if body.scope_code != "only_this" and body.expected_preview_fingerprint is None:
        raise _problem(OccurrenceInputError("Review the affected instances before saving."))
    if not set(patch).issubset({"title", "description", "location", "color_code"}):
        raise _problem(OccurrenceInputError("Only profile metadata can be edited here."))
    if (
        (
            "title" in patch
            and (
                patch["title"] is None
                or not patch["title"]
                or patch["title"] != patch["title"].strip()
            )
        )
        or any(
            value is not None and (not value or value != value.strip())
            for key, value in patch.items()
            if key in {"description", "location"}
        )
        or (
            "color_code" in patch
            and patch["color_code"] is not None
            and (
                len(patch["color_code"]) != 7
                or not patch["color_code"].startswith("#")
                or any(ch not in "0123456789ABCDEF" for ch in patch["color_code"][1:])
            )
        )
    ):
        raise _problem(OccurrenceInputError("Invalid metadata patch."))
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            row = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.accept_self_occurrence_profile_edit_previewed("
                            ":actor,:selected,:operation,:expected,:recurrence,:scope,"
                            ":zone,CAST(:patch AS jsonb),:fingerprint)"
                            if body.expected_preview_fingerprint is not None
                            else "SELECT * FROM dante.accept_self_occurrence_profile_edit("
                            ":actor,:selected,:operation,:expected,:recurrence,:scope,"
                            ":zone,CAST(:patch AS jsonb))"
                        ),
                        {
                            "actor": context.self_person_ref,
                            "selected": occurrence_ref,
                            "operation": body.operation_id,
                            "expected": body.expected_revision,
                            "recurrence": body.expected_recurrence_state_ref,
                            "scope": body.scope_code,
                            "zone": context.effective_zone_id,
                            "patch": json.dumps(patch, sort_keys=True),
                            "fingerprint": body.expected_preview_fingerprint,
                        },
                    )
                )
                .mappings()
                .one()
            )
    except DBAPIError as exc:
        raise _scoped_edit_problem(exc) from exc
    except SQLAlchemyError as exc:
        raise _problem(OccurrencePersistenceError()) from exc
    return ScopedProfileEditResponse(**dict(row))


def _series_spec(value: CalendarRecurrenceRequest) -> CalendarRecurrence:
    spec = _spec(value)
    if not isinstance(spec, CalendarRecurrence):
        raise _problem(OccurrenceInputError("Calendar series rule is required."))
    return spec


def _series_source_recurrence(value: CalendarRecurrence) -> CalendarRecurrenceRequest:
    """Return the public named selectors, not the domain's tuple pairs."""
    return CalendarRecurrenceRequest(
        **{
            **asdict(value),
            "ordinal_weekdays": [
                {"weekday_number": weekday, "ordinal": ordinal}
                for weekday, ordinal in value.ordinal_weekdays
            ],
            "year_month_days": [
                {"month_number": month, "month_day": day} for month, day in value.year_month_days
            ],
        }
    )


def _log_series_edit_rejection(phase: Literal["preview", "accept"], exc: Exception) -> None:
    """Surface the exact *internal* validation invariant without leaking inputs.

    These domain exception classes contain fixed, developer-owned messages.
    Unknown ValueError messages may contain user input and are always redacted.
    Public RFC 9457 problem details remain unchanged.
    """
    safe_types = (
        SeriesReconciliationError,
        StructuralSeriesPreviewError,
        EditScopeInputError,
        RecurrenceInputError,
        OccurrenceInputError,
        RecurringSeriesEditConflictError,
        RecurringStructurePolicyError,
    )
    log_event(
        _LOGGER,
        logging.WARNING,
        "temporal.recurring_series.edit_rejected",
        fields={
            "phase": phase,
            "exception_type": type(exc).__name__,
            "reason": str(exc) if type(exc) in safe_types else "redacted",
        },
    )


def _series_problem(exc: Exception) -> ProblemError:
    if isinstance(exc, (SeriesReconciliationError, ValueError)):
        return _problem(OccurrenceInputError(str(exc)))
    if isinstance(exc, RecurringSeriesEditConflictError):
        return ProblemError(
            status=409,
            code="temporal.recurring_series.stale",
            category="conflict",
            title="Recurring series changed",
            detail=str(exc),
        )
    return _problem(OccurrencePersistenceError())


@router.get(
    "/occurrences/{occurrence_ref}/series-edit-source",
    response_model=RecurringSeriesSourceResponse,
    operation_id="temporal_get_recurring_series_edit_source",
)
async def get_recurring_series_edit_source(
    occurrence_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> RecurringSeriesSourceResponse:
    response.headers["Cache-Control"] = "no-store"
    application = RecurringSeriesEditApplication(request.app.state.database_runtime.session_factory)
    try:
        source = await application.source(
            self_person_ref=context.self_person_ref,
            selected_occurrence_ref=occurrence_ref,
        )
    except (DBAPIError, SQLAlchemyError) as exc:
        raise (
            _scoped_edit_problem(exc) if isinstance(exc, DBAPIError) else _series_problem(exc)
        ) from exc
    except (SeriesReconciliationError, RecurringSeriesEditConflictError, ValueError) as exc:
        raise _series_problem(exc) from exc
    return RecurringSeriesSourceResponse(
        source_native_ref=source.source_ref,
        owner_kind=source.owner,
        edit_revision=source.edit_revision,
        recurrence_state_ref=source.recurrence_state_ref,
        recurrence=_series_source_recurrence(source.recurrence),
        structure_snapshot=source.structure_snapshot,
        title=source.title,
        selected_date=source.selected_date,
        description=source.description,
        location=source.location,
        color_code=source.color_code,
        remaining_including_selected=source.remaining_including_selected,
        remaining_after_selected=source.remaining_after_selected,
    )


@router.get(
    "/occurrences/{occurrence_ref}/event-detail",
    response_model=EventResponse,
    operation_id="temporal_get_recurring_event_occurrence_detail",
)
async def get_recurring_event_occurrence_detail(
    occurrence_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> EventResponse:
    """Project the Event source structure governed by this instance's state."""
    response.headers["Cache-Control"] = "no-store"
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            raw = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.get_self_occurrence(:actor,:occurrence)"),
                        {"actor": context.self_person_ref, "occurrence": occurrence_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if raw is None or raw["skipped"]:
                raise RecurringSeriesEditConflictError("Event instance is unavailable.")
            occurrence = _occurrence(raw)
            source_ref = occurrence.source_native_ref
            event = await _read_event_in_session(
                session, self_person_ref=context.self_person_ref, event_ref=NativeRef(source_ref)
            )
            if event is None:
                raise RecurringSeriesEditConflictError("Event source is unavailable.")
            # For the physical first Event, the governing generation is
            # historical but its effective Agenda/Life Area/participants may
            # advance with selected-and-following series edits. Read the
            # owner-scoped first-instance structure pointer, not the stale
            # generation state. Later instances still use their own state.
            first_structure_state = await session.scalar(
                text(
                    "SELECT effective_structure_state_ref "
                    "FROM dante.get_self_event_recurring_first_structure(:actor,:first)"
                ),
                {"actor": context.self_person_ref, "first": occurrence_ref},
            )
            state = first_structure_state or occurrence.governing_recurrence_state_ref
            snapshot = (
                await RecurringStructurePolicyApplication(
                    request.app.state.database_runtime.session_factory
                ).get_snapshot_in_session(
                    session,
                    self_person_ref=context.self_person_ref,
                    owner="event",
                    source_ref=source_ref,
                    recurrence_state_ref=state,
                )
                if state is not None
                else None
            )
            patch = await session.scalar(
                text("SELECT dante.get_self_occurrence_profile_patch(:actor,:occurrence)"),
                {"actor": context.self_person_ref, "occurrence": occurrence_ref},
            )
            if not isinstance(patch, dict):
                patch = {}
            local = patch.get("event_local")
            if not isinstance(local, dict):
                local = {}
            agenda = (
                event.agenda_parts
                if snapshot is None
                else snapshot.get("agenda_parts", list(event.agenda_parts))
            )
            area = (
                event.life_area_ref
                if snapshot is None
                else snapshot.get("life_area_ref", event.life_area_ref)
            )
            agenda = local.get("agenda_parts", agenda)
            area = local.get("life_area_ref", area)
            if area is not None:
                try:
                    area = UUID(str(area))
                except (TypeError, ValueError) as exc:
                    raise RecurringStructurePolicyError(
                        "Event Life Area revision is invalid."
                    ) from exc
            if not isinstance(agenda, (tuple, list)) or any(
                not isinstance(item, str) for item in agenda
            ):
                raise RecurringStructurePolicyError("Event Agenda revision is invalid.")
            return EventResponse(
                event_ref=event.event_ref,
                title=patch.get("title", event.title),
                agenda_revision=event.agenda_revision,
                agenda_parts=list(agenda),
                created_at=event.created_at,
                life_area_ref=area,
                life_area_assignment_revision=event.life_area_assignment_revision,
                description=patch.get("description", event.description),
                location=patch.get("location", event.location),
                color_code=patch.get("color_code", event.color_code),
                profile_revision=event.profile_revision,
            )
    except (DBAPIError, SQLAlchemyError) as exc:
        raise (
            _scoped_edit_problem(exc) if isinstance(exc, DBAPIError) else _series_problem(exc)
        ) from exc
    except (RecurringSeriesEditConflictError, RecurringStructurePolicyError, ValueError) as exc:
        raise _series_problem(exc) from exc


class OccurrenceExpectedParticipationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_ref: UUID
    participant_person_ref: UUID
    participant_is_self: bool
    requirement_code: Literal["required", "optional"]
    established_at: datetime | None = None
    replayed: bool = False


@router.get(
    "/occurrences/{occurrence_ref}/expected-participation",
    response_model=list[OccurrenceExpectedParticipationResponse],
    operation_id="temporal_get_recurring_event_occurrence_expected_participation",
)
async def get_recurring_event_occurrence_expected_participation(
    occurrence_ref: UUID,
    context: Context,
    request: Request,
    response: Response,
) -> list[OccurrenceExpectedParticipationResponse]:
    """Read the Event policy governing this Occurrence, including protected history."""
    response.headers["Cache-Control"] = "no-store"
    actor = context.self_person_ref
    try:
        async with request.app.state.database_runtime.session_factory() as session, session.begin():
            await session.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            row = (
                (
                    await session.execute(
                        text("SELECT * FROM dante.get_self_occurrence(:actor,:occurrence)"),
                        {"actor": actor, "occurrence": occurrence_ref},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None or row["skipped"]:
                raise RecurringSeriesEditConflictError("Event instance is unavailable.")
            occurrence = _occurrence(row)
            source_ref = occurrence.source_native_ref
            if (
                await _read_event_in_session(
                    session, self_person_ref=actor, event_ref=NativeRef(source_ref)
                )
                is None
            ):
                raise RecurringSeriesEditConflictError("Event source is unavailable.")
            # For the physical first Event, the governing generation is
            # historical but its effective Agenda/Life Area/participants may
            # advance with selected-and-following series edits. Read the
            # owner-scoped first-instance structure pointer, not the stale
            # generation state. Later instances still use their own state.
            first_structure_state = await session.scalar(
                text(
                    "SELECT effective_structure_state_ref "
                    "FROM dante.get_self_event_recurring_first_structure(:actor,:first)"
                ),
                {"actor": context.self_person_ref, "first": occurrence_ref},
            )
            state = first_structure_state or occurrence.governing_recurrence_state_ref
            snapshot = (
                await RecurringStructurePolicyApplication(
                    request.app.state.database_runtime.session_factory
                ).get_snapshot_in_session(
                    session,
                    self_person_ref=actor,
                    owner="event",
                    source_ref=source_ref,
                    recurrence_state_ref=state,
                )
                if state is not None
                else None
            )
            patch = await session.scalar(
                text("SELECT dante.get_self_occurrence_profile_patch(:actor,:occurrence)"),
                {"actor": actor, "occurrence": occurrence_ref},
            )
            local = patch.get("event_local") if isinstance(patch, dict) else None
            if isinstance(local, dict) and "expected_participants" in local:
                values = local["expected_participants"]
                if not isinstance(values, list):
                    raise RecurringStructurePolicyError("Event participants revision is invalid.")
                return [
                    OccurrenceExpectedParticipationResponse(
                        event_ref=source_ref,
                        participant_person_ref=(
                            actor if item["person_ref"] == "self" else UUID(item["person_ref"])
                        ),
                        participant_is_self=item["person_ref"] == "self",
                        requirement_code=item["requirement_code"],
                    )
                    for item in values
                ]
            if snapshot is None or "expected_participants" not in snapshot:
                participants = (
                    (
                        await session.execute(
                            text(
                                "SELECT participant_person_ref,requirement_code "
                                "FROM dante.list_self_event_expected_participation(:actor,:event)"
                            ),
                            {"actor": actor, "event": source_ref},
                        )
                    )
                    .mappings()
                    .all()
                )
                return [
                    OccurrenceExpectedParticipationResponse(
                        event_ref=source_ref,
                        participant_person_ref=item["participant_person_ref"],
                        participant_is_self=item["participant_person_ref"] == actor,
                        requirement_code=item["requirement_code"],
                    )
                    for item in participants
                    if item["requirement_code"] is not None
                ]
            values = snapshot["expected_participants"]
            if not isinstance(values, list):
                raise RecurringStructurePolicyError("Event participants revision is invalid.")
            return [
                OccurrenceExpectedParticipationResponse(
                    event_ref=source_ref,
                    participant_person_ref=(
                        actor if item["person_ref"] == "self" else UUID(item["person_ref"])
                    ),
                    participant_is_self=item["person_ref"] == "self",
                    requirement_code=item["requirement_code"],
                )
                for item in values
            ]
    except (DBAPIError, SQLAlchemyError) as exc:
        raise _series_problem(exc) from exc
    except (RecurringSeriesEditConflictError, RecurringStructurePolicyError, ValueError) as exc:
        raise _series_problem(exc) from exc


@router.post(
    "/occurrences/{occurrence_ref}/series-edit-preview",
    response_model=RecurringSeriesEditPreviewResponse,
    operation_id="temporal_preview_recurring_series_edit",
)
async def preview_recurring_series_edit(
    occurrence_ref: UUID,
    body: RecurringSeriesEditCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> RecurringSeriesEditPreviewResponse:
    response.headers["Cache-Control"] = "no-store"
    application = RecurringSeriesEditApplication(request.app.state.database_runtime.session_factory)
    try:
        prepared = await application.preview(
            self_person_ref=context.self_person_ref,
            selected_occurrence_ref=occurrence_ref,
            requested_scope=body.scope_code,
            expected_revision=body.expected_revision,
            expected_state_ref=body.expected_recurrence_state_ref,
            effective_zone_id=context.effective_zone_id,
            proposed_recurrence=_series_spec(body.recurrence),
            proposed_structure=body.structure_snapshot,
            world_account=context.principal.account_ref,
            worlds=body.worlds,
            profile_patch=body.profile_patch,
        )
    except (DBAPIError, SQLAlchemyError) as exc:
        raise (
            _scoped_edit_problem(exc) if isinstance(exc, DBAPIError) else _series_problem(exc)
        ) from exc
    except (
        SeriesReconciliationError,
        RecurringSeriesEditConflictError,
        RecurringStructurePolicyError,
        ValueError,
    ) as exc:
        _log_series_edit_rejection("preview", exc)
        raise _series_problem(exc) from exc
    return RecurringSeriesEditPreviewResponse(
        source_native_ref=prepared.source_ref,
        owner_kind=prepared.owner,
        selected_occurrence_ref=prepared.selected_ref,
        target_occurrence_refs=list(prepared.scope.target_occurrence_refs),
        protected_occurrences=[
            ScopedProfileEditProtectedOccurrence(
                occurrence_ref=ref,
                reason=reason,
                expected_at=expected_at,
            )
            for ref, reason, expected_at in prepared.protected_occurrences
        ],
        new_expected_count=len(prepared.reconciliation.new_coordinates),
        fingerprint=prepared.fingerprint,
    )


@router.post(
    "/occurrences/{occurrence_ref}/series-edit",
    response_model=RecurringSeriesEditResponse,
    operation_id="temporal_accept_recurring_series_edit",
)
async def accept_recurring_series_edit(
    occurrence_ref: UUID,
    body: RecurringSeriesEditCommand,
    context: MutatingContext,
    request: Request,
    response: Response,
) -> RecurringSeriesEditResponse:
    response.headers["Cache-Control"] = "no-store"
    if body.expected_preview_fingerprint is None:
        raise _problem(OccurrenceInputError("Review the revised series before saving."))
    application = RecurringSeriesEditApplication(request.app.state.database_runtime.session_factory)
    try:
        accepted = await application.accept(
            self_person_ref=context.self_person_ref,
            selected_occurrence_ref=occurrence_ref,
            requested_scope=body.scope_code,
            expected_revision=body.expected_revision,
            expected_state_ref=body.expected_recurrence_state_ref,
            effective_zone_id=context.effective_zone_id,
            proposed_recurrence=_series_spec(body.recurrence),
            proposed_structure=body.structure_snapshot,
            world_account=context.principal.account_ref,
            worlds=body.worlds,
            profile_patch=body.profile_patch,
            expected_fingerprint=body.expected_preview_fingerprint,
            operation_id=body.operation_id,
        )
    except (DBAPIError, SQLAlchemyError) as exc:
        raise (
            _scoped_edit_problem(exc) if isinstance(exc, DBAPIError) else _series_problem(exc)
        ) from exc
    except (
        SeriesReconciliationError,
        RecurringSeriesEditConflictError,
        RecurringStructurePolicyError,
        ValueError,
    ) as exc:
        _log_series_edit_rejection("accept", exc)
        raise _series_problem(exc) from exc
    return RecurringSeriesEditResponse(
        source_native_ref=accepted.source_ref,
        recurrence_state_ref=accepted.recurrence_state_ref,
        superseded_count=accepted.superseded_count,
        protected_count=accepted.protected_count,
        preserved_occurrence_ref=accepted.preserved_occurrence_ref,
        replayed=accepted.replayed,
    )


@router.post(
    "/occurrences/{occurrence_ref}/skip",
    response_model=OccurrenceMutationResponse,
    operation_id="temporal_skip_occurrence",
)
async def skip_occurrence(
    occurrence_ref: UUID,
    payload: SkipOccurrenceRequest,
    context: MutatingContext,
    application: Application,
    response: Response,
) -> OccurrenceMutationResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        value = await application.skip(
            self_person_ref=context.self_person_ref,
            occurrence_ref=occurrence_ref,
            operation_id=payload.operation_id,
            reason=payload.reason,
        )
        return OccurrenceMutationResponse(
            occurrence=_response(value.occurrence),
            accepted_at=value.accepted_at,
            replayed=value.replayed,
        )
    except _Errors as exc:
        raise _problem(exc) from exc


async def _exclude(
    owner: Literal["routine", "event"],
    source_ref: UUID,
    payload: StructuralExclusionRequest,
    context: DanteContext,
    application: OccurrenceApplication,
    response: Response,
) -> StructuralExclusionResponse:
    response.headers["Cache-Control"] = "no-store"
    try:
        value = await application.exclude(
            owner=owner,
            self_person_ref=context.self_person_ref,
            source_ref=source_ref,
            governing_recurrence_state_ref=payload.governing_recurrence_state_ref,
            operation_id=payload.operation_id,
            coordinate=_domain_coordinate(payload.coordinate),
        )
        return StructuralExclusionResponse(**asdict(value))
    except _Errors as exc:
        raise _problem(exc) from exc


@router.post(
    "/routines/{routine_ref}/occurrences/exclusions",
    response_model=StructuralExclusionResponse,
    operation_id="temporal_exclude_routine_occurrence_coordinate",
)
async def exclude_routine_occurrence_coordinate(
    routine_ref: UUID,
    payload: StructuralExclusionRequest,
    context: MutatingContext,
    application: Application,
    response: Response,
) -> StructuralExclusionResponse:
    return await _exclude("routine", routine_ref, payload, context, application, response)


@router.post(
    "/events/{event_ref}/occurrences/exclusions",
    response_model=StructuralExclusionResponse,
    operation_id="temporal_exclude_event_occurrence_coordinate",
)
async def exclude_event_occurrence_coordinate(
    event_ref: UUID,
    payload: StructuralExclusionRequest,
    context: MutatingContext,
    application: Application,
    response: Response,
) -> StructuralExclusionResponse:
    return await _exclude("event", event_ref, payload, context, application, response)
