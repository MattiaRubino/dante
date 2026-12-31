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


@pytest.mark.parametrize(("amount", "tokens"), [(11, 5), (5, 21)])
def test_late_overrun_cannot_escape_through_another_route(amount: int, tokens: int) -> None:
    limit = Limit("project", Unit.USD_NANO, JAN, 1, 100)
    book = Forecast((limit, replace(limit, unit=Unit.TOKENS)))
    first = request()
    second = replace(first, ordinal=2, route="alternative")
    attempt = uuid7()
    book.allocate(first, NOW, uuid7(), attempt)
    final = Proof("owner", "project", "final", attempt, Kind.FINAL, 5, tokens=5)
    book.reconcile(final)
    book.reserve(second, NOW)
    book.reconcile(
        replace(
            final,
            ref="corrected",
            previous="final",
            kind=Kind.SUBSTITUTE,
            nano=amount,
            tokens=tokens,
        )
    )
    with pytest.raises(ValueError, match="unresolved_predecessor"):
        book.transfer(second, NOW, uuid7(), uuid7())
    assert book.balance(limit) == Balance(confirmed=amount, reserved=10)
    book.release(second)
    assert book.balance(limit) == Balance(confirmed=amount)
    assert book.blocked == {first.route}


def test_repeated_civil_hour_uses_instants_for_deadline_and_identity() -> None:
    from zoneinfo import ZoneInfo

    early = datetime(2027, 10, 31, 2, 45, tzinfo=ZoneInfo("Europe/Rome"))
    late = early.replace(fold=1)
    limit = Limit("project", Unit.USD_NANO, Window.civil_day(early, "Europe/Rome"), 1, 100)
    book = Forecast((limit,))
    r = replace(request(), deadline=late)
    book.reserve(r, early)
    with pytest.raises(ValueError, match="intent_conflict"):
        book.reserve(replace(r, deadline=early), early)
    with pytest.raises(ValueError, match="route_closed"):
        book.transfer(r, late, uuid7(), uuid7())


def test_measured_review_costs_preserve_pairing_uncertainty_and_lost_answers() -> None:
    from fractions import Fraction

    from dante.modules.intelligence.application.cost_report import Evaluation, compare
    from dante.modules.intelligence.application.exposure import Observation, Result

    base = Observation(
        "analysis", "fixed", Result.ERROR, 1, 0, Balance(confirmed=3, exposed=2), 1, 15, False
    )
    first = Evaluation(uuid7(), frozenset({"read"}), "rate-a", "ordinary", 5, 6, 8, base)
    second = replace(
        first, case=uuid7(), sample=replace(base, result=Result.QUALIFIED, on_time=True)
    )
    candidate = replace(
        first,
        tariff="rate-b",
        cause="review",
        work_units=3,
        sample=replace(
            base,
            configuration="review",
            result=Result.QUALIFIED,
            attempts=2,
            corrections=1,
            provider=Balance(confirmed=6, exposed=1),
            elapsed_ms=30,
            on_time=True,
        ),
    )
    worse = replace(
        second,
        work_units=9,
        maximum=5,
        sample=replace(base, configuration="review", result=Result.REFUSED),
    )
    paired = compare([first, second], [worse, candidate])["analysis"]
    assert paired.baseline.qualified == paired.candidate.qualified == 1
    assert paired.candidate.refusals == 1
    assert paired.candidate.errors == 0
    assert paired.improved == paired.worsened == 1
    assert paired.cost_per_net_gain is None
    assert paired.additional_cost == (-1, 6)
    assert (
        paired.tariff_changes,
        paired.latency_delta_ms,
        paired.avoided_units,
        paired.added_units,
    ) == (1, 15, 5, 1)
    assert paired.estimates["review", "rate-a", "ordinary"].at_risk == 1
    delta = paired.estimates["review", "rate-b", "review"]
    assert (delta.breached, delta.minimum_delta, delta.maximum_delta) == (1, 2, 3)
    assert compare([first], [candidate])["analysis"].cost_per_net_gain == (Fraction(1), Fraction(4))
    with pytest.raises(ValueError, match="unpaired"):
        compare([first, second], [candidate])
    with pytest.raises(ValueError, match="duplicate"):
        compare([first, first], [candidate])
    for changed in (
        replace(candidate, permissions=frozenset()),
        replace(candidate, sample=replace(candidate.sample, family="other")),
        first,
    ):
        with pytest.raises(ValueError, match="incomparable"):
            compare([first], [changed])


