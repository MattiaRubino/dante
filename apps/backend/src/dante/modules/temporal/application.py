"""Temporal Timeline application boundary over canonical current Schedule state."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
from typing import Any, Literal, cast
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.temporal.contracts import TimelineWindowQuery
from dante.modules.temporal.home_read_plan import prepare_home_read
from dante.modules.temporal.occurrence import (
    CalendarCoordinate,
    CyclicCoordinate,
    ElapsedCoordinate,
    OccurrenceCoordinate,
    QuotaCoordinate,
)
from dante.modules.temporal.schedule import (
    AbsoluteIntervalPlacement,
    CoarseLocalPeriod,
    CoarseLocalPeriodPlacement,
    DateSpanPlacement,
    FloatingLocalIntervalPlacement,
    NamedZoneLocalIntervalPlacement,
    SchedulePlacement,
)
from dante.platform.database.references import MaterialStateRef, NativeRef, ScopedRecordRef
from dante.platform.time import local_day_utc_bounds, validate_iana_timezone


class TimelinePersistenceError(RuntimeError):
    """The canonical Timeline window could not be read safely."""


@dataclass(frozen=True, slots=True)
class _TimelineScheduledActivityBase:
    """Identity shared by every current Activity Schedule projection."""

    activity_ref: NativeRef
    schedule_ref: ScopedRecordRef
    placement_material_state_ref: MaterialStateRef
    title: str
    placement_locked: bool = field(default=False, kw_only=True)


@dataclass(frozen=True, slots=True)
class _TimelineScheduledEventBase:
    """Identity shared by every current Event Schedule projection."""

    event_ref: NativeRef
    schedule_ref: ScopedRecordRef
    placement_material_state_ref: MaterialStateRef
    title: str
    # Physical first Schedule of a converted recurring Event may carry an
    # explicit first-Occurrence structure patch, just like later Occurrences.
    life_area_override_present: bool = field(default=False, kw_only=True)
    life_area_override_ref: UUID | None = field(default=None, kw_only=True)
    series_life_area_present: bool = field(default=False, kw_only=True)
    series_life_area_ref: UUID | None = field(default=None, kw_only=True)


@dataclass(frozen=True, slots=True)
class TimelineDateSpanActivityItem(_TimelineScheduledActivityBase):
    """Finite half-open civil-date Activity placement."""

    start_date: date
    end_date_exclusive: date


@dataclass(frozen=True, slots=True)
class TimelineFloatingLocalActivityItem(_TimelineScheduledActivityBase):
    """Offset-free local wall-clock Activity interval."""

    starts_local_at: datetime
    ends_local_at: datetime


@dataclass(frozen=True, slots=True)
class TimelineNamedZoneLocalActivityItem(_TimelineScheduledActivityBase):
    """Named-zone Activity intent plus retained and viewing-zone projections."""

    starts_local_at: datetime
    ends_local_at: datetime
    zone_id: str
    resolved_start_at: datetime
    resolved_end_at: datetime
    display_starts_local_at: datetime
    display_ends_local_at: datetime
    end_zone_id: str | None = None


@dataclass(frozen=True, slots=True)
class TimelineAbsoluteActivityItem(_TimelineScheduledActivityBase):
    """Absolute Activity interval plus request-zone projection."""

    starts_at: datetime
    ends_at: datetime
    display_starts_local_at: datetime
    display_ends_local_at: datetime


@dataclass(frozen=True, slots=True)
class TimelineCoarseLocalPeriodActivityItem(_TimelineScheduledActivityBase):
    """Activity civil date and bounded coarse period without clock geometry."""

    local_date: date
    period: CoarseLocalPeriod


@dataclass(frozen=True, slots=True)
class TimelineDateSpanEventItem(_TimelineScheduledEventBase):
    """Finite half-open civil-date Event placement."""

    start_date: date
    end_date_exclusive: date


@dataclass(frozen=True, slots=True)
class TimelineFloatingLocalEventItem(_TimelineScheduledEventBase):
    """Offset-free local wall-clock Event interval."""

    starts_local_at: datetime
    ends_local_at: datetime


@dataclass(frozen=True, slots=True)
class TimelineNamedZoneLocalEventItem(_TimelineScheduledEventBase):
    """Named-zone Event intent plus retained and viewing-zone projections."""

    starts_local_at: datetime
    ends_local_at: datetime
    zone_id: str
    resolved_start_at: datetime
    resolved_end_at: datetime
    display_starts_local_at: datetime
    display_ends_local_at: datetime
    end_zone_id: str | None = None


@dataclass(frozen=True, slots=True)
class TimelineAbsoluteEventItem(_TimelineScheduledEventBase):
    """Absolute Event interval plus request-zone projection."""

    starts_at: datetime
    ends_at: datetime
    display_starts_local_at: datetime
    display_ends_local_at: datetime


@dataclass(frozen=True, slots=True)
class TimelineCoarseLocalPeriodEventItem(_TimelineScheduledEventBase):
    """Event civil date and bounded coarse period without clock geometry."""

    local_date: date
    period: CoarseLocalPeriod


type TimelineScheduledActivityItem = (
    TimelineDateSpanActivityItem
    | TimelineFloatingLocalActivityItem
    | TimelineNamedZoneLocalActivityItem
    | TimelineAbsoluteActivityItem
    | TimelineCoarseLocalPeriodActivityItem
)

type TimelineScheduledEventItem = (
    TimelineDateSpanEventItem
    | TimelineFloatingLocalEventItem
    | TimelineNamedZoneLocalEventItem
    | TimelineAbsoluteEventItem
    | TimelineCoarseLocalPeriodEventItem
)

type TimelineScheduledItem = TimelineScheduledActivityItem | TimelineScheduledEventItem


@dataclass(frozen=True, slots=True)
class _TimelineOccurrenceBase:
    """Canonical Occurrence identity and inherited source presentation."""

    occurrence_ref: NativeRef
    source_kind: Literal["routine", "event"]
    source_native_ref: NativeRef
    title: str
    coordinate: OccurrenceCoordinate | None
    # Explicit, local Event Life Area choice; None with present=True means
    # "unassigned", while present=False means inherited from source.
    life_area_override_present: bool = field(default=False, kw_only=True)
    life_area_override_ref: UUID | None = field(default=None, kw_only=True)
    # Effective structure of this recurrence segment; a local override wins.
    series_life_area_present: bool = field(default=False, kw_only=True)
    series_life_area_ref: UUID | None = field(default=None, kw_only=True)


@dataclass(frozen=True, slots=True)
class TimelineScheduledOccurrenceItem(_TimelineOccurrenceBase):
    """One canonical Occurrence with a current accepted Schedule placement."""

    schedule_ref: ScopedRecordRef
    placement_material_state_ref: MaterialStateRef
    placement: SchedulePlacement
    display_starts_local_at: datetime | None = None
    display_ends_local_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class TimelineExpectedOccurrenceItem(_TimelineOccurrenceBase):
    """One generated, unskipped Occurrence without a current Schedule."""

    coordinate: OccurrenceCoordinate


type TimelineItem = (
    TimelineScheduledActivityItem
    | TimelineScheduledEventItem
    | TimelineScheduledOccurrenceItem
    | TimelineExpectedOccurrenceItem
)


@dataclass(frozen=True, slots=True)
class TimelineWindowResult:
    """Authenticated current Timeline read result for one bounded local-date window."""

    start_date: date
    end_date_exclusive: date
    effective_zone_id: str
    self_person_ref: NativeRef
    items: tuple[TimelineItem, ...]


def empty_timeline_window_result(
    *,
    query: TimelineWindowQuery,
    context: DanteContext,
) -> TimelineWindowResult:
    """Build the truthful empty projection used by empty current windows."""
    return TimelineWindowResult(
        start_date=query.start_date,
        end_date_exclusive=query.end_date_exclusive,
        effective_zone_id=context.effective_zone_id,
        self_person_ref=context.self_person_ref,
        items=(),
    )


def _schedule_identity(row: RowMapping) -> dict[str, Any]:
    return {
        "schedule_ref": ScopedRecordRef(UUID(str(row["schedule_ref"]))),
        "placement_material_state_ref": MaterialStateRef(UUID(str(row["material_state_ref"]))),
        "title": str(row["title"]),
    }


def _view_local(value: datetime, *, zone_id: str) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timeline instant projection requires an aware timestamp")
    return value.astimezone(validate_iana_timezone(zone_id)).replace(tzinfo=None)


def _occurrence_coordinate(row: RowMapping) -> OccurrenceCoordinate | None:
    if row["family_code"] is None:
        return None
    family = str(row["family_code"])
    if family == "calendar_wall_clock":
        return CalendarCoordinate(
            family_code="calendar_wall_clock",
            generated_date=row["generated_date"],
            generated_wall_time=row["generated_wall_time"],
            clock_basis_code=row["clock_basis_code"],
            zone_id=row["occurrence_zone_id"],
            resolved_at=row["occurrence_resolved_at"],
        )
    if family == "elapsed_interval":
        return ElapsedCoordinate(
            family_code="elapsed_interval",
            expected_at=row["expected_at"],
        )
    if family == "quota_per_period":
        return QuotaCoordinate(
            family_code="quota_per_period",
            period_start_date=row["period_start_date"],
            period_end_date_exclusive=row["period_end_date_exclusive"],
            frame_code=row["frame_code"],
            zone_id=row["quota_zone_id"],
        )
    if family == "cyclic_positional":
        return CyclicCoordinate(
            family_code="cyclic_positional",
            generated_date=row["generated_date"],
            position_index=int(row["position_index"]),
        )
    raise ValueError("Timeline Occurrence coordinate family is outside the activated projection")


def _schedule_placement(row: RowMapping) -> SchedulePlacement:
    temporal_form = str(row["temporal_form_code"])
    if temporal_form == "date_span":
        return DateSpanPlacement(
            start_date=row["start_date"],
            end_date_exclusive=row["end_date_exclusive"],
        )
    if temporal_form == "floating_local":
        return FloatingLocalIntervalPlacement(
            starts_local_at=row["floating_starts_local_at"],
            ends_local_at=row["floating_ends_local_at"],
        )
    if temporal_form == "named_zone_local":
        return NamedZoneLocalIntervalPlacement(
            starts_local_at=row["named_starts_local_at"],
            ends_local_at=row["named_ends_local_at"],
            zone_id=str(row["schedule_zone_id"]),
            end_zone_id=row["schedule_end_zone_id"],
            resolved_start_at=row["resolved_start_at"],
            resolved_end_at=row["resolved_end_at"],
        )
    if temporal_form == "absolute":
        return AbsoluteIntervalPlacement(
            starts_at=row["starts_at"],
            ends_at=row["ends_at"],
        )
    if temporal_form == "coarse_local_period":
        period = str(row["period_code"])
        if period not in {"morning", "afternoon", "evening"}:
            raise ValueError("Timeline coarse local period is outside the activated vocabulary")
        return CoarseLocalPeriodPlacement(
            local_date=row["coarse_local_date"],
            period=cast(CoarseLocalPeriod, period),
        )
    raise ValueError("Timeline Schedule placement form is outside the activated projection")


def _expected_occurrence_from_row(row: RowMapping) -> TimelineExpectedOccurrenceItem:
    source_kind = str(row["source_kind"])
    if source_kind not in {"routine", "event"}:
        raise ValueError("Timeline Occurrence source family is outside the activated projection")
    coordinate = _occurrence_coordinate(row)
    if coordinate is None:
        raise ValueError("Expected Timeline Occurrence has no generation coordinate")
    return TimelineExpectedOccurrenceItem(
        occurrence_ref=NativeRef(UUID(str(row["occurrence_ref"]))),
        source_kind=cast(Literal["routine", "event"], source_kind),
        source_native_ref=NativeRef(UUID(str(row["source_native_ref"]))),
        title=str(row["title"]),
        coordinate=coordinate,
        life_area_override_present=bool(row["life_area_override_present"]),
        life_area_override_ref=row["life_area_override_ref"],
        series_life_area_present=bool(row["series_life_area_present"]),
        series_life_area_ref=row["series_life_area_ref"],
    )


def _item_from_row(
    row: RowMapping,
    *,
    effective_zone_id: str,
) -> TimelineItem:
    owner_kind = str(row["owner_kind"])
    subject_ref = NativeRef(UUID(str(row["subject_native_ref"])))
    identity = _schedule_identity(row)
    temporal_form = str(row["temporal_form_code"])

    if owner_kind == "occurrence":
        source_kind = str(row["source_kind"])
        if source_kind not in {"routine", "event"}:
            raise ValueError(
                "Timeline Occurrence source family is outside the activated projection"
            )
        placement = _schedule_placement(row)
        display_starts_local_at: datetime | None = None
        display_ends_local_at: datetime | None = None
        if isinstance(placement, NamedZoneLocalIntervalPlacement):
            if placement.resolved_start_at is None or placement.resolved_end_at is None:
                raise ValueError("Timeline named-zone Schedule placement is unresolved")
            display_starts_local_at = _view_local(
                placement.resolved_start_at,
                zone_id=effective_zone_id,
            )
            display_ends_local_at = _view_local(
                placement.resolved_end_at,
                zone_id=effective_zone_id,
            )
        elif isinstance(placement, AbsoluteIntervalPlacement):
            display_starts_local_at = _view_local(
                placement.starts_at,
                zone_id=effective_zone_id,
            )
            display_ends_local_at = _view_local(
                placement.ends_at,
                zone_id=effective_zone_id,
            )
        return TimelineScheduledOccurrenceItem(
            occurrence_ref=subject_ref,
            source_kind=cast(Literal["routine", "event"], source_kind),
            source_native_ref=NativeRef(UUID(str(row["source_native_ref"]))),
            title=str(row["title"]),
            coordinate=_occurrence_coordinate(row),
            life_area_override_present=bool(row["life_area_override_present"]),
            life_area_override_ref=row["life_area_override_ref"],
            series_life_area_present=bool(row["series_life_area_present"]),
            series_life_area_ref=row["series_life_area_ref"],
            schedule_ref=identity["schedule_ref"],
            placement_material_state_ref=identity["placement_material_state_ref"],
            placement=placement,
            display_starts_local_at=display_starts_local_at,
            display_ends_local_at=display_ends_local_at,
        )

    if owner_kind == "activity":
        identity["placement_locked"] = bool(row["placement_locked"])
        if temporal_form == "date_span":
            return TimelineDateSpanActivityItem(
                activity_ref=subject_ref,
                **identity,
                start_date=row["start_date"],
                end_date_exclusive=row["end_date_exclusive"],
            )
        if temporal_form == "floating_local":
            return TimelineFloatingLocalActivityItem(
                activity_ref=subject_ref,
                **identity,
                starts_local_at=row["floating_starts_local_at"],
                ends_local_at=row["floating_ends_local_at"],
            )
        if temporal_form == "named_zone_local":
            resolved_start_at = row["resolved_start_at"]
            resolved_end_at = row["resolved_end_at"]
            return TimelineNamedZoneLocalActivityItem(
                activity_ref=subject_ref,
                **identity,
                starts_local_at=row["named_starts_local_at"],
                ends_local_at=row["named_ends_local_at"],
                zone_id=str(row["schedule_zone_id"]),
                end_zone_id=row["schedule_end_zone_id"],
                resolved_start_at=resolved_start_at,
                resolved_end_at=resolved_end_at,
                display_starts_local_at=_view_local(
                    resolved_start_at,
                    zone_id=effective_zone_id,
                ),
                display_ends_local_at=_view_local(
                    resolved_end_at,
                    zone_id=effective_zone_id,
                ),
            )
        if temporal_form == "absolute":
            starts_at = row["starts_at"]
            ends_at = row["ends_at"]
            return TimelineAbsoluteActivityItem(
                activity_ref=subject_ref,
                **identity,
                starts_at=starts_at,
                ends_at=ends_at,
                display_starts_local_at=_view_local(starts_at, zone_id=effective_zone_id),
                display_ends_local_at=_view_local(ends_at, zone_id=effective_zone_id),
            )
        if temporal_form == "coarse_local_period":
            period = str(row["period_code"])
            if period not in {"morning", "afternoon", "evening"}:
                raise ValueError("Timeline coarse local period is outside the activated vocabulary")
            return TimelineCoarseLocalPeriodActivityItem(
                activity_ref=subject_ref,
                **identity,
                local_date=row["coarse_local_date"],
                period=cast(CoarseLocalPeriod, period),
            )
        raise ValueError("Timeline Activity placement form is outside the activated projection")

    if owner_kind == "event":
        identity["life_area_override_present"] = bool(row["life_area_override_present"])
        identity["life_area_override_ref"] = row["life_area_override_ref"]
        identity["series_life_area_present"] = bool(row["series_life_area_present"])
        identity["series_life_area_ref"] = row["series_life_area_ref"]
        if temporal_form == "date_span":
            return TimelineDateSpanEventItem(
                event_ref=subject_ref,
                **identity,
                start_date=row["start_date"],
                end_date_exclusive=row["end_date_exclusive"],
            )
        if temporal_form == "floating_local":
            return TimelineFloatingLocalEventItem(
                event_ref=subject_ref,
                **identity,
                starts_local_at=row["floating_starts_local_at"],
                ends_local_at=row["floating_ends_local_at"],
            )
        if temporal_form == "named_zone_local":
            resolved_start_at = row["resolved_start_at"]
            resolved_end_at = row["resolved_end_at"]
            return TimelineNamedZoneLocalEventItem(
                event_ref=subject_ref,
                **identity,
                starts_local_at=row["named_starts_local_at"],
                ends_local_at=row["named_ends_local_at"],
                zone_id=str(row["schedule_zone_id"]),
                end_zone_id=row["schedule_end_zone_id"],
                resolved_start_at=resolved_start_at,
                resolved_end_at=resolved_end_at,
                display_starts_local_at=_view_local(
                    resolved_start_at,
                    zone_id=effective_zone_id,
                ),
                display_ends_local_at=_view_local(
                    resolved_end_at,
                    zone_id=effective_zone_id,
                ),
            )
        if temporal_form == "absolute":
            starts_at = row["starts_at"]
            ends_at = row["ends_at"]
            return TimelineAbsoluteEventItem(
                event_ref=subject_ref,
                **identity,
                starts_at=starts_at,
                ends_at=ends_at,
                display_starts_local_at=_view_local(starts_at, zone_id=effective_zone_id),
                display_ends_local_at=_view_local(ends_at, zone_id=effective_zone_id),
            )
        if temporal_form == "coarse_local_period":
            period = str(row["period_code"])
            if period not in {"morning", "afternoon", "evening"}:
                raise ValueError("Timeline coarse local period is outside the activated vocabulary")
            return TimelineCoarseLocalPeriodEventItem(
                event_ref=subject_ref,
                **identity,
                local_date=row["coarse_local_date"],
                period=cast(CoarseLocalPeriod, period),
            )
        raise ValueError("Timeline Event placement form is outside the activated projection")

    raise ValueError("Timeline owner family is outside the activated projection")


class TemporalTimelineApplication:
    """Read current accepted temporal truth through bounded PostgreSQL queries."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def read_window(
        self,
        *,
        query: TimelineWindowQuery,
        context: DanteContext,
    ) -> TimelineWindowResult:
        """Read current Schedule and governed materialized Occurrence truth."""
        start_local_at = datetime.combine(query.start_date, time.min)
        end_local_at = datetime.combine(query.end_date_exclusive, time.min)
        start_instant, _ = local_day_utc_bounds(
            query.start_date,
            context.effective_zone_id,
        )
        end_instant, _ = local_day_utc_bounds(
            query.end_date_exclusive,
            context.effective_zone_id,
        )
        statement = text(
            """
            WITH window_placement AS MATERIALIZED (
                -- Restrict all five current Schedule forms before resolving
                -- subject profiles. Keep interval overlap half-open.
                SELECT schedule.schedule_ref,
                       schedule.subject_native_ref,
                       current.material_state_ref,
                       placement.temporal_form_code,
                       lower(date_payload.date_span) AS start_date,
                       upper(date_payload.date_span) AS end_date_exclusive,
                       floating_payload.starts_local_at AS floating_starts_local_at,
                       floating_payload.ends_local_at AS floating_ends_local_at,
                       named_payload.starts_local_at AS named_starts_local_at,
                       named_payload.ends_local_at AS named_ends_local_at,
                       named_payload.zone_id AS schedule_zone_id,
                       named_payload.end_zone_id AS schedule_end_zone_id,
                       named_payload.resolved_start_at,
                       named_payload.resolved_end_at,
                       absolute_payload.starts_at,
                       absolute_payload.ends_at,
                       coarse_payload.local_date AS coarse_local_date,
                       coarse_payload.period_code
                  FROM dante.schedule AS schedule
                  JOIN dante.schedule_current_placement AS current
                    ON current.scoped_owner_ref=schedule.schedule_ref
                  JOIN dante.schedule_placement_state AS placement
                    ON placement.material_state_ref=current.material_state_ref
                   AND placement.schedule_ref=schedule.schedule_ref
                  LEFT JOIN dante.schedule_placement_date_state AS date_payload
                    ON date_payload.material_state_ref=placement.material_state_ref
                  LEFT JOIN dante.schedule_placement_floating_local_state AS floating_payload
                    ON floating_payload.material_state_ref=placement.material_state_ref
                  LEFT JOIN dante.schedule_placement_named_zone_state AS named_payload
                    ON named_payload.material_state_ref=placement.material_state_ref
                  LEFT JOIN dante.schedule_placement_absolute_state AS absolute_payload
                    ON absolute_payload.material_state_ref=placement.material_state_ref
                  LEFT JOIN dante.schedule_placement_coarse_local_period_state AS coarse_payload
                    ON coarse_payload.material_state_ref=placement.material_state_ref
                 WHERE (
                    (
                        placement.temporal_form_code='date_span'
                        AND date_payload.date_span
                            && daterange(:start_date,:end_date_exclusive,'[)')
                    )
                    OR (
                        placement.temporal_form_code='floating_local'
                        AND floating_payload.extent_code='interval'
                        AND floating_payload.starts_local_at < :end_local_at
                        AND floating_payload.ends_local_at > :start_local_at
                    )
                    OR (
                        placement.temporal_form_code='named_zone_local'
                        AND named_payload.extent_code='interval'
                        AND named_payload.resolved_start_at IS NOT NULL
                        AND named_payload.resolved_end_at IS NOT NULL
                        AND named_payload.resolved_start_at < :end_instant
                        AND named_payload.resolved_end_at > :start_instant
                    )
                    OR (
                        placement.temporal_form_code='absolute'
                        AND absolute_payload.extent_code='interval'
                        AND absolute_payload.starts_at < :end_instant
                        AND absolute_payload.ends_at > :start_instant
                    )
                    OR (
                        placement.temporal_form_code='coarse_local_period'
                        AND coarse_payload.local_date >= :start_date
                        AND coarse_payload.local_date < :end_date_exclusive
                    )
                 )
            ), window_subject AS MATERIALIZED (
                SELECT DISTINCT subject_native_ref FROM window_placement
            ), window_activity AS MATERIALIZED (
                SELECT intention.activity_ref, intention.self_person_ref, intention.title,
                       dante.get_self_materialized_activity_occurrence(
                           :self_person_ref,intention.activity_ref
                       ) AS occurrence_ref
                  FROM window_subject AS visible
                  JOIN dante.activity_intention AS intention
                    ON intention.activity_ref=visible.subject_native_ref
                 WHERE intention.self_person_ref=:self_person_ref
                   AND intention.retired_at IS NULL
            ), activity_roles AS MATERIALIZED (
                -- Include roles outside the window. An interval suppresses
                -- its envelope even if that interval is not visible today.
                SELECT role.schedule_ref, role.role_code, schedule.subject_native_ref
                  FROM dante.get_self_activity_schedule_roles(
                      :self_person_ref, ARRAY(SELECT activity_ref FROM window_activity)
                  ) AS role
                  JOIN dante.schedule AS schedule ON schedule.schedule_ref=role.schedule_ref
            ), self_source AS (
                SELECT 'routine'::text AS source_kind,
                       routine.routine_ref AS source_native_ref,
                       CAST(:self_person_ref AS uuid) AS self_person_ref,
                       routine.title
                  FROM dante.list_self_routines(:self_person_ref) AS routine
                UNION ALL
                SELECT 'event'::text AS source_kind,
                       expectation.event_ref AS source_native_ref,
                       expectation.self_person_ref,
                       expectation.title
                  FROM dante.event_expectation AS expectation
            ), scheduled_occurrence AS (
                SELECT DISTINCT ON (visible.subject_native_ref) occurrence.*
                  FROM window_subject AS visible
                  JOIN dante.native_address AS address
                    ON address.native_ref=visible.subject_native_ref
                   AND address.owner_family='occurrence'
                  CROSS JOIN LATERAL dante.get_self_occurrence(
                      :self_person_ref,visible.subject_native_ref
                  ) AS occurrence
                 WHERE NOT occurrence.skipped
                   AND NOT dante.is_self_recurring_occurrence_superseded(
                       :self_person_ref,occurrence.occurrence_ref
                   )
            ), event_structure AS MATERIALIZED (
                SELECT state.source_native_ref,
                       state.governing_recurrence_state_ref,
                       policy.structure_snapshot
                  FROM (
                      SELECT DISTINCT occurrence.source_native_ref,
                             occurrence.governing_recurrence_state_ref
                        FROM scheduled_occurrence AS occurrence
                        JOIN dante.event_expectation AS event
                          ON event.event_ref=occurrence.source_native_ref
                         AND event.self_person_ref=:self_person_ref
                  ) AS state
             LEFT JOIN LATERAL dante.get_self_recurring_structure_policy_revision(
                 :self_person_ref,'event',state.source_native_ref,
                 state.governing_recurrence_state_ref
             ) AS policy ON true
            ), self_subject AS (
                SELECT 'activity'::text AS owner_kind,
                       intention.activity_ref AS subject_native_ref,
                       intention.self_person_ref,
                       COALESCE(
                           CASE WHEN intention.occurrence_ref IS NOT NULL THEN
                               dante.get_self_occurrence_profile_patch(
                                   :self_person_ref,intention.occurrence_ref
                               )->>'title'
                           END,intention.title
                       ) AS title,
                       NULL::text AS source_kind,
                       NULL::uuid AS source_native_ref,
                       NULL::uuid AS occurrence_ref,
                       false AS life_area_override_present,
                       NULL::uuid AS life_area_override_ref,
                       false AS series_life_area_present,
                       NULL::uuid AS series_life_area_ref
                  FROM window_activity AS intention
                 WHERE intention.occurrence_ref IS NULL
                    OR NOT dante.is_self_recurring_occurrence_superseded(
                        :self_person_ref,intention.occurrence_ref
                    )
                UNION ALL
                SELECT 'event'::text AS owner_kind,
                       expectation.event_ref AS subject_native_ref,
                       expectation.self_person_ref,
                       COALESCE(first_edit.patch->>'title', expectation.title) AS title,
                       NULL::text AS source_kind,
                       NULL::uuid AS source_native_ref,
                       NULL::uuid AS occurrence_ref,
                       COALESCE(
                           first_edit.patch->'event_local' ? 'life_area_ref',
                           first_edit.structure_snapshot ? 'life_area_ref',
                           false
                       ) AS life_area_override_present,
                       CASE
                           WHEN COALESCE(
                               first_edit.patch->'event_local' ? 'life_area_ref',
                               false
                           ) THEN NULLIF(
                               first_edit.patch->'event_local'->>'life_area_ref',''
                           )::uuid
                           ELSE NULLIF(
                               first_edit.structure_snapshot->>'life_area_ref',''
                           )::uuid
                       END AS life_area_override_ref,
                       COALESCE(first_edit.structure_snapshot ? 'life_area_ref',false)
                           AS series_life_area_present,
                       NULLIF(first_edit.structure_snapshot->>'life_area_ref','')::uuid
                           AS series_life_area_ref
                  FROM window_subject AS visible
                  JOIN dante.event_expectation AS expectation
                    ON expectation.event_ref=visible.subject_native_ref
                   AND expectation.self_person_ref=:self_person_ref
             LEFT JOIN LATERAL (
                 -- A converted Event keeps its physical first Schedule.
                 -- That card must read the accepted first-Occurrence patch,
                 -- not the unmodified original Event descriptor.
                 SELECT dante.get_self_occurrence_profile_patch(
                     :self_person_ref, linked.first_occurrence_ref
                 ) AS patch,
                 effective_policy.structure_snapshot
                   FROM dante.get_self_event_recurring_seed(
                       :self_person_ref, expectation.event_ref
                   ) AS seed
                   JOIN dante.get_self_event_recurring_first_by_source(
                       :self_person_ref, seed.source_event_ref
                   ) AS linked ON TRUE
              LEFT JOIN LATERAL (
                 SELECT policy.structure_snapshot
                   FROM dante.get_self_event_recurring_first_structure(
                       :self_person_ref, linked.first_occurrence_ref
                   ) AS linked_state
                   JOIN dante.get_self_recurring_structure_policy_revision(
                       :self_person_ref,'event',
                       linked_state.source_event_ref,
                       linked_state.effective_structure_state_ref
                   ) AS policy ON TRUE
              ) AS effective_policy ON TRUE
                  -- Seed, first occurrence and structure revision are unique.
                  -- Bound the estimate across these set-returning functions.
                  LIMIT 1
             ) AS first_edit ON TRUE
                UNION ALL
                SELECT 'occurrence'::text AS owner_kind,
                       occurrence.occurrence_ref AS subject_native_ref,
                       source.self_person_ref,
                       COALESCE(profile_edit.patch->>'title',source.title) AS title,
                       source.source_kind,
                       source.source_native_ref,
                       occurrence.occurrence_ref,
                       (
                           source.source_kind='event' AND
                           COALESCE(profile_edit.patch->'event_local' ? 'life_area_ref',false)
                       ) AS life_area_override_present,
                       CASE WHEN source.source_kind='event'
                           THEN NULLIF(
                               profile_edit.patch->'event_local'->>'life_area_ref',''
                           )::uuid
                           ELSE NULL::uuid
                       END AS life_area_override_ref,
                       COALESCE(policy.structure_snapshot ? 'life_area_ref',false)
                           AS series_life_area_present,
                       NULLIF(policy.structure_snapshot->>'life_area_ref','')::uuid
                           AS series_life_area_ref
                  FROM scheduled_occurrence AS occurrence
                  JOIN self_source AS source
                    ON source.source_native_ref=occurrence.source_native_ref
             LEFT JOIN LATERAL (
                 SELECT dante.get_self_occurrence_profile_patch(
                     :self_person_ref,occurrence.occurrence_ref
                 ) AS patch
             ) profile_edit ON true
             LEFT JOIN event_structure AS policy
               ON policy.source_native_ref=occurrence.source_native_ref
              AND policy.governing_recurrence_state_ref=
                  occurrence.governing_recurrence_state_ref
            )
            SELECT subject.owner_kind,
                   subject.subject_native_ref,
                   subject.title,
                   subject.source_kind,
                   subject.source_native_ref,
                   subject.occurrence_ref,
                   subject.life_area_override_present,
                   subject.life_area_override_ref,
                   subject.series_life_area_present,
                   subject.series_life_area_ref,
                   schedule.schedule_ref,
                   CASE WHEN subject.owner_kind='activity' THEN COALESCE((
                       SELECT user_lock.locked
                         FROM dante.get_self_schedule_placement_lock(
                             :self_person_ref,schedule.schedule_ref
                         ) AS user_lock
                   ),false) ELSE false END AS placement_locked,
                   schedule.material_state_ref,
                   schedule.temporal_form_code,
                   schedule.start_date,
                   schedule.end_date_exclusive,
                   schedule.floating_starts_local_at,
                   schedule.floating_ends_local_at,
                   schedule.named_starts_local_at,
                   schedule.named_ends_local_at,
                   schedule.schedule_zone_id,
                   schedule.schedule_end_zone_id,
                   schedule.resolved_start_at,
                   schedule.resolved_end_at,
                   schedule.starts_at,
                   schedule.ends_at,
                   schedule.coarse_local_date,
                   schedule.period_code,
                   occurrence.family_code,
                   occurrence.generated_date,
                   occurrence.generated_wall_time,
                   occurrence.clock_basis_code,
                   occurrence.zone_id AS occurrence_zone_id,
                   occurrence.resolved_at AS occurrence_resolved_at,
                   occurrence.expected_at,
                   occurrence.period_start_date,
                   occurrence.period_end_date_exclusive,
                   occurrence.frame_code,
                   occurrence.quota_zone_id,
                   occurrence.position_index
              FROM self_subject AS subject
              JOIN window_placement AS schedule
                ON schedule.subject_native_ref=subject.subject_native_ref
              LEFT JOIN activity_roles AS activity_role
                ON subject.owner_kind='activity'
               AND activity_role.subject_native_ref=subject.subject_native_ref
               AND activity_role.schedule_ref=schedule.schedule_ref
              LEFT JOIN scheduled_occurrence AS occurrence
                ON occurrence.occurrence_ref=subject.occurrence_ref
             WHERE subject.self_person_ref=:self_person_ref
               AND (
                   subject.owner_kind <> 'activity'
                   OR (
                       activity_role.role_code IS DISTINCT FROM 'planned'
                       AND (
                           activity_role.role_code IS DISTINCT FROM 'envelope'
                           OR NOT EXISTS (
                               SELECT 1
                                 FROM activity_roles AS occupied
                                WHERE occupied.subject_native_ref=subject.subject_native_ref
                                  AND occupied.role_code='interval'
                           )
                       )
                   )
               )
               AND (
                    subject.owner_kind <> 'occurrence'
                    OR schedule.schedule_ref = (
                        SELECT candidate.schedule_ref
                          FROM dante.schedule AS candidate
                          JOIN dante.schedule_current_placement AS candidate_current
                            ON candidate_current.scoped_owner_ref=candidate.schedule_ref
                         WHERE candidate.subject_native_ref=subject.occurrence_ref
                         ORDER BY candidate.schedule_ref
                         LIMIT 1
                    )
               )
             ORDER BY
                   CASE schedule.temporal_form_code
                       WHEN 'date_span' THEN schedule.start_date::timestamp
                       WHEN 'floating_local' THEN schedule.floating_starts_local_at
                       WHEN 'named_zone_local' THEN timezone(
                           CAST(:effective_zone_id AS text),
                           schedule.resolved_start_at
                       )
                       WHEN 'absolute' THEN timezone(
                           CAST(:effective_zone_id AS text),
                           schedule.starts_at
                       )
                       WHEN 'coarse_local_period' THEN schedule.coarse_local_date::timestamp
                   END,
                   CASE schedule.temporal_form_code
                       WHEN 'date_span' THEN 0
                       WHEN 'coarse_local_period' THEN 1
                       ELSE 2
                   END,
                   schedule.schedule_ref
            """
        )
        expected_statement = text(
            """
            WITH self_source AS (
                SELECT 'routine'::text AS source_kind,
                       routine.routine_ref AS source_native_ref,
                       CAST(:self_person_ref AS uuid) AS self_person_ref,
                       routine.title
                  FROM dante.list_self_routines(:self_person_ref) AS routine
                UNION ALL
                SELECT 'event'::text AS source_kind,
                       expectation.event_ref AS source_native_ref,
                       expectation.self_person_ref,
                       expectation.title
                  FROM dante.event_expectation AS expectation
            ), expected_occurrence AS MATERIALIZED (
                SELECT * FROM dante.list_self_expected_occurrences_in_window(
                    :self_person_ref,:start_date,:end_date_exclusive,:effective_zone_id
                )
            ), event_structure AS MATERIALIZED (
                SELECT state.source_native_ref,
                       state.governing_recurrence_state_ref,
                       policy.structure_snapshot
                  FROM (
                      SELECT DISTINCT occurrence.source_native_ref,
                             occurrence.governing_recurrence_state_ref
                        FROM expected_occurrence AS occurrence
                        JOIN dante.event_expectation AS event
                          ON event.event_ref=occurrence.source_native_ref
                         AND event.self_person_ref=:self_person_ref
                  ) AS state
             LEFT JOIN LATERAL dante.get_self_recurring_structure_policy_revision(
                 :self_person_ref,'event',state.source_native_ref,
                 state.governing_recurrence_state_ref
             ) AS policy ON true
            )
            SELECT occurrence.occurrence_ref,
                   occurrence.source_native_ref,
                   source.source_kind,
                   COALESCE(profile_edit.patch->>'title',source.title) AS title,
                   (
                       source.source_kind='event' AND
                       COALESCE(profile_edit.patch->'event_local' ? 'life_area_ref',false)
                   ) AS life_area_override_present,
                   CASE WHEN source.source_kind='event'
                       THEN NULLIF(profile_edit.patch->'event_local'->>'life_area_ref','')::uuid
                       ELSE NULL::uuid
                   END AS life_area_override_ref,
                   COALESCE(policy.structure_snapshot ? 'life_area_ref',false)
                       AS series_life_area_present,
                   NULLIF(policy.structure_snapshot->>'life_area_ref','')::uuid
                       AS series_life_area_ref,
                   occurrence.family_code,
                   occurrence.generated_date,
                   occurrence.generated_wall_time,
                   occurrence.clock_basis_code,
                   occurrence.zone_id AS occurrence_zone_id,
                   occurrence.resolved_at AS occurrence_resolved_at,
                   occurrence.expected_at,
                   occurrence.period_start_date,
                   occurrence.period_end_date_exclusive,
                   occurrence.frame_code,
                   occurrence.quota_zone_id,
                   occurrence.position_index
              FROM expected_occurrence AS occurrence
              JOIN self_source AS source
                ON source.source_native_ref=occurrence.source_native_ref
               AND source.self_person_ref=:self_person_ref
         LEFT JOIN LATERAL (
             SELECT dante.get_self_occurrence_profile_patch(
                 :self_person_ref,occurrence.occurrence_ref
             ) AS patch
         ) profile_edit ON true
         LEFT JOIN event_structure AS policy
           ON policy.source_native_ref=occurrence.source_native_ref
          AND policy.governing_recurrence_state_ref=
              occurrence.governing_recurrence_state_ref
             WHERE NOT dante.is_self_recurring_occurrence_superseded(
                       :self_person_ref,occurrence.occurrence_ref
                   )
               AND (
                   source.source_kind <> 'event'
                   OR NOT EXISTS (
                       SELECT 1 FROM dante.get_self_event_recurring_first_by_occurrence(
                           :self_person_ref, occurrence.occurrence_ref
                       )
                   )
               )
               AND NOT EXISTS (
                       SELECT 1
                         FROM dante.list_self_routine_occurrence_activities(
                                  :self_person_ref,
                                  ARRAY[occurrence.occurrence_ref]
                              ) AS materialized
                   )
             ORDER BY COALESCE(
                          occurrence.generated_date,
                          timezone(
                              CAST(:effective_zone_id AS text),
                              occurrence.expected_at
                          )::date,
                          occurrence.period_start_date
                      ),
                      occurrence.occurrence_ref
            """
        )

        try:
            async with self._session_factory() as database_session, database_session.begin():
                await prepare_home_read(database_session)
                rows = (
                    (
                        await database_session.execute(
                            statement,
                            {
                                "self_person_ref": context.self_person_ref,
                                "start_date": query.start_date,
                                "end_date_exclusive": query.end_date_exclusive,
                                "start_local_at": start_local_at,
                                "end_local_at": end_local_at,
                                "start_instant": start_instant,
                                "end_instant": end_instant,
                                "effective_zone_id": context.effective_zone_id,
                            },
                        )
                    )
                    .mappings()
                    .all()
                )
                expected_rows = (
                    (
                        await database_session.execute(
                            expected_statement,
                            {
                                "self_person_ref": context.self_person_ref,
                                "start_date": query.start_date,
                                "end_date_exclusive": query.end_date_exclusive,
                                "effective_zone_id": context.effective_zone_id,
                            },
                        )
                    )
                    .mappings()
                    .all()
                )
            scheduled_items = tuple(
                _item_from_row(row, effective_zone_id=context.effective_zone_id) for row in rows
            )
            expected_items = tuple(_expected_occurrence_from_row(row) for row in expected_rows)
            items = scheduled_items + expected_items
        except (SQLAlchemyError, KeyError, TypeError, ValueError) as exc:
            raise TimelinePersistenceError() from exc

        if not items:
            return empty_timeline_window_result(query=query, context=context)

        return TimelineWindowResult(
            start_date=query.start_date,
            end_date_exclusive=query.end_date_exclusive,
            effective_zone_id=context.effective_zone_id,
            self_person_ref=context.self_person_ref,
            items=items,
        )
