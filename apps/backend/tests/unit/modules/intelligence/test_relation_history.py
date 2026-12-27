"""Synthetic future relations. Access now is independent of historical knowledge."""

from dataclasses import replace
from datetime import date, datetime, timedelta
from uuid import uuid7
from zoneinfo import ZoneInfo

import pytest

from dante.modules.intelligence.application.estimates import Span
from dante.modules.memory.contributions import Scope
from dante.modules.memory.relation_history import (
    Basis,
    Change,
    Coverage,
    Decision,
    Footprint,
    History,
    Invalidation,
    Position,
    Relation,
    commit_change,
    coordinated,
    month_coverage,
    resolve,
)
from dante.modules.memory.source_identity import Card, Cut, Key, Kind, References

CUT = Cut(Scope(uuid7(), uuid7(), 7, uuid7()), uuid7(), uuid7(), True)
PERSON = Key(Kind.PERSON, uuid7(), CUT.scope.person, uuid7())
ITEM = Key(Kind.ITEM, uuid7(), uuid7(), uuid7())
ACCESS = Relation(PERSON, uuid7(), ITEM, Basis.RELATION)
DAY = timedelta(days=1)
BASE = datetime(2026, 4, 1, tzinfo=ZoneInfo("Europe/Rome"))
YES = Decision(uuid7(), True)
NO = Decision(uuid7(), False)


def allowed(cut: Cut, rel: Relation) -> bool:
    return cut == CUT and rel.subject == PERSON


def add(h: History, a: int, b: int, decision: Decision | None, k: int) -> History:
    return h.apply(
        Change(
            uuid7(), len(h.versions), Span(BASE + (a - 1) * DAY, BASE + (b - 1) * DAY), decision
        ),
        accepted=BASE + (k - 1) * DAY,
        current=allowed,
        limit=20,
    )


def read(h: History, t: int, k: int = 15) -> Decision | None:
    return h.read(BASE + (t - 1) * DAY, known=BASE + (k - 1) * DAY, current=allowed)


@pytest.mark.parametrize("outcome", [NO, None, YES])
def test_every_subinterval_preserves_neighbors_and_old_knowledge(outcome: Decision | None) -> None:
    initial = add(History(ACCESS, CUT), 1, 12, YES, 2)
    for start in range(1, 12):
        for end in range(start + 1, 13):
            result = add(initial, start, end, outcome, 9)
            assert all(s.span.start < s.span.end for s in result.versions[-1].segments)
            for day in range(1, 13):
                assert read(result, day, 1) is None
                assert read(result, day, 6) == (YES if day < 12 else None)
                expected = outcome if start <= day < end else YES if day < 12 else None
                assert read(result, day, 9) == expected
            assert read(initial, 6) == YES


def test_multiple_overlaps_same_acceptance_time_replay_and_stale_editor() -> None:
    base = add(History(ACCESS, CUT), 1, 12, YES, 2)
    denied = add(base, 5, 7, NO, 9)
    mixed = add(denied, 3, 8, None, 9)
    change = mixed.versions[-1].change
    assert mixed.apply(change, accepted=BASE + 30 * DAY, current=allowed, limit=3) is mixed
    assert [read(mixed, d) for d in range(2, 9)] == [YES, None, None, None, None, None, YES]
    assert mixed.read(BASE + 5 * DAY, known=BASE + 8 * DAY, current=allowed, revision=2) == NO
    for a, b in [(2, 9), (3, 4), (0, 2), (11, 13)]:
        with pytest.raises(ValueError, match="coverage"):
            add(mixed, a, b, YES, 12)
    for invalid in [
        replace(change, decision=NO),
        replace(change, request=uuid7()),
        replace(change, expected=3),
    ]:
        with pytest.raises(ValueError, match="conflicting"):
            mixed.apply(invalid, accepted=BASE + 12 * DAY, current=allowed, limit=4)
    with pytest.raises(ValueError, match="invalid correction"):
        add(base, 4, 4, NO, 10)


