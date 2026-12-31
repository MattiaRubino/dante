"""Every opening stage is scoped and expires independently."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid7

import pytest

from dante.platform.recovery.incident import Failure, FailureKind
from dante.platform.recovery.reopening import (
    REQUIRED,
    Decision,
    Dependency,
    Opening,
    Phase,
    Release,
    Target,
)

AT = datetime(2027, 1, 1, tzinfo=UTC)
END = AT + timedelta(minutes=1)


def chain() -> Release:
    target = Target(uuid7(), uuid7(), uuid7(), uuid7(), 3, 7, uuid7(), 5)
    issuer = uuid7()
    decisions: list[Decision] = []
    for phase in REQUIRED:
        decisions.append(
            Decision(
                target,
                issuer,
                phase,
                uuid7(),
                decisions[-1].proof if decisions else None,
                AT,
                END,
                REQUIRED[phase],
            )
        )
    return Release(target, issuer, tuple(decisions))


def test_every_missing_fact_and_expired_step_closes_the_dependent_suffix() -> None:
    lane = chain()
    assert lane.phase(AT - timedelta.resolution) is Phase.CLOSED
    assert lane.phase(AT) is Phase.OPERATIONAL
    assert lane.phase(END) is Phase.CLOSED
    for i, decision in enumerate(lane.decisions):
        before = lane.decisions[:i]
        after = lane.decisions[i + 1 :]
        for fact in decision.verified:
            partial = replace(decision, verified=decision.verified - {fact})
            assert replace(lane, decisions=(*before, partial, *after)).phase(AT) == Phase(i)
        short = replace(decision, until=AT + timedelta.resolution)
        assert replace(lane, decisions=(*before, short, *after)).phase(short.until) == Phase(i)
        for broken in (
            replace(decision, authority=uuid7()),
            replace(decision, previous=uuid7()),
            replace(decision, target=chain().target),
        ):
            with pytest.raises(ValueError, match="invalid_opening_chain"):
                replace(lane, decisions=(*before, broken, *after))


def test_dependency_regression_is_local_only_with_proven_separation() -> None:
    a, b, c, d = chain(), chain(), chain(), chain()
    limited = replace(a, decisions=a.decisions[:2])
    need_read = Dependency(a.target, Phase.READABLE, Phase.NATIVE)
    need_native = Dependency(b.target, Phase.NATIVE, Phase.OPERATIONAL)
    graph = Opening(((d, ()), (c, (need_native,)), (b, (need_read,)), (limited, ())), True)
    assert graph.permits(b.target, b.authority, AT, Phase.READABLE)
    assert not graph.permits(b.target, b.authority, AT, Phase.NATIVE)
    assert graph.permits(c.target, c.authority, AT, Phase.RECONCILING)
    assert not graph.permits(c.target, c.authority, AT, Phase.OPERATIONAL)
    assert graph.permits(d.target, d.authority, AT, Phase.OPERATIONAL)
    assert not replace(graph, separation_proven=False).permits(
        d.target, d.authority, AT, Phase.READABLE
    )
    assert not graph.permits(d.target, uuid7(), AT, Phase.PROTECTED)
    cycle = Opening(((b, (need_read,)), (a, (need_native,))), True)
    assert not cycle.permits(a.target, a.authority, AT, Phase.ISOLATED)
    assert not Opening(((c, (need_native,)),), True).permits(
        c.target, c.authority, AT, Phase.OPERATIONAL
    )
    with pytest.raises(ValueError, match="invalid_opening"):
        Opening(((a, ()), (a, ())), True)


def test_failure_classification_bounds_uncertainty_and_only_restricts_current_releases() -> None:
    a, b, c = chain(), chain(), chain()
    dependency = Dependency(a.target, Phase.OPERATIONAL, Phase.NATIVE)
    graph = Opening(((b, (dependency,)), (a, ()), (c, ())), True)
    healthy = AT - timedelta(hours=5)
    signal = Failure(
        signal=uuid7(),
        source=uuid7(),
        detected=AT,
        first_anomaly=AT - timedelta(minutes=10),
        last_healthy=healthy,
        onset_known=False,
        affected=frozenset({a.target}),
        trusted=True,
        exclusive=True,
        continuous=True,
        restored=False,
        dependency=False,
        possible_output=False,
    )
    assert signal.earliest_impact == healthy
    assert replace(signal, onset_known=True).earliest_impact == signal.first_anomaly
    assert replace(signal, last_healthy=None).earliest_impact is None
    assert signal.kind is FailureKind.PROCESS
    assert signal.contain(graph) is graph
    for doubtful in (False, None):
        for loss in (
            replace(signal, exclusive=doubtful),
            replace(signal, continuous=doubtful),
            replace(signal, restored=True if doubtful is False else None),
        ):
            assert loss.kind is FailureKind.DIVERGENCE
            untrusted = replace(loss, trusted=doubtful)
            assert untrusted.kind is FailureKind.COMPROMISE
            for blocker in (loss, untrusted):
                restricted = blocker.contain(graph)
                assert not restricted.permits(a.target, a.authority, AT, Phase.ISOLATED)
                assert restricted.permits(b.target, b.authority, AT, Phase.READABLE)
                assert not restricted.permits(b.target, b.authority, AT, Phase.NATIVE)
                assert restricted.permits(c.target, c.authority, AT, Phase.OPERATIONAL)
                assert signal.contain(restricted) == restricted

    for uncertain in (True, None):
        outage = replace(signal, dependency=uncertain)
        assert outage.kind is FailureKind.DEPENDENCY
        for report in (outage, replace(signal, possible_output=uncertain)):
            limited = report.contain(graph)
            assert limited.permits(a.target, a.authority, AT, Phase.RECONCILING)
            assert not limited.permits(a.target, a.authority, AT, Phase.OPERATIONAL)
            assert not limited.permits(b.target, b.authority, AT, Phase.NATIVE)
            assert limited.permits(c.target, c.authority, AT, Phase.OPERATIONAL)
            assert report.contain(limited) == limited

    wrong = replace(a.target, generation=a.target.generation + 1)
    for blocked in (
        replace(signal, affected=None).contain(graph),
        replace(signal, affected=frozenset({a.target, wrong})).contain(graph),
        signal.contain(replace(graph, separation_proven=False)),
    ):
        assert all(not release.decisions for release, _ in blocked.lanes)
    with pytest.raises(ValueError, match="invalid_failure_evidence"):
        replace(signal, affected=frozenset())
    with pytest.raises(ValueError, match="invalid_failure_evidence"):
        replace(signal, exclusive=cast(bool, 1))
    with pytest.raises(ValueError, match="invalid_incident_time"):
        replace(signal, first_anomaly=AT.replace(tzinfo=None))
    with pytest.raises(ValueError, match="invalid_impact_interval"):
        replace(signal, last_healthy=AT)
    with pytest.raises(ValueError, match="invalid_impact_interval"):
        replace(signal, first_anomaly=END)
