"""Clean future plans can change cadence without erasing local history."""

from copy import deepcopy
from dataclasses import replace
from datetime import UTC, date, datetime, time
from uuid import UUID

import pytest
from pydantic import ValidationError

from dante.modules.temporal.authoring import named_planned_session_template
from dante.modules.temporal.occurrence import CalendarCoordinate, OccurrenceView
from dante.modules.temporal.occurrence_api import (
    RecurringSeriesEditCommand,
    _series_source_recurrence,
    _series_spec,
)
from dante.modules.temporal.occurrence_edit_inventory import OccurrenceEditInventory
from dante.modules.temporal.occurrence_edit_scope import (
    EditScopeInputError,
    RecurrenceEditCandidate,
    RecurrenceEditScopePlan,
    select_recurrence_edit_scope,
)
from dante.modules.temporal.reality_objective_api import ObjectiveCreateCommand
from dante.modules.temporal.recurrence import CalendarRecurrence
from dante.modules.temporal.recurring_authoring_api import (
    CreateRecurringRoutineRequest,
    _require_strict_objective_ranges,
)
from dante.modules.temporal.recurring_series_edit import _validate_structure
from dante.modules.temporal.recurring_series_reconciliation import (
    MaterializedSeriesInstance,
    SeriesReconciliationError,
    SeriesReconciliationWindow,
    preview_calendar_series_reconciliation,
    reconcile_materialized_series,
)
from dante.modules.temporal.recurring_structure_preview import (
    StructuralSeriesPreviewError,
    structural_scope,
)

SOURCE, FIRST, LOCAL, CLEAN = (UUID(int=n) for n in (1, 11, 12, 13))
WINDOW = SeriesReconciliationWindow(date(2026, 10, 19), date(2026, 10, 29))


def test_recurring_template_keeps_names_and_fills_blank_ordinal_labels() -> None:
    template: dict[str, object] = {
        "planned_slices": [{"name": "  "}, {"name": "Lettura"}, {"name": ""}],
        "children": [{"planned_slices": [{"name": ""}]}],
    }
    original = deepcopy(template)
    named = named_planned_session_template(template)
    assert named["planned_slices"] == [
        {"name": "Sessione 1"},
        {"name": "Lettura"},
        {"name": "Sessione 3"},
    ]
    assert named["children"] == [{"planned_slices": [{"name": "Sessione 1"}]}]
    assert template == original


def test_recurring_all_day_create_rejects_timed_structure_before_persistence() -> None:
    template: dict[str, object] = {
        "version": 1,
        "placement_kind": "all_day",
        "duration_days": 2,
        "root_window": None,
        "session_capture_mode": "disabled",
        "child_guard_mode": "none",
        "reality_mode": "manual",
        "placement_protected": False,
        "objectives": [],
        "activity_intervals": [],
        "planned_slices": [{"name": "Riflessione", "time_enabled": False}],
        "children": [],
    }
    request = {
        "operation_id": "all-day:validation",
        "title": "Ritiro",
        "duration_minutes": 2880,
        "activity_template": template,
        "recurrence": {
            "family_code": "calendar_wall_clock",
            "range_kind": "open",
            "effective_from": date(2026, 10, 25),
            "pattern_code": "daily",
            "interval_count": 1,
            "clock_basis_code": "named_zone",
            "zone_id": "Europe/Rome",
            "wall_times": [],
        },
    }
    assert CreateRecurringRoutineRequest.model_validate(request).duration_minutes == 2880
    unnamed = CreateRecurringRoutineRequest.model_validate(
        {
            **request,
            "activity_template": {
                **template,
                "planned_slices": [{"name": "", "time_enabled": False}],
            },
        }
    )
    assert unnamed.activity_template is not None
    assert unnamed.activity_template["planned_slices"] == [
        {"name": "Sessione 1", "time_enabled": False}
    ]
    revised = RecurringSeriesEditCommand.model_validate(
        {
            "operation_id": "all-day:revision",
            "expected_revision": 0,
            "expected_recurrence_state_ref": SOURCE,
            "scope_code": "this_and_following",
            "recurrence": request["recurrence"],
            "structure_snapshot": {
                "activity_template": {
                    **template,
                    "planned_slices": [{"name": "", "time_enabled": False}],
                }
            },
        }
    )
    revised_template = revised.structure_snapshot["activity_template"]
    assert isinstance(revised_template, dict)
    assert revised_template["planned_slices"] == [{"name": "Sessione 1", "time_enabled": False}]
    event_revision = RecurringSeriesEditCommand.model_validate(
        {
            "operation_id": "event:agenda:revision",
            "expected_revision": 0,
            "expected_recurrence_state_ref": SOURCE,
            "scope_code": "this_and_following",
            "recurrence": request["recurrence"],
            "structure_snapshot": {"agenda_parts": ["", "Domande", "  "]},
        }
    )
    assert event_revision.structure_snapshot["agenda_parts"] == [
        "Scaletta 1",
        "Domande",
        "Scaletta 3",
    ]

    for change in (
        {"activity_intervals": [{"start_offset_minutes": 0, "duration_minutes": 60}]},
        {"planned_slices": [{"name": "Riflessione", "time_enabled": True}]},
        {
            "children": [
                {"title": "Figlio", "planned_slices": [{"name": "P", "time_enabled": True}]}
            ]
        },
    ):
        with pytest.raises(ValidationError):
            CreateRecurringRoutineRequest.model_validate(
                {**request, "activity_template": {**template, **change}}
            )


