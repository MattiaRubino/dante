"""M1 whole scoped metadata edit: server CAS, ownership, history and future policy."""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID
from zoneinfo import ZoneInfo

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi import Request, Response
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from tests.integration.temporal.test_primary_life_area_assignment import _seed_self
from tests.integration.temporal.test_schedule_place import _context

from dante.modules.temporal.application import (
    TemporalTimelineApplication,
    TimelineExpectedOccurrenceItem,
    TimelineScheduledOccurrenceItem,
)
from dante.modules.temporal.contracts import TimelineWindowQuery
from dante.modules.temporal.event import TemporalEventApplication
from dante.modules.temporal.life_area import LifeAreaApplication
from dante.modules.temporal.occurrence import OccurrenceApplication
from dante.modules.temporal.occurrence_api import (
    EventOccurrenceLocalEditCommand,
    ScopedProfileEditCommand,
    accept_event_occurrence_local_edit,
    accept_occurrence_profile_edit,
    get_occurrence_profile_edit_preview,
    get_occurrence_profile_edit_state,
    get_recurring_event_occurrence_detail,
)
from dante.modules.temporal.recurrence import CalendarRecurrence, RecurrenceApplication
from dante.modules.temporal.routine import RoutineApplication
from dante.modules.temporal.schedule import DateSpanPlacement, TemporalScheduleApplication
from dante.platform.database.references import NativeRef
from dante.platform.database.runtime import create_database_runtime
from dante.platform.http.problem import ProblemError

pytestmark = pytest.mark.postgres
ZONE = "Europe/Rome"


def _daily(start: date) -> CalendarRecurrence:
    return CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="open",
        expected_occurrence_count=None,
        effective_from=start,
        effective_until=None,
        pattern_code="daily",
        interval_count=1,
        clock_basis_code="floating_local",
        zone_id=None,
        pattern_anchor_date=None,
        wall_times=(time(9),),
        weekdays=(),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy=None,
        ambiguous_local_time_policy=None,
    )


async def _edit(
    runtime: Any,
    actor: UUID,
    selected: UUID,
    state: UUID | None,
    scope: str,
    patch: dict[str, object],
    operation: str,
    expected: int = 0,
) -> Any:
    async with runtime.session_factory() as session, session.begin():
        return (
            (
                await session.execute(
                    text(
                        "SELECT * FROM dante.accept_self_occurrence_profile_edit("
                        ":actor,:selected,:operation,:expected,:state,:scope,:zone,"
                        "CAST(:patch AS jsonb))"
                    ),
                    {
                        "actor": actor,
                        "selected": selected,
                        "operation": operation,
                        "expected": expected,
                        "state": state,
                        "scope": scope,
                        "zone": ZONE,
                        "patch": json.dumps(patch),
                    },
                )
            )
            .mappings()
            .one()
        )


async def _patch(runtime: Any, actor: UUID, selected: UUID) -> dict[str, object]:
    async with runtime.session_factory() as session, session.begin():
        result = await session.scalar(
            text("SELECT dante.get_self_occurrence_profile_patch(:actor,:selected)"),
            {"actor": actor, "selected": selected},
        )
        return dict(result)


def _measure_following_edit(
    database: Any, actor: UUID, selected: UUID, state: UUID
) -> tuple[Any, Any, int]:
    # Only the disposable connection enables counters. Run the operations
    # as runtime and roll them back so both revisions see identical rows.
    with psycopg.connect(
        **database.connection_kwargs("postgres", database.cluster.admin_password)
    ) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
        conn.execute("SET LOCAL track_functions = 'all'")
        conn.execute("SET LOCAL ROLE dante_runtime")
        preview = conn.execute(
            "SELECT * FROM dante.get_self_occurrence_profile_edit_preview("
            "%s,%s,'this_and_following',%s)",
            (actor, selected, ZONE),
        ).fetchone()
        accepted = conn.execute(
            "SELECT revision,target_occurrence_refs,replayed "
            "FROM dante.accept_self_occurrence_profile_edit("
            "%s,%s,'instant:probe',1,%s,'this_and_following',%s,%s::jsonb)",
            (actor, selected, state, ZONE, json.dumps({"title": "Revisione"})),
        ).fetchone()
        counts = conn.execute(
            "SELECT calls FROM pg_stat_xact_user_functions "
            "WHERE schemaname='dante' AND funcname='occurrence_edit_coordinate_instant'"
        ).fetchone()
        conn.rollback()
    assert preview is not None
    assert accepted is not None
    assert counts is not None
    assert accepted[0] == 2
    assert selected in accepted[1]
    assert accepted[2] is False
    return preview, accepted, counts[0]


