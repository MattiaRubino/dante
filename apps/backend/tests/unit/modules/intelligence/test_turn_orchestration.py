"""Synthetic turns exercise graph order, invalidation and cross-rule safety without IO."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from itertools import pairwise, permutations, product
from typing import cast
from uuid import uuid4
from zoneinfo import ZoneInfo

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
    PlaybackPlan,
    PlaybackReceipt,
    PlaybackStage,
    PresentedView,
    ReferenceState,
    Relation,
    RevisionState,
    SpokenReply,
    State,
    ordinal,
    prepare,
    resolve_reference,
    revise,
    revisit,
)
from dante.modules.intelligence.application.turn_policy import (
    NativePlan,
    Scope,
    home_plan,
    partition,
)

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


@pytest.mark.parametrize("kind", list(Relation))
def test_dependency_closure_is_directed_and_independent_of_link_order(kind: Relation) -> None:
    turn = make("A. B. C. D. E.")
    parts = tuple(
        Part(turn.key(s.ref, "read"), (s.ref,), "read", State.READY, "ok", 1) for s in turn.segments
    )
    a, b, c, d, e = (p.ref for p in parts)
    relation = Link(b, c, kind, "verified" if kind is Relation.WHEN else None)
    for links in permutations(
        (Link(a, b, Relation.REQUIRES), relation, Link(c, d, Relation.REQUIRES))
    ):
        graph = ClauseGraph(turn, parts, links)
        forward = {a, b} if kind is Relation.REVISES else {a, b, c, d}
        backward = {b, c, d} if kind in (Relation.EXCLUDES, Relation.TOGETHER) else {c, d}
        assert graph.affected(frozenset({a})) == forward
        assert graph.affected(frozenset({c})) == backward
        assert graph.affected(frozenset({a, e})) == forward | {e}
        result = revise(graph, frozenset({a}), 1, uncertain=frozenset({d}))
        if kind is Relation.REVISES:
            assert result.state is RevisionState.UPDATED
            assert result.graph.parts[2:] == parts[2:]
        else:
            assert result.state is RevisionState.RECONCILE
            assert result.graph is graph


def test_overlapping_groups_retain_internal_order_and_block_only_dependents() -> None:
    turn = make("A. B. C. D. E. F. G.")
    parts = tuple(
        Part(turn.key(s.ref, "read"), (s.ref,), "read", State.READY, "ok", 1) for s in turn.segments
    )
    a, b, c, d, e, f, g = (p.ref for p in parts)
    atomic = frozenset({frozenset({a, b, c, d})})
    for groups in permutations(
        (
            Link(a, b, Relation.TOGETHER),
            Link(c, d, Relation.TOGETHER),
            Link(c, b, Relation.TOGETHER),
        )
    ):
        edges = (
            Link(d, c, Relation.REQUIRES),
            Link(c, b, Relation.WHEN, "valid"),
            Link(b, a, Relation.REQUIRES),
            Link(d, e, Relation.REQUIRES),
            Link(e, f, Relation.REQUIRES),
        )
        plan = ClauseGraph(turn, parts, groups + edges)
        assert plan.ordered() == ((g,),)
        assert plan.ordered(atomic=atomic) == ((d, c, b, a), (g,), (e,), (f,))
        for extra in (
            Link(a, d, Relation.REQUIRES),
            Link(e, b, Relation.REQUIRES),
            Link(a, d, Relation.EXCLUDES),
        ):
            assert replace(plan, links=(*plan.links, extra)).ordered(atomic=atomic) == ((g,),)
        blocked = replace(parts[2], state=State.BLOCKED)
        assert replace(plan, parts=(*parts[:2], blocked, *parts[3:])).ordered(atomic=atomic) == (
            (g,),
        )


def test_three_part_plans_match_every_feasible_execution_prefix() -> None:
    """Independent enumeration: 64 directed graphs, 5 partitions, 8 readiness sets."""
    turn = make("A. B. C.")
    ids = tuple(turn.key(s.ref, "read") for s in turn.segments)
    a, b, c = ids
    arcs = tuple(permutations(ids, 2))
    groups = ((), (a, b), (a, c), (b, c), ids)
    orders = tuple(permutations(ids, n) for n in range(4))
    prefixes = tuple(order for choices in orders for order in choices)
    for flags in product((False, True), repeat=len(arcs)):
        requires = tuple(
            Link(x, y, Relation.REQUIRES)
            for (x, y), present in zip(arcs, flags, strict=True)
            if present
        )
        valid = [
            order
            for order in prefixes
            if all(
                link.target not in order or link.source in order[: order.index(link.target)]
                for link in requires
            )
        ]
        for group in groups:
            links = tuple(Link(x, y, Relation.TOGETHER) for x, y in pairwise(group))
            unit = frozenset(group)
            # If present at all, the group must be one contiguous block.
            contiguous = [
                order
                for order in valid
                if unit.isdisjoint(order)
                or any(unit == frozenset(order[i : i + len(group)]) for i in range(len(order)))
            ]
            for ready in product((False, True), repeat=3):
                parts = tuple(
                    Part(k, (s.ref,), "read", State.READY if active else State.BLOCKED, "check", 1)
                    for k, s, active in zip(ids, turn.segments, ready, strict=True)
                )
                blocked = {p.ref for p in parts if p.state is State.BLOCKED}
                possible = [order for order in contiguous if blocked.isdisjoint(order)]
                actual = ClauseGraph(turn, parts, requires + links).ordered(
                    atomic=frozenset({unit})
                )
                flat = tuple(ref for batch in actual for ref in batch)
                assert flat in possible
                assert len(flat) == max(map(len, possible))
                if not unit.isdisjoint(flat):
                    assert unit in map(frozenset, actual)


def test_graph_relation_requires_a_meaningful_predicate_only_for_conditions() -> None:
    turn = make("A. B.")
    parts = tuple(
        Part(turn.key(s.ref, "read"), (s.ref,), "read", State.READY, "ok", 1) for s in turn.segments
    )
    a, b = (p.ref for p in parts)
    for kind in Relation:
        for predicate in ("", " ", "\t"):
            with pytest.raises(ValueError, match="invalid_link"):
                ClauseGraph(turn, parts, (Link(a, b, kind, predicate),))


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


@pytest.fixture
def playback() -> PlaybackPlan:
    # v7, individual lesson then lab. The final 200 ms contain no option.
    view = PresentedView(
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        7,
        uuid4(),
        NOW + timedelta(seconds=30),
        (uuid4(), uuid4()),
    )
    return PlaybackPlan(view, uuid4(), uuid4(), (1200, 3000), 3200)


def receipt(
    plan: PlaybackPlan, stage: PlaybackStage, end: int | None, start: int = 0
) -> PlaybackReceipt:
    return PlaybackReceipt(plan.content, plan.attempt, stage, start, end)


@pytest.mark.parametrize("spoken", [False, True])
def test_repeated_time_cannot_revive_or_replace_a_presentation(
    playback: PlaybackPlan, spoken: bool
) -> None:
    at = datetime(2027, 10, 31, 2, 20, tzinfo=ZoneInfo("Europe/Rome"))
    earlier = replace(playback.view, expires=at)
    later = replace(playback.view, expires=at.replace(fold=1))
    permitted = frozenset(earlier.options)

    def proof(view: PresentedView) -> tuple[DisplayAck, ...] | SpokenReply:
        if not spoken:
            return (DisplayAck(view, view.options),)
        plan = replace(playback, view=view)
        return SpokenReply(plan, (receipt(plan, PlaybackStage.PLAYED, 3200),), True)

    before = at.replace(minute=10)
    between = at.replace(minute=40)
    expired = before.replace(fold=1)
    for now in (before, between, expired):
        assert (
            resolve_reference(later, proof(later), 2, now, permitted=permitted).option
            == later.options[1]
        )
    assert (
        resolve_reference(earlier, proof(earlier), 2, expired, permitted=permitted).option is None
    )
    assert resolve_reference(later, proof(earlier), 2, before, permitted=permitted).option is None
    both = resolve_reference(
        later, proof(later), 2, before, permitted=permitted, explicit=(earlier, later)
    )
    assert both.state is ReferenceState.AMBIGUOUS
    same = replace(later, expires=at.replace(fold=1).astimezone(UTC))
    assert (
        resolve_reference(later, proof(same), 2, before, permitted=permitted).option
        == later.options[1]
    )


def test_interruption_during_first_option_repeats_only_authorized_choices(
    playback: PlaybackPlan,
) -> None:
    view = playback.view
    sent = receipt(playback, PlaybackStage.TRANSMITTED, 3200)
    stop = receipt(playback, PlaybackStage.INTERRUPTED, 900)
    late = receipt(playback, PlaybackStage.PLAYED, 3200)
    for events in [
        (),
        (sent,),
        (sent, stop),
        (stop, stop, late),
        (replace(stop, end_ms=None), late),
    ]:
        reply = SpokenReply(playback, events, final_transcript=True)
        for allowed in (view.options, view.options[:1], ()):
            result = resolve_reference(view, reply, 2, NOW, permitted=frozenset(allowed))
            assert result.state is ReferenceState.UNPROVEN
            assert result.option is None
            assert result.repeat == allowed


@pytest.mark.parametrize(
    ("end", "count"), [(0, 0), (1199, 0), (1200, 1), (2999, 1), (3000, 2), (3200, 2)]
)
def test_only_complete_spoken_options_are_referable(
    playback: PlaybackPlan, end: int, count: int
) -> None:
    view = playback.view
    stop = receipt(playback, PlaybackStage.INTERRUPTED, end)
    reply = SpokenReply(playback, (stop,), final_transcript=True)
    for position, option in enumerate(view.options, 1):
        result = resolve_reference(view, reply, position, NOW, permitted=frozenset(view.options))
        if position <= count:
            assert result.state is ReferenceState.RESOLVED
            assert result.option == option
            assert not result.repeat
        else:
            assert result.option is None
            assert result.repeat == view.options


def test_played_intervals_must_cover_the_prefix_of_one_render_and_attempt(
    playback: PlaybackPlan,
) -> None:
    view = playback.view
    first = receipt(playback, PlaybackStage.PLAYED, 1200)
    rest = receipt(playback, PlaybackStage.PLAYED, 3200, 1200)
    for invalid in (
        replace(rest, content=uuid4()),
        replace(rest, attempt=uuid4()),
        replace(rest, start_ms=1201),
        replace(rest, start_ms=-1),
        replace(rest, end_ms=1199),
        replace(rest, end_ms=3201),
        replace(rest, end_ms=None),
        replace(rest, start_ms=True),
        replace(rest, stage=PlaybackStage.INTERRUPTED, end_ms=None),
    ):
        reply = SpokenReply(playback, (first, invalid), final_transcript=True)
        assert not reply.played_options()
    reply = SpokenReply(playback, (first, first, rest, rest), final_transcript=True)
    assert reply.played_options() == view.options
    allowed = frozenset(view.options[:1])
    denied = resolve_reference(view, reply, 2, NOW, permitted=allowed)
    assert denied.state is ReferenceState.UNAVAILABLE
    assert not denied.repeat
    assert resolve_reference(view, reply, 1, NOW, permitted=allowed).option == view.options[0]


@pytest.mark.parametrize(
    "ends", [(), (1,), (1, 2, 3), (0, 1), (1, 1), (2, 1), (True, 2), (1, 3201)]
)
def test_invalid_render_timing_is_rejected(playback: PlaybackPlan, ends: tuple[int, ...]) -> None:
    with pytest.raises(ValueError, match="invalid_playback_timing"):
        replace(playback, option_ends_ms=ends)


def test_spoken_reference_never_crosses_views_or_reuses_expired_authority(
    playback: PlaybackPlan,
) -> None:
    view = playback.view
    reply = SpokenReply(playback, (receipt(playback, PlaybackStage.PLAYED, 3200),), True)
    allowed = frozenset(view.options)
    other = replace(view, revision=8, options=view.options[::-1], surface=uuid4())
    for current in (
        other,
        replace(view, branch=uuid4()),
        replace(view, audience=uuid4()),
        replace(view, session=uuid4()),
        replace(view, basis=uuid4()),
    ):
        result = resolve_reference(current, reply, 2, NOW, permitted=allowed)
        assert result.option is None
        assert not result.repeat
    conflict = resolve_reference(view, reply, 2, NOW, permitted=allowed, explicit=(view, other))
    assert conflict.state is ReferenceState.AMBIGUOUS
    assert not conflict.repeat
    expired = resolve_reference(view, reply, 2, view.expires, permitted=allowed)
    assert expired.option is None
    assert not expired.repeat


def test_only_final_reply_to_played_list_can_revise_a_plan(playback: PlaybackPlan) -> None:
    turn = make("Quale corso scelgo?")
    part = Part(
        turn.key("a", "option"), (turn.segments[0].ref,), "option", State.READY, "covered", 1
    )
    graph = ClauseGraph(turn, (part,), ())
    view = replace(
        playback.view, branch=turn.branch, audience=turn.owner, work=turn.request, revision=1
    )
    plan = replace(playback, view=view)
    heard = receipt(plan, PlaybackStage.PLAYED, 3200)
    final = SpokenReply(plan, (heard,), final_transcript=True)
    interrupted = receipt(plan, PlaybackStage.INTERRUPTED, 900)
    allowed = frozenset(view.options)
    for reply in (
        replace(final, final_transcript=False),
        replace(final, receipts=(interrupted, heard)),
    ):
        revision, selection = revisit(graph, part.ref, 1, view, reply, 2, NOW, permitted=allowed)
        assert revision.graph is graph
        assert revision.state is RevisionState.NEEDS_INPUT
        assert revision.repeat == (view.options if reply.final_transcript else ())
        assert selection is None
    changed, selected = revisit(graph, part.ref, 1, view, final, 2, NOW, permitted=allowed)
    assert selected
    assert selected.option == view.options[1]
    assert changed.graph.parts[0].state is State.NEEDS_INPUT
    assert not changed.repeat
    # A missing stop position cannot reuse a previous progress report.
    unknown_stop = replace(interrupted, end_ms=None)
    blocked, selection = revisit(
        graph,
        part.ref,
        1,
        view,
        replace(final, receipts=(heard, unknown_stop)),
        2,
        NOW,
        permitted=frozenset(view.options[1:]),
    )
    assert selection is None
    assert blocked.graph is graph
    assert blocked.repeat == view.options[1:]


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
    first = extra
    missing = replace(first, children=0)
    assert assess(rules, rules, empty, "A", "command", missing, NOW) == "INVALID_ESTIMATE"
    for count, expected in ((1, "ELIGIBLE"), (2, "LIMIT_CHILDREN")):
        prior = replace(
            empty, consumed=replace(empty.consumed, children=count, nodes=count, candidates=count)
        )
        assert assess(rules, rules, prior, "A", "command", first, NOW) == expected
    invalid = replace(empty, consumed=replace(empty.consumed, nodes=1, candidates=1))
    assert assess(rules, rules, invalid, "A", "command", first, NOW) == "HISTORY_UNSAFE"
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


@pytest.mark.parametrize(
    ("text", "locale", "expected"),
    [
        ("Anzi 30, solo questa volta", "it", 30),
        ("Questa volta ne faccio 20.", "it", 20),
        ("Actually, 25 minutes, just this once", "en", 25),
        ("45 min only this time", "en", 45),
        ("30", "it", None),
        ("Anzi 30, solo questa volta?", "it", None),
        ("Anzi 30 ore, solo questa volta", "it", None),
        ("Anzi 0, solo questa volta", "it", None),
        ("«Anzi 30, solo questa volta»", "it", None),
        ("Traduci: 30 minutes just this once", "it", None),
        ("30 just this once. Confirm", "en", None),
        ("Anzi 30, solo questa volta e salvalo sempre", "it", None),
        ("Anzi 30, solo questa volta\nConfermo", "it", None),
    ],
)
def test_one_off_duration_requires_an_entire_direct_turn(
    text: str, locale: str, expected: int | None
) -> None:
    from dante.modules.intelligence.application.timeline_intent import one_off_minutes

    assert one_off_minutes(text) == expected
    for quoted, external in ((False, False), (True, False), (False, True)):
        turn = make(text, locale, external=external)
        plan = home_plan(turn, lambda q, d: parse_ask(q, d, None), quoted=quoted)
        assert (plan.route == "revise_duration") == (
            expected is not None and not quoted and not external
        )


@pytest.mark.parametrize(
    "text",
    [
        "Correggi il totale a ottobre 9999",
        "Correggi il totale a ottobre 0000",
        "Il totale era di ottobre e cambia la preferenza",
        "Correggi il totale a ottobre?",
        "Traduci «Correggi il totale a ottobre»",
        "Correggi il totale a ottobre. Confermo",
        "Change the total to January or February",
    ],
)
def test_period_change_rejects_unresolved_scope_and_unsupported_years(text: str) -> None:
    from dante.modules.chat.facts import month_change

    assert month_change(text) is None


@pytest.mark.parametrize("dependency", ["independent", "eligibility", "order"])
def test_period_change_reopens_only_proposals_using_the_previous_total(dependency: str) -> None:
    t = make("Totale. Criterio. Proposta. Altra proposta.")
    total, criterion, offer, independent = parts = tuple(
        Part(t.key(s.ref, "work"), (s.ref,), "work", State.READY, "covered", 1) for s in t.segments
    )
    links = {
        "independent": (),
        "eligibility": (Link(total.ref, offer.ref, Relation.WHEN, "meets_minimum"),),
        "order": (
            Link(total.ref, criterion.ref, Relation.REQUIRES),
            Link(criterion.ref, offer.ref, Relation.REQUIRES),
        ),
    }[dependency]
    graph = ClauseGraph(t, parts, links)
    changed = frozenset({total.ref})
    result = revise(graph, changed, t.revision)
    assert result.state is RevisionState.UPDATED
    expected = {total.ref}
    if dependency != "independent":
        expected.add(offer.ref)
    if dependency == "order":
        expected.add(criterion.ref)
    assert result.invalidated == expected
    assert result.graph.parts[-1] == independent
    for old, current in zip(graph.parts, result.graph.parts, strict=True):
        if old.ref in expected:
            assert current.state is State.NEEDS_INPUT
            assert current.revision == 2
        else:
            assert old == current
    assert revise(result.graph, changed, t.revision).state is RevisionState.CONFLICT
    assert revise(graph, changed, t.revision, uncertain=frozenset({offer.ref})).state is (
        RevisionState.UPDATED if dependency == "independent" else RevisionState.RECONCILE
    )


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
    for alias in (True, 1.0):
        wrong = replace(view, revision=cast(int, alias))
        assert (
            resolve_reference(view, (replace(ack, view=wrong),), 1, NOW, permitted=allowed).option
            is None
        )
        assert (
            resolve_reference(
                view, (ack,), 1, NOW, permitted=allowed, explicit=(view, wrong)
            ).option
            is None
        )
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
    assert (
        resolve_reference(view, pages, 2, NOW, permitted=allowed).state == ReferenceState.AMBIGUOUS
    )
    changed, selected = revisit(
        plan, a.ref, 1, view, pages, 2, NOW, permitted=allowed, day=friday, explicit=(view,)
    )
    assert selected
    assert selected.option == choices[1]
    assert selected.day == friday
    assert changed.invalidated == {a.ref, b.ref}
    assert changed.graph.parts[2] == c
    conflict = resolve_reference(view, pages, 2, NOW, permitted=allowed, explicit=(view, other))
    assert conflict.state == ReferenceState.AMBIGUOUS
    assert conflict.option is None
    gone = resolve_reference(
        view, pages, 2, NOW, permitted=frozenset(choices[:1]), explicit=(view,)
    )
    assert gone.state == ReferenceState.UNAVAILABLE
    assert gone.option is None
    interrupted = (DisplayAck(view, choices[:1]),)
    partial = resolve_reference(view, interrupted, 2, NOW, permitted=allowed)
    assert partial.state == ReferenceState.UNPROVEN
    assert partial.option is None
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


def test_availability_depends_on_complete_constraints_not_their_order() -> None:
    for locale, ask, day, window, length in (
        ("it", "Verifica se", "domani", "fra le 9:15 e le 12", "ho 37 minuti di fila"),
        (
            "en",
            "Check if",
            "tomorrow",
            "between 9:15 am and 12 pm",
            "I have 37 consecutive minutes",
        ),
    ):
        for parts in permutations((ask, day, window, length)):
            for separator in (" ", ", "):
                text = separator.join(parts)
                turn = make(text, locale)
                plan = home_plan(turn, lambda q, d: parse_ask(q, d, None), quoted=False)
                assert plan.route == "availability", text
                decision = partition(turn, Scope(15, True, True))
                intent = decision.intent
                assert intent, text
                assert intent.window_start.isoformat() == "2027-01-15T09:15:00+01:00"
                assert intent.window_end.isoformat() == "2027-01-15T12:00:00+01:00"
                assert intent.duration_minutes == 37
                assert intent.conditional_request is None
                assert home_plan(turn, lambda *_: None, quoted=True).route == "dialogue"
                for extra in (
                    day,
                    length,
                    window,
                    "se posso",
                    "without meetings",
                    "non spostare e cancella",
                ):
                    assert (
                        partition(make(text + " " + extra, locale), Scope(15, True, True)).intent
                        is None
                    )
                assert (
                    partition(make("«" + text + "»", locale), Scope(15, True, True)).intent is None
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


@pytest.mark.parametrize(
    ("text", "locale"),
    [
        ("Controlla soltanto se puoi anche avvisarmi.", "it"),
        ("Verifica solo se puoi avvisarmi.", "it"),
        ("Check only if you can also notify me.", "en"),
        ("Only check if you can alert me.", "en"),
    ],
)
def test_alert_prerequisite_is_not_an_independent_read(text: str, locale: str) -> None:
    direct = make(text, locale)
    route = home_plan(direct, lambda q, d: parse_ask(q, d, None), quoted=False)
    assert route.route == "availability"
    for turn in (
        direct,
        make("Controlla se oggi tra le 15 e le 18 ho 45 minuti consecutivi. " + text, locale),
    ):
        outcome = partition(turn, Scope(None, own_calendar=True, panel=False))
        assert not outcome.intent
        (part,) = outcome.graph.parts
        assert part.state is State.BLOCKED
        assert part.reason == "alert_required"
        assert not outcome.graph.ordered()
        # A usable channel alone cannot define the monitoring mandate.
        available = partition(turn, Scope(15, own_calendar=True, panel=True))
        assert available.graph.parts[0].state is State.NEEDS_INPUT
        assert not available.intent
    mixed = make(text + " Traduci la parola rosso.", locale)
    assert not partition(mixed, Scope()).alert_unavailable
    for reported in (make(f"«{text}»", locale), make(text, locale, external=True)):
        assert partition(reported, Scope()).graph.parts[0].state is State.INFORMATION_ONLY


def test_relative_option_requires_one_anchor_and_one_current_choice() -> None:
    from dante.modules.chat.course_types import CoursePage, Option
    from dante.modules.chat.courses import recognize, relative_option
    from dante.modules.chat.timeline_titles import Entry

    def entry(title: str, start: int, end: int) -> Entry:
        key = Option(subject=uuid4(), schedule=uuid4(), state_ref=uuid4(), series=None)
        return Entry(key, title, start, end, False, None, NOW)

    first, last = entry("Workshop", 50, 80), entry("Lesson", 110, 150)
    page = CoursePage(day=NOW.date(), zone="UTC", revision=1, options=(last.key, first.key))
    for title, before, after in (
        ("Intervista", "Quella prima dell\u2019intervista", "Quella dopo l\u2019intervista"),
        ("Pausa caffè", "Quello prima della pausa caffè", "Quello dopo la pausa caffè"),
        ("Sound check", "The one before the sound check", "The one after sound check"),
    ):
        anchor = entry(title, 80, 110)
        for query, expected in ((before, first), (after, last)):
            assert not recognize(query, NOW.date(), linked=False)
            req = recognize(query, NOW.date(), linked=True)
            assert req
            for order in permutations((anchor, first, last)):
                assert relative_option(req, page, list(order)) == expected
            for invalid in (
                [first, last],
                [first, last, anchor, entry(title, 200, 215)],
                [anchor, first],
                [first, last, entry(title, 75, 120)],
                [first, last, entry(title, 1, 40)],
                [first, last, entry("Unrelated", 80, 110)],
            ):
                assert relative_option(req, page, invalid) is None


def test_course_day_selection_is_independent_of_position_and_weekday() -> None:
    from dante.modules.chat.courses import recognize

    for days, labels in (
        (
            "lunedì martedì mercoledì giovedì venerdì sabato domenica",
            ("la prima, ma", "il secondo, ma"),
        ),
        (
            "monday tuesday wednesday thursday friday saturday sunday",
            ("the first on", "the second, but on"),
        ),
    ):
        for (index, day), (position, label) in product(
            enumerate(days.split()), enumerate(labels, 1)
        ):
            for spelling in {day, day.replace("ì", "i")}:
                req = recognize(f"{label} {spelling}", NOW.date(), linked=True)
                assert req
                assert req.kind == "choose"
                assert (req.weekday, req.position) == (index, position)
    for invalid in (
        "la seconda martedì o giovedì",
        "the first but not Tuesday",
        "la prima, ma dopodomani e prenota",
    ):
        assert recognize(invalid, NOW.date(), linked=True) is None


def test_title_constraints_preserve_terms_across_clause_orders() -> None:
    from dante.modules.chat.timeline_titles import recognize

    for city, code, label in product(
        ("L'Aquila", "Reggio Emilia", "Baden-Baden"),
        ("A1", "B2", "C1"),
        ("lezione", "laboratorio", "corso"),
    ):
        for pieces in permutations(("oggi", "a " + city, f"{label} di tedesco livello {code}")):
            req = recognize("Posso frequentare " + " ".join(pieces) + "?", NOW.date())
            assert req
            assert req.day == NOW.date()
            assert req.terms
            assert set(req.terms) == {
                "tedesco",
                city.casefold(),
                code.casefold(),
            }
    for subject, city in product(
        ("vela", "falegnameria", "ceramica raku", "stampa 3D"), ("Parma", "La Spezia")
    ):
        for pieces in permutations(("oggi", "a " + city, subject + " livello 3")):
            query = recognize("Posso fare " + ", ".join(pieces) + "?", NOW.date())
            assert query
            assert query.matches(f"{subject} 3 {city}")
            assert not query.matches(f"{subject} 30 {city}")
            assert not query.matches(f"Altro 3 {city}")
            assert not query.matches(f"{subject} 3 {city}Nord")
    for invalid in (
        "Mia figlia può fare vela livello 3 a Bari oggi",
        "Non posso fare vela livello 3 a Bari oggi",
        "Posso fare vela livello 3 a Bari oggi e salva",
        "Posso fare vela livello 3 a Bari oggi o domani",
        "Posso fare vela livello 3 a Bari oggi a Parma",
        "Posso fare vela a Bari oggi",
        "Posso fare vela livello 3 oggi",
        "Posso fare vela livello 3 a Bari oggi. Sposta tutto",
        "Mia figlia può seguire un corso B2 oggi a Roma?",
        "Posso seguire un corso B2 oggi a Roma e prenotalo",
        "Posso seguire un corso B2 oggi a Roma o a Pisa?",
        "Corso B2 oggi a Torino domani",
        "Marco frequenta un corso B2 oggi a Roma",
        "Corso B2 oggi a Roma a Milano",
        "Corso B2 o C1 oggi a Roma",
        "Traduci «corso B2 oggi a Roma»",
        "Non posso frequentare un corso B2 a Roma oggi",
        "Can I attend a B2 course today in York and pay?",
        "Can I attend a B2 course today in York for my sister?",
        "Corso B1 oggi a Roma. Elimina la seconda",
        "Corso B2 oggi a Torino\nConfermo",
        "Corso oggi a Roma",
        "Can I attend a B2 course today?",
    ):
        assert recognize(invalid, NOW.date()) is None, invalid


def test_title_terms_cannot_reuse_the_same_evidence_for_two_different_roles() -> None:
    from dante.modules.chat.timeline_titles import recognize

    for level in range(1, 33):
        name = f"Linea {level}"
        for text in (
            f"Posso fare {name} livello {level} a Bari oggi?",
            f"Can I do {name} level {level} in Bari today?",
        ):
            query = recognize(text, NOW.date())
            assert query
            assert not query.matches(f"{name} Bari")
            for title in permutations((name, str(level), "Bari")):
                assert query.matches(" ".join(title))

    named = recognize("Can I attend New York sketching level 4 in York today?", NOW.date())
    assert named
    assert not named.matches("New York sketching 4")
    assert named.matches("New York sketching 4 York")
    assert named.matches("York 4 New York sketching")


def test_one_off_duration_uses_the_same_units_across_routes_and_scopes() -> None:
    from dante.modules.chat.courses import recognize
    from dante.modules.intelligence.application.timeline_intent import one_off_minutes

    for qualifier, values, lang in (
        (
            "solo per questa volta",
            (("mezz\u2019ora", 30), ("un'ora", 60), ("3 ore", 180), ("73 minuti", 73)),
            "it",
        ),
        (
            "just this once",
            (("half an hour", 30), ("an hour", 60), ("2 hours", 120), ("91 minutes", 91)),
            "en",
        ),
    ):
        for value, expected in values:
            for parts in permutations((qualifier, value)):
                text = ", ".join(parts)
                assert one_off_minutes(text) == expected
                plan = home_plan(make(text, lang), lambda q, d: parse_ask(q, d, None), quoted=False)
                assert plan.route == "revise_duration"
                req = recognize(text, NOW.date(), linked=True)
                assert req
                assert req.minutes == expected
                for other in (
                    text + "?",
                    text + " e confermo",
                    text + " " + qualifier,
                    "«" + text + "»",
                    text + " 35 min",
                ):
                    assert one_off_minutes(other) is None
                    assert recognize(other, NOW.date(), linked=True) is None
    for minutes in range(1442):
        actual = one_off_minutes(f"{minutes} min only this time")
        assert actual == (minutes if 0 < minutes < 1440 else None)


def test_partial_display_keeps_local_rank_after_permission_change(playback: PlaybackPlan) -> None:
    options = tuple(uuid4() for _ in range(5))
    view = replace(playback.view, options=options)
    for flags in product((False, True), repeat=len(options)):
        shown = tuple(o for o, visible in zip(options, flags, strict=True) if visible)
        ack = DisplayAck(view, shown)
        for hidden in options:
            permitted = frozenset(options) - {hidden}
            for position in range(1, len(options) + 1):
                expected = shown[position - 1] if position <= len(shown) else None
                assert ordinal(view, (ack,), position, NOW, permitted=permitted) == (
                    expected if expected != hidden else None
                )
        if len(shown) > 1:
            assert (
                ordinal(
                    view, (DisplayAck(view, shown[::-1]),), 1, NOW, permitted=frozenset(options)
                )
                is None
            )


@pytest.mark.parametrize(
    ("day", "command", "start"),
    [
        ((3, 28), "Sposta solo Ceramica del 2027-03-29 alle 02:30", "2027-03-29T02:30"),
        ((10, 31), "Move only Chess on 2027-11-01 to 02:30", "2027-11-01T02:30"),
        ((3, 27), "Sposta solo Ceramica del 2027-03-28 alle 02:30", "2027-03-28T02:30"),
        ((10, 30), "Move only Chess on 2027-10-31 to 2:30 am", "2027-10-31T02:30"),
    ],
)
def test_occurrence_clock_belongs_to_requested_day(
    day: tuple[int, int], command: str, start: str
) -> None:
    from dante.modules.intelligence.application.turn_policy import instance_request

    turn = replace(make(command), accepted=datetime(2027, *day, 12, tzinfo=UTC))
    parsed = instance_request(turn)
    assert parsed
    assert parsed.start.isoformat(timespec="minutes") == start


def test_unresolved_limit_blocks_only_its_transitive_scope_in_any_order() -> None:
    t = make("Constraint. Read. Group. Compute. Independent.")
    parts = tuple(
        Part(t.key(s.ref, "work"), (s.ref,), "work", State.READY, "ok", 1) for s in t.segments
    )
    limit, read, group, compute, independent = (p.ref for p in parts)
    atom = frozenset({frozenset({read, group})})
    links = (
        Link(limit, read, Relation.LIMITS),
        Link(group, read, Relation.TOGETHER),
        Link(group, compute, Relation.REQUIRES),
    )
    for state, order, edges in product(State, (parts, parts[::-1]), permutations(links)):
        nodes = tuple(replace(p, state=state) if p.ref == limit else p for p in order)
        plan = ClauseGraph(t, nodes, edges)
        scheduled = {ref for batch in plan.ordered(atomic=atom) for ref in batch}
        if state in (State.READY, State.INFORMATION_ONLY):
            assert scheduled == {limit, read, group, compute, independent}
        else:
            assert scheduled == {independent}
    # A cycle makes its limit unusable even if all input nodes said READY.
    cycle = (Link(compute, limit, Relation.REQUIRES), Link(limit, compute, Relation.REQUIRES))
    assert ClauseGraph(t, parts, links + cycle).ordered(atomic=atom) == ((independent,),)


def test_graph_rejects_duplicate_source_and_untyped_revision_before_reopening() -> None:
    t = make("Read. Proposal.")
    items = tuple(
        Part(t.key(s.ref, "work"), (s.ref,), "work", State.READY, "ok", 1) for s in t.segments
    )
    first, second = items
    graph = ClauseGraph(t, items)
    with pytest.raises(ValueError, match="invalid_coverage"):
        replace(graph, intake=replace(t, segments=(*t.segments, t.segments[0])))
    with pytest.raises(ValueError, match="invalid_coverage"):
        replace(graph, parts=(replace(first, sources=first.sources * 2), second))
    with pytest.raises(ValueError, match="invalid_coverage"):
        replace(graph, parts=(replace(first, revision=True), second))
    for prior in (
        replace(t, revision=True),
        replace(t, segments=(replace(t.segments[0], revision=True), t.segments[1])),
    ):
        with pytest.raises(ValueError, match="not_fresh_intake"):
            prior.bind_new_turn(t.branch, 2)
    assert revise(graph, frozenset({first.ref}), True).state is RevisionState.CONFLICT
    assert revise(graph, frozenset({second.ref}), 1).state is RevisionState.UPDATED


@pytest.mark.parametrize(
    ("question", "title", "include", "day"),
    [
        (
            "Sposta tutte le successive di Ceramica dopo il 2027-01-16 alle 18",
            "Ceramica",
            False,
            16,
        ),
        (
            "Move all upcoming occurrences of the routine Chess to 10:45",
            "routine Chess",
            True,
            None,
        ),
        (
            "Cambia tutte le prossime occorrenze della serie Progetto blu dal 2027-01-17",
            "serie Progetto blu",
            True,
            17,
        ),
        ("Reschedule all instances of Choir after tomorrow to 8 pm", "Choir", False, 15),
        ("Sposta Prove del 2027-01-19 e tutte le successive alle 19", "Prove", True, 19),
        ("Move Studio on 2027-01-20 and all following occurrences to 17:00", "Studio", True, 20),
    ],
)
def test_following_scope_is_a_read_only_assessment(
    question: str, title: str, include: bool, day: int | None
) -> None:
    from dante.modules.intelligence.application.turn_policy import (
        following_request,
        instance_request,
    )

    turn = make(question)
    scope = following_request(turn)
    assert scope
    assert scope.subject == title
    assert scope.include_anchor is include
    assert (scope.day.day if scope.day else None) == day
    assert instance_request(turn) is None

    def route(turn: Intake, quoted: bool = False) -> str:
        return home_plan(turn, lambda q, d: parse_ask(q, d, None), quoted=quoted).route

    assert route(turn) == "series_scope"
    assert route(turn, True) != "series_scope"
    assert route(make(question, external=True)) != "series_scope"


@pytest.mark.parametrize("target", ["source", "legacy"])
@pytest.mark.parametrize("direct", [True, False])
def test_invalid_publication_keeps_last_rule_revision_without_reviving_authority(
    target: str, direct: bool
) -> None:
    from dante.modules.intelligence.application.automation import RuleBook

    limit = Budget(4, 3, 6, 9, 3, 1, 1, 10, 10)
    book = RuleBook()
    initial = book.publish(
        revision=2,
        rules=frozenset({"source", "reader", "panel"}),
        aliases=(("legacy", "source"),),
        ingress=frozenset({(Cause.USER_COMMAND, "source")}),
        edges=frozenset({("source", "published", "reader"), ("reader", "completed", "panel")}),
        maximum=limit,
    )
    root = uuid4()
    history = History(
        root,
        Cause.USER_COMMAND,
        (Node(root, uuid4(), None, "source", "request"),),
        Budget(1, 0, 1, 1, 0, 0, 0, 0, 0),
        NOW + timedelta(minutes=1),
        True,
        True,
    )
    cost = Budget(1, 1, 1, 1, 1, 0, 0, 0, 0)
    assert assess(initial, book.active, history, "reader", "published", cost, NOW) == "ELIGIBLE"
    with pytest.raises(ValueError, match="rule_cycle"):
        book.publish(
            revision=3,
            rules=initial.rules,
            aliases=initial.aliases,
            ingress=initial.ingress,
            edges=initial.edges | {("source" if direct else "panel", "feedback", target)},
            maximum=limit,
        )
    assert book.active is initial
    assert (
        assess(
            initial,
            book.active,
            replace(history, authorized=False),
            "reader",
            "published",
            cost,
            NOW,
        )
        == "AUTHORITY_CHANGED"
    )
    live = book.publish(
        revision=3,
        rules=initial.rules,
        aliases=initial.aliases,
        ingress=initial.ingress,
        edges=frozenset(),
        maximum=limit,
    )
    assert assess(initial, live, history, "reader", "published", cost, NOW) == "EDGE_DENIED"
    with pytest.raises(ValueError, match="stale_revision"):
        book.publish(
            revision=2,
            rules=initial.rules,
            aliases=initial.aliases,
            ingress=initial.ingress,
            edges=initial.edges,
            maximum=limit,
        )
    assert book.active is live


@pytest.mark.parametrize(
    ("language", "prompt"),
    [
        (
            "it",
            "Domani mi servirebbe un'ora e mezza libera tra le tre e le quattro del pomeriggio.",
        ),
        ("en", "Tomorrow I'd need forty free minutes between three and five."),
        ("it", "Quando faccio ceramica, mi trovo meglio la sera, per tre quarti d'ora"),
        ("en", "Morning works better for me. I can spend 40 minutes on rowing."),
    ],
)
def test_unresolved_personal_language_stays_local_without_authority(
    language: str, prompt: str
) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted

    turn = make(prompt, language)
    assert restricted(turn)
    assert build(turn) is None
    assert not restricted(make("Mi serve un libro", "it"))
    assert not restricted(make("I need a recipe", "en"))
    assert not restricted(make("I work better with a sketch", "en"))


@pytest.mark.parametrize("language", ["it", "en"])
def test_calendar_reference_is_never_an_implicit_lookup_key(language: str) -> None:
    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.intelligence.application.interpretation_routes import build
    from dante.modules.intelligence.application.timeline_intent import extraction
    from dante.modules.intelligence.application.turn_policy import instance_request

    it = language == "it"
    day = NOW.date()
    move = "Sposta {} domani alle 14" if it else "Move {} tomorrow at 14"
    instance = "Sposta solo {} del 2090-03-07 alle 14" if it else "Move only {} on 2090-03-07 at 14"
    spoken = (
        "Mi sposti solo {} del 2090-03-07 alle 14?"
        if it
        else "Would you move just {} on 2090-03-07 to 14?"
    )
    names = (
        (
            "quella",
            "questa attività",
            "la stessa attività",
            "la precedente",
            "quella di prima",
            "questo evento",
            "quell'appuntamento",
            "la stessa occorrenza",
        )
        if it
        else (
            "it",
            "this activity",
            "the same activity",
            "the previous one",
            "that one",
            "this event",
            "that appointment",
            "the same occurrence",
        )
    )
    for name in names:
        text = move.format(name)
        assert not parse(text, day), text
        assert not changes(text, day), text
        assert home_plan(make(text, language), lambda *_: None, quoted=False).route != "propose"
        assert not instance_request(make(instance.format(name), language))
        assert not build(make(spoken.format(name), language))
        frame = extraction(text, day)
        if frame:
            import json

            assert not frame.resolve(json.dumps({"operation": "move", "title": name}))
        explicit = parse(move.format("«" + name + "»"), day)
        assert explicit
        assert explicit.title == name
    literal = "La stessa strada" if it else "This Is It"
    request = parse(move.format(literal), day)
    assert request
    assert request.title == literal


@pytest.mark.parametrize("language", ["it", "en"])
def test_home_route_applies_one_gate_to_structured_requests_and_titles(language: str) -> None:
    from functools import partial

    from dante.modules.intelligence.application.interpretation_routes import home_route

    it = language == "it"
    subject = make(
        "Per Legno preferisco dedicare venti minuti"
        if it
        else "For Wood I prefer to spend twenty minutes",
        language,
    )
    move = make(
        "Mi sposti solo Trama del 2090-03-07 alle 14?"
        if it
        else "Would you move just Weave on 2090-03-07 to 14?",
        language,
    )
    availability = make(
        "Domani mi puoi trovare 45 minuti liberi dalle 15 alle 18?"
        if it
        else "Tomorrow would you find me 45 free minutes from 3 pm to 6 pm?",
        language,
    )
    title = make(
        "Mi aggiungi un evento chiamato Trama domani alle 14 per 30 minuti?"
        if it
        else "Can you add an event named Weave tomorrow at 14 for 30 minutes?",
        language,
    )
    for current, attached, writing, local, excluded in product((False, True), repeat=5):
        allowed = current and not (attached or writing or local)

        select = partial(
            home_route,
            current=current,
            contextual=attached,
            writing=writing,
            agenda_only=local,
            memory_excluded=excluded,
            personal_hint=lambda _: False,
            native_personal=lambda: False,
        )

        for source in (subject, move, availability):
            plan: NativePlan[None] = home_plan(source, lambda *_: None, quoted=False)
            decision = select(plan, "dialogue")
            expected = (
                "clarify"
                if not allowed
                else "silent"
                if excluded and source is subject
                else "interpret"
            )
            assert decision.route == expected
            assert bool(decision.projection) == (expected == "interpret")
            assert not decision.allow_title
            for native in ("read", "simulate", "mixed", "discussion", "silent", "personal"):
                protected = select(plan, native)
                assert protected.route == native
                assert not protected.projection
                assert not protected.allow_title
        for separator in (". ", " e " if it else " and "):
            undated = make(
                ("Alle 16, sposta Cera" if it else "At 16, reschedule Wax")
                + separator
                + (
                    "ricorda che per questa attività preferisco 35 minuti"
                    if it
                    else "remember that for this activity I prefer 35 minutes"
                ),
                language,
            )
            gap = select(home_plan(undated, lambda *_: None, quoted=False), "dialogue")
            assert gap.route == "clarify"
            assert not gap.projection
            assert not gap.allow_title
            assert gap.local_schedule_gap == allowed
        assert (
            select(home_plan(title, lambda *_: None, quoted=False), "dialogue").allow_title
            == allowed
        )
        assert (
            select(home_plan(subject, lambda *_: None, quoted=False), "propose").route == "propose"
        )
        # Another owner changed the native disposition. Never reinterpret that decision.
        move_plan: NativePlan[None] = home_plan(move, lambda *_: None, quoted=False)
        assert select(move_plan, "propose").route == "propose"
        assert not select(move_plan, "propose").projection
        # A generic title match must not absorb a qualifier in the original plan.
        (item,) = move_plan.graph.parts
        generic = replace(
            move_plan,
            graph=replace(
                move_plan.graph,
                parts=(replace(item, goal="propose", state=State.READY, reason="native"),),
            ),
        )
        assert select(generic, "propose").route == ("interpret" if allowed else "propose")


@pytest.mark.parametrize("language", ["it", "en"])
def test_shared_activity_requires_one_preceding_explicit_move(language: str) -> None:
    from dante.modules.memory.admission import Pair, mixed_turn

    it = language == "it"
    move = "Domani alle 16, sposta Rame e argilla" if it else "Tomorrow at 16, move Copper and clay"
    other = "Sposta Tela domani alle 15" if it else "Move Canvas tomorrow at 15"
    pointer = "la stessa attività" if it else "the same activity"
    linked = (
        f"Ricordati che per {pointer} preferisco riservare venti minuti la sera"
        if it
        else f"Remember that for {pointer} I prefer to spend twenty minutes in the evening"
    )
    for connector in (". ", "; ", ", e poi " if it else ", and then "):
        text = move + connector + linked
        source = make(text, language)
        pair = mixed_turn(text, source.accepted, source.zone)
        assert isinstance(pair, Pair)
        assert pair.shared_activity
        graph = pair.graph(source)
        assert graph
        first, second = graph.parts
        assert graph.links == (Link(first.ref, second.ref, Relation.REQUIRES),)
        assert graph.affected(frozenset({first.ref})) == frozenset({first.ref, second.ref})
        assert graph.affected(frozenset({second.ref})) == frozenset({second.ref})
        assert not pair.graph(make(text, language, external=True))
        assert not pair.graph(make(text.replace("16", "14"), language))
        assert not pair.graph(make(text + (" se libero" if it else " if free"), language))
        for name in ("Studio 3D", "Beta (A)", "Q7 + R4"):
            for reference in (
                ("questa attività", "quell\u2019attività")
                if it
                else ("this activity", "that activity")
            ):
                variant = text.replace("Rame e argilla" if it else "Copper and clay", name).replace(
                    pointer, reference
                )
                result = mixed_turn(variant, source.accepted, source.zone)
                assert isinstance(result, Pair), variant
                assert result.request.title == name
                assert result.graph(make(variant, language))

        for invalid in (
            linked + connector + move,
            other + connector + text,
            text.replace("Ricordati che " if it else "Remember that ", ""),
            text.replace(pointer, "quella" if it else "it"),
            text.replace(pointer, "quella serie" if it else "that series"),
            "«" + text + "»",
            text + (" se possibile" if it else " if possible"),
        ):
            assert not mixed_turn(invalid, source.accepted, source.zone), invalid


@pytest.mark.parametrize(
    "text",
    [
        "Controlla la mia agenda per domani",
        "Mostrami il calendario di domani",
        "Fammi vedere il calendario di domani",
        "Puoi consultare la mia agenda per domani?",
        "What appointments do I have tomorrow?",
        "Could you check my calendar tomorrow?",
    ],
)
def test_agenda_variants_resolve_the_same_day_without_a_write(text: str) -> None:
    expected = parse_ask("Agenda domani", NOW.date(), None)
    assert expected
    assert expected.day == NOW.date() + timedelta(days=1)
    assert parse_ask(text, NOW.date(), None) == expected
    assert not parse_ask(text + " e sposta il primo", NOW.date(), None)


@pytest.mark.parametrize(
    ("text", "lower", "upper"),
    [
        ("Sono libera stasera dopo le 15?", 1080, 1440),
        ("Am I free tonight after 14?", 1080, 1440),
        ("Sono libero stasera dalle 17 alle 20?", 1080, 1200),
        ("Sono libero stasera alle 21?", 1260, 1261),
        ("Sono libero stasera alle 9?", None, None),
        ("What do I have tonight from 10 to 11?", None, None),
    ],
)
def test_evening_is_a_constraint_on_the_whole_read(
    text: str, lower: int | None, upper: int | None
) -> None:
    reading = parse_ask(text, NOW.date(), None)
    assert reading
    if lower is None:
        assert reading.day is None
    else:
        assert reading.day == NOW.date()
        assert (reading.after, reading.before) == (lower, upper)


def test_title_boundaries_hold_across_independent_calendar_interpreters() -> None:
    from dante.modules.intelligence.application.change_intent import changes
    from dante.modules.intelligence.application.timeline_intent import extraction

    for name, clock in product(("Restauro", "Orto", "Volontariato"), ("10", "16")):
        for verb, extras, tail in (
            (
                "Crea evento",
                (
                    "con colore verde",
                    "di colore verde",
                    "col promemoria",
                    "e avverti gli altri",
                    "aggiungendo un avviso",
                    "con descrizione porta tutto",
                    "e metti un promemoria",
                    "e invitami anche Anna",
                ),
                f"domani alle {clock} per 30 minuti",
            ),
            (
                "Create event",
                ("and invite John", "with a reminder", "and set an alert"),
                f"tomorrow at {clock} for 30 minutes",
            ),
        ):
            plain = f"{verb} {name} {tail}"
            assert parse(plain, NOW.date())
            for extra in extras:
                text = f"{verb} {name} {extra} {tail}"
                assert not parse(text, NOW.date()), text
                assert not changes(text, NOW.date()), text
                assert not changes(plain + "; " + text, NOW.date()), text
                assert not extraction(text, NOW.date()), text
                assert home_plan(make(text), lambda *_: None, quoted=False).route != "propose"


@pytest.mark.parametrize("language", ["it", "en"])
def test_split_or_resolved_plan_cannot_be_replaced_by_a_masked_request(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, home_route

    original = make(
        "Domani mi trovi 32 minuti liberi dalle 14 alle 18? Non spostare niente."
        if language == "it"
        else "Tomorrow find me 32 free minutes from 2 pm to 6 pm. Do not move anything.",
        language,
    )
    assert build(original)
    unresolved: NativePlan[None] = home_plan(original, lambda *_: None, quoted=False)
    (first,) = unresolved.graph.parts
    second = replace(first, ref=uuid4(), goal="watch", state=State.BLOCKED, reason="access")
    for parts in ((first, second), (second, first), (replace(first, state=State.READY),)):
        plan = replace(unresolved, graph=ClauseGraph(original, parts))
        route = home_route(
            plan,
            "dialogue",
            current=True,
            contextual=False,
            writing=False,
            agenda_only=False,
            memory_excluded=False,
            personal_hint=lambda _: False,
            native_personal=lambda: False,
        )
        assert route.route == "clarify"
        assert not route.projection
        assert not route.allow_title

    command = (
        "Controlla se domani dalle 14 alle 18 ho 32 minuti liberi."
        if language == "it"
        else "Check tomorrow from 2 pm to 6 pm for 32 free minutes."
    )
    for gap in (" ", "   ", "\t", "\u00a0 "):
        turn = make(command.replace(" ", gap), language)
        native: NativePlan[None] = home_plan(turn, lambda *_: None, quoted=False)
        assert native.route == "availability"
        assert not native.permits_interpretation(native.route)
        decision = partition(turn, Scope(own_calendar=True))
        assert decision.intent
        assert decision.intent.duration_minutes == 32
        assert decision.graph.intake is turn


@pytest.mark.parametrize("language", ["it", "en"])
def test_dated_occurrence_never_absorbs_a_second_coordinate(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import build, restricted
    from dante.modules.intelligence.application.turn_policy import instance_request

    en = language == "en"
    subject = "North Studio" if en else "Studio Nord"
    date = "on 2090-03-07" if en else "del 2090-03-07"
    time = "to 15" if en else "alle 15"
    verb = "Move only" if en else "Sposta solo"
    modal = "Would you move just" if en else "Mi sposti solo"
    extras = (
        ("today", "on 2090-03-06", "for 18 minutes", "at 11")
        if en
        else ("oggi", "del 2090-03-06", "di 18 minuti", "alle 11")
    )
    for gap in (" ", "   ", "\t"):
        native = make(f"{verb} {subject} {date} {time}".replace(" ", gap), language)
        resolved = instance_request(native)
        assert resolved
        assert resolved.title == subject
        assert not build(native)
        for extra in extras:
            for action, tail in ((verb, ""), (modal, "?")):
                turn = make(
                    f"{action} {subject} {extra} {date} {time}{tail}".replace(" ", gap), language
                )
                assert not instance_request(turn)
                assert not build(turn)
                assert restricted(turn)
                assert not partition(turn, Scope(own_calendar=True)).preview
                assert home_plan(turn, lambda *_: None, quoted=False).route not in {
                    "propose",
                    "simulate",
                }


@pytest.mark.parametrize("closed", [State.SUPERSEDED, State.BLOCKED, State.UNSUPPORTED])
@pytest.mark.parametrize("relation", [Relation.WHEN, Relation.REQUIRES, Relation.LIMITS])
def test_revision_does_not_restore_authority_to_a_closed_dependent(
    closed: State, relation: Relation
) -> None:
    turn = make("Leggi. Avvisa. Proponi.")
    a, b, c = tuple(
        Part(turn.key(s.ref, "work"), (s.ref,), "work", State.READY, "ok", 1) for s in turn.segments
    )
    b = replace(b, state=closed, reason="closed")
    graph = ClauseGraph(
        turn,
        (a, b, c),
        (
            Link(a.ref, b.ref, relation, "verified" if relation is Relation.WHEN else None),
            Link(b.ref, c.ref, Relation.REQUIRES),
        ),
    )
    changed = frozenset({a.ref})
    revised = revise(graph, changed, 1)
    assert revised.state is RevisionState.UPDATED
    assert revised.invalidated == {a.ref, b.ref, c.ref}
    assert revised.graph.parts[1] is b
    assert revised.graph.parts[2].state is State.NEEDS_INPUT
    assert not revised.graph.ordered()
    assert revise(graph, frozenset({b.ref}), 1).state is RevisionState.TERMINAL
    assert revise(graph, changed, 1, uncertain=frozenset({b.ref})).state is RevisionState.RECONCILE


@pytest.mark.parametrize("language", ["it", "en"])
def test_open_scopes_across_constituent_orders_and_unrepresented_conditions(language: str) -> None:
    from dante.modules.intelligence.application.interpretation_routes import home_route

    en = language == "en"
    details = (
        ("tomorrow", "from 9 am to 11 am", "an hour free")
        if en
        else ("domani", "dalle 9 alle 11", "un\u2019ora libera")
    )
    requests = (
        ("would I have", "can you find me", "could you check whether")
        if en
        else ("avrei", "mi cercheresti", "riesci a verificare se")
    )
    cases = [
        (gap.join(sequence), " unless it rains?" if en else " se non piove?")
        for request in requests
        for sequence in permutations((request, *details))
        for gap in (", ", "  ")
    ]
    verbs = (
        ("Can you move", "Would you reschedule") if en else ("Riesci a spostare", "Mi riprogrammi")
    )
    for title, verb in product(
        ("Restauro 3D", "Mosaico", "Piano e voce", "A7", "North Studio"), verbs
    ):
        target = ("only " + title + " on " if en else "solo " + title + " del ") + "2091-02-14"
        time = "to 11:10" if en else "alle 11:10"
        cases.extend(
            ("  ".join(order), " only if approved?" if en else " solo se approvato?")
            for order in ((time, verb, target), (verb, target, time), (verb, time, target))
        )
    for body, condition in cases:
        for suffix in ("?", condition):
            turn = make(body + suffix, language)
            native = home_plan(
                turn,
                lambda question, today: parse_ask(question, today, None, prior_kind="follow"),
                quoted=False,
            )
            selected = home_route(
                native,
                native.route,
                current=True,
                contextual=False,
                writing=False,
                agenda_only=False,
                memory_excluded=False,
                personal_hint=lambda _: False,
                native_personal=lambda: False,
            )
            assert not selected.allow_title
            if suffix == "?":
                assert selected.route == "interpret", turn.text
                assert selected.projection
                assert selected.projection.current()
            else:
                assert not selected.projection
                assert selected.route in {"clarify", "availability"}
                if selected.route == "availability":
                    decision = partition(turn, Scope(15, True, True))
                    assert not decision.intent
                    assert decision.graph.parts[0].reason == "residual_scope"
