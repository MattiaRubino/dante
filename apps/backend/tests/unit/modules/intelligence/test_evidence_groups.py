"""Coverage, dependency closure and presentation under pressure."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.conversation import Source, select_context
from dante.modules.intelligence.application.evidence import (
    Effect,
    EvidenceBundle,
    Fact,
    Gap,
    Need,
    Predicate,
    Reading,
    SourceSlice,
    evaluate,
)
from dante.modules.intelligence.application.source_pages import Change, Origin, Page, Scope, scan
from dante.modules.intelligence.contracts.context import (
    ContextReadinessState,
)
from dante.modules.intelligence.contracts.context import (
    InformationGuarantee as Guarantee,
)

NOW = datetime(2027, 1, 14, 10, tzinfo=UTC)
DAY = timedelta(days=1)


def scope() -> Scope:
    calendar = uuid7()
    need = Need(
        uuid7(), uuid7(), uuid7(), "simulate", frozenset({calendar}), NOW, NOW, Predicate.OCCUPIED
    )
    return Scope(need, uuid7(), calendar, 1, 1, b"cut")


def fact(effect: Effect = Effect.OCCUPIED) -> Fact:
    return Fact(uuid7(), uuid7(), effect, NOW - DAY, NOW - DAY)


def test_purchase_is_not_current_possession_and_late_sale_is_a_counterexample() -> None:
    s = scope()
    bought = fact(Effect.PURCHASE)
    held = fact(Effect.HOLDS)
    sold = replace(
        fact(Effect.TRANSFER), effective=NOW, recorded=NOW + DAY, replaces=frozenset({held.ref})
    )
    source = SourceSlice(s.collection, b"cut", Guarantee.EXACT, Guarantee.EXACT, True)

    def assess(predicate: Predicate, days: int = 1) -> EvidenceBundle:
        need = replace(s.need, predicate=predicate, known=NOW + days * DAY)
        return evaluate(need, (Reading(need, source, (bought, held, sold)),))

    assert assess(Predicate.PURCHASE).support == {bought.root}
    assert assess(Predicate.POSSESSION, 0).support == {held.root}
    current = assess(Predicate.POSSESSION)
    assert not current.support
    assert current.counter == {sold.root}
    assert current.complete


def test_missing_note_and_conflicting_revisions_cannot_be_ranked_away() -> None:
    s = scope()
    source = SourceSlice(s.collection, b"cut", Guarantee.EXACT, Guarantee.EXACT, True)
    item = replace(fact(), requires=frozenset({uuid7()}))
    result = evaluate(s.need, (Reading(s.need, source, (item,)),))
    assert not result.support
    assert Gap.CHALLENGE in result.unresolved
    earlier = fact()
    correction = fact(Effect.CORRECTION)
    disputed = evaluate(s.need, (Reading(s.need, source, (earlier, correction)),))
    assert Gap.CONFLICT in disputed.unresolved
    assert not disputed.complete


def test_unreadable_source_wrong_owner_and_approximate_reader_do_not_prove_absence() -> None:
    s = scope()
    hidden = replace(s.need, owner=uuid7())
    source = SourceSlice(
        s.collection, b"cut", Guarantee.BEST_EFFORT, Guarantee.EXACT, True, allow_count=True
    )
    for reading in (Reading(hidden, source, (fact(),)), Reading(s.need, source, ())):
        result = evaluate(s.need, (reading,))
        assert not result.complete
        assert result.count() is None
        assert not result.support
    empty = Reading(s.need, replace(source, advertised=Guarantee.EXACT), ())
    assert evaluate(s.need, (empty,)).count() == 0


def test_two_copies_share_the_same_required_correction_and_original() -> None:
    s = scope()
    origin = SourceSlice(
        s.collection, b"one", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True
    )
    note = replace(fact(Effect.CORRECTION), recorded=NOW)
    first = replace(fact(), requires=frozenset({note.ref}))
    duplicate = replace(first, ref=uuid7())
    for rows in [(first, duplicate), (first, duplicate, replace(note, recorded=NOW + DAY))]:
        missing = evaluate(s.need, (Reading(s.need, origin, rows),))
        assert Gap.CHALLENGE in missing.unresolved
        assert not missing.support
        assert missing.count() is None
    reviewed = evaluate(s.need, (Reading(s.need, origin, (first, duplicate, note)),))
    assert reviewed.required == {first.ref, duplicate.ref, note.ref}
    assert reviewed.counter == {note.root}
    assert not reviewed.complete
    assert not reviewed.support
    assert Gap.CONFLICT in reviewed.unresolved
    independent = evaluate(
        s.need,
        (
            Reading(
                s.need,
                origin,
                (replace(first, requires=frozenset()), replace(duplicate, requires=frozenset())),
            ),
        ),
    )
    assert independent.count() == 1


def test_individually_current_sources_do_not_imply_coherent_feasibility() -> None:
    s = scope()
    calendar = SourceSlice(
        s.collection, b"calendar", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True
    )
    offer = replace(calendar, source=uuid7(), revision=b"offer")
    query = replace(s.need, sources=frozenset({calendar.source, offer.source}))
    left = Reading(query, calendar, ())
    right = Reading(query, offer, (fact(),))
    assert left.source.closed
    assert right.source.closed
    separate = evaluate(query, (left, right))
    assert not separate.complete
    assert not separate.support
    assert separate.count() is None
    assert Gap.STALE in separate.unresolved
    failed = replace(
        left, source=replace(calendar, gaps=frozenset({Gap.UNAVAILABLE}), exhausted=False)
    )
    unknown = evaluate(query, (failed, replace(right, facts=())), coherent=True)
    assert not unknown.complete
    assert unknown.count() is None
    assert Gap.UNAVAILABLE in unknown.unresolved


def test_missing_calendar_and_noncoherent_snapshots_never_close_an_aggregate() -> None:
    s = scope()
    other = uuid7()
    need = replace(s.need, sources=frozenset({s.collection, other}))
    source = SourceSlice(s.collection, b"cut", Guarantee.EXACT, Guarantee.EXACT, True)
    first = Reading(need, source, (fact(),))
    second = Reading(need, replace(source, source=other), ())
    assert not evaluate(need, (first,)).complete
    assert not evaluate(need, (first, second)).complete
    closed = evaluate(need, (first, second), coherent=True)
    assert closed.complete
    assert closed.count() is None


def test_sibling_readers_share_page_and_change_budget_before_io() -> None:
    from dante.modules.intelligence.application.context_composition import AcquisitionBudget

    s = scope()
    calls: list[str | None] = []
    budget = AcquisitionBudget(pages=3, items=10, deadline=datetime.now(UTC) + DAY)

    def fetch(cursor: str | None) -> Page:
        calls.append(cursor)
        return Page(s, cursor, "next" if cursor is None else None, ())

    assert scan(
        s, fetch, lambda: s, max_pages=2, max_changes=6, budget=budget
    ).reading.source.closed
    second = replace(s, need=replace(s.need, ref=uuid7()))
    refused = scan(second, fetch, lambda: second, max_pages=2, max_changes=6, budget=budget)
    assert not refused.reading.source.closed
    assert calls == [None, "next"]


def test_empty_page_then_mixed_origins_and_out_of_order_removal() -> None:
    s = scope()
    new = Change(fact(), Origin.INDEPENDENT, 1)
    echo = Change(fact(), Origin.ECHO, 1)
    unknown = Change(fact(), Origin.UNKNOWN, 1)
    old = Change(fact(), Origin.INDEPENDENT, 1)
    pages: dict[str | None, Page] = {
        None: Page(s, None, "next", ()),
        "next": Page(
            s, "next", "last", (new, echo, unknown, replace(old, revision=2, withdrawn=True))
        ),
        "last": Page(s, "last", None, (new, old)),
    }
    result = scan(s, pages.get, lambda: s, max_pages=3, max_changes=6)
    assert result.independent == {new.fact.root}
    assert result.reading.source.closed
    assert result.reading.facts == (new.fact, echo.fact, unknown.fact)
    assert evaluate(s.need, (result.reading,)).count() is None


@pytest.mark.parametrize(
    "reason",
    [
        "missing",
        "partial",
        "cycle",
        "filters",
        "owner",
        "policy",
        "snapshot",
        "limit",
        "order",
        "connection",
        "generation",
        "revoked",
    ],
)
def test_failed_scan_never_exposes_uncommitted_rows(reason: str) -> None:
    s = scope()
    change = Change(fact(), Origin.INDEPENDENT, 1)
    pages: dict[str | None, Page] = {None: Page(s, None, "next", (change,))}
    switched = {
        "filters": replace(s, filters=("other",)),
        "owner": replace(s, need=replace(s.need, owner=uuid7())),
        "policy": replace(s, policy=2),
        "snapshot": replace(s, snapshot=b"other"),
        "order": replace(s, order="desc"),
        "connection": replace(s, connection=uuid7()),
        "generation": replace(s, generation=2),
    }
    if reason != "missing":
        pages["next"] = Page(
            switched.get(reason, s),
            "next",
            "next" if reason == "cycle" else None,
            (),
            partial=reason == "partial",
        )
    grants = iter([s, s, None if reason == "revoked" else s])
    result = scan(
        s, pages.get, lambda: next(grants), max_pages=3, max_changes=0 if reason == "limit" else 4
    )
    assert result.reading.source.gaps
    assert not result.reading.source.closed
    assert not result.reading.facts
    assert not result.independent


def test_short_window_cannot_leave_only_the_affirmative_half() -> None:
    body = "The camera is available. " + ("Details. " * 120) + "Actually, it is not available."
    sources = (Source(uuid7(), 8, "Camera", body),)
    query = "Remember the camera?"
    result = select_context(query, sources, current=query, system="system", ceiling=275)
    assert result.readiness == ContextReadinessState.NEEDS_CLARIFICATION
    assert not result.pairs
    full = select_context(query, sources, current=query, system="system", ceiling=4000)
    assert full.pairs[0].assistant == body
    assert full.counters == {sources[0].ref}


def test_cyclic_dependency_cannot_authorize_even_one_example() -> None:
    s = scope()
    source = SourceSlice(
        s.collection, b"cut", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True
    )
    a, b = fact(), fact()
    loop = (replace(a, requires=frozenset({b.ref})), replace(b, replaces=frozenset({a.ref})))
    blocked = evaluate(s.need, (Reading(s.need, source, loop),))
    assert Gap.CYCLE in blocked.unresolved
    assert not blocked.support
    assert blocked.count() is None


def test_repeated_origin_is_one_example_even_after_downgrade() -> None:
    s = scope()
    source = SourceSlice(
        s.collection, b"cut", Guarantee.EXACT, Guarantee.BEST_EFFORT, True, allow_count=True
    )
    a, b, c = fact(), fact(), fact()
    rows = (a, b, c, replace(a, ref=uuid7()))
    result = evaluate(s.need, (Reading(s.need, source, rows),))
    assert result.support == {a.root, b.root, c.root}
    assert not result.complete
    assert result.count() is None


@pytest.mark.parametrize("reason", ["timeout", "duplicate", "cycle"])
def test_failed_continuation_after_empty_page_keeps_source_closed_to_use(reason: str) -> None:
    s = scope()
    changes = Change(fact(), Origin.INDEPENDENT, 1)
    visited: list[str | None] = []

    def fetch(cursor: str | None) -> Page:
        visited.append(cursor)
        if cursor is None:
            return Page(s, None, "second", ())
        if reason == "timeout":
            raise TimeoutError
        if reason == "cycle":
            return Page(s, cursor, cursor, (changes,))
        return Page(s, cursor, None, (changes, replace(changes, withdrawn=True)))

    result = scan(s, fetch, lambda: s, max_pages=3, max_changes=2)
    assert visited == [None, "second"]
    assert result.reading.source.gaps == {
        {"timeout": Gap.UNAVAILABLE, "duplicate": Gap.CONFLICT, "cycle": Gap.CYCLE}[reason]
    }
    assert not result.reading.facts
    assert not result.independent