@pytest.mark.asyncio
async def test_profile_instant_upgrade_preserves_owned_series_across_clock_change(
    provisioned_database: Any, alembic_config: Config
) -> None:
    await asyncio.to_thread(command.upgrade, alembic_config, "20261216_197")
    actor = _seed_self(provisioned_database)
    stranger = _seed_self(provisioned_database)
    runtime = create_database_runtime(provisioned_database.runtime_settings())
    factory = runtime.session_factory
    try:
        start = date(2030, 10, 25)
        area = (
            await LifeAreaApplication(factory).create(
                self_person_ref=actor, operation_id="instant:area", name="Studio"
            )
        ).area
        event = (
            await TemporalEventApplication(factory).create_event(
                self_person_ref=actor,
                operation_id="instant:event",
                title="Corso",
                life_area_ref=area.life_area_ref,
            )
        ).event
        recurrence = replace(
            _daily(start),
            wall_times=(time(2, 30),),
            clock_basis_code="named_zone",
            zone_id=ZONE,
            nonexistent_local_time_policy="skip_civil_candidate",
            ambiguous_local_time_policy="later",
        )
        result = await RecurrenceApplication(factory).replace(
            owner="event",
            self_person_ref=actor,
            owner_ref=event.event_ref,
            operation_id="instant:daily",
            expected_material_state_ref=None,
            recurrence=recurrence,
        )
        checkpoint = await OccurrenceApplication(factory).checkpoint(
            owner="event",
            self_person_ref=actor,
            source_ref=event.event_ref,
            operation_id="instant:window",
            start_date=start,
            end_date_exclusive=start + timedelta(days=5),
            effective_zone_id=ZONE,
        )
        refs = [row.occurrence_ref for row in checkpoint.occurrences]
        assert len(refs) == 5
        state = result.recurrence.material_state_ref
        patch: dict[str, object] = {"title": "Lezione"}
        await _edit(runtime, actor, refs[1], state, "this_and_following", patch, "instant:edit")
        before = [await _patch(runtime, actor, ref) for ref in refs]
        assert before[0] == {}
        assert before[1] == patch
        await asyncio.to_thread(command.upgrade, alembic_config, "20261216_198")
        assert [await _patch(runtime, actor, ref) for ref in refs] == before
        original = _measure_following_edit(provisioned_database, actor, refs[0], state)
        assert original[2] == 2 * len(refs)
        await asyncio.to_thread(command.upgrade, alembic_config, "20261216_199")
        upgraded = _measure_following_edit(provisioned_database, actor, refs[0], state)
        assert upgraded[:2] == original[:2]
        assert upgraded[2] == 2  # One validated anchor for preview and one for accept.
        with pytest.raises(DBAPIError, match="Invalid effective timezone"):
            async with factory() as session, session.begin():
                await session.execute(
                    text(
                        "SELECT * FROM dante.get_self_occurrence_profile_edit_preview("
                        ":actor,:selected,'from_next','Invalid/Nowhere')"
                    ),
                    {"actor": actor, "selected": refs[0]},
                )
        assert [await _patch(runtime, actor, ref) for ref in refs] == before
        with pytest.raises(DBAPIError):
            await _patch(runtime, stranger, refs[2])
        replay = await _edit(
            runtime, actor, refs[1], state, "this_and_following", patch, "instant:edit"
        )
        assert replay["replayed"]
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_selected_past_and_only_later_future_become_effective(
    migrated_database: Any,
) -> None:
    alice = _seed_self(migrated_database)
    bob = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    today = datetime.now(ZoneInfo(ZONE)).date()
    areas = LifeAreaApplication(runtime.session_factory)
    routines = RoutineApplication(runtime.session_factory)
    occurrences = OccurrenceApplication(runtime.session_factory)
    recurrences = RecurrenceApplication(runtime.session_factory)
    try:
        area = (
            await areas.create(self_person_ref=alice, operation_id="m1c:area", name="Sport")
        ).area
        source = await routines.create(
            self_person_ref=alice,
            operation_id="m1c:routine",
            title="Corsa",
            life_area_ref=area.life_area_ref,
            starts_on=today - timedelta(days=3),
            wall_time=time(9),
        )
        state = await recurrences.get(
            owner="routine", self_person_ref=alice, owner_ref=source.routine_ref
        )
        assert state is not None
        previous = await occurrences.checkpoint(
            owner="routine",
            self_person_ref=alice,
            source_ref=source.routine_ref,
            operation_id="m1c:past",
            start_date=today - timedelta(days=3),
            end_date_exclusive=today,
            effective_zone_id=ZONE,
        )
        following = await occurrences.checkpoint(
            owner="routine",
            self_person_ref=alice,
            source_ref=source.routine_ref,
            operation_id="m1c:future",
            start_date=today + timedelta(days=2),
            end_date_exclusive=today + timedelta(days=5),
            effective_zone_id=ZONE,
        )
        assert len(previous.occurrences) == len(following.occurrences) == 3
        selected = previous.occurrences[0].occurrence_ref
        result = await _edit(
            runtime,
            alice,
            selected,
            state.material_state_ref,
            "this_and_following",
            {"title": "Corsa 15 km"},
            "m1c:past-following",
        )
        expected = {selected, *(o.occurrence_ref for o in following.occurrences)}
        assert set(result["target_occurrence_refs"]) == expected
        assert result["revision"] == 1
        assert result["replayed"] is False
        assert await _patch(runtime, alice, selected) == {"title": "Corsa 15 km"}
        for item in previous.occurrences[1:]:
            assert await _patch(runtime, alice, item.occurrence_ref) == {}
        for item in following.occurrences:
            assert await _patch(runtime, alice, item.occurrence_ref) == {
                "title": "Corsa 15 km",
            }

        later = await occurrences.checkpoint(
            owner="routine",
            self_person_ref=alice,
            source_ref=source.routine_ref,
            operation_id="m1c:later",
            start_date=today + timedelta(days=5),
            end_date_exclusive=today + timedelta(days=6),
            effective_zone_id=ZONE,
        )
        assert len(later.occurrences) == 1
        assert await _patch(runtime, alice, later.occurrences[0].occurrence_ref) == {
            "title": "Corsa 15 km",
        }
        replay = await _edit(
            runtime,
            alice,
            selected,
            state.material_state_ref,
            "this_and_following",
            {"title": "Corsa 15 km"},
            "m1c:past-following",
        )
        assert replay["replayed"] is True
        assert set(replay["target_occurrence_refs"]) == expected
        with pytest.raises(DBAPIError):
            await _edit(
                runtime,
                alice,
                selected,
                state.material_state_ref,
                "only_this",
                {"title": "Corsa 15 km"},
                "m1c:past-following",
            )
        with pytest.raises(DBAPIError):
            await _edit(
                runtime,
                alice,
                selected,
                state.material_state_ref,
                "only_this",
                {"description": "Nuova descrizione"},
                "m1c:stale",
                expected=0,
            )
        with pytest.raises(DBAPIError):
            await _edit(
                runtime,
                bob,
                selected,
                state.material_state_ref,
                "only_this",
                {"title": "Invasione"},
                "m1c:owner",
            )
        with pytest.raises(DBAPIError):
            await _patch(runtime, bob, selected)
        async with runtime.session_factory() as session, session.begin():
            privileges = (
                await session.execute(
                    text(
                        "SELECT has_function_privilege('dante_runtime',"
                        "'dante.accept_self_occurrence_profile_edit("
                        "uuid,uuid,text,bigint,uuid,text,text,jsonb)','EXECUTE') AS call_allowed,"
                        "has_table_privilege('dante_runtime','dante.occurrence_profile_edit',"
                        "'INSERT') AS direct_insert"
                    )
                )
            ).one()
            assert privileges.call_allowed is True
            assert privileges.direct_insert is False
    finally:
        await runtime.dispose()


