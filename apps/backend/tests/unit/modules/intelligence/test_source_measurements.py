"""Owner contract with synthetic field producers. No live Worlds or model."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from itertools import permutations
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.estimates import Span
from dante.modules.memory.contributions import Field, Purpose, Scope, Stage, ToolGrant
from dante.modules.memory.measurements import (
    Collection,
    Criterion,
    Definition,
    Leg,
    Membership,
    Mode,
    Movement,
    Reader,
    Reset,
    Result,
    Sample,
    Snapshot,
    Stock,
    Unit,
    combine,
    evaluate,
)
from dante.modules.memory.open_fields import (
    Binding,
    Calculation,
    Meaning,
    Use,
    calculate,
    configure,
)
from tests.producer_access import admitted

SCOPE = Scope(uuid7(), uuid7(), 3, uuid7())
UNIT = Unit("items", uuid7(), uuid7())
START = datetime(2026, 1, 1, tzinfo=UTC)


def samples(mode: Mode, *values: int, unit: Unit = UNIT) -> tuple[Sample, ...]:
    definition = Definition(
        Field(uuid7(), uuid7(), uuid7(), Stage.PERFORMED, unit.code), mode, unit, uuid7()
    )
    execution = uuid7()
    return tuple(
        Sample(
            definition,
            SCOPE.person,
            execution,
            uuid7(),
            1,
            uuid7(),
            START + timedelta(minutes=i),
            Fraction(n),
        )
        for i, n in enumerate(values)
    )


def snapshot(*rows: Sample) -> Snapshot:
    first = rows[0]
    return Snapshot(
        SCOPE,
        first.definition,
        first.execution,
        uuid7(),
        frozenset((r.ref, r.revision) for r in rows if not r.withdrawn),
    )


def reader(cut: Snapshot, limit: int = 200) -> Reader:
    grant = admitted(SCOPE, frozenset({cut.definition.field}), Purpose.MEASUREMENT)
    return Reader(grant, cut, current=lambda g, c: g == grant and c == cut, limit=limit)


def resolve(cut: Snapshot, *rows: Sample) -> Result:
    request = reader(cut)
    request.add(rows)
    return request.finish()


@pytest.mark.parametrize(
    ("mode", "expected"), [(Mode.POSITION, 80), (Mode.INCREMENT, 120), (Mode.REGISTER, 2)]
)
def test_mode_and_stable_record_identity_control_the_result(mode: Mode, expected: int) -> None:
    first, last = samples(mode, 40, 80)
    if mode == Mode.REGISTER:
        last = replace(last, value=first.value, at=first.at)
    cut = snapshot(first, last)
    result = resolve(cut, last, first, last)
    assert result.amount == expected
    assert len(result.basis) == 2
    assert resolve(cut, first, last) == result
    with pytest.raises(ValueError, match="conflicting"):
        resolve(cut, first, last, replace(last, value=Fraction(5)))
    same_version = replace(cut.definition, mode=Mode.COUNTER)
    with pytest.raises(PermissionError):
        resolve(cut, first, replace(last, definition=same_version))
    goal = replace(cut.definition, field=replace(cut.definition.field, stage=Stage.PLAN))
    with pytest.raises(PermissionError):
        reader(replace(cut, definition=goal))


def test_counter_restart_needs_closed_preceding_reading_even_after_correction() -> None:
    base, high, new = samples(Mode.COUNTER, 90, 105, 4)
    cut = snapshot(base, high, new)
    with pytest.raises(ValueError, match="reset"):
        resolve(cut, base, new, high)
    restarted = replace(new, reset=Reset(high.ref, high.revision, Fraction(0)))
    assert resolve(cut, base, restarted, high).amount == 19
    corrected = replace(high, revision=2, value=Fraction(109))
    next_cut = snapshot(base, corrected, new)
    with pytest.raises(ValueError, match="reset"):
        resolve(next_cut, base, corrected, restarted)
    assert (
        resolve(
            next_cut, base, corrected, replace(restarted, reset=Reset(high.ref, 2, Fraction(2)))
        ).amount
        == 21
    )
    assert resolve(cut, base, high, replace(new, value=Fraction(105))).amount == 15


def test_checklist_coverage_belongs_to_one_execution_only() -> None:
    a, b, c, d = samples(Mode.CHECKLIST, 1, 1, 0, 1)
    original = (a, b, c, replace(d, excluded=True))
    cut = snapshot(*original)
    result = resolve(cut, *original)
    assert result.ratio == (Fraction(2), Fraction(3))
    assert result.amount == Fraction(2, 3)
    execution = uuid7()
    next_run = tuple(replace(r, execution=execution, value=Fraction(0)) for r in original)
    assert resolve(snapshot(*next_run), *next_run).ratio == (Fraction(0), Fraction(3))
    with pytest.raises(PermissionError):
        resolve(cut, *next_run)
    with pytest.raises(ValueError, match="population"):
        resolve(cut, a, b, c)


def test_reordered_sheet_preserves_assignment_while_only_the_edited_repetition_changes() -> None:
    a, b, c = samples(Mode.INCREMENT, 10, 8, 8)
    template = replace(
        a.definition, field=replace(a.definition.field, stage=Stage.PLAN, version=uuid7())
    )
    assignment = uuid7()
    plan = tuple(
        replace(row, definition=template, execution=assignment, ref=uuid7(), value=Fraction(10))
        for row in (a, b, c)
    )
    with pytest.raises(PermissionError):
        reader(snapshot(*plan))
    cut = snapshot(a, b, c)
    original = resolve(cut, a, b, c)
    for order in permutations((a, b, c)):
        assert resolve(cut, *order) == original
    assert original.amount == 26
    updated = replace(b, value=Fraction(9), revision=2)
    corrected = resolve(snapshot(a, updated, c), updated, c, b, a)
    assert corrected.amount == 27
    assert set(corrected.basis) - set(original.basis) == {(b.ref, 2)}
    assert set(original.basis) & set(corrected.basis) == {(a.ref, 1), (c.ref, 1)}
    assert sum(r.value for r in plan if r.value is not None) == 30
    assert {r.ref for r in plan}.isdisjoint(dict(corrected.basis))


def test_conversion_and_threshold_review_preserve_the_measurement_and_previous_verdict() -> None:
    metres = Unit("m", uuid7(), uuid7())
    km = Unit("km", metres.dimension, uuid7(), Fraction(1000))
    (run,) = samples(Mode.INCREMENT, 3200, unit=metres)
    cut = snapshot(run)
    result = resolve(cut, run)
    assert result.convert(km) == Fraction(16, 5)
    assert result.amount == 3200
    assert result.snapshot.definition.unit == metres
    with pytest.raises(ValueError, match="incompatible"):
        result.convert(Unit("kg", uuid7(), uuid7()))
    with pytest.raises(ValueError, match="incompatible"):
        result.convert(Unit("m", uuid7(), uuid7()))
    first = evaluate(result, Criterion(uuid7(), km, Fraction(3)))
    second = evaluate(result, Criterion(uuid7(), km, Fraction(4)))
    assert first.satisfied is True
    assert second.satisfied is False
    assert first.criterion.version != second.criterion.version
    assert first.measurement is second.measurement
    # Owner labels and display order are outside the identity of the source.
    views = {"old name": run, "new name": run}
    assert resolve(cut, *views.values()) == result


def test_missing_denominator_exposes_only_the_comparable_subtotal() -> None:
    x, y, z = samples(Mode.RATIO, 1, 9, 7)
    a, b = replace(x, denominator=Fraction(2)), replace(y, denominator=Fraction(10))
    result = resolve(snapshot(a, b, z), a, b, z, b)
    assert not result.complete
    assert result.missing == {z.ref}
    assert result.ratio == (Fraction(10), Fraction(12))
    assert result.amount == Fraction(5, 6)
    assert evaluate(result, Criterion(uuid7(), UNIT, Fraction(0))).satisfied is None
    assert resolve(snapshot(a, b), b, a).complete
    with pytest.raises(ValueError, match="denominator"):
        replace(z, denominator=Fraction(0))


@pytest.mark.parametrize("n", [1, 3, 7])
def test_total_and_disjoint_parts_support_one_episode_or_block_an_exact_answer(n: int) -> None:
    whole, *raw = samples(Mode.COMPONENTS, n, *([1] * n))
    parts = [replace(p, episode=whole.episode, part=uuid7()) for p in raw]
    cut = snapshot(whole, *parts)
    assert resolve(cut, *parts, whole, whole).amount == n
    other = replace(whole, ref=uuid7(), episode=uuid7())
    assert resolve(snapshot(whole, other, *parts), *parts, whole, other).amount == 2 * n
    extra = replace(parts[0], ref=uuid7(), part=uuid7())
    with pytest.raises(ValueError, match="coverage"):
        resolve(snapshot(whole, *parts, extra), whole, *parts, extra)
    clash = replace(extra, part=parts[0].part, value=Fraction(2))
    with pytest.raises(ValueError, match="slot"):
        resolve(snapshot(whole, *parts, clash), whole, *parts, clash)


def test_replay_and_snapshot_rebuild_converge_and_inconsistent_delivery_invalidates_read() -> None:
    (old,) = samples(Mode.INCREMENT, 8)
    current = replace(old, value=Fraction(9), revision=2)
    cut = snapshot(current)
    assert resolve(snapshot(old), old).amount == 8
    rebuilt = resolve(cut, current)
    assert rebuilt.amount == 9
    with pytest.raises(ValueError, match="population"):
        resolve(cut, old)
    for order in permutations((old, current, current)):
        r = reader(cut)
        for row in order:
            r.add([row])
        assert r.finish() == rebuilt
    for order in permutations((current, old, replace(current, value=Fraction(2)))):
        r = reader(cut)
        with pytest.raises(ValueError, match="conflicting"):
            r.add(order)
        with pytest.raises(ValueError, match="invalidated"):
            r.finish()
    removed = replace(current, revision=3, value=None, withdrawn=True)
    after = snapshot(removed)
    assert resolve(after, removed, old, current) == resolve(after, removed)
    assert not resolve(after, removed, old, current).complete
    with pytest.raises(ValueError, match="population"):
        resolve(after, current)


@pytest.mark.parametrize("at_start", [True, False])
@pytest.mark.parametrize("label", ["Misurazione", "Measurement"])
def test_corrected_source_across_long_replayed_histories(label: str, at_start: bool) -> None:
    first, *background = samples(Mode.INCREMENT, 1, *range(2, 130))
    current = replace(first, revision=2, value=Fraction(7))
    cut = snapshot(*background, current)
    history = [(label, current), (label, first), (label, current)]
    others = [(label, r) for r in reversed(background)]
    records = history + others if at_start else others + history
    pages = reader(cut)
    for offset in range(0, len(records), 5):
        pages.add(row for _, row in records[offset : offset + 5])
    result = pages.finish()
    assert result == resolve(cut, current, *background)
    assert result.amount == sum(range(2, 130)) + 7
    assert len(result.basis) == 129


def test_rights_and_budget_hold_through_consumption() -> None:
    (row,) = samples(Mode.INCREMENT, 1)
    cut = snapshot(row)
    for invalid in (
        replace(row, person=uuid7()),
        replace(row, execution=uuid7()),
        replace(
            row,
            definition=replace(
                row.definition, field=replace(row.definition.field, version=uuid7())
            ),
        ),
    ):
        with pytest.raises(PermissionError):
            resolve(cut, invalid)
    with pytest.raises(ValueError, match="inventory"):
        replace(cut, expected=frozenset({(row.ref, 1), (row.ref, 2)}))
    with pytest.raises(ValueError, match="inventory"):
        replace(cut, expected=frozenset({(row.ref, True)}))
    with pytest.raises(ValueError, match="reset"):
        Reset(row.ref, 0, Fraction(0))
    with pytest.raises(PermissionError):
        reader(replace(cut, scope=replace(SCOPE, generation=4)))
    with pytest.raises(ValueError, match="budget"):
        reader(cut, 1).add((row, row))
    grant = admitted(SCOPE, frozenset({row.definition.field}), Purpose.MEASUREMENT)
    live = True
    request = Reader(grant, cut, current=lambda _grant, _cut: live, limit=1)
    request.add([row])
    live = False
    with pytest.raises(PermissionError):
        request.finish()


def test_exact_disjoint_sources_respect_definition_change_and_combined_permission() -> None:
    metres = Unit("m", uuid7(), uuid7())
    km = Unit("km", metres.dimension, uuid7(), Fraction(1000))
    (a,) = samples(Mode.INCREMENT, 800, unit=metres)
    (other,) = samples(Mode.INCREMENT, 1, unit=km)
    b = replace(
        other,
        definition=replace(other.definition, semantic=a.definition.semantic),
        value=Fraction(6, 5),
    )
    left = resolve(snapshot(a), a)
    right = resolve(snapshot(b), b)
    with pytest.raises(ValueError, match="incompatible"):
        left.convert(replace(metres, scale=Fraction(2)))

    def authorize(issued: ToolGrant, items: tuple[Result, ...], target: Unit) -> bool:
        return (
            issued.scope == SCOPE
            and issued.fields == frozenset(i.snapshot.definition.field for i in items)
            and len(items) == 2
            and target == km
        )

    joint = admitted(SCOPE, left.grant.fields | right.grant.fields, Purpose.MEASUREMENT)
    with pytest.raises(PermissionError):
        combine(
            SCOPE,
            (left, right),
            km,
            allowed=lambda *_: pytest.fail("missing joint permission"),
            limit=2,
        )
    total = combine(SCOPE, (left, right), km, joint=joint, allowed=authorize, limit=2)
    assert total.grant == joint
    assert total.amount == 2
    assert total.sources[0].amount == 800
    assert total.sources[1].amount == Fraction(6, 5)
    assert combine(SCOPE, (right, left), km, joint=joint, allowed=authorize, limit=2).amount == 2
    goal = replace(
        b.definition, field=replace(b.definition.field, stage=Stage.PLAN, version=uuid7())
    )
    with pytest.raises(PermissionError):
        reader(snapshot(replace(b, definition=goal, value=Fraction(2))))
    with pytest.raises(PermissionError):
        resolve(snapshot(b), b, replace(b, ref=uuid7(), definition=goal, value=Fraction(2)))
    previous = replace(
        a,
        definition=replace(
            a.definition, mode=Mode.POSITION, field=replace(a.definition.field, version=uuid7())
        ),
    )
    with pytest.raises(ValueError, match="incompatible"):
        combine(
            SCOPE,
            (replace(left, basis=((a.ref, 2),)), right),
            km,
            joint=joint,
            allowed=authorize,
            limit=2,
        )
    for wrong in (previous, other):
        with pytest.raises(ValueError, match="incompatible"):
            combine(
                SCOPE,
                (resolve(snapshot(wrong), wrong), right),
                km,
                joint=admitted(
                    SCOPE,
                    frozenset({wrong.definition.field, b.definition.field}),
                    Purpose.MEASUREMENT,
                ),
                allowed=authorize,
                limit=2,
            )
    decisions = iter([True, False])
    with pytest.raises(PermissionError, match="withdrawn"):
        combine(SCOPE, (left, right), km, joint=joint, allowed=lambda *_: next(decisions), limit=2)
    with pytest.raises(ValueError, match="budget"):
        combine(SCOPE, (left, right), km, joint=joint, allowed=authorize, limit=1)


def test_overlapping_aggregates_need_disaggregation_and_current_shared_revision() -> None:
    a, b, c = samples(Mode.INCREMENT, 4, 8, 2)

    def group(*rows: Sample, details: bool = True) -> Result:
        r = reader(snapshot(*rows))
        r.add(rows)
        return r.finish(details=details)

    def total(*groups: Result) -> Fraction:
        return combine(SCOPE, groups, UNIT, allowed=lambda *_: True, limit=10).amount

    with pytest.raises(ValueError, match="missing details"):
        total(group(a, b, details=False), group(b, c, details=False))
    different_scale = replace(UNIT, scale=Fraction(100))
    modified = replace(b, definition=replace(b.definition, unit=different_scale))
    with pytest.raises(ValueError, match="incompatible measurement"):
        total(group(a), group(modified))
    reconstructed = group(a, b, c)
    assert reconstructed.amount == 14
    assert total(group(a, b), group(b, c)) == reconstructed.amount
    incremental = reader(snapshot(a, b))
    incremental.add([b, a])
    incremental.add([b, a, b])
    assert total(incremental.finish(details=True), group(c, b, c)) == reconstructed.amount
    assert total(group(b, c), group(b, a)) == 14
    assert total(group(a, b), group(replace(b, ref=uuid7()), c)) == 14
    with pytest.raises(ValueError, match="conflicting root"):
        total(group(a, b), group(replace(b, revision=2), c))
    with pytest.raises(ValueError, match="conflicting episode"):
        total(group(a, b), group(replace(b, ref=uuid7(), value=Fraction(3)), c))


def test_collection_counts_only_attested_transitions_per_item_across_memberships() -> None:
    (base,) = samples(Mode.INCREMENT, 1)
    definition = replace(base.definition, mode=Mode.COLLECTION)
    item, entry = uuid7(), uuid7()
    first = replace(
        base, definition=definition, value=None, membership=Membership(item, entry, False)
    )
    copy = replace(first, ref=uuid7(), membership=Membership(item, uuid7(), False))

    def projection(*rows: Sample) -> Collection:
        r = reader(snapshot(*rows))
        r.add(reversed(rows))
        r.add(rows)
        return r.collection()

    empty = projection(first, first, copy)
    assert (empty.items, empty.memberships, empty.completions) == (1, 2, 0)
    done = replace(first, ref=uuid7(), episode=uuid7(), membership=Membership(item, entry, True))
    duplicate = replace(done, ref=uuid7(), membership=Membership(item, uuid7(), True))
    single = projection(first, copy, done, done, duplicate)
    assert (single.items, single.memberships, single.completions) == (1, 3, 1)
    repeat = replace(done, ref=uuid7(), episode=uuid7())
    multiple = projection(first, copy, done, repeat)
    assert (multiple.items, multiple.memberships, multiple.completions) == (1, 2, 2)
    other = replace(done, ref=uuid7(), membership=Membership(uuid7(), uuid7(), True))
    with pytest.raises(ValueError, match="completion"):
        projection(done, other)
    with pytest.raises(ValueError, match="membership"):
        projection(first, replace(other, membership=Membership(uuid7(), entry, False)))
    assert projection(first, replace(other, episode=uuid7())).items == 2


@pytest.mark.parametrize(("initial", "moved", "used"), [(8, 2, 1), (307, 13, 5), (21, 15, 15)])
def test_stock_transfers_do_not_establish_consumption_or_explain_inventory_drift(
    initial: int, moved: int, used: int
) -> None:
    a, b, out, incoming, use, census = samples(Mode.INCREMENT, initial, 0, -moved, moved, -used, 0)
    definition = replace(a.definition, mode=Mode.STOCK)
    left, right = uuid7(), uuid7()
    a = replace(a, definition=definition, leg=Leg(left, Movement.INVENTORY))
    b = replace(b, definition=definition, leg=Leg(right, Movement.INVENTORY))
    out = replace(out, definition=definition, leg=Leg(left, Movement.TRANSFER))
    incoming = replace(
        incoming,
        definition=definition,
        leg=Leg(right, Movement.TRANSFER),
        episode=out.episode,
        at=out.at,
    )
    use = replace(use, definition=definition, leg=Leg(right, Movement.CONSUMPTION))
    census = replace(
        census,
        definition=definition,
        leg=Leg(right, Movement.INVENTORY),
        value=Fraction(moved - used + 3),
    )

    def stock(*rows: Sample) -> Stock:
        r = reader(snapshot(*rows))
        r.add(reversed(rows))
        r.add(rows)
        return r.stock()

    transfer = stock(b, a, out, incoming)
    assert dict(transfer.balances) == {left: initial - moved, right: moved}
    assert transfer.total == initial
    assert transfer.consumed == 0
    after = stock(a, b, out, incoming, use, use)
    assert after.total == initial - used
    assert after.consumed == used
    latest = stock(a, b, out, incoming, use, census)
    assert latest.total == initial - used + 3
    assert latest.consumed == used
    assert latest.discrepancies == ((census.ref, Fraction(3)),)
    adjusted = replace(census, leg=Leg(right, Movement.ADJUSTMENT), value=Fraction(-1, 2))
    received = replace(use, leg=Leg(right, Movement.RECEIPT), value=Fraction(1, 3))
    assert stock(a, b, out, incoming, received, adjusted).total == initial - Fraction(1, 6)
    with pytest.raises(ValueError, match="unbalanced"):
        stock(a, b, out)
    with pytest.raises(ValueError, match="unbalanced"):
        stock(a, b, out, replace(incoming, value=Fraction(moved + 1)))
    with pytest.raises(ValueError, match="leg"):
        stock(a, b, out, replace(incoming, leg=Leg(left, Movement.TRANSFER)))
    with pytest.raises(ValueError, match="inventory"):
        stock(a, out, incoming)
    with pytest.raises(ValueError, match="ambiguous"):
        stock(a, b, out, incoming, use, replace(census, at=use.at))


def test_typed_calculation_rechecks_each_source_and_never_uses_partial_values() -> None:
    first, second = samples(Mode.INCREMENT, 40, 70)
    other = replace(second, execution=uuid7())
    meaning = Meaning(
        first.definition.semantic,
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        frozenset({Use.SUMMARY}),
        dependencies=frozenset({first.definition.field}),
        formula=uuid7(),
    )
    grant = admitted(SCOPE, meaning.dependencies, Purpose.MEASUREMENT)
    rule = Criterion(uuid7(), UNIT, Fraction(110))
    f = Calculation(
        uuid7(),
        meaning,
        (snapshot(first), snapshot(other)),
        Span(START, START + timedelta(days=1)),
        UNIT,
        configure(
            meaning, (Binding(first.definition.field, uuid7()),), rule, nodes=3, edges=2, depth=3
        ),
        rule,
    )
    pages = ((first, first), (other,))

    def run(
        formula: Calculation = f, depth: int = 4, limit: int = 3, revoke: int = 0, expire: int = 0
    ) -> Fraction:
        calls = 0

        def current(g: ToolGrant, c: Calculation) -> bool:
            nonlocal calls
            calls += 1
            return g == grant and c == formula and calls != revoke

        result = calculate(
            formula,
            grant,
            pages,
            current=current,
            contributions=limit,
            nodes=4,
            edges=3,
            depth=depth,
            clock=lambda: 100 if calls + 1 == expire else 99,
            deadline_ns=100,
        )
        assert result.meets
        assert result.basis == (((first.ref, 1),), ((other.ref, 1),))
        return result.amount

    assert run() == 110
    for step in range(1, 11):
        with pytest.raises(PermissionError):
            run(revoke=step)
        with pytest.raises(TimeoutError):
            run(expire=step)
    with pytest.raises(ValueError, match="budget"):
        run(depth=3)
    with pytest.raises(ValueError, match="budget"):
        run(limit=2)
    for wrong in (
        replace(f, window=Span(START, other.at)),
        replace(f, output=replace(UNIT, scale=Fraction(50)), criterion=None),
        replace(f, meaning=replace(meaning, concept=uuid7())),
        replace(f, inputs=(snapshot(first), snapshot(other, replace(other, ref=uuid7())))),
        replace(
            f,
            inputs=(replace(snapshot(first), scope=replace(SCOPE, generation=4)), snapshot(other)),
        ),
        replace(f, meaning=replace(meaning, losses=frozenset({uuid7()}))),
    ):
        with pytest.raises(
            ValueError,
            match=r"invalid calculation|outside calculation window|incomplete population",
        ):
            run(wrong)
    with pytest.raises(ValueError, match="conflicting calculation inputs"):
        run(replace(f, inputs=(snapshot(first), snapshot(second))))
    with pytest.raises(PermissionError, match="unrelated measurement"):
        run(replace(f, inputs=(snapshot(first), snapshot(replace(other, execution=uuid7())))))


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        (Mode.RATIO, Fraction(10, 12)),
        (Mode.POSITION, Fraction(9)),
        (Mode.REGISTER, Fraction(2)),
        (Mode.INCREMENT, Fraction(10)),
    ],
)
def test_one_native_operator_never_sums_positions_or_averages_ratios(
    mode: Mode, expected: Fraction
) -> None:
    a, b = samples(mode, 1, 9)
    if mode is Mode.RATIO:
        a, b = replace(a, denominator=Fraction(2)), replace(b, denominator=Fraction(10))
    meaning = Meaning(
        a.definition.semantic,
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        frozenset({Use.SUMMARY}),
        dependencies=frozenset({a.definition.field}),
        formula=uuid7(),
    )
    f = Calculation(
        uuid7(),
        meaning,
        (snapshot(a, b),),
        Span(START, START + timedelta(days=1)),
        UNIT,
        configure(
            meaning, (Binding(a.definition.field, uuid7()),), None, nodes=2, edges=1, depth=2
        ),
    )

    def value(last: Sample) -> Fraction:
        return calculate(
            f,
            admitted(SCOPE, meaning.dependencies, Purpose.MEASUREMENT),
            ((last, a),),
            current=lambda *_: True,
            contributions=2,
            nodes=2,
            edges=1,
            depth=2,
            clock=lambda: 0,
            deadline_ns=1,
        ).amount

    assert value(b) == expected
    if mode is Mode.RATIO:
        with pytest.raises(ValueError, match="incomplete"):
            value(replace(b, denominator=None))


def test_execution_recompiles_the_authorized_alias_graph_under_current_budgets() -> None:
    (a,) = samples(Mode.INCREMENT, 8)
    (b,) = samples(Mode.INCREMENT, 2)
    b = replace(b, definition=replace(b.definition, semantic=a.definition.semantic))
    fields = frozenset({a.definition.field, b.definition.field})
    m = Meaning(
        a.definition.semantic,
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        uuid7(),
        frozenset({Use.SUMMARY}),
        dependencies=fields,
        formula=uuid7(),
    )
    rule = Criterion(uuid7(), UNIT, Fraction(11))
    left = Binding(a.definition.field, uuid7(), (uuid7(), uuid7()))
    right = Binding(b.definition.field, uuid7(), (uuid7(),))
    plan = configure(m, (left, right), rule, nodes=7, edges=6, depth=5)
    assert plan.steps == (m.formula, rule.version)
    f = Calculation(
        uuid7(),
        m,
        (snapshot(a), snapshot(b)),
        Span(START, START + timedelta(days=1)),
        UNIT,
        plan,
        rule,
    )
    grant = admitted(SCOPE, fields, Purpose.MEASUREMENT)

    def run(candidate: Calculation, n: int = 8, e: int = 7, d: int = 6) -> Fraction:
        value = calculate(
            candidate,
            grant,
            ((a,), (b,)),
            current=lambda g, c: g == grant and c == f,
            contributions=2,
            nodes=n,
            edges=e,
            depth=d,
            clock=lambda: 1,
            deadline_ns=2,
        )
        assert value.meets is False
        return value.amount

    assert run(f) == 10
    for budgets in ((7, 7, 6), (8, 6, 6), (8, 7, 5)):
        with pytest.raises(ValueError, match=r"graph budget|graph depth"):
            run(f, *budgets)
    with pytest.raises(ValueError, match="invalid calculation plan"):
        run(replace(f, program=replace(plan, steps=plan.steps[::-1])))
    with pytest.raises(PermissionError, match="withdrawn"):
        run(replace(f, program=replace(plan, bindings=(replace(left, aliases=(uuid7(),)), right))))
    for wrong in (
        replace(right, node=left.node),
        replace(right, aliases=left.aliases),
        replace(right, field=left.field),
        replace(right, aliases=(rule.version,)),
    ):
        with pytest.raises(ValueError, match=r"conflicting|invalid calculation graph|unresolved"):
            configure(m, (left, wrong), rule, nodes=10, edges=10, depth=10)


def test_measurement_permission_is_specific_and_positive_through_delivery() -> None:
    (row,) = samples(Mode.INCREMENT, 42)
    cut = snapshot(row)
    grant = admitted(SCOPE, frozenset({row.definition.field}), Purpose.MEASUREMENT)
    for purpose in Purpose:
        if purpose is Purpose.MEASUREMENT:
            continue
        with pytest.raises(PermissionError):
            Reader(
                replace(grant, purpose=purpose),
                cut,
                current=lambda *_: pytest.fail("unrelated grant"),
                limit=1,
            )

    def deliver(step: int) -> None:
        from typing import cast

        # A dynamically supplied reader can return a truthy non-boolean.
        decisions = iter([True] * step + [cast(bool, 1)])
        request = Reader(grant, cut, current=lambda *_: next(decisions), limit=1)
        request.add([row])
        request.finish()

    for step in range(3):
        with pytest.raises(PermissionError):
            deliver(step)


@pytest.mark.parametrize("at_delivery", [False, True])
def test_combination_requires_explicit_joint_permission(at_delivery: bool) -> None:
    from typing import cast

    row, other = samples(Mode.INCREMENT, 1, 3)
    left, right = resolve(snapshot(row), row), resolve(snapshot(other), other)
    decisions = iter(([True] if at_delivery else []) + [cast(bool, 1)])
    with pytest.raises(PermissionError):
        combine(SCOPE, (left, right), UNIT, allowed=lambda *_: next(decisions), limit=2)


@pytest.mark.parametrize("stage", ["page", "delivery", "conflict", "complete"])
def test_buffered_measurements_are_discarded_at_termination(stage: str) -> None:
    (row,) = samples(Mode.INCREMENT, 3)
    cut = snapshot(row)
    grant = admitted(SCOPE, frozenset({row.definition.field}), Purpose.MEASUREMENT)
    active = True
    request = Reader(grant, cut, current=lambda *_: active, limit=2)
    request.add((row,))
    if stage == "complete":
        assert request.finish().amount == 3
    elif stage == "conflict":
        with pytest.raises(ValueError, match="conflicting"):
            request.add((replace(row, value=Fraction(17)),))
    else:
        active = False
        if stage == "delivery":
            with pytest.raises(PermissionError):
                request.finish()
        else:
            with pytest.raises(PermissionError):
                request.add((row,))
    assert not request._seen
    assert not request._latest
    active = True
    with pytest.raises(ValueError, match="invalidated"):
        request.finish()


def test_policy_is_bound_to_the_exact_inputs_and_combination_before_read() -> None:
    from itertools import product

    from dante.modules.memory.contributions import ClassifiedField, Family, Treatment

    (a,) = samples(Mode.INCREMENT, 1)
    (b,) = samples(Mode.INCREMENT, 2)
    left, right = a.definition.field, b.definition.field
    grant = admitted(SCOPE, frozenset({left, right}), Purpose.MEASUREMENT)
    policy = grant.policy
    with pytest.raises(PermissionError):
        Reader(
            grant, snapshot(a), current=lambda *_: pytest.fail("unnecessary second input"), limit=1
        )
    for first, second in product(Family, repeat=2):
        one = ClassifiedField(left, first, Treatment.LOCAL)
        two = ClassifiedField(right, second, Treatment.LOCAL)
        local = replace(policy, inputs=frozenset({one, two}))
        assert replace(grant, policy=local).active(Purpose.MEASUREMENT)
        for restricted in (Treatment.DENY, Treatment.HEALTH):
            for decision in (
                replace(local, combined=restricted),
                replace(local, inputs=frozenset({one, replace(two, treatment=restricted)})),
                replace(local, inputs=frozenset({replace(one, treatment=restricted), two})),
            ):
                assert not replace(grant, policy=decision).active(Purpose.MEASUREMENT)
    for wrong in (
        replace(policy, scope=replace(SCOPE, generation=SCOPE.generation + 1)),
        replace(policy, scope=replace(SCOPE, account=uuid7())),
        replace(policy, scope=replace(SCOPE, work=uuid7())),
        replace(policy, scope=replace(SCOPE, person=uuid7())),
        replace(policy, recipient=uuid7()),
        replace(policy, purpose=Purpose.PROJECTION),
        replace(policy, inputs=frozenset()),
        replace(policy, expires=START.replace(tzinfo=None)),
        replace(policy, combined=Treatment.DENY),
    ):
        with pytest.raises(PermissionError):
            Reader(
                replace(grant, policy=wrong),
                snapshot(a),
                current=lambda *_: pytest.fail("unclassified access"),
                limit=1,
            )


def test_policy_expiry_during_final_check_discards_the_measurement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.memory import contributions as c

    (a,) = samples(Mode.INCREMENT, 1)
    grant = admitted(SCOPE, frozenset({a.definition.field}), Purpose.MEASUREMENT)
    clock = grant.policy.expires - timedelta(microseconds=1)
    monkeypatch.setattr(c, "_now", lambda: clock)
    remaining = 4

    def current(issued: ToolGrant, cut: Snapshot) -> bool:
        nonlocal clock, remaining
        remaining -= 1
        if not remaining:
            clock = issued.policy.expires
        return issued == grant and cut == snapshot_cut

    snapshot_cut = snapshot(a)
    request = Reader(grant, snapshot_cut, current=current, limit=1)
    request.add([a])
    with pytest.raises(PermissionError, match="withdrawn"):
        request.finish()
    assert remaining == 0
    assert not request._latest
    assert not request._seen
