"""Producer-simulated links and derived reads bound to an immutable authorized cut."""

import json
from dataclasses import replace
from datetime import UTC, datetime
from itertools import permutations
from uuid import UUID, uuid7

import pytest

from dante.modules.intelligence.application.automation import ROOTS, Cause
from dante.modules.intelligence.application.interpretation import (
    Answer,
    Limits,
    Terminal,
    interpret,
    prepare_view,
)
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.turn_graph import Intake, prepare
from dante.modules.intelligence.contracts.bounded_json import Bounds
from dante.modules.memory.contributions import Scope
from dante.modules.memory.source_derivations import (
    Entry,
    Lineage,
    LocalMeaning,
    Observation,
    Ref,
    Role,
    reject,
)
from dante.modules.memory.source_identity import Cut

CUT = Cut(Scope(uuid7(), uuid7(), 7, uuid7()), uuid7(), uuid7(), True)
TOOL = uuid7()


def entry(role: Role = Role.ORIGINAL, *requires: Entry) -> Entry:
    return Entry(CUT, TOOL, Ref(uuid7(), uuid7()), role, frozenset(r.ref for r in requires))


def graph(*rows: Entry) -> Lineage:
    return Lineage(CUT, rows, current=lambda c: c == CUT, limit=100)


def test_required_groups_alternative_and_copies_survive_only_with_their_own_roots() -> None:
    left, right, other = entry(), entry(), entry()
    together = entry(Role.DERIVED, left, right)
    copy = entry(Role.LINK, together)
    groups = tuple((r.ref, frozenset[Ref]()) for r in (together, copy, other))
    for order in permutations((left, right, other, together, copy)):
        present = graph(*order)
        assert present.supports(groups) == {left.ref.record, right.ref.record, other.ref.record}
        assert present.roots(copy.ref) == {left.ref, right.ref}
        for missing in (left, right):
            remaining = [r for r in order if r != missing]
            assert graph(*remaining).supports(groups) == {other.ref.record}
            assert not graph(*(r for r in remaining if r != other)).supports(groups)
            revised = replace(missing, ref=replace(missing.ref, version=uuid7()))
            assert graph(*remaining, revised).supports(groups) == {other.ref.record}
            assert not graph(*remaining, revised).supports(((other.ref, frozenset({missing.ref})),))


def test_unlink_then_delete_routes_only_own_records_and_never_follows_links() -> None:
    local = entry()
    native = replace(entry(), producer=uuid7())
    first = entry(Role.LINK, native)
    second = entry(Role.LINK, native)
    derived = entry(Role.DERIVED, local, second)
    foreign = replace(entry(Role.LINK, local), producer=uuid7())
    rows = [local, native, second, derived, foreign]
    initial = graph(first, *rows)
    detach = initial.removal(TOOL, link=first.ref)
    assert detach.unlink == {first.ref}
    assert not detach.originals
    remaining = graph(*rows)
    assert remaining.roots(second.ref) == {native.ref}
    for ref in (local.ref, native.ref, foreign.ref, first.ref):
        with pytest.raises(PermissionError):
            remaining.removal(TOOL, link=ref)
    removal = remaining.removal(TOOL)
    assert removal.originals == {local.ref}
    assert removal.unlink == {second.ref}
    assert removal.discard == {derived.ref}
    removed = removal.originals | removal.unlink | removal.discard
    after = graph(*(r for r in rows if r.ref not in removed))
    assert after.roots(native.ref) == {native.ref}
    assert not after.roots(foreign.ref)
    assert after.removal(foreign.producer).unlink == {foreign.ref}


def test_only_admitted_revision_survives_chain_no_self_trigger_across_order_and_withdrawal() -> (
    None
):
    producer = entry()
    timeline = entry(Role.LINK, producer)
    summary = entry(Role.DERIVED, timeline)
    index = entry(Role.LINK, summary)
    estimate = entry(Role.DERIVED, index)
    card = entry(Role.DERIVED, estimate)
    echo = entry(Role.LINK, card)
    chain = (timeline, summary, index, estimate, card, echo)
    corrected = replace(producer, ref=replace(producer.ref, version=uuid7()))
    for order in (chain, tuple(reversed(chain)), chain + chain):
        original = graph(producer, *order)
        for node in chain:
            assert original.roots(node.ref) == {producer.ref}
            assert original.feedback(node.ref) == Cause.DERIVED
        for now in (graph(corrected, *order), graph(*order)):
            for node in chain:
                assert not now.roots(node.ref)
                assert now.feedback(node.ref) not in ROOTS
            assert now.removal(TOOL).unlink == {timeline.ref, index.ref, echo.ref}


