"""Coverage, dependency closure and presentation under pressure."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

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
from dante.modules.intelligence.application.source_pages import (
    Change,
    Interpretation,
    Origin,
    Page,
    Scope,
    Snapshot,
    scan,
)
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


@pytest.mark.parametrize("conflict", ["withdrawal", "origin", "content"])
def test_conflicting_redelivery_of_an_older_revision_invalidates_all_orders(conflict: str) -> None:
    from itertools import permutations

    s = scope()
    first = Change(fact(), Origin.INDEPENDENT, 1)
    different = {
        "withdrawal": replace(first, withdrawn=True),
        "origin": replace(first, origin=Origin.ECHO),
        "content": replace(first, fact=replace(first.fact, root=uuid7())),
    }[conflict]
    latest = replace(first, revision=2)
    for a, b, c in permutations((first, different, latest)):
        pages = {
            None: Page(s, None, "a", (a,)),
            "a": Page(s, "a", "b", (b,)),
            "b": Page(s, "b", None, (c,)),
        }
        read = scan(s, pages.get, lambda: s, max_pages=3, max_changes=3)
        assert not read.reading.facts
        assert not read.independent
        assert read.reading.source.gaps == {Gap.CONFLICT}


@pytest.mark.parametrize(
    "reason", ["missing", "cursor", "withdrawn", "parser", "definition", "old_row"]
)
def test_failed_three_page_rebuild_requires_a_fresh_authorized_cut(reason: str) -> None:
    version = Interpretation(uuid7(), uuid7())
    initial = replace(scope(), interpretation=version)
    revised = (
        replace(version, parser=uuid7())
        if reason == "parser"
        else replace(version, definition=uuid7())
    )
    old = Change(fact(), Origin.INDEPENDENT, 1, interpretation=version)
    calls: list[str | None] = []
    current: Scope | None = initial

    def fetch(cursor: str | None) -> Page | None:
        nonlocal current
        calls.append(cursor)
        if cursor is None:
            return Page(initial, None, "two", (old,))
        if cursor == "two":
            if reason == "missing":
                return None
            if reason == "cursor":
                return Page(initial, "invalid", "three", ())
            if reason == "withdrawn":
                current = None
            if reason in {"parser", "definition"}:
                current = replace(initial, interpretation=revised)
            return Page(initial, cursor, "three", ())
        return Page(initial, cursor, None, (replace(old, interpretation=revised),))

    blocked = scan(initial, fetch, lambda: current, max_pages=3, max_changes=4)
    assert blocked.reading.source.gaps == {Gap.INCOMPLETE if reason == "missing" else Gap.STALE}
    assert not blocked.reading.facts
    assert not blocked.independent
    assert calls == ([None, "two", "three"] if reason == "old_row" else [None, "two"])

    new = replace(initial, interpretation=revised, generation=2, snapshot=b"fresh")
    fresh = Change(fact(), Origin.INDEPENDENT, 1, interpretation=revised)
    pages = {
        None: Page(new, None, "first", (fresh,)),
        "first": Page(new, "first", "last", ()),
        "last": Page(new, "last", None, (fresh,)),
    }
    result = scan(new, pages.get, lambda: new, max_pages=3, max_changes=2)
    assert result.reading.source.closed
    assert result.reading.facts == (fresh.fact,)
    assert result.independent == {fresh.fact.root}
    replay = scan(
        new, lambda _: Page(new, None, None, (old,)), lambda: new, max_pages=1, max_changes=1
    )
    assert not replay.reading.facts
    assert replay.reading.source.gaps == {Gap.STALE}


@pytest.mark.parametrize("clock", ["effective", "recorded"])
def test_fold_is_a_real_boundary_for_source_knowledge_and_material_time(clock: str) -> None:
    from zoneinfo import ZoneInfo

    early = datetime(2026, 10, 25, 2, 30, tzinfo=ZoneInfo("Europe/Rome"))
    late = early.replace(fold=1)
    s = scope()
    source = SourceSlice(
        s.collection, b"cut", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True
    )
    point = replace(fact(), effective=early, recorded=early)
    later = (
        replace(point, effective=late) if clock == "effective" else replace(point, recorded=late)
    )
    query = replace(s.need, at=early, known=early)
    expanded = replace(query, at=late) if clock == "effective" else replace(query, known=late)
    assert evaluate(query, (Reading(query, source, (later,)),)).count() == 0
    assert evaluate(expanded, (Reading(expanded, source, (later,)),)).count() == 1
    assert evaluate(query, (Reading(expanded, source, (point,)),)).count() is None
    as_utc = replace(query, at=early.astimezone(UTC), known=early.astimezone(UTC))
    assert evaluate(query, (Reading(as_utc, source, (point,)),)).count() == 1
    assert (
        Gap.CONFLICT in evaluate(expanded, (Reading(expanded, source, (point, later)),)).unresolved
    )


def test_source_scope_rejects_untyped_authority_at_each_page_boundary() -> None:
    from typing import Any, cast
    from unittest.mock import Mock

    s = scope()

    for invalid in (
        replace(s, generation=True),
        replace(s, policy=True),
        replace(s, count=cast(Any, 0)),
        replace(s, guarantee=cast(Any, s.guarantee.value)),
    ):
        for stage in ("request", "read", "page", "release"):
            requested = invalid if stage == "request" else s
            live = iter((invalid if stage == "read" else s, invalid if stage == "release" else s))
            fetch = Mock(return_value=Page(invalid if stage == "page" else s, None, None, ()))
            result = scan(requested, fetch, live.__next__, max_pages=1, max_changes=1)
            assert not result.reading.source.closed
            assert fetch.call_count == int(stage in ("page", "release"))


def test_multisource_closure_requires_explicit_coherence_and_count_rights() -> None:
    from typing import Any, cast

    s = scope()
    source = SourceSlice(
        s.collection, b"cut", Guarantee.EXACT, Guarantee.EXACT, True, allow_count=True
    )
    extra = replace(source, source=uuid7())
    need = replace(s.need, sources=frozenset((source.source, extra.source)))
    first, second = Reading(need, source, (fact(),)), Reading(need, extra, ())
    truthy: Any = 1
    for pair in ((first, second), (second, first)):
        assert evaluate(need, pair, coherent=True).count() == 1
        assert evaluate(need, pair, coherent=truthy).count() is None
    for bad in (
        replace(source, allow_count=truthy),
        replace(source, exhausted=truthy),
        replace(source, achieved=cast(Any, source.achieved.value)),
    ):
        assert evaluate(need, (replace(first, source=bad), second), coherent=True).count() is None


def test_duplicate_readings_cannot_upgrade_authority_by_arrival_order() -> None:
    from typing import Any

    s = scope()
    source = SourceSlice(
        s.collection,
        b"cut",
        Guarantee.BOUNDED_COMPLETE,
        Guarantee.BOUNDED_COMPLETE,
        True,
        allow_count=True,
    )
    valid = Reading(s.need, source, (fact(),))
    alias: Any = 1
    for invalid in (
        replace(source, allow_count=alias),
        replace(source, exhausted=alias),
        replace(source, advertised=alias),
        replace(source, achieved=Guarantee.EXACT),
        replace(source, allow_count=False),
    ):
        altered = replace(valid, source=invalid)
        for pair in ((valid, altered), (altered, valid)):
            result = evaluate(s.need, pair)
            assert not result.complete
            assert result.count() is None
            assert not result.support
    assert evaluate(s.need, (valid, valid)).count() == 1
    upgraded = replace(valid, source=replace(source, achieved=Guarantee.EXACT))
    assert not evaluate(s.need, (upgraded,)).complete


def test_scope_loss_during_page_checks_and_malformed_batches_release_nothing() -> None:
    from typing import Any
    from unittest.mock import Mock

    s = scope()
    item = Change(fact(), Origin.INDEPENDENT, 1)
    first = Page(s, None, "next", (item,))
    last = Page(s, "next", None, ())
    for fail in (TimeoutError(), ConnectionError()):
        for stage in range(3):
            fetch = Mock(side_effect=[first, last])
            current = Mock(side_effect=[s] * stage + [fail])
            result = scan(s, fetch, current, max_pages=2, max_changes=2)
            assert fetch.call_count == stage
            assert not result.reading.facts
            assert not result.independent
            assert result.reading.source.gaps == {Gap.UNAVAILABLE}

    null: Any = None
    mutable: Any = [item]
    malformed: tuple[Any, ...] = (
        object(),
        replace(last, changes=mutable),
        replace(last, changes=(null,)),
        replace(last, changes=(replace(item, fact=null),)),
    )
    for bad in malformed:
        result = scan(s, Mock(side_effect=[first, bad]), lambda: s, max_pages=2, max_changes=2)
        assert not result.reading.source.closed
        assert not result.reading.facts
        assert not result.independent
    bad_fields: Any = ["scope"]
    for invalid in (
        replace(s, filters=bad_fields),
        replace(s, filters=("",)),
        replace(s, order=" "),
    ):
        fetch = Mock()
        result = scan(invalid, fetch, Mock(return_value=invalid), max_pages=2, max_changes=2)
        assert not result.reading.source.closed
        fetch.assert_not_called()


@pytest.mark.parametrize(
    ("predicate", "effect"),
    [
        (Predicate.PURCHASE, Effect.PURCHASE),
        (Predicate.OCCUPIED, Effect.OCCUPIED),
        (Predicate.POSSESSION, Effect.HOLDS),
    ],
)
def test_adopted_edition_is_independent_of_publication_order_and_snapshot(
    predicate: Predicate, effect: Effect
) -> None:
    from dante.modules.intelligence.application.evidence import Adoption

    s = scope()
    clause = fact(effect)
    exception = replace(fact(effect), replaces=frozenset({clause.ref}))
    newer = fact(effect)
    binding = Adoption(
        s.collection, uuid7(), uuid7(), NOW - DAY, NOW + DAY, NOW, frozenset({exception.ref})
    )
    need = replace(s.need, predicate=predicate, adoptions=(binding,))
    source = SourceSlice(
        s.collection,
        b"cut",
        Guarantee.EXACT,
        Guarantee.EXACT,
        True,
        allow_count=True,
        edition=binding.edition,
    )
    valid = Reading(need, source, (clause, exception))
    published = Reading(need, replace(source, edition=uuid7()), (newer,))
    for pair in ((valid, published), (published, valid)):
        result = evaluate(need, pair)
        assert result.complete
        assert result.support == {exception.root}
        assert result.required == {clause.ref, exception.ref}
        assert result.sources == (source,)
        assert result.count() == 1
    for missing in (
        (published,),
        (replace(valid, facts=(clause,)),),
        (replace(valid, source=replace(source, edition=None)),),
        (replace(valid, facts=(clause, replace(exception, recorded=NOW + DAY))),),
        (replace(valid, source=replace(source, exhausted=False)),),
        (replace(valid, source=replace(source, gaps=frozenset({Gap.UNAVAILABLE}))),),
    ):
        result = evaluate(need, missing)
        assert not result.complete
        assert not result.support
        assert result.count() is None
    other = uuid7()
    extended = replace(need, sources=need.sources | {other})
    wrong = Reading(extended, replace(source, source=other, edition=None), (exception,))
    result = evaluate(
        extended, (replace(valid, need=extended, facts=(clause,)), wrong), coherent=True
    )
    assert Gap.CHALLENGE in result.unresolved
    assert not result.support


def test_adoption_is_bound_to_both_clocks_and_each_authorized_page() -> None:
    from dante.modules.intelligence.application.evidence import Adoption

    s = scope()
    binding = Adoption(s.collection, uuid7(), uuid7(), NOW, NOW + DAY, NOW)
    need = replace(s.need, adoptions=(binding,))
    selected = replace(s, need=need, edition=binding.edition)
    newer = replace(selected, need=replace(need, adoptions=(replace(binding, decision=uuid7()),)))
    change = Change(fact(), Origin.INDEPENDENT, 1)
    first = Page(selected, None, "next", (change,))
    last = Page(selected, "next", None, ())
    for invalid in (
        replace(selected, edition=None),
        replace(selected, edition=uuid7()),
        replace(selected, need=replace(need, at=NOW + DAY)),
        replace(selected, need=replace(need, at=NOW - DAY)),
        replace(selected, need=replace(need, known=NOW - DAY)),
    ):
        blocked = scan(
            invalid,
            lambda _: pytest.fail("wrong edition"),
            lambda: pytest.fail("invalid scope reached the owner"),
            max_pages=2,
            max_changes=2,
        )
        assert not blocked.reading.facts
        assert not blocked.independent
    with pytest.raises(ValueError, match="ambiguous_adoption"):
        replace(need, adoptions=(binding, replace(binding, edition=uuid7())))
    for updated in (False, True):

        def fetch(cursor: str | None, changed: bool = updated) -> Page:
            if cursor is None:
                return first
            return replace(last, scope=newer) if changed else last

        snapshot = scan(selected, fetch, lambda: selected, max_pages=2, max_changes=2)
        result = evaluate(need, (snapshot.reading,))
        assert result.complete is not updated
        assert snapshot.independent == (set() if updated else {change.fact.root})
        assert result.support == snapshot.independent
    assert not evaluate(
        newer.need,
        (
            Reading(
                need,
                SourceSlice(
                    s.collection,
                    b"cut",
                    Guarantee.EXACT,
                    Guarantee.EXACT,
                    True,
                    edition=binding.edition,
                ),
                (change.fact,),
            ),
        ),
    ).complete


@pytest.mark.parametrize("reason", ["withdrawn", "missing", "later", "incomplete", "superseded"])
def test_missing_adopted_challenge_cannot_seed_independent_work(reason: str) -> None:
    from dante.modules.intelligence.application.evidence import Adoption

    s = scope()
    mandatory = fact()
    decision = Adoption(s.collection, uuid7(), uuid7(), NOW, None, NOW, frozenset({mandatory.ref}))
    plan = replace(s, need=replace(s.need, adoptions=(decision,)), edition=decision.edition)
    changes = [Change(fact(), Origin.INDEPENDENT, 1)]
    if reason != "missing":
        if reason == "later":
            mandatory = replace(mandatory, effective=NOW + DAY)
        changes.append(Change(mandatory, Origin.INDEPENDENT, 1))
    if reason == "withdrawn":
        changes.append(Change(mandatory, Origin.INDEPENDENT, 2, withdrawn=True))
    if reason == "superseded":
        changes.append(
            Change(replace(fact(), replaces=frozenset({mandatory.ref})), Origin.INDEPENDENT, 1)
        )
    if reason == "incomplete":
        plan = replace(plan, guarantee=Guarantee.BEST_EFFORT)
    page = Page(plan, None, None, tuple(changes))
    snapshot = scan(plan, lambda _: page, lambda: plan, max_pages=1, max_changes=3)
    assert not snapshot.independent
    assert not snapshot.reading.facts
    assert Gap.CHALLENGE in snapshot.reading.source.gaps


def test_equal_authority_deadlines_need_disjoint_current_evidence() -> None:
    from dante.modules.intelligence.application.evidence import Deadline, deadline_conflict

    a, b = uuid7(), uuid7()
    need = replace(
        scope().need,
        sources=frozenset({a, b}),
        predicate=Predicate.REPORTED_DEADLINE,
        purpose="explain_deadline",
    )

    def report(source: UUID, item: Deadline) -> Reading:
        return Reading(
            need, SourceSlice(source, b"cut", Guarantee.EXACT, Guarantee.EXACT, True), (item,)
        )

    left = Deadline(uuid7(), uuid7(), Effect.REPORTED_DEADLINE, NOW - DAY, NOW, due=NOW + DAY)
    right = replace(left, ref=uuid7(), root=uuid7(), due=NOW + 3 * DAY)
    x, y = report(a, left), report(b, right)

    def assess(*rows: Reading) -> object:
        return deadline_conflict(need, rows, coherent=True)

    for rows in [(x, y), (y, x, x)]:
        assert assess(*rows) == (left.due, right.due)
        assert deadline_conflict(need, rows, coherent=False) is None
    fixed = replace(right, ref=uuid7(), due=left.due, replaces=frozenset({right.ref}))
    assert assess(x, replace(y, facts=(right, fixed))) is None
    assert assess(x, replace(y, facts=(right, replace(fixed, recorded=NOW + DAY)))) == (
        left.due,
        right.due,
    )
    for bad in (
        replace(y, facts=()),
        report(b, replace(right, root=left.root)),
        report(b, replace(right, due=left.due)),
        report(b, replace(right, due=NOW.date())),
        report(b, replace(right, effective=NOW + DAY)),
        replace(y, source=replace(y.source, exhausted=False)),
        replace(y, need=replace(need, owner=uuid7())),
        report(b, replace(right, requires=frozenset({uuid7()}))),
        report(b, replace(right, replaces=frozenset({left.ref}))),
    ):
        assert assess(x, bad) is None
    with pytest.raises(ValueError, match="unscoped_deadline"):
        replace(right, due=NOW.replace(tzinfo=None))


@pytest.mark.parametrize("predicate", [Predicate.METHOD, Predicate.REPORTED_DEADLINE])
def test_one_authority_cannot_supply_or_rewrite_another_authoritys_terms(
    predicate: Predicate,
) -> None:
    from dante.modules.intelligence.application.evidence import (
        Adoption,
        Deadline,
        MethodClause,
        resolve_facts,
    )

    a, b = uuid7(), uuid7()
    adoption = tuple(Adoption(key, uuid7(), uuid7(), NOW, None, NOW) for key in (a, b))
    need = replace(scope().need, sources=frozenset({a, b}), predicate=predicate, adoptions=adoption)

    def reading(i: int, *items: Fact) -> Reading:
        owner = adoption[i]
        return Reading(
            need,
            SourceSlice(
                owner.source,
                b"closed",
                Guarantee.EXACT,
                Guarantee.EXACT,
                True,
                edition=owner.edition,
            ),
            items,
        )

    left: Fact
    conflicting: Fact
    if predicate is Predicate.METHOD:
        method = MethodClause(
            uuid7(), uuid7(), Effect.METHOD, NOW, NOW, minimum=20, maximum=60, preparation=5
        )
        left = method
        conflicting = replace(method, ref=uuid7(), root=uuid7(), maximum=50)
    else:
        deadline = Deadline(uuid7(), uuid7(), Effect.REPORTED_DEADLINE, NOW, NOW, due=NOW + DAY)
        left = deadline
        conflicting = replace(deadline, ref=uuid7(), root=uuid7(), due=NOW + 2 * DAY)
    same = replace(left, ref=uuid7(), root=uuid7())
    for second in (
        reading(1),
        reading(1, conflicting),
        reading(1, replace(same, replaces=frozenset({left.ref}))),
        reading(1, replace(same, requires=frozenset({left.ref}))),
    ):
        for pair in ((reading(0, left), second), (second, reading(0, left))):
            bundle, terms = resolve_facts(need, pair, coherent=True)
            assert not terms
            assert not bundle.complete
            assert not bundle.support
    assert len(resolve_facts(need, (reading(0, left), reading(1, same)), coherent=True)[1]) == 2


def test_unresolved_challenges_block_examples_and_reject_mutable_scope() -> None:
    from dante.modules.intelligence.application.evidence import resolve_facts

    s = scope()
    stable = SourceSlice(s.collection, b"cut", Guarantee.EXACT, Guarantee.EXACT, True)
    base = fact()
    for gap in (Gap.CYCLE, Gap.CONFLICT, Gap.STALE, Gap.CHALLENGE):
        second = replace(stable, gaps=frozenset({gap}))
        bundle, live = resolve_facts(s.need, (Reading(s.need, second, (base,)),))
        assert not bundle.support
        assert not live
        assert bundle.count() is None
    with pytest.raises(ValueError, match="unscoped"):
        replace(s.need, sources=set(s.need.sources))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="unscoped"):
        replace(s.need, sources=frozenset())


@pytest.mark.parametrize("concurrent", [False, True])
def test_one_missing_prerequisite_cannot_be_retried_under_new_call_ids(concurrent: bool) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from dante.modules.intelligence.application.context_composition import AcquisitionBudget
    from dante.modules.intelligence.application.evidence import Adoption

    base = scope()
    note = fact()
    subject = replace(fact(), requires=frozenset({note.ref}))
    adoption = Adoption(base.collection, uuid7(), uuid7(), NOW, None, NOW, frozenset({note.ref}))
    original = replace(
        base, need=replace(base.need, adoptions=(adoption,)), edition=adoption.edition
    )
    budget = AcquisitionBudget(pages=2, items=4, deadline=datetime.now(UTC) + DAY)
    calls: list[bytes] = []
    barrier = Barrier(2, timeout=5) if concurrent else None

    def read(request: Scope) -> Snapshot:
        def fetch(cursor: str | None) -> Page:
            calls.append(request.snapshot)
            rows = (subject,) if request.snapshot == original.snapshot else (note, subject)
            return Page(
                request, cursor, None, tuple(Change(item, Origin.INDEPENDENT, 1) for item in rows)
            )

        if barrier is not None and request.snapshot == original.snapshot:
            barrier.wait()
        return scan(request, fetch, lambda: request, max_pages=1, max_changes=2, budget=budget)

    alias = replace(original, need=replace(original.need, ref=uuid7()))
    if concurrent:
        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = list(pool.map(read, (original, alias)))
    else:
        attempts = [read(original), read(alias)]
    assert calls == [original.snapshot]
    assert {gap for result in attempts for gap in result.reading.source.gaps} == {
        Gap.CHALLENGE,
        Gap.BUDGET,
    }
    for result in attempts:
        assert not result.independent
        assert not result.reading.facts
        assert not evaluate(result.reading.need, (result.reading,)).complete

    # A new owner cut can actually supply the prerequisite. Only it can use
    # the remaining allowance, and no data from the incomplete page is reused.
    fresh = replace(original, snapshot=b"new-cut")
    result = read(fresh)
    assert evaluate(fresh.need, (result.reading,)).complete
    assert {item.ref for item in result.reading.facts} == {note.ref, subject.ref}
    assert read(replace(fresh, snapshot=b"third-cut")).reading.source.gaps == {Gap.BUDGET}
    assert calls == [original.snapshot, fresh.snapshot]


def test_acquisition_progress_is_scoped_to_the_question_and_live_evidence() -> None:
    from dante.modules.intelligence.application.context_composition import AcquisitionBudget

    original = scope()
    different = (
        replace(original, need=replace(original.need, subject=uuid7())),
        replace(original, need=replace(original.need, predicate=Predicate.POSSESSION)),
        replace(original, need=replace(original.need, at=NOW - DAY)),
        replace(original, filters=("another authorized range",)),
        replace(original, interpretation=Interpretation(uuid7(), uuid7())),
    )
    budget = AcquisitionBudget(pages=1 + len(different), items=0, deadline=datetime.now(UTC) + DAY)
    calls: list[Scope] = []

    def read(request: Scope, live: Scope) -> Snapshot:
        def fetch(cursor: str | None) -> Page:
            calls.append(request)
            return Page(request, cursor, None, ())

        return scan(request, fetch, lambda: live, max_pages=1, max_changes=0, budget=budget)

    assert read(original, original).reading.source.closed
    alias = replace(original, need=replace(original.need, ref=uuid7()))
    changed = replace(alias, generation=2, policy=2)
    assert read(alias, changed).reading.source.gaps == {Gap.STALE}
    assert read(changed, changed).reading.source.gaps == {Gap.BUDGET}
    for distinct in different:
        assert read(distinct, distinct).reading.source.closed
    assert calls == [original, *different]
