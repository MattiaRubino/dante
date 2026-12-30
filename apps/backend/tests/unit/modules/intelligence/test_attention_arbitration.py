"""Attention decisions at the policy boundary, without any delivery adapter."""

from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from fractions import Fraction
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.attention import (
    ContactStage,
    Evidence,
    Limits,
    Opportunity,
    Origin,
    Quiet,
    Route,
    Timing,
    admit_timing,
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


def test_discovery_ancestry_preserves_only_independent_roots_in_any_order() -> None:
    from dante.modules.intelligence.application.attention import (
        DiscoveryBasis,
        Mention,
        MentionKind,
    )

    policy = uuid7()
    independent = Mention(uuid7(), MentionKind.DECLARED)
    chain = [Mention(uuid7(), MentionKind.SYSTEM)]
    for _ in range(1100):
        chain.append(Mention(uuid7(), MentionKind.DECLARED, frozenset({chain[-1].root})))
    a, b = uuid7(), uuid7()
    chain.extend(
        (
            Mention(a, MentionKind.DECLARED, frozenset({b})),
            Mention(b, MentionKind.DECLARED, frozenset({a})),
            Mention(uuid7(), MentionKind.DECLARED, frozenset({b})),
            independent,
            independent,
        )
    )
    for order in (chain, reversed(chain)):
        facts = DiscoveryBasis(
            PERSON, ITEM.key, ITEM.material, policy, 1, AT + MIN, False, False, tuple(order)
        )
        assert facts.direct(ITEM, policy, 1, AT, frozenset()) == frozenset({independent.root})


def test_panel_checks_both_folds_and_resume_by_instant() -> None:
    from zoneinfo import ZoneInfo

    first = datetime(2027, 10, 31, 2, 45, tzinfo=ZoneInfo("Europe/Rome"))
    second = first.replace(fold=1, minute=15)

    def decide(now: datetime, limit: datetime, resume: datetime | None = None) -> Route:
        return panel_decision(
            authorized=True, current=True, available=True, now=now, limit=limit, resume=resume
        ).route

    assert decide(first, second) is Route.PANEL
    assert decide(second, first) is Route.DROP
    assert decide(first, second, second.replace(minute=10)) is Route.DEFER
    assert decide(first, second, second) is Route.DROP
    assert decide(first, first) is Route.DROP
    assert decide(AT.replace(tzinfo=None), AT) is Route.DROP
    assert decide(AT, AT + MIN, AT.replace(tzinfo=None)) is Route.DROP


def test_recovered_entries_require_one_ordered_complete_history() -> None:
    from itertools import permutations

    from dante.modules.intelligence.application.attention import (
        CoverageFact,
        StateChange,
        recovered_entries,
    )

    epoch = uuid7()

    def change(n: int, state: bool) -> StateChange:
        at = AT + n * MIN
        return StateChange(epoch, n, CoverageFact(ITEM.key, at, at, at, state))

    initial, a, b, c = (change(i, bool(i % 2)) for i in range(4))
    end = AT + 4 * MIN
    for changes in permutations((a, b, c, a)):
        assert recovered_entries(initial, 3, end, changes) == (a, c)
    assert recovered_entries(initial, 0, end, ()) == ()
    assert recovered_entries(a, 2, end, (b,)) == ()
    assert recovered_entries(initial, 3, end, (a, c)) is None
    assert recovered_entries(initial, 4, end, (a, b, c)) is None
    assert recovered_entries(initial, 3, end, (a, b, c, change(2, True))) is None
    assert recovered_entries(initial, 3, end, (a, b, c, change(4, False))) is None
    for other in (
        replace(b, epoch=uuid7()),
        replace(b, fact=replace(b.fact, condition=uuid7())),
        replace(b, fact=replace(b.fact, received=end + MIN)),
        replace(b, fact=replace(b.fact, value=None)),
        replace(b, fact=replace(b.fact, start=AT, end=AT)),
        replace(b, fact=replace(b.fact, start=AT)),
    ):
        assert recovered_entries(initial, 3, end, (a, other, c)) is None
    # Delayed arrival can fill a hole, without inventing a transition from a sample.
    delayed = replace(b, fact=replace(b.fact, received=end + MIN))
    assert recovered_entries(initial, 3, end + MIN, (a, c, delayed)) == (a, c)


def test_periods_follow_the_owner_cursor_across_rule_changes_and_repeated_hours() -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.intelligence.application.attention import (
        CivilPeriod,
        PeriodCursor,
        periodic_digest,
    )

    rome = "Europe/Rome"
    earlier = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo(rome))
    later = earlier.replace(fold=1)
    boundary = later.astimezone(UTC) + 60 * MIN
    rule = uuid7()
    cursor = PeriodCursor(PERSON, ITEM.target, ITEM.topic, 8, earlier, rule, rome)
    item = replace(ITEM, deadline=boundary + 60 * MIN)
    first = CivilPeriod(9, earlier, later, rule, rome, item)
    next_rule = uuid7()
    second = CivilPeriod(10, later, boundary, next_rule, "Europe/London", item, (rule, rome))
    assert periodic_digest(cursor, 10, (first,), boundary) is None
    result = periodic_digest(cursor, 10, (first, second), boundary)
    assert result
    assert len({row.key for row in result}) == 2
    assert {row.key for row in result} == {
        row.key for row in periodic_digest(cursor, 10, (second, first, first), boundary) or ()
    }
    revised = replace(
        first, rule=next_rule, replaces=(rule, rome), candidate=replace(item, material=uuid7())
    )
    updated = periodic_digest(cursor, 9, (revised,), boundary)
    assert updated
    assert updated[0].key in {row.key for row in result}
    covered = replace(cursor, through=9, boundary=later)
    assert periodic_digest(covered, 10, (first,), boundary) is None
    assert periodic_digest(covered, 10, (second,), boundary) == tuple(
        row for row in result if row.key != updated[0].key
    )
    assert periodic_digest(cursor, 9, (first, revised), boundary) is None
    assert periodic_digest(cursor, 9, (first, replace(first, end=earlier)), boundary) is None
    assert periodic_digest(cursor, 9, (first,), item.deadline) == ()
    assert periodic_digest(cursor, 9, (first,), earlier) is None
    for invalid in (
        replace(second, position=11),
        replace(second, start=earlier),
        replace(second, start=boundary),
        replace(second, end=boundary + MIN),
        replace(second, zone="Bad/Zone"),
        replace(second, replaces=None),
        replace(second, replaces=(uuid7(), rome)),
        replace(second, candidate=replace(item, target=uuid7())),
        replace(second, candidate=replace(item, recipient=uuid7())),
        replace(second, candidate=replace(item, topic=uuid7())),
    ):
        assert periodic_digest(cursor, 10, (first, invalid), boundary) is None
    gap = datetime(2027, 3, 28, 2, 30, tzinfo=ZoneInfo(rome))
    assert (
        periodic_digest(replace(cursor, boundary=gap), 9, (replace(first, start=gap),), boundary)
        is None
    )


