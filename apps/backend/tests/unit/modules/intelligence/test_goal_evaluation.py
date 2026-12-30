"""Goal decisions on independently qualified, synthetic owner snapshots."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from itertools import pairwise, product
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.criteria import Bounds, Verdict
from dante.modules.intelligence.application.estimates import Cohort, Span
from dante.modules.intelligence.application.goal_evaluation import (
    Correspondence,
    Criterion,
    IntervalProof,
    Proof,
    Range,
    Requirement,
    Review,
    Rubric,
    acceptance,
    count,
    maintenance,
    prerequisites,
    progress,
    resolve,
)

DAY = timedelta(days=1)
START = datetime(2028, 2, 1, tzinfo=UTC)
END = START + 29 * DAY
POP = Cohort(uuid7(), uuid7(), uuid7(), uuid7(), uuid7(), "UTC", Span(START, END))
RULE = Criterion(
    uuid7(),
    POP.subject,
    uuid7(),
    START,
    START,
    POP.family,
    "completion",
    uuid7(),
    uuid7(),
    Range(Fraction(7), None),
)


def test_historical_revision_obeys_both_effective_time_and_knowledge_cut() -> None:
    later = replace(
        RULE,
        revision=uuid7(),
        received=START + 9 * DAY,
        effective=END,
        target=Range(Fraction(5), None),
    )
    history = (later, RULE, later)
    original = resolve(RULE.goal, POP, END, history)
    simulation = resolve(RULE.goal, POP, END, history, simulate=later.revision)
    assert original.rule == RULE
    assert not original.simulation
    assert simulation.rule == later
    assert simulation.simulation
    ids = tuple(uuid7() for _ in range(6))
    facts = tuple(
        Proof(POP, RULE.authority, k, 1, START, START, True, RULE.goal, RULE.unit) for k in ids
    )
    assert count(original, frozenset(ids), facts).verdict == Verdict.NO
    hypothetical = count(simulation, frozenset(ids), facts)
    assert hypothetical.verdict == Verdict.YES
    with pytest.raises(ValueError, match="acceptance"):
        acceptance(hypothetical, hypothetical, RULE.acceptor, True)
    future = replace(POP, revision=uuid7(), window=Span(END, END + 31 * DAY))
    assert resolve(RULE.goal, future, END, history).rule == later
    with pytest.raises(ValueError, match="unknown simulation"):
        resolve(RULE.goal, POP, START, history, simulate=later.revision)
    for invalid in (
        replace(later, effective=START),
        replace(later, effective=START + DAY),
        replace(later, revision=RULE.revision),
        replace(later, subject=uuid7()),
        replace(later, goal=uuid7()),
    ):
        with pytest.raises(ValueError, match=r"criterion|separate|ambiguous"):
            resolve(RULE.goal, POP, END, (RULE, invalid))


@pytest.mark.parametrize("required", [1, 6, 7, 8, 11])
def test_request_only_the_decisive_owner_attestation_and_reopen_on_correction(
    required: int,
) -> None:
    rule = replace(RULE, target=Range(Fraction(required), None))
    basis = resolve(rule.goal, POP, END, (rule,))
    ids = tuple(uuid7() for _ in range(8))
    inventory = frozenset(ids)
    proofs = tuple(
        Proof(POP, rule.authority, k, 1, START, START, i != 6, rule.goal, rule.unit)
        for i, k in enumerate(ids)
    )
    personal = replace(proofs[-1], authority=uuid7())
    first = count(basis, inventory, (*proofs[:-1], personal, proofs[0]))
    assert first.measure == Bounds(Fraction(6), Fraction(7))
    assert first.request == ((rule.authority, frozenset({ids[-1]})) if required == 7 else None)
    assert first.verdict == (
        Verdict.YES if required <= 6 else Verdict.UNKNOWN if required == 7 else Verdict.NO
    )
    assert first.accepted is None
    final = count(basis, inventory, proofs)
    assert final.verdict == (Verdict.YES if required <= 7 else Verdict.NO)
    assert acceptance(final, final, rule.acceptor, True).accepted
    with pytest.raises(ValueError, match="acceptance"):
        acceptance(final, final, uuid7(), True)
    withdrawn = replace(proofs[-1], outcome=None, revision=2, received=END)
    updated = count(basis, inventory, (withdrawn, *proofs))
    assert updated.measure == first.measure
    assert updated.accepted is None
    with pytest.raises(ValueError, match="acceptance"):
        acceptance(updated, final, rule.acceptor, True)
    with pytest.raises(ValueError, match="conflicting"):
        count(basis, inventory, (*proofs, replace(proofs[-1], outcome=False)))
    with pytest.raises(ValueError, match="unrelated"):
        count(basis, inventory, (replace(proofs[0], cohort=replace(POP, subject=uuid7())),))
    opened = count(replace(basis, known=END - DAY), inventory, (*proofs, withdrawn))
    assert not opened.closed
    assert opened.verdict != Verdict.NO
    if required > len(ids):
        assert count(replace(basis, known=END - DAY), inventory, proofs[:-1]).request is None
    for unrelated in (replace(proofs[0], goal=uuid7()), replace(proofs[0], unit="minutes")):
        with pytest.raises(ValueError, match="unrelated opportunity"):
            count(basis, inventory, (unrelated,))


def test_discrete_and_open_bounds_never_invent_an_attainable_value() -> None:
    for left, right in product((False, True), repeat=2):
        for lo, hi in product(range(4), repeat=2):
            if hi < lo:
                continue
            bounds = Bounds(
                Fraction(lo), Fraction(hi), frozenset(Fraction(i) for i in range(lo, hi + 1))
            )
            for threshold in (Fraction(0), Fraction(1, 2), Fraction(2), Fraction(7, 3)):
                target = Range(threshold, threshold + Fraction(1, 2), left, right)
                possible = [
                    (threshold <= i if left else threshold < i)
                    and (
                        i <= threshold + Fraction(1, 2) if right else i < threshold + Fraction(1, 2)
                    )
                    for i in range(lo, hi + 1)
                ]
                assert target.any_count(lo, hi) == any(possible)
                assert target.decide(bounds) == (
                    Verdict.YES
                    if all(possible)
                    else Verdict.UNKNOWN
                    if any(possible)
                    else Verdict.NO
                )
    assert Range(Fraction(3), None, False).decide(Bounds(Fraction(3), None)) == Verdict.UNKNOWN
    with pytest.raises(ValueError, match=r"invalid range"):
        Range(Fraction(1), Fraction(1), False)


@pytest.mark.parametrize("duration", [23, 24, 25, 72])
def test_no_interpolation_between_samples_or_double_credit_for_overlap(duration: int) -> None:
    end = START + timedelta(hours=duration)
    pop = replace(POP, window=Span(START, end))
    rule = replace(RULE, target=Range(Fraction(-1), Fraction(2), True, False), unit="temperature")
    basis = resolve(rule.goal, pop, end, (rule,))
    mid = START + (end - START) / 2
    fact = IntervalProof(
        pop, rule.authority, end, Span(START, mid), Fraction(0), rule.goal, rule.unit
    )
    points = tuple(replace(fact, span=Span(k, k)) for k in (START, mid, end))
    assert maintenance(basis, points).verdict == Verdict.UNKNOWN
    extra = replace(fact, span=Span(mid, end))
    for other in (
        replace(extra, authority=uuid7()),
        replace(extra, received=end + DAY),
        replace(extra, span=Span(mid + timedelta(microseconds=1), end)),
    ):
        assert maintenance(basis, (fact, fact, other)).verdict == Verdict.UNKNOWN
    full = maintenance(basis, (extra, fact, fact, *points))
    assert full.verdict == Verdict.YES
    with pytest.raises(ValueError, match="incompatible measurement"):
        maintenance(basis, (replace(fact, unit="meters"),))
    assert full.covered == full.required == duration * 60
    assert maintenance(basis, (fact, replace(extra, value=Fraction(2)))).verdict == Verdict.NO
    assert maintenance(basis, (replace(points[0], value=Fraction(2)),)).verdict == Verdict.NO


def test_optional_success_does_not_replace_mandatory_or_circular_work() -> None:
    root, optional, a, b, mandatory, unused = (uuid7() for _ in range(6))
    rules = (
        Requirement(root, frozenset((mandatory, optional)), "all"),
        Requirement(optional, frozenset((a, b)), "any"),
    )
    for left, right in product(Verdict, repeat=2):
        results = {a: left, b: right, unused: Verdict.YES}
        assert prerequisites(root, rules, results) != Verdict.YES
        results[mandatory] = Verdict.YES
        assert prerequisites(root, rules, results) == (
            Verdict.YES
            if Verdict.YES in (left, right)
            else Verdict.NO
            if left == right == Verdict.NO
            else Verdict.UNKNOWN
        )
    with pytest.raises(ValueError, match="cyclic"):
        prerequisites(
            root, (*rules, Requirement(mandatory, frozenset({root}), "all")), {a: Verdict.YES}
        )
    chain = tuple(uuid7() for _ in range(1500))
    assert (
        prerequisites(
            chain[0],
            tuple(Requirement(x, frozenset({y}), "all") for x, y in pairwise(chain)),
            {chain[-1]: Verdict.YES},
        )
        == Verdict.YES
    )


def test_practice_and_skill_have_separate_evidence_requirements() -> None:
    levels = (uuid7(), uuid7(), uuid7())
    scale = Rubric(uuid7(), uuid7(), uuid7(), uuid7(), levels)
    before = Review(POP.subject, uuid7(), scale, levels[1], Fraction(42), POP.window)
    after = replace(
        before, practice_minutes=Fraction(58), window=Span(END, END + 29 * DAY), level=levels[2]
    )
    for other in (
        replace(scale, difficulty=uuid7()),
        replace(scale, scale=uuid7()),
        replace(scale, revision=uuid7()),
        replace(scale, assessor=uuid7()),
        replace(scale, levels=None),
    ):
        comparison = progress(before, replace(after, rubric=other))
        assert comparison.practice_change == 16
        assert comparison.level is None
    for level, direction in zip(levels, ("lower", "same", "higher"), strict=True):
        assert progress(before, replace(after, level=level)).level == direction
    with pytest.raises(ValueError, match=r"incompatible reviews"):
        progress(before, replace(after, subject=uuid7()))


@pytest.mark.parametrize("target", [0, 2, 7, 11])
def test_residual_keeps_only_reachable_progress_after_saturation(target: int) -> None:
    for size in range(1, 8):
        domain = frozenset(Fraction(i * 5, 3) for i in range(size))
        progress = Bounds(min(domain), max(domain), domain)
        result = progress.remaining(Fraction(target), additional=False)
        expected = frozenset(max(Fraction(), target - v) for v in domain)
        assert result.possible == expected
        for n in range(target * 3 + 1):
            value = Fraction(n, 3)
            assert (result.within(value, value) != Verdict.NO) == (value in expected)
        assert progress.remaining(Fraction(target), additional=True) == Bounds(
            Fraction(target), Fraction(target)
        )


def test_maintenance_normalizes_only_approved_versions_before_comparison() -> None:
    from dante.modules.memory.measurements import Unit

    dimension = uuid7()
    canonical = Unit("base", dimension, uuid7(), Fraction(5, 3))
    smaller = Unit("sensor", dimension, uuid7(), Fraction(2, 7))
    rule = replace(
        RULE,
        unit=canonical.code,
        units=(smaller, canonical),
        target=Range(Fraction(3, 7), Fraction(6, 7), True, False),
    )
    basis = resolve(rule.goal, POP, END, (rule,))
    fact = IntervalProof(
        POP,
        rule.authority,
        END,
        POP.window,
        Fraction(5, 2),
        rule.goal,
        smaller.code,
        unit_version=smaller.version,
    )
    assert maintenance(basis, (fact,)).verdict == Verdict.YES
    assert maintenance(basis, (replace(fact, value=Fraction(5)),)).verdict == Verdict.NO
    epsilon = Fraction(1, 10**70)
    assert maintenance(basis, (replace(fact, value=5 - epsilon),)).verdict == Verdict.YES
    assert (
        maintenance(basis, (replace(fact, value=Fraction(5, 2) - epsilon),)).verdict == Verdict.NO
    )
    for invalid in (
        replace(fact, unit_version=None),
        replace(fact, unit_version=uuid7()),
        replace(fact, unit=canonical.code),
        replace(fact, goal=uuid7()),
    ):
        with pytest.raises(ValueError, match="measurement"):
            maintenance(basis, (invalid,))
    for invalid_unit in (
        replace(smaller, dimension=uuid7()),
        replace(smaller, version=canonical.version),
        replace(smaller, code=canonical.code),
    ):
        with pytest.raises(ValueError, match="unit"):
            replace(rule, units=(canonical, invalid_unit))
    assert fact.value == Fraction(5, 2)


def test_replacement_is_bound_to_an_exact_live_owner_correspondence() -> None:
    old = replace(POP, revision=uuid7(), method=uuid7())
    basis = resolve(RULE.goal, POP, END, (RULE,))
    previous = resolve(RULE.goal, old, END, (RULE,))
    refs = tuple(uuid7() for _ in range(10))
    new = tuple(uuid7() for _ in range(8))
    inventory = frozenset(new)
    facts = tuple(
        Proof(old, RULE.authority, k, 1, START, START, i != 6, RULE.goal, RULE.unit)
        for i, k in enumerate(refs)
    )
    original = count(previous, frozenset(refs), facts)
    mapping = Correspondence(basis, old, uuid7(), END, tuple(zip(refs[:8], new, strict=True)))
    linked = count(basis, inventory, facts[:7], correspondence=mapping)
    assert linked.measure == Bounds(Fraction(6), Fraction(7))
    assert linked.request == (RULE.authority, frozenset({new[-1]}))
    assert linked.missing == frozenset({new[-1]})
    assert all(p.cohort == old for p in linked.evidence)
    assert (
        count(basis, inventory, (*reversed(facts[:7]), facts[0]), correspondence=mapping) == linked
    )
    complete = count(basis, inventory, facts[:8], correspondence=mapping)
    assert complete.verdict == Verdict.YES
    assert acceptance(complete, complete, RULE.acceptor, True).accepted
    new_map = replace(mapping, revision=uuid7())
    revised = count(basis, inventory, facts[:8], correspondence=new_map)
    with pytest.raises(ValueError, match="acceptance"):
        acceptance(revised, complete, RULE.acceptor, True)
    correction = replace(facts[7], outcome=None, revision=2, received=END)
    assert (
        count(basis, inventory, (*facts[:8], correction), correspondence=mapping).request
        == linked.request
    )
    assert (
        count(
            basis,
            inventory,
            (*facts[:8], replace(correction, outcome=False)),
            correspondence=mapping,
        ).verdict
        == Verdict.NO
    )
    assert original.measure == Bounds(Fraction(9), Fraction(9))
    assert count(basis, inventory, ()).missing == inventory
    current = replace(facts[7], cohort=POP, ref=new[-1])
    partial = replace(mapping, links=mapping.links[:-1])
    assert (
        count(basis, inventory, (*facts[:7], current), correspondence=partial).verdict
        == Verdict.YES
    )
    for bad in (
        facts,
        (*facts[:8], current),
        (replace(facts[0], cohort=replace(old, revision=uuid7())),),
    ):
        with pytest.raises(ValueError, match="unrelated opportunity"):
            count(basis, inventory, bad, correspondence=mapping)
    with pytest.raises(ValueError, match="correspondence"):
        count(basis, inventory | {refs[0]}, facts[:7], correspondence=mapping)
    # Reordering the same certified pairs never changes the decision.
    assert (
        count(
            basis,
            inventory,
            facts[:8],
            correspondence=replace(mapping, links=tuple(reversed(mapping.links))),
        )
        == complete
    )
    for mutation in (
        {"source": replace(old, subject=uuid7())},
        {"source": replace(old, family=uuid7())},
        {"source": POP},
        {"received": END + DAY},
        {"basis": previous},
        {"links": (*mapping.links, (refs[-1], new[0]))},
        {"links": (*mapping.links, (refs[0], uuid7()))},
        {"links": ((refs[0], uuid7()),)},
        {"links": ()},
    ):
        with pytest.raises(ValueError, match="correspondence"):
            count(basis, inventory, facts[:7], correspondence=replace(mapping, **mutation))


@pytest.mark.parametrize("size", [1, 2, 5, 17])
def test_mixed_criteria_population_preserves_each_successor_under_permutation(size: int) -> None:
    old = replace(POP, revision=uuid7(), method=uuid7(), regime=uuid7())
    basis = resolve(RULE.goal, POP, END, (RULE,))
    source = tuple(uuid7() for _ in range(size))
    live = tuple(uuid7() for _ in range(size))
    inventory = frozenset(live)
    facts = tuple(
        Proof(old, RULE.authority, k, 1, START, START, i % 3 == 0, RULE.goal, RULE.unit)
        for i, k in enumerate(source)
    )
    for offset in range(size):
        pairs = tuple((key, live[(i + offset) % size]) for i, key in enumerate(source))
        mapping = Correspondence(basis, old, uuid7(), END, pairs)
        missing = offset % size
        observed = tuple(p for i, p in enumerate(facts) if i != missing)
        total = sum(p.outcome is True for p in observed)
        updated = count(basis, inventory, observed + observed[::-1], correspondence=mapping)
        assert updated.measure == Bounds(Fraction(total), Fraction(total + 1))
        assert updated.missing == frozenset({pairs[missing][1]})
        assert updated == count(basis, inventory, tuple(reversed(observed)), correspondence=mapping)
        untrusted = replace(facts[missing], authority=uuid7())
        late = replace(facts[missing], received=END + DAY)
        assert (
            count(basis, inventory, (*observed, untrusted, late), correspondence=mapping) == updated
        )
