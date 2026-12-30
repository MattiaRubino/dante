"""Private project accounting across recovery and independently delivered corrections."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import override
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
from psycopg import sql
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from tests.integration.database.watch_support import Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene

from dante.modules.chat import charge_recovery as recovery
from dante.modules.chat import ledger
from dante.modules.chat.balance import compare
from dante.modules.chat.billing import reconcile
from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.service import admit, complete, execute
from dante.modules.intelligence import home_gateway
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.application.exposure import Balance, Kind, Proof
from dante.modules.intelligence.contracts.model_access import ProviderInvocationRequest
from dante.platform.database.mappings.billing import ChatBudgetControlRow as Control
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.runtime import create_database_runtime
from dante.platform.http.problem import ProblemError

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


def _attempt(s: Scenario, ordinal: int = 1, maximum: int = 10) -> tuple[UUID, Proof]:
    attempt, invocation = uuid7(), uuid7()
    with s.admin() as conn:
        conn.execute(
            """UPDATE dante.chat_turn SET status='unknown',answer=NULL,
            charge=charge+%s,reserved=reserved+%s WHERE turn_ref=%s""",
            (maximum, maximum, s.origin.turn),
        )
        conn.execute(
            """INSERT INTO dante.chat_attempt
            (attempt_ref,turn_ref,invocation_ref,ordinal,policy,strategy,route,model,tariff,reserved,created_at,outcome,charge,finished_at)
            VALUES (%s,%s,%s,%s,'synthetic','test',repeat('a',64),'fixture','units',%s,now(),'unknown',%s,now())""",
            (attempt, s.origin.turn, invocation, ordinal, maximum, maximum),
        )
    return invocation, Proof(
        "owner", str(s.fence.owner.account), str(uuid7()), attempt, Kind.FINAL, 3
    )


async def test_two_attempts_reconcile_current_peer_after_an_independent_correction(
    scene: Scenario,
) -> None:
    s = scene
    account = s.fence.owner.account
    first, a = _attempt(s)
    second, b = _attempt(s, 2, 20)
    async with s.factory.begin() as db:
        await reconcile(db, account, first, a)
    async with s.factory.begin() as delayed:
        cached = await delayed.get(Attempt, a.attempt)
        assert cached
        assert cached.charge == 3
        corrected = replace(a, kind=Kind.SUBSTITUTE, ref="successor", previous=a.ref, nano=7)
        async with s.factory.begin() as db:
            assert await reconcile(db, account, first, corrected) == 7
        assert await reconcile(delayed, account, second, b) == 3
    async with s.factory.begin() as db:
        (line,) = [row async for row in compare(db)]
        assert line.attempts == (a.attempt, b.attempt)
        assert line.balance == Balance(confirmed=10)
        assert line.difference == 0
        assert await reconcile(db, account, first, a) == 7
        assert await db.scalar(select(Turn.charge)) == 10


async def test_quarantined_copy_cannot_forget_a_later_accounts_attempt(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = scene
    source = s.db
    assert source.name.startswith("dante_test_")
    replica = replace(source, name="dante_test_" + uuid4().hex)
    admin = source.connection_kwargs(source.cluster.admin_user, source.cluster.admin_password)
    admin["dbname"] = "postgres"
    invocation, first = _attempt(s)
    async with s.factory.begin() as db:
        await reconcile(db, s.fence.owner.account, invocation, replace(first, kind=Kind.PARTIAL))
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
    factory = async_sessionmaker(operator)
    try:
        job = uuid7()
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, job, expected=0)
        async with factory.begin() as db:
            assert await recovery.isolate(db, job, expected=0) == ticket
            with pytest.raises(recovery.RecoveryError, match="stale_generation"):
                await recovery.isolate(db, uuid7(), expected=0)
        await operator.dispose()
        async with restored.session_factory.begin() as db:
            await ledger.lock_budget(db)
            assert not await ledger.affordable(db, 0)
            assert not await ledger.affordable(db, 1)
            backup = await recovery.inventory(db)
            assert backup.debits[0].amount == Balance(confirmed=3, exposed=7)

        async with s.factory.begin() as db:
            await reconcile(
                db, s.fence.owner.account, invocation, replace(first, ref="full", nano=6)
            )
        async with owner_scene(source, monkeypatch) as other:
            profile = home_gateway.catalogue()[0]
            second, debit = _attempt(other, maximum=profile.maximum)
            with other.admin() as conn:
                conn.execute(
                    """UPDATE dante.chat_attempt SET policy=%s,route=%s,model=%s,
                    tariff=%s,outcome='dispatching',finished_at=NULL WHERE attempt_ref=%s""",
                    (
                        profile.policy,
                        profile.digest,
                        profile.model,
                        profile.tariff.version,
                        debit.attempt,
                    ),
                )
                conn.execute(
                    """UPDATE dante.chat_turn SET created_at=now()-interval '10 minutes'
                    WHERE turn_ref=%s""",
                    (other.origin.turn,),
                )
            async with other.factory.begin() as db:
                before = await recovery.inventory(db)
                assert before.busy
                await ledger.recover(db)
            async with other.factory.begin() as db:
                final = await recovery.inventory(db)
                assert not final.busy
                assert (
                    await db.scalar(
                        select(Attempt.outcome).where(Attempt.attempt_ref == debit.attempt)
                    )
                    == "unknown"
                )
            deadline = datetime.now(UTC) + timedelta(days=1)
            proof = recovery.Attestation(ticket, final.digest, deadline, True, True, True)
            async with factory.begin() as db:
                for invalid in (
                    None,
                    replace(proof, exhaustive=False),
                    replace(proof, prior_workers_fenced=False),
                    replace(proof, valid_until=deadline - timedelta(days=2)),
                    replace(proof, quarantine=recovery.Quarantine(uuid7(), ticket.generation)),
                    replace(proof, digest=backup.digest),
                ):
                    with pytest.raises(recovery.RecoveryError, match="unproven_history"):
                        await recovery.reconcile_copy(db, final, invalid, release=True)
                for cut in (before, final):
                    evidence = replace(proof, digest=cut.digest)
                    report = await recovery.reconcile_copy(db, cut, evidence)
                    assert report.balance == Balance(confirmed=6, exposed=profile.maximum)
                    assert report.pending == report.missing == (debit.attempt,)
                    assert not report.disputed
                    assert not report.aligned
                    with pytest.raises(recovery.RecoveryError, match="not_reconciled"):
                        await recovery.reconcile_copy(db, cut, evidence, release=True)
                for damaged in (
                    replace(final, debits=()),
                    replace(final, debits=final.debits * 2),
                    replace(
                        final,
                        debits=tuple(
                            r._replace(chain=("different",)) if r.attempt == first.attempt else r
                            for r in final.debits
                        ),
                    ),
                ):
                    with pytest.raises(recovery.RecoveryError, match="divergent_history"):
                        await recovery.reconcile_copy(
                            db, damaged, replace(proof, digest=damaged.digest)
                        )
            # A late invoice supersedes only its own reservation. It cannot
            # create the missing conversation on the other database.
            async with other.factory.begin() as db:
                await reconcile(db, other.fence.owner.account, second, debit)
            async with other.factory.begin() as db:
                paid = await recovery.inventory(db)
            async with factory.begin() as db:
                paid_report = await recovery.reconcile_copy(
                    db, paid, replace(proof, digest=paid.digest)
                )
                assert paid_report.balance == Balance(confirmed=9)
                assert paid_report.missing == (debit.attempt,)
                assert not paid_report.pending
                assert await db.get(Turn, other.origin.turn) is None
                assert not await ledger.affordable(db, 0)
    finally:
        await restored.dispose()
        await operator.dispose()
        with psycopg.connect(**admin, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(replica.name)))


async def test_only_exact_fresh_operator_release_can_end_quarantine(scene: Scenario) -> None:
    s = scene
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    first, a = _attempt(s)
    second, b = _attempt(s, 2, 20)
    try:
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, uuid7(), expected=0)
        async with s.factory.begin() as db:
            assert not await ledger.affordable(db, 0)
            await reconcile(db, s.fence.owner.account, first, a)
            await reconcile(db, s.fence.owner.account, second, b)
        async with s.factory.begin() as db:
            cut = await recovery.inventory(db)
        deadline = datetime.now(UTC) + timedelta(days=1)
        proof = recovery.Attestation(ticket, cut.digest, deadline, True, True)
        async with factory.begin() as db:
            report = await recovery.reconcile_copy(db, cut, proof)
            assert report.aligned
            assert report.balance == Balance(confirmed=6)
            with pytest.raises(recovery.RecoveryError, match="not_reconciled"):
                await recovery.reconcile_copy(db, cut, proof, release=True)
            with pytest.raises(recovery.RecoveryError, match="unproven_history"):
                await recovery.reconcile_copy(
                    db,
                    cut,
                    replace(proof, release_approved=True, valid_until=deadline - timedelta(days=2)),
                    release=True,
                )
        async with s.factory.begin() as db:
            assert not await ledger.affordable(db, 0)
            change = replace(b, ref="correct", previous=b.ref, kind=Kind.INCREMENT, nano=2)
            assert await reconcile(db, s.fence.owner.account, second, change) == 5
        async with factory.begin() as db:
            with pytest.raises(recovery.RecoveryError, match="divergent_history"):
                await recovery.reconcile_copy(
                    db, cut, replace(proof, release_approved=True), release=True
                )
            corrected = await recovery.inventory(db)
            grant = replace(proof, digest=corrected.digest, release_approved=True)
            after = await recovery.reconcile_copy(db, corrected, grant, release=True)
            assert after.balance == Balance(confirmed=8)
        async with s.factory.begin() as db:
            assert await ledger.affordable(db, home_gateway.allowance() - 8)
            assert not await ledger.affordable(db, home_gateway.allowance() - 7)
            assert await db.scalar(select(Control.verified)) == corrected.digest
        async with factory.begin() as db:
            await recovery.isolate(db, uuid7(), expected=1)
            with pytest.raises(recovery.RecoveryError, match="unproven_history"):
                await recovery.reconcile_copy(db, corrected, grant, release=True)
    finally:
        await operator.dispose()


@pytest.mark.parametrize("crash", [True, False])
async def test_committed_attempt_survives_loss_before_network_and_no_worker_replays(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, crash: bool
) -> None:
    s = scene
    transmissions = []

    async def forbidden(_request: object) -> None:
        transmissions.append(True)
        raise AssertionError("no transmission is permitted")

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setattr(home, "exchange", forbidden)
    request = ChatSend(id=uuid4(), request=uuid4(), question="Compare alternatives")
    async with s.factory.begin() as db:
        _, job = await admit(db, s.ctx.principal, request, 3600)
        assert job

    class Interrupted(ledger.Ledger):
        @override
        async def claim(self, request: ProviderInvocationRequest) -> bool:
            if await super().claim(request):
                raise asyncio.CancelledError
            return False

    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    try:
        if crash:
            with pytest.raises(asyncio.CancelledError):
                await execute(Interrupted(s.factory, job))
            async with s.factory.begin() as db:
                pending = await recovery.inventory(db)
                (entry,) = pending.debits
                assert entry.turn == job.turn
                assert entry.state == "dispatching"
                assert entry.maximum > 0
                assert entry.amount == Balance(exposed=entry.maximum)
                assert not entry.disputed
        async with factory.begin() as db:
            await recovery.isolate(db, uuid7(), expected=0)
        with pytest.raises(ProblemError, match="budget"):
            async with s.factory.begin() as db:
                await admit(
                    db,
                    s.ctx.principal,
                    ChatSend(id=uuid4(), request=uuid4(), question="Compare alternatives"),
                    3600,
                )
        if crash:
            with s.admin() as conn:
                conn.execute(
                    "UPDATE dante.chat_turn SET created_at=now()-interval '10 minutes' WHERE turn_ref=%s",
                    (job.turn,),
                )
            async with s.factory.begin() as db:
                await ledger.recover(db)
            async with s.factory.begin() as db:
                await ledger.recover(db)
        await complete(s.factory, job)
        async with s.factory.begin() as db:
            result = await recovery.inventory(db)
            if crash:
                (record,) = result.debits
                assert record.state == "unknown"
                assert record.amount == entry.amount
                assert record.attempt == entry.attempt
            else:
                assert not result.debits
            assert not result.busy
            assert not transmissions
    finally:
        await operator.dispose()


@pytest.mark.parametrize("interrupt", [False, True])
async def test_three_replicas_share_one_sweep_and_retry_only_after_rollback(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, interrupt: bool
) -> None:
    from sqlalchemy.ext.asyncio import AsyncSession

    s = scene
    _attempt(s)
    with s.admin() as conn:
        conn.execute(
            "UPDATE dante.chat_turn SET created_at=now()-interval '10 minutes' WHERE turn_ref=%s",
            (s.origin.turn,),
        )
        conn.execute("UPDATE dante.chat_attempt SET outcome='dispatching',finished_at=NULL")
    replicas = [create_database_runtime(s.db.runtime_settings()) for _ in range(3)]
    measures = [ledger.SweepCounts() for _ in replicas]
    scanning, release = asyncio.Event(), asyncio.Event()
    real = ledger.recover
    sizes = []

    async def hold(db: AsyncSession, owner: UUID | None = None) -> int:
        size = await real(db, owner)
        sizes.append(size)
        scanning.set()
        await release.wait()
        return size

    monkeypatch.setattr(ledger, "recover", hold)
    task = asyncio.create_task(ledger.recovery_sweep(replicas[0].session_factory, measures[0]))
    try:
        async with asyncio.timeout(8):
            await scanning.wait()
            await asyncio.gather(
                *(
                    ledger.recovery_sweep(rep.session_factory, counter)
                    for rep, counter in zip(replicas[1:], measures[1:], strict=True)
                )
            )
        assert sizes == [1]
        assert sum(c.probes for c in measures) == 3
        assert sum(c.contended for c in measures) == 2
        if interrupt:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            async with s.factory.begin() as db:
                assert await db.scalar(select(Attempt.outcome)) == "dispatching"
            release.set()
            await ledger.recovery_sweep(replicas[2].session_factory, measures[2])
        else:
            release.set()
            await task
        assert all(c.elapsed_ns > 0 for c in measures)
        assert sum(c.scans for c in measures) == 1
        assert sum(c.rows for c in measures) == 1
        async with s.factory.begin() as db:
            assert await db.scalar(select(Attempt.outcome)) == "unknown"
            assert await db.scalar(select(Turn.charge)) == 10
            assert await real(db) == 0
    finally:
        release.set()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        for rep in replicas:
            await rep.dispose()


async def test_invoice_alone_cannot_establish_a_move_or_a_notice(scene: Scenario) -> None:
    from dante.modules.chat import move_receipt
    from dante.modules.chat.contracts import ChatOutcomeQuery
    from dante.modules.chat.history import outcome, recovered_outcome
    from dante.modules.temporal.personal_plan import ProtectedPlanError
    from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow

    s = scene
    account, person = s.fence.owner.key
    missing = Proof("owner", str(account), str(uuid7()), uuid7(), Kind.FINAL, 9)
    with pytest.raises(ValueError, match="unmatched_attempt"):
        async with s.factory.begin() as accounting:
            await reconcile(accounting, account, uuid7(), missing)
    async with s.factory.begin() as db:
        assert await db.scalar(select(Turn.charge)) == 0
        assert await db.scalar(select(Attempt)) is None
        assert await db.scalar(select(PlanMoveReceiptRow)) is None
    invocation, invoice = _attempt(s)
    query = ChatOutcomeQuery(id=s.chat, request=s.origin.request, include_current=True)
    isolated = move_receipt.historical_sessions(s.factory.kw["bind"], verified=None)
    with pytest.raises(ProtectedPlanError):
        move_receipt.historical_sessions(s.factory.kw["bind"], verified=invoice)  # type: ignore[arg-type]
    corrected = replace(
        invoice, kind=Kind.SUBSTITUTE, ref="corrected", previous=invoice.ref, nano=8
    )
    for fact, total in ((invoice, 3), (invoice, 3), (corrected, 8), (invoice, 8)):
        async with s.factory.begin() as accounting:
            assert await reconcile(accounting, account, invocation, fact) == total
        async with isolated.begin() as db:
            async with s.factory.begin() as live:
                report = await recovered_outcome(live, db, s.ctx, 3600, query)
            assert report.turn_state == "unknown"
            assert not report.parts
            assert not report.sync
            assert await move_receipt.committed_move(
                db,
                account,
                person,
                s.origin.turn,
                invoice.attempt,
                invocation,
                include_current=True,
                viewer_zone="UTC",
            ) == (None, None)
        assert not await move_receipt.recover(isolated, s.ctx, 3600)
        async with s.factory.begin() as db:
            assert await db.scalar(select(Turn.charge)) == total
            assert await db.scalar(select(PlanMoveReceiptRow)) is None
            assert await move_receipt.unread(db, s.ctx, 3600) == 0
            assert not await move_receipt.cards(db, s.ctx, 3600)
            assert not (await outcome(db, account, query, person=person)).parts
    with s.admin() as conn:
        for table in (
            "schedule_move_accept_operation",
            "schedule_revision_operation",
            "plan_move_receipt",
        ):
            assert conn.execute(
                sql.SQL("SELECT count(*) FROM dante.{}").format(sql.Identifier(table))
            ).fetchone() == (0,)