def test_past_cut_never_bypasses_revocation_even_on_cached_history() -> None:
    cached = add(add(History(ACCESS, CUT), 1, 12, YES, 2), 5, 7, NO, 9)
    assert read(cached, 6, 6) == YES
    for cut in (
        replace(CUT, complete=False),
        replace(CUT, purpose=uuid7()),
        replace(CUT, scope=replace(CUT.scope, generation=8)),
        replace(CUT, scope=replace(CUT.scope, account=uuid7())),
    ):
        with pytest.raises(PermissionError):
            read(replace(cached, cut=cut), 6, 6)
    for stages in ([True, False], [False]):
        checks = iter(stages)
        with pytest.raises(PermissionError):
            cached.read(
                BASE + 5 * DAY, known=BASE + 5 * DAY, current=lambda *_, checks=checks: next(checks)
            )


@pytest.mark.parametrize(
    ("zone", "start", "hours"), [("Europe/Rome", (3, 29), 23), ("America/New_York", (11, 1), 25)]
)
def test_local_days_have_distinct_utc_boundaries(
    zone: str, start: tuple[int, int], hours: int
) -> None:
    t = datetime(2026, *start, tzinfo=ZoneInfo(zone))
    span = Span(t, t + DAY)
    h = History(ACCESS, CUT).apply(
        Change(uuid7(), 0, span, YES), accepted=t, current=allowed, limit=2
    )
    assert span.end - span.start == timedelta(hours=hours)
    assert h.read(span.end - timedelta(microseconds=1), known=t, current=allowed) == YES
    assert h.read(span.end, known=t, current=allowed) is None


def test_reported_and_self_assessed_levels_cannot_extend_a_verified_skill() -> None:
    skill = Key(Kind.WORK, uuid7(), uuid7(), uuid7())
    reading, speaking = uuid7(), uuid7()
    scoped = Relation(PERSON, reading, skill, Basis.VERIFIED_RESULT)
    histories = {
        replace(scoped, basis=b): add(
            History(replace(scoped, basis=b), CUT),
            1,
            7 if b is Basis.VERIFIED_RESULT else 15,
            Decision(uuid7(), True),
            i,
        )
        for i, b in enumerate(
            (Basis.SELF_ASSESSMENT, Basis.REPORTED_RESULT, Basis.VERIFIED_RESULT), start=1
        )
    }
    assert len({read(h, 5) for h in histories.values()}) == 3
    assert read(histories[scoped], 4, 2) is None
    assert read(histories[scoped], 7) is None
    assert read(histories[scoped], 6, 12) is not None

    def lookup(query: Relation, day: int) -> Decision | None:
        return resolve(
            tuple(histories.values()),
            query,
            CUT,
            BASE + day * DAY,
            known=BASE + 12 * DAY,
            current=allowed,
        )

    assert lookup(replace(scoped, predicate=speaking), 3) is None
    assert lookup(replace(scoped, subject=replace(PERSON, native=uuid7())), 3) is None
    assert lookup(scoped, 3) == read(histories[scoped], 4)
    assert lookup(scoped, 7) is None
    assert {k.basis for k, h in histories.items() if read(h, 8)} == {
        Basis.SELF_ASSESSMENT,
        Basis.REPORTED_RESULT,
    }


def test_namesakes_gift_loan_and_sale_keep_purchase_ownership_and_access_independent() -> None:
    other = replace(ITEM, native=uuid7())
    owner = replace(PERSON, native=uuid7())
    cards = tuple(Card(CUT, k, uuid7(), ("A",)) for k in (PERSON, owner, ITEM, other))
    refs = References(CUT, cards, (), evidence=frozenset(), current=lambda c: c == CUT, limit=8)
    assert set(refs.candidates(Kind.ITEM, "A", limit=3).keys) == {ITEM, other}
    assert not refs.holdings(PERSON, ownership=True)
    purchase = add(History(replace(ACCESS, predicate=uuid7()), CUT), 1, 2, YES, 1)
    gift = add(History(replace(ACCESS, predicate=uuid7(), target=other), CUT), 2, 3, YES, 2)
    title = add(History(replace(ACCESS, predicate=uuid7()), CUT), 3, 10, YES, 3)
    use = add(add(History(ACCESS, CUT), 3, 10, YES, 3), 5, 7, NO, 5)
    assert read(purchase, 1)
    assert not read(title, 1)
    assert not read(use, 1)
    assert read(gift, 2)
    assert gift.relation.target != title.relation.target
    assert read(use, 6) == NO
    assert read(title, 6) == YES
    assert read(use, 7) == YES
    sale = add(History(replace(ACCESS, predicate=uuid7()), CUT), 10, 11, YES, 10)
    assert read(sale, 10)
    assert not read(use, 10)
    assert not read(title, 10)
    assert read(purchase, 1, 11) == YES
    all_facts = (purchase, gift, title, use, sale)

    def lookup(relation: Relation, day: int) -> Decision | None:
        return resolve(
            all_facts, relation, CUT, BASE + (day - 1) * DAY, known=BASE + 11 * DAY, current=allowed
        )

    assert lookup(ACCESS, 1) is None
    assert lookup(ACCESS, 6) == NO
    assert lookup(title.relation, 6) == YES
    assert lookup(replace(ACCESS, target=other), 6) is None
    assert lookup(ACCESS, 10) is None
    assert lookup(purchase.relation, 1) == YES


