"""C21 arithmetic and process-local decisions. Never evidence of server sizing."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

from dante.modules.intelligence import home_gateway as gw
from dante.modules.intelligence.application.automation import CLOSED, Budget, Cause, History, Rules
from dante.modules.intelligence.application.capacity import (
    Admission,
    Capacity,
    Connections,
    Demand,
    Process,
    Schedule,
    Slots,
    drain_minutes,
    periodic_cost,
)
from dante.modules.intelligence.application.dispatch import Task
from dante.modules.intelligence.application.exposure import Balance, Forecast, Limit, Unit, Window
from dante.modules.intelligence.application.gateway import Branch, rehearse_branch

NOW = datetime(2027, 1, 1, 9, 22, tzinfo=UTC)
END = NOW + timedelta(minutes=3)
TIMING = Schedule(END, timedelta(seconds=90), timedelta(seconds=15), timedelta(seconds=20))


def test_peak_includes_all_engines_and_overlap_independent_of_idle_load() -> None:
    from pydantic import SecretStr

    from dante.platform.config.database import DatabaseSettings

    db = DatabaseSettings(
        host="localhost", name="synthetic", user="dante_runtime", password=SecretStr("test-only")
    )
    api = Process("api", 3, 2, ((db.pool_size, db.max_overflow),))
    worker = replace(api, role="worker", replicas=2, extra_during_update=0)
    scheduler = replace(worker, role="scheduler", replicas=1)
    pool = Connections("fixture", 100, 5, 10, 5, (api, worker, scheduler))
    assert pool.headroom(updating=False) == -10
    assert pool.headroom(updating=True) == -40
    with pytest.raises(ValueError, match="connection_budget"):
        pool.verify(updating=False)
    tight = replace(pool, maximum=110)
    tight.verify(updating=False)
    assert tight.headroom(updating=False) == 0
    assert tight.headroom(updating=True) == -30
    with pytest.raises(ValueError, match="connection_budget"):
        tight.verify(updating=True)
    split = replace(
        pool,
        processes=(
            replace(api, engines=((3, 1), (3, 1))),
            replace(worker, engines=((4, 0),)),
            replace(scheduler, engines=((2, 0),)),
        ),
    )
    assert split.headroom(updating=False) == 46
    assert split.headroom(updating=True) == 30
    split.verify(updating=True)


def test_latest_useful_start_consumes_wait_and_preserves_closing_time() -> None:
    wait = timedelta(seconds=70)
    assert TIMING.slack(NOW, wait) == -timedelta(seconds=15)
    assert not TIMING.useful(NOW, wait=wait)
    shorter = replace(TIMING, work=timedelta(seconds=35))
    assert shorter.slack(NOW, wait) == timedelta(seconds=40)
    assert shorter.useful(NOW, wait=wait)
    assert not shorter.useful(NOW, drift=timedelta(seconds=21))
    edge = NOW + timedelta(seconds=55)
    assert not TIMING.useful(edge)
    assert replace(TIMING, inclusive=True).useful(edge)
    near = Schedule(
        NOW + timedelta(milliseconds=800),
        timedelta(milliseconds=300),
        timedelta(milliseconds=100),
        timedelta(milliseconds=50),
    )
    assert near.wait_seconds(NOW, timedelta(seconds=30)) == 0.35
    assert near.wait_seconds(END) == 0
    assert drain_minutes(180, 12, 9) == 60
    assert drain_minutes(180, 12, 12) is None
    assert periodic_cost(timedelta(hours=2), timedelta(minutes=15), 3, 5) == 29
    assert periodic_cost(timedelta(hours=2), timedelta(minutes=15), 3, 5, include_end=True) == 32


def test_capacity_is_held_until_physical_release_and_control_stays_available() -> None:
    capacity = Capacity(10, 2, 2, 10, 2, 100, 300, 30)
    assert capacity.parent_limit(1) == 3
    pool = Slots(capacity)
    a = Demand(uuid7(), uuid7(), TIMING, 1, 100, 10)
    assert not pool.acquire(replace(a, tokens=101), NOW)
    assert pool.acquire(a, NOW)
    assert pool.acquire(replace(a, attempt=uuid7()), NOW)
    assert not pool.acquire(replace(a, attempt=uuid7()), NOW)
    b = replace(a, attempt=uuid7(), owner=uuid7())
    assert not pool.acquire(replace(b, memory=11), NOW)
    assert pool.acquire(b, NOW)
    c = replace(b, attempt=uuid7(), schedule=replace(TIMING, deadline=END + timedelta(hours=1)))
    assert not pool.release(a, confirmed=False)
    assert not pool.acquire(c, END)
    assert pool.acquire(replace(c, control=True, children=0, memory=0, tokens=0), END)
    assert pool.release(a, confirmed=True)
    assert not pool.release(a, confirmed=True)
    assert pool.acquire(replace(c, attempt=uuid7()), END)


def test_automation_cannot_consume_calls_from_a_denied_branch_or_duplicate_root() -> None:
    profile = gw.catalogue()[0]
    mandate = gw.mandate(uuid7(), "it", END)
    demand = Demand(uuid7(), uuid7(), TIMING, 0, profile.combined_tokens, 1)
    capacity = Slots(Capacity(4, 1, 0, 2, 2, 19968, 39936, 2))
    maximum = Budget(1, 1, 2, 2, 0, 2, 2, profile.maximum * 2, 50000)
    rules = Rules(
        1, frozenset({"A"}), (), frozenset({(Cause.USER_COMMAND, "A")}), frozenset(), maximum
    )
    history = History(uuid7(), Cause.USER_COMMAND, (), CLOSED.maximum, END, True, True)
    branch = Branch(rules, rules, history, "A", "command")
    period = Window(NOW, END)
    root = str(history.root)
    cost = Limit(root, Unit.USD_NANO, period, 1, profile.maximum)
    token = replace(cost, unit=Unit.TOKENS, maximum=21504)
    scopes = (
        cost,
        token,
        *(replace(cost, unit=k, maximum=1) for k in (Unit.ATTEMPTS, Unit.INVOCATIONS, Unit.NODES)),
        replace(cost, scope=str(demand.owner)),
        replace(cost, scope="project"),
    )
    from dante.modules.intelligence.application.exposure import Pace, ServicePolicy

    service = replace(token, scope="provider", pace=Pace(21504, 1, timedelta(seconds=1), 21504))
    policy = ServicePolicy(
        profile.digest, profile.tariff.version, 1, period, frozenset({("provider", Unit.TOKENS)})
    )
    book = Forecast((*scopes, service), policies=(policy,))
    step = uuid7()
    attempt = uuid7()

    def check(b: Branch, d: Demand, ledger: Forecast) -> None:
        rehearse_branch(
            profile,
            mandate,
            Task.DIALOGUE,
            b,
            NOW,
            d,
            capacity,
            ledger,
            step=step,
            invocation=attempt,
            wire_bytes=1800,
            scopes=frozenset({"project"}),
        )

    with pytest.raises(ValueError, match="EDGE_DENIED"):
        check(replace(branch, target="B"), demand, book)
    with pytest.raises(ValueError, match="CAUSE_UNPROVEN"):
        check(replace(branch, history=replace(history, proven=False)), demand, book)
    restricted = replace(rules, revision=2, maximum=replace(maximum, children=0))
    with pytest.raises(ValueError, match="LIMIT_CHILDREN"):
        check(replace(branch, current=restricted), demand, book)
    assert book.balance(cost) == Balance()
    with pytest.raises(ValueError, match="missing_dimension"):
        check(branch, demand, Forecast((cost,)))
    with pytest.raises(ValueError, match="limit_tokens"):
        check(branch, demand, Forecast((cost, replace(token, maximum=21503), *scopes[2:])))
    assert book.balance(cost) == Balance()
    assert all(book.balance(limit) == Balance() for limit in scopes)
    exhausted = replace(service, pace=Pace(21504, 1, timedelta(seconds=1), 21503))
    denied = Forecast((*scopes, exhausted), policies=(policy,))
    with pytest.raises(ValueError, match="pace_tokens"):
        check(branch, demand, denied)
    assert all(denied.balance(limit) == Balance() for limit in (*scopes, exhausted))
    check(branch, demand, book)
    assert book.balance(service) == Balance(exposed=21504)
    assert book.balance(cost) == Balance(exposed=profile.maximum)
    assert book.balance(token) == Balance(exposed=21504)
    with pytest.raises(ValueError, match="duplicate_step"):
        check(branch, replace(demand, attempt=uuid7()), book)
    assert book.balance(cost).total == profile.maximum
    assert capacity.release(demand, confirmed=True)


def test_admission_distinguishes_permanent_limits_and_releases_only_confirmed_resources() -> None:
    from itertools import permutations

    capacity = Capacity(10, 2, 1, 4, 2, 100, 210, 32)
    a = Demand(uuid7(), uuid7(), TIMING, 1, 100, 10)
    b = replace(a, attempt=uuid7(), owner=uuid7(), children=3, memory=12)
    c = replace(b, attempt=uuid7(), children=0, tokens=10, memory=10)
    stop = replace(c, attempt=uuid7(), control=True, tokens=0, memory=0)
    for order in permutations((a, b, c, stop)):
        pool = Slots(capacity)
        for demand in (a, b, c, stop):
            assert pool.admit(demand, NOW) is Admission.ACQUIRED
            assert pool.admit(demand, NOW) is Admission.DUPLICATE
        for oversized in (replace(a, children=7), replace(a, tokens=101), replace(a, memory=33)):
            assert pool.admit(replace(oversized, attempt=uuid7()), NOW) is Admission.TOO_LARGE
        extra = replace(a, attempt=uuid7())
        assert pool.admit(extra, END) is Admission.EXPIRED
        assert pool.admit(extra, NOW) is Admission.BUSY
        assert not pool.release(a, confirmed=False)
        assert not pool.release(replace(a, memory=0), confirmed=True)
        assert pool.admit(extra, NOW) is Admission.BUSY
        assert pool.admit(replace(stop, attempt=uuid7()), NOW) is Admission.ACQUIRED
        assert pool.admit(replace(stop, attempt=uuid7()), NOW) is Admission.BUSY
        for item in order:
            assert pool.release(item, confirmed=True)
            assert not pool.release(item, confirmed=True)
        for demand in (a, b, c, stop):
            assert pool.admit(replace(demand, attempt=uuid7()), NOW) is Admission.ACQUIRED


def test_repeated_hour_cannot_release_another_physical_slot() -> None:
    from zoneinfo import ZoneInfo

    rome = ZoneInfo("Europe/Rome")
    early = datetime(2026, 10, 25, 2, 30, tzinfo=rome, fold=0)
    later = early.replace(fold=1)
    pool = Slots(Capacity(2, 1, 0, 1, 1, 100, 100, 30))
    demand = Demand(uuid7(), uuid7(), replace(TIMING, deadline=later), 0, 100, 20)
    assert pool.acquire(demand, early)
    assert not pool.release(
        replace(demand, schedule=replace(TIMING, deadline=early)), confirmed=True
    )
    assert pool.release(demand, confirmed=True)


@pytest.mark.parametrize("stop_first", [True, False])
@pytest.mark.parametrize("released_first", [0, 1])
def test_fault_isolates_batch_even_if_another_caller_cancels(
    stop_first: bool, released_first: int
) -> None:
    from dante.modules.intelligence.application.capacity import Resident

    pool = Slots(Capacity(3, 1, 0, 2, 2, 100, 200, 30))
    resident = Resident(pool, ready=True)
    replacement = Resident(pool, ready=True)
    a = Demand(uuid7(), uuid7(), TIMING, 0, 90, 15)
    batch = (a, replace(a, attempt=uuid7(), owner=uuid7()))
    extra = replace(a, attempt=uuid7())
    for item in batch:
        assert resident.admit(item, NOW) is Admission.ACQUIRED
        assert resident.permitted(item, NOW)
    if stop_first:
        assert resident.cancel(a)
        assert not resident.permitted(a, NOW)
        assert resident.permitted(batch[1], NOW)
    resident.isolate()
    assert resident.cancel(a)
    for item in batch:
        assert not resident.permitted(item, NOW)
        assert not resident.release(item, confirmed=False)
        assert not replacement.release(item, confirmed=True)
    assert resident.admit(extra, NOW) is Admission.UNAVAILABLE
    assert replacement.admit(extra, NOW) is Admission.BUSY
    assert pool.acquire(replace(extra, attempt=uuid7(), control=True, tokens=0, memory=0), NOW)
    assert resident.release(batch[released_first], confirmed=True)
    assert not resident.release(batch[released_first], confirmed=True)
    assert replacement.admit(extra, NOW) is Admission.ACQUIRED
    another = replace(extra, attempt=uuid7())
    assert replacement.admit(another, NOW) is Admission.BUSY
    assert resident.release(batch[1 - released_first], confirmed=True)
    assert resident.admit(another, NOW) is Admission.UNAVAILABLE
    assert replacement.admit(another, NOW) is Admission.ACQUIRED
    assert not replacement.permitted(another, END)


def test_capacity_study_preserves_denominators_bursts_and_parallel_occupancy() -> None:
    from fractions import Fraction

    from dante.modules.intelligence.application.cost_report import Evaluation
    from dante.modules.intelligence.application.exposure import Observation, Result
    from dante.modules.intelligence.application.sizing import (
        Resource,
        Sample,
        Span,
        State,
        compare,
        measure,
    )

    run = Window(NOW, NOW + timedelta(seconds=5))
    width = timedelta(seconds=1)
    result = Observation(
        "interactive", "baseline", Result.QUALIFIED, 1, 0, Balance(confirmed=7), 0, 1000, True
    )
    base = Evaluation(uuid7(), frozenset({"private"}), "price", "fixed", 10, 10, 1, result)
    gpu = Resource.GPU
    first = Sample(
        base,
        uuid7(),
        uuid7(),
        NOW,
        State.COLD,
        (
            Span(Resource.QUEUE, 0, 100),
            Span(gpu, 100, 600, 2),
            Span(gpu, 600, 1000, 3),
            Span(Resource.MODEL, 100, 1000),
        ),
        False,
        False,
        first_useful_ms=300,
        input_tokens=20,
        output_tokens=11,
        recomputations=1,
    )
    second = replace(
        first,
        arrived=NOW + timedelta(milliseconds=500),
        evaluation=replace(
            base,
            case=uuid7(),
            sample=replace(result, result=Result.ERROR, elapsed_ms=1200, on_time=False),
        ),
        state=State.UNKNOWN,
        spans=(Span(gpu, 0, 100),),
        first_useful_ms=None,
        input_tokens=None,
        output_tokens=None,
        reconciled=True,
    )
    third = replace(
        second,
        owner=uuid7(),
        arrived=NOW + width,
        state=State.NATIVE,
        evaluation=replace(
            base,
            case=uuid7(),
            sample=Observation(
                "interactive", "baseline", Result.DENIED, 0, 0, Balance(), 0, 1, False, "capacity"
            ),
        ),
        spans=(),
        saturated=True,
        reconciled=False,
        recomputations=None,
    )
    rows = [first, second, third]
    load = measure([second, third, first, first], run, width)
    assert load.received == 3
    assert load.ordinary_per_second == Fraction(3, 5)
    assert load.peak_per_second == 2
    assert load.largest_owner_share == Fraction(2, 3)
    assert load.outcomes == {Result.QUALIFIED: 1, Result.DENIED: 1, Result.ERROR: 1}
    assert load.model_states == {State.NATIVE: 1, State.COLD: 1, State.UNKNOWN: 1}
    assert (load.saturated, load.reconciled, load.qualified_on_time) == (1, 1, 1)
    assert load.resources[gpu].peak_units == 3
    assert load.resources[gpu].mean_units == Fraction(23, 50)
    assert load.resources[gpu].requests == 2
    assert load.resources[gpu].duration_ms.measured == 3
    assert load.resources[Resource.MODEL].duration_ms.p95 == 900
    assert load.resources[Resource.QUEUE].duration_ms.p99 == 100
    assert (load.qualified_ms.p95, load.elapsed_ms.p95, load.first_useful_ms.p50) == (
        1000,
        1200,
        300,
    )
    assert (load.input_tokens.measured, load.output_tokens.p99) == (1, 11)
    assert str(first.owner) not in repr(load)
    assert str(first.environment) not in repr(load)
    assert str(base.case) not in repr(load)
    candidate = [
        replace(
            r,
            evaluation=replace(
                r.evaluation, sample=replace(r.evaluation.sample, configuration="alternative")
            ),
        )
        for r in rows
    ]
    assert compare(reversed(rows), candidate, run, width) == (load, load)
    with pytest.raises(ValueError, match="unpaired"):
        compare(rows, candidate[:2], run, width)
    with pytest.raises(ValueError, match="mixed"):
        measure(rows + candidate, run, width)
    for wrong in (
        replace(candidate[0], owner=uuid7()),
        replace(candidate[0], arrived=NOW + timedelta.resolution),
        replace(candidate[0], evaluation=replace(candidate[0].evaluation, permissions=frozenset())),
    ):
        with pytest.raises(ValueError, match="incompatible"):
            compare(rows, [wrong, *candidate[1:]], run, width)
    different_work = replace(
        candidate[2], evaluation=replace(candidate[2].evaluation, work_units=2)
    )
    with pytest.raises(ValueError, match="incompatible"):
        compare(rows, [*candidate[:2], different_work], run, width)
    with pytest.raises(ValueError, match="conflicting"):
        measure([first, replace(first, output_tokens=12)], run, width)
    with pytest.raises(ValueError, match="mixed"):
        measure([first, replace(second, environment=uuid7())], run, width)
    with pytest.raises(ValueError, match="incomplete"):
        measure([replace(first, arrived=run.end)], run, width)
    assert measure([third], run, width).first_useful_ms.p99 is None
    with pytest.raises(ValueError, match="inconsistent_native"):
        replace(third, output_tokens=1)
    with pytest.raises(ValueError, match="invalid_capacity_sample"):
        replace(first, first_useful_ms=1001)
    with pytest.raises(ValueError, match="invalid_units"):
        Span(gpu, 0, 1, True)
    with pytest.raises(ValueError, match="invalid_resource_interval"):
        Span(gpu, 7, 7)
    with pytest.raises(ValueError, match="invalid_peak_interval"):
        measure(rows, run, timedelta())


def test_capacity_distributions_recompute_ranks_after_combining_unequal_batches() -> None:
    from dante.modules.intelligence.application.sizing import distribution

    values = [None, *range(100, 0, -1), None]
    combined = distribution(values)
    assert (combined.measured, combined.p50, combined.p95, combined.p99) == (100, 50, 95, 99)
    assert distribution(reversed(values)) == combined
    assert distribution([None]).measured == 0


def test_shared_load_pairs_native_cases_and_counts_only_actual_overlap() -> None:
    from typing import Any

    from dante.modules.intelligence.application.cost_report import Evaluation
    from dante.modules.intelligence.application.exposure import Observation, Result
    from dante.modules.intelligence.application.sizing import (
        Distribution,
        Resource,
        Sample,
        Span,
        State,
        compare_shared,
    )

    env, owner = uuid7(), uuid7()
    ms = timedelta(milliseconds=1)
    window = Window(NOW, NOW + 100 * ms)
    pool = Resource.CONNECTION

    def request(family: str, offset: int, elapsed: int) -> Sample:
        obs = Observation(family, "shared", Result.QUALIFIED, 0, 0, Balance(), 0, elapsed, True)
        ev = Evaluation(uuid7(), frozenset({"self"}), "local", "read", 0, 0, 1, obs)
        return Sample(
            ev,
            owner,
            env,
            NOW + offset * ms,
            State.NATIVE,
            (Span(pool, 0, elapsed),) if elapsed else (),
            False,
            False,
        )

    def revise(row: Sample, **kwargs: Any) -> Sample:
        updated = replace(row.evaluation.sample, **kwargs)
        return replace(row, evaluation=replace(row.evaluation, sample=updated))

    long = request("list", 0, 50)
    short = request("edit", 10, 5)
    error = revise(request("list", 12, 4), result=Result.ERROR, on_time=False)
    base = [
        replace(revise(long, configuration="alone", elapsed_ms=60), spans=(Span(pool, 0, 60),)),
        revise(short, configuration="alone"),
        revise(error, configuration="alone", result=Result.QUALIFIED, on_time=True),
    ]
    extra = request("retrieve", 40, 10)
    adjacent = request("retrieve", 50, 20)
    other = request("check", 13, 1)
    mixed = [long, short, error, extra, adjacent, other, other]
    with pytest.raises(ValueError, match="empty_capacity_study"):
        compare_shared([], mixed, window, ms)
    with pytest.raises(ValueError, match="incomplete_capacity_window"):
        compare_shared(base, [revise(long, elapsed_ms=10**22), *mixed[1:]], window, ms)
    with pytest.raises(ValueError, match="incompatible_capacity_study"):
        compare_shared(
            base,
            [
                replace(long, evaluation=replace(long.evaluation, permissions=frozenset())),
                *mixed[1:],
            ],
            window,
            ms,
        )
    study = compare_shared(reversed(base), iter(mixed), window, ms)
    assert study.shared_peaks == {pool: 4}
    assert study.simultaneous == {pool: 11 * ms}
    assert study.native["list"].lost_on_time == 1
    assert study.native["list"].gained_on_time == 0
    # Same aggregate results, but the failure moved to a different case.
    swap = compare_shared(
        [revise(base[0], result=Result.ERROR, on_time=False), *base[1:]], mixed, window, ms
    ).native["list"]
    assert swap.baseline.outcomes == swap.shared.outcomes
    assert swap.lost_on_time == swap.gained_on_time == 1
    assert swap.outcomes == {
        (Result.ERROR, Result.QUALIFIED): 1,
        (Result.QUALIFIED, Result.ERROR): 1,
    }
    assert swap.paired_qualified_delta_ms.measured == 0
    delayed = compare_shared(base, [revise(long, on_time=False), *mixed[1:]], window, ms)
    assert delayed.native["list"].lost_on_time == 2
    # Queue overlap alone is not concurrent use of the pool.
    waiting = replace(extra, spans=(Span(Resource.QUEUE, 0, 10),))
    only_queue = compare_shared(base, [long, short, error, waiting, adjacent], window, ms)
    assert only_queue.simultaneous == {Resource.QUEUE: timedelta(), pool: timedelta()}
    for offset in range(10):
        for units in (1, 4):
            span = Span(pool, offset, 10, units)
            duplicate = replace(
                extra, spans=(span, span), arrived=extra.arrived + timedelta(microseconds=1)
            )
            mixed_claims = compare_shared(base, [long, short, error, duplicate], window, ms)
            assert mixed_claims.shared_peaks[pool] == max(3, 1 + 2 * units)
            assert mixed_claims.simultaneous[pool] == (10 - offset) * ms - timedelta.resolution
    assert study.baseline_peaks == {pool: 3}
    assert study.overlapping_requests == {"retrieve": 1, "check": 1}
    assert study.added["retrieve"].received == 2
    assert study.native["list"].paired_qualified_delta_ms == Distribution(1, -10, -10, -10)
    assert study.native["list"].shared.outcomes == {Result.ERROR: 1, Result.QUALIFIED: 1}
    assert study.native["edit"].paired_qualified_delta_ms.p95 == 0
    assert str(owner) not in repr(study)
    assert str(env) not in repr(study)

    for invalid, reason in (
        ([long, short, error], "unpaired"),
        ([long, short, extra], "unpaired"),
        ([long, error, extra], "unpaired"),
        ([long, short, error, adjacent, other], "no_shared_work"),
        ([*mixed, request("empty", 5, 0)], "no_shared_work"),
        ([*mixed, request("late", 94, 7)], "incomplete"),
        ([*mixed, replace(extra, environment=uuid7())], "mixed"),
        ([*mixed, revise(extra, configuration="different")], "mixed"),
        ([*mixed, revise(long, family="check")], "conflicting"),
        ([replace(long, state=State.UNKNOWN), *mixed[1:]], "expected_native"),
        (
            [replace(long, evaluation=replace(long.evaluation, work_units=2)), *mixed[1:]],
            "incompatible",
        ),
        ([replace(long, arrived=NOW + ms), *mixed[1:]], "incompatible"),
        ([replace(long, owner=uuid7()), *mixed[1:]], "incompatible"),
    ):
        with pytest.raises(ValueError, match=reason):
            compare_shared(base, invalid, window, ms)