def test_series_edit_rejects_a_template_that_would_break_later_materialization() -> None:
    recurrence = CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="open",
        expected_occurrence_count=None,
        effective_from=date(2027, 1, 2),
        effective_until=None,
        pattern_code="daily",
        interval_count=1,
        clock_basis_code="named_zone",
        zone_id="Europe/Rome",
        wall_times=(time(10),),
        pattern_anchor_date=None,
        weekdays=(),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy="skip_civil_candidate",
        ambiguous_local_time_policy="earlier",
    )
    structure: dict[str, object] = {
        "version": 1,
        "duration_minutes": 60,
        "reminder_lead_minutes": None,
        "activity_template": {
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
            "objectives": [],
            "activity_intervals": [],
            "planned_slices": [{"name": "Preparazione", "time_enabled": False}],
            "children": [],
        },
    }
    _validate_structure("routine", recurrence, structure)
    invalid = deepcopy(structure)
    invalid_template = invalid["activity_template"]
    assert isinstance(invalid_template, dict)
    invalid_template["planned_slices"] = [{"name": "", "time_enabled": False}]
    with pytest.raises(SeriesReconciliationError, match="Session name"):
        _validate_structure("routine", recurrence, invalid)
    invalid = deepcopy(structure)
    invalid_template = invalid["activity_template"]
    assert isinstance(invalid_template, dict)
    invalid_template["root_window"] = {"start_offset_minutes": 0, "duration_minutes": 30}
    with pytest.raises(SeriesReconciliationError, match="duration disagrees"):
        _validate_structure("routine", recurrence, invalid)

    equal = deepcopy(structure)
    equal_template = equal["activity_template"]
    assert isinstance(equal_template, dict)
    equal_template["objectives"] = [
        {
            "label": "Battiti",
            "result_kind": "range",
            "comparator_code": "between",
            "target_min": 70,
            "target_max": 70,
            "presentation_order": 0,
        }
    ]
    _validate_structure("routine", recurrence, equal)  # Historical source remains readable.
    with pytest.raises(SeriesReconciliationError, match="Objective range"):
        _validate_structure("routine", recurrence, equal, strict_objective_ranges=True)

    for rule in (
        replace(
            recurrence,
            pattern_code="monthly_ordinal_weekdays",
            ordinal_weekdays=((2, -1), (5, 2)),
        ),
        replace(
            recurrence,
            pattern_code="yearly_month_days",
            year_month_days=((2, 29), (10, 20)),
        ),
    ):
        public = _series_source_recurrence(rule)
        assert _series_spec(public) == rule


