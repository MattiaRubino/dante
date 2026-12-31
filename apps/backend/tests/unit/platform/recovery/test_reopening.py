"""Every opening stage is scoped and expires independently."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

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
