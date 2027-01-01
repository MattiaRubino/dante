"""Cross-engine occupancy and actual watch transitions on disposable PostgreSQL."""

import asyncio
import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import astuple, replace
from datetime import UTC, datetime, timedelta
from multiprocessing.connection import Connection
from pathlib import Path
from time import monotonic
from typing import override
from uuid import uuid7

import psycopg
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.integration.database.watch_support import MIN, Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene

from dante.modules.intelligence.application.capacity import (
    Admission,
    Capacity,
    Demand,
    Schedule,
    Slots,
)
from dante.modules.watches.authority import Fence, Owner, WorkError
from dante.modules.watches.capacity import Boundary, Permit, current, release, reserve
from dante.modules.watches.commands import Control
from dante.modules.watches.worker import Claim, Observation, Worker, finish, renew
from dante.modules.watches.worker import claim as claim_check
from dante.platform.config.database import DatabaseSettings
from dante.platform.database.mappings.capacity import ExecutionSlotRow as Slot
from dante.platform.database.mappings.watches import (
    WatchCheckRow as Check,
)
from dante.platform.database.mappings.watches import (
    WatchPublicationRow as Card,
)
from dante.platform.database.runtime import create_database_runtime

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]

LIMIT = Capacity(4, 1, 1, 1, 1, 100, 100, 16)
UAT_SQL = Path(__file__).resolve().parents[5] / "infra/uat"


def provision(s: Scenario, limits: Capacity = LIMIT) -> Boundary:
    b = Boundary(uuid7(), 3)
    with s.admin() as conn:
        conn.execute(
            "INSERT INTO dante.execution_pool VALUES (%s,%s,0,%s,%s,%s,%s,%s,%s,%s,%s)",
            (b.scope, b.revision, *astuple(limits)),
        )
    return b


def demand(s: Scenario) -> Demand:
    schedule = Schedule(s.at + 5 * MIN, MIN, timedelta(), timedelta())
    return Demand(uuid7(), uuid7(), schedule, 1, 100, 16)


async def take(s: Scenario, b: Boundary, d: Demand) -> Permit | Admission:
    async with s.factory.begin() as db:
        return await reserve(db, b, d, uuid7(), s.at + MIN)


@pytest.mark.parametrize("repair_first", [False, True])
async def test_cutover_requires_both_physical_stop_and_valid_concurrent_index(
    scene: Scenario, repair_first: bool
) -> None:
    drain = await asyncio.to_thread((UAT_SQL / "check_home_drain.sql").read_text)
    held = await take(scene, provision(scene), demand(scene))
    assert isinstance(held, Permit)
    scene.at = held.until + MIN
    engine = scene.factory.kw["bind"]
    with scene.admin() as admin:
        admin.autocommit = True

        async def disconnect() -> None:
            await engine.dispose()
            deadline = monotonic() + 3
            while admin.execute(
                "SELECT 1 FROM pg_stat_activity WHERE datname=current_database() AND usename='dante_runtime'"
            ).fetchone():
                assert monotonic() < deadline
                await asyncio.sleep(0.01)

        await disconnect()
        with pytest.raises(psycopg.errors.ObjectInUse, match="execution"):
            admin.execute(drain)
        check = await asyncio.to_thread((UAT_SQL / "check_release_indexes.sql").read_text)
        assert admin.execute(check).fetchone() == (True,)
        admin.execute(
            "CREATE TABLE dante.cutover_probe AS SELECT id, 1 AS v FROM generate_series(1,2) AS id"
        )
        with pytest.raises(psycopg.errors.UniqueViolation):
            admin.execute("CREATE UNIQUE INDEX CONCURRENTLY probe_idx ON dante.cutover_probe(v)")
        assert admin.execute(check).fetchone() == (False,)

        def repair() -> None:
            admin.execute("UPDATE dante.cutover_probe SET v = id WHERE id = 2")
            admin.execute("REINDEX INDEX dante.probe_idx")
            assert admin.execute(check).fetchone() == (True,)

        if repair_first:
            repair()
            with pytest.raises(psycopg.errors.ObjectInUse, match="execution"):
                admin.execute(drain)
        async with scene.factory.begin() as db:
            assert not await release(db, held, confirmed=False)
            assert await release(db, held, confirmed=True)
        await disconnect()
        assert admin.execute(drain).statusmessage == "DO"
        if not repair_first:
            still_invalid = admin.execute(check).fetchone()
            assert still_invalid == (False,)
            repair()
        final_drain = admin.execute(drain)
        assert final_drain.statusmessage == "DO"


async def test_last_slot_serializes_independent_engines_and_requires_physical_ack(
    scene: Scenario,
) -> None:
    s = scene
    b = provision(s)
    a, other = demand(s), demand(s)
    # Counterexample: two process-local gates both admit the same final capacity.
    assert Slots(LIMIT).acquire(a, s.at)
    assert Slots(LIMIT).acquire(other, s.at)
    second = create_database_runtime(s.db.runtime_settings())
    try:
        barrier = asyncio.Barrier(2)

        async def run(factory: async_sessionmaker[AsyncSession], d: Demand) -> Permit | Admission:
            async with factory.begin() as db:
                await db.connection()
                await barrier.wait()
                return await reserve(db, b, d, uuid7(), s.at + MIN)

        async with asyncio.timeout(8):
            pair = await asyncio.gather(run(s.factory, a), run(second.session_factory, other))
        (held,) = [p for p in pair if isinstance(p, Permit)]
        assert pair.count(Admission.BUSY) == 1
        winner, loser = (a, other) if held.attempt == a.attempt else (other, a)
        assert await take(s, b, winner) == Admission.DUPLICATE
        assert isinstance(await take(s, provision(s), loser), Permit)
        async with second.session_factory.begin() as db:
            assert await current(db, held)
        s.at = held.until
        async with second.session_factory.begin() as db:
            assert not await current(db, held)
            assert not await release(db, held, confirmed=False)
            for wrong in (
                replace(held, worker=uuid7()),
                replace(held, owner=uuid7()),
                replace(held, identity=uuid7()),
                replace(held, until=s.at + MIN),
                replace(held, boundary=replace(b, revision=4)),
            ):
                assert not await release(db, wrong, confirmed=True)
        assert await take(s, b, loser) == Admission.BUSY
        async with second.session_factory.begin() as db:
            assert await release(db, held, confirmed=True)
        successor = await take(s, b, winner)
        assert isinstance(successor, Permit)
        async with s.factory.begin() as db:
            assert not await release(db, held, confirmed=True)
            assert await current(db, successor)
    finally:
        await second.dispose()