def test_withdrawn_cached_cut_has_no_effect_on_order_counts_or_dispatch() -> None:
    denied = add(add(History(ACCESS, CUT), 1, 12, YES, 2), 5, 7, NO, 9)
    absent = History(ACCESS, CUT)

    def consume(h: History, permitted: bool) -> tuple[list[int], int, list[Decision]]:
        candidates = [1, 2]
        jobs = []
        try:
            result = h.read(
                BASE + 5 * DAY,
                known=BASE + 5 * DAY,
                current=lambda c, r: permitted and allowed(c, r),
            )
        except PermissionError:
            result = None
        if result is not None and result.affirmed:
            candidates.reverse()
            jobs.append(result)
        return candidates, len(jobs), jobs

    assert consume(denied, True) == ([2, 1], 1, [YES])
    assert consume(denied, False) == consume(absent, True) == ([1, 2], 0, [])


def test_consistent_vector_requires_one_live_position_per_relationship() -> None:
    a = add(History(ACCESS, CUT), 1, 8, YES, 1)
    other = replace(ACCESS, target=replace(ITEM, producer=uuid7()))
    b = replace(add(History(other, CUT), 1, 8, NO, 3), cut=replace(CUT, revision=uuid7()))
    p, q = (Position(h.cut, h.relation, 1) for h in (a, b))

    def ask(
        parts: tuple[Position, ...], checks: tuple[bool, ...] = (True, True), day: int = 4
    ) -> tuple[Decision | None, ...] | None:
        calls = iter(checks)
        return coordinated(
            (b, a),
            parts,
            BASE,
            known=BASE + day * DAY,
            current=lambda c, r: (c, r) in {(a.cut, a.relation), (b.cut, b.relation)},
            synchronized=lambda v, k: v == parts and k == BASE + day * DAY and next(calls),
            limit=2,
        )

    assert ask((p, q)) == (YES, NO)
    assert ask((q, p), day=0) == (None, YES)
    for parts in (
        (p,),
        (q, q),
        (p, replace(q, revision=0)),
        (p, replace(q, cut=p.cut)),
        (p, replace(q, cut=replace(q.cut, purpose=uuid7()))),
    ):
        assert ask(parts, ()) is None
    for checks in ((False,), (True, False)):
        assert ask((p, q), checks) is None
    rights = iter((True, True, True, True, False))
    assert (
        coordinated(
            (a, b),
            (p, q),
            BASE,
            known=BASE,
            current=lambda *_: next(rights),
            synchronized=lambda *_: True,
            limit=2,
        )
        is None
    )


