"""PostgreSQL authority, receipt and recovery boundaries for private work."""

import asyncio
import secrets
from collections.abc import AsyncIterator
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
import pytest_asyncio
from psycopg import sql
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.context.service import DanteContextService
from dante.modules.chat.contracts import ChatOutcomeQuery, ChatSend, WatchPart
from dante.modules.chat.history import outcome
from dante.modules.chat.service import admit
from dante.modules.watches import authority, worker
from dante.modules.watches.authority import Fence, Owner, WorkError
from dante.modules.watches.commands import Control, Mandate, Origin, Receipt, apply, issue
from dante.modules.watches.queue import Ceiling, Signal, consume
from dante.modules.watches.receipts import lookup
from dante.modules.watches.recovery import Continuity, isolate_restored, preflight
from dante.modules.watches.worker import Claim, Observation, Worker, claim, finish, renew
from dante.platform.database.mappings.watches import (
    PrivateWatchRow as Watch,
)
from dante.platform.database.mappings.watches import (
    WatchCheckRow as Check,
)
from dante.platform.database.mappings.watches import (
    WatchPublicationRow as Publication,
)
from dante.platform.database.mappings.watches import (
    WatchRevisionRow as Revision,
)
from dante.platform.database.runtime import create_database_runtime
from dante.platform.http.problem import ProblemError

pytestmark = pytest.mark.postgres


def test_runtime_cannot_open_an_epoch_or_rewrite_a_receipt(migrated_database: Any) -> None:
    db = migrated_database
    with psycopg.connect(
        **db.connection_kwargs("dante_runtime", db.cluster.runtime_password)
    ) as conn:
        assert conn.execute(
            """SELECT
               has_table_privilege('dante.watch_epoch','INSERT'),
               has_column_privilege('dante.watch_epoch','generation','UPDATE'),
               has_column_privilege('dante.watch_epoch','state','UPDATE'),
               has_column_privilege('dante.watch_epoch','guard','UPDATE'),
               has_table_privilege('dante.watch_revision','DELETE'),
               has_any_column_privilege('dante.watch_revision','UPDATE'),
               has_any_column_privilege('dante.watch_publication','UPDATE'),
               has_any_column_privilege('dante.watch_consumption','UPDATE'),
               has_column_privilege('dante.watch_check','units','UPDATE'),
               has_column_privilege('dante.watch_check','generation','UPDATE')"""
        ).fetchone() == (False, False, False, True, False, False, False, False, False, True)
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE dante.watch_epoch SET state='OPEN'")
        conn.rollback()


BASE = datetime(2027, 1, 14, 11, tzinfo=UTC)
MIN = timedelta(minutes=1)
SPEC = Mandate(
    BASE + 180 * MIN, BASE + 360 * MIN, 2700, "Europe/Rome", BASE + 120 * MIN, 900, 8, 8, 12
)


@dataclass
class Scenario:
    db: Any
    factory: async_sessionmaker[AsyncSession]
    ctx: DanteContext
    fence: Fence
    origin: Origin
    chat: UUID
    at: datetime = BASE
    trusted: bool = True
    protected: bool = True

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        if self.trusted and (owner, epoch) == (self.fence.owner, self.fence.epoch):
            return self.fence
        return None

    async def no_window(self, db: AsyncSession, fence: Fence, mandate: Mandate) -> bool:
        return self.protected

    async def verify(self, db: AsyncSession, lease: Claim, observation: Observation) -> bool:
        return self.protected

    async def clock(self, db: AsyncSession) -> datetime:
        return self.at

    def admin(self) -> psycopg.Connection[Any]:
        return psycopg.connect(
            **self.db.connection_kwargs(self.db.cluster.admin_user, self.db.cluster.admin_password)
        )

    async def envelope(self, action: Mandate | Control = SPEC) -> UUID:
        async with self.factory.begin() as db:
            return await issue(
                db, self.ctx, 3600, self, self.fence, self.origin, action, self.at + 5 * MIN
            )

    async def submit(self, key: UUID, action: Mandate | Control = SPEC) -> Receipt:
        async with self.factory.begin() as db:
            return await apply(db, self.ctx, 3600, self, self.fence, key, action, protected=self)

    async def acquire(self) -> Claim | None:
        return await claim(self.factory, self, self.fence, uuid7(), MIN)

    def window(self) -> Observation:
        return Observation("WINDOW", self.at, SPEC.starts, SPEC.starts + 45 * MIN)


