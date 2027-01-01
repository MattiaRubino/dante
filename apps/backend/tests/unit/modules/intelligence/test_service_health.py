"""Owner cohort accounting, escalation scope and evidence-based recovery."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from itertools import product
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.service_health import (
    Condition,
    Environment,
    Fault,
    Group,
    Health,
    Incident,
    Objective,
    Reading,
    Route,
    Timing,
    assess,
    assess_cohorts,
    route,
)
from dante.modules.intelligence.application.service_report import (
    Finding,
    Obligation,
    Qualification,
    Stage,
)

END = datetime(2027, 10, 31, 2, 30, tzinfo=UTC)
MIN = timedelta(minutes=1)
POLICY = Objective(
    Stage.PUBLICATION, Fraction(99, 100), Fraction(5), 120 * MIN, 30 * MIN, 10, 2, 25 * MIN
)
TIMING = Timing(4 * MIN, 2 * MIN, MIN)
GROUP = Group(Environment.PROD, uuid7(), uuid7(), Fault.SERVICE, False)
READ = Reading(GROUP, END, Condition.BREACH, 1, frozenset({uuid7()}), False)


def _duty(age: int = 10) -> Obligation:
    return Obligation(uuid7(), uuid7(), Stage.PUBLICATION, END - age * MIN)


def _evaluate(
    members: list[Obligation],
    facts: list[Finding],
    *,
    complete: bool = True,
    heartbeat: bool = True,
    probe: bool = True,
) -> Health:
    return assess(
        iter(members),
        iter(facts),
        policy=POLICY,
        end=END.astimezone(ZoneInfo("Europe/Rome")),
        as_of=END + MIN,
        complete=complete,
        heartbeat=heartbeat,
        notification_probe=probe,
    )


def test_late_proof_changes_only_the_revised_ratio_and_never_the_number_due() -> None:
    items = [_duty() for _ in range(100)]
    facts = [Finding(item, 1, item.deadline, item.deadline - MIN) for item in items[:93]]
    facts.extend(Finding(item, 1, END, END) for item in items[93:95])
    facts.extend(Finding(item, 1, item.deadline, None, missed=True) for item in items[95:98])
    before = _evaluate(items, facts)
    facts.extend(
        [
            Finding(items[98], 1, END, None),
            Finding(items[98], 2, END + MIN, END - 11 * MIN),
            Finding(items[99], 1, END + 2 * MIN, END - 11 * MIN),
        ]
    )
    after = _evaluate(items + items, [*reversed(facts), *facts])
    assert before.long_burn == before.short_burn == (Fraction(5), Fraction(7))
    assert before.service is Condition.BREACH
    assert after.windows.initial == before.windows.initial
    assert after.windows.initial is not None
    assert after.windows.initial.timely == 93
    assert before.windows.initial is not None
    # The two late publications were not yet known at their own deadlines.
    assert before.windows.initial.unknown == 4
    assert before.windows.initial.bounds == (Fraction(93, 100), Fraction(97, 100))
    measured = before.windows.revised
    assert (measured.timely, measured.late, measured.missed, measured.unknown) == (93, 2, 3, 2)
    assert measured.bounds == (Fraction(93, 100), Fraction(95, 100))
    assert after.windows.revised.due == 100
    assert after.windows.revised.bounds == (Fraction(94, 100), Fraction(95, 100))
    assert after.long_burn == (Fraction(5), Fraction(6))
    assert after.windows.oldest_unresolved == items[95].deadline


def test_a_long_window_spike_requires_a_current_breach_even_across_a_clock_change() -> None:
    old = [_duty(120) for _ in range(11)]
    recent = _duty(30)
    members = [*old, recent, _duty(121), _duty(0), replace(recent, stage=Stage.VISIBILITY)]
    late = [Finding(item, 1, END, END) for item in old]
    result = _evaluate(members, [*late, Finding(recent, 1, END, END - 31 * MIN)])
    assert result.windows.revised.due == 12
    assert result.windows.recent.due == 1
    assert result.short_burn == (Fraction(0), Fraction(0))
    assert result.service is Condition.CLEAR
    assert _evaluate(members, late).service is Condition.UNCERTAIN


@pytest.mark.parametrize(
    ("complete", "heartbeat", "probe"), tuple(product([False, True], repeat=3))
)
def test_no_traffic_and_observer_failure_are_independent(
    complete: bool, heartbeat: bool, probe: bool
) -> None:
    result = _evaluate([], [], complete=complete, heartbeat=heartbeat, probe=probe)
    assert result.source is (Condition.CLEAR if heartbeat else Condition.BREACH)
    assert result.notification is (Condition.CLEAR if probe else Condition.BREACH)
    assert result.service is (Condition.CLEAR if complete and heartbeat else Condition.UNCERTAIN)
    assert result.windows.revised.status is (
        Qualification.NOT_APPLICABLE if complete else Qualification.INCOMPLETE
    )
    assert result.long_burn is result.short_burn is None


def test_sparse_traffic_preserves_absolute_age_and_failure_limits_without_a_recent_rate() -> None:
    one, two = _duty(40), _duty(70)
    assert _evaluate([_duty(23)], []).service is Condition.UNCERTAIN
    assert _evaluate([_duty(24)], []).service is Condition.BREACH
    result = _evaluate([one, two], [Finding(item, 1, END, END) for item in (one, two)])
    assert result.short_burn is None
    assert result.service is Condition.BREACH
    assert _evaluate([one, two], [], complete=False).service is Condition.UNCERTAIN


@pytest.mark.parametrize("target", [Fraction(0), Fraction(1), Fraction(3, 2)])
def test_no_invalid_service_budget_can_be_evaluated(target: Fraction) -> None:
    with pytest.raises(ValueError, match="invalid_objective"):
        replace(POLICY, target=target)
    with pytest.raises(ValueError, match="invalid_objective"):
        replace(POLICY, short=POLICY.long)


@pytest.mark.parametrize(
    ("env", "synthetic", "fault"), tuple(product(Environment, [False, True], Fault))
)
def test_inhibition_is_limited_to_derived_service_alarms(
    env: Environment, synthetic: bool, fault: Fault
) -> None:
    group = replace(GROUP, environment=env, synthetic=synthetic, fault=fault)
    _, action = route(None, replace(READ, group=group, inhibited=True), now=END, timing=TIMING)
    expected = env is Environment.PROD and not synthetic and fault is not Fault.SERVICE
    assert action is (Route.OPEN if expected else Route.QUIET)


def _step(previous: Incident | None, reading: Reading, expected: Route) -> Incident:
    result, action = route(previous, reading, now=reading.at, timing=TIMING)
    assert action is expected
    assert result is not None
    return result


def test_group_replay_escalation_and_independent_impact_are_ordered_by_observation() -> None:
    opened = _step(None, READ, Route.OPEN)
    assert _step(opened, READ, Route.QUIET) == opened
    with pytest.raises(ValueError, match="conflicting_reading"):
        _step(opened, replace(READ, severity=7), Route.QUIET)
    with pytest.raises(ValueError, match="different_incident_group"):
        _step(opened, replace(READ, group=replace(GROUP, owner=uuid7())), Route.QUIET)
    step = _step(opened, replace(READ, at=END + MIN), Route.QUIET)
    step = _step(step, replace(READ, at=END + 2 * MIN, severity=2), Route.UPDATE)
    step = _step(step, replace(READ, at=END + 6 * MIN), Route.UPDATE)
    step = _step(step, replace(READ, at=END + 7 * MIN, impact=frozenset({uuid7()})), Route.UPDATE)
    assert _step(step, READ, Route.QUIET) == step
    assert route(step, replace(READ, at=END + 8 * MIN), now=END + 10 * MIN, timing=TIMING) == (
        step,
        Route.QUIET,
    )


def test_resolution_needs_current_continuous_reconciled_readings() -> None:
    step = _step(None, READ, Route.OPEN)
    clear = replace(READ, condition=Condition.CLEAR)
    step = _step(step, replace(clear, at=END + MIN), Route.QUIET)
    clear = replace(clear, reconciled=True)
    for offset in (2, 3, 4, 5, 8, 9, 10):
        sample = replace(clear, at=END + offset * MIN)
        if offset == 4:
            sample = replace(sample, condition=Condition.UNCERTAIN)
        step = _step(step, sample, Route.RESOLVED if offset == 10 else Route.QUIET)
    assert step.announced is None


def test_health_routing_uses_the_window_end_and_independent_probe_instead_of_replay_time() -> None:
    result = _evaluate([], [], probe=False)
    health = Reading.from_health(GROUP, result, severity=1, impact=frozenset(), reconciled=True)
    opened = _step(None, replace(READ, at=END - MIN), Route.OPEN)
    assert route(opened, health, now=END + 2 * MIN, timing=TIMING) == (opened, Route.QUIET)
    probe = Reading.from_health(
        replace(GROUP, fault=Fault.NOTIFICATION),
        result,
        severity=1,
        impact=frozenset(),
        reconciled=True,
    )
    assert probe.at == END + MIN
    _step(None, probe, Route.OPEN)
    with pytest.raises(ValueError, match="independent_evidence_required"):
        Reading.from_health(
            replace(GROUP, fault=Fault.DUPLICATE),
            result,
            severity=1,
            impact=frozenset(),
            reconciled=True,
        )


def test_mixed_stages_inconsistent_windows_and_ambiguous_evidence_cannot_be_routed() -> None:
    windows = _evaluate([_duty()], []).windows
    for recent in (
        replace(windows.recent, stage=Stage.VISIBILITY),
        replace(windows.recent, as_of=END),
        replace(windows.recent, start=END - MIN),
        replace(windows.recent, unknown=2),
    ):
        with pytest.raises(ValueError, match="inconsistent_cohorts"):
            assess_cohorts(replace(windows, recent=recent), policy=POLICY, notification_probe=True)


def test_out_of_order_pre_deadline_revision_survives_later_receipts_and_conflicting_replay() -> (
    None
):
    duty = _duty()
    first = Finding(duty, 1, duty.deadline - MIN, None)
    timely = Finding(duty, 2, duty.deadline, duty.deadline - MIN)
    late = Finding(duty, 3, END, END)
    items = [first, timely, late]
    windows = _evaluate([duty], items).windows
    assert windows.initial is not None
    assert windows.initial.timely == windows.revised.late == 1
    assert _evaluate([duty], [late, first, timely, first]).windows == windows
    with pytest.raises(ValueError, match="conflicting_revision"):
        _evaluate([duty], [late, first, timely, replace(first, happened=first.known)])
