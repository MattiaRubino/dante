"""Current-plan projection of never-started Activity Session review rows."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid7

import pytest

from dante.modules.temporal.decomposition_api import ActivityScheduleResponse
from dante.modules.temporal.resolution_queue_api import _unstarted_session_items


def _schedule(role: str, start: datetime | None, end: datetime | None) -> dict[str, Any]:
    row: dict[str, Any] = dict.fromkeys(ActivityScheduleResponse.model_fields)
    row.update(
        schedule_ref=uuid7(),
        role_code=role,
        presentation_order=1,
        display_name="Ripasso" if role == "planned" else None,
        temporal_form="absolute" if start is not None else None,
        starts_at=start,
        ends_at=end,
    )
    return row


def _owner(
    end: datetime,
    *,
    mode: str = "live",
    attempts: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "activity_ref": uuid7(),
        "title": "Studio",
        "mode_code": mode,
        "schedules": [
            _schedule("envelope", datetime(2026, 10, 9, 9, tzinfo=UTC), end),
            _schedule("planned", None, None),
        ],
        "historical_attempts": attempts or [],
    }


def test_unstarted_rows_follow_the_current_plan_across_past_and_future() -> None:
    now = datetime(2026, 10, 10, 12, tzinfo=UTC)
    record = _owner(datetime(2026, 10, 9, 10, tzinfo=UTC))
    previous = _unstarted_session_items([record], now, "Europe/Rome")
    assert len(previous) == 2
    assert {row.planned_schedule_ref for row in previous} == {
        None,
        record["schedules"][1]["schedule_ref"],
    }
    assert all(row.actions == [] and row.session_ref is None for row in previous)

    record["schedules"][0]["ends_at"] = datetime(2026, 10, 11, 10, tzinfo=UTC)
    assert _unstarted_session_items([record], now, "Europe/Rome") == []
    assert (
        len(
            _unstarted_session_items(
                [record], datetime(2026, 10, 11, 10, tzinfo=UTC), "Europe/Rome"
            )
        )
        == 2
    )


def test_only_unattempted_enabled_parts_are_reviewed() -> None:
    now = datetime(2026, 10, 10, 12, tzinfo=UTC)
    record = _owner(datetime(2026, 10, 9, 10, tzinfo=UTC), mode="internal_only")
    assert len(_unstarted_session_items([record], now, "UTC")) == 1
    record["historical_attempts"] = [
        {"planned_schedule_ref": record["schedules"][1]["schedule_ref"]}
    ]
    assert _unstarted_session_items([record], now, "UTC") == []

    record["mode_code"] = "record"
    record["historical_attempts"] = []
    record_only = _unstarted_session_items([record], now, "UTC")
    assert len(record_only) == 1
    assert record_only[0].planned_schedule_ref is not None

    record["mode_code"] = "live"
    record["historical_attempts"] = [
        {"planned_schedule_ref": record["schedules"][1]["schedule_ref"]}
    ]
    pending = _unstarted_session_items([record], now, "UTC")
    assert len(pending) == 1
    assert pending[0].planned_schedule_ref is None
    record["historical_attempts"].append({"planned_schedule_ref": None})
    assert _unstarted_session_items([record], now, "UTC") == []


def test_every_current_interval_must_have_ended() -> None:
    now = datetime(2026, 10, 10, 12, tzinfo=UTC)
    record = _owner(datetime(2026, 10, 9, 10, tzinfo=UTC))
    record["schedules"].extend(
        [
            _schedule(
                "interval",
                datetime(2026, 10, 9, 9, tzinfo=UTC),
                datetime(2026, 10, 9, 10, tzinfo=UTC),
            ),
            _schedule(
                "interval",
                datetime(2026, 10, 11, 9, tzinfo=UTC),
                datetime(2026, 10, 11, 10, tzinfo=UTC),
            ),
        ]
    )
    assert _unstarted_session_items([record], now, "UTC") == []


def test_main_stop_exposes_only_unrecorded_children_before_future_plan_end() -> None:
    now = datetime(2026, 10, 10, 12, tzinfo=UTC)
    record = _owner(datetime(2026, 10, 11, 10, tzinfo=UTC))
    record["historical_attempts"] = [{"planned_schedule_ref": None, "ended_at": None}]
    assert _unstarted_session_items([record], now, "UTC") == []
    stopped = datetime(2026, 10, 10, 11, tzinfo=UTC)
    record["historical_attempts"][0]["ended_at"] = stopped.isoformat()
    items = _unstarted_session_items([record], now, "UTC")
    assert len(items) == 1
    assert items[0].planned_schedule_ref == record["schedules"][1]["schedule_ref"]
    assert items[0].effective_at == stopped
    assert items[0].summary == "Ripasso · non registrata"
    assert items[0].session_ref is None
    # A recorded child disappears; a new open main suspends the notices again.
    record["historical_attempts"].append({"planned_schedule_ref": items[0].planned_schedule_ref})
    assert _unstarted_session_items([record], now, "UTC") == []
    record["historical_attempts"].pop()
    record["historical_attempts"].append({"planned_schedule_ref": None, "ended_at": None})
    assert _unstarted_session_items([record], now, "UTC") == []


@pytest.mark.parametrize("end_offset", [-1, 0, 1])
def test_all_day_review_uses_exclusive_civil_midnight_on_dst_fallback(
    end_offset: int,
) -> None:
    # Rome's 25 October 2026 has 25 hours: next midnight is 23:00Z, not 22:00Z.
    boundary = datetime(2026, 10, 25, 23, tzinfo=UTC)
    record = _owner(boundary)
    record["schedules"][0].update(
        temporal_form="date_span",
        starts_at=None,
        ends_at=None,
        start_date="2026-10-25",
        end_date_exclusive="2026-10-26",
    )
    items = _unstarted_session_items(
        [record], boundary + timedelta(seconds=end_offset), "Europe/Rome"
    )
    if end_offset < 0:
        assert items == []
    else:
        assert len(items) == 2
        assert all(item.effective_at == boundary for item in items)


def test_large_activity_reviews_only_unrecorded_targets_and_preserves_other_owner_groups() -> None:
    now = datetime(2026, 10, 10, 12, tzinfo=UTC)
    first = _owner(datetime(2026, 10, 9, 10, tzinfo=UTC))
    first["schedules"] = [first["schedules"][0]] + [
        _schedule("planned", None, None) for _ in range(100)
    ]
    first["historical_attempts"] = [
        {"planned_schedule_ref": None, "ended_at": now - timedelta(minutes=10)},
        {"planned_schedule_ref": first["schedules"][1]["schedule_ref"], "ended_at": now},
    ]
    second = _owner(datetime(2026, 10, 9, 10, tzinfo=UTC))
    # Same title/display names must not merge unrelated Activity identities.
    items = _unstarted_session_items([first, second], now, "UTC")
    assert len(items) == 101
    first_items = [item for item in items if item.subject_ref == first["activity_ref"]]
    assert len(first_items) == 99
    assert {item.planned_schedule_ref for item in first_items} == {
        schedule["schedule_ref"] for schedule in first["schedules"][2:]
    }
    assert len([item for item in items if item.subject_ref == second["activity_ref"]]) == 2
    assert all(item.session_ref is None and item.actions == [] for item in items)


def test_real_main_stop_admits_children_without_plan_and_survives_future_replan() -> None:
    now = datetime(2026, 10, 10, 12, tzinfo=UTC)
    stopped = now - timedelta(minutes=10)
    record = _owner(now + timedelta(days=1))
    record["schedules"] = [record["schedules"][1]]
    assert _unstarted_session_items([record], now, "UTC") == []
    record["historical_attempts"] = [{"planned_schedule_ref": None, "ended_at": stopped}]
    items = _unstarted_session_items([record], now, "UTC")
    assert len(items) == 1
    assert items[0].planned_schedule_ref == record["schedules"][0]["schedule_ref"]
    assert items[0].effective_at == stopped
    record["schedules"].append(
        _schedule("envelope", now + timedelta(days=1), now + timedelta(days=2))
    )
    assert _unstarted_session_items([record], now, "UTC") == items


def test_unresolved_interval_boundary_cannot_be_treated_as_an_expired_plan() -> None:
    now = datetime(2026, 10, 10, 12, tzinfo=UTC)
    record = _owner(now - timedelta(hours=1))
    record["schedules"].extend(
        [
            _schedule("interval", now - timedelta(hours=2), now - timedelta(hours=1)),
            _schedule("interval", None, None),
        ]
    )
    assert _unstarted_session_items([record], now, "UTC") == []
