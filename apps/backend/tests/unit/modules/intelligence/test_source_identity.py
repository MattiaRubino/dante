"""Scoped identity and withdrawal for simulated owners, not a persistent merge service."""

from dataclasses import replace
from itertools import permutations
from uuid import uuid7

import pytest

from dante.modules.memory.contributions import Scope
from dante.modules.memory.source_identity import (
    Card,
    Cut,
    Episode,
    Key,
    Kind,
    Link,
    References,
    Selection,
)

SCOPE = Scope(uuid7(), uuid7(), 3, uuid7())
CUT = Cut(SCOPE, uuid7(), uuid7(), True)
PROOF = uuid7()


def card(label: str, kind: Kind = Kind.PERSON, cut: Cut = CUT) -> Card:
    return Card(cut, Key(kind, uuid7(), uuid7(), uuid7()), uuid7(), (label,))


def edge(a: Card, b: Card, *, same: bool = True) -> Link:
    return Link(a.cut, uuid7(), a.key, b.key, same, frozenset({PROOF}))


def project(cards: tuple[Card, ...], *links: Link, cut: Cut = CUT) -> References:
    return References(
        cut, cards, links, evidence=frozenset({PROOF}), current=lambda view: view == cut, limit=128
    )


@pytest.mark.parametrize("name", ["Luca", "林", "Дима", "علي"])
def test_account_and_role_are_checked_before_candidate_search_and_count(name: str) -> None:
    one, two = card(name), card(name)
    other = replace(CUT, scope=replace(SCOPE, account=uuid7()))
    excluded = (
        card(name, cut=other),
        card(name, cut=replace(CUT, purpose=uuid7())),
        card(name, cut=replace(CUT, scope=replace(SCOPE, person=uuid7()))),
    )
    model = card(name, Kind.MODEL)
    owned = replace(
        card(name, Kind.ITEM), model=model.key, owner=one.key, accessible_to=frozenset({one.key})
    )
    borrowed = replace(
        card(name, Kind.ITEM), model=model.key, owner=two.key, accessible_to=frozenset({one.key})
    )
    visible = (one, two, model, owned, borrowed)
    refs = project((*excluded, *visible))
    matches = refs.candidates(Kind.PERSON, name, limit=2)
    assert matches == project(visible).candidates(Kind.PERSON, name, limit=2)
    assert matches.complete
    assert set(matches.keys) == {one.key, two.key}
    assert refs.candidates(Kind.MODEL, name, limit=1).keys == (model.key,)
    assert set(refs.candidates(Kind.ITEM, name, limit=2).keys) == {owned.key, borrowed.key}
    assert refs.holdings(one.key, ownership=True) == (owned.key,)
    assert set(refs.holdings(one.key, ownership=False)) == {owned.key, borrowed.key}
    assert refs.holdings(two.key, ownership=True) == (borrowed.key,)
    assert not refs.holdings(two.key, ownership=False)
    assert not refs.holdings(excluded[0].key, ownership=False)
    with pytest.raises(ValueError, match="incompatible"):
        project(visible, edge(model, owned))


@pytest.mark.parametrize(("a", "b"), [("José", "Jose"), ("Μελίνα", "Μελινα"), ("Hà", "Ha")])
def test_diacritic_collisions_and_one_page_never_prove_identity(a: str, b: str) -> None:
    first, second = card(a), card(b)
    refs = project((first, second))
    assert refs.candidates(Kind.PERSON, b, limit=2).keys == (second.key, first.key)
    page = refs.candidates(Kind.PERSON, b, limit=1)
    assert page.keys == (second.key,)
    assert not page.complete
    partial = replace(CUT, complete=False)
    incomplete = project((replace(first, cut=partial),), cut=partial)
    assert not incomplete.candidates(Kind.PERSON, b, limit=5).complete
    assert incomplete.bind(frozenset({first.key})) is None
    assert refs.bind(frozenset({first.key, second.key})) is None


def test_single_mention_and_recycled_id_cannot_turn_into_aliases() -> None:
    first, second = card("A"), card("A")
    mention = uuid7()
    choice = Selection(CUT, mention, first.key, first.revision)
    refs = project((first, second))
    assert refs.selected(mention, choice) == first.key
    assert refs.selected(uuid7(), choice) is None
    assert refs.selected(mention, replace(choice, revision=uuid7())) is None
    elsewhere = replace(CUT, scope=replace(SCOPE, work=uuid7()))
    other = project((replace(first, cut=elsewhere), replace(second, cut=elsewhere)), cut=elsewhere)
    assert other.selected(mention, choice) is None
    assert len(other.candidates(Kind.PERSON, "A", limit=4).keys) == 2
    renewed = replace(first, key=replace(first.key, incarnation=uuid7()), revision=uuid7())
    latest = project((renewed, second))
    assert latest.selected(mention, choice) is None
    assert latest.bind(frozenset({first.key})) is None
    with pytest.raises(ValueError, match="incomplete"):
        project((renewed, second), edge(first, second))


