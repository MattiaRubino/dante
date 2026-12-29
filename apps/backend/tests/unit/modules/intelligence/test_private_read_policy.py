"""Private Home policy. No database or external service is involved in these cases."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.private_read import (
    InteractiveAccess,
    PrivateRead,
    Projection,
    ReadOperation,
    ReadReason,
    SourcePolicy,
    decide_read,
)
from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome

_NOW = datetime(2026, 12, 22, 12, tzinfo=UTC)
_READ = PolicyBoundary.CONTEXT_EXPOSURE
_PUBLISH = PolicyBoundary.PUBLICATION


def _scope() -> tuple[PrivateRead, InteractiveAccess]:
    access = InteractiveAccess(
        uuid7(),
        uuid7(),
        uuid7(),
        _NOW + timedelta(seconds=10),
        (SourcePolicy(1, frozenset(Projection)),),
    )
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


@pytest.mark.parametrize("operation", list(ReadOperation))
def test_retained_private_decision_cannot_cross_scope(operation: ReadOperation) -> None:
    scope, access = _scope()
    scope = replace(scope, operation=operation)
    prior = decide_read(scope, _READ, access, _NOW)
    assert prior.outcome is PolicyDecisionOutcome.ALLOW
    for changed in (
        replace(scope, subject=uuid7()),
        replace(scope, recipient=uuid7()),
        replace(scope, purpose="train"),
        replace(scope, destination="external"),
    ):
        result = decide_read(changed, _PUBLISH, access, _NOW, admission=prior)
        assert result.outcome is PolicyDecisionOutcome.DENY
    # Another valid private scope still cannot use the original admission.
    other, rights = _scope()
    other = replace(other, operation=operation, work=scope.work)
    fresh = decide_read(other, _READ, rights, _NOW)
    assert decide_read(other, _PUBLISH, rights, _NOW, admission=prior).reason is ReadReason.STALE
    assert (
        decide_read(other, _PUBLISH, rights, _NOW, admission=fresh).outcome
        is PolicyDecisionOutcome.ALLOW
    )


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


def test_publication_rejects_clock_regression_even_with_unchanged_sources() -> None:
    scope, access = _scope()
    prior = decide_read(scope, _READ, access, _NOW)
    for lag in (timedelta(microseconds=1), timedelta(milliseconds=210)):
        denied = decide_read(scope, _PUBLISH, access, _NOW - lag, admission=prior)
        assert denied.reason is ReadReason.STALE
        assert denied.outcome is PolicyDecisionOutcome.DENY
    assert (
        decide_read(scope, _PUBLISH, access, _NOW, admission=prior).outcome
        is PolicyDecisionOutcome.ALLOW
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


def test_reduced_projection_needs_a_separate_grant_from_every_source() -> None:
    scope, access = _scope()
    restriction = SourcePolicy(1, frozenset(Projection), frozenset({Projection.DETAIL}))
    sources = (*access.sources, restriction)
    limited = replace(access, sources=sources)
    denied = decide_read(scope, _READ, limited, _NOW)
    assert denied.outcome is PolicyDecisionOutcome.DENY
    reduced = replace(scope, operation=ReadOperation.AVAILABILITY)
    assert (
        decide_read(reduced, _PUBLISH, limited, _NOW, admission=denied).outcome
        is PolicyDecisionOutcome.DENY
    )
    admitted = decide_read(reduced, _READ, limited, _NOW)
    assert admitted.outcome is PolicyDecisionOutcome.ALLOW
    assert (
        decide_read(reduced, _PUBLISH, limited, _NOW, admission=admitted).outcome
        is PolicyDecisionOutcome.ALLOW
    )
    for changed in (
        (),
        access.sources,
        (replace(restriction, revision=2),),
        (replace(restriction, allowed=frozenset()),),
        (sources[0], replace(restriction, memory_revision=uuid7())),
    ):
        current = replace(limited, sources=changed)
        assert (
            decide_read(reduced, _PUBLISH, current, _NOW, admission=admitted).outcome
            is PolicyDecisionOutcome.DENY
        )


@pytest.mark.parametrize("operation", list(ReadOperation))
def test_publication_compares_instants_across_a_repeated_hour(operation: ReadOperation) -> None:
    from zoneinfo import ZoneInfo

    scope, access = _scope()
    scope = replace(scope, operation=operation)
    zone = ZoneInfo("Europe/Rome")
    early = datetime(2027, 10, 31, 2, 55, tzinfo=zone, fold=0)
    late = early.replace(minute=5, fold=1)
    end = late.replace(minute=30)
    rights = replace(access, valid_until=end)
    initial = decide_read(scope, _READ, rights, early)
    assert initial.outcome is PolicyDecisionOutcome.ALLOW
    assert (
        decide_read(scope, _PUBLISH, rights, late, admission=initial).outcome
        is PolicyDecisionOutcome.ALLOW
    )
    expired = replace(rights, valid_until=early)
    assert decide_read(scope, _READ, expired, late).reason is ReadReason.EXPIRED
    later = replace(rights, valid_until=late.replace(hour=4))
    renewed = decide_read(scope, _READ, later, late)
    assert decide_read(scope, _PUBLISH, later, early, admission=renewed).reason is ReadReason.STALE


def test_private_catalog_does_not_promote_chat_or_unclassified_operations_to_timeline() -> None:
    from typing import cast

    from dante.modules.chat.temporal_gateway import request_for

    for value in (
        ReadOperation.HISTORY,
        ReadOperation.OBJECTIVES,
        ReadOperation.RECEIPT,
        ReadOperation.CLARIFICATION,
        ReadOperation.LIBRARY,
        "timeline.day",
        "timeline.create",
        "other",
    ):
        with pytest.raises(ValueError, match="unsupported day read"):
            request_for(uuid7(), _NOW.date(), "UTC", cast(ReadOperation, value))


def test_source_and_admission_revisions_are_not_interchangeable_with_flags() -> None:
    scope, access = _scope()
    source = replace(access.sources[0], preferences_revision=1)
    rights = replace(access, sources=(source,))
    prior = decide_read(scope, _READ, rights, _NOW)
    assert prior.outcome is PolicyDecisionOutcome.ALLOW
    altered = replace(rights, sources=(replace(source, preferences_revision=True),))
    assert (
        decide_read(scope, _PUBLISH, altered, _NOW, admission=prior).outcome
        is PolicyDecisionOutcome.DENY
    )
    for stale in (
        replace(prior, request=replace(scope, policy_revision=True)),
        replace(prior, sources=(replace(source, revision=True),)),
    ):
        assert (
            decide_read(scope, _PUBLISH, rights, _NOW, admission=stale).reason is ReadReason.STALE
        )
