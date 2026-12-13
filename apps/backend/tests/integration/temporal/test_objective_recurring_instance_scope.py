"""M2 selected generated Objective + only later future, Routine/Event provenance."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from typing import Any, Literal
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

import pytest
from fastapi import Request, Response
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from tests.integration.temporal.test_primary_life_area_assignment import _seed_self
from tests.integration.temporal.test_recurring_event_create import _daily_named_zone
from tests.integration.temporal.test_recurring_profile_scoped_edit import _daily
from tests.integration.temporal.test_schedule_place import _context

from dante.modules.temporal.application import (
    TemporalTimelineApplication,
    TimelineNamedZoneLocalActivityItem,
)
from dante.modules.temporal.contracts import TimelineWindowQuery
from dante.modules.temporal.event_occurrence_policy import EventOccurrencePolicyApplication
from dante.modules.temporal.occurrence import (
    OccurrenceApplication,
    _window_source_operation_id,
)
from dante.modules.temporal.reality_objective_api import (
    ObjectiveDefinitionReviseCommand,
    get_objective_series_state,
    revise_objective_definition,
)
from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
from dante.modules.temporal.recurring_series_edit import RecurringSeriesEditApplication
from dante.modules.temporal.routine_occurrence_materialization import (
    RoutineOccurrenceMaterializationApplication,
)
from dante.modules.temporal.routine_occurrence_policy import RoutineOccurrencePolicyApplication
from dante.platform.database.references import NativeRef
from dante.platform.database.runtime import create_database_runtime

pytestmark = pytest.mark.postgres
ZONE = "Europe/Rome"


async def _definition(runtime: Any, actor: UUID, objective: UUID) -> Any:
    async with runtime.session_factory() as session, session.begin():
        return (
            (
                await session.execute(
                    text(
                        "SELECT * FROM dante.get_self_temporal_objective_definition(:actor,:objective)"
                    ),
                    {"actor": actor, "objective": objective},
                )
            )
            .mappings()
            .one()
        )


async def _series_state(runtime: Any, actor: UUID, objective: UUID) -> Any:
    async with runtime.session_factory() as session, session.begin():
        return (
            (
                await session.execute(
                    text("SELECT * FROM dante.get_self_objective_series_state(:actor,:objective)"),
                    {"actor": actor, "objective": objective},
                )
            )
            .mappings()
            .one_or_none()
        )


async def _apply(
    runtime: Any,
    actor: UUID,
    objective: UUID,
    *,
    operation: str,
    expected_source: int = 0,
    expected_definition: int = 0,
    recurrence_state: UUID | None = None,
    fingerprint: str = "a" * 64,
) -> Any:
    async with runtime.session_factory() as session, session.begin():
        return (
            (
                await session.execute(
                    text(
                        "SELECT * FROM dante.accept_self_objective_series_edit("
                        ":actor,:objective,:operation,:fingerprint,:expected_definition,"
                        ":expected_source,:recurrence,:zone,:label,:kind,:comparator,"
                        ":target,:minimum,:maximum,:unit,:ordering,:evaluation)"
                    ),
                    {
                        "actor": actor,
                        "objective": objective,
                        "operation": operation,
                        "fingerprint": fingerprint,
                        "expected_definition": expected_definition,
                        "expected_source": expected_source,
                        "recurrence": recurrence_state,
                        "zone": ZONE,
                        "label": "Corsa sette km",
                        "kind": "quantity",
                        "comparator": "gte",
                        "target": 7,
                        "minimum": None,
                        "maximum": None,
                        "unit": "km",
                        "ordering": 0,
                        "evaluation": uuid7(),
                    },
                )
            )
            .mappings()
            .one()
        )


async def _read_checkpoint_refs(
    runtime: Any,
    actor: NativeRef,
    source: UUID,
    *,
    owner: Literal["routine", "event"],
    operation: str,
    start: date,
    end: date,
) -> tuple[UUID, ...]:
    """Read the exact authoritatively materialized checkpoint via its B06 replay."""
    checkpoint = await OccurrenceApplication(runtime.session_factory).checkpoint(
        owner=owner,
        self_person_ref=actor,
        source_ref=source,
        operation_id=_window_source_operation_id(
            root_operation_id=operation,
            owner=owner,
            source_ref=source,
            start_date=start,
            end_date_exclusive=end,
            effective_zone_id=ZONE,
        ),
        start_date=start,
        end_date_exclusive=end,
        effective_zone_id=ZONE,
    )
    assert checkpoint.replayed
    return tuple(occurrence.occurrence_ref for occurrence in checkpoint.occurrences)


async def _objective_for_occurrence(
    runtime: Any,
    actor: UUID,
    occurrence: UUID,
    *,
    kind: str = "activity",
) -> UUID:
    """Use owner-scoped capabilities, never SELECT protected tables as runtime."""
    async with runtime.session_factory() as session, session.begin():
        subject = occurrence
        if kind == "activity":
            activity = await session.execute(
                text(
                    "SELECT activity_ref "
                    "FROM dante.list_self_routine_occurrence_activities("
                    ":actor,:occurrences) WHERE occurrence_ref=:occurrence"
                ),
                {"actor": actor, "occurrences": [occurrence], "occurrence": occurrence},
            )
            subject = activity.scalar_one()
        result = await session.execute(
            text(
                "SELECT objective_ref FROM dante.list_self_temporal_objectives("
                ":actor,:kind,:subject)"
            ),
            {"actor": actor, "kind": kind, "subject": subject},
        )
        return UUID(str(result.scalar_one()))


@pytest.mark.asyncio
async def test_generated_routine_objective_scope_selected_past_and_later_future(
    migrated_database: Any,
) -> None:
    alice = _seed_self(migrated_database)
    bob = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    now = datetime.now(ZoneInfo(ZONE)).date()
    authoring = RecurringAuthoringApplication(runtime.session_factory)
    policy = RoutineOccurrencePolicyApplication(runtime.session_factory)
    materializer = RoutineOccurrenceMaterializationApplication(runtime.session_factory)
    try:
        created = await authoring.create_routine(
            self_person_ref=alice,
            operation_id="m2scope:routine",
            title="Corsa",
            life_area_intent=None,
            recurrence=replace(
                _daily(now - timedelta(days=3)),
                clock_basis_code="named_zone",
                zone_id=ZONE,
                nonexistent_local_time_policy="skip_civil_candidate",
                ambiguous_local_time_policy="earlier",
            ),
        )
        await policy.set(
            self_person_ref=alice,
            routine_ref=created.source_ref,
            duration_minutes=60,
            reminder_lead_minutes=None,
            activity_template={
                "version": 1,
                "objectives": [
                    {
                        "label": "Corsa dieci km",
                        "result_kind": "quantity",
                        "comparator_code": "gte",
                        # A JSON numeric template decodes as float and
                        # must still resolve the PostgreSQL numeric signature.
                        "target_value": 10.0,
                        "unit_code": "km",
                        "presentation_order": 0,
                    }
                ],
            },
        )
        # Materialize three past and three future Occurrences.
        await materializer.checkpoint_window(
            self_person_ref=alice,
            operation_id="m2scope:past",
            start_date=now - timedelta(days=3),
            end_date_exclusive=now,
            effective_zone_id=ZONE,
        )
        await materializer.checkpoint_window(
            self_person_ref=alice,
            operation_id="m2scope:future",
            start_date=now + timedelta(days=2),
            end_date_exclusive=now + timedelta(days=5),
            effective_zone_id=ZONE,
        )
        earlier = await _read_checkpoint_refs(
            runtime,
            alice,
            created.source_ref,
            owner="routine",
            operation="m2scope:past",
            start=now - timedelta(days=3),
            end=now,
        )
        following = await _read_checkpoint_refs(
            runtime,
            alice,
            created.source_ref,
            owner="routine",
            operation="m2scope:future",
            start=now + timedelta(days=2),
            end=now + timedelta(days=5),
        )
        assert len(earlier) == len(following) == 3
        ids = [*earlier, *following]
        objectives = [
            await _objective_for_occurrence(runtime, alice, occurrence) for occurrence in ids
        ]
        state = await _series_state(runtime, alice, objectives[0])
        assert state is not None
        assert state.source_native_ref == created.source_ref
        assert state.template_slot == 0
        assert state.source_revision == 0
        assert await _series_state(runtime, bob, objectives[0]) is None

        accepted = await _apply(
            runtime,
            alice,
            objectives[0],
            operation="m2scope:past-following",
            recurrence_state=state.recurrence_state_ref,
        )
        assert accepted.replayed is False
        assert accepted.source_revision == 1
        assert accepted.objective_ref == objectives[0]
        assert (await _definition(runtime, alice, objectives[0])).label == "Corsa sette km"
        for objective in objectives[1:3]:
            assert (await _definition(runtime, alice, objective)).label == "Corsa dieci km"
        for objective in objectives[3:]:
            assert (await _definition(runtime, alice, objective)).label == "Corsa sette km"

        # A future Occurrence generated after acceptance inherits the policy.
        await materializer.checkpoint_window(
            self_person_ref=alice,
            operation_id="m2scope:later",
            start_date=now + timedelta(days=5),
            end_date_exclusive=now + timedelta(days=6),
            effective_zone_id=ZONE,
        )
        (later_ref,) = await _read_checkpoint_refs(
            runtime,
            alice,
            created.source_ref,
            owner="routine",
            operation="m2scope:later",
            start=now + timedelta(days=5),
            end=now + timedelta(days=6),
        )
        later_objective = await _objective_for_occurrence(runtime, alice, later_ref)
        assert (await _definition(runtime, alice, later_objective)).label == "Corsa sette km"

        replay = await _apply(
            runtime,
            alice,
            objectives[0],
            operation="m2scope:past-following",
            recurrence_state=state.recurrence_state_ref,
        )
        assert replay.replayed is True
        assert replay.source_revision == 1
        with pytest.raises(DBAPIError):
            await _apply(
                runtime,
                alice,
                objectives[0],
                operation="m2scope:stale",
                recurrence_state=state.recurrence_state_ref,
                expected_source=0,
            )
        with pytest.raises(DBAPIError):
            await _apply(
                runtime,
                bob,
                objectives[0],
                operation="m2scope:cross-owner",
                recurrence_state=state.recurrence_state_ref,
            )

        # A future Objective individually corrected after source inheritance
        # blocks the next series change rather than being silently overwritten.
        future_objective = objectives[4]
        async with runtime.session_factory() as session, session.begin():
            await session.execute(
                text(
                    "SELECT * FROM dante.revise_self_temporal_objective_definition("
                    ":actor,:operation,:fingerprint,:objective,0,:label,'quantity',"
                    "'gte',9,NULL,NULL,'km',0,:evaluation)"
                ),
                {
                    "actor": alice,
                    "operation": "m2scope:local",
                    "fingerprint": "b" * 64,
                    "objective": future_objective,
                    "label": "Correzione personale",
                    "evaluation": uuid7(),
                },
            )
        with pytest.raises(DBAPIError):
            await _apply(
                runtime,
                alice,
                objectives[0],
                operation="m2scope:blocked",
                recurrence_state=state.recurrence_state_ref,
                expected_source=1,
                expected_definition=1,
            )
        assert (await _definition(runtime, alice, objectives[4])).label == ("Correzione personale")
        assert (await _definition(runtime, alice, objectives[1])).label == ("Corsa dieci km")
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_retiring_generated_objective_changes_only_selected_instance_and_not_later_years(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    first = datetime.now(ZoneInfo(ZONE)).date() + timedelta(days=3)
    later = first + timedelta(days=5 * 365)
    materializer = RoutineOccurrenceMaterializationApplication(runtime.session_factory)
    try:
        created = await RecurringAuthoringApplication(runtime.session_factory).create_routine(
            self_person_ref=actor,
            operation_id="objective:local-retirement:source",
            title="Corsa",
            life_area_intent=None,
            recurrence=replace(
                _daily(first),
                # Five-year propagation uses a dated series, not an unrenewed Mai budget.
                range_kind="until_boundary",
                effective_until=later + timedelta(days=1),
                clock_basis_code="named_zone",
                zone_id=ZONE,
                nonexistent_local_time_policy="skip_civil_candidate",
                ambiguous_local_time_policy="earlier",
            ),
        )
        await RoutineOccurrencePolicyApplication(runtime.session_factory).set(
            self_person_ref=actor,
            routine_ref=created.source_ref,
            duration_minutes=60,
            reminder_lead_minutes=None,
            activity_template={
                "version": 1,
                "objectives": [
                    {"label": "Corsa dieci km", "result_kind": "boolean", "presentation_order": 0}
                ],
            },
        )
        for name, day in (
            ("selected", first),
            ("next", first + timedelta(days=1)),
            ("five-years", later),
        ):
            await materializer.checkpoint_window(
                self_person_ref=actor,
                operation_id=f"objective:local-retirement:{name}",
                start_date=day,
                end_date_exclusive=day + timedelta(days=1),
                effective_zone_id=ZONE,
            )
        (selected,) = await _read_checkpoint_refs(
            runtime,
            actor,
            created.source_ref,
            owner="routine",
            operation="objective:local-retirement:selected",
            start=first,
            end=first + timedelta(days=1),
        )
        objective = await _objective_for_occurrence(runtime, actor, selected)
        async with runtime.session_factory() as session, session.begin():
            result = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.retire_self_temporal_objective("
                            ":actor,:objective,:operation,:fingerprint,0)"
                        ),
                        {
                            "actor": actor,
                            "objective": objective,
                            "operation": "objective:local-retirement:remove",
                            "fingerprint": "a" * 64,
                        },
                    )
                )
                .mappings()
                .one()
            )
            assert result.replayed is False
        async with runtime.session_factory() as session, session.begin():
            replay = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM dante.retire_self_temporal_objective("
                            ":actor,:objective,:operation,:fingerprint,0)"
                        ),
                        {
                            "actor": actor,
                            "objective": objective,
                            "operation": "objective:local-retirement:remove",
                            "fingerprint": "a" * 64,
                        },
                    )
                )
                .mappings()
                .one()
            )
            assert replay.replayed is True
            assert (
                await session.scalar(
                    text("SELECT dante.get_self_occurrence_edit_protection(:actor,:occurrence)"),
                    {"actor": actor, "occurrence": selected},
                )
                == "local_change"
            )
            activity = await session.scalar(
                text(
                    "SELECT activity_ref FROM dante.list_self_routine_occurrence_activities("
                    ":actor,:occurrences) WHERE occurrence_ref=:occurrence"
                ),
                {"actor": actor, "occurrences": [selected], "occurrence": selected},
            )
            remaining = (
                await session.scalars(
                    text(
                        "SELECT objective_ref FROM dante.list_self_temporal_objectives("
                        ":actor,'activity',:activity)"
                    ),
                    {"actor": actor, "activity": activity},
                )
            ).all()
            assert remaining == []
        for name, day in (("next", first + timedelta(days=1)), ("five-years", later)):
            (occurrence,) = await _read_checkpoint_refs(
                runtime,
                actor,
                created.source_ref,
                owner="routine",
                operation=f"objective:local-retirement:{name}",
                start=day,
                end=day + timedelta(days=1),
            )
            assert await _objective_for_occurrence(runtime, actor, occurrence) != objective
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_series_objective_removal_preserves_local_exception_and_later_years(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    first = datetime.now(ZoneInfo(ZONE)).date() + timedelta(days=4)
    selected_day = first + timedelta(days=1)
    protected_day = first + timedelta(days=2)
    future_day = first + timedelta(days=5 * 365)
    materializer = RoutineOccurrenceMaterializationApplication(runtime.session_factory)
    series = RecurringSeriesEditApplication(runtime.session_factory)
    try:
        created = await RecurringAuthoringApplication(runtime.session_factory).create_routine(
            self_person_ref=actor,
            operation_id="objective:source-retirement:create",
            title="Corsa",
            life_area_intent=None,
            recurrence=replace(
                _daily(first),
                # Five-year propagation uses a dated series, not an unrenewed Mai budget.
                range_kind="until_boundary",
                effective_until=future_day + timedelta(days=1),
                clock_basis_code="named_zone",
                zone_id=ZONE,
                nonexistent_local_time_policy="skip_civil_candidate",
                ambiguous_local_time_policy="earlier",
            ),
        )
        await RoutineOccurrencePolicyApplication(runtime.session_factory).set(
            self_person_ref=actor,
            routine_ref=created.source_ref,
            duration_minutes=60,
            reminder_lead_minutes=None,
            activity_template={
                "version": 1,
                "root_window": {"start_offset_minutes": 0, "duration_minutes": 60},
                "description": None,
                "location": None,
                "item_color_code": None,
                "session_capture_mode": "disabled",
                "minimum_session_duration_microseconds": None,
                "child_guard_mode": "none",
                "reality_mode": "manual",
                "placement_protected": False,
                "objectives": [
                    {"label": "Dieci km", "result_kind": "boolean", "presentation_order": 0}
                ],
                "activity_intervals": [],
                "planned_slices": [],
                "children": [],
            },
        )
        await materializer.checkpoint_window(
            self_person_ref=actor,
            operation_id="objective:source-retirement:before",
            start_date=first,
            end_date_exclusive=first + timedelta(days=4),
            effective_zone_id=ZONE,
        )
        occurrences = await _read_checkpoint_refs(
            runtime,
            actor,
            created.source_ref,
            owner="routine",
            operation="objective:source-retirement:before",
            start=first,
            end=first + timedelta(days=4),
        )
        selected, protected = occurrences[1:3]
        protected_objective = await _objective_for_occurrence(runtime, actor, protected)
        async with runtime.session_factory() as session, session.begin():
            await session.execute(
                text(
                    "SELECT * FROM dante.revise_self_temporal_objective_definition("
                    ":actor,:operation,:fingerprint,:objective,0,'Venti km','boolean',"
                    "NULL,NULL,NULL,NULL,NULL,0,:evaluation)"
                ),
                {
                    "actor": actor,
                    "operation": "objective:source-retirement:local-edit",
                    "fingerprint": "a" * 64,
                    "objective": protected_objective,
                    "evaluation": uuid7(),
                },
            )
        loaded = await series.source(
            self_person_ref=actor,
            selected_occurrence_ref=selected,
        )
        template_snapshot = loaded.structure_snapshot["activity_template"]
        assert isinstance(template_snapshot, dict)
        template = dict(template_snapshot)
        structure = {
            **loaded.structure_snapshot,
            "activity_template": {**template, "objectives": []},
        }
        recurrence = replace(loaded.recurrence, effective_from=selected_day)
        preview = await series.preview(
            self_person_ref=actor,
            selected_occurrence_ref=selected,
            requested_scope="this_and_following",
            expected_revision=loaded.edit_revision,
            expected_state_ref=loaded.recurrence_state_ref,
            effective_zone_id=ZONE,
            proposed_recurrence=recurrence,
            proposed_structure=structure,
            profile_patch=None,
        )
        assert protected in preview.scope.protected_future_occurrence_refs
        await series.accept(
            self_person_ref=actor,
            selected_occurrence_ref=selected,
            requested_scope="this_and_following",
            expected_revision=loaded.edit_revision,
            expected_state_ref=loaded.recurrence_state_ref,
            effective_zone_id=ZONE,
            proposed_recurrence=recurrence,
            proposed_structure=structure,
            profile_patch=None,
            expected_fingerprint=preview.fingerprint,
            operation_id="objective:source-retirement:accept",
        )
        await materializer.checkpoint_window(
            self_person_ref=actor,
            operation_id="objective:source-retirement:after",
            start_date=selected_day,
            end_date_exclusive=protected_day + timedelta(days=2),
            effective_zone_id=ZONE,
        )
        assert await _objective_for_occurrence(runtime, actor, occurrences[0])
        assert await _objective_for_occurrence(runtime, actor, protected) == protected_objective
        current_refs = await _read_checkpoint_refs(
            runtime,
            actor,
            created.source_ref,
            owner="routine",
            operation="objective:source-retirement:after",
            start=selected_day,
            end=protected_day + timedelta(days=2),
        )
        # B06 returns the newly governed instances; the locally edited
        # exception keeps its old Occurrence and Activity outside that batch.
        assert len(current_refs) == 2
        assert protected not in current_refs
        async with runtime.session_factory() as session, session.begin():
            protected_activity = await session.scalar(
                text(
                    "SELECT activity_ref FROM dante.list_self_routine_occurrence_activities("
                    ":actor,:occurrences) WHERE occurrence_ref=:occurrence"
                ),
                {"actor": actor, "occurrences": [protected], "occurrence": protected},
            )
        assert protected_activity is not None
        visible = await TemporalTimelineApplication(runtime.session_factory).read_window(
            query=TimelineWindowQuery(
                start_date=selected_day,
                end_date_exclusive=protected_day + timedelta(days=2),
            ),
            context=_context(actor),
        )
        assert any(
            isinstance(item, TimelineNamedZoneLocalActivityItem)
            and item.activity_ref == protected_activity
            for item in visible.items
        )
        await materializer.checkpoint_window(
            self_person_ref=actor,
            operation_id="objective:source-retirement:five-years",
            start_date=future_day,
            end_date_exclusive=future_day + timedelta(days=1),
            effective_zone_id=ZONE,
        )
        (future_ref,) = await _read_checkpoint_refs(
            runtime,
            actor,
            created.source_ref,
            owner="routine",
            operation="objective:source-retirement:five-years",
            start=future_day,
            end=future_day + timedelta(days=1),
        )
        for current in (*current_refs, future_ref):
            async with runtime.session_factory() as session, session.begin():
                activity = await session.scalar(
                    text(
                        "SELECT activity_ref FROM dante.list_self_routine_occurrence_activities("
                        ":actor,:occurrences) WHERE occurrence_ref=:occurrence"
                    ),
                    {"actor": actor, "occurrences": [current], "occurrence": current},
                )
                assert activity is not None
                assert not (
                    await session.scalars(
                        text(
                            "SELECT objective_ref FROM dante.list_self_temporal_objectives("
                            ":actor,'activity',:activity)"
                        ),
                        {"actor": actor, "activity": activity},
                    )
                ).all()
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_generated_event_objectives_share_future_scope_without_copying_results(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    authoring = RecurringAuthoringApplication(runtime.session_factory)
    policy = EventOccurrencePolicyApplication(runtime.session_factory)
    materializer = RoutineOccurrenceMaterializationApplication(runtime.session_factory)
    # A fixed 2026-10-13 10:00 occurrence became historical once the
    # wall clock passed it. Always select a genuinely future instance:
    # "Questa e le prossime" must never rewrite an accepted past instance.
    past_day = date(2026, 10, 6)
    future_day = datetime.now(ZoneInfo(ZONE)).date() + timedelta(days=7)
    try:
        source = await authoring.create_event(
            self_person_ref=actor,
            operation_id="m2scope:event",
            title="Riunione",
            life_area_intent=None,
            recurrence=_daily_named_zone(),
        )
        await policy.set(
            self_person_ref=actor,
            event_ref=source.source_ref,
            placement_kind="timed",
            duration_minutes=60,
            duration_days=None,
            reminder_lead_minutes=None,
            objectives=(
                {
                    "label": "Arrivare puntuale",
                    "result_kind": "boolean",
                    "presentation_order": 0,
                },
            ),
        )
        for token, day in (("past", past_day), ("future", future_day)):
            await materializer.checkpoint_window(
                self_person_ref=actor,
                operation_id=f"m2scope:event:{token}",
                start_date=day,
                end_date_exclusive=day + timedelta(days=1),
                effective_zone_id=ZONE,
            )
        (past_occurrence,) = await _read_checkpoint_refs(
            runtime,
            actor,
            source.source_ref,
            owner="event",
            operation="m2scope:event:past",
            start=past_day,
            end=past_day + timedelta(days=1),
        )
        (future_occurrence,) = await _read_checkpoint_refs(
            runtime,
            actor,
            source.source_ref,
            owner="event",
            operation="m2scope:event:future",
            start=future_day,
            end=future_day + timedelta(days=1),
        )
        past = await _objective_for_occurrence(
            runtime,
            actor,
            past_occurrence,
            kind="occurrence",
        )
        future = await _objective_for_occurrence(
            runtime,
            actor,
            future_occurrence,
            kind="occurrence",
        )
        state = await _series_state(runtime, actor, past)
        assert state is not None
        assert state.source_native_ref == source.source_ref
        assert state.template_slot == 0
        # Exercise the real shared Event/Occurrence Objective API, not
        # merely its backing SQL function.
        request = Request(
            {
                "type": "http",
                "app": SimpleNamespace(state=SimpleNamespace(database_runtime=runtime)),
            }
        )
        ctx = _context(actor)
        api_state = await get_objective_series_state(past, ctx, request, Response())
        assert api_state is not None
        assert api_state.template_slot == 0
        assert api_state.source_revision == 0
        row = await revise_objective_definition(
            past,
            ObjectiveDefinitionReviseCommand(
                operation_id="m2scope:event:series",
                expected_revision=0,
                scope_code="this_and_following",
                expected_source_revision=api_state.source_revision,
                expected_recurrence_state_ref=api_state.recurrence_state_ref,
                label="Partenza puntuale",
                result_kind="boolean",
                presentation_order=0,
            ),
            ctx,
            request,
            Response(),
        )
        assert row.source_revision == 1
        assert (await _definition(runtime, actor, past)).label == "Partenza puntuale"
        assert (await _definition(runtime, actor, future)).label == "Partenza puntuale"
        assert (await _definition(runtime, actor, future)).evaluation_state_ref is None
    finally:
        await runtime.dispose()