def test_objective_authoring_requires_a_nonempty_numeric_interval() -> None:
    request = {
        "operation_id": "objective:range:acceptance",
        "label": "Battiti",
        "result_kind": "range",
        "comparator_code": "between",
        "target_min": 70,
        "target_max": 71,
        "presentation_order": 0,
    }
    assert ObjectiveCreateCommand.model_validate(request).target_max == 71
    for maximum in (70, 69):
        with pytest.raises(ValidationError, match="ordered target_min/target_max"):
            ObjectiveCreateCommand.model_validate({**request, "target_max": maximum})

    for maximum in (70, 69):
        with pytest.raises(ValueError, match="Max greater than Min"):
            _require_strict_objective_ranges(
                [{"result_kind": "range", "target_min": 70, "target_max": maximum}]
            )
    _require_strict_objective_ranges([{"result_kind": "range", "target_min": 70, "target_max": 71}])


def test_recurring_event_participation_policy_is_bounded_and_unambiguous() -> None:
    recurrence = CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="open",
        expected_occurrence_count=None,
        effective_from=date(2027, 1, 2),
        effective_until=None,
        pattern_code="daily",
        interval_count=1,
        clock_basis_code="named_zone",
        zone_id="Europe/Rome",
        wall_times=(time(10),),
        pattern_anchor_date=None,
        weekdays=(),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy="skip_civil_candidate",
        ambiguous_local_time_policy="earlier",
    )
    structure: dict[str, object] = {
        "version": 1,
        "placement_kind": "timed",
        "duration_minutes": 60,
        "duration_days": None,
        "reminder_lead_minutes": None,
        "reality_mode": "manual",
        "objectives": [],
        "agenda_parts": [],
        "life_area_ref": None,
        "expected_participants": [
            {"person_ref": "self", "requirement_code": "required"},
            {"person_ref": str(UUID(int=1)), "requirement_code": "optional"},
        ],
    }
    _validate_structure("event", recurrence, structure)
    for participants in (
        [{"person_ref": "self", "requirement_code": "required"}] * 2,
        [{"person_ref": "not-a-person", "requirement_code": "required"}],
        [{"person_ref": "self", "requirement_code": "unknown"}],
        [{"person_ref": "self", "requirement_code": "required", "extra": True}],
    ):
        with pytest.raises(SeriesReconciliationError, match="participant"):
            _validate_structure(
                "event", recurrence, {**structure, "expected_participants": participants}
            )


def _coordinate(day: int) -> CalendarCoordinate:
    return CalendarCoordinate(
        family_code="calendar_wall_clock",
        generated_date=date(2026, 10, day),
        generated_wall_time=time(10),
        clock_basis_code="named_zone",
        zone_id="Europe/Rome",
        resolved_at=datetime(2026, 10, day, 8, tzinfo=UTC),
    )


def _scope(*, recorded: bool = False) -> RecurrenceEditScopePlan:
    return select_recurrence_edit_scope(
        selected_occurrence_ref=FIRST,
        scope="from_next" if recorded else "this_and_following",
        candidates=tuple(
            RecurrenceEditCandidate(
                occurrence_ref=ref,
                source_native_ref=SOURCE,
                expected_at=datetime(2026, 10, day, 8, tzinfo=UTC),
                origin_code="recurrence_generated",
                has_recorded_facts=recorded and ref == FIRST,
                has_override=ref == LOCAL,
            )
            for ref, day in ((FIRST, 20), (LOCAL, 21), (CLEAN, 22))
        ),
        captured_at=datetime(2026, 10, 19, 8, tzinfo=UTC),
        authoritative_inventory=True,
    )


def _materialized() -> tuple[MaterializedSeriesInstance, ...]:
    return tuple(
        MaterializedSeriesInstance(ref, _coordinate(day))
        for ref, day in ((FIRST, 20), (LOCAL, 21), (CLEAN, 22))
    )


def test_revising_cadence_preserves_local_exception_and_replaces_clean_instance() -> None:
    result = reconcile_materialized_series(
        scope=_scope(),
        materialized=_materialized(),
        regenerated=(_coordinate(20), _coordinate(27)),
        window=WINDOW,
        effective_zone_id="Europe/Rome",
        authoritative_inventory=True,
    )
    assert result.retained_occurrence_refs == (FIRST,)
    assert result.superseded_occurrence_refs == (CLEAN,)
    assert result.protected_occurrence_refs == (LOCAL,)
    assert result.new_coordinates == (_coordinate(27),)


