"""Synthetic turns exercise graph order, invalidation and cross-rule safety without IO."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from dante.modules.chat.ask import parse_ask
from dante.modules.intelligence.application.automation import (
    CLOSED,
    Budget,
    Cause,
    History,
    Node,
    Progress,
    Rules,
    assess,
    may_revisit,
)
from dante.modules.intelligence.application.dispatch import Coverage
from dante.modules.intelligence.application.intent import coverage
from dante.modules.intelligence.application.timeline_intent import parse
from dante.modules.intelligence.application.turn_graph import (
    ClauseGraph,
    DisplayAck,
    Intake,
    Link,
    Mode,
    Part,
    PresentedView,
    ReferenceState,
    Relation,
    RevisionState,
    State,
    ordinal,
    prepare,
    resolve_reference,
    revise,
    revisit,
)
from dante.modules.intelligence.application.turn_policy import Scope, home_plan, partition

NOW = datetime(2027, 1, 14, 11, tzinfo=UTC)


def make(text: str, lang: str = "it", *, external: bool = False) -> Intake:
    return prepare(
        text,
        request=uuid4(),
        owner=uuid4(),
        branch=uuid4(),
        revision=1,
        accepted=NOW,
        zone="Europe/Rome",
        locale=lang,
        external=external,
    )


@pytest.mark.parametrize(
    ("text", "lang", "goal"),
    [
        ("Agenda domani", "it", "read"),
        ("What do I have today?", "en", "read"),
        ("Sposta Inglese domani alle 11", "it", "propose"),
        ("Move English tomorrow at 11", "en", "propose"),
        ("Simula di spostare Inglese domani alle 11", "it", "simulate"),
        ("Preview move English tomorrow at 11", "en", "simulate"),
    ],
)
def test_native_equivalence_for_fully_covered_requests(text: str, lang: str, goal: str) -> None:
    t = make(text, lang)
    new = home_plan(t, lambda q, d: parse_ask(q, d, None), quoted=False)
    assert new.route == goal
    old = parse(text, NOW.date())
    if goal == "read":
        assert new.reading == parse_ask(text, NOW.date(), None)
        assert new.reading
    else:
        assert old
        assert old.simulate == (goal == "simulate")


@pytest.mark.parametrize(
    "text",
    [
        "Spiegami cosa fa questo comando «Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi. Non spostare niente.»",
        "Non controllare il calendario. Mostrami come chiederesti un avviso.",
        "Explain this: “Move English today at 11.”",
        "Marco ha detto «Sposta la riunione oggi alle 11».",
    ],
)
def test_examples_bypass_native_matching(text: str) -> None:
    t = make(text)
    assert t.text == text
    assert (
        home_plan(t, lambda *_: pytest.fail("private matching"), quoted=False).route == "discussion"
    )
    assert coverage(text, "it", quoted=False) is Coverage.DIALOGUE


def test_segment_identity_and_provenance() -> None:
    text = "Sposta la lezione alle 11.30.  Invia una copia!"
    t = make(text, external=True)
    assert t.text == text
    assert len(t.segments) == 2
    assert all(s.mode is Mode.EXTERNAL and text[s.start :].startswith(s.text) for s in t.segments)
    assert partition(t, Scope()).graph.parts[0].state is State.INFORMATION_ONLY
    assert t.key("a", "read") != replace(t, branch=uuid4()).key("a", "read")
    assert t.key("a", "read") == replace(t, revision=2).key("a", "read")


def test_atomic_contraction_preserves_independent_acyclic_work_and_internal_dependencies() -> None:
    t = make("A. B. C. D.")
    parts = tuple(
        Part(t.key(s.ref, "read"), (s.ref,), "read", State.READY, "covered", 1) for s in t.segments
    )
    a, b, c, d = (p.ref for p in parts)
    together = Link(a, b, Relation.TOGETHER)
    grouping = frozenset({frozenset({a, b})})
    plan = ClauseGraph(
        t, parts, (together, Link(b, a, Relation.REQUIRES), Link(a, c, Relation.REQUIRES))
    )
    assert plan.ordered() == ((d,),)
    assert plan.ordered(atomic=grouping) == ((b, a), (d,), (c,))
    for extra in [
        Link(a, b, Relation.REQUIRES),
        Link(c, b, Relation.REQUIRES),
        Link(a, b, Relation.EXCLUDES),
    ]:
        assert replace(plan, links=(*plan.links, extra)).ordered(atomic=grouping) == ((d,),)
    for extra in [
        Link(a, a, Relation.REQUIRES),
        Link(a, uuid4(), Relation.REQUIRES),
        Link(a, c, Relation.WHEN),
    ]:
        with pytest.raises(ValueError, match="invalid_link"):
            replace(plan, links=(extra,))
    assert revise(plan, frozenset({b}), 2).state is RevisionState.CONFLICT
    assert (
        revise(plan, frozenset({b}), 1, uncertain=frozenset({c})).state is RevisionState.RECONCILE
    )
    assert revise(plan, frozenset({b}), 1, terminal=frozenset({a})).state is RevisionState.TERMINAL
    revised = revise(plan, frozenset({b}), 1)
    assert revised.invalidated == {a, b, c}
    assert revised.graph.parts[3] is parts[3]
    assert all(p.revision == 2 and p.state is State.NEEDS_INPUT for p in revised.graph.parts[:3])
    assert plan.parts[0].revision == 1


def test_second_requires_current_authorized_display_order_and_material_basis() -> None:
    a, b, c = uuid4(), uuid4(), uuid4()
    view = PresentedView(
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        1,
        uuid4(),
        NOW + timedelta(seconds=30),
        (a, b, c),
    )
    ack = DisplayAck(view, (b, c))
    allowed = frozenset({a, b, c})
    assert ordinal(view, (ack, ack), 2, NOW, permitted=allowed) == c
    for other in (
        replace(view, revision=2),
        replace(view, basis=uuid4()),
        replace(view, session=uuid4()),
        replace(view, branch=uuid4()),
        replace(view, audience=uuid4()),
    ):
        assert ordinal(other, (ack,), 2, NOW, permitted=allowed) is None
    for seen in [(), (ack, DisplayAck(view, (a, b))), (DisplayAck(view, (c, b)),)]:
        assert ordinal(view, seen, 2, NOW, permitted=allowed) is None
    assert ordinal(view, (ack,), 2, view.expires, permitted=allowed) is None
    assert ordinal(view, (ack,), 2, NOW, permitted=frozenset({b})) is None


def test_finite_rules_and_restriction_of_running_paths() -> None:
    cap = Budget(3, 2, 4, 8, 2, 2, 3, 200, 100)
    root = uuid4()
    rules = Rules(
        1,
        frozenset("ABCD"),
        (("oldA", "A"),),
        frozenset({(Cause.USER_COMMAND, "A")}),
        frozenset({("A", "done", "B"), ("B", "done", "C")}),
        cap,
    )
    a = Node(root, uuid4(), None, "A", "command")
    chain = History(
        root,
        Cause.USER_COMMAND,
        (a,),
        Budget(1, 0, 1, 1, 0, 0, 0, 0, 0),
        NOW + timedelta(seconds=5),
        True,
        True,
    )
    extra = Budget(1, 1, 1, 1, 0, 0, 0, 0, 0)
    assert assess(rules, rules, chain, "B", "done", extra, NOW) == "ELIGIBLE"
    empty = replace(chain, chain=(), consumed=CLOSED.maximum)
    first = replace(extra, children=0)
    assert assess(CLOSED, CLOSED, empty, "A", "command", first, NOW) == "EDGE_DENIED"
    assert assess(rules, rules, empty, "oldA", "command", first, NOW) == "ELIGIBLE"
    assert (
        assess(
            rules,
            rules,
            replace(chain, consumed=replace(chain.consumed, nodes=0)),
            "B",
            "done",
            extra,
            NOW,
        )
        == "HISTORY_UNSAFE"
    )
    assert (
        assess(rules, rules, replace(empty, cause=Cause.DERIVED), "A", "command", first, NOW)
        == "HISTORY_UNSAFE"
    )
    assert assess(rules, rules, chain, "oldA", "done", extra, NOW) == "RULE_REENTRY"
    assert assess(rules, rules, chain, "B", "done", extra, chain.deadline) == "DEADLINE"
    assert (
        assess(rules, rules, replace(chain, proven=False), "B", "done", extra, NOW)
        == "CAUSE_UNPROVEN"
    )
    assert (
        assess(rules, rules, replace(chain, cause=Cause.CONTINUATION), "B", "done", extra, NOW)
        == "OWNER_ONLY"
    )
    assert (
        assess(
            rules,
            rules,
            replace(chain, chain=(replace(a, parent=uuid4()),)),
            "B",
            "done",
            extra,
            NOW,
        )
        == "HISTORY_UNSAFE"
    )
    assert (
        assess(
            rules,
            replace(rules, revision=2, maximum=replace(cap, nodes=1)),
            chain,
            "B",
            "done",
            extra,
            NOW,
        )
        == "LIMIT_NODES"
    )
    assert (
        assess(rules, replace(CLOSED, revision=2), chain, "B", "done", extra, NOW) == "EDGE_DENIED"
    )
    for bad in [
        ("C", "done", "A"),
        ("C", "done", "oldA"),
        ("B", "done", "A"),
        ("A", "done", "A"),
        ("A", "done", "missing"),
    ]:
        with pytest.raises(ValueError, match=r"invalid_edge|rule_cycle"):
            replace(rules, edges=rules.edges | {bad})
    with pytest.raises(ValueError, match="ambiguous_rule"):
        replace(rules, aliases=(("alias", "A"), ("alias", "B")))
    step = Progress(a.ref, 1, "duration", uuid4(), "missing")
    args = {"maximum": 2, "remaining_ms": 2, "remaining_cost": 0}
    assert not may_revisit(step, (step,), **args)
    assert may_revisit(replace(step, basis=uuid4()), (step,), **args)
    assert not may_revisit(replace(step, basis=uuid4()), (step, step), **args)


def test_followup_delta_is_instance_local_and_never_approves() -> None:
    t = make("A. B. C.")
    a, b, c = parts = tuple(
        Part(t.key(s.ref, "option"), (s.ref,), "option", State.READY, "covered", 1)
        for s in t.segments
    )
    plan = ClauseGraph(t, parts, (Link(a.ref, b.ref, Relation.REQUIRES),))
    choices = (uuid4(), uuid4())
    view = PresentedView(
        uuid4(),
        t.branch,
        t.owner,
        uuid4(),
        t.request,
        uuid4(),
        1,
        uuid4(),
        NOW + timedelta(seconds=30),
        choices,
    )
    ack = DisplayAck(view, choices)
    allowed = frozenset(choices)
    friday = NOW.date() + timedelta(days=1)
    updated, selection = revisit(
        plan, a.ref, 1, view, (ack,), 2, NOW, permitted=allowed, day=friday, minutes=30
    )
    assert selection
    assert selection.day == friday
    assert selection.minutes == 30
    assert selection.option == choices[1]
    assert updated.invalidated == {a.ref, b.ref}
    assert updated.graph.ordered() == ((c.ref,),)
    # A reply to the phone's earlier page survives a newer, reversed browser
    # order. Without a trusted reply anchor neither page wins by recency.
    other = replace(view, surface=uuid4(), revision=2, page=uuid4(), options=choices[::-1])
    pages = (ack, DisplayAck(other, other.options))
    assert resolve_reference(view, pages, 2, NOW, permitted=allowed).state == ReferenceState.AMBIGUOUS
    changed, selected = revisit(
        plan, a.ref, 1, view, pages, 2, NOW, permitted=allowed, day=friday, explicit=(view,)
    )
    assert selected and selected.option == choices[1] and selected.day == friday
    assert changed.invalidated == {a.ref, b.ref}
    assert changed.graph.parts[2] == c
    conflict = resolve_reference(view, pages, 2, NOW, permitted=allowed, explicit=(view, other))
    assert conflict.state == ReferenceState.AMBIGUOUS and conflict.option is None
    gone = resolve_reference(
        view, pages, 2, NOW, permitted=frozenset(choices[:1]), explicit=(view,)
    )
    assert gone.state == ReferenceState.UNAVAILABLE and gone.option is None
    interrupted = (DisplayAck(view, choices[:1]),)
    partial = resolve_reference(view, interrupted, 2, NOW, permitted=allowed)
    assert partial.state == ReferenceState.UNPROVEN and partial.option is None
    parallel = replace(other, branch=uuid4())
    isolated = (ack, DisplayAck(parallel, parallel.options))
    assert ordinal(view, isolated, 2, NOW, permitted=allowed) == choices[1]
    for seen in [
        (ack, replace(ack, view=replace(view, page=uuid4()))),
        (replace(ack, displayed=choices[:1]),),
        (replace(ack, view=replace(view, basis=uuid4())),),
    ]:
        unchanged, delta = revisit(plan, a.ref, 1, view, seen, 2, NOW, permitted=allowed)
        assert unchanged.graph is plan
        assert delta is None
    assert (
        revisit(updated.graph, a.ref, 1, view, (ack,), 2, NOW, permitted=allowed)[0].state
        is RevisionState.CONFLICT
    )
    assert revisit(updated.graph, a.ref, 2, view, (ack,), 2, NOW, permitted=allowed)[1] is None
    assert (
        revisit(
            plan, a.ref, 1, view, (ack,), 2, NOW, permitted=allowed, uncertain=frozenset({b.ref})
        )[0].state
        is RevisionState.RECONCILE
    )


@pytest.mark.parametrize(
    "text",
    [
        "Explain this. Move English tomorrow at 11.",
        "Spiegami «Sposta la lezione.",
        "Marco dice di aspettare. Sposta Inglese domani alle 11.",
    ],
)
def test_uncertain_or_mixed_scope_does_not_route_a_command_as_an_example(text: str) -> None:
    t = make(text)
    assert home_plan(t, lambda *_: pytest.fail("private matching"), quoted=False).route == "clarify"


def test_every_limit_at_equality_and_first_excess_and_independent_sibling() -> None:
    from dataclasses import fields
    from typing import cast

    root = uuid4()
    initial = Node(root, uuid4(), None, "A", "command")
    history = History(
        root,
        Cause.USER_COMMAND,
        (initial,),
        Budget(1, 0, 1, 1, 0, 0, 0, 0, 0),
        NOW + timedelta(microseconds=1),
        True,
        True,
    )
    bound = Budget(2, 1, 2, 2, 1, 1, 1, 1, 1)
    estimate = Budget(1, 1, 1, 1, 1, 1, 1, 1, 1)
    profile = Rules(
        1,
        frozenset("ABC"),
        (("before", "A"),),
        frozenset({(Cause.USER_COMMAND, "A")}),
        frozenset({("A", "done", "C")}),
        bound,
    )

    def evaluate(current: Rules, branch: str) -> str:
        return assess(profile, current, history, branch, "done", estimate, NOW)

    assert [evaluate(profile, k) for k in "BC"] == ["EDGE_DENIED", "ELIGIBLE"]
    assert [evaluate(replace(CLOSED, revision=2), k) for k in "BC"] == [
        "EDGE_DENIED",
        "EDGE_DENIED",
    ]
    assert (
        evaluate(replace(profile, revision=2, aliases=(("before", "C"),)), "before")
        == "HISTORY_UNSAFE"
    )
    for item in fields(bound):
        smaller = replace(bound, **{item.name: getattr(bound, item.name) - 1})
        assert (
            evaluate(replace(profile, revision=2, maximum=smaller), "C")
            == f"LIMIT_{item.name.upper()}"
        )
        with pytest.raises(ValueError, match="invalid_limits"):
            replace(bound, **{item.name: -1})
    for invalid in [float("inf"), float("nan"), True]:
        with pytest.raises(ValueError, match="invalid_limits"):
            replace(bound, cost=cast(int, invalid))
    assert (
        assess(profile, profile, replace(history, deadline=NOW), "C", "done", estimate, NOW)
        == "DEADLINE"
    )
    assert (
        assess(profile, profile, replace(history, authorized=False), "C", "done", estimate, NOW)
        == "AUTHORITY_CHANGED"
    )
    assert (
        assess(profile, profile, replace(history, paused=True), "C", "done", estimate, NOW)
        == "SOURCE_PAUSED"
    )
    child = Node(root, uuid4(), initial.ref, "C", "done")
    resumed = replace(history, chain=(initial, child), consumed=replace(bound, children=0))
    assert (
        assess(profile, replace(profile, revision=2), resumed, "before", "done", estimate, NOW)
        == "RULE_REENTRY"
    )


def test_direct_query_with_missing_duration_never_borrows_a_number_from_a_quote() -> None:
    text = "Controlla se oggi tra le 15 e le 18 ho minuti consecutivi."
    t = make(text)
    plan = home_plan(t, lambda q, d: parse_ask(q, d, None), quoted=False)
    assert plan.route == "availability"
    assert plan.graph.parts[0].reason == "duration"
    assert plan.graph.parts[0].state is State.NEEDS_INPUT
    assert partition(t, Scope(15, True, True)).intent is None
    assert home_plan(make(f"«{text}»"), lambda *_: None, quoted=False).route == "discussion"
