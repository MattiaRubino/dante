"""Economic movements have no transport. Only the PostgreSQL owner can dispatch."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from threading import Barrier
from uuid import uuid7

import pytest

from dante.modules.intelligence.application.exposure import (
    Balance,
    Cost,
    Forecast,
    Kind,
    Limit,
    Proof,
    Reservation,
    Unit,
    Window,
)

NOW = datetime(2027, 1, 31, 23, 59, tzinfo=UTC)
LATER = NOW + timedelta(minutes=1)
JAN = Window(NOW - timedelta(days=30), LATER)
FEB = Window(LATER, LATER + timedelta(days=28))


def request(amount: int = 10) -> Reservation:
    return Reservation(
        uuid7(),
        1,
        uuid7(),
        1,
        "synthetic",
        "rate-1",
        frozenset({"project"}),
        Cost(amount, 20, 1),
        LATER + timedelta(minutes=1),
    )


def test_partial_complete_duplicate_and_correction_preserve_overrun_and_suspend_only_affected_route() -> (
    None
):
    limit = Limit("project", Unit.USD_NANO, JAN, 100, 100)
    book = Forecast((limit,))
    r = request()
    start = book.reserve(r, NOW)
    assert book.reserve(r, NOW) == start
    assert book.balance(limit) == Balance(reserved=10)
    with pytest.raises(ValueError, match="intent_conflict"):
        book.reserve(replace(r, cost=Cost(8, 20)), NOW)
    attempt = uuid7()
    invocation = uuid7()
    live = book.transfer(r, NOW, invocation, attempt)
    assert book.transfer(r, NOW, invocation, attempt) == live
    assert book.balance(limit) == Balance(exposed=10)
    with pytest.raises(ValueError, match="duplicate_attempt"):
        book.transfer(r, NOW, uuid7(), uuid7())
    with pytest.raises(ValueError, match="proof_required"):
        book.release(r)
    first = Proof("owner", "project", "first", attempt, Kind.PARTIAL, 3)
    book.reconcile(first)
    assert book.balance(limit) == Balance(confirmed=3, exposed=7)
    assert book.discrepancy(limit, 15) == 12
    assert book.balance(limit).total == 10
    last = replace(first, ref="last", kind=Kind.FINAL, nano=6)
    book.reconcile(last)
    book.reconcile(last)
    book.reconcile(replace(first, ref="stale"))
    assert book.balance(limit) == Balance(confirmed=6)
    correction = replace(last, ref="revision", previous="last", kind=Kind.SUBSTITUTE, nano=11)
    corrected = book.reconcile(correction)
    assert corrected.amount
    assert corrected.amount.overrun == 1
    assert book.reconcile(last) == corrected
    assert book.reconcile(correction) == corrected
    assert book.movements == (first, last, correction)
    assert book.balance(limit) == Balance(confirmed=11)
    with pytest.raises(ValueError, match="route_closed"):
        book.reserve(request(), NOW)
    assert book.reserve(replace(request(), route="other"), NOW)
    delta = replace(correction, ref="extra", previous="revision", kind=Kind.INCREMENT, nano=2)
    book.reconcile(delta)
    assert book.balance(limit).confirmed == 13
    with pytest.raises(ValueError, match="receipt_conflict"):
        book.reconcile(replace(delta, ref="unrelated"))


def test_timeout_crosses_period_then_one_settlement_and_no_new_dispatch() -> None:
    first = Limit("project", Unit.USD_NANO, JAN, 1, 32640000)
    second = replace(first, window=FEB, revision=2)
    book = Forecast((first, second))
    r = request(32640000)
    book.reserve(r, NOW)
    assert book.balance(first).reserved == 32640000
    attempt = uuid7()
    book.transfer(r, LATER, uuid7(), attempt)
    unknown = Proof("owner", "project", "timeout", attempt, Kind.UNKNOWN)
    book.reconcile(unknown)
    assert book.balance(first).total == 0
    assert book.balance(second) == Balance(exposed=32640000)
    with pytest.raises(ValueError, match="unresolved_predecessor"):
        book.reserve(replace(r, ordinal=2), LATER)
    receipt = replace(unknown, ref="usage", kind=Kind.FINAL, nano=6364800)
    book.reconcile(receipt)
    book.reconcile(receipt)
    book.reconcile(unknown)
    assert len(book.movements) == 1
    assert second.maximum - book.balance(second).confirmed == 26275200
    assert book.balance(second).exposed == 0
    with pytest.raises(ValueError, match="receipt_conflict"):
        book.reconcile(replace(receipt, nano=1))
    assert book.balance(second).total == 32640000
    assert book.blocked == {"synthetic"}


def test_period_change_cannot_release_before_admission_and_no_send_frees_once() -> None:
    jan = Limit("project", Unit.USD_NANO, JAN, 1, 10)
    feb = replace(jan, window=FEB, maximum=9)
    book = Forecast((jan, feb))
    r = request()
    book.reserve(r, NOW)
    with pytest.raises(ValueError, match="limit_usd_nano"):
        book.transfer(r, LATER, uuid7(), uuid7())
    assert book.balance(jan) == Balance(reserved=10)
    assert book.balance(feb) == Balance()
    attempt = uuid7()
    book.transfer(r, NOW, uuid7(), attempt)
    proof = Proof("owner", "project", "no", attempt, Kind.NOT_SENT)
    book.reconcile(proof)
    book.reconcile(proof)
    assert book.balance(jan) == Balance()
    assert len(book.movements) == 1
    day = Window.civil_day(datetime(2027, 10, 31, 0, 30, tzinfo=UTC), "Europe/Rome")
    assert day == Window.civil_day(datetime(2027, 10, 31, 1, 30, tzinfo=UTC), "Europe/Rome")
    assert day.end - day.start == timedelta(hours=25)


@pytest.mark.parametrize(
    "dimension", [Unit.USD_NANO, Unit.NODES, Unit.TOKENS, Unit.INVOCATIONS, Unit.ATTEMPTS]
)
def test_competing_accounts_never_partially_reserve_the_loser(dimension: Unit) -> None:
    shared = Limit(
        "project", Unit.USD_NANO, JAN, 1, 90000000 if dimension == Unit.USD_NANO else 200000000
    )
    a, b = (replace(shared, scope=s) for s in ("anna", "max"))
    root = replace(
        shared,
        scope="root",
        unit=dimension,
        maximum=90000000 if dimension == Unit.USD_NANO else 20 if dimension == Unit.TOKENS else 1,
    )
    book = Forecast((shared, a, b, root))
    barrier = Barrier(2)

    def contender(person: Limit) -> str:
        r = replace(request(65280000), scopes=frozenset({"project", person.scope, "root"}))
        barrier.wait(timeout=5)
        try:
            book.reserve(r, NOW)
        except ValueError as exc:
            return str(exc)
        return "reserved"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(contender, (a, b)))
    assert sorted(results) == ["limit_" + dimension.value, "reserved"]
    assert book.balance(shared).total == 65280000
    if dimension is Unit.USD_NANO:
        assert shared.maximum - book.balance(shared).total == 24720000
    for person, won in zip((a, b), results, strict=True):
        assert book.balance(person).total == 65280000 * (won == "reserved")


def test_missing_or_overlapping_scope_and_true_expiry_are_closed() -> None:
    limit = Limit("project", Unit.USD_NANO, JAN, 1, 100)
    with pytest.raises(ValueError, match="overlapping_limit"):
        Forecast((limit, limit))
    book = Forecast((limit,))
    with pytest.raises(ValueError, match="missing_limit"):
        book.reserve(replace(request(), scopes=frozenset({"project", "unknown"})), NOW)
    r = request()
    with pytest.raises(ValueError, match="route_closed"):
        book.reserve(r, r.deadline)
    book.reserve(r, NOW)
    book.release(r)
    book.release(r)
    assert book.balance(limit) == Balance()


def test_repair_cannot_abandon_the_original_budget_or_extend_expiry() -> None:
    limit = Limit("project", Unit.USD_NANO, JAN, 1, 100)
    book = Forecast((limit, replace(limit, scope="root")))
    r = replace(request(), scopes=frozenset({"project", "root"}))
    attempt = uuid7()
    book.allocate(r, NOW, uuid7(), attempt)
    book.reconcile(Proof("source", "project", "done", attempt, Kind.FINAL, 3))
    second = replace(r, ordinal=2)
    for changed in (
        replace(second, scopes=frozenset({"project"})),
        replace(second, deadline=r.deadline + timedelta(seconds=1)),
    ):
        with pytest.raises(ValueError, match="unresolved_predecessor"):
            book.reserve(changed, NOW)
    book.reserve(second, NOW)
    assert book.balance(limit) == Balance(confirmed=3, reserved=10)


def test_cost_comparison_keeps_failures_latency_and_denied_families_visible() -> None:
    from fractions import Fraction

    from dante.modules.intelligence.application.exposure import Observation, Result, summarize

    ok = Observation("short", "one", Result.QUALIFIED, 1, 0, Balance(confirmed=2), 1, 30, True)
    failed = replace(
        ok,
        result=Result.ERROR,
        attempts=2,
        corrections=1,
        provider=Balance(confirmed=1, exposed=6),
        on_time=False,
    )
    denied = Observation("long", "one", Result.DENIED, 0, 0, Balance(), 0, 1, False, "capacity")
    report = summarize(
        [
            ok,
            replace(ok, elapsed_ms=300, on_time=False),
            failed,
            denied,
            denied,
            replace(ok, configuration="two"),
        ]
    )
    short = report["short", "one"]
    assert (short.received, short.admitted, short.attempts, short.corrections, short.errors) == (
        3,
        3,
        4,
        1,
        1,
    )
    assert (short.qualified, short.timely_qualified) == (2, 1)
    assert (short.percentile_ms(50), short.percentile_ms(95)) == (30, 300)
    assert short.cost_per_result() == (Fraction(4), Fraction(7))
    long = report["long", "one"]
    assert (long.received, long.admitted, long.denials) == (2, 0, (("capacity", 2),))
    assert long.cost_per_result() is None
    assert long.percentile_ms(99) is None
    with pytest.raises(ValueError, match="invalid_observation"):
        replace(denied, attempts=1)


def test_disputed_token_evidence_cannot_free_quota() -> None:
    limit = Limit("project", Unit.USD_NANO, JAN, 1, 50)
    tokens = replace(limit, unit=Unit.TOKENS)
    book = Forecast((limit, tokens))
    attempt = uuid7()
    book.allocate(request(), NOW, uuid7(), attempt)
    final = Proof("source", "project", "receipt", attempt, Kind.FINAL, 4, tokens=6)
    book.reconcile(final)
    assert book.balance(tokens) == Balance(confirmed=6)
    with pytest.raises(ValueError, match="receipt_conflict"):
        book.reconcile(replace(final, tokens=3))
    assert book.balance(tokens) == Balance(confirmed=6, exposed=14)