async def test_rollback_stale_policy_and_permanent_refusal_do_not_charge_capacity(
    scene: Scenario,
) -> None:
    s = scene
    b = provision(s)
    a = demand(s)
    for wrong in (replace(b, scope=uuid7()), replace(b, revision=4)):
        with pytest.raises(WorkError, match="unknown_capacity_policy"):
            await take(s, wrong, a)

    async def abandon() -> None:
        async with s.factory.begin() as db:
            assert isinstance(await reserve(db, b, a, uuid7(), s.at + MIN), Permit)
            raise RuntimeError("abandon")

    with pytest.raises(RuntimeError, match="abandon"):
        await abandon()
    for large in (replace(a, children=2), replace(a, memory=17), replace(a, tokens=101)):
        assert await take(s, b, large) == Admission.TOO_LARGE
    assert (
        await take(s, b, replace(a, schedule=replace(a.schedule, work=5 * MIN)))
        == Admission.EXPIRED
    )
    async with s.factory.begin() as db:
        assert await db.scalar(select(Slot.permit)) is None
    assert isinstance(await take(s, b, a), Permit)
    with s.admin() as conn:
        conn.execute("UPDATE dante.execution_pool SET revision=4 WHERE scope=%s", (b.scope,))
    with pytest.raises(WorkError, match="undrained_capacity"):
        await take(s, replace(b, revision=4), demand(s))


async def test_all_resource_dimensions_share_the_local_rule_and_control_lane(
    scene: Scenario,
) -> None:
    s = scene
    a = demand(s)
    peer = replace(demand(s), children=0, memory=1, tokens=1)
    limits = Capacity(5, 1, 1, 2, 1, 100, 101, 17)
    b = provision(s, limits)
    local = Slots(limits)
    control = replace(peer, control=True, tokens=0, memory=0)
    for request, expected in (
        (a, Admission.ACQUIRED),
        (replace(peer, owner=a.owner), Admission.BUSY),
        (replace(peer, children=1), Admission.BUSY),
        (replace(peer, tokens=2), Admission.BUSY),
        (replace(peer, memory=2), Admission.BUSY),
        (peer, Admission.ACQUIRED),
        (replace(peer, attempt=uuid7(), owner=uuid7(), tokens=0, memory=0), Admission.BUSY),
        (replace(control, attempt=uuid7()), Admission.ACQUIRED),
        (replace(control, attempt=uuid7()), Admission.BUSY),
    ):
        result = await take(s, b, request)
        assert local.admit(request, s.at) == expected
        assert (Admission.ACQUIRED if isinstance(result, Permit) else result) == expected


class Host:
    def __init__(self, source: Scenario, boundary: Boundary):
        self.source = source
        self.execution_boundary = boundary

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.source.current(owner, epoch)


class NativeRead:
    def __init__(self, s: Scenario):
        self.s = s
        self.claims: list[Claim] = []

    async def observe(self, claim: Claim) -> Observation:
        self.claims.append(claim)
        assert claim.permit is not None
        async with self.s.factory.begin() as db:
            assert await current(db, claim.permit)
            assert await db.scalar(select(Check.worker_ref)) == claim.worker
        return Observation("NO_WINDOW", self.s.at)

    async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
        return await self.s.verify(db, claim, observation)


async def test_contention_never_advances_the_check_and_a_completed_read_returns_capacity(
    scene: Scenario,
) -> None:
    s = scene
    b = provision(s)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    worker = await Worker.start(s.factory, Host(s, b), s.fence)
    read = NativeRead(s)
    full = await take(s, b, demand(s))
    assert isinstance(full, Permit)
    assert await worker.run_once(MIN, read) is None
    async with s.factory.begin() as db:
        assert (
            await db.execute(select(Check.state, Check.generation, Check.worker_ref))
        ).one() == ("DUE", 0, None)
        assert await release(db, full, confirmed=True)
        # No waiting on a busy pool while holding the private owner fence.
        async with asyncio.timeout(3):
            assert await worker.run_once(MIN, read) is None
    assert not read.claims
    assert await worker.run_once(MIN, read) == "ACTIVE"
    assert read.claims[0].generation == 1
    async with s.factory.begin() as db:
        assert await db.scalar(select(Slot.permit)) is None
        assert (await db.scalars(select(Check.state).order_by(Check.slot))).all() == [
            "NO_WINDOW",
            "DUE",
        ]