def test_mixed_owners_conflicting_revisions_and_dependency_loops_fail_closed() -> None:
    row = entry()
    with pytest.raises(ValueError, match="cyclic"):
        graph(replace(row, role=Role.LINK, requires=frozenset({row.ref})))
    with pytest.raises(ValueError, match="conflicting"):
        graph(row, replace(row, ref=replace(row.ref, version=uuid7())))
    with pytest.raises(PermissionError):
        graph(replace(row, cut=replace(CUT, scope=replace(CUT.scope, person=uuid7()))))
    with pytest.raises(ValueError, match="budget"):
        graph(*([row] * 101))
    checks = iter((True, True, True, False))
    current = Lineage(CUT, (row,), current=lambda _: next(checks), limit=1)
    with pytest.raises(PermissionError):
        current.roots(row.ref)


@pytest.mark.parametrize(
    ("language", "stated", "refusal"),
    [
        ("en", "Amo la fotografia", "Do not infer that I like astrophotography"),
        ("it", "I love sewing", "Non dedurre che mi piace il ricamo"),
    ],
)
def test_semantic_refusal_survives_language_and_model_changes_without_losing_declaration(
    language: str, stated: str, refusal: str
) -> None:
    # The future F04 owner supplies stable topic identities and attests the exact gesture.
    def turn(text: str, locale: str) -> Intake:
        return prepare(
            text,
            owner=CUT.scope.account,
            branch=uuid7(),
            request=uuid7(),
            revision=3,
            accepted=datetime(2026, 1, 1, tzinfo=UTC),
            zone="Europe/Rome",
            locale=locale,
        )

    declaration = turn(stated, "it" if language == "en" else "en")
    direct = replace(entry(), ref=Ref(declaration.key("a", "interest"), uuid7()))
    specialization = uuid7()
    item = replace(entry(Role.DERIVED, direct), inference=specialization)
    before = Lineage(CUT, [direct, item], current=lambda _: True, limit=5, refused=lambda *_: False)
    assert before.roots(item.ref) == {direct.ref}
    assert not graph(direct, item).roots(item.ref)
    reply = turn(refusal, language)
    limits = Limits(Bounds(16384, 10, 1024, 64), 12, 100, 16384, 32000, 4096, 1024, 5000, 100)
    view = prepare_view(reply, Profile.MEMORY, uuid7(), limits, allowed=True)
    data = {
        "profile": "memory_claim_v1",
        "claims": [
            {
                "local": "x",
                "kind": "control",
                "act": "restrict",
                "anchors": [{"segment": "s1", "quote": refusal, "role": "directive"}],
            }
        ],
        "links": [],
    }
    bound = interpret(
        view,
        Answer(view.binding, Terminal.COMPLETE, json.dumps(data).encode()),
        allowed=True,
        current=reply,
        elapsed_ms=1,
    )
    with pytest.raises(PermissionError):
        reject(CUT, item, bound, current=lambda *_: False)
    with pytest.raises(PermissionError):
        reject(CUT, item, bound, current=lambda *_: 1)  # type: ignore[arg-type]
    decision = reject(
        CUT,
        item,
        bound,
        current=lambda c, r, s, t: (c, r, s, t) == (CUT, item.ref, specialization, reply),
    )
    local = LocalMeaning(uuid7(), uuid7(), uuid7())
    proposal = replace(item, inference=local)
    with pytest.raises(PermissionError):
        reject(CUT, proposal, bound, current=lambda *_: True)
    assert (
        reject(
            CUT,
            proposal,
            bound,
            current=lambda c, r, k, t: (c, r, k, t) == (CUT, item.ref, specialization, reply),
            resolve=lambda c, p, m: specialization if (c, p, m) == (CUT, TOOL, local) else None,
        )
        == decision
    )
    assert not decision.applies(
        replace(CUT, scope=replace(CUT.scope, person=uuid7())), specialization
    )
    for generation in range(8, 12):
        fresh = replace(
            CUT, scope=replace(CUT.scope, generation=generation, work=uuid7()), revision=uuid7()
        )
        original = replace(direct, cut=fresh)
        regenerated = replace(
            entry(Role.DERIVED, original), cut=fresh, producer=uuid7(), inference=specialization
        )
        sibling = replace(regenerated, ref=Ref(uuid7(), uuid7()), inference=uuid7())
        index = replace(entry(Role.LINK, regenerated), cut=fresh)
        after = Lineage(
            fresh,
            [index, regenerated, sibling, original],
            current=fresh.__eq__,
            limit=10,
            refused=decision.applies,
        )
        assert not after.roots(regenerated.ref)
        assert not after.roots(index.ref)
        assert after.roots(original.ref) == {original.ref}
        assert after.roots(sibling.ref) == {original.ref}