def test_recorded_selected_instance_is_not_replaced() -> None:
    result = reconcile_materialized_series(
        scope=_scope(recorded=True),
        materialized=_materialized(),
        regenerated=(_coordinate(27),),
        window=WINDOW,
        effective_zone_id="Europe/Rome",
        authoritative_inventory=True,
    )
    assert result.superseded_occurrence_refs == (CLEAN,)
    assert result.protected_occurrence_refs == (LOCAL,)


def test_protected_coordinate_is_consumed_without_replacing_its_instance() -> None:
    result = reconcile_materialized_series(
        scope=_scope(),
        materialized=_materialized(),
        regenerated=(_coordinate(20), _coordinate(21), _coordinate(27)),
        window=WINDOW,
        effective_zone_id="Europe/Rome",
        authoritative_inventory=True,
    )
    assert result.retained_occurrence_refs == (FIRST,)
    assert result.superseded_occurrence_refs == (CLEAN,)
    assert result.protected_occurrence_refs == (LOCAL,)
    assert result.protected_matching_coordinates == (_coordinate(21),)
    assert result.new_coordinates == (_coordinate(27),)


def test_incomplete_or_duplicate_inventory_is_rejected() -> None:
    with pytest.raises(SeriesReconciliationError, match="complete source inventory"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized(),
            regenerated=(),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=False,
        )
    with pytest.raises(SeriesReconciliationError, match="disagree"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized()[:2],
            regenerated=(),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )
    with pytest.raises(SeriesReconciliationError, match="duplicate coordinate"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized(),
            regenerated=(_coordinate(20), _coordinate(20)),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_dst_overlap_resolution_changes_occurrence_identity() -> None:
    earlier = CalendarCoordinate(
        family_code="calendar_wall_clock",
        generated_date=date(2026, 10, 25),
        generated_wall_time=time(2, 30),
        clock_basis_code="named_zone",
        zone_id="Europe/Rome",
        resolved_at=datetime(2026, 10, 25, 0, 30, tzinfo=UTC),
    )
    later = replace(earlier, resolved_at=datetime(2026, 10, 25, 1, 30, tzinfo=UTC))
    scope = select_recurrence_edit_scope(
        selected_occurrence_ref=FIRST,
        scope="this_and_following",
        candidates=(
            RecurrenceEditCandidate(
                occurrence_ref=FIRST,
                source_native_ref=SOURCE,
                expected_at=earlier.resolved_at,
                origin_code="recurrence_generated",
            ),
        ),
        captured_at=datetime(2026, 10, 24, tzinfo=UTC),
        authoritative_inventory=True,
    )
    result = reconcile_materialized_series(
        scope=scope,
        materialized=(MaterializedSeriesInstance(FIRST, earlier),),
        regenerated=(later,),
        window=SeriesReconciliationWindow(date(2026, 10, 25), date(2026, 10, 26)),
        effective_zone_id="Europe/Rome",
        authoritative_inventory=True,
    )
    assert result.retained_occurrence_refs == ()
    assert result.superseded_occurrence_refs == (FIRST,)
    assert result.new_coordinates == (later,)


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (date(2026, 10, 20), date(2026, 10, 20)),
        (date(2026, 10, 21), date(2026, 10, 20)),
    ],
)
def test_reconciliation_rejects_empty_or_backward_window(start: date, end: date) -> None:
    with pytest.raises(SeriesReconciliationError, match="horizon"):
        SeriesReconciliationWindow(start, end)