def test_instant_observation_does_not_interpolate_between_samples_or_folds() -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.intelligence.application.attention import CoverageFact, observed_at

    first = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo("Europe/Rome"))
    second = first.replace(fold=1)
    known = second.astimezone(UTC) + MIN
    sample = CoverageFact(ITEM.key, first, first, first, True)
    later = CoverageFact(ITEM.key, second, second, known, False)
    span = CoverageFact(ITEM.key, first, second, second, True)
    assert observed_at(ITEM.key, second, second, (sample, later, span)) is None
    assert observed_at(ITEM.key, second, known, (sample, later, span)) is False
    assert observed_at(ITEM.key, first, known, (span, sample, later)) is True
    between = known - 30 * MIN
    assert observed_at(ITEM.key, between, known, (sample, later)) is None
    assert observed_at(ITEM.key, between, known, (span,)) is True
    assert observed_at(ITEM.key, known, first, (span,)) is None
    for opposite in (False, None):
        other = replace(sample, value=opposite)
        assert observed_at(ITEM.key, first, known, (sample, other)) is None
        assert observed_at(ITEM.key, first, known, (other, span)) is None
        assert (
            observed_at(ITEM.key, first, known, (replace(other, condition=uuid7()), sample)) is True
        )


@pytest.mark.parametrize("required", list(ContactStage))
def test_time_budget_requires_the_exact_stage_and_known_bounds(required: ContactStage) -> None:
    end = AT + 10 * MIN
    candidate = replace(ITEM, deadline=end)
    cost = Timing(required, frozenset({required}), MIN, MIN, MIN, timedelta())
    for guaranteed in ContactStage:
        trial = replace(cost, guaranteed=frozenset({guaranteed}))
        assert (trial.schedule(end) is not None) == (required is guaranteed)
    for unproven in (
        replace(cost, guaranteed=frozenset()),
        replace(cost, before=None),
        replace(cost, after=None),
        replace(cost, margin=-MIN),
        replace(cost, drift=None),
        replace(cost, drift=-MIN - timedelta(microseconds=1)),
        replace(cost, choice=-MIN),
        replace(cost, action=timedelta.max),
    ):
        assert unproven.cutoff(end) is None
        assert (
            admit_timing(
                candidate,
                PERSON,
                LIMITS,
                AT,
                unproven,
                sample_wait=MIN,
                focus_until=None,
                urgent=True,
            ).route
            is Route.DROP
        )
    human = replace(cost, choice=MIN)
    assert (human.schedule(end) is not None) == (required is ContactStage.VISIBILITY)


