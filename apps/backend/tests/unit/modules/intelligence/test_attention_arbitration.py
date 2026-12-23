"""Attention decisions at the policy boundary, without any delivery adapter."""

from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from fractions import Fraction
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.attention import (
    Evidence,
    Limits,
    Opportunity,
    Origin,
    Quiet,
    Route,
    coverage,
    digest,
    interrupt,
    panel_decision,
)
from dante.modules.intelligence.application.automation import Cause
from dante.modules.intelligence.application.capacity import Schedule

AT = datetime(2027, 1, 14, 22, tzinfo=UTC)
MIN = timedelta(minutes=1)
PERSON = uuid7()
ITEM = Opportunity(
    PERSON,
    PERSON,
    uuid7(),
    uuid7(),
    uuid7(),
    uuid7(),
    Origin.DISCOVERY,
    Cause.EXTERNAL_CHANGE,
    uuid7(),
    AT + 60 * MIN,
    1,
)
LIMITS = Limits(uuid7(), ITEM.topic, 60 * MIN, 5 * MIN, 2, 1)


def test_late_backlog_rechecks_only_live_distinct_occasions() -> None:
    expired = [replace(ITEM, target=uuid7(), deadline=AT - i * MIN) for i in range(3)]
    first = replace(ITEM, target=uuid7(), deadline=AT + 10 * MIN)
    assert digest([*expired, ITEM, first], PERSON, AT) == (first, ITEM)
    alias = replace(ITEM, cause_ref=uuid7())
    assert digest([ITEM, alias], PERSON, AT) == (ITEM,)
    assert not digest([ITEM, replace(alias, material=uuid7())], PERSON, AT)
    assert not digest(
        [replace(ITEM, recipient=uuid7()), replace(ITEM, cause=Cause.DERIVED)], PERSON, AT
    )


def test_equally_urgent_topics_rotate_without_inventing_user_preference() -> None:
    other = replace(ITEM, topic=uuid7())
    rows = digest([ITEM, replace(ITEM, target=uuid7()), other], PERSON, AT, last_topic=ITEM.topic)
    assert rows[0] == other
    assert len(rows) == 3


def test_unqualified_channel_and_focus_are_never_downgraded_to_another_interrupt() -> None:
    for policy, urgent in ((None, True), (LIMITS, False), (replace(LIMITS, personal=0), True)):
        assert (
            interrupt(ITEM, PERSON, policy, AT, [], urgent=urgent, focus_until=None).route
            is Route.DROP
        )
    wait = interrupt(
        ITEM, PERSON, LIMITS, AT, [(uuid7(), AT - MIN)], urgent=True, focus_until=AT + 6 * MIN
    )
    assert wait.route is Route.DEFER
    assert wait.retry == AT + 6 * MIN
    assert (
        interrupt(ITEM, PERSON, LIMITS, AT, [(ITEM.topic, AT)], urgent=True, focus_until=None).route
        is Route.DROP
    )


def test_quiet_crosses_midnight_and_expires_before_release() -> None:
    limits = replace(LIMITS, quiet=Quiet(time(22), time(7), "Europe/Rome"))
    assert (
        interrupt(ITEM, PERSON, limits, AT, [], urgent=True, focus_until=None).reason == "no_margin"
    )
    longer = replace(ITEM, deadline=AT + 600 * MIN)
    assert (
        interrupt(longer, PERSON, limits, AT, [], urgent=True, focus_until=None).retry
        == AT + 480 * MIN
    )


@pytest.mark.parametrize(
    "at", [datetime(2027, 3, 28, tzinfo=UTC), datetime(2027, 10, 31, tzinfo=UTC)]
)
def test_uncertain_quiet_boundary_never_permits_interruption(at: datetime) -> None:
    policy = replace(LIMITS, quiet=Quiet(time(22), time(2, 30), "Europe/Rome"))
    assert (
        interrupt(
            replace(ITEM, deadline=at + 600 * MIN),
            PERSON,
            policy,
            at,
            [],
            urgent=True,
            focus_until=None,
        ).reason
        == "uncertain_time"
    )


def test_sample_margin_and_due_coverage_do_not_imply_continuous_visibility() -> None:
    available = Schedule(AT + 5 * MIN, MIN, MIN / 2, timedelta(), inclusive=True)
    assert available.slack(AT) == timedelta(seconds=210)
    assert not available.useful(AT, wait=5 * MIN)
    assert coverage([]) is None
    assert coverage(
        [Evidence.TIMELY] * 93
        + [Evidence.LATE] * 2
        + [Evidence.MISSED] * 3
        + [Evidence.UNKNOWN] * 2
    ) == (Fraction(93, 100), Fraction(95, 100), 2)


def test_requested_deposit_is_independent_of_quiet_and_cannot_rearm() -> None:
    def decision(available: bool, published: bool, now: datetime = AT) -> Route:
        return panel_decision(
            authorized=True,
            current=True,
            available=available,
            one_shot=True,
            published=published,
            now=now,
            limit=AT + MIN,
        ).route

    assert decision(True, False) is Route.PANEL
    assert decision(False, False) is Route.RECHECK
    assert decision(True, True) is Route.DROP
    assert decision(True, False, AT + MIN) is Route.DROP