@pytest.mark.parametrize("kind", [Kind.PERSON, Kind.WORK, Kind.SESSION])
def test_veto_between_remote_members_blocks_every_union_order(kind: Kind) -> None:
    a, b, c, d = (card(str(i), kind) for i in range(4))
    first, second, last, veto = edge(a, b), edge(b, c), edge(d, c), edge(d, a, same=False)
    for order in permutations((first, second, last, veto)):
        with pytest.raises(ValueError, match="transitive veto"):
            project((d, c, b, a), *order)
    with pytest.raises(ValueError, match="transitive veto"):
        project((a, b, c), first, second, edge(a, c, same=False))
    assert not project((a, b, c, d), first, last, veto).path(a.key, d.key)


def test_removing_a_direct_edge_does_not_remove_an_alternate_explanation() -> None:
    a, b, c = (card(s) for s in ("first", "second", "third"))
    ab, ca, bc = edge(a, b), edge(c, a), edge(b, c)
    nodes = (a, b, c)
    assert project(nodes, ab, ca, bc).path(a.key, b.key) == (a.key, b.key)
    for order in permutations((ca, bc, bc)):
        assert project(nodes, *order).path(a.key, b.key) == (a.key, c.key, b.key)
    split = project(nodes, bc)
    assert not split.path(a.key, b.key)
    assert split.bind(frozenset({a.key})) == frozenset({a.key})
    assert split.bind(frozenset({b.key})) == frozenset({b.key, c.key})
    assert split.bind(frozenset({a.key, b.key})) is None


def test_an_episode_survives_two_views_but_joint_attribution_waits_after_split() -> None:
    a, b = card("Werk", Kind.WORK), card("Opera", Kind.WORK)
    first = Episode(CUT, frozenset({a.key}), uuid7())
    second = Episode(CUT, frozenset({b.key}), uuid7())
    joint = Episode(CUT, frozenset({a.key, b.key}), uuid7())
    combined = project((a, b), edge(a, b))
    rows = (first, second, first)
    assert combined.episode_count(a.key, rows, limit=3) == 2
    stale = replace(second, cut=replace(CUT, revision=uuid7()))
    assert combined.episode_count(a.key, (first, stale), limit=2) is None
    foreign = replace(second, cut=replace(CUT, scope=replace(SCOPE, account=uuid7())))
    assert combined.episode_count(a.key, (first, foreign), limit=1) == 1
    assert combined.episode_count(a.key, (*rows, joint), limit=4) == 3
    split = project((a, b))
    for key in (a.key, b.key):
        assert split.episode_count(key, rows, limit=3) == 1
        assert split.episode_count(key, (*rows, joint), limit=4) is None
    with pytest.raises(ValueError, match="budget"):
        combined.episode_count(a.key, rows, limit=2)


def test_withdrawal_fences_rebuild_and_removes_only_the_unsupported_link() -> None:
    a, b, c = card("A"), card("B"), card("C")
    remaining = uuid7()
    ab = edge(a, b)
    bc = replace(edge(b, c), proofs=frozenset({remaining}))
    live = True
    stale = References(
        CUT,
        (a, b, c),
        (ab, bc),
        evidence=frozenset({PROOF, remaining}),
        current=lambda _: live,
        limit=5,
    )
    assert stale.path(a.key, c.key) == (a.key, b.key, c.key)
    live = False
    with pytest.raises(PermissionError):
        stale.path(a.key, c.key)
    changed = iter([True, False])
    with pytest.raises(PermissionError):
        References(
            CUT,
            (a, b, c),
            (ab, bc),
            evidence=frozenset({PROOF, remaining}),
            current=lambda _: next(changed),
            limit=5,
        )
    for order in ((ab, bc, ab), (bc, ab), (bc,)):
        now = References(
            CUT, (a, b, c), order, evidence=frozenset({remaining}), current=lambda _: True, limit=8
        )
        assert not now.path(a.key, c.key)
        assert now.path(b.key, c.key) == (b.key, c.key)
    with pytest.raises(ValueError, match="conflicting"):
        project((a, b, c), ab, replace(ab, right=c.key))
    with pytest.raises(ValueError, match="veto"):
        project((a, b, c), replace(ab, same=False, proofs=frozenset()))