def test_only_exclusive_writer_can_replace_a_snapshot_and_replay_returns_original_revision() -> (
    None
):
    first = add(History(ACCESS, CUT), 1, 12, YES, 1)
    saved = [first]

    def store(position: Position, candidate: History) -> bool:
        live = saved[-1]
        if position != Position(live.cut, live.relation, len(live.versions)):
            return False
        saved.append(candidate)
        return True

    def commit(before: History, c: Change) -> int:
        return commit_change(
            before, c, accepted=BASE + DAY, current=allowed, limit=10, compare_and_swap=store
        )

    cmd = Change(uuid7(), 1, Span(BASE + DAY, BASE + 3 * DAY), NO)
    assert commit(first, cmd) == 2
    with pytest.raises(ValueError, match="concurrent"):
        commit(first, replace(cmd, request=uuid7(), decision=None))
    assert commit(saved[-1], replace(cmd, request=uuid7(), expected=2, decision=None)) == 3
    assert commit(saved[-1], cmd) == 2
    assert len(saved) == 3
    assert read(saved[-1], 2) is None
    with pytest.raises(PermissionError):
        commit_change(
            saved[-1],
            cmd,
            accepted=BASE + DAY,
            current=lambda *_: False,
            limit=10,
            compare_and_swap=store,
        )


@pytest.mark.parametrize(
    "zone", ["Europe/Rome", "America/New_York", "Australia/Lord_Howe", "Asia/Kathmandu"]
)
def test_month_precision_and_civil_invalidation_use_both_local_midnights(zone: str) -> None:
    from datetime import UTC

    z = ZoneInfo(zone)
    tick = timedelta(microseconds=1)
    key = frozenset({uuid7()})
    for month in range(1, 13):
        start = datetime(2026, month, 1, tzinfo=z)
        end = datetime(2026 + int(month == 12), month % 12 + 1, 1, tzinfo=z)
        assert month_coverage(2026, month, zone, Span(start, end)) is Coverage.CONTAINED
        assert month_coverage(2026, month, zone, Span(start, start + DAY)) is Coverage.POSSIBLE
        assert month_coverage(2026, month, zone, Span(end, end + DAY)) is Coverage.OUTSIDE
        cursor = start
        while cursor < end:
            midnight = (cursor + DAY).astimezone(UTC)
            for x, expected in ((midnight - tick, True), (midnight, False)):
                assert (
                    Invalidation((Footprint(key, Span(x, x)),)).civil(key, cursor.date(), zone)
                    is expected
                )
            cursor += DAY


def test_correction_invalidates_old_new_and_future_dependencies_until_convergence() -> None:
    group, old, new, proof = (uuid7() for _ in range(4))
    x = BASE
    y = x + 6 * DAY
    trace = Invalidation(
        (
            Footprint(frozenset({old, group}), Span(x, x)),
            Footprint(frozenset({new, proof}), Span(y, y + DAY)),
        )
    )
    tick = timedelta(microseconds=1)
    for width in (tick, DAY, 7 * DAY, 90 * DAY):
        for key, a, b in ((group, x, x), (old, x, x), (new, y, y + DAY), (proof, y, y + DAY)):
            for t in (a - tick, a, b + width - tick, b + width):
                assert trace.rolling(frozenset({key}), t, width) is (a <= t < b + width)
    for t in (x, y, y + DAY, y + 300 * DAY):
        keys = frozenset({old, new})
        assert trace.cumulative(keys, t)
        assert trace.cumulative(keys, t, equivalent=y + DAY) is (t < y + DAY)
    assert not trace.civil(frozenset({old}), date(2026, 4, 2), "Europe/Rome")
    assert trace.cumulative(frozenset({new}), y, equivalent=x)
    unknown = frozenset({uuid7()})
    assert not trace.rolling(unknown, y, DAY)
    assert Invalidation(None).rolling(unknown, y, DAY)
    assert Invalidation(None).cumulative(unknown, y, equivalent=x)


def test_gap_invalidation_reaches_all_superseded_supports_without_touching_neighbors() -> None:
    base = add(History(ACCESS, CUT), 1, 12, YES, 1)
    revised = add(base, 5, 8, NO, 2)
    gap = add(revised, 4, 9, None, 3)
    group = uuid7()
    touched = Invalidation.from_correction(gap, current=allowed, keys=frozenset({group}))
    for key in (group, ACCESS.predicate, PERSON.native, ITEM.native, NO.proof, YES.proof):
        for day in range(1, 13):
            assert touched.civil(frozenset({key}), date(2026, 4, day), "Europe/Rome") is (
                4 <= day < 9
            )
    assert Invalidation.from_correction(gap, current=allowed, keys=None).changes is None
    with pytest.raises(PermissionError):
        Invalidation.from_correction(gap, current=lambda *_: False, keys=frozenset({group}))
