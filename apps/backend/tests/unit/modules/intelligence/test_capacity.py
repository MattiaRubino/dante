"""C21 arithmetic and process-local decisions. Never evidence of server sizing."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

from dante.modules.intelligence import home_gateway as gw
from dante.modules.intelligence.application.automation import CLOSED, Budget, Cause, History, Rules
from dante.modules.intelligence.application.capacity import (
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
    maximum = Budget(1, 0, 2, 2, 0, 2, 2, profile.maximum * 2, 50000)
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
    book = Forecast(scopes)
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
    with pytest.raises(ValueError, match="missing_dimension"):
        check(branch, demand, Forecast((cost,)))
    with pytest.raises(ValueError, match="limit_tokens"):
        check(branch, demand, Forecast((cost, replace(token, maximum=21503), *scopes[2:])))
    assert book.balance(cost) == Balance()
    check(branch, demand, book)
    assert book.balance(cost) == Balance(exposed=profile.maximum)
    assert book.balance(token) == Balance(exposed=21504)
    with pytest.raises(ValueError, match="duplicate_step"):
        check(branch, replace(demand, attempt=uuid7()), book)
    assert book.balance(cost).total == profile.maximum
    assert capacity.release(demand, confirmed=True)