def test_reconciliation_rejects_materialized_occurrence_outside_complete_horizon() -> None:
    with pytest.raises(SeriesReconciliationError, match="Source inventory escapes"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized(),
            regenerated=(_coordinate(27),),
            window=SeriesReconciliationWindow(date(2026, 10, 20), date(2026, 10, 22)),
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_reconciliation_rejects_new_candidate_outside_horizon() -> None:
    with pytest.raises(SeriesReconciliationError, match="Regenerated cadence escapes"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized(),
            regenerated=(_coordinate(30),),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_reconciliation_fails_closed_when_materialized_inventory_exceeds_limit() -> None:
    with pytest.raises(SeriesReconciliationError, match="bounded instance limit"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized() * 3334,
            regenerated=(),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_reconciliation_fails_closed_when_proposed_cadence_exceeds_limit() -> None:
    with pytest.raises(SeriesReconciliationError, match="bounded instance limit"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized(),
            regenerated=(_coordinate(27),) * 10001,
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def _weekly_tuesday() -> CalendarRecurrence:
    return CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="open",
        expected_occurrence_count=None,
        effective_from=date(2026, 10, 20),
        effective_until=None,
        pattern_code="weekly_weekdays",
        interval_count=1,
        clock_basis_code="named_zone",
        zone_id="Europe/Rome",
        pattern_anchor_date=None,
        wall_times=(time(10),),
        weekdays=(2,),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy="skip_civil_candidate",
        ambiguous_local_time_policy="earlier",
    )


def test_calendar_preview_reconciles_weekly_cadence_without_touching_local_edit() -> None:
    result = preview_calendar_series_reconciliation(
        scope=_scope(),
        materialized=_materialized(),
        proposed_recurrence=_weekly_tuesday(),
        window=WINDOW,
        effective_zone_id="Europe/Rome",
        authoritative_inventory=True,
    )
    assert result.retained_occurrence_refs == (FIRST,)
    assert result.superseded_occurrence_refs == (CLEAN,)
    assert result.protected_occurrence_refs == (LOCAL,)
    assert [value.generated_date for value in result.new_coordinates] == [date(2026, 10, 27)]
    assert [value.resolved_at for value in result.new_coordinates] == [
        datetime(2026, 10, 27, 9, tzinfo=UTC)
    ]


def test_calendar_preview_rejects_new_coordinates_beyond_open_allowance() -> None:
    with pytest.raises(SeriesReconciliationError, match="Renew the series first"):
        preview_calendar_series_reconciliation(
            scope=_scope(),
            materialized=_materialized(),
            proposed_recurrence=_weekly_tuesday(),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
            authorized_coordinates=frozenset(),
        )


def test_selected_day_is_retained_when_the_new_clock_moves_earlier() -> None:
    proposal = replace(_weekly_tuesday(), wall_times=(time(9),))
    result = preview_calendar_series_reconciliation(
        scope=_scope(),
        materialized=_materialized(),
        proposed_recurrence=proposal,
        window=WINDOW,
        effective_zone_id="Europe/Rome",
        authoritative_inventory=True,
    )
    # The first old time was 10:00, but the accepted replacement is 09:00
    # on that same civil day. The selected date is never silently omitted.
    assert FIRST in result.superseded_occurrence_refs
    assert CLEAN in result.superseded_occurrence_refs
    assert result.protected_occurrence_refs == (LOCAL,)
    assert [
        (coordinate.generated_date, coordinate.generated_wall_time)
        for coordinate in result.new_coordinates
    ] == [(date(2026, 10, 20), time(9)), (date(2026, 10, 27), time(9))]


def test_calendar_preview_starts_after_recorded_selected_instance() -> None:
    result = preview_calendar_series_reconciliation(
        scope=_scope(recorded=True),
        materialized=_materialized(),
        proposed_recurrence=_weekly_tuesday(),
        window=WINDOW,
        effective_zone_id="Europe/Rome",
        authoritative_inventory=True,
    )
    assert FIRST not in result.superseded_occurrence_refs
    assert result.protected_occurrence_refs == (LOCAL,)
    assert result.superseded_occurrence_refs == (CLEAN,)
    assert len(result.new_coordinates) == 1


def test_calendar_preview_cannot_rewrite_a_past_selected_anchor() -> None:
    with pytest.raises(SeriesReconciliationError, match="past anchor"):
        preview_calendar_series_reconciliation(
            scope=replace(_scope(), captured_at=datetime(2026, 10, 22, 8, tzinfo=UTC)),
            materialized=_materialized(),
            proposed_recurrence=_weekly_tuesday(),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_calendar_preview_does_not_grant_write_with_partial_inventory() -> None:
    with pytest.raises(SeriesReconciliationError, match="complete source inventory"):
        preview_calendar_series_reconciliation(
            scope=_scope(),
            materialized=_materialized(),
            proposed_recurrence=_weekly_tuesday(),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=False,
        )


def test_calendar_preview_rejects_incomplete_scope_before_generation() -> None:
    with pytest.raises(SeriesReconciliationError, match="complete source inventory"):
        preview_calendar_series_reconciliation(
            scope=_scope(),
            materialized=_materialized(),
            proposed_recurrence=_weekly_tuesday(),
            window=WINDOW,
            effective_zone_id="Invalid/Zone",
            authoritative_inventory=False,
        )


def test_calendar_preview_never_allows_local_only_scope_to_revise_source() -> None:
    local = replace(_scope(), scope="only_this", update_future_source_template=False)
    with pytest.raises(SeriesReconciliationError, match="following scope"):
        preview_calendar_series_reconciliation(
            scope=local,
            materialized=_materialized(),
            proposed_recurrence=_weekly_tuesday(),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_calendar_preview_refuses_generator_truncation_before_cutover() -> None:
    selected = CalendarCoordinate(
        family_code="calendar_wall_clock",
        generated_date=date(2024, 1, 1),
        generated_wall_time=time(10),
        clock_basis_code="named_zone",
        zone_id="Europe/Rome",
        resolved_at=datetime(2024, 1, 1, 9, tzinfo=UTC),
    )
    scope = select_recurrence_edit_scope(
        selected_occurrence_ref=FIRST,
        scope="this_and_following",
        candidates=(
            RecurrenceEditCandidate(
                occurrence_ref=FIRST,
                source_native_ref=SOURCE,
                expected_at=selected.resolved_at,
                origin_code="recurrence_generated",
            ),
        ),
        captured_at=datetime(2023, 12, 31, tzinfo=UTC),
        authoritative_inventory=True,
    )
    recurrence = replace(
        _weekly_tuesday(),
        effective_from=date(2020, 1, 1),
        pattern_code="daily",
        weekdays=(),
        wall_times=tuple(time(hour, minute) for hour in range(8) for minute in (0, 30)),
    )
    with pytest.raises(SeriesReconciliationError, match="bounded instance limit"):
        preview_calendar_series_reconciliation(
            scope=scope,
            materialized=(MaterializedSeriesInstance(FIRST, selected),),
            proposed_recurrence=recurrence,
            window=SeriesReconciliationWindow(date(2020, 1, 1), date(2025, 1, 1)),
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_cadence_reconciliation_refuses_new_expected_instance_before_selected_boundary() -> None:
    with pytest.raises(SeriesReconciliationError, match="edit boundary"):
        reconcile_materialized_series(
            scope=_scope(),
            materialized=_materialized(),
            regenerated=(_coordinate(19),),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def test_cadence_reconciliation_refuses_post_preview_cutover_backfill() -> None:
    scope = replace(
        _scope(recorded=True),
        captured_at=datetime(2026, 10, 23, 8, tzinfo=UTC),
    )
    with pytest.raises(SeriesReconciliationError, match="edit boundary"):
        reconcile_materialized_series(
            scope=scope,
            materialized=_materialized(),
            regenerated=(_coordinate(19),),
            window=WINDOW,
            effective_zone_id="Europe/Rome",
            authoritative_inventory=True,
        )


def _structural_inventory() -> OccurrenceEditInventory:
    return OccurrenceEditInventory(
        selected_occurrence_ref=FIRST,
        source_native_ref=SOURCE,
        captured_at=datetime(2026, 10, 19, 8, tzinfo=UTC),
        occurrences=tuple(
            OccurrenceView(
                occurrence_ref=ref,
                source_native_ref=SOURCE,
                governing_recurrence_state_ref=None,
                origin_code="recurrence_generated",
                coordinate=_coordinate(day),
                skipped=False,
                skip_reason=None,
                skipped_at=None,
            )
            for ref, day in ((FIRST, 20), (LOCAL, 21), (CLEAN, 22))
        ),
    )


def test_structural_preview_classifies_canonical_local_exceptions() -> None:
    scope, generated = structural_scope(
        inventory=_structural_inventory(),
        protections={FIRST: None, LOCAL: "legacy_unknown", CLEAN: None},
        scope_code="this_and_following",
        effective_zone_id="Europe/Rome",
    )
    assert len(generated) == 3
    assert scope.target_occurrence_refs == (FIRST, CLEAN)
    assert scope.protected_future_occurrence_refs == (LOCAL,)
    assert scope.protected_future_reasons == ((LOCAL, "local_change"),)


def test_structural_preview_refuses_incomplete_protection_snapshot() -> None:
    with pytest.raises(StructuralSeriesPreviewError, match="incomplete"):
        structural_scope(
            inventory=_structural_inventory(),
            protections={FIRST: None, CLEAN: None},
            scope_code="this_and_following",
            effective_zone_id="Europe/Rome",
        )


def test_structural_preview_from_next_preserves_recorded_selected() -> None:
    scope, _ = structural_scope(
        inventory=_structural_inventory(),
        protections={FIRST: "registration", LOCAL: "local_change", CLEAN: None},
        scope_code="from_next",
        effective_zone_id="Europe/Rome",
    )
    assert scope.target_occurrence_refs == (CLEAN,)
    assert scope.protected_future_occurrence_refs == (LOCAL,)


@pytest.mark.parametrize(
    "selected_reason", ["registration", "local_change", "skipped", "legacy_unknown"]
)
def test_inclusive_series_edit_refuses_any_protected_selected(
    selected_reason: str,
) -> None:
    """A paused/running/finished Session maps to 'registration' in SQL.

    Locally edited and skipped selected instances require from-next too.
    """
    protected = {
        FIRST: selected_reason,
        LOCAL: None,
        CLEAN: None,
    }
    with pytest.raises(EditScopeInputError, match="from-next"):
        structural_scope(
            inventory=_structural_inventory(),
            protections=protected,
            scope_code="this_and_following",
            effective_zone_id="Europe/Rome",
        )
    scope, _ = structural_scope(
        inventory=_structural_inventory(),
        protections=protected,
        scope_code="from_next",
        effective_zone_id="Europe/Rome",
    )
    assert FIRST not in scope.target_occurrence_refs
    assert scope.target_occurrence_refs == (LOCAL, CLEAN)


@pytest.mark.parametrize(
    "future_reason", ["registration", "local_change", "skipped", "legacy_unknown"]
)
def test_inclusive_series_edits_preserve_every_protected_future(
    future_reason: str,
) -> None:
    scope, _ = structural_scope(
        inventory=_structural_inventory(),
        protections={FIRST: None, LOCAL: future_reason, CLEAN: None},
        scope_code="this_and_following",
        effective_zone_id="Europe/Rome",
    )
    assert scope.target_occurrence_refs == (FIRST, CLEAN)
    assert scope.protected_future_occurrence_refs == (LOCAL,)
    assert scope.protected_future_reasons == (
        (LOCAL, "local_change" if future_reason == "legacy_unknown" else future_reason),
    )


def test_recurring_event_placement_policy_supports_versioned_lock_inheritance() -> None:
    from dante.modules.temporal.recurring_series_edit import _validate_structure

    structure = {
        "version": 1,
        "placement_kind": "timed",
        "duration_minutes": 30,
        "duration_days": None,
        "reminder_lead_minutes": None,
        "reality_mode": "manual",
        "objectives": [],
        "agenda_parts": [],
        "life_area_ref": None,
        "expected_participants": [],
        "placement_protected": True,
    }
    _validate_structure("event", _weekly_tuesday(), structure)

    with pytest.raises(SeriesReconciliationError, match="placement policy"):
        _validate_structure(
            "event",
            _weekly_tuesday(),
            {**structure, "placement_protected": "true"},
        )

    # Old accepted snapshots remain readable and retain their unlocked default.
    _validate_structure(
        "event",
        _weekly_tuesday(),
        {key: value for key, value in structure.items() if key != "placement_protected"},
    )
