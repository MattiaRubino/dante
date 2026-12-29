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


def test_only_verified_intervals_prove_continuity_across_multiple_samples() -> None:
    from dante.modules.intelligence.application.attention import CoverageFact, sustained

    end = AT + 10 * MIN
    left = CoverageFact(ITEM.key, AT, AT, AT, True)
    right = CoverageFact(ITEM.key, end, end, end, True)
    a = replace(left, end=AT + 6 * MIN, received=end)
    b = replace(right, start=AT + 5 * MIN)

    def check(*facts: CoverageFact) -> bool | None:
        return sustained(ITEM.key, AT, end, end, (left, right, *facts))

    assert check() is None
    assert check(a, b, b) is True
    assert check(a, replace(b, start=a.end + timedelta(microseconds=1))) is None
    assert check(a, replace(b, received=end + MIN)) is None
    assert check(a, replace(b, condition=uuid7())) is None
    assert check(a, replace(b, value=None)) is None
    assert check(a, replace(b, value=False)) is False
    assert check(a, b, replace(right, value=False)) is True


def test_five_focused_opportunities_recover_as_one_current_digest_with_no_automatic_send() -> None:
    at = AT + 10 * MIN
    items = [replace(ITEM, target=uuid7(), deadline=AT + n * MIN) for n in (1, 9, 10, 11, 30)]

    def review(item: Opportunity, now: datetime) -> Route:
        return interrupt(item, PERSON, LIMITS, now, [], urgent=True, focus_until=at).route

    assert [review(i, AT) for i in items] == [Route.DROP] * 3 + [Route.DEFER] * 2
    remaining = digest(items, PERSON, at)
    assert remaining == tuple(items[3:])
    assert not digest(items, PERSON, AT + 30 * MIN)
    # Loss of visibility or revision agreement removes candidates on recheck.
    assert not digest(
        (
            *items[:3],
            replace(items[3], recipient=uuid7()),
            items[4],
            replace(items[4], material=uuid7()),
        ),
        PERSON,
        at,
    )


def test_next_slot_inside_quiet_time_cannot_resurrect_a_late_contact() -> None:
    policy = replace(LIMITS, quiet=Quiet(time(22), time(7), "Europe/Rome"))
    now = AT - 90 * MIN
    for focus, slots in ((AT, []), (None, [(ITEM.topic, now)])):
        result = interrupt(ITEM, PERSON, policy, now, slots, urgent=True, focus_until=focus)
        assert result.reason == "no_margin"
        later = replace(ITEM, deadline=AT + 600 * MIN)
        deferred = interrupt(later, PERSON, policy, now, slots, urgent=True, focus_until=focus)
        assert deferred.retry == AT + 480 * MIN


def test_repeated_civil_hour_does_not_change_absolute_eligibility() -> None:
    from zoneinfo import ZoneInfo

    earlier = datetime(2027, 10, 31, 2, 45, tzinfo=ZoneInfo("Europe/Rome"))
    later = earlier.replace(fold=1, minute=15)
    item = replace(ITEM, deadline=later)
    assert item.eligible(PERSON, earlier)
    assert not item.eligible(PERSON, later)
    assert not digest(
        (item, replace(item, deadline=later.replace(fold=0))), PERSON, earlier - MIN * 60
    )


def test_discovery_copies_share_their_material_root_and_cannot_amplify_a_generated_prompt() -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.attention import (
        DiscoveryBasis,
        Mention,
        MentionKind,
    )

    policy = uuid7()
    prompted = Mention(uuid7(), MentionKind.SYSTEM)
    copy = Mention(uuid7(), MentionKind.DECLARED, frozenset({prompted.root}))
    independent = Mention(uuid7(), MentionKind.DECLARED)
    for mentions in permutations((prompted, copy, independent, independent)):
        facts = DiscoveryBasis(
            PERSON, ITEM.key, ITEM.material, policy, 2, AT + MIN, False, False, mentions
        )
        assert facts.direct(ITEM, policy, 2, AT, frozenset()) == frozenset({independent.root})
        assert not facts.direct(ITEM, policy, 2, AT, frozenset({independent.root}))
        assert not facts.direct(ITEM, policy, 2, AT + MIN, frozenset())
        assert not facts.direct(replace(ITEM, material=uuid7()), policy, 2, AT, frozenset())
        assert not facts.direct(replace(ITEM, period=uuid7()), policy, 2, AT, frozenset())
        assert not facts.direct(ITEM, policy, None, AT, frozenset())