def test_latest_useful_start_counts_each_stage_once_on_both_sides_of_the_limit() -> None:
    second = timedelta(seconds=1)
    tick = timedelta(microseconds=1)
    stage = ContactStage.VISIBILITY
    item = replace(ITEM, deadline=AT + 10 * MIN)
    # A queue wait is additional. The verified work bound is already the
    # critical path, not the sum of simultaneous branches.
    timing = Timing(
        stage, frozenset({stage}), 90 * second, 15 * second, 20 * second, timedelta(), 4 * MIN, MIN
    )
    schedule = timing.schedule(item.deadline)
    assert schedule
    assert schedule.deadline == AT + 5 * MIN
    assert schedule.slack(AT + 2 * MIN, 70 * second) == -15 * second
    faster = replace(timing, before=35 * second).schedule(item.deadline)
    assert faster
    assert faster.slack(AT + 2 * MIN, 70 * second) == 40 * second
    assert timing.cutoff(item.deadline) == AT + 265 * second
    for drift in (-20 * second, 20 * second):
        assert replace(timing, drift=drift).cutoff(item.deadline) == timing.cutoff(item.deadline)
    for wait, route in (
        (175 * second - tick, Route.RECHECK),
        (175 * second, Route.DROP),
        (175 * second + tick, Route.DROP),
        (-tick, Route.DROP),
    ):
        result = admit_timing(
            item, PERSON, LIMITS, AT, timing, sample_wait=wait, focus_until=None, urgent=True
        )
        assert result.route is route
    inclusive = timing.schedule(item.deadline, inclusive=True)
    assert inclusive
    assert inclusive.useful(AT, wait=175 * second)
    assert not inclusive.useful(AT, wait=175 * second + tick)
    quiet = replace(LIMITS, quiet=Quiet(time(22), time(3), "UTC"))
    assert (
        admit_timing(
            item, PERSON, quiet, AT, timing, sample_wait=second, focus_until=None, urgent=True
        ).reason
        == "no_margin"
    )
    assert (
        admit_timing(
            item,
            PERSON,
            LIMITS,
            AT,
            timing,
            sample_wait=second,
            focus_until=AT + 265 * second,
            urgent=True,
        ).route
        is Route.DROP
    )