def test_iterative_dependency_order_against_all_three_vertex_graphs_and_long_chains() -> None:
    from graphlib import CycleError, TopologicalSorter

    from dante.modules.memory.dependencies import dependencies

    for mask in range(512):
        graph = {i: [j for j in range(3) if mask & (1 << (3 * i + j))] for i in range(3)}
        try:
            expected = set(TopologicalSorter(graph).static_order())
        except CycleError:
            with pytest.raises(ValueError, match="cyclic"):
                dependencies(graph)
        else:
            result = dependencies(graph)
            assert set(result) == expected
            assert len(result) == 3
            assert all(result.index(dep) < result.index(i) for i in graph for dep in graph[i])
    chain = {n: [n + 1] for n in range(5000)}
    assert dependencies(chain) == list(reversed(range(5000)))
    chain[4999] = [0]
    with pytest.raises(ValueError, match="cyclic"):
        dependencies(chain)


def test_return_cannot_start_work_even_when_rule_enabled_and_owner_controls_remain_available() -> (
    None
):
    from datetime import timedelta

    from dante.modules.intelligence.application.automation import Budget, History, Rules, assess

    root = entry()
    echo = entry(Role.DERIVED, root)
    lineage = graph(root, echo)
    start = datetime(2026, 1, 1, tzinfo=UTC)
    budget = Budget(1, 0, 1, 1, 1, 1, 1, 1, 1)
    rules = Rules(
        1,
        frozenset({"follow"}),
        (),
        frozenset({(Cause.USER_COMMAND, "follow")}),
        frozenset(),
        budget,
    )
    history = History(
        uuid7(),
        Cause.USER_COMMAND,
        (),
        Budget(0, 0, 0, 0, 0, 0, 0, 0, 0),
        start + timedelta(days=1),
        True,
        True,
    )

    def admit(h: History) -> str:
        return assess(rules, rules, h, "follow", "new", budget, start)

    assert admit(history) == "ELIGIBLE"
    assert admit(replace(history, cause=lineage.feedback(echo.ref))) == "HISTORY_UNSAFE"
    assert admit(replace(history, cause=graph(root).feedback(echo.ref))) == "CAUSE_UNPROVEN"
    exhausted = replace(history, consumed=replace(history.consumed, effects=1))
    assert admit(exhausted) == "LIMIT_EFFECTS"
    assert admit(replace(exhausted, cause=Cause.CONTROL)) == "OWNER_ONLY"
    assert lineage.removal(TOOL).originals == {root.ref}


def test_independent_observations_require_exact_groups_and_owner_attested_slots() -> None:
    measured = Observation(uuid7(), uuid7())
    alternate = replace(measured, slot=uuid7())
    independent = replace(measured, episode=uuid7())
    sources = tuple(replace(entry(), producer=uuid7(), observation=measured) for _ in range(9))
    second = replace(entry(), observation=alternate)
    third = replace(entry(), observation=independent)
    unknown = entry()
    for role in (Role.LINK, Role.DERIVED):
        with pytest.raises(ValueError, match="invalid dependency"):
            replace(entry(role, sources[0]), observation=independent)
    for original in sources:
        indexed = entry(Role.LINK, original)
        translated = entry(Role.DERIVED, indexed)
        group = frozenset({second.ref, unknown.ref})
        options: tuple[tuple[Ref, frozenset[Ref]], ...] = (
            (translated.ref, group),
            (third.ref, frozenset()),
            (unknown.ref, frozenset()),
        )
        rows = (*sources, indexed, translated, second, third, unknown)
        assert graph(*rows).observations(options) == {measured, independent}
        for missing in (original, indexed, translated, second, unknown):
            assert graph(*(e for e in rows if e != missing)).observations(options) == {independent}
        for replacement in (
            replace(unknown.ref, version=uuid7()),
            replace(unknown.ref, record=uuid7()),
        ):
            assert not graph(*rows).observations(((indexed.ref, frozenset({replacement})),))
        all_groups = tuple((item.ref, frozenset[Ref]()) for item in rows)
        assert graph(*rows).observations(all_groups) == {measured, alternate, independent}
        assert len(graph(*rows).supports(all_groups)) == len(sources) + 3


