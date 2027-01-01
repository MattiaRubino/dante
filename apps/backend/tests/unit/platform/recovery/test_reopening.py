"""Every opening stage is scoped and expires independently."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import uuid7

import pytest

from dante.platform.recovery.cutover import (
    Barrier,
    Boundary,
    Cutover,
    Exclusion,
    Promotion,
    Transition,
)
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


def test_common_opening_satisfies_every_dependency_after_reducing_all_phases() -> None:
    a, b, limit = chain(), chain(), chain()
    for before in tuple(Phase)[1:]:
        for required in tuple(Phase)[1:]:
            edge = Dependency(a.target, required, before)
            for phase in Phase:
                cut = replace(limit, decisions=limit.decisions[:phase])
                lanes = ((a, ()), (b, (edge,)), (cut, ()))
                # Independent oracle: enumerate candidate common phases, highest first.
                best = next(
                    p for p in reversed(Phase) if p <= phase and (p < before or p >= required)
                )
                for ordering in (lanes, lanes[::-1]):
                    shared = Opening(ordering, False)
                    for release, _ in lanes:
                        for requested in tuple(Phase)[1:]:
                            assert shared.permits(
                                release.target, release.authority, AT, requested
                            ) is (requested <= best)
                    split = Opening(ordering, True)
                    assert split.permits(b.target, b.authority, AT, Phase.OPERATIONAL)


def test_common_floor_propagates_through_multiple_thresholds() -> None:
    first, second, third = chain(), chain(), chain()
    read = Dependency(first.target, Phase.NATIVE, Phase.READABLE)
    work = Dependency(second.target, Phase.OPERATIONAL, Phase.NATIVE)
    last = replace(chain(), decisions=())
    # A fourth independent capability can only reconcile. This removes
    # native authority, which also removes the right to read.
    fourth = chain()
    cap = replace(fourth, decisions=fourth.decisions[: Phase.RECONCILING])
    lanes = ((first, ()), (second, (read,)), (third, (work,)), (cap, ()))
    for ordering in (lanes, lanes[::-1]):
        shared = Opening(ordering, False)
        assert shared.permits(third.target, third.authority, AT, Phase.PROTECTED)
        assert not shared.permits(third.target, third.authority, AT, Phase.READABLE)
        stopped = Opening((*ordering, (last, ())), False)
        assert not stopped.permits(first.target, first.authority, AT, Phase.ISOLATED)


def test_competing_live_grants_close_only_the_conflicting_scope_and_its_dependents() -> None:
    base, dependent, separate = chain(), chain(), chain()
    scope = base.target
    for target in (
        replace(scope, history=uuid7()),
        replace(scope, generation=scope.generation + 1),
        replace(scope, epoch=scope.epoch + 1),
        replace(scope, revision=scope.revision + 1),
        replace(scope, pool=uuid7(), generation=scope.generation + 1),
    ):
        other = chain()
        later = AT + timedelta(seconds=2)
        peer = replace(
            other,
            target=target,
            decisions=tuple(replace(d, target=target, observed=later) for d in other.decisions),
        )
        need = Dependency(base.target, Phase.ISOLATED, Phase.READABLE)
        lanes = ((base, ()), (peer, ()), (dependent, (need,)), (separate, ()))
        for ordering in (lanes, lanes[::-1]):
            split = Opening(ordering, True)
            assert split.permits(scope, base.authority, AT, Phase.OPERATIONAL)
            for grant in (base, peer):
                assert not split.permits(grant.target, grant.authority, later, Phase.ISOLATED)
            assert not split.permits(dependent.target, dependent.authority, later, Phase.READABLE)
            assert split.permits(separate.target, separate.authority, later, Phase.OPERATIONAL)
            assert not replace(split, separation_proven=False).permits(
                separate.target, separate.authority, later, Phase.ISOLATED
            )
        outage = Failure(
            signal=uuid7(),
            source=uuid7(),
            detected=later,
            first_anomaly=later,
            last_healthy=AT,
            onset_known=True,
            affected=frozenset({target}),
            trusted=True,
            exclusive=False,
            continuous=True,
            restored=False,
            dependency=False,
            possible_output=False,
        )
        restricted = outage.contain(Opening(lanes, True))
        assert not restricted.permits(scope, base.authority, later, Phase.ISOLATED)


def test_separate_pools_on_one_generation_keep_their_own_revisions() -> None:
    base = chain()
    for other in (
        replace(base.target, capability=uuid7(), history=uuid7()),
        replace(base.target, account=uuid7(), history=uuid7()),
        replace(base.target, person=uuid7(), history=uuid7()),
        replace(base.target, pool=uuid7(), revision=base.target.revision + 1),
    ):
        release = chain()
        peer = replace(
            release,
            target=other,
            decisions=tuple(replace(d, target=other) for d in release.decisions),
        )
        graph = Opening(((base, ()), (peer, ())), True)
        for lane in (base, peer):
            assert graph.permits(lane.target, lane.authority, AT, Phase.OPERATIONAL)


def test_primary_promotion_needs_every_current_barrier_even_with_only_one_visible_grant() -> None:
    release = chain()
    target = release.target
    old = replace(target, history=uuid7(), epoch=target.epoch - 1, generation=target.generation - 1)
    change = Transition(uuid7(), release.authority, old, target, release.decisions[0].proof)
    points = tuple(Barrier(kind, uuid7(), uuid7()) for kind in (*Boundary, Boundary.EGRESS))
    gate = Cutover(change, frozenset(points))
    opening = Opening(((release, ()),), True)
    observations = tuple(Exclusion(change, point, AT, END, True, True) for point in points)
    assert opening.permits(target, release.authority, AT, Phase.ISOLATED)
    assert gate.permits(target, opening, observations, AT, Phase.ISOLATED)
    for former in (
        old,
        replace(target, generation=old.generation),
        replace(target, pool=uuid7()),
        replace(target, epoch=old.epoch),
        replace(target, revision=old.revision + 1),
        replace(target, history=old.history),
    ):
        assert not gate.permits(former, opening, observations, AT, Phase.ISOLATED)
    assert gate.permits(target, opening, observations[::-1], AT, Phase.OPERATIONAL)
    assert not gate.permits(target, opening, None, AT, Phase.ISOLATED)
    for i, proof in enumerate(observations):
        others = observations[:i] + observations[i + 1 :]
        assert not gate.permits(target, opening, others, AT, Phase.ISOLATED)
        for invalid in (
            others[0],
            replace(proof, barrier=replace(proof.barrier, issuer=uuid7())),
            replace(proof, barrier=replace(proof.barrier, endpoint=uuid7())),
            replace(proof, transition=replace(change, incident=uuid7())),
            replace(proof, transition=replace(change, operator=uuid7())),
            replace(proof, transition=replace(change, predecessor=replace(old, pool=uuid7()))),
            replace(proof, transition=replace(change, successor=replace(target, revision=99))),
            replace(proof, transition=replace(change, isolation_proof=uuid7())),
            replace(proof, admission_blocked=False),
            replace(proof, sessions_fenced=False),
            replace(proof, until=AT + timedelta(seconds=1)),
            replace(proof, observed=AT + timedelta(seconds=1)),
        ):
            assert not gate.permits(
                target, opening, (*others, invalid), AT + timedelta(seconds=1), Phase.ISOLATED
            )
    wrong = replace(release, decisions=(replace(release.decisions[0], proof=uuid7()),))
    assert not gate.permits(target, Opening(((wrong, ()),), True), observations, AT, Phase.ISOLATED)
    dependent = Opening(((release, (Dependency(old, Phase.READABLE, Phase.ISOLATED),)),), True)
    assert not gate.permits(target, dependent, observations, AT, Phase.ISOLATED)
    previous = replace(
        release, target=old, decisions=tuple(replace(d, target=old) for d in release.decisions)
    )
    assert not gate.permits(
        target, Opening(((release, ()), (previous, ())), True), observations, AT, Phase.ISOLATED
    )
    for kind in Boundary:
        with pytest.raises(ValueError, match="invalid_barrier_inventory"):
            Cutover(change, frozenset(p for p in points if p.boundary != kind))
    with pytest.raises(ValueError, match="invalid_barrier_inventory"):
        replace(gate, required=gate.required | {replace(points[0], issuer=uuid7())})
    for invalid_target in (
        replace(old, generation=target.generation),
        replace(old, epoch=target.epoch),
        replace(old, epoch=target.epoch + 1),
        replace(old, account=uuid7()),
        replace(old, person=uuid7()),
        replace(old, capability=uuid7()),
    ):
        with pytest.raises(ValueError, match="invalid_primary_transition"):
            replace(change, predecessor=invalid_target)
    for clocks in (
        (AT, AT),
        (END, AT),
        (AT.replace(tzinfo=None), END),
        (AT, END.replace(tzinfo=None)),
    ):
        with pytest.raises(ValueError, match="invalid_exclusion_time"):
            Exclusion(change, points[0], *clocks, True, True)
    with pytest.raises(ValueError, match="invalid_exclusion"):
        replace(observations[0], sessions_fenced=cast(bool, 1))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("event", "expected"),
    [
        ("blocked", Promotion.BLOCKED),
        ("before_disconnect", Promotion.BLOCKED),
        ("after_disconnect", Promotion.CONTAIN),
        ("lost", Promotion.UNCERTAIN),
        ("unrelated", Promotion.UNCERTAIN),
        ("timeout", Promotion.UNCERTAIN),
        ("expired", Promotion.CONTAIN),
        ("rollback", Promotion.CONTAIN),
        ("withdrawn", Promotion.CONTAIN),
        ("detached", Promotion.CONTAIN),
        ("stable", Promotion.ISOLATED),
    ],
)
async def test_cutover_never_repeats_a_command_after_uncertainty_or_loss_of_isolation(
    event: str, expected: Promotion
) -> None:
    lane = chain()
    target = lane.target
    transition = Transition(
        uuid7(),
        lane.authority,
        replace(target, generation=target.generation - 1),
        target,
        lane.decisions[0].proof,
    )
    points = frozenset(Barrier(kind, uuid7(), uuid7()) for kind in Boundary)
    control = Cutover(transition, points)
    graph = Opening(((lane, ()),), False)
    evidence = tuple(Exclusion(transition, point, AT, END, True, True) for point in points)
    current: tuple[Opening, tuple[Exclusion, ...]] | None = (
        None if event == "blocked" else (graph, evidence)
    )
    now = AT + timedelta(seconds=5)
    attempts: list[Transition] = []

    async def perform(command: Transition) -> Transition | None:
        nonlocal current, now
        attempts.append(command)
        if event == "timeout":
            raise TimeoutError
        if event == "lost":
            return None
        if event == "unrelated":
            return replace(command, incident=uuid7())
        if event == "withdrawn":
            current = (graph, evidence[:-1])
        if event == "detached":
            current = None
        if event == "expired":
            now = END
        if event == "rollback":
            now = AT
        return command

    def read() -> tuple[Opening, tuple[Exclusion, ...]] | None:
        if event == "before_disconnect" or (attempts and event == "after_disconnect"):
            raise ConnectionError
        return current

    assert await control.promote(read, lambda: now, perform) is expected
    assert attempts == ([] if expected is Promotion.BLOCKED else [transition])