@pytest_asyncio.fixture
async def scene(migrated_database: Any, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Scenario]:
    """Only clock and the future Temporal and independent authority ports are synthetic."""
    database = migrated_database
    runtime = create_database_runtime(database.runtime_settings())
    try:
        now = datetime.now(UTC)
        actor = Principal(uuid7(), uuid7(), now, now)
        credentials = database.connection_kwargs(
            database.cluster.admin_user, database.cluster.admin_password
        )
        with psycopg.connect(**credentials) as conn:
            conn.execute(
                "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',%s)",
                (actor.account_ref, now),
            )
            conn.execute(
                """INSERT INTO dante.auth_session(auth_session_ref,account_ref,secret_verifier,created_at,authenticated_at,recent_auth_at,last_user_activity_at,expires_at)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    actor.auth_session_ref,
                    actor.account_ref,
                    secrets.token_bytes(32),
                    now,
                    now,
                    now,
                    now,
                    now + timedelta(days=1),
                ),
            )
        factory = runtime.session_factory
        ctx = await DanteContextService(factory).resolve(
            principal=actor, device_zone_id="Europe/Rome"
        )
        owner = Owner(actor.account_ref, ctx.self_person_ref)
        fence = Fence(owner, uuid7(), 1, 1, BASE + 300 * MIN)
        with psycopg.connect(**credentials) as conn:
            conn.execute(
                """INSERT INTO dante.watch_epoch VALUES (%s,%s,1,%s,1,'OPEN',%s,%s,1,1)""",
                (*owner.key, fence.history, BASE - MIN, BASE + 240 * MIN),
            )
        q = ChatSend(id=uuid4(), request=uuid4(), question="Agenda 2027-03-07")
        async with factory.begin() as db:
            receipt, job = await admit(db, actor, q, 3600, identity=ctx)
            assert job is None
            assert receipt.turn
        sc = Scenario(database, factory, ctx, fence, Origin(receipt.turn, q.request, uuid7()), q.id)
        monkeypatch.setattr(authority, "now", sc.clock)
        yield sc
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_commit_boundary_and_replay_preserve_one_reservation_and_turn_projection(
    scene: Scenario,
) -> None:
    s = scene
    key = await s.envelope()
    assert await s.envelope() == key
    with pytest.raises(WorkError, match="intent_conflict"):
        await s.envelope(replace(SPEC, seconds=1800))
    s.protected = False
    with pytest.raises(WorkError, match="condition_unverified"):
        await s.submit(key)
    s.protected = True

    async def crash() -> None:
        async with s.factory.begin() as db:
            await apply(db, s.ctx, 3600, s, s.fence, key, SPEC, protected=s)
            raise RuntimeError("before commit")

    with pytest.raises(RuntimeError, match="before commit"):
        await crash()
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Check)) == 0
        with pytest.raises(WorkError, match="outcome_unknown"):
            await lookup(db, s, s.fence.owner, key)
    a, b = await asyncio.gather(s.submit(key), s.submit(key))
    assert a == b
    s.at += 6 * MIN
    assert await s.submit(key) == a
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Revision)) == 1
        assert await db.scalar(select(func.count()).select_from(Check)) == 1
        q = ChatOutcomeQuery(id=s.chat, request=s.origin.request)
        result = await outcome(db, s.ctx.principal.account_ref, q, authority=s)
        (part,) = result.parts
        assert isinstance(part, WatchPart)
        assert part.current
        assert part.current.ref == a.watch
        assert part.admission == "ACCEPTED"
        assert result.sync == ["watches"]
        with pytest.raises(ProblemError, match="missing"):
            await outcome(db, uuid7(), q, authority=s)
        with pytest.raises(ProblemError, match="unavailable"):
            await outcome(db, s.ctx.principal.account_ref, q)


@pytest.mark.asyncio
async def test_two_workers_expiry_and_publication_are_fenced(scene: Scenario) -> None:
    s = scene
    key = await s.envelope()
    a = await s.submit(key)
    assert await s.acquire() is None
    s.at += 15 * MIN
    pair = await asyncio.gather(s.acquire(), s.acquire())
    (old,) = [item for item in pair if item]
    with pytest.raises(WorkError, match="invalid_renewal"):
        await renew(s.factory, s, old, MIN)
    renewed = await renew(s.factory, s, old, 2 * MIN)
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, s, old, s.window(), s)
    s.at += 2 * MIN
    with pytest.raises(WorkError, match="expired_claim"):
        await renew(s.factory, s, renewed, MIN)
    new = await s.acquire()
    assert new
    assert old.check == new.check
    assert new.generation == old.generation + 1
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, s, old, s.window(), s)
    s.protected = False
    with pytest.raises(WorkError, match="unverified_basis"):
        await finish(s.factory, s, new, s.window(), s)
    s.protected = True
    assert await finish(s.factory, s, new, s.window(), s) == "PUBLISHED"
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, s, new, s.window(), s)
    assert await s.acquire() is None
    assert await s.submit(key) == replace(a, current="PUBLISHED")
    stop = Control(a.watch, 1)
    result_after_stop = await s.submit(await s.envelope(stop), stop)
    assert (result_after_stop.original, result_after_stop.current) == (
        "ALREADY_TERMINAL",
        "PUBLISHED",
    )
    async with s.factory.begin() as db:
        result = await lookup(db, s, s.fence.owner, key)
        assert result.card
        assert await db.scalar(select(func.count()).select_from(Publication)) == 1
        w = await db.get(Watch, (*s.fence.owner.key, a.watch))
        assert w
        assert (w.exams, w.nodes, w.units) == (1, 1, 1)


@pytest.mark.asyncio
@pytest.mark.parametrize(("nodes", "units"), [(3, 8), (8, 3)])
async def test_causal_consumption_links_one_winner_and_serializes_last_quota(
    scene: Scenario, nodes: int, units: int
) -> None:
    s = scene
    a = await s.submit(await s.envelope())

    async def deliver(event: Signal) -> tuple[str, UUID | None]:
        async with s.factory.begin() as db:
            d = await consume(db, s, s.fence, event, live=Ceiling(nodes, units))
            return d.result, d.check

    event = Signal(a.watch, uuid7(), 1, 2, 1)
    first, second = await asyncio.gather(deliver(event), deliver(replace(event, cause=uuid7())))
    assert first[1] == second[1]
    assert first[1]
    assert {first[0], second[0]} == {"RESERVED", "LINKED"}
    assert await deliver(event) == first
    with pytest.raises(WorkError, match="cause_conflict"):
        await deliver(replace(event, slot=3))
    last = await asyncio.gather(*(deliver(replace(event, slot=n, cause=uuid7())) for n in (3, 4)))
    assert {x[0] for x in last} == {"RESERVED", "LIMIT"}
    async with s.factory.begin() as db:
        w = await db.get(Watch, (*s.fence.owner.key, a.watch))
        assert w
        assert (w.nodes, w.units, w.exams) == (3, 3, 5)
        assert await db.scalar(select(func.count()).select_from(Check)) == 3


@pytest.mark.asyncio
async def test_offline_expiry_retired_epoch_and_incompatible_workers_are_fenced(
    scene: Scenario,
) -> None:
    s = scene
    key = await s.envelope()
    s.at += 5 * MIN
    assert await s.envelope() == key
    with pytest.raises(WorkError, match="expired_envelope"):
        await s.submit(key)
    s.origin = replace(s.origin, clause=uuid7())
    next_key = await s.envelope()
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET state='DRAINING'")
    with pytest.raises(WorkError, match="retired_epoch"):
        await s.submit(next_key)
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET state='ISOLATED'")
        conn.execute(
            """INSERT INTO dante.watch_epoch VALUES (%s,%s,2,%s,2,'OPEN',%s,%s,1,1)""",
            (*s.fence.owner.key, s.fence.history, BASE, BASE + 240 * MIN),
        )
    with pytest.raises(WorkError, match="isolated"):
        await s.acquire()
    s.fence = replace(s.fence, epoch=2, generation=2)
    assert await s.envelope() == next_key
    with pytest.raises(WorkError, match="missing"):
        await s.submit(next_key)
    for wrong in (
        replace(s.fence, version=2),
        replace(s.fence, generation=1),
        replace(s.fence, history=uuid7()),
    ):
        with pytest.raises(WorkError, match="stale_generation"):
            await claim(s.factory, s, wrong, uuid7(), MIN)
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Watch)) == 0


@pytest.mark.asyncio
async def test_revise_stop_and_chat_retirement_keep_the_historical_mandate(scene: Scenario) -> None:
    s = scene
    key = await s.envelope()
    receipt = await s.submit(key)
    s.at += 15 * MIN
    first = await s.acquire()
    assert first
    shorten = Control(receipt.watch, 1, BASE + 100 * MIN)
    edited = await s.submit(await s.envelope(shorten), shorten)
    assert edited.revision == 2
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, s, first, s.window(), s)
    s.at += 15 * MIN
    second = await s.acquire()
    assert second
    assert second.revision == 2
    stop = Control(receipt.watch, 2)
    stopped = await s.submit(await s.envelope(stop), stop)
    assert stopped.current == "STOPPED"
    async with s.factory.begin() as db:
        invalidated = await db.get(Check, (*s.fence.owner.key, receipt.watch, second.check))
        assert invalidated
        assert invalidated.generation == second.generation + 1
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, s, second, s.window(), s)
    with s.admin() as conn:
        conn.execute("UPDATE dante.chat_conversation SET deleted=true,title=''")
    assert await s.submit(key) == replace(receipt, current="STOPPED")
    async with s.factory.begin() as db:
        assert (await lookup(db, s, s.fence.owner, key)).state == "STOPPED"
        with pytest.raises(ProblemError, match="missing"):
            await outcome(
                db,
                s.ctx.principal.account_ref,
                ChatOutcomeQuery(id=s.chat, request=s.origin.request),
                authority=s,
            )
        assert await db.scalar(select(func.count()).select_from(Publication)) == 0


@pytest.mark.asyncio
async def test_missing_grid_positions_do_not_become_successful_observations(
    scene: Scenario,
) -> None:
    s = scene
    key = await s.envelope()
    await s.submit(key)
    s.at += 45 * MIN
    c = await s.acquire()
    assert c
    assert await finish(s.factory, s, c, Observation("NO_WINDOW", s.at), s) == "ACTIVE"
    async with s.factory.begin() as db:
        checks = (await db.scalars(select(Check).order_by(Check.slot))).all()
        assert [(r.slot, r.state, r.missed_through) for r in checks] == [
            (1, "GAP", 2),
            (3, "NO_WINDOW", None),
            (4, "DUE", None),
        ]
        assert await preflight(db, s, s.fence) == 1
    s.at = SPEC.deadline
    assert await s.acquire() is None
    async with s.factory.begin() as db:
        assert (await lookup(db, s, s.fence.owner, key)).state == "EXPIRED"


@pytest.mark.asyncio
async def test_terminal_without_proof_cannot_be_published_replayed_or_repaired(
    scene: Scenario,
) -> None:
    s = scene
    key = await s.envelope()
    await s.submit(key)
    s.at += 15 * MIN
    current = await s.acquire()
    assert current
    assert await finish(s.factory, s, current, s.window(), s) == "PUBLISHED"
    # Inject loss in the disposable copy. The runtime cannot remove this row.
    with s.admin() as conn:
        conn.execute("DELETE FROM dante.watch_publication")
    with pytest.raises(WorkError, match="unproven_terminal"):
        await s.submit(key)

    async def restart() -> None:
        async with s.factory.begin() as db:
            await preflight(db, s, s.fence)

    with pytest.raises(WorkError, match="unproven_terminal"):
        await restart()
    assert await s.acquire() is None
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Publication)) == 0


@pytest.mark.asyncio
async def test_generation_handoff_blocks_stale_completion_and_reuses_the_same_debt(
    scene: Scenario,
) -> None:
    s = scene
    key = await s.envelope()
    await s.submit(key)
    s.at += 15 * MIN
    old = await s.acquire()
    assert old
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET generation=2 WHERE generation=1")
    with pytest.raises(WorkError, match="stale_generation"):
        await finish(s.factory, s, old, s.window(), s)
    s.fence = replace(s.fence, generation=2)
    assert await s.acquire() is None
    s.at += MIN
    fresh = await s.acquire()
    assert fresh
    assert fresh.check == old.check
    assert await finish(s.factory, s, fresh, s.window(), s) == "PUBLISHED"
    async with s.factory.begin() as db:
        assert await preflight(db, s, s.fence) == 1
        assert await db.scalar(select(Watch.units)) == 1


@pytest.mark.asyncio
async def test_copy_before_revocation_and_publication_cannot_restore_an_old_worker(
    scene: Scenario,
) -> None:
    """A PostgreSQL database copy from before both events, never the owner's databases."""
    s = scene
    key = await s.envelope()
    await s.submit(key)
    s.origin = replace(s.origin, clause=uuid7())
    other = await s.submit(await s.envelope())
    source = s.db
    assert source.name.startswith("dante_test_")
    replica = replace(source, name="dante_test_" + uuid4().hex)
    admin = source.connection_kwargs(source.cluster.admin_user, source.cluster.admin_password)
    admin["dbname"] = "postgres"
    # TEMPLATE takes a physical database copy. Drain the pool before cloning.
    async with s.factory() as session:
        engine = session.bind
        assert isinstance(engine, AsyncEngine)
    await engine.dispose()
    with psycopg.connect(**admin, autocommit=True) as conn:
        conn.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                sql.Identifier(replica.name), sql.Identifier(source.name)
            )
        )
    restored = create_database_runtime(replica.runtime_settings())
    operator = create_async_engine(
        replica.sqlalchemy_url(source.cluster.admin_user, source.cluster.admin_password)
    )
    try:
        stop = Control(other.watch, 1)
        await s.submit(await s.envelope(stop), stop)
        s.at += 15 * MIN
        original = await s.acquire()
        assert original
        assert await finish(s.factory, s, original, s.window(), s) == "PUBLISHED"
        async with restored.session_factory.begin() as db:
            assert (
                await db.scalar(
                    select(func.count()).select_from(Watch).where(Watch.state == "ACTIVE")
                )
                == 2
            )
            assert await db.scalar(select(func.count()).select_from(Publication)) == 0
        trusted = Continuity(s.fence, True, True, True, True, False)
        for missing in (
            replace(trusted, restored=True),
            replace(trusted, revocations_complete=False),
            replace(trusted, outputs_complete=False),
            replace(trusted, primary_exclusive=False),
            replace(trusted, commits_complete=False),
        ):
            with pytest.raises(WorkError, match="unproven_history"):
                await claim(restored.session_factory, missing, s.fence, uuid7(), MIN)
        # Quarantine must survive restart, even if an old process presents
        # a previously valid grant against the restored rows.
        async with async_sessionmaker(operator).begin() as db:
            await db.execute(text("SET LOCAL ROLE dante_owner"))
            assert await isolate_restored(db, s.fence.history) == 1
            assert await isolate_restored(db, s.fence.history) == 0
        await restored.engine.dispose()
        with pytest.raises(WorkError, match="isolated"):
            await claim(restored.session_factory, trusted, s.fence, uuid7(), MIN)
        async with restored.session_factory.begin() as db:
            with pytest.raises(WorkError, match="isolated"):
                await lookup(db, trusted, s.fence.owner, key)
            assert await db.scalar(select(func.sum(Check.generation))) == 0
            assert await db.scalar(select(func.count()).select_from(Publication)) == 0
    finally:
        await restored.dispose()
        await operator.dispose()
        with psycopg.connect(**admin, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(replica.name)))