def test_promise_cost_counts_silent_checks_restarts_and_uncertain_delivery_only_once() -> None:
    from fractions import Fraction

    from dante.modules.intelligence.application.cost_report import (
        PromiseCost,
        PromiseReport,
        promises,
    )
    from dante.modules.intelligence.application.service_report import (
        Exclusion,
        Finding,
        Obligation,
        Stage,
    )

    check = Obligation(uuid7(), uuid7(), Stage.CHECK, NOW)
    silent = replace(check, stage=Stage.PUBLICATION, excluded=Exclusion.NOT_TRIGGERED)
    other = replace(check, work=uuid7())
    delivery = replace(other, stage=Stage.PUBLICATION)
    costs = PromiseCost(check.work, JAN, Balance(confirmed=2, exposed=3), 1, 2, 3, 0)
    extra = replace(costs, work=other.work, delivery=4)
    ok = Finding(check, 1, NOW, NOW - timedelta(seconds=1))
    seen = replace(ok, obligation=other)
    pending = replace(ok, obligation=delivery, happened=None)

    def evaluate(*facts: Finding, complete: bool = True) -> PromiseReport:
        return promises(
            [check, check, silent, other, delivery],
            facts,
            [costs, extra],
            period=JAN,
            as_of=LATER,
            complete=complete,
            heartbeat=True,
        )

    incomplete = evaluate(ok, seen, pending, complete=False)
    assert incomplete.cost_per_kept is None
    assert evaluate().cost_per_kept is None
    result = evaluate(ok, seen, pending, ok)
    assert result.coverage[Stage.CHECK].timely == 2
    assert result.coverage[Stage.PUBLICATION].due == 1
    assert (result.kept, result.unresolved, result.due) == (1, 1, 2)
    assert result.local_nano == 16
    assert result.cost_per_kept == (Fraction(10), Fraction(26))
    late = replace(pending, revision=2, happened=NOW)
    assert evaluate(ok, seen, late, pending).cost_per_kept == (Fraction(20), Fraction(26))
    corrected = replace(ok, obligation=delivery, revision=3)
    assert evaluate(corrected, seen, late, ok).cost_per_kept == (Fraction(10), Fraction(13))
    for rows in ([costs, costs], [costs], [costs, replace(extra, period=FEB)]):
        with pytest.raises(ValueError, match="cost"):
            promises(
                [check, other], [], rows, period=JAN, as_of=LATER, complete=True, heartbeat=True
            )


def test_indexed_balances_match_independent_replay_for_mixed_windows_and_rollbacks() -> None:
    limits = tuple(
        Limit(scope, unit, period, 1, 100000, Balance(opening=1))
        for scope in ("project", "account")
        for unit in Unit
        for period in (FEB, JAN)
    )
    book = Forecast(limits)
    expected = {limit: Balance(opening=1) for limit in limits}
    duplicate = uuid7()
    for i in range(96):
        r = replace(request(i + 1), scopes=frozenset({"project", "account"}))
        attempt = duplicate if not i else uuid7()
        book.reserve(r, NOW)
        period = JAN if i % 2 else FEB
        if i % 6 != 1:
            book.transfer(r, NOW if period == JAN else LATER, uuid7(), attempt)
        if i % 6 == 2:
            book.reconcile(Proof("source", "account", str(i), attempt, Kind.FINAL, i, tokens=12))
        if i % 6 == 3:
            book.reconcile(Proof("source", "project", str(i), attempt, Kind.NOT_SENT))
        if i % 6 == 4:
            book.reconcile(Proof("source", "project", str(i), attempt, Kind.PARTIAL, i))
        if i % 6 == 5:
            assert (
                book.reconcile(Proof("source", "project", str(i), attempt, Kind.UNKNOWN)).attempt
                == attempt
            )
        for limit in limits:
            if limit.window != period or i % 6 == 3:
                continue
            qty = {
                Unit.TOKENS: 20,
                Unit.INVOCATIONS: 1,
                Unit.NODES: 1,
                Unit.ATTEMPTS: 1,
                Unit.USD_NANO: i + 1,
            }[limit.unit]
            if i % 6 == 1:
                change = Balance(reserved=qty)
            elif limit.unit is Unit.USD_NANO:
                confirmed = i if i % 6 in (2, 4) else 0
                change = Balance(confirmed=confirmed, exposed=0 if i % 6 == 2 else qty - confirmed)
            elif limit.unit is Unit.TOKENS:
                change = Balance(confirmed=12) if i % 6 == 2 else Balance(exposed=20)
            else:
                change = Balance(confirmed=qty)
            expected[limit] += change
        with pytest.raises(ValueError, match="duplicate_attempt"):
            book.allocate(replace(r, step=uuid7()), NOW, uuid7(), duplicate)
        assert {limit: book.balance(limit) for limit in limits} == expected
