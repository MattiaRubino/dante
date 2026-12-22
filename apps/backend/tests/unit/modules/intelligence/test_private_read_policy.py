"""Private Home policy. No database or external service is involved in these cases."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.private_read import (
    InteractiveAccess,
    PrivateRead,
    ReadOperation,
    ReadReason,
    decide_read,
)
from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome

_NOW = datetime(2026, 12, 22, 12, tzinfo=UTC)
_READ = PolicyBoundary.CONTEXT_EXPOSURE
_PUBLISH = PolicyBoundary.PUBLICATION


def _scope() -> tuple[PrivateRead, InteractiveAccess]:
    access = InteractiveAccess(uuid7(), uuid7(), uuid7(), _NOW + timedelta(seconds=10))
    return PrivateRead(
        uuid7(), ReadOperation.DAY, access.account, access.session, access.person, access.person
    ), access


@pytest.mark.parametrize("operation", list(ReadOperation))
def test_private_read_has_no_authority_for_effect_or_model(operation: ReadOperation) -> None:
    scope, access = _scope()
    request = replace(scope, operation=operation)
    allowed = decide_read(request, _READ, access, _NOW)
    assert allowed.outcome is PolicyDecisionOutcome.ALLOW
    result = decide_read(request, _PUBLISH, access, _NOW, admission=allowed)
    assert result.outcome is PolicyDecisionOutcome.ALLOW
    for boundary in (PolicyBoundary.MODEL_EGRESS, PolicyBoundary.EFFECT):
        assert decide_read(request, boundary, access, _NOW).outcome is PolicyDecisionOutcome.DENY
    assert decide_read(request, _PUBLISH, access, _NOW, admission=result).reason is ReadReason.STALE


def test_private_read_checks_owner_session_subject_and_recipient_separately() -> None:
    scope, access = _scope()
    for changed in (
        replace(scope, subject=uuid7()),
        replace(scope, recipient=uuid7()),
        replace(scope, account=uuid7()),
        replace(scope, session=uuid7()),
    ):
        decision = decide_read(changed, _READ, access, _NOW)
        assert decision.reason is ReadReason.OUT_OF_SCOPE
        assert decision.outcome is PolicyDecisionOutcome.DENY


def test_private_read_rejects_unknown_policy_purpose_and_destination() -> None:
    scope, access = _scope()
    for changed in (
        replace(scope, policy_revision=2),
        replace(scope, policy_revision=True),
        replace(scope, purpose="train"),
        replace(scope, destination="external"),
    ):
        assert decide_read(changed, _READ, access, _NOW).reason is ReadReason.UNSUPPORTED


def test_publication_requires_current_and_original_authority_for_same_work() -> None:
    scope, access = _scope()
    prior = decide_read(scope, _READ, access, _NOW)
    denied = decide_read(scope, _READ, None, _NOW)
    assert decide_read(scope, _PUBLISH, None, _NOW, admission=prior).reason is ReadReason.NO_BASIS
    for admission in (None, denied):
        assert (
            decide_read(scope, _PUBLISH, access, _NOW, admission=admission).reason
            is ReadReason.STALE
        )
    for changed in (replace(scope, work=uuid7()), replace(scope, operation=ReadOperation.SESSIONS)):
        assert (
            decide_read(changed, _PUBLISH, access, _NOW, admission=prior).reason is ReadReason.STALE
        )


def test_publication_respects_the_earliest_exclusive_expiry() -> None:
    scope, access = _scope()
    prior = decide_read(scope, _READ, access, _NOW)
    renewed = replace(access, valid_until=access.valid_until + timedelta(minutes=5))
    assert (
        decide_read(scope, _PUBLISH, renewed, _NOW, admission=prior).valid_until
        == access.valid_until
    )
    expired = decide_read(scope, _PUBLISH, renewed, access.valid_until, admission=prior)
    assert expired.outcome is PolicyDecisionOutcome.DENY
    assert decide_read(scope, _READ, access, access.valid_until).reason is ReadReason.EXPIRED
    shortened = replace(access, valid_until=_NOW)
    assert (
        decide_read(scope, _PUBLISH, shortened, _NOW, admission=prior).reason is ReadReason.EXPIRED
    )
