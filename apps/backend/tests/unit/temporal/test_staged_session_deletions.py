"""Pure request validation only; transaction/rollback evidence belongs to PostgreSQL."""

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