# Regression 2026-11-09: Event "Solo questa istanza" previously accepted
# a Life Area change but the Timeline inherited the series source color.
# Also protect explicit null (remove), existing reassignment, new-area
# creation and rollback after stale CAS; no other Occurrence may be altered.
@pytest.mark.asyncio
async def test_event_local_life_area_is_consistent_in_canonical_timeline(
    migrated_database: Any,
) -> None:
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    today = datetime.now(ZoneInfo(ZONE)).date()
    areas = LifeAreaApplication(runtime.session_factory)
    events = TemporalEventApplication(runtime.session_factory)
    recurrences = RecurrenceApplication(runtime.session_factory)
    occurrences = OccurrenceApplication(runtime.session_factory)
    context = _context(actor)
    request = cast(
        Request,
        SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(database_runtime=runtime))),
    )
    try:
        inherited = (
            await areas.create(
                self_person_ref=actor, operation_id="event:local:source-area", name="Studio serie"
            )
        ).area
        event = (
            await events.create_event(
                self_person_ref=actor,
                operation_id="event:local:source",
                title="Event ricorrente",
                life_area_ref=inherited.life_area_ref,
            )
        ).event
        await recurrences.replace(
            owner="event",
            self_person_ref=actor,
            owner_ref=event.event_ref,
            operation_id="event:local:recurrence",
            expected_material_state_ref=None,
            recurrence=_daily(today - timedelta(days=2)),
        )
        generated = await occurrences.checkpoint(
            owner="event",
            self_person_ref=actor,
            source_ref=event.event_ref,
            operation_id="event:local:checkpoint",
            start_date=today - timedelta(days=2),
            end_date_exclusive=today + timedelta(days=4),
            effective_zone_id=ZONE,
        )
        selected = generated.occurrences[1].occurrence_ref
        sibling = generated.occurrences[2].occurrence_ref

        async def save_local(
            operation: str,
            *,
            expected_revision: int,
            area_ref: UUID | None,
            new_area: dict[str, str | None] | None = None,
        ) -> None:
            current_state = await get_occurrence_profile_edit_state(
                selected, context, request, Response()
            )
            await accept_event_occurrence_local_edit(
                selected,
                EventOccurrenceLocalEditCommand.model_validate(
                    {
                        "operation_id": operation,
                        "expected_revision": expected_revision,
                        "expected_recurrence_state_ref": current_state.recurrence_state_ref,
                        "structure": {
                            "agenda_parts": [],
                            "life_area_ref": area_ref,
                            "expected_participants": [],
                            **({"new_life_area": new_area} if new_area else {}),
                        },
                    }
                ),
                context,
                request,
                Response(),
            )

        # Creating a brand-new area must use the selected Occurrence only.
        await save_local(
            "event:local:new",
            expected_revision=0,
            area_ref=None,
            new_area={"name": "Solo istanza", "color_code": "#FFD600"},
        )
        selected_view = await get_recurring_event_occurrence_detail(
            selected, context, request, Response()
        )
        sibling_view = await get_recurring_event_occurrence_detail(
            sibling, context, request, Response()
        )
        created_ref = selected_view.life_area_ref
        assert created_ref is not None
        assert sibling_view.life_area_ref == inherited.life_area_ref

        async with runtime.session_factory() as session, session.begin():
            created = (
                (
                    await session.execute(
                        text(
                            "SELECT life_area_ref,color_code FROM dante.list_self_life_areas(:actor) "
                            "WHERE name='Solo istanza'"
                        ),
                        {"actor": actor},
                    )
                )
                .mappings()
                .one()
            )
        assert created["life_area_ref"] == created_ref
        assert created["color_code"] == "#FFD600"

        window = await TemporalTimelineApplication(runtime.session_factory).read_window(
            query=TimelineWindowQuery(
                start_date=today - timedelta(days=2),
                end_date_exclusive=today + timedelta(days=4),
            ),
            context=context,
        )
        projected = [
            item
            for item in window.items
            if isinstance(item, TimelineExpectedOccurrenceItem) and item.occurrence_ref == selected
        ]
        assert len(projected) == 1
        assert projected[0].life_area_override_present is True
        assert projected[0].life_area_override_ref == created_ref

        # A stale profile revision is rejected after attempting area creation:
        # both the new Life Area and the rejected instance edit roll back.
        with pytest.raises(ProblemError) as stale:
            await save_local(
                "event:local:stale",
                expected_revision=0,
                area_ref=None,
                new_area={"name": "Orfana vietata", "color_code": "#4285F4"},
            )
        assert stale.value.status == 409
        async with runtime.session_factory() as session, session.begin():
            rejected = await session.scalar(
                text(
                    "SELECT count(*) FROM dante.list_self_life_areas(:actor) "
                    "WHERE name='Orfana vietata'"
                ),
                {"actor": actor},
            )
        assert rejected == 0

        # Explicit null is not inheritance. The Timeline must not fall back
        # to the source blue/yellow swatch when the instance removes its area.
        await save_local("event:local:remove", expected_revision=1, area_ref=None)
        without_area = await get_recurring_event_occurrence_detail(
            selected, context, request, Response()
        )
        assert without_area.life_area_ref is None
        cleared = await TemporalTimelineApplication(runtime.session_factory).read_window(
            query=TimelineWindowQuery(
                start_date=today - timedelta(days=2),
                end_date_exclusive=today + timedelta(days=4),
            ),
            context=context,
        )
        assert any(
            isinstance(item, TimelineExpectedOccurrenceItem)
            and item.occurrence_ref == selected
            and item.life_area_override_present
            and item.life_area_override_ref is None
            for item in cleared.items
        )
        assert (
            await get_recurring_event_occurrence_detail(sibling, context, request, Response())
        ).life_area_ref == inherited.life_area_ref
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_event_parity_and_protected_future_override(
    migrated_database: Any,
) -> None:
    alice = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    today = datetime.now(ZoneInfo(ZONE)).date()
    areas = LifeAreaApplication(runtime.session_factory)
    events = TemporalEventApplication(runtime.session_factory)
    occurrences = OccurrenceApplication(runtime.session_factory)
    recurrences = RecurrenceApplication(runtime.session_factory)
    try:
        area = (
            await areas.create(self_person_ref=alice, operation_id="m1c:event-area", name="Lavoro")
        ).area
        event = (
            await events.create_event(
                self_person_ref=alice,
                operation_id="m1c:event",
                title="Allineamento",
                life_area_ref=area.life_area_ref,
            )
        ).event
        state = await recurrences.replace(
            owner="event",
            self_person_ref=alice,
            owner_ref=event.event_ref,
            operation_id="m1c:event-recurrence",
            expected_material_state_ref=None,
            recurrence=_daily(today - timedelta(days=2)),
        )
        rows = await occurrences.checkpoint(
            owner="event",
            self_person_ref=alice,
            source_ref=event.event_ref,
            operation_id="m1c:event-window",
            start_date=today - timedelta(days=2),
            end_date_exclusive=today + timedelta(days=4),
            effective_zone_id=ZONE,
        )
        selected = rows.occurrences[0].occurrence_ref
        future = rows.occurrences[-1].occurrence_ref
        req = cast(
            Request,
            SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(database_runtime=runtime))),
        )
        ctx = _context(alice)
        initial = await get_occurrence_profile_edit_state(future, ctx, req, Response())
        assert initial.edit_revision == 0
        assert initial.source_native_ref == event.event_ref
        assert initial.recurrence_state_ref == state.recurrence.material_state_ref
        one = await accept_occurrence_profile_edit(
            future,
            ScopedProfileEditCommand(
                operation_id="m1c:event-one",
                expected_revision=initial.edit_revision,
                expected_recurrence_state_ref=initial.recurrence_state_ref,
                scope_code="only_this",
                profile_patch={"title": "Evento personale"},
            ),
            ctx,
            req,
            Response(),
        )
        assert list(one.target_occurrence_refs) == [future]
        assert await _patch(runtime, alice, future) == {"title": "Evento personale"}
        assert await _patch(runtime, alice, selected) == {}

        schedules = TemporalScheduleApplication(runtime.session_factory)
        tomorrow_ref = NativeRef(future)
        occurrence_date = today + timedelta(days=3)
        await schedules.establish_schedule(
            self_person_ref=alice,
            operation_id="m1c:event:scheduled-readback",
            subject_native_ref=tomorrow_ref,
            placement=DateSpanPlacement(
                start_date=occurrence_date,
                end_date_exclusive=occurrence_date + timedelta(days=1),
            ),
        )
        timeline = TemporalTimelineApplication(runtime.session_factory)
        projection = await timeline.read_window(
            query=TimelineWindowQuery(
                start_date=occurrence_date,
                end_date_exclusive=occurrence_date + timedelta(days=1),
            ),
            context=ctx,
        )
        scheduled = [
            item
            for item in projection.items
            if isinstance(item, TimelineScheduledOccurrenceItem)
            and item.occurrence_ref == tomorrow_ref
        ]
        assert len(scheduled) == 1
        assert scheduled[0].title == "Evento personale"
        preview = await get_occurrence_profile_edit_preview(
            selected, "this_and_following", ctx, req, Response()
        )
        assert preview.edit_revision == 1
        assert [(item.occurrence_ref, item.reason) for item in preview.protected_occurrences] == [
            (future, "local_change")
        ]
        command = ScopedProfileEditCommand(
            operation_id="m1c:event-following-with-exception",
            expected_revision=1,
            expected_recurrence_state_ref=state.recurrence.material_state_ref,
            scope_code="this_and_following",
            profile_patch={"title": "Serie nuova", "description": "Nuova descrizione"},
            expected_preview_fingerprint=preview.fingerprint,
        )
        series = await accept_occurrence_profile_edit(selected, command, ctx, req, Response())
        assert series.revision == 2
        assert future not in series.target_occurrence_refs
        assert series.excluded_occurrence_refs == [future]
        assert selected in series.target_occurrence_refs
        clean_future = rows.occurrences[-2].occurrence_ref
        assert clean_future in series.target_occurrence_refs
        assert await _patch(runtime, alice, clean_future) == {
            "title": "Serie nuova",
            "description": "Nuova descrizione",
        }
        assert await _patch(runtime, alice, selected) == {
            "title": "Serie nuova",
            "description": "Nuova descrizione",
        }
        assert await _patch(runtime, alice, future) == {"title": "Evento personale"}
        replay = await accept_occurrence_profile_edit(selected, command, ctx, req, Response())
        assert replay.replayed is True
        assert replay.target_occurrence_refs == series.target_occurrence_refs
        with pytest.raises(ProblemError) as stale:
            await accept_occurrence_profile_edit(
                selected,
                command.model_copy(update={"operation_id": "m1c:event-stale-preview"}),
                ctx,
                req,
                Response(),
            )
        assert stale.value.status == 409
        two = await _edit(
            runtime,
            alice,
            selected,
            state.recurrence.material_state_ref,
            "only_this",
            {"title": "Evento storico corretto"},
            "m1c:event-correction",
            expected=2,
        )
        assert two["revision"] == 3
        assert list(two["target_occurrence_refs"]) == [selected]
        assert await _patch(runtime, alice, selected) == {
            "title": "Evento storico corretto",
            "description": "Nuova descrizione",
        }
        next_preview = await get_occurrence_profile_edit_preview(
            selected, "from_next", ctx, req, Response()
        )
        assert selected not in next_preview.target_occurrence_refs
        next_result = await accept_occurrence_profile_edit(
            selected,
            ScopedProfileEditCommand(
                operation_id="m1c:event-from-next",
                expected_revision=3,
                expected_recurrence_state_ref=state.recurrence.material_state_ref,
                scope_code="from_next",
                profile_patch={"location": "Sala B"},
                expected_preview_fingerprint=next_preview.fingerprint,
            ),
            ctx,
            req,
            Response(),
        )
        assert selected not in next_result.target_occurrence_refs
        assert clean_future in next_result.target_occurrence_refs
        assert await _patch(runtime, alice, selected) == {
            "title": "Evento storico corretto",
            "description": "Nuova descrizione",
        }
        assert await _patch(runtime, alice, future) == {"title": "Evento personale"}
        assert await _patch(runtime, alice, clean_future) == {
            "title": "Serie nuova",
            "description": "Nuova descrizione",
            "location": "Sala B",
        }
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_selected_local_edit_is_protected_from_inclusive_series_sql(
    migrated_database: Any,
) -> None:
    """The database refuses inclusive updates even if a caller bypasses UI preview."""
    actor = _seed_self(migrated_database)
    runtime = create_database_runtime(migrated_database.runtime_settings())
    day = datetime.now(ZoneInfo(ZONE)).date() + timedelta(days=2)
    try:
        routines = RoutineApplication(runtime.session_factory)
        recurrences = RecurrenceApplication(runtime.session_factory)
        occurrences = OccurrenceApplication(runtime.session_factory)
        source = await routines.create(
            self_person_ref=actor,
            operation_id="protected:source",
            title="Studio",
            life_area_ref=None,
            starts_on=day,
            wall_time=time(9),
        )
        state = await recurrences.get(
            owner="routine",
            self_person_ref=actor,
            owner_ref=source.routine_ref,
        )
        assert state is not None
        checkpoint = await occurrences.checkpoint(
            owner="routine",
            self_person_ref=actor,
            source_ref=source.routine_ref,
            operation_id="protected:checkpoint",
            start_date=day,
            end_date_exclusive=day + timedelta(days=3),
            effective_zone_id=ZONE,
        )
        first, second, third = [item.occurrence_ref for item in checkpoint.occurrences]
        edited = await _edit(
            runtime,
            actor,
            first,
            state.material_state_ref,
            "only_this",
            {"title": "Studio personale"},
            "protected:local",
        )
        assert edited["revision"] == 1
        async with runtime.session_factory() as session, session.begin():
            reason = await session.scalar(
                text("SELECT dante.get_self_occurrence_edit_protection(:actor,:selected)"),
                {"actor": actor, "selected": first},
            )
        assert reason == "local_change"
        with pytest.raises(DBAPIError):
            await _edit(
                runtime,
                actor,
                first,
                state.material_state_ref,
                "this_and_following",
                {"title": "Non deve passare"},
                "protected:rejected",
                expected=1,
            )
        assert await _patch(runtime, actor, first) == {"title": "Studio personale"}
        assert await _patch(runtime, actor, second) == {}
        accepted = await _edit(
            runtime,
            actor,
            first,
            state.material_state_ref,
            "from_next",
            {"title": "Studio futuro"},
            "protected:from-next",
            expected=1,
        )
        assert first not in accepted["target_occurrence_refs"]
        assert {second, third}.issubset(set(accepted["target_occurrence_refs"]))
        assert await _patch(runtime, actor, first) == {"title": "Studio personale"}
        assert await _patch(runtime, actor, second) == {"title": "Studio futuro"}
    finally:
        await runtime.dispose()
