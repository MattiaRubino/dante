"""Objective definition, recurring source and staged command contracts, before persistence."""

from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import ValidationError

from dante.modules.temporal.objective_measurements import (
    DURATION_UNIT,
    validate_template_measures,
)
from dante.modules.temporal.reality_objective_api import (
    ActivityObjectiveBatchCommand,
    ObjectiveCreateCommand,
)

SESSION = "@dante/v1/session/"
FIRST = UUID(int=1)
SECOND = UUID(int=2)
REVISION = UUID(int=3)


def _definition(unit: str, target: object, rule: str = "gte") -> dict[str, object]:
    return {
        "operation_id": "create:goal",
        "label": "Allenamento",
        "presentation_order": 0,
        "unit_code": unit,
        "result_kind": "quantity",
        "comparator_code": rule,
        "target_value": target,
    }


@pytest.mark.parametrize(
    "metric", ["active", "elapsed", "continuous", "paused", "pauses", "performed"]
)
def test_recurring_measure_requires_its_own_activity_source(metric: str) -> None:
    main = _definition(f"{SESSION}{metric}/0", 1, "eq")
    child = _definition(f"{SESSION}{metric}/100", 1, "eq")
    template = {"session_capture_mode": "live", "planned_slices": [{"name": "Corsa"}] * 100}
    validate_template_measures([main, child], template)
    with pytest.raises(ValueError, match="Event Objectives"):
        validate_template_measures([child])
    with pytest.raises(ValueError, match="Missing main"):
        validate_template_measures([main], {**template, "session_capture_mode": "record"})
    with pytest.raises(ValueError, match="Missing planned"):
        validate_template_measures([child], {**template, "planned_slices": [{}] * 99})


@pytest.mark.parametrize(
    ("unit", "target"),
    [("ore", Decimal("1.5")), ("km", Decimal("3.25")), (DURATION_UNIT, 0), (DURATION_UNIT, 90061)],
)
def test_manual_measurements_need_no_session_and_no_review(
    unit: str, target: Decimal | int
) -> None:
    definition = _definition(unit, target)
    validate_template_measures([definition])
    command = ObjectiveCreateCommand.model_validate(definition)
    assert command.target_value == target
    assert command.verification_mode == "none"
    assert command.unit_code == unit


@pytest.mark.parametrize(
    ("unit", "target", "rule"),
    [
        (SESSION + "active/101", 1, "gte"),
        (SESSION + "active/01", 1, "gte"),
        (SESSION + "active/1/2", 1, "gte"),
        (SESSION + "distance/1", 1, "gte"),
        (SESSION + "pauses/1", Decimal("0.5"), "lte"),
        (SESSION + "performed/0", 1, "gte"),
        (SESSION + "performed/1", 0, "eq"),
        (DURATION_UNIT, Decimal("1.5"), "eq"),
        (DURATION_UNIT, -1, "lte"),
        (DURATION_UNIT, 2**53, "gte"),
    ],
)
def test_invalid_measure_cannot_enter_either_definition_or_template(
    unit: str, target: object, rule: str
) -> None:
    definition = _definition(unit, target, rule)
    with pytest.raises(ValidationError):
        ObjectiveCreateCommand.model_validate(definition)
    with pytest.raises(ValueError, match=r"measurement unit|exact target|non-negative integers"):
        validate_template_measures(
            [definition], {"session_capture_mode": "live", "planned_slices": [{}]}
        )


@pytest.mark.parametrize(("lower", "upper"), [(-1, 5), (1, 1), (2, 1), (0, Decimal("0.5"))])
def test_duration_bounds_are_ordered_whole_seconds(lower: int, upper: Decimal | int) -> None:
    definition = {
        **_definition(DURATION_UNIT, None, "between"),
        "result_kind": "range",
        "target_min": 0,
        "target_max": 90061,
    }
    assert ObjectiveCreateCommand.model_validate(definition).target_max == 90061
    with pytest.raises(ValidationError):
        ObjectiveCreateCommand.model_validate(
            {**definition, "target_min": lower, "target_max": upper}
        )


def _deletion(ref: UUID) -> dict[str, UUID]:
    return {"objective_ref": ref, "expected_evaluation_state_ref": REVISION}


def _correction(ref: UUID) -> dict[str, object]:
    return {
        "objective_ref": ref,
        "change": {
            "operation_id": "correct:goal",
            "expected_evaluation_state_ref": UUID(int=4),
            "observed_numeric": 0,
        },
    }


def test_save_keeps_zero_correction_and_other_deletion_distinct() -> None:
    batch = ActivityObjectiveBatchCommand.model_validate(
        {"corrections": [_correction(FIRST)], "delete_recordings": [_deletion(SECOND)]}
    )
    (correction,) = batch.corrections
    (deletion,) = batch.delete_recordings
    assert correction.objective_ref == FIRST
    assert correction.change.observed_numeric == 0
    assert correction.change.expected_evaluation_state_ref == UUID(int=4)
    assert deletion.objective_ref == SECOND
    assert deletion.expected_evaluation_state_ref == REVISION
    assert not batch.retire


@pytest.mark.parametrize(
    "operations",
    [
        {"delete_recordings": [_deletion(FIRST), _deletion(FIRST)]},
        {"delete_recordings": [_deletion(FIRST)], "corrections": [_correction(FIRST)]},
        {
            "corrections": [_correction(FIRST)],
            "retire": [{"objective_ref": FIRST, "expected_revision": 1, "operation_id": "retire"}],
        },
    ],
)
def test_save_rejects_competing_actions_on_one_objective(operations: object) -> None:
    with pytest.raises(ValidationError, match="Only one edit per Objective"):
        ActivityObjectiveBatchCommand.model_validate(operations)


@pytest.mark.parametrize(
    "operations",
    [
        {"delete_recordings": [{"objective_ref": FIRST}]},
        {
            "corrections": [
                {
                    "objective_ref": FIRST,
                    "change": {"operation_id": "correct", "observed_boolean": False},
                }
            ]
        },
    ],
)
def test_recording_edits_require_the_evaluation_revision(operations: object) -> None:
    with pytest.raises(ValidationError, match="expected_evaluation_state_ref"):
        ActivityObjectiveBatchCommand.model_validate(operations)


def test_save_limits_total_commands_across_distinct_lists_and_replay_keys() -> None:
    deletions = [_deletion(UUID(int=n)) for n in range(10, 109)]
    batch = {"delete_recordings": deletions, "corrections": [_correction(FIRST)]}
    assert len(ActivityObjectiveBatchCommand.model_validate(batch).delete_recordings) == 99
    with pytest.raises(ValidationError, match="At most 100"):
        ActivityObjectiveBatchCommand.model_validate({**batch, "add": [_definition("km", 3)]})
    with pytest.raises(ValidationError, match="unique replay identifiers"):
        ActivityObjectiveBatchCommand.model_validate(
            {
                "corrections": [_correction(FIRST)],
                "add": [{**_definition("km", 3), "operation_id": "correct:goal"}],
            }
        )