def test_civil_timing_uses_absolute_elapsed_and_refuses_missing_or_future_receipts() -> None:
    from zoneinfo import ZoneInfo

    zone = ZoneInfo("Europe/Rome")
    first = datetime(2027, 10, 31, 2, 20, tzinfo=zone)
    second = first.replace(fold=1)
    stage = ContactStage.DELIVERY
    timing = Timing(stage, frozenset({stage}), 2 * MIN, MIN, MIN, timedelta())
    plan = timing.schedule(second)
    assert plan
    assert plan.slack(first) == 56 * MIN
    assert timing.cutoff(second) == second.astimezone(UTC) - 2 * MIN
    gap = datetime(2027, 3, 28, 2, 20, tzinfo=zone)
    assert timing.cutoff(gap) is None
    for receipt in (gap, AT + MIN, AT.replace(tzinfo=None)):
        result = interrupt(
            ITEM, PERSON, LIMITS, AT, [(ITEM.topic, receipt)], urgent=True, focus_until=None
        )
        assert result.route is Route.DROP
    assert interrupt(ITEM, PERSON, LIMITS, AT, [], urgent=True, focus_until=gap).route is Route.DROP


def test_quiet_covers_latest_possible_visibility_even_before_midnight() -> None:
    quiet = Quiet(time(22), time(7), "UTC")
    tick = timedelta(microseconds=1)
    assert quiet.until(AT - MIN, MIN - tick) is None
    assert quiet.until(AT - MIN, MIN) == AT + 9 * MIN * 60
    assert quiet.until(AT + 9 * MIN * 60, MIN) is None
    # The next quiet start can be on the next civil date.
    morning = Quiet(time(1), time(4), "UTC")
    assert morning.until(AT, 3 * 60 * MIN) == AT + 6 * 60 * MIN
    stage = ContactStage.VISIBILITY
    timing = Timing(stage, frozenset({stage}), MIN, MIN, MIN, timedelta())
    limits = replace(LIMITS, quiet=quiet)
    result = admit_timing(
        ITEM,
        PERSON,
        limits,
        AT - 2 * MIN,
        timing,
        sample_wait=timedelta(),
        focus_until=None,
        urgent=True,
    )
    assert result.route is Route.DROP
    with pytest.raises(ValueError, match="unproven quiet release"):
        quiet.until(AT, timedelta(days=1))


def test_indexed_slot_history_matches_enumeration_at_moving_window_boundaries() -> None:
    from itertools import product

    from dante.modules.intelligence.application.attention import SlotHistory

    peer = uuid7()
    future = replace(ITEM, deadline=AT + 2 * 60 * MIN)
    for count in range(5):
        for topics in product((ITEM.topic, peer), repeat=count):
            rows = [
                (topic, AT - delta * MIN)
                for topic, delta in zip(topics, (0, 3, 5, 8), strict=False)
            ]
            history = SlotHistory(reversed(rows))
            for personal, per_topic, elapsed in product((1, 2, 4), (1, 3), (0, 1, 2, 5)):
                policy = replace(
                    LIMITS,
                    window=5 * MIN,
                    separation=2 * MIN,
                    personal=personal,
                    per_topic=per_topic,
                )
                now = AT + elapsed * MIN
                expected = next(
                    t
                    for t in (now + i * MIN for i in range(6))
                    if sum(stamp > t - policy.window for _, stamp in rows) < personal
                    and sum(stamp > t - policy.window for key, stamp in rows if key == ITEM.topic)
                    < per_topic
                    and all(stamp + policy.separation <= t for _, stamp in rows)
                )
                result = interrupt(
                    future, PERSON, policy, now, history, urgent=True, focus_until=None
                )
                assert result.route is (Route.INTERRUPT if expected == now else Route.DEFER)
                assert (result.retry or now) == expected