def test_many_views_of_one_proof_traverse_the_shared_closure_only_once() -> None:
    count = 0

    def allowed(cut: Cut) -> bool:
        nonlocal count
        count += 1
        return cut == CUT

    root = replace(entry(), observation=Observation(uuid7(), uuid7()))
    chain = [root]
    for _ in range(2048):
        chain.append(entry(Role.LINK, chain[-1]))
    live = Lineage(CUT, reversed(chain), current=allowed, limit=2 * len(chain))
    groups = tuple((r.ref, frozenset[Ref]()) for r in chain)
    assert live.observations(groups) == {root.observation}
    assert count == 5
    checks = iter((True, True, True, True, False))
    denied = Lineage(CUT, chain, current=lambda _: next(checks), limit=2 * len(chain))
    with pytest.raises(PermissionError, match="stale lineage"):
        denied.observations(groups)


def test_late_refusal_invalidates_even_a_reindexed_copy_before_reuse() -> None:
    direct = replace(entry(), observation=Observation(uuid7(), uuid7()))
    semantic = uuid7()
    first = replace(entry(Role.DERIVED, direct), inference=semantic)
    alias = replace(entry(Role.DERIVED, direct), inference=semantic, producer=uuid7())
    index = entry(Role.LINK, first)
    summary = entry(Role.DERIVED, index, alias)
    denied = False
    rows = (direct, first, alias, index, summary)

    def rebuild() -> Lineage:
        return Lineage(
            CUT, rows, current=CUT.__eq__, limit=20, refused=lambda c, k: denied and k == semantic
        )

    before = rebuild()
    options = ((summary.ref, frozenset[Ref]()),)
    assert before.observations(options) == {direct.observation}
    denied = True
    for use in (
        lambda: before.roots(summary.ref),
        lambda: before.observations(options),
        lambda: before.supports(options),
        lambda: before.feedback(summary.ref),
        lambda: before.admits(index.ref),
    ):
        with pytest.raises(PermissionError):
            use()
    after = rebuild()
    assert after.admits(direct.ref)
    assert not after.observations(options)
    assert after.feedback(summary.ref) == Cause.UNKNOWN
    assert after.removal(TOOL).originals == {direct.ref}


def test_many_aliases_check_one_semantic_permission_per_boundary() -> None:
    root = entry()
    semantic = uuid7()
    aliases = tuple(replace(entry(Role.DERIVED, root), inference=semantic) for _ in range(1024))
    calls = 0

    def refused(cut: Cut, key: UUID) -> bool:
        nonlocal calls
        calls += 1
        assert (cut, key) == (CUT, semantic)
        return False

    indexed = Lineage(CUT, (root, *aliases), current=CUT.__eq__, limit=2049, refused=refused)
    assert calls == 2
    assert indexed.admitted(r.ref for r in aliases) == {r.ref for r in aliases}
    assert calls == 4


def test_only_current_owner_equivalence_may_reuse_local_meanings_across_families() -> None:
    root = entry()
    local = LocalMeaning(uuid7(), uuid7(), uuid7())
    foreign = uuid7()
    blocked, allowed = uuid7(), uuid7()
    known = replace(entry(Role.DERIVED, root), inference=blocked)
    alias = replace(entry(Role.DERIVED, root), inference=local)
    sibling = replace(entry(Role.DERIVED, root), producer=foreign, inference=local)
    newer = replace(entry(Role.DERIVED, root), inference=replace(local, revision=uuid7()))
    index = entry(Role.LINK, alias)
    mixed = entry(Role.DERIVED, index, sibling)
    rows = (root, known, alias, sibling, newer, index, mixed)
    refs = tuple(r.ref for r in rows)
    mapping = {(TOOL, local): blocked, (foreign, local): allowed}

    def resolve(c: Cut, p: UUID, m: LocalMeaning) -> UUID | None:
        assert c == CUT
        return mapping.get((p, m))

    def refused(c: Cut, k: UUID) -> bool:
        assert c == CUT
        assert k in (allowed, blocked)
        return k == blocked

    for order in (rows, rows[::-1]):
        assert Lineage(CUT, order, current=CUT.__eq__, limit=20, refused=refused).admitted(
            refs
        ) == {root.ref}
        view = Lineage(CUT, order, current=CUT.__eq__, limit=20, refused=refused, resolve=resolve)
        assert view.admitted(refs) == {root.ref, sibling.ref}
        assert not view.supports(((sibling.ref, frozenset({index.ref})),))
        mapping[foreign, local] = blocked
        with pytest.raises(PermissionError, match="stale meaning"):
            view.admitted(refs)
        assert Lineage(
            CUT, order, current=CUT.__eq__, limit=20, refused=refused, resolve=resolve
        ).admitted(refs) == {root.ref}
        mapping[foreign, local] = allowed
