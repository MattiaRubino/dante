"""Pure request validation only; transaction/rollback evidence belongs to PostgreSQL."""

from typing import Literal
from uuid import uuid7

import pytest
from pydantic import ValidationError

from dante.modules.temporal.activity_replan_api import ActivityAtomicEditCommand
from dante.modules.temporal.session_recording_deletion import (
    SessionRecordingDeletions,
    deletion_intent,
)


@pytest.mark.parametrize(
    "targets",
    [
        {},
        {"session_refs": ["not-a-uuid"]},
        {"not_performed": ["not-a-uuid"]},
        {"not_performed": [None, None]},
        {"session_refs": [str(ref := uuid7()), str(ref)]},
    ],
)
def test_invalid_deletion_targets_are_rejected_before_persistence(
    targets: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        SessionRecordingDeletions.model_validate({"expected_fingerprint": "a" * 64, **targets})


def test_activity_deletion_save_requires_operation_identity_and_accepts_deletions_only() -> None:
    changes = SessionRecordingDeletions(expected_fingerprint="a" * 64, not_performed=[None])
    with pytest.raises(ValidationError):
        ActivityAtomicEditCommand(session_deletions=changes)
    accepted = ActivityAtomicEditCommand(operation_id="save", session_deletions=changes)
    assert accepted.session_deletions is changes


def test_whole_save_fingerprint_is_stable_and_changes_with_non_deletion_edits() -> None:
    first = {"deletions": ["target"], "title": "Before"}
    reordered = {"title": "Before", "deletions": ["target"]}
    assert deletion_intent(first) == deletion_intent(reordered)
    assert deletion_intent(first) != deletion_intent({**first, "title": "After"})


@pytest.mark.parametrize("field", ["session_refs", "not_performed"])
@pytest.mark.parametrize("size", [101, 102])
def test_deletion_selection_accepts_full_activity_but_refuses_overflow(
    field: Literal["session_refs", "not_performed"], size: int
) -> None:
    targets = [str(uuid7()) for _ in range(size)]
    payload = {"expected_fingerprint": "a" * 64, field: targets}
    if size > 101:
        with pytest.raises(ValidationError):
            SessionRecordingDeletions.model_validate(payload)
    else:
        accepted = SessionRecordingDeletions.model_validate(payload)
        assert len(getattr(accepted, field)) == 101
        assert [str(ref) for ref in getattr(accepted, field)] == targets


@pytest.mark.parametrize("token", ["", "a" * 63, "a" * 65, "g" * 64, "A" * 64])
def test_deletion_save_rejects_missing_or_malformed_impact_token(token: str) -> None:
    with pytest.raises(ValidationError):
        SessionRecordingDeletions(expected_fingerprint=token, not_performed=[None])


def test_main_absence_and_same_named_reference_are_distinct_deletion_targets() -> None:
    ref = uuid7()
    accepted = SessionRecordingDeletions(
        expected_fingerprint="a" * 64, session_refs=[ref], not_performed=[None, ref]
    )
    assert accepted.session_refs == [ref]
    assert accepted.not_performed == [None, ref]
    # Shapes are distinct namespaces; PostgreSQL validates current ownership/existence.
    with pytest.raises(ValidationError):
        SessionRecordingDeletions(expected_fingerprint="a" * 64, not_performed=[None, ref, ref])


@pytest.mark.parametrize("operation", [None, ""])
def test_activity_deletion_save_rejects_unusable_operation_identity(
    operation: str | None,
) -> None:
    changes = SessionRecordingDeletions(expected_fingerprint="a" * 64, not_performed=[None])
    with pytest.raises(ValidationError):
        ActivityAtomicEditCommand(operation_id=operation, session_deletions=changes)