async def test_control_remains_available_during_work_and_stop_fences_late_publication(
    scene: Scenario,
) -> None:
    s = scene
    accepted = await s.submit(await s.envelope())
    s.at += 15 * MIN
    b = provision(s)
    settings = s.db.runtime_settings().model_copy(update={"pool_size": 1, "max_overflow": 0})
    ordinary = create_database_runtime(settings)
    protected = create_database_runtime(settings)

    class StopDuringRead(NativeRead):
        @override
        async def observe(self, claim: Claim) -> Observation:
            await super().observe(claim)
            denied = replace(demand(s), owner=s.fence.owner.account, children=0, memory=0, tokens=0)
            assert await take(s, b, denied) == Admission.BUSY
            stop = Control(accepted.watch, accepted.revision)
            reserved = replace(s, factory=protected.session_factory)
            async with ordinary.engine.connect(), asyncio.timeout(4):
                control = await take(reserved, b, replace(denied, control=True))
                assert isinstance(control, Permit)
                receipt = await reserved.submit(await reserved.envelope(stop), stop)
                assert receipt.current == "STOPPED"
            async with s.factory.begin() as db:
                assert await release(db, control, confirmed=True)
                assert claim.permit is not None
                assert await current(db, claim.permit)
            return s.window()

    try:
        worker = await Worker.start(ordinary.session_factory, Host(s, b), s.fence)
        with pytest.raises(WorkError, match="lost_claim"):
            await worker.run_once(MIN, StopDuringRead(s))
    finally:
        await ordinary.dispose()
        await protected.dispose()
    async with s.factory.begin() as db:
        assert await db.scalar(select(Slot.permit)) is None
        assert await db.scalar(select(Card.card_ref)) is None
        assert await db.scalar(select(Check.state)) == "CANCELLED"


async def test_lost_worker_cannot_revive_a_still_running_execution(scene: Scenario) -> None:
    s = scene
    b = provision(s)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    worker = await Worker.start(s.factory, Host(s, b), s.fence)

    class Interrupted(NativeRead):
        @override
        async def observe(self, claim: Claim) -> Observation:
            await super().observe(claim)
            raise asyncio.CancelledError

    interrupted = Interrupted(s)
    with pytest.raises(asyncio.CancelledError):
        await worker.run_once(MIN, interrupted)
    old = interrupted.claims[0]
    assert old.permit is not None
    s.at = old.until
    restarted = await Worker.start(s.factory, Host(s, b), s.fence)
    read = NativeRead(s)
    assert await restarted.run_once(MIN, read) is None
    assert not read.claims
    async with s.factory.begin() as db:
        assert not await current(db, old.permit)
        assert await db.scalar(select(Check.generation)) == 1
        assert await release(db, old.permit, confirmed=True)
    assert await restarted.run_once(MIN, read) == "ACTIVE"
    assert read.claims[0].generation == 2
    assert read.claims[0].check == old.check


async def test_all_claim_paths_bind_the_host_policy_worker_attempt_and_expiry(
    scene: Scenario,
) -> None:
    s = scene
    b = provision(s)
    host = Host(s, b)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    with pytest.raises(WorkError, match="unknown_capacity_policy"):
        await Worker.start(s.factory, Host(s, replace(b, revision=1)), s.fence)
    with pytest.raises(WorkError, match="incompatible_capacity"):
        await Worker.start(s.factory, Host(s, provision(s, replace(LIMIT, connections=2))), s.fence)
    token = await claim_check(s.factory, host, s.fence, uuid7(), MIN)
    assert token is not None
    permit = token.permit
    assert permit is not None
    with pytest.raises(WorkError, match="invalid_renewal"):
        await renew(s.factory, host, token, 2 * MIN)
    for wrong in (
        None,
        replace(permit, worker=uuid7()),
        replace(permit, owner=uuid7()),
        replace(permit, identity=uuid7()),
        replace(permit, attempt=uuid7()),
        replace(permit, boundary=replace(b, revision=5)),
    ):
        with pytest.raises(WorkError, match="lost_claim"):
            await finish(
                s.factory, host, replace(token, permit=wrong), Observation("UNKNOWN", s.at), s
            )
    async with s.factory.begin() as db:
        assert await release(db, permit, confirmed=True)
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, host, token, Observation("UNKNOWN", s.at), s)
    async with s.factory.begin() as db:
        assert await db.scalar(select(Check.state)) == "HELD"
        assert await db.scalar(select(Check.observed_at)) is None


def _executor(settings: DatabaseSettings, b: Boundary, pipe: Connection) -> int:
    """One independent process. No inherited event loop, ORM state or database connection."""

    async def execute() -> int:
        runtime = create_database_runtime(settings)
        try:
            assert await runtime.is_ready()
            pipe.send(os.getpid())
            assert pipe.poll(30)
            d, until = pipe.recv()
            async with runtime.session_factory.begin() as db:
                result = await reserve(db, b, d, uuid7(), until)
            pipe.send(result)
            if isinstance(result, Permit):
                # Stay alive without holding any database transaction.
                assert pipe.poll(30)
                assert pipe.recv() == "running"
                pipe.send(result.identity)
                assert pipe.poll(30)
                assert pipe.recv() == "stop"
                async with runtime.session_factory.begin() as db:
                    assert await release(db, result, confirmed=True)
            return os.getpid()
        finally:
            await runtime.dispose()
            pipe.close()

    return asyncio.run(execute())


