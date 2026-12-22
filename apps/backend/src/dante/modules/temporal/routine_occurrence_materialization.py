"""B14 composition from Routine Occurrences to Schedule and Reminder truth.

B06 remains the authority that evaluates and materializes Occurrence identities.
B02 remains the authority for each concrete Schedule. B11-C remains the authority
for each concrete Reminder. This module only applies the immutable manual-Create
Routine policy to newly/readably materialized Occurrences.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Literal, cast
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.temporal import availability_cycle
from dante.modules.temporal.authoring import (
    ActivityChildIntent,
    AuthoringLifeAreaIntent,
    AuthoringResult,
    TemporalAuthoringApplication,
)
from dante.modules.temporal.availability_guard import lock_roots, restartable
from dante.modules.temporal.event_occurrence_policy import (
    EventOccurrencePolicyApplication,
    EventOccurrencePolicyPersistenceError,
    EventOccurrencePolicyView,
)
from dante.modules.temporal.movement_policy import (
    MovementPolicyApplication,
    MovementPolicyRule,
)
from dante.modules.temporal.movement_policy import (
    _mutate_in_session as mutate_movement_in_session,
)
from dante.modules.temporal.occurrence import (
    CalendarCoordinate,
    ElapsedCoordinate,
    OccurrenceApplication,
    OccurrenceCheckpoint,
    OccurrenceInputError,
    OccurrenceOwner,
    OccurrencePersistenceError,
    OccurrenceWindowCheckpoint,
    _window_source_operation_id,
)
from dante.modules.temporal.placement_lock import PlacementLockApplication
from dante.modules.temporal.recurring_structure_policy import (
    RecurringStructurePolicyApplication,
    RecurringStructurePolicyError,
)
from dante.modules.temporal.routine_occurrence_policy import (
    RoutineOccurrencePolicyApplication,
    RoutineOccurrencePolicyPersistenceError,
    RoutineOccurrencePolicyView,
)
from dante.modules.temporal.schedule import (
    AbsoluteIntervalPlacement,
    DateSpanPlacement,
    FloatingLocalIntervalPlacement,
    NamedZoneLocalIntervalPlacement,
    SchedulePersistenceError,
    SchedulePlacement,
    TemporalScheduleApplication,
    establish_schedule_in_session,
)
from dante.modules.temporal.schedule_reminder import (
    ScheduleReminderApplication,
    ScheduleReminderPersistenceError,
)
from dante.platform.database.references import NativeRef
from dante.platform.observability.logging import log_event

_LOGGER = logging.getLogger(__name__)


class RoutineOccurrenceMaterializationApplication:
    """Checkpoint current sources and apply manual recurring Activity policy."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self._occurrences = OccurrenceApplication(session_factory)
        self._policies = RoutineOccurrencePolicyApplication(session_factory)
        self._event_policies = EventOccurrencePolicyApplication(session_factory)
        self._revised_policies = RecurringStructurePolicyApplication(session_factory)
        self._schedules = TemporalScheduleApplication(session_factory)
        self._reminders = ScheduleReminderApplication(session_factory)
        self._authoring = TemporalAuthoringApplication(session_factory)
        self._movement = MovementPolicyApplication(session_factory)
        self._locks = PlacementLockApplication(session_factory)

    @asynccontextmanager
    async def _write_session(self, existing: AsyncSession | None) -> AsyncIterator[AsyncSession]:
        if existing is not None:
            yield existing
        else:
            async with self._session_factory() as session, session.begin():
                yield session

    async def _sources(
        self, self_person_ref: NativeRef
    ) -> tuple[tuple[OccurrenceOwner, UUID], ...]:
        statement = text(
            """
            WITH self_routine AS (
                SELECT routine_ref,lifecycle_state
                  FROM dante.list_self_routines(:actor)
            )
            SELECT 'routine'::text AS owner,routine.routine_ref AS source_ref
              FROM self_routine AS routine
              JOIN dante.routine_recurrence_current_history AS current
                ON current.routine_ref=routine.routine_ref
               AND current.current_until_at IS NULL
             WHERE routine.lifecycle_state='active'
            UNION ALL
            SELECT 'event'::text AS owner,expectation.event_ref AS source_ref
              FROM dante.event_expectation AS expectation
              JOIN dante.event_recurrence_current_history AS current
                ON current.event_ref=expectation.event_ref
               AND current.current_until_at IS NULL
             WHERE expectation.self_person_ref=:actor
             ORDER BY owner,source_ref
            """
        )
        try:
            async with self._session_factory() as session, session.begin():
                rows = (
                    (await session.execute(statement, {"actor": self_person_ref})).mappings().all()
                )
        except SQLAlchemyError as exc:
            raise OccurrencePersistenceError() from exc
        sources: list[tuple[OccurrenceOwner, UUID]] = []
        for row in rows:
            owner = str(row["owner"])
            if owner not in {"routine", "event"}:
                raise OccurrencePersistenceError()
            sources.append((cast(OccurrenceOwner, owner), UUID(str(row["source_ref"]))))
        return tuple(sources)

    @staticmethod
    def _placement(
        occurrence_ref: UUID,
        coordinate: CalendarCoordinate | ElapsedCoordinate,
        policy: RoutineOccurrencePolicyView,
    ) -> SchedulePlacement:
        duration = timedelta(minutes=policy.duration_minutes)
        if isinstance(coordinate, ElapsedCoordinate):
            return AbsoluteIntervalPlacement(
                starts_at=coordinate.expected_at,
                ends_at=coordinate.expected_at + duration,
            )

        wall_time = coordinate.generated_wall_time
        if wall_time is None:
            raise OccurrenceInputError(
                f"Routine Occurrence {occurrence_ref} has no wall time for its Schedule policy."
            )
        starts_local = datetime.combine(coordinate.generated_date, wall_time)
        ends_local = starts_local + duration
        if coordinate.clock_basis_code == "floating_local":
            return FloatingLocalIntervalPlacement(
                starts_local_at=starts_local,
                ends_local_at=ends_local,
            )
        if coordinate.clock_basis_code == "absolute_utc":
            starts_at = starts_local.replace(tzinfo=UTC)
            return AbsoluteIntervalPlacement(
                starts_at=starts_at,
                ends_at=starts_at + duration,
            )
        if coordinate.zone_id is None:
            raise OccurrenceInputError("Named-zone Routine Occurrence has no zone id.")
        disambiguation: Literal["earlier", "later"] = "earlier"
        if coordinate.resolved_at is not None:
            local = coordinate.resolved_at.astimezone(ZoneInfo(coordinate.zone_id))
            disambiguation = "later" if local.fold == 1 else "earlier"
        return NamedZoneLocalIntervalPlacement(
            starts_local_at=starts_local,
            ends_local_at=ends_local,
            zone_id=coordinate.zone_id,
            disambiguation=disambiguation,
        )

    @staticmethod
    def _event_placement(
        occurrence_ref: UUID,
        coordinate: CalendarCoordinate,
        policy: EventOccurrencePolicyView,
    ) -> SchedulePlacement:
        if policy.placement_kind == "all_day":
            if policy.duration_days is None:
                raise OccurrenceInputError("Recurring all-day Event policy has no duration.")
            start_date = coordinate.generated_date
            return DateSpanPlacement(
                start_date=start_date,
                end_date_exclusive=start_date + timedelta(days=policy.duration_days),
            )

        if policy.duration_minutes is None:
            raise OccurrenceInputError("Recurring timed Event policy has no duration.")
        wall_time = coordinate.generated_wall_time
        if wall_time is None:
            raise OccurrenceInputError(
                f"Event Occurrence {occurrence_ref} has no wall time for its Schedule policy."
            )
        starts_local = datetime.combine(coordinate.generated_date, wall_time)
        ends_local = starts_local + timedelta(minutes=policy.duration_minutes)
        if coordinate.clock_basis_code == "floating_local":
            return FloatingLocalIntervalPlacement(
                starts_local_at=starts_local,
                ends_local_at=ends_local,
            )
        if coordinate.clock_basis_code == "absolute_utc":
            starts_at = starts_local.replace(tzinfo=UTC)
            return AbsoluteIntervalPlacement(
                starts_at=starts_at,
                ends_at=starts_at + timedelta(minutes=policy.duration_minutes),
            )
        if coordinate.zone_id is None:
            raise OccurrenceInputError("Named-zone Event Occurrence has no zone id.")
        disambiguation: Literal["earlier", "later"] = "earlier"
        if coordinate.resolved_at is not None:
            local = coordinate.resolved_at.astimezone(ZoneInfo(coordinate.zone_id))
            disambiguation = "later" if local.fold == 1 else "earlier"
        return NamedZoneLocalIntervalPlacement(
            starts_local_at=starts_local,
            ends_local_at=ends_local,
            zone_id=coordinate.zone_id,
            disambiguation=disambiguation,
        )

    async def _apply_event_policy(
        self,
        *,
        self_person_ref: NativeRef,
        source_ref: UUID,
        checkpoint: OccurrenceCheckpoint,
    ) -> None:
        revisions: dict[UUID, EventOccurrencePolicyView | None] = {}
        # Reuse one consistent read transaction for the source template and
        # the first-instance link, avoiding a second connection per Event.
        async with self._session_factory() as session, session.begin():
            initial_policy = await self._event_policies.get_in_session(
                session, self_person_ref=self_person_ref, event_ref=source_ref
            )
            first_occurrence_ref = await session.scalar(
                text(
                    "SELECT first_occurrence_ref "
                    "FROM dante.get_self_event_recurring_first_by_source(:actor,:source)"
                ),
                {"actor": self_person_ref, "source": source_ref},
            )

        for occurrence in checkpoint.occurrences:
            if occurrence.occurrence_ref == first_occurrence_ref:
                continue
            if occurrence.skipped or occurrence.coordinate is None:
                continue
            state = occurrence.governing_recurrence_state_ref
            if state is not None and state not in revisions:
                revisions[state] = await self._revised_policies.event(
                    self_person_ref=self_person_ref,
                    event_ref=source_ref,
                    recurrence_state_ref=state,
                )
            policy = revisions.get(state) if state is not None else None
            policy = policy or initial_policy
            if policy is None:
                continue
            if not isinstance(occurrence.coordinate, CalendarCoordinate):
                raise OccurrenceInputError(
                    "Recurring Event Create currently requires calendar Occurrences."
                )
            schedule_operation = f"b14:event-schedule:{occurrence.occurrence_ref}"
            placement = self._event_placement(
                occurrence.occurrence_ref,
                occurrence.coordinate,
                policy,
            )
            if policy.placement_protected:
                # Schedule and placement protection are one atomic write.
                # On replay leave an existing user's lock/unlock untouched:
                # a locally changed Occurrence is never forced back to the
                # source template during a subsequent checkpoint.
                async with self._session_factory() as schedule_session, schedule_session.begin():
                    schedule = await establish_schedule_in_session(
                        schedule_session,
                        self_person_ref=self_person_ref,
                        operation_id=schedule_operation,
                        subject_native_ref=NativeRef(occurrence.occurrence_ref),
                        placement=placement,
                    )
                    if not schedule.replayed:
                        await schedule_session.execute(
                            text(
                                "SELECT * FROM dante.set_self_schedule_placement_lock("
                                ":actor,:schedule,true,0)"
                            ),
                            {"actor": self_person_ref, "schedule": schedule.schedule_ref},
                        )
            else:
                schedule = await self._schedules.establish_schedule(
                    self_person_ref=self_person_ref,
                    operation_id=schedule_operation,
                    subject_native_ref=NativeRef(occurrence.occurrence_ref),
                    placement=placement,
                )
            if policy.reminder_lead_minutes is not None:
                await self._reminders.configure(
                    self_person_ref=self_person_ref,
                    schedule_ref=schedule.schedule_ref,
                    operation_id=f"b14:event-reminder:{occurrence.occurrence_ref}",
                    expected_material_state_ref=None,
                    enabled=True,
                    lead_minutes=policy.reminder_lead_minutes,
                )
            await self._set_reality(
                self_person_ref=self_person_ref,
                subject_kind="occurrence",
                subject_ref=occurrence.occurrence_ref,
                mode=policy.reality_mode,
                operation_suffix=f"event:{source_ref}",
            )
            await self._create_objectives(
                self_person_ref=self_person_ref,
                subject_kind="occurrence",
                subject_ref=occurrence.occurrence_ref,
                objectives=policy.objectives,
            )

    async def _routine_source(
        self, *, self_person_ref: NativeRef, routine_ref: UUID
    ) -> tuple[str, UUID | None]:
        try:
            async with self._session_factory() as session, session.begin():
                row = (
                    (
                        await session.execute(
                            text(
                                """SELECT title,life_area_ref
                                 FROM dante.list_self_routines(:actor)
                                WHERE routine_ref=:routine"""
                            ),
                            {"actor": self_person_ref, "routine": routine_ref},
                        )
                    )
                    .mappings()
                    .one_or_none()
                )
        except SQLAlchemyError as exc:
            raise OccurrencePersistenceError() from exc
        if row is None:
            raise OccurrencePersistenceError()
        return str(row["title"]), (
            None if row["life_area_ref"] is None else UUID(str(row["life_area_ref"]))
        )

    @staticmethod
    def _template_window(
        occurrence_ref: UUID,
        coordinate: CalendarCoordinate,
        value: object,
    ) -> NamedZoneLocalIntervalPlacement:
        if not isinstance(value, dict):
            raise OccurrenceInputError("Recurring Activity template window is invalid.")
        offset = value.get("start_offset_minutes")
        duration = value.get("duration_minutes")
        if (
            isinstance(offset, bool)
            or not isinstance(offset, int)
            or isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration <= 0
        ):
            raise OccurrenceInputError("Recurring Activity template window is invalid.")
        wall_time = coordinate.generated_wall_time
        if wall_time is None or coordinate.zone_id is None:
            raise OccurrenceInputError(
                f"Routine Occurrence {occurrence_ref} cannot resolve its Activity template."
            )
        if coordinate.clock_basis_code != "named_zone":
            raise OccurrenceInputError(
                "Manual recurring Activity templates require named-zone calendar recurrence."
            )
        base = datetime.combine(coordinate.generated_date, wall_time)
        starts_local = base + timedelta(minutes=offset)
        ends_local = starts_local + timedelta(minutes=duration)
        disambiguation: Literal["earlier", "later"] = "earlier"
        if coordinate.resolved_at is not None:
            local = coordinate.resolved_at.astimezone(ZoneInfo(coordinate.zone_id))
            disambiguation = "later" if local.fold == 1 else "earlier"
        return NamedZoneLocalIntervalPlacement(
            starts_local_at=starts_local,
            ends_local_at=ends_local,
            zone_id=coordinate.zone_id,
            disambiguation=disambiguation,
        )

    @classmethod
    def _planned_template_window(
        cls,
        occurrence_ref: UUID,
        coordinate: CalendarCoordinate,
        value: object,
    ) -> NamedZoneLocalIntervalPlacement | None:
        if isinstance(value, dict) and value.get("time_enabled") is False:
            if (
                set(value) != {"name", "time_enabled"}
                or not isinstance(value["name"], str)
                or not value["name"].strip()
            ):
                raise OccurrenceInputError("Untimed recurring Activity Session is invalid.")
            return None
        return cls._template_window(occurrence_ref, coordinate, value)

    async def _bind_activity(
        self,
        *,
        self_person_ref: NativeRef,
        occurrence_ref: UUID,
        activity_ref: NativeRef,
        session: AsyncSession | None = None,
    ) -> None:
        try:
            async with self._write_session(session) as session:
                await session.execute(
                    text(
                        "SELECT * FROM dante.bind_self_routine_occurrence_activity("
                        ":actor,:occurrence,:activity)"
                    ),
                    {
                        "actor": self_person_ref,
                        "occurrence": occurrence_ref,
                        "activity": activity_ref,
                    },
                )
        except SQLAlchemyError as exc:
            raise OccurrencePersistenceError() from exc

    async def _bound_activities(
        self,
        *,
        self_person_ref: NativeRef,
        occurrence_refs: tuple[UUID, ...],
    ) -> set[UUID]:
        """Read completed materializations in one owner-scoped round trip.

        Binding is deliberately the completion marker.  A later Timeline
        checkpoint must not replay authoring for that Activity: a local replan
        is factual planned-instance state, not a request to recreate the
        Activity from its old Routine template.
        """

        if not occurrence_refs:
            return set()
        try:
            async with self._session_factory() as session, session.begin():
                rows = await session.execute(
                    text(
                        """
                        SELECT occurrence_ref
                          FROM dante.list_self_routine_occurrence_activities(
                            :actor,CAST(:occurrences AS uuid[])
                          )
                        """
                    ),
                    {"actor": self_person_ref, "occurrences": list(occurrence_refs)},
                )
        except SQLAlchemyError as exc:
            raise OccurrencePersistenceError() from exc
        return {UUID(str(value)) for value in rows.scalars()}

    async def _set_reality(
        self,
        *,
        self_person_ref: NativeRef,
        subject_kind: Literal["activity", "event", "occurrence"],
        subject_ref: UUID,
        mode: object,
        operation_suffix: str,
        session: AsyncSession | None = None,
    ) -> None:
        if mode == "manual":
            return
        if mode not in {"review_on_end", "auto_confirm_outcome"}:
            raise OccurrenceInputError("Recurring Reality policy is invalid.")
        operation_id = f"b14:reality:{operation_suffix}:{subject_ref}"
        intent = {
            "version": 1,
            "subject_kind": subject_kind,
            "subject_native_ref": str(subject_ref),
            "mode_code": mode,
            "expected_state_ref": None,
        }
        fingerprint = hashlib.sha256(
            json.dumps(intent, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        try:
            async with self._write_session(session) as session:
                await session.execute(
                    text(
                        """SELECT * FROM dante.set_self_reality_review_policy(
                             :actor,:operation,:fingerprint,:kind,:subject,
                             :state,:mode,NULL)"""
                    ),
                    {
                        "actor": self_person_ref,
                        "operation": operation_id,
                        "fingerprint": fingerprint,
                        "kind": subject_kind,
                        "subject": subject_ref,
                        "state": uuid7(),
                        "mode": mode,
                    },
                )
        except SQLAlchemyError as exc:
            raise OccurrencePersistenceError() from exc

    async def _create_objectives(
        self,
        *,
        self_person_ref: NativeRef,
        subject_kind: Literal["activity", "event", "occurrence"],
        subject_ref: UUID,
        objectives: object,
        session: AsyncSession | None = None,
    ) -> None:
        if objectives is None:
            return
        if not isinstance(objectives, (list, tuple)) or len(objectives) > 100:
            raise OccurrenceInputError("Recurring Objectives template is invalid.")

        index = -1  # A pool/transaction failure can occur before the first row.
        try:
            async with self._write_session(session) as write_session:
                for index, raw in enumerate(objectives):
                    if not isinstance(raw, dict):
                        raise OccurrenceInputError("Recurring Objective template is invalid.")
                    label = str(raw.get("label", "")).strip()
                    result_kind = raw.get("result_kind")
                    comparator = raw.get("comparator_code")
                    target_value = raw.get("target_value")
                    target_min = raw.get("target_min")
                    target_max = raw.get("target_max")
                    unit_code = raw.get("unit_code")
                    presentation_order = raw.get("presentation_order", index)
                    if not label or not isinstance(presentation_order, int):
                        raise OccurrenceInputError("Recurring Objective template is invalid.")

                    intent = {
                        "version": 1,
                        "subject_kind": subject_kind,
                        "subject_native_ref": str(subject_ref),
                        "label": label,
                        "result_kind": result_kind,
                        "comparator_code": comparator,
                        "target_value": target_value,
                        "target_min": target_min,
                        "target_max": target_max,
                        "unit_code": unit_code,
                        "presentation_order": presentation_order,
                    }
                    fingerprint = hashlib.sha256(
                        json.dumps(intent, sort_keys=True, separators=(",", ":")).encode("utf-8")
                    ).hexdigest()
                    operation_id = f"b14:objective:{subject_kind}:{subject_ref}:{index}"
                    params = {
                        "actor": self_person_ref,
                        "operation": operation_id,
                        "fingerprint": fingerprint,
                        "objective": uuid7(),
                        "subject": subject_ref,
                        "label": label,
                        "result_kind": result_kind,
                        "comparator": comparator,
                        "target_value": target_value,
                        "target_min": target_min,
                        "target_max": target_max,
                        "unit": unit_code,
                        "presentation_order": presentation_order,
                    }
                    if subject_kind == "occurrence":
                        statement = """
                            SELECT * FROM dante.create_self_occurrence_objective(
                                :actor,:operation,:fingerprint,:objective,:subject,
                                :label,:result_kind,:comparator,
                                CAST(:target_value AS numeric),
                                CAST(:target_min AS numeric),
                                CAST(:target_max AS numeric),
                                :unit,:presentation_order
                            )
                        """
                    else:
                        statement = """
                            SELECT * FROM dante.create_self_temporal_objective(
                                :actor,:operation,:fingerprint,:objective,:kind,:subject,
                                :label,:result_kind,:comparator,
                                CAST(:target_value AS numeric),
                                CAST(:target_min AS numeric),
                                CAST(:target_max AS numeric),
                                :unit,:presentation_order
                            )
                        """
                        params["kind"] = subject_kind
                    await write_session.execute(text(statement), params)
        except SQLAlchemyError as exc:
            # A failed Objective write aborts the checkpoint transaction.
            # Emit one bounded, source-owned diagnostic while the SQLSTATE is
            # still available. Never log Objective labels, IDs, SQL arguments
            # or the raw psycopg exception message (may contain user data).
            driver_error = getattr(exc, "orig", None)
            sqlstate = getattr(driver_error, "sqlstate", None)
            log_event(
                _LOGGER,
                logging.ERROR,
                "temporal.occurrence.objective_materialization_failed",
                fields={
                    "dependency": "postgresql",
                    "error_category": "persistence",
                    "error_code": "temporal.occurrence.persistence_unavailable",
                    "failure_stage": "objective_create",
                    "subject_kind": subject_kind,
                    "objective_index": index,
                    "sqlstate": sqlstate if isinstance(sqlstate, str) else "unknown",
                    "outcome": "failed",
                },
                exception=driver_error if isinstance(driver_error, BaseException) else exc,
            )
            raise OccurrencePersistenceError() from exc

    async def _protect_schedules(
        self,
        *,
        self_person_ref: NativeRef,
        occurrence_ref: UUID,
        result: AuthoringResult,
        session: AsyncSession | None = None,
    ) -> None:
        schedules = [
            *([result.schedule] if result.schedule is not None else []),
            *result.activity_intervals,
            *result.planned_slices,
            *[
                schedule
                for child in result.children
                for schedule in (
                    *([child.schedule] if child.schedule is not None else []),
                    *child.planned_slices,
                )
            ],
        ]
        for index, schedule in enumerate(schedules):
            operation_id = f"b14:movement-lock:{index}:{occurrence_ref}"
            rule = MovementPolicyRule(automatic_movement="blocked", acceptance_path="direct")
            if session is None:
                await self._movement.create_policy(
                    self_person_ref=self_person_ref,
                    operation_id=operation_id,
                    schedule_ref=schedule.schedule_ref,
                    rule=rule,
                )
                await self._locks.set(
                    self_person_ref=self_person_ref,
                    schedule_ref=schedule.schedule_ref,
                    locked=True,
                    expected_revision=None,
                )
            else:
                await mutate_movement_in_session(
                    session,
                    self_person_ref=self_person_ref,
                    operation_id=operation_id,
                    mutation_kind="create",
                    schedule_ref=schedule.schedule_ref,
                    expected_material_state_ref=None,
                    rule=rule,
                )
                await session.execute(
                    text(
                        "SELECT * FROM dante.set_self_schedule_placement_lock("
                        ":actor,:schedule,true,NULL)"
                    ),
                    {"actor": self_person_ref, "schedule": schedule.schedule_ref},
                )

    async def _profile_override(
        self,
        *,
        self_person_ref: NativeRef,
        occurrence_ref: UUID,
    ) -> dict[str, object]:
        """Accepted future/single metadata corrections, not historical Actual."""

        try:
            async with self._session_factory() as session, session.begin():
                row = await session.scalar(
                    text("SELECT dante.get_self_occurrence_profile_patch(:actor,:occurrence)"),
                    {"actor": self_person_ref, "occurrence": occurrence_ref},
                )
        except SQLAlchemyError as exc:
            raise OccurrencePersistenceError() from exc
        if row is None or not isinstance(row, dict):
            raise OccurrencePersistenceError()
        return row

    async def _materialize_activity(
        self,
        *,
        self_person_ref: NativeRef,
        source_ref: UUID,
        occurrence_ref: UUID,
        coordinate: CalendarCoordinate,
        policy: RoutineOccurrencePolicyView,
    ) -> None:
        template = policy.activity_template
        title, life_area_ref = await self._routine_source(
            self_person_ref=self_person_ref,
            routine_ref=source_ref,
        )
        if "life_area_ref" in template:
            area_value = template["life_area_ref"]
            if area_value is not None:
                try:
                    life_area_ref = UUID(str(area_value))
                except (TypeError, ValueError) as exc:
                    raise OccurrenceInputError("Recurring Activity Life Area is invalid.") from exc
            else:
                life_area_ref = None
        correction = await self._profile_override(
            self_person_ref=self_person_ref,
            occurrence_ref=occurrence_ref,
        )
        title = cast(str, correction.get("title", title))
        all_day = template.get("placement_kind") == "all_day"
        root_placement: DateSpanPlacement | NamedZoneLocalIntervalPlacement
        if all_day:
            days = template.get("duration_days")
            if (
                type(days) is not int
                or not 1 <= days <= 365
                or policy.duration_minutes != days * 1440
                or coordinate.generated_wall_time is not None
                or coordinate.clock_basis_code != "named_zone"
            ):
                raise OccurrenceInputError("Recurring all-day Activity policy is invalid.")
            root_placement = DateSpanPlacement(
                start_date=coordinate.generated_date,
                end_date_exclusive=coordinate.generated_date + timedelta(days=days),
            )
        else:
            root_window = template.get(
                "root_window",
                {"start_offset_minutes": 0, "duration_minutes": policy.duration_minutes},
            )
            root_placement = self._template_window(occurrence_ref, coordinate, root_window)
        interval_rows = template.get("activity_intervals", [])
        if not isinstance(interval_rows, list):
            raise OccurrenceInputError("Recurring Activity intervals are invalid.")
        if all_day and interval_rows:
            raise OccurrenceInputError("Recurring all-day Activity cannot contain timed intervals.")
        intervals = tuple(
            self._template_window(occurrence_ref, coordinate, value) for value in interval_rows
        )
        planned_rows = template.get("planned_slices", [])
        if not isinstance(planned_rows, list):
            raise OccurrenceInputError("Recurring Activity planned Sessions are invalid.")
        if all_day and any(
            not isinstance(row, dict) or row.get("time_enabled") is not False
            for row in planned_rows
        ):
            raise OccurrenceInputError("Recurring all-day Sessions must be untimed.")
        # A named, untimed planned Session remains an unplaced Schedule in each
        # occurrence. It must not be replaced with an invented clock interval.
        planned_slices = tuple(
            self._planned_template_window(occurrence_ref, coordinate, value)
            for value in planned_rows
        )
        planned_names = tuple(
            str(value.get("name", "")).strip() for value in planned_rows if isinstance(value, dict)
        )
        if len(planned_names) != len(planned_slices):
            raise OccurrenceInputError("Recurring Activity Session names are invalid.")

        child_rows = template.get("children", [])
        if not isinstance(child_rows, list):
            raise OccurrenceInputError("Recurring Activity children are invalid.")
        children: list[ActivityChildIntent] = []
        child_reality: list[object] = []
        for row in child_rows:
            if not isinstance(row, dict):
                raise OccurrenceInputError("Recurring Activity child is invalid.")
            child_planned = row.get("planned_slices", [])
            if not isinstance(child_planned, list):
                raise OccurrenceInputError("Recurring child Sessions are invalid.")
            placement_value = row.get("placement")
            children.append(
                ActivityChildIntent(
                    title=str(row.get("title", "")).strip(),
                    requirement_code=cast(
                        Literal["required", "optional"],
                        row.get("requirement_code", "required"),
                    ),
                    presentation_order=len(children) + 1,
                    placement=(
                        None
                        if placement_value is None
                        else self._template_window(occurrence_ref, coordinate, placement_value)
                    ),
                    planned_slices=tuple(
                        self._template_window(occurrence_ref, coordinate, value)
                        for value in child_planned
                    ),
                    planned_slice_names=tuple(
                        str(value.get("name", "")).strip()
                        for value in child_planned
                        if isinstance(value, dict)
                    ),
                    session_capture_mode=cast(
                        Literal["disabled", "record", "live", "record_and_live"],
                        row.get("session_capture_mode", "disabled"),
                    ),
                )
            )
            child_reality.append(row.get("reality_mode", "manual"))

        minimum = template.get("minimum_session_duration_microseconds")
        if minimum is not None and (
            isinstance(minimum, bool) or not isinstance(minimum, int) or minimum <= 0
        ):
            raise OccurrenceInputError("Recurring Activity Session minimum is invalid.")

        async def complete(session: AsyncSession, result: AuthoringResult) -> None:
            await self._set_reality(
                self_person_ref=self_person_ref,
                subject_kind="activity",
                subject_ref=result.item.subject_native_ref,
                mode=template.get("reality_mode", "manual"),
                operation_suffix=f"routine-root:{occurrence_ref}",
                session=session,
            )
            await self._create_objectives(
                self_person_ref=self_person_ref,
                subject_kind="activity",
                subject_ref=result.item.subject_native_ref,
                objectives=template.get("objectives", []),
                session=session,
            )
            for index, child in enumerate(result.children):
                await self._set_reality(
                    self_person_ref=self_person_ref,
                    subject_kind="activity",
                    subject_ref=child.item.subject_native_ref,
                    mode=child_reality[index] if index < len(child_reality) else "manual",
                    operation_suffix=f"routine-child:{occurrence_ref}:{index}",
                    session=session,
                )
            if bool(template.get("placement_protected", False)):
                await self._protect_schedules(
                    self_person_ref=self_person_ref,
                    occurrence_ref=occurrence_ref,
                    result=result,
                    session=session,
                )
            if policy.reminder_lead_minutes is not None:
                if result.schedule is None:
                    raise OccurrenceInputError(
                        "Recurring Activity Reminder requires an accepted root Schedule."
                    )
                await self._reminders.configure(
                    self_person_ref=self_person_ref,
                    schedule_ref=result.schedule.schedule_ref,
                    operation_id=f"b14:reminder:{occurrence_ref}",
                    expected_material_state_ref=None,
                    enabled=True,
                    lead_minutes=policy.reminder_lead_minutes,
                    session=session,
                )
            # Binding marks a fully applied occurrence in this same transaction.
            await self._bind_activity(
                self_person_ref=self_person_ref,
                occurrence_ref=occurrence_ref,
                activity_ref=result.item.subject_native_ref,
                session=session,
            )

        await self._authoring.create_activity(
            self_person_ref=self_person_ref,
            operation_id=f"b14:occurrence-activity:{occurrence_ref}",
            title=title,
            life_area_intent=(
                None
                if life_area_ref is None
                else AuthoringLifeAreaIntent(life_area_ref=life_area_ref)
            ),
            description=cast(
                str | None, correction.get("description", template.get("description"))
            ),
            location=cast(str | None, correction.get("location", template.get("location"))),
            item_color_code=cast(
                str | None, correction.get("color_code", template.get("item_color_code"))
            ),
            placement=root_placement,
            session_capture_mode=cast(str, template.get("session_capture_mode", "disabled")),
            minimum_session_duration_microseconds=minimum,
            child_guard_mode=cast(str, template.get("child_guard_mode", "none")),
            planned_slices=planned_slices,
            activity_intervals=intervals,
            planned_slice_names=planned_names,
            children=tuple(children),
            on_created=complete,
        )

    async def _apply_routine_policy(
        self,
        *,
        self_person_ref: NativeRef,
        source_ref: UUID,
        checkpoint: OccurrenceCheckpoint,
    ) -> None:
        initial_policy = await self._policies.get(
            self_person_ref=self_person_ref,
            routine_ref=source_ref,
        )
        revisions: dict[UUID, RoutineOccurrencePolicyView | None] = {}

        bound_activities = await self._bound_activities(
            self_person_ref=self_person_ref,
            occurrence_refs=tuple(
                item.occurrence_ref
                for item in checkpoint.occurrences
                if not item.skipped and item.coordinate is not None
            ),
        )

        for occurrence in checkpoint.occurrences:
            if occurrence.skipped or occurrence.coordinate is None:
                continue
            state = occurrence.governing_recurrence_state_ref
            if state is not None and state not in revisions:
                revisions[state] = await self._revised_policies.routine(
                    self_person_ref=self_person_ref,
                    routine_ref=source_ref,
                    recurrence_state_ref=state,
                )
            policy = revisions.get(state) if state is not None else None
            policy = policy or initial_policy
            if policy is None:
                continue
            coordinate = occurrence.coordinate
            if policy.activity_template:
                if not isinstance(coordinate, CalendarCoordinate):
                    raise OccurrenceInputError(
                        "Recurring Activity templates require calendar Occurrences."
                    )
                if occurrence.occurrence_ref in bound_activities:
                    # The Activity was fully materialized already.  Local
                    # planning/profile changes are preserved as an exception;
                    # repeating its original create id with the template would
                    # turn a harmless Timeline refresh into an id conflict.
                    continue
                await self._materialize_activity(
                    self_person_ref=self_person_ref,
                    source_ref=source_ref,
                    occurrence_ref=occurrence.occurrence_ref,
                    coordinate=coordinate,
                    policy=policy,
                )
                continue
            if not isinstance(coordinate, CalendarCoordinate | ElapsedCoordinate):
                raise OccurrenceInputError(
                    "Manual recurring Activity policy requires a concrete calendar or elapsed coordinate."
                )
            schedule = await self._schedules.establish_schedule(
                self_person_ref=self_person_ref,
                operation_id=f"b14:schedule:{occurrence.occurrence_ref}",
                subject_native_ref=NativeRef(occurrence.occurrence_ref),
                placement=self._placement(
                    occurrence.occurrence_ref,
                    coordinate,
                    policy,
                ),
            )
            if policy.reminder_lead_minutes is not None:
                await self._reminders.configure(
                    self_person_ref=self_person_ref,
                    schedule_ref=schedule.schedule_ref,
                    operation_id=f"b14:reminder:{occurrence.occurrence_ref}",
                    expected_material_state_ref=None,
                    enabled=True,
                    lead_minutes=policy.reminder_lead_minutes,
                )

    async def _pending_legacy_event_sources(self, actor: NativeRef) -> frozenset[UUID]:
        """Read pending Event seeds once; avoid a transaction per healthy Event."""
        try:
            async with self._session_factory() as session, session.begin():
                rows = (
                    await session.scalars(
                        text(
                            "SELECT source_event_ref "
                            "FROM dante.list_self_event_pending_first_sources(:actor)"
                        ),
                        {"actor": actor},
                    )
                ).all()
            return frozenset(UUID(str(source)) for source in rows)
        except SQLAlchemyError as exc:
            raise OccurrencePersistenceError() from exc

    async def checkpoint_window(
        self,
        *,
        self_person_ref: NativeRef,
        operation_id: str,
        start_date: date,
        end_date_exclusive: date,
        effective_zone_id: str,
    ) -> OccurrenceWindowCheckpoint:
        checkpoints: list[OccurrenceCheckpoint] = []
        try:
            sources = await self._sources(self_person_ref)
            pending_first = (
                await self._pending_legacy_event_sources(self_person_ref)
                if any(owner == "event" for owner, _ in sources)
                else frozenset()
            )
            for owner, source_ref in sources:
                if owner == "event" and source_ref in pending_first:
                    # Independent, complete repair under the original source gate.
                    async with self._session_factory() as repair, repair.begin():
                        await repair.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
                        await repair.execute(
                            text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
                            {"key": f"dante:recurrence-materialization:{source_ref}"},
                        )
                        if await repair.scalar(
                            text("SELECT to_regclass('dante.availability_guard') IS NOT NULL")
                        ):
                            await lock_roots(repair, self_person_ref)
                        await repair.scalar(
                            text("SELECT dante.repair_self_event_legacy_first(:actor,:source)"),
                            {"actor": self_person_ref, "source": source_ref},
                        )
                request = availability_cycle.Step(
                    _window_source_operation_id(
                        root_operation_id=operation_id,
                        owner=owner,
                        source_ref=source_ref,
                        start_date=start_date,
                        end_date_exclusive=end_date_exclusive,
                        effective_zone_id=effective_zone_id,
                    ),
                    start_date,
                    end_date_exclusive,
                    effective_zone_id,
                )
                for attempt in range(3):
                    try:
                        async with availability_cycle.reserve_pair(self._session_factory) as (
                            gate,
                            child,
                        ):
                            checkpoint, cycle, recovering = await availability_cycle.checkpoint(
                                gate,
                                child,
                                self._occurrences,
                                self_person_ref,
                                owner,
                                source_ref,
                                request,
                            )
                            joined = RoutineOccurrenceMaterializationApplication(
                                async_sessionmaker(
                                    await gate.connection(),
                                    expire_on_commit=False,
                                    join_transaction_mode="create_savepoint",
                                )
                            )
                            apply_policy = (
                                joined._apply_routine_policy
                                if owner == "routine"
                                else joined._apply_event_policy
                            )
                            await apply_policy(
                                self_person_ref=self_person_ref,
                                source_ref=source_ref,
                                checkpoint=checkpoint,
                            )
                            if cycle is not None:
                                cycle.phase = "closed"
                                cycle.last_step = 2
                    except Exception as exc:
                        if attempt == 2 or not restartable(exc):
                            raise
                        continue
                    if not recovering:
                        checkpoints.append(checkpoint)
                        break
                else:
                    raise OccurrencePersistenceError("Concurrent recovery did not settle")
        except (
            RoutineOccurrencePolicyPersistenceError,
            EventOccurrencePolicyPersistenceError,
            RecurringStructurePolicyError,
            SchedulePersistenceError,
            ScheduleReminderPersistenceError,
        ) as exc:
            raise OccurrencePersistenceError() from exc

        return OccurrenceWindowCheckpoint(
            start_date=start_date,
            end_date_exclusive=end_date_exclusive,
            effective_zone_id=effective_zone_id,
            source_count=len(checkpoints),
            occurrence_count=sum(len(item.occurrences) for item in checkpoints),
            replayed_source_count=sum(int(item.replayed) for item in checkpoints),
        )