@pytest.mark.asyncio
async def test_worker_starts_only_after_reconciling_the_obligation_and_rechecks_after_wait(
    scene: Scenario,
) -> None:
    s = scene
    insufficient = replace(SPEC, units=6)
    with pytest.raises(WorkError, match="capacity"):
        await s.submit(await s.envelope(insufficient), insufficient)
    s.origin = replace(s.origin, clause=uuid7())
    await s.submit(await s.envelope())
    s.at += 15 * MIN

    class Delayed:
        async def observe(self, lease: Claim) -> Observation:
            # T2 is committed and another connection sees exactly one lease.
            async with s.factory.begin() as db:
                assert await db.scalar(select(Check.worker_ref)) == lease.worker
            return s.window()

        async def verify(self, db: AsyncSession, lease: Claim, observation: Observation) -> bool:
            s.at = lease.until
            return True

    worker = await Worker.start(s.factory, s, s.fence)
    with pytest.raises(WorkError, match="expired_claim"):
        await worker.run_once(MIN, Delayed())
    with s.admin() as conn:
        conn.execute("UPDATE dante.private_watch SET units=units+1")
    with pytest.raises(WorkError, match="unbalanced_reservations"):
        await Worker.start(s.factory, s, s.fence)
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Publication)) == 0


@pytest.mark.asyncio
async def test_worker_and_day_change_do_not_duplicate_a_late_charge_or_a_correction(
    scene: Scenario,
) -> None:
    from dante.modules.chat.balance import compare
    from dante.modules.chat.billing import reconcile
    from dante.modules.intelligence.application.exposure import Balance, Kind, Proof
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
    from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
    from dante.platform.database.mappings.chat import ChatTurnRow as Turn

    s = scene
    account = s.ctx.principal.account_ref
    attempt, invocation = uuid7(), uuid7()
    with s.admin() as conn:
        conn.execute(
            """UPDATE dante.chat_turn SET status='unknown',answer=NULL,charge=10,reserved=10 WHERE turn_ref=%s""",
            (s.origin.turn,),
        )
        conn.execute(
            """INSERT INTO dante.chat_attempt
             (attempt_ref,turn_ref,invocation_ref,ordinal,policy,strategy,route,model,tariff,reserved,created_at,outcome,charge,finished_at)
             VALUES (%s,%s,%s,1,'synthetic','test',repeat('a',64),'fixture','units',10,now()-interval '2 days','unknown',10,now()-interval '1 day')""",
            (attempt, s.origin.turn, invocation),
        )

    async def deliver(proof: Proof) -> int:
        async with s.factory.begin() as db:
            return await reconcile(db, account, invocation, proof)

    partial = Proof("owner", str(account), "one", attempt, Kind.PARTIAL, 3)
    assert await deliver(partial) == 10
    async with s.factory.begin() as db:
        (line,) = [row async for row in compare(db)]
        assert line.balance == Balance(confirmed=3, exposed=7)
    final = replace(partial, kind=Kind.FINAL, ref="two", nano=6)
    first, duplicate = await asyncio.gather(deliver(final), deliver(final))
    assert first == duplicate == 6
    with pytest.raises(ValueError, match="receipt_conflict"):
        await deliver(replace(final, nano=0))
    correction = replace(final, kind=Kind.SUBSTITUTE, ref="three", previous="two", nano=11)
    with pytest.raises(ValueError, match="missing_predecessor"):
        await deliver(replace(correction, previous="one"))
    assert await deliver(correction) == 11
    assert await deliver(final) == 11
    assert await deliver(correction) == 11
    async with s.factory.begin() as db:
        (line,) = [row async for row in compare(db)]
        assert line.balance == Balance(confirmed=11)
        assert line.difference == 0
        assert line.unresolved
        items = (await db.scalars(select(Movement).order_by(Movement.ordinal))).all()
        assert [(r.previous, r.confirmed, r.held) for r in items] == [
            (None, 3, 10),
            (1, 6, 6),
            (2, 11, 11),
        ]
        row = await db.get(Turn, s.origin.turn)
        assert row
        assert (row.status, row.answer, row.charge) == ("unknown", None, 11)
        assert await db.scalar(select(Attempt.outcome)) == "conflict"
    increment = replace(correction, kind=Kind.INCREMENT, ref="four", previous="three", nano=2)
    assert await deliver(increment) == 13
    assert await deliver(increment) == 13
    with pytest.raises(ValueError, match="amount_overflow"):
        await deliver(replace(increment, ref="overflow", previous="four", nano=2**63 - 1))


@pytest.mark.asyncio
async def test_publication_constraint_failure_rolls_back_observation_and_terminal(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = scene
    key = await s.envelope()
    await s.submit(key)
    s.at += 15 * MIN
    lease = await s.acquire()
    assert lease
    # Deliberately break just the card identity, after the protected decision.
    with monkeypatch.context() as fault:
        fault.setattr(worker, "uuid7", uuid4)
        with pytest.raises(IntegrityError, match="ck_watch_publication_uuidv7"):
            await finish(s.factory, s, lease, s.window(), s)
    async with s.factory.begin() as db:
        state = await lookup(db, s, s.fence.owner, key)
        assert state.state == "ACTIVE"
        assert state.card is None
        assert await db.scalar(select(Check.state)) == "HELD"
        assert await db.scalar(select(Check.observed_at)) is None
    assert await finish(s.factory, s, lease, s.window(), s) == "PUBLISHED"