async def test_two_processes_serialize_and_expiry_cannot_free_a_live_executor(
    scene: Scenario,
) -> None:
    s = scene
    b = provision(s)
    ctx = multiprocessing.get_context("spawn")
    pipes = [ctx.Pipe() for _ in range(2)]

    def receive(pipe: Connection) -> object:
        assert pipe.poll(30)
        return pipe.recv()

    with ProcessPoolExecutor(max_workers=2, mp_context=ctx) as workers:
        try:
            jobs = [workers.submit(_executor, s.db.runtime_settings(), b, end) for _, end in pipes]
            first, second = (parent for parent, _ in pipes)
            pids = await asyncio.gather(*(asyncio.to_thread(receive, c) for c in (first, second)))
            assert len(set(pids)) == 2
            s.at = datetime.now(UTC)
            for parent, _ in pipes:
                parent.send((demand(s), s.at + MIN))
            results = await asyncio.gather(
                *(asyncio.to_thread(receive, c) for c in (first, second))
            )
            (held,) = [p for p in results if isinstance(p, Permit)]
            assert results.count(Admission.BUSY) == 1
            leader = pipes[results.index(held)][0]
            s.at = held.until
            async with s.factory.begin() as db:
                assert not await current(db, held)
            assert await take(s, b, demand(s)) == Admission.BUSY
            leader.send("running")
            assert await asyncio.to_thread(receive, leader) == held.identity
            leader.send("stop")
            assert await asyncio.gather(*(asyncio.wrap_future(job) for job in jobs)) == pids
            assert isinstance(await take(s, b, demand(s)), Permit)
        finally:
            for parent, end in pipes:
                parent.close()
                end.close()


async def test_old_snapshot_cannot_certify_progress_after_an_independent_release(
    scene: Scenario,
) -> None:
    s = scene
    held = await take(s, provision(s), demand(s))
    assert isinstance(held, Permit)
    async with s.factory.begin() as prior:
        await prior.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        assert await prior.scalar(select(Slot.permit)) == held.identity
        async with s.factory.begin() as other:
            assert await release(other, held, confirmed=True)
        with pytest.raises(DBAPIError) as changed:
            await current(prior, held)
        assert getattr(changed.value.orig, "sqlstate", None) == "40001"
        await prior.rollback()
    async with s.factory.begin() as fresh:
        assert not await current(fresh, held)


async def test_another_account_can_stop_its_watch_under_ordinary_saturation(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = scene
    b = provision(first)
    ordinary = replace(demand(first), owner=first.fence.owner.account)
    occupied = await take(first, b, ordinary)
    assert isinstance(occupied, Permit)
    with monkeypatch.context() as patch:
        async with owner_scene(first.db, patch) as second:
            assert second.fence.owner.account != occupied.owner
            accepted = await second.submit(await second.envelope())
            additional = replace(ordinary, attempt=uuid7())
            assert await take(first, b, additional) == Admission.BUSY
            stop = Control(accepted.watch, accepted.revision)
            control = replace(
                demand(second),
                control=True,
                children=0,
                memory=0,
                tokens=0,
                owner=second.fence.owner.account,
            )
            grant = await take(second, b, control)
            assert isinstance(grant, Permit)
            assert (await second.submit(await second.envelope(stop), stop)).current == "STOPPED"
            async with second.factory.begin() as db:
                assert await release(db, grant, confirmed=True)
    async with first.factory.begin() as db:
        assert await current(db, occupied)
        assert await release(db, occupied, confirmed=True)


@pytest.mark.parametrize("stage", ["startup", "reservation", "committed", "successor"])
async def test_loss_of_authority_at_worker_boundaries_prevents_progress(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    from typing import Any

    from dante.modules.watches import capacity, worker

    s = scene
    host = Host(s, provision(s))
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    read = NativeRead(s)
    module, name = {
        "startup": (capacity, "preflight"),
        "reservation": (capacity, "reserve"),
        "committed": (worker, "_claim"),
        "successor": (worker, "reserve"),
    }[stage]
    original = getattr(module, name)

    async def lose(*args: Any, **kwargs: Any) -> Any:
        result = await original(*args, **kwargs)
        s.trusted = False
        return result

    monkeypatch.setattr(module, name, lose)
    if stage == "startup":
        with pytest.raises(WorkError, match="unproven_history"):
            await Worker.start(s.factory, host, s.fence)
    else:
        service = await Worker.start(s.factory, host, s.fence)
        with pytest.raises(WorkError, match="unproven_history"):
            await service.run_once(MIN, read)
    assert not s.trusted
    assert len(read.claims) == int(stage == "successor")
    async with s.factory.begin() as db:
        assert await db.scalar(select(Slot.permit)) is None
        (check,) = (await db.scalars(select(Check))).all()
        assert check.state == ("HELD" if stage in {"committed", "successor"} else "DUE")
        assert check.observed_at is None
        assert await db.scalar(select(Card.card_ref)) is None


@pytest.mark.parametrize("blocked", ["pool", "owner"])
async def test_claim_wait_cannot_outlive_its_budget(scene: Scenario, blocked: str) -> None:
    from contextlib import AsyncExitStack

    from dante.modules.watches.authority import lock_owner

    s = scene
    b = provision(s)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    runtime = create_database_runtime(
        s.db.runtime_settings().model_copy(update={"pool_size": 1, "max_overflow": 0})
    )
    read = NativeRead(s)
    try:
        worker = await Worker.start(runtime.session_factory, Host(s, b), s.fence)
        async with AsyncExitStack() as stack:
            if blocked == "pool":
                await stack.enter_async_context(runtime.engine.connect())
            else:
                db = await stack.enter_async_context(s.factory.begin())
                await lock_owner(db, s.fence.owner)
            async with asyncio.timeout(2):
                with pytest.raises(WorkError, match="expired_claim"):
                    await worker.run_once(timedelta(milliseconds=200), read)
        assert not read.claims
        async with s.factory.begin() as db:
            assert await db.scalar(select(Check.generation)) == 0
            assert await db.scalar(select(Slot.permit)) is None
        assert await worker.run_once(MIN, read) == "ACTIVE"
    finally:
        await runtime.dispose()


@pytest.mark.parametrize("stage", ["reserve", "commit", "closing", "margin", "policy"])
async def test_phase_reserves_survive_delays_and_profile_replacement(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    from typing import Any

    from dante.modules.watches import capacity, worker

    s = scene
    timing = capacity.Timing(20 * MIN, 8 * MIN, 2 * MIN)
    b = replace(provision(s), timing=timing)
    host = Host(s, b)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    runner = await Worker.start(s.factory, host, s.fence)

    class Delay(NativeRead):
        @override
        async def observe(self, claim: Claim) -> Observation:
            result = await super().observe(claim)
            if stage == "closing":
                s.at = claim.until - timing.closing - timing.margin
            return result

        @override
        async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
            assert stage == "margin"
            s.at = claim.until - timing.margin
            return True

    reader = Delay(s)
    assert await runner.run_once(timing.required, reader) is None
    if stage in ("reserve", "commit", "policy"):
        module, name = (capacity, "reserve") if stage == "reserve" else (worker, "_claim")
        original = getattr(module, name)

        async def wait(*args: Any, **kwargs: Any) -> Any:
            result = await original(*args, **kwargs)
            if stage == "policy":
                host.execution_boundary = replace(b, timing=capacity.Timing())
            else:
                s.at += 10 * MIN
            return result

        monkeypatch.setattr(module, name, wait)
    with pytest.raises(
        WorkError, match="unknown_capacity_policy" if stage == "policy" else "expired_claim"
    ):
        await runner.run_once(40 * MIN, reader)
    assert len(reader.claims) == int(stage in ("closing", "margin"))
    async with s.factory.begin() as db:
        assert await db.scalar(select(Check.generation)) == int(stage != "reserve")
        assert await db.scalar(select(Check.observed_at)) is None
        assert await db.scalar(select(Slot.permit)) is None
        assert await db.scalar(select(Card.card_ref)) is None


async def test_worker_cannot_fall_back_to_local_after_distributed_startup(scene: Scenario) -> None:
    s = scene
    b = provision(s)
    host = Host(s, b)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    worker = await Worker.start(s.factory, host, s.fence)
    del host.execution_boundary
    read = NativeRead(s)
    with pytest.raises(WorkError, match="unknown_capacity_policy"):
        await worker.run_once(MIN, read)
    assert not read.claims
    async with s.factory.begin() as db:
        assert await db.scalar(select(Check.generation)) == 0
        assert await db.scalar(select(Slot.permit)) is None


async def test_final_verification_wait_rolls_back_without_abandoning_a_completed_slot(
    scene: Scenario,
) -> None:
    s = scene
    b = provision(s)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    worker = await Worker.start(s.factory, Host(s, b), s.fence)
    blocked = asyncio.Event()

    class Waiting(NativeRead):
        @override
        async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
            blocked.set()
            await asyncio.Event().wait()
            raise AssertionError("unexpected wakeup")

    async with asyncio.timeout(4):
        with pytest.raises(WorkError, match="expired_claim"):
            await worker.run_once(timedelta(milliseconds=600), Waiting(s))
    assert blocked.is_set()
    async with s.factory.begin() as db:
        assert await db.scalar(select(Check.state)) == "HELD"
        assert await db.scalar(select(Slot.permit)) is None
        assert await db.scalar(select(Check.observed_at)) is None
        assert await db.scalar(select(Card.card_ref)) is None
    s.at += MIN
    assert await worker.run_once(MIN, NativeRead(s)) == "ACTIVE"


async def test_rotation_prevents_a_faster_replica_from_overtaking_a_waiting_owner(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a = scene
    b = provision(a)
    async with owner_scene(a.db, monkeypatch) as other:
        await a.submit(await a.envelope())
        await other.submit(await other.envelope())
        a.at = other.at = a.at + 15 * MIN
        first, second = Host(a, b), Host(other, b)
        full = await take(a, b, demand(a))
        assert isinstance(full, Permit)
        for _ in range(2):
            assert await claim_check(other.factory, second, other.fence, uuid7(), MIN) is None
        async with a.factory.begin() as db:
            assert await release(db, full, confirmed=True)
        assert await claim_check(a.factory, first, a.fence, uuid7(), MIN) is None
        won = await claim_check(other.factory, second, other.fence, uuid7(), MIN)
        assert won is not None
        assert won.permit is not None
        async with other.factory.begin() as db:
            assert await release(db, won.permit, confirmed=True)
        resumed = await claim_check(a.factory, first, a.fence, uuid7(), MIN)
        assert resumed is not None
        assert resumed.permit is not None


@pytest.mark.parametrize(
    "change", ["stop", "expiry", "revision", "different_pool", "spare", "at_limit", "retired"]
)
async def test_rotation_cannot_block_available_capacity_for_an_ineligible_peer(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
    change: str,
) -> None:
    from dante.modules.watches.rotation import POLL

    a = scene
    pool = provision(a, replace(LIMIT, in_flight=2) if change in {"spare", "at_limit"} else LIMIT)
    async with owner_scene(a.db, monkeypatch) as b:
        await a.submit(await a.envelope())
        queued = await b.submit(await b.envelope())
        a.at = b.at = a.at + 15 * MIN
        holder = await take(a, pool, demand(a))
        assert isinstance(holder, Permit)
        assert await claim_check(b.factory, Host(b, pool), b.fence, uuid7(), MIN) is None
        async with a.factory.begin() as db:
            assert await release(db, holder, confirmed=True)
        if change == "stop":
            stop = Control(queued.watch, queued.revision)
            await b.submit(await b.envelope(stop), stop)
        elif change == "expiry":
            a.at = b.at = a.at + 2 * POLL
        elif change == "revision":
            with a.admin() as conn:
                conn.execute(
                    "UPDATE dante.execution_pool SET revision=revision+1 WHERE scope=%s",
                    (pool.scope,),
                )
            pool = replace(pool, revision=pool.revision + 1)
        elif change == "different_pool":
            pool = provision(a)
        elif change == "at_limit":
            peer = replace(demand(a), owner=b.fence.owner.account, children=0)
            assert isinstance(await take(a, pool, peer), Permit)
        elif change == "retired":
            with a.admin() as conn:
                conn.execute(
                    "UPDATE dante.watch_epoch SET state='ISOLATED' WHERE account_ref=%s",
                    (b.fence.owner.account,),
                )
        acquired = await claim_check(a.factory, Host(a, pool), a.fence, uuid7(), MIN)
        assert acquired is not None
        assert acquired.permit is not None
        if change == "spare":
            reserved = await claim_check(b.factory, Host(b, pool), b.fence, uuid7(), MIN)
            assert reserved is not None
            assert reserved.permit is not None


@pytest.mark.parametrize(
    ("seconds", "balance"), [(1, 750000), (4, 0), (6, -500000), (12, -1000000)]
)
async def test_rotation_settles_elapsed_service_once_only_after_physical_release(
    scene: Scenario,
    seconds: int,
    balance: int,
) -> None:
    from dante.modules.watches.capacity import Timing
    from dante.platform.database.mappings.capacity import WatchRotationRow as Turn

    s = scene
    pool = replace(
        provision(s),
        timing=Timing(timedelta(seconds=3), timedelta(seconds=1), timedelta(seconds=1)),
    )
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    claim = await claim_check(s.factory, Host(s, pool), s.fence, uuid7(), MIN)
    assert claim is not None
    permit = claim.permit
    assert permit is not None
    s.at += timedelta(seconds=seconds)
    async with s.factory.begin() as db:
        assert await db.scalar(select(Slot.watch_service_us)) == 4000000
        assert not await release(db, permit, confirmed=False)
        assert not await release(db, replace(permit, identity=uuid7()), confirmed=True)
        assert await db.scalar(select(Turn.credit)) == 0
        assert await release(db, permit, confirmed=True)
        await db.rollback()
    async with s.factory.begin() as db:
        assert await db.scalar(select(Turn.credit)) == 0
        assert await release(db, permit, confirmed=True)
        assert not await release(db, permit, confirmed=True)
    async with s.factory.begin() as db:
        assert (await db.execute(select(Turn.credit, Turn.watch_ref, Turn.attempt))).one() == (
            balance,
            None,
            None,
        )


async def test_rotation_does_not_create_a_waiter_if_authority_is_lost_on_busy(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from typing import Any

    from dante.modules.watches import capacity
    from dante.platform.database.mappings.capacity import WatchRotationRow as Turn

    s = scene
    pool = provision(s)
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    held = await take(s, pool, demand(s))
    assert isinstance(held, Permit)
    original = capacity.reserve

    async def lose(*args: Any, **kwargs: Any) -> Admission | Permit:
        result = await original(*args, **kwargs)
        assert result == Admission.BUSY
        s.trusted = False
        return result

    monkeypatch.setattr(capacity, "reserve", lose)
    with pytest.raises(WorkError):
        await claim_check(s.factory, Host(s, pool), s.fence, uuid7(), MIN)
    async with s.factory.begin() as db:
        assert await db.scalar(select(Turn.ticket)) is None
        assert await db.scalar(select(Slot.permit)) == held.identity
        assert await db.scalar(select(Check.generation)) == 0


async def test_rotation_survives_reordered_retries_and_reserves_the_control_lane(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.platform.database.mappings.capacity import WatchRotationRow as Turn

    a = scene
    pool = provision(a)
    async with owner_scene(a.db, monkeypatch) as b, owner_scene(a.db, monkeypatch) as c:
        people = (a, b, c)
        for s in people:
            for _ in range(3):
                s.origin = replace(s.origin, clause=uuid7())
                await s.submit(await s.envelope())
        a.at = b.at = c.at = a.at + 15 * MIN

        async def attempt(s: Scenario) -> Claim | None:
            return await claim_check(s.factory, Host(s, pool), s.fence, uuid7(), MIN)

        full = await take(a, pool, demand(a))
        assert isinstance(full, Permit)
        for s in people:
            assert await attempt(s) is None
        query = select(Turn.owner_ref, Turn.ticket).order_by(Turn.owner_ref)
        async with a.factory.begin() as db:
            tickets = (await db.execute(query)).all()
        for s in (c, b, c, a, b, c):
            assert await attempt(s) is None
        async with a.factory.begin() as db:
            assert (await db.execute(query)).all() == tickets
            assert len(tickets) == 3
            assert await release(db, full, confirmed=True)
        control = await take(
            a,
            pool,
            replace(
                demand(a), owner=c.fence.owner.account, control=True, children=0, memory=0, tokens=0
            ),
        )
        assert isinstance(control, Permit)
        for i in range(6):
            owner = people[i % 3]
            for other in reversed(people):
                if other is not owner:
                    assert await attempt(other) is None
            grant = await attempt(owner)
            assert grant is not None
            assert grant.permit is not None
            assert grant.permit.owner == owner.fence.owner.account
            # Re-enter before the other two can run. This must not buy priority.
            assert await attempt(owner) is None
            async with owner.factory.begin() as db:
                assert await current(db, control)
                assert await release(db, grant.permit, confirmed=True)
        async with a.factory.begin() as db:
            assert await release(db, control, confirmed=True)


async def test_rotation_overrun_yields_one_turn_without_excluding_a_large_owner(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.watches.capacity import Timing
    from dante.platform.database.mappings.capacity import WatchRotationRow as Turn

    a = scene
    pool = replace(provision(a), timing=Timing(work=timedelta(seconds=2)))
    async with owner_scene(a.db, monkeypatch) as b:
        for s in (a, b):
            for _ in range(2):
                s.origin = replace(s.origin, clause=uuid7())
                await s.submit(await s.envelope())
        a.at = b.at = a.at + 15 * MIN

        async def submit(s: Scenario) -> Claim | None:
            return await claim_check(s.factory, Host(s, pool), s.fence, uuid7(), MIN)

        earlier = await submit(a)
        assert earlier is not None
        assert earlier.permit is not None
        a.at = b.at = a.at + timedelta(seconds=6)
        async with a.factory.begin() as db:
            assert await release(db, earlier.permit, confirmed=True)
        full = await take(a, pool, demand(a))
        assert isinstance(full, Permit)
        for s in (a, b):
            assert await submit(s) is None
        async with a.factory.begin() as db:
            assert await release(db, full, confirmed=True)
        # A queued first, but owes a turn from its previous overrun.
        assert await submit(a) is None
        short = await submit(b)
        assert short is not None
        assert short.permit is not None
        a.at = b.at = a.at + timedelta(seconds=2)
        async with b.factory.begin() as db:
            assert await release(db, short.permit, confirmed=True)
            assert (
                await db.scalar(select(Turn.credit).where(Turn.owner_ref == a.fence.owner.account))
                == 0
            )
        assert await submit(b) is None
        assert await submit(a) is not None


async def test_rotation_contention_between_engines_cannot_consume_the_head_opportunity(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.platform.database.mappings.capacity import WatchRotationRow as Turn

    first = scene
    pool = provision(first)
    async with owner_scene(first.db, monkeypatch) as contender:
        for s in (first, contender):
            await s.submit(await s.envelope())
        first.at = contender.at = first.at + 15 * MIN

        async def run(s: Scenario) -> Claim | None:
            return await claim_check(s.factory, Host(s, pool), s.fence, uuid7(), MIN)

        full = await take(first, pool, demand(first))
        assert isinstance(full, Permit)
        assert await run(first) is None
        async with first.factory.begin() as db:
            prior = await db.scalar(select(Turn.ticket))
            assert prior is not None
            assert await release(db, full, confirmed=True)
        barrier = asyncio.Barrier(2)

        async def race(s: Scenario) -> Claim | None:
            await barrier.wait()
            return await run(s)

        async with asyncio.timeout(8):
            follower, head = await asyncio.gather(race(contender), race(first))
        assert follower is None
        if head is None:
            # SKIP LOCKED is allowed to give up a busy scan. It must leave the
            # original ticket intact, even if the follower won the pool lock.
            async with first.factory.begin() as db:
                assert (
                    await db.scalar(
                        select(Turn.ticket).where(Turn.owner_ref == first.fence.owner.account)
                    )
                    == prior
                )
            head = await run(first)
        assert head is not None
        assert head.permit is not None
        async with contender.factory.begin() as db:
            assert (await db.scalars(select(Slot.owner_ref))).all() == [first.fence.owner.account]
            assert (
                await db.scalar(
                    select(Check.generation).where(
                        Check.account_ref == contender.fence.owner.account
                    )
                )
                == 0
            )
            assert await release(db, head.permit, confirmed=True)
        assert await run(contender) is not None


async def test_calendar_serializes_two_confirmations_without_occupying_a_physical_slot(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tests.integration.database.watch_support import SPEC

    from dante.modules.watches.capacity import Timing
    from dante.modules.watches.commands import apply

    a = scene
    pool = replace(provision(a), timing=Timing(work=timedelta(seconds=30)))
    async with owner_scene(a.db, monkeypatch) as b:
        barrier = asyncio.Barrier(2)

        async def submit(s: Scenario) -> str:
            key = await s.envelope()
            async with s.factory.begin() as db:
                await db.connection()
                await barrier.wait()
                result = await apply(
                    db, s.ctx, 3600, Host(s, pool), s.fence, key, SPEC, protected=s
                )
                return result.current

        async with asyncio.timeout(8):
            results = await asyncio.gather(submit(a), submit(b), return_exceptions=True)
        assert results.count("ACTIVE") == 1
        assert [str(x) for x in results if isinstance(x, WorkError)] == ["capacity"]
        async with a.factory.begin() as db:
            assert len((await db.scalars(select(Check.check_ref))).all()) == 1
            assert await db.scalar(select(Slot.permit)) is None


async def test_calendar_preserves_turns_during_extension_replay_stop_and_maintenance(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tests.integration.database.watch_support import SPEC

    from dante.modules.intelligence.application.future_capacity import Outage
    from dante.modules.watches.capacity import Timing
    from dante.modules.watches.commands import Receipt, apply
    from dante.platform.database.mappings.watches import PrivateWatchRow

    s = scene
    pool = replace(provision(s), timing=Timing(work=timedelta(seconds=30)))
    host = Host(s, pool)
    short = replace(SPEC, deadline=s.at + 25 * MIN)
    key = await s.envelope(short)
    async with s.factory.begin() as db:
        initial = await apply(db, s.ctx, 3600, host, s.fence, key, short, protected=s)
    async with owner_scene(s.db, monkeypatch) as b:
        # The second owner's first check is after the original end.
        b.at = s.at = s.at + 15 * MIN
        peer = Host(b, pool)
        second_key = await b.envelope()

        async def submit_peer() -> Receipt:
            async with b.factory.begin() as db:
                return await apply(db, b.ctx, 3600, peer, b.fence, second_key, SPEC, protected=b)

        due = b.at + 45 * MIN
        peer.execution_boundary = replace(
            pool, maintenance=(Outage(due + timedelta(seconds=29), due + MIN),)
        )
        with pytest.raises(WorkError, match="capacity"):
            await submit_peer()
        peer.execution_boundary = replace(
            pool, maintenance=(Outage(due + timedelta(seconds=30), due + MIN),)
        )
        second = await submit_peer()
        assert await submit_peer() == second
        change = Control(initial.watch, 1, SPEC.deadline)
        extension = await s.envelope(change)

        async def extend() -> Receipt:
            async with s.factory.begin() as db:
                return await apply(db, s.ctx, 3600, host, s.fence, extension, change)

        with pytest.raises(WorkError, match="capacity"):
            await extend()
        async with s.factory.begin() as db:
            assert (
                await db.execute(
                    select(PrivateWatchRow.revision, PrivateWatchRow.deadline).where(
                        PrivateWatchRow.watch_ref == initial.watch
                    )
                )
            ).one() == (1, short.deadline)
        stop = Control(second.watch, 1)
        await b.submit(await b.envelope(stop), stop)
        assert (await extend()).revision == 2
        assert (await extend()).revision == 2
        s.at = b.at = b.at + 15 * MIN
        for wrong in (
            s,
            Host(s, provision(s)),
            Host(s, replace(pool, revision=2)),
            Host(s, replace(pool, maintenance=(Outage(s.at, s.at + MIN),))),
        ):
            assert await claim_check(s.factory, wrong, s.fence, uuid7(), MIN) is None
        assert await claim_check(s.factory, host, s.fence, uuid7(), MIN) is not None


@pytest.mark.parametrize(("offset", "fits"), [(-1, False), (0, True), (1, True)])
async def test_calendar_keeps_the_owner_limit_with_free_global_capacity(
    scene: Scenario, offset: int, fits: bool
) -> None:
    from tests.integration.database.watch_support import SPEC

    from dante.modules.watches.capacity import Timing
    from dante.modules.watches.commands import apply

    s = scene
    width = timedelta(seconds=13)
    pool = replace(provision(s, replace(LIMIT, in_flight=2)), timing=Timing(width))

    async def submit() -> None:
        s.origin = replace(s.origin, clause=uuid7())
        key = await s.envelope()
        async with s.factory.begin() as db:
            await apply(db, s.ctx, 3600, Host(s, pool), s.fence, key, SPEC, protected=s)

    await submit()
    s.at += width + timedelta(microseconds=offset)
    if fits:
        await submit()
    else:
        with pytest.raises(WorkError, match="capacity"):
            await submit()


async def test_calendar_late_check_cannot_displace_a_reserved_turn(scene: Scenario) -> None:
    from tests.integration.database.watch_support import SPEC

    from dante.modules.watches.capacity import Timing
    from dante.modules.watches.commands import apply

    s = scene
    width = timedelta(seconds=13)
    pool = replace(provision(s), timing=Timing(width))
    host = Host(s, pool)
    watches = []
    for _ in range(2):
        s.origin = replace(s.origin, clause=uuid7())
        key = await s.envelope()
        async with s.factory.begin() as db:
            watches.append(
                (await apply(db, s.ctx, 3600, host, s.fence, key, SPEC, protected=s)).watch
            )
        s.at += width
    s.at += 15 * MIN - width - timedelta.resolution
    assert await claim_check(s.factory, host, s.fence, uuid7(), MIN) is None
    async with s.factory.begin() as db:
        assert (await db.scalars(select(Check.generation))).all() == [0, 0]
        assert await db.scalar(select(Slot.permit)) is None
    s.at += timedelta.resolution
    claimed = await claim_check(s.factory, host, s.fence, uuid7(), MIN)
    assert claimed is not None
    assert claimed.watch == watches[1]


async def test_calendar_load_one_snapshot_regardless_of_the_active_population(
    scene: Scenario,
) -> None:
    from typing import Any

    from sqlalchemy import event
    from tests.integration.database.watch_support import SPEC

    from dante.modules.watches.capacity import Timing
    from dante.modules.watches.commands import apply

    s = scene
    size = 48
    limits = replace(LIMIT, connections=size + 2, in_flight=size, per_owner=size)
    pool = replace(provision(s, limits), timing=Timing(timedelta(seconds=16)))
    host = Host(s, pool)
    engine = s.factory.kw["bind"].sync_engine
    reads = 0

    def observe(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
        nonlocal reads
        if statement.startswith("SELECT") and "private_watch.execution_scope =" in statement:
            reads += 1

    event.listen(engine, "before_cursor_execute", observe)
    try:
        for index in range(size + 1):
            s.origin = replace(s.origin, clause=uuid7())
            key = await s.envelope()
            async with s.factory.begin() as db:
                if index == size:
                    with pytest.raises(WorkError, match="capacity"):
                        async with db.begin_nested():
                            await apply(db, s.ctx, 3600, host, s.fence, key, SPEC, protected=s)
                else:
                    await apply(db, s.ctx, 3600, host, s.fence, key, SPEC, protected=s)
            assert reads == index + 1
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    async with s.factory.begin() as db:
        assert len((await db.scalars(select(Check.check_ref))).all()) == size
        assert await db.scalar(select(Slot.permit)) is None
