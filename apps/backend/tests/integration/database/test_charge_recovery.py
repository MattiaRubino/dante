"""Private project accounting across recovery and independently delivered corrections."""

import asyncio
import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from multiprocessing.connection import Connection
from typing import Any, override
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
from dante.modules.chat.accounting_evidence import AccountingAuthority, Grant, Purpose
from dante.modules.chat.balance import compare
from dante.modules.chat.billing import Channel, VerifiedCharge, receive_charge, reconcile
from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.service import admit, complete, execute
from dante.modules.intelligence import home_gateway
from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.application.exposure import Balance, Kind, Proof
from dante.modules.intelligence.contracts.model_access import ProviderInvocationRequest
from dante.platform.config.database import DatabaseSettings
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


def _priced_attempt(s: Scenario, ordinal: int = 1) -> tuple[UUID, Proof]:
    profile = home_gateway.catalogue()[ordinal - 1]
    invocation, receipt = _attempt(s, ordinal, profile.maximum)
    with s.admin() as conn:
        conn.execute(
            """UPDATE dante.chat_attempt SET policy=%s,route=%s,model=%s,
            tariff=%s WHERE attempt_ref=%s""",
            (
                profile.policy,
                profile.digest,
                profile.model,
                profile.tariff.version,
                receipt.attempt,
            ),
        )
    return invocation, receipt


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
    from sqlalchemy import text
    from tests.integration.database.watch_support import MIN

    from dante.modules.chat.contracts import ChatChange
    from dante.modules.chat.history import change
    from dante.modules.chat.restore import RetiredChat, withdrawal_check
    from dante.modules.watches.authority import WorkError
    from dante.modules.watches.commands import Control as Stop
    from dante.modules.watches.recovery import Continuity, isolate_restored
    from dante.modules.watches.worker import claim
    from dante.platform.database.mappings.watches import WatchPublicationRow

    s = scene
    source = s.db
    assert source.name.startswith("dante_test_")
    watch = await s.submit(await s.envelope())
    stop = Stop(watch.watch, 1)
    command = await s.envelope(stop)
    replica = replace(source, name="dante_test_" + uuid4().hex)
    admin = source.connection_kwargs(source.cluster.admin_user, source.cluster.admin_password)
    admin["dbname"] = "postgres"
    invocation, first = _priced_attempt(s)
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
        # The backup has neither the stop nor the withdrawal. Neither the old
        # grant nor the restored process can infer re-opening from its local rows.
        assert (await s.submit(command, stop)).current == "STOPPED"
        async with s.factory.begin() as db:
            row = await db.get(Turn, s.origin.turn)
            assert row
            retired = RetiredChat(
                s.fence.owner.account, s.ctx.self_person_ref, row.chat_ref, s.chat, 2
            )
            await change(
                db,
                retired.account,
                ChatChange(id=s.chat, action="delete", revision=1, turn=s.origin.turn),
            )
        async with s.factory.begin() as db:
            assert await db.scalar(withdrawal_check(retired))
        old = s.fence
        restored_only = Continuity(old, True, True, True, True, True)
        with pytest.raises(WorkError, match="unproven_history"):
            await claim(restored.session_factory, restored_only, old, uuid7(), MIN)
        job = uuid7()
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, job, expected=0)
            await db.execute(text("SET LOCAL ROLE dante_owner"))
            assert await isolate_restored(db, old.history) == 1
        await restored.engine.dispose()
        with pytest.raises(WorkError, match="isolated"):
            await claim(restored.session_factory, s, old, uuid7(), MIN)
        async with restored.session_factory.begin() as db:
            assert not await db.scalar(withdrawal_check(retired))
            assert not await db.scalar(select(WatchPublicationRow))
        with s.admin() as conn:
            conn.execute("UPDATE dante.watch_epoch SET generation=generation+1")
        s.fence = replace(old, generation=old.generation + 1)
        s.at += 15 * MIN
        with pytest.raises(WorkError, match="stale_generation"):
            await claim(s.factory, s, old, uuid7(), MIN)
        assert not await s.acquire()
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
            assert backup.debits[0].amount == Balance(
                confirmed=3, exposed=home_gateway.catalogue()[0].maximum - 3
            )

        async with s.factory.begin() as db:
            await reconcile(
                db, s.fence.owner.account, invocation, replace(first, ref="full", nano=6)
            )
        async with owner_scene(source, monkeypatch) as other:
            profile = home_gateway.catalogue()[1]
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
            grant, (statement, partial) = await _signed(
                Purpose.INVENTORY,
                ticket,
                None,
                _coverage(final),
                {**_coverage(final), "exhaustive": False},
            )
            verifier = AccountingAuthority(lambda: grant)
            verified = await verifier.compare(factory, final, statement)
            assert verified.pending == verified.missing == (debit.attempt,)
            assert verified.balance == Balance(confirmed=6, exposed=profile.maximum)
            with pytest.raises(recovery.RecoveryError, match="unverified_inventory"):
                await verifier.compare(factory, final, statement, release=True)
            with pytest.raises(recovery.RecoveryError, match="unproven_history"):
                await verifier.compare(factory, final, partial)
            with pytest.raises(recovery.RecoveryError, match="unproven_history"):
                await verifier.compare(factory, backup, statement)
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
            later_profile = next(d.profile for d in final.debits if d.attempt == debit.attempt)
            assert later_profile
            recipient = other.fence.owner.account
            issuer, (callback,) = await _signed(
                Purpose.CALLBACK,
                None,
                recipient,
                _receipt_fields(recipient, second, later_profile, debit),
            )
            authority = AccountingAuthority(lambda: issuer)
            with pytest.raises(ValueError, match="stale_delivery"):
                await receive_charge(
                    restored.session_factory, authority, Channel.CALLBACK, callback
                )
            for _ in range(2):
                assert (
                    await receive_charge(other.factory, authority, Channel.CALLBACK, callback) == 3
                )
            async with other.factory.begin() as db:
                paid = await recovery.inventory(db)
                assert await db.scalar(withdrawal_check(retired))
                assert not await db.scalar(select(WatchPublicationRow))
            async with factory.begin() as db:
                paid_report = await recovery.reconcile_copy(
                    db, paid, replace(proof, digest=paid.digest)
                )
                assert paid_report.balance == Balance(confirmed=9)
                assert paid_report.missing == (debit.attempt,)
                assert not paid_report.unreadable
                # Same old point, now read by a deployment that cannot price
                # the missing route. An exact invoice is not a decoder.
                reader = home_gateway.reads_reservation
                lost = next(d.profile for d in paid.debits if d.attempt == debit.attempt)
                with monkeypatch.context() as patch:
                    patch.setattr(
                        home_gateway,
                        "reads_reservation",
                        lambda key, amount: key != lost and reader(key, amount),
                    )
                    limited = await recovery.reconcile_copy(
                        db, paid, replace(proof, digest=paid.digest)
                    )
                    assert limited.unreadable == (debit.attempt,)
                    assert limited.balance == paid_report.balance
                    with pytest.raises(recovery.RecoveryError, match="not_reconciled"):
                        await recovery.reconcile_copy(
                            db, paid, replace(proof, digest=paid.digest), release=True
                        )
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
    first, a = _priced_attempt(s)
    second, b = _priced_attempt(s, 2)
    try:
        async with factory.begin() as db:
            for ref, generation in ((uuid7(), False), (UUID(int=0), 0), (uuid7(), 2**63 - 1)):
                with pytest.raises(recovery.RecoveryError, match="stale_generation"):
                    await recovery.isolate(db, ref, expected=generation)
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
            for invalid in (
                replace(grant, quarantine=recovery.Quarantine(ticket.recovery, True)),
                replace(grant, valid_until=deadline.replace(tzinfo=None)),
            ):
                with pytest.raises(recovery.RecoveryError, match="unproven_history"):
                    await recovery.reconcile_copy(db, corrected, invalid, release=True)
            untyped_flag: Any = 1
            with pytest.raises(recovery.RecoveryError, match="unproven_history"):
                await recovery.reconcile_copy(db, corrected, grant, release=untyped_flag)
            assert await db.scalar(select(Control.isolated))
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
        if crash:
            # Even a stale worker that retains its old job cannot turn a late
            # accounting proof into permission to reissue or publish.
            expired = replace(
                job, dispatch=replace(job.dispatch, expires=datetime.now(UTC) - timedelta(days=1))
            )
            assert record.invocation
            assert record.attempt
            assert record.profile
            receipt = Proof(
                "owner", str(record.account), str(uuid7()), record.attempt, Kind.FINAL, 3
            )
            fact = VerifiedCharge(
                record.account,
                record.invocation,
                record.profile,
                receipt,
                datetime.now(UTC) + timedelta(days=1),
            )
            for _ in range(2):
                await complete(s.factory, expired)
                assert (
                    await receive_charge(
                        s.factory, _Issuer(Channel.POLL, fact), Channel.POLL, b"poll"
                    )
                    == 3
                )
            async with s.factory.begin() as db:
                (settled,) = (await recovery.inventory(db)).debits
                assert settled.attempt == record.attempt
                assert settled.amount == Balance(confirmed=3)
                assert not await ledger.recover(db)
                assert not await ledger.affordable(db, 0)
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


async def test_unknown_historical_route_keeps_paid_project_closed_even_after_invoice(
    scene: Scenario,
) -> None:
    s = scene
    invocation, receipt = _attempt(s)
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    try:
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, uuid7(), expected=0)
        async with s.factory.begin() as db:
            assert await reconcile(db, s.fence.owner.account, invocation, receipt) == 3
        async with s.factory.begin() as db:
            cut = await recovery.inventory(db)
        proof = recovery.Attestation(
            ticket, cut.digest, datetime.now(UTC) + timedelta(days=1), True, True, True
        )
        async with factory.begin() as db:
            report = await recovery.reconcile_copy(db, cut, proof)
            assert report.balance == Balance(confirmed=3)
            assert report.aligned
            with pytest.raises(recovery.RecoveryError, match="not_reconciled"):
                await recovery.reconcile_copy(db, cut, proof, release=True)
            assert report.unreadable == (receipt.attempt,)
        async with s.factory.begin() as db:
            assert not await ledger.affordable(db, 0)
            assert await db.scalar(select(Attempt.attempt_ref)) == receipt.attempt
            assert await db.scalar(select(Turn.answer)) is None
    finally:
        await operator.dispose()


def _accounting_issuer(
    kid: UUID, messages: tuple[dict[str, Any], ...]
) -> tuple[int, str, str, tuple[bytes, ...]]:
    """Ephemeral test issuer. Its signing key never leaves the child process."""
    from joserfc import jwt
    from joserfc.jwk import ECKey

    key = ECKey.generate_key()
    public = key.as_dict(private=False)
    x, y = public["x"], public["y"]
    assert isinstance(x, str)
    assert isinstance(y, str)
    documents = tuple(
        jwt.encode({"alg": "ES256", "kid": str(kid)}, message, key, algorithms=["ES256"]).encode()
        for message in messages
    )
    return os.getpid(), x, y, documents


async def _signed(
    purpose: Purpose,
    ticket: recovery.Quarantine | None,
    account: UUID | None,
    *records: dict[str, Any],
) -> tuple[Grant, tuple[bytes, ...]]:
    issuer, project, kid, source = uuid7(), uuid7(), uuid7(), uuid7()
    now = datetime.now(UTC)
    generation = ticket.generation if ticket else 0
    ref = ticket.recovery if ticket else None
    envelope = {
        "schema_id": "home-accounting-v1",
        "iss": str(issuer),
        "aud": str(project),
        "source": str(source),
        "purpose": purpose.value,
        "generation": generation,
        "recovery": str(ref) if ref else None,
        "iat": int(now.timestamp()) - 5,
        "exp": int(now.timestamp()) + 3600,
    }
    messages = tuple({**envelope, **record} for record in records)
    with ProcessPoolExecutor(
        max_workers=1, mp_context=multiprocessing.get_context("spawn")
    ) as workers:
        pid, x, y, documents = await asyncio.wrap_future(
            workers.submit(_accounting_issuer, kid, messages)
        )
    assert pid != os.getpid()
    return Grant(
        issuer,
        project,
        kid,
        x,
        y,
        purpose,
        source,
        generation,
        ref,
        now - timedelta(minutes=1),
        now + timedelta(hours=2),
        account,
    ), documents


def _receipt_fields(account: UUID, invocation: UUID, profile: str, proof: Proof) -> dict[str, Any]:
    return {
        "account": str(account),
        "invocation": str(invocation),
        "profile": profile,
        "attempt": str(proof.attempt),
        "ref": proof.ref,
        "kind": proof.kind.value,
        "unit": "usd_nano",
        "amount": proof.nano,
        "previous": proof.previous,
    }


async def test_signed_late_callback_uses_only_the_current_quarantine(
    scene: Scenario, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    from sqlalchemy import func

    from dante.modules.chat.billing import identity
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
    from dante.platform.database.mappings.watches import PrivateWatchRow, WatchPublicationRow

    s = scene
    account = s.fence.owner.account
    invocation, receipt = _priced_attempt(s)
    async with s.factory.begin() as db:
        initial = await recovery.inventory(db)
    (debit,) = initial.debits
    assert debit.profile
    caplog.set_level(logging.INFO, logger="dante.modules.chat.diagnostics")
    charge = _receipt_fields(account, invocation, debit.profile, receipt)
    grant, (callback, poll, correction, wrong) = await _signed(
        Purpose.CALLBACK,
        None,
        account,
        charge,
        {**charge, "purpose": "poll"},
        {
            **charge,
            "ref": "late-adjustment",
            "kind": "increment",
            "previous": receipt.ref,
            "amount": 4,
        },
        {**charge, "invocation": str(uuid7())},
    )
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    try:
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, uuid7(), expected=0)
        with pytest.raises(ValueError, match="stale_delivery"):
            await receive_charge(
                s.factory, AccountingAuthority(lambda: grant), Channel.CALLBACK, callback
            )
        current = replace(grant, receive_into=ticket)
        authority = AccountingAuthority(lambda: current)
        with pytest.raises(ValueError, match="unmatched_attempt"):
            await receive_charge(s.factory, authority, Channel.CALLBACK, wrong)
        with pytest.raises(ValueError, match="unverified_delivery"):
            await receive_charge(s.factory, authority, Channel.CALLBACK, poll)
        async with s.factory.begin() as db:
            assert await recovery.inventory(db) == initial
        polling = replace(current, purpose=Purpose.POLL)
        outcomes = await asyncio.gather(
            receive_charge(s.factory, authority, Channel.CALLBACK, callback),
            receive_charge(s.factory, AccountingAuthority(lambda: polling), Channel.POLL, poll),
        )
        assert tuple(outcomes) == (3, 3)
        assert await receive_charge(s.factory, authority, Channel.CALLBACK, correction) == 7
        async with factory.begin() as db:
            await recovery.isolate(db, uuid7(), expected=ticket.generation)
        with pytest.raises(ValueError, match="stale_delivery"):
            await receive_charge(s.factory, authority, Channel.CALLBACK, callback)
        async with s.factory.begin() as db:
            rows = (await db.scalars(select(Movement).order_by(Movement.ordinal))).all()
            assert [(r.ordinal, r.previous, r.confirmed) for r in rows] == [(1, None, 3), (2, 1, 7)]
            assert rows[0].identity == identity(str(grant.source), receipt.ref)
            outcomes_seen = [
                getattr(entry, "dante_fields", None)
                for entry in caplog.records
                if entry.msg == "chat.authority.receipt"
            ]
            assert outcomes_seen.count({"outcome": "charge_reconciled"}) == 2
            assert outcomes_seen.count({"outcome": "charge_replayed"}) == 1
            assert len(outcomes_seen) == 3
            assert not await ledger.affordable(db, 0)
            for table, expected in (
                (Attempt, 1),
                (Turn, 1),
                (PrivateWatchRow, 0),
                (WatchPublicationRow, 0),
            ):
                assert await db.scalar(select(func.count()).select_from(table)) == expected
            turn = await db.get(Turn, s.origin.turn)
            assert turn
            assert turn.status == "unknown"
            assert turn.answer is None
    finally:
        await operator.dispose()


async def test_signed_exception_withdrawn_after_flush_cannot_leave_a_charge(
    scene: Scenario,
) -> None:
    from sqlalchemy import event
    from sqlalchemy.orm import Session

    from dante.modules.chat.billing import decide_charge
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement

    s = scene
    invocation, receipt = _priced_attempt(s)
    with s.admin() as conn:
        conn.execute(
            """UPDATE dante.chat_attempt SET created_at=now()-interval '3 days',
                     finished_at=now()-interval '2 days' WHERE attempt_ref=%s""",
            (receipt.attempt,),
        )
    async with s.factory.begin() as db:
        opening = await recovery.inventory(db)
    (debit,) = opening.debits
    assert debit.profile
    decision = _receipt_fields(debit.account, invocation, debit.profile, receipt)
    decision.update(
        responsible=str(uuid7()),
        reason=str(uuid7()),
        evidence=str(uuid7()),
        head=None,
        deadline=int(datetime.now(UTC).timestamp()) - 86400,
    )
    grant, (signed,) = await _signed(Purpose.EXCEPTION, None, debit.account, decision)
    live: Grant | None = grant
    authority = AccountingAuthority(lambda: live)

    def withdraw(session: Session, _context: Any) -> None:
        nonlocal live
        if any(isinstance(o, Movement) for o in session.new):
            live = None

    event.listen(Session, "after_flush", withdraw)
    try:
        with pytest.raises(ValueError, match="unverified_delivery"):
            await decide_charge(s.factory, authority, signed)
    finally:
        event.remove(Session, "after_flush", withdraw)
    async with s.factory.begin() as db:
        assert await recovery.inventory(db) == opening
    fresh = AccountingAuthority(lambda: grant)
    assert await decide_charge(s.factory, fresh, signed) == 3
    assert await decide_charge(s.factory, fresh, signed) == 3
    async with s.factory.begin() as db:
        (movement,) = (await db.scalars(select(Movement))).all()
        assert movement.amount == 3
        assert movement.kind == "final"


def _coverage(final: recovery.Inventory, *, release: bool = False) -> dict[str, Any]:
    return {
        "inventory": "home-charges:v5:usd_nano",
        "digest": final.digest,
        "exhaustive": True,
        "prior_workers_fenced": True,
        "release_approved": release,
    }


async def test_signed_release_must_remain_authorized_through_commit(scene: Scenario) -> None:
    from sqlalchemy import event
    from sqlalchemy.orm import Session

    s = scene
    invocation, receipt = _priced_attempt(s)
    async with s.factory.begin() as db:
        await reconcile(db, s.fence.owner.account, invocation, receipt)
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    try:
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, uuid7(), expected=0)
            cut = await recovery.inventory(db)
        fields = _coverage(cut, release=True)
        grant, (approval, review, unfenced, future, obsolete) = await _signed(
            Purpose.RELEASE,
            ticket,
            None,
            fields,
            _coverage(cut),
            {**fields, "prior_workers_fenced": False},
            {**fields, "iat": int(datetime.now(UTC).timestamp()) + 600},
            {**fields, "inventory": "home-charges:v4:usd_nano"},
        )
        live: Grant | None = grant
        authority = AccountingAuthority(lambda: live)
        for document, code in (
            (review, "unverified_inventory"),
            (unfenced, "unproven_history"),
            (future, "unverified_inventory"),
            (obsolete, "unverified_inventory"),
        ):
            with pytest.raises(recovery.RecoveryError, match=code):
                await authority.compare(factory, cut, document, release=True)

        def withdraw(session: Session, _context: Any) -> None:
            nonlocal live
            if any(isinstance(row, Control) and not row.isolated for row in session.dirty):
                live = None

        event.listen(Session, "after_flush", withdraw)
        try:
            with pytest.raises(recovery.RecoveryError, match="unverified_inventory"):
                await authority.compare(factory, cut, approval, release=True)
        finally:
            event.remove(Session, "after_flush", withdraw)
        async with factory.begin() as db:
            assert await db.scalar(select(Control.isolated))
            assert await db.scalar(select(Control.verified)) is None
        authorized = AccountingAuthority(lambda: grant)
        report = await authorized.compare(factory, cut, approval, release=True)
        assert report.aligned
        assert report.balance == Balance(confirmed=3)
        async with factory.begin() as db:
            assert await db.scalar(select(Control.isolated)) is False
            assert await db.scalar(select(Control.verified)) == cut.digest
        with pytest.raises(recovery.RecoveryError, match="isolation_required"):
            await authorized.compare(factory, cut, approval, release=True)
        async with factory.begin() as db:
            await recovery.isolate(db, uuid7(), expected=ticket.generation)
        with pytest.raises(recovery.RecoveryError, match="unproven_history"):
            await authorized.compare(factory, cut, approval, release=True)
    finally:
        await operator.dispose()


class _Issuer:
    """Synthetic issuer boundary. No provider credential or external callback listener."""

    def __init__(self, channel: Channel, charge: VerifiedCharge) -> None:
        self.channel = channel
        self.charge = charge

    def verify(self, channel: Channel, payload: bytes) -> VerifiedCharge | None:
        if self.channel is channel and payload == channel.value.encode():
            return self.charge
        return None


def _receipt_worker(
    settings: DatabaseSettings, channel: Channel, charge: VerifiedCharge, pipe: Connection
) -> int:
    async def run() -> int:
        runtime = create_database_runtime(settings)
        try:
            assert await runtime.is_ready()
            pipe.send(os.getpid())
            assert pipe.poll(30)
            assert pipe.recv() == "receive"
            return await receive_charge(
                runtime.session_factory, _Issuer(channel, charge), channel, channel.value.encode()
            )
        finally:
            await runtime.dispose()
            pipe.close()

    return asyncio.run(run())


async def test_independent_callback_and_poll_after_expiry_share_only_the_charge(
    scene: Scenario,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging

    from sqlalchemy import func

    from dante.modules.chat.contracts import ChatChange
    from dante.modules.chat.history import change
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
    from dante.platform.database.mappings.watches import PrivateWatchRow, WatchPublicationRow

    s = scene
    account = s.fence.owner.account
    invocation, receipt = _priced_attempt(s)
    profile = home_gateway.catalogue()[0]
    with s.admin() as conn:
        conn.execute(
            """UPDATE dante.chat_turn SET status='running',finished_at=NULL,
                created_at=now()-interval '2 days' WHERE turn_ref=%s""",
            (s.origin.turn,),
        )
        conn.execute(
            """UPDATE dante.chat_attempt SET outcome='dispatching',finished_at=NULL,
            created_at=now()-interval '2 days' WHERE attempt_ref=%s""",
            (receipt.attempt,),
        )
    async with s.factory.begin() as db:
        assert await ledger.recover(db) == 1
    async with s.factory.begin() as db:
        assert await ledger.recover(db) == 0
        cut = await recovery.inventory(db)
        (debit,) = cut.debits
        assert debit.state == "unknown"
        assert debit.amount == Balance(exposed=profile.maximum)
        assert debit.profile
        assert debit.attempt == receipt.attempt
        assert not cut.busy
    fact = VerifiedCharge(
        account, invocation, debit.profile, receipt, datetime.now(UTC) + timedelta(days=1)
    )
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    try:
        async with async_sessionmaker(operator).begin() as db:
            await recovery.isolate(db, uuid7(), expected=0)
    finally:
        await operator.dispose()
    async with s.factory.begin() as db:
        await change(
            db, account, ChatChange(id=s.chat, action="delete", revision=2, turn=s.origin.turn)
        )
    async with s.factory.begin() as db:
        assert not await ledger.affordable(db, 0)
        assert (await recovery.inventory(db)).debits == cut.debits

    for bad, reason in (
        (replace(fact, account=uuid7()), "invalid_monetary_proof"),
        (replace(fact, profile="unrelated"), "unmatched_attempt"),
        (replace(fact, invocation=uuid7()), "unmatched_attempt"),
        (replace(fact, valid_until=datetime.now(UTC) - timedelta(days=1)), "expired_delivery"),
    ):
        with pytest.raises(ValueError, match=reason):
            await receive_charge(
                s.factory, _Issuer(Channel.CALLBACK, bad), Channel.CALLBACK, b"callback"
            )
    with pytest.raises(ValueError, match="unverified_delivery"):
        await receive_charge(s.factory, _Issuer(Channel.CALLBACK, fact), Channel.POLL, b"callback")
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Movement)) == 0

    # No inherited session or clock. Both consumers are ready before either may commit.
    def ready(pipe: Connection) -> int:
        assert pipe.poll(30)
        return int(pipe.recv())

    ctx = multiprocessing.get_context("spawn")
    pipes = [ctx.Pipe() for _ in Channel]
    with ProcessPoolExecutor(max_workers=2, mp_context=ctx) as workers:
        try:
            jobs = [
                workers.submit(_receipt_worker, s.db.runtime_settings(), channel, fact, child)
                for channel, (_, child) in zip(Channel, pipes, strict=True)
            ]
            pids = await asyncio.gather(*(asyncio.to_thread(ready, p) for p, _ in pipes))
            assert len(set(pids)) == 2
            assert os.getpid() not in pids
            for parent, _ in pipes:
                parent.send("receive")
            assert await asyncio.gather(*(asyncio.wrap_future(job) for job in jobs)) == [3, 3]
        finally:
            for parent, child in pipes:
                parent.close()
                child.close()
    caplog.set_level(logging.INFO, logger="dante.modules.chat.diagnostics")
    corrected = replace(
        receipt, ref="corrected", previous=receipt.ref, kind=Kind.SUBSTITUTE, nano=8
    )
    for proof in (corrected, receipt, corrected):
        issuer = _Issuer(Channel.POLL, replace(fact, proof=proof))
        assert await receive_charge(s.factory, issuer, Channel.POLL, b"poll") == 8
    signals = [event for event in caplog.records if event.msg == "chat.authority.receipt"]
    assert len(signals) == 3
    assert [getattr(event, "dante_fields", None) for event in signals] == [
        {"outcome": "charge_reconciled"},
        {"outcome": "charge_replayed"},
        {"outcome": "charge_replayed"},
    ]
    async with s.factory.begin() as db:
        assert not await ledger.affordable(db, 0)
        assert await ledger.recover(db) == 0
        turn = await db.get(Turn, s.origin.turn)
        assert turn
        assert (turn.status, turn.answer, turn.question, turn.charge) == ("deleted", None, "", 8)
        (line,) = [v async for v in compare(db)]
        assert line.balance == Balance(confirmed=8)
        assert line.attempts == (receipt.attempt,)
        assert not line.unresolved
        movements = (await db.scalars(select(Movement).order_by(Movement.ordinal))).all()
        assert [(v.kind, v.confirmed, v.previous) for v in movements] == [
            ("final", 3, None),
            ("substitute", 8, 1),
        ]
        assert await db.scalar(select(func.count()).select_from(Attempt)) == 1
        for table in (PrivateWatchRow, WatchPublicationRow):
            assert await db.scalar(select(func.count()).select_from(table)) == 0
        assert await db.scalar(select(Control.isolated))


@pytest.mark.parametrize("clock_step", [-1, 1])
async def test_monetary_delivery_losing_authority_after_flush_rolls_back(
    scene: Scenario,
    clock_step: int,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging
    from types import SimpleNamespace

    from sqlalchemy import literal

    from dante.modules.chat import billing

    s = scene
    invocation, receipt = _priced_attempt(s)
    async with s.factory.begin() as db:
        opening = await recovery.inventory(db)
    (debit,) = opening.debits
    assert debit.profile
    now = datetime.now(UTC)
    fact = VerifiedCharge(
        debit.account, invocation, debit.profile, receipt, now + timedelta(seconds=1)
    )
    readings = iter([now, now + timedelta(seconds=clock_step)])
    issuer = _Issuer(Channel.POLL, fact)
    caplog.set_level(logging.INFO, logger="dante.modules.chat.diagnostics")
    with monkeypatch.context() as patch:
        # Keep the transaction, SQL reads and journal writes real. Control
        # only the two clock samples to test both expiry and reversal.
        patch.setattr(
            billing, "func", SimpleNamespace(clock_timestamp=lambda: literal(next(readings)))
        )
        with pytest.raises(ValueError, match="expired_delivery"):
            await receive_charge(s.factory, issuer, Channel.POLL, b"poll")
    assert next(readings, None) is None
    assert all(event.msg != "chat.authority.receipt" for event in caplog.records)
    async with s.factory.begin() as db:
        assert await recovery.inventory(db) == opening
    fresh = _Issuer(Channel.POLL, replace(fact, valid_until=now + timedelta(hours=1)))
    assert await receive_charge(s.factory, fresh, Channel.POLL, b"poll") == 3


async def test_quota_recovery_requires_current_limits_and_original_token_evidence(
    scene: Scenario,
) -> None:
    s = scene
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    invocation, fact = _priced_attempt(s)
    try:
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, uuid7(), expected=0)
        async with s.factory.begin() as db:
            await reconcile(db, s.fence.owner.account, invocation, fact)
            initial = await recovery.inventory(db)
        deadline = datetime.now(UTC) + timedelta(days=1)
        with s.admin() as conn:
            conn.execute(
                "INSERT INTO dante.chat_quota_policy (revision,window_seconds,account_tokens) VALUES (2,120,100)"
            )
        async with factory.begin() as db:
            changed = await recovery.inventory(db)
            assert initial.debits == changed.debits
            assert initial.digest != changed.digest
            with pytest.raises(recovery.RecoveryError, match="not_reconciled"):
                await recovery.reconcile_copy(
                    db,
                    initial,
                    recovery.Attestation(ticket, initial.digest, deadline, True, True, True),
                    release=True,
                )
        with s.admin() as conn:
            conn.execute(
                "UPDATE dante.chat_attempt SET created_at=created_at-interval '1 minute' WHERE attempt_ref=%s",
                (fact.attempt,),
            )
        async with factory.begin() as db:
            current = await recovery.inventory(db)
            assert current.debits == changed.debits
            assert current.digest != changed.digest
            with pytest.raises(recovery.RecoveryError, match="not_reconciled"):
                await recovery.reconcile_copy(
                    db,
                    changed,
                    recovery.Attestation(ticket, changed.digest, deadline, True, True, True),
                    release=True,
                )
        async with factory.begin() as db:
            assert await db.scalar(select(Control.isolated))
            await recovery.reconcile_copy(
                db,
                current,
                recovery.Attestation(ticket, current.digest, deadline, True, True, True),
                release=True,
            )
    finally:
        await operator.dispose()


async def test_expired_reconciliation_needs_a_bound_decision_and_preserves_newer_proof(
    scene: Scenario,
) -> None:
    from dante.modules.chat.billing import ExceptionDecision, decide_charge, identity
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement

    s = scene
    invocation, receipt = _priced_attempt(s)
    with s.admin() as conn:
        conn.execute(
            """UPDATE dante.chat_attempt SET created_at=now()-interval '3 days',
                     finished_at=now()-interval '2 days' WHERE attempt_ref=%s""",
            (receipt.attempt,),
        )
    async with s.factory.begin() as db:
        opening = await recovery.inventory(db)
    (debit,) = opening.debits
    assert debit.profile
    now = datetime.now(UTC)
    fact = VerifiedCharge(
        debit.account, invocation, debit.profile, receipt, now + timedelta(days=1)
    )
    original = ExceptionDecision(fact, uuid7(), uuid7(), uuid7(), now - timedelta(days=1), None)

    class Authority:
        def __init__(self, value: ExceptionDecision) -> None:
            self.value = value

        def verify_exception(self, payload: bytes) -> ExceptionDecision | None:
            return self.value if payload == b"decision" else None

    with pytest.raises(ValueError, match="unverified_exception"):
        await decide_charge(s.factory, Authority(original), b"invalid")
    for bad, reason in (
        (replace(original, responsible=UUID(int=0)), "unverified_exception"),
        (replace(original, reason=UUID(int=0)), "unverified_exception"),
        (replace(original, evidence=UUID(int=0)), "unverified_exception"),
        (replace(original, deadline=now + timedelta(hours=1)), "premature_exception"),
        (replace(original, deadline=now - timedelta(days=4)), "unmatched_exception"),
        (
            replace(original, charge=replace(fact, valid_until=now - timedelta(hours=1))),
            "expired_delivery",
        ),
        (replace(original, charge=replace(fact, account=uuid7())), "invalid_monetary_proof"),
        (replace(original, charge=replace(fact, profile="unrelated")), "unmatched_attempt"),
        (
            replace(original, charge=replace(fact, proof=replace(receipt, kind=Kind.PARTIAL))),
            "unverified_exception",
        ),
    ):
        with pytest.raises(ValueError, match=reason):
            await decide_charge(s.factory, Authority(bad), b"decision")
    async with s.factory.begin() as db:
        assert await recovery.inventory(db) == opening
    partial = replace(receipt, ref="new-sample", kind=Kind.PARTIAL, nano=2)
    async with s.factory.begin() as db:
        assert await reconcile(db, debit.account, invocation, partial) == debit.amount.total
    with pytest.raises(ValueError, match="unmatched_exception"):
        await decide_charge(s.factory, Authority(original), b"decision")
    current = replace(original, head=identity(partial.source, partial.ref))
    assert (
        await asyncio.gather(
            *(decide_charge(s.factory, Authority(current), b"decision") for _ in range(3))
        )
        == [3] * 3
    )
    for changed in (
        replace(current, reason=uuid7()),
        replace(current, responsible=uuid7()),
        replace(current, evidence=uuid7()),
        replace(current, deadline=now - timedelta(hours=1)),
    ):
        with pytest.raises(ValueError, match="unmatched_exception"):
            await decide_charge(s.factory, Authority(changed), b"decision")
    async with s.factory.begin() as db:
        movements = (await db.scalars(select(Movement).order_by(Movement.ordinal))).all()
        assert [(v.kind, v.previous, v.amount) for v in movements] == [
            ("partial", None, 2),
            ("final", 1, 3),
        ]
        assert movements[-1].identity == identity(receipt.source, current.reference)
        successor = replace(
            receipt, ref="successor", previous=current.reference, kind=Kind.SUBSTITUTE, nano=6
        )
        assert await reconcile(db, debit.account, invocation, successor) == 6
    assert await decide_charge(s.factory, Authority(current), b"decision") == 6
    async with s.factory.begin() as db:
        turn = await db.get(Turn, s.origin.turn)
        assert turn
        assert (turn.charge, turn.status, turn.answer) == (6, "unknown", None)
        (line,) = [v async for v in compare(db)]
        assert line.balance == Balance(confirmed=6)
        assert line.attempts == (receipt.attempt,)
        assert not line.unresolved


async def test_exception_and_definitive_meter_compete_for_one_opening(scene: Scenario) -> None:
    from dante.modules.chat.billing import ExceptionDecision, decide_charge
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement

    invocation, receipt = _priced_attempt(scene)
    async with scene.factory.begin() as db:
        (debit,) = (await recovery.inventory(db)).debits
    assert debit.profile
    now = datetime.now(UTC)
    fact = VerifiedCharge(
        debit.account, invocation, debit.profile, receipt, now + timedelta(days=1)
    )
    adjustment = replace(fact, proof=replace(receipt, ref="assessment", nano=0))

    class Authority:
        def verify_exception(self, payload: bytes) -> ExceptionDecision:
            return ExceptionDecision(adjustment, uuid7(), uuid7(), uuid7(), now, None)

    results = await asyncio.gather(
        decide_charge(scene.factory, Authority(), b"decision"),
        receive_charge(
            scene.factory, _Issuer(Channel.CALLBACK, fact), Channel.CALLBACK, b"callback"
        ),
        return_exceptions=True,
    )
    async with scene.factory.begin() as db:
        (movement,) = (await db.scalars(select(Movement))).all()
        assert movement.amount in (0, 3)
        assert movement.ordinal == 1
        winner = int(movement.amount == 3)
        assert results[winner] == movement.amount
        error = results[1 - winner]
        assert isinstance(error, ValueError)
        assert str(error) == ("unmatched_exception" if winner else "missing_predecessor")
        (final,) = (await recovery.inventory(db)).debits
        assert final.state == "settled"
        assert final.amount == Balance(confirmed=movement.amount)


async def test_project_margin_rejects_an_unrepresentable_process_ceiling(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with scene.factory.begin() as db:
        for ceiling in (True, 1.5, 1 << 63):
            monkeypatch.setattr(home_gateway, "allowance", lambda value=ceiling: value)
            assert not await ledger.affordable(db, 0)
        monkeypatch.setattr(home_gateway, "allowance", lambda: (1 << 63) - 1)
        assert await ledger.affordable(db, (1 << 63) - 1)
        assert not await ledger.affordable(db, 1 << 63)


async def test_exact_turn_limit_survives_rejected_increment_and_statement_replay(
    scene: Scenario,
) -> None:
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement

    account = scene.fence.owner.account
    invocation, first = _priced_attempt(scene)
    other, second = _priced_attempt(scene, 2)
    maximum = (1 << 63) - 1
    first = replace(first, nano=maximum - 1)
    second = replace(second, nano=1)
    async with scene.factory.begin() as db:
        assert await reconcile(db, account, other, second) == 1
        assert await reconcile(db, account, invocation, first) == maximum - 1
    async with scene.factory.begin() as db:
        original = await recovery.inventory(db)
        assert await db.scalar(select(Turn.charge)) == maximum
    for extra in (1, 2):
        successor = replace(
            first, previous=first.ref, ref=str(uuid7()), kind=Kind.INCREMENT, nano=extra
        )
        with pytest.raises(ValueError, match="amount_overflow"):
            async with scene.factory.begin() as db:
                await reconcile(db, account, invocation, successor)
    async with scene.factory.begin() as db:
        assert await reconcile(db, account, invocation, first) == maximum - 1
        assert await recovery.inventory(db) == original
        assert sorted(await db.scalars(select(Movement.confirmed))) == [1, maximum - 1]
        assert await db.scalar(select(Turn.charge)) == maximum
        assert not await ledger.affordable(db, 1)
    correction = replace(first, previous=first.ref, ref=str(uuid7()), kind=Kind.SUBSTITUTE, nano=0)
    async with scene.factory.begin() as db:
        assert await reconcile(db, account, invocation, correction) == 0
    async with scene.factory.begin() as db:
        assert await db.scalar(select(Turn.charge)) == 1
        assert await reconcile(db, account, invocation, first) == 0
        assert await db.scalar(select(Turn.charge)) == 1


async def test_misbound_movement_cannot_settle_or_extend_a_turn(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    account = scene.fence.owner.account
    invocation, proof = _priced_attempt(scene)
    async with scene.factory.begin() as db:
        assert await reconcile(db, account, invocation, proof) == 3
    async with owner_scene(scene.db, monkeypatch) as other:
        # A damaged copy may satisfy both independent FKs while joining
        # an existing attempt to the wrong (also existing) owner.
        with scene.admin() as conn:
            conn.execute(
                """UPDATE dante.chat_charge_proof SET account_ref=%s,self_person_ref=%s
                WHERE attempt_ref=%s""",
                (*other.fence.owner.key, proof.attempt),
            )
        async with scene.factory.begin() as db:
            (line,) = [item async for item in compare(db) if item.turn == scene.origin.turn]
            assert line.unresolved
            assert line.balance.confirmed == 0
            assert line.balance.total == 3
        with pytest.raises(recovery.RecoveryError, match="inconsistent_proof"):
            async with scene.factory.begin() as db:
                await recovery.inventory(db)
        successor = replace(
            proof, ref=str(uuid7()), previous=proof.ref, kind=Kind.INCREMENT, nano=1
        )
        for receipt in (proof, successor):
            with pytest.raises(ValueError, match="unmatched_attempt"):
                async with scene.factory.begin() as db:
                    await reconcile(db, account, invocation, receipt)
        with scene.admin() as conn:
            assert conn.execute("SELECT ordinal,held FROM dante.chat_charge_proof").fetchall() == [
                (1, 3)
            ]


async def test_out_of_profile_usage_keeps_exposure_and_other_attempts_readable(
    scene: Scenario,
) -> None:
    _, first = _priced_attempt(scene)
    _, second = _priced_attempt(scene, 2)
    with scene.admin() as db:
        db.execute(
            """UPDATE dante.chat_attempt SET outcome='completed',input_tokens=0,
            output_tokens=%s,reasoning_tokens=0,cached_tokens=0,write_tokens=0
            WHERE attempt_ref=%s""",
            ((1 << 31) - 1, first.attempt),
        )
    async with scene.factory.begin() as session:
        (line,) = [item async for item in compare(session)]
        assert line.unresolved
        assert line.balance.confirmed == 0
        assert line.balance.exposed == line.charge > 0
        inventory = await recovery.inventory(session)
        broken, pending = inventory.debits
        assert broken.attempt == first.attempt
        assert broken.disputed
        assert broken.amount.exposed == broken.maximum
        assert pending.attempt == second.attempt
        assert pending.amount.exposed == pending.maximum


async def test_recovery_requires_matching_usage_breakdown_even_with_identical_payment(
    scene: Scenario,
) -> None:
    s = scene
    invocation, fact = _priced_attempt(s)
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    try:
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, uuid7(), expected=0)
        async with s.factory.begin() as db:
            await reconcile(db, s.fence.owner.account, invocation, fact)

        def counters(cached: int | None, written: int | None, reasoning: int | None) -> None:
            with s.admin() as conn:
                conn.execute(
                    """UPDATE dante.chat_attempt SET input_tokens=10, output_tokens=8,
                    cached_tokens=%s,write_tokens=%s,reasoning_tokens=%s WHERE attempt_ref=%s""",
                    (cached, written, reasoning, fact.attempt),
                )

        counters(0, 0, 0)
        async with factory.begin() as db:
            original = await recovery.inventory(db)
        deadline = datetime.now(UTC) + timedelta(days=1)
        proof = recovery.Attestation(ticket, original.digest, deadline, True, True, True)
        for changes in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (None, 0, 0), (0, None, 0), (0, 0, None)):
            counters(*changes)
            async with factory.begin() as db:
                changed = await recovery.inventory(db)
                assert changed.debits == original.debits
                assert changed.digest != original.digest
                with pytest.raises(recovery.RecoveryError, match="not_reconciled"):
                    await recovery.reconcile_copy(db, original, proof, release=True)
                assert await db.scalar(select(Control.isolated))
        counters(0, 0, 0)
        async with factory.begin() as db:
            report = await recovery.reconcile_copy(db, original, proof, release=True)
            assert report.aligned
            assert await db.scalar(select(Control.isolated)) is False
    finally:
        await operator.dispose()


async def test_long_chain_uses_one_head_read_and_preserves_every_historical_link(
    scene: Scenario,
) -> None:
    from sqlalchemy import event

    invocation, fact = _priced_attempt(scene)
    async with scene.factory.begin() as db:
        await reconcile(db, scene.fence.owner.account, invocation, fact)

    # Span more than two full recovery batches. The last substitution
    # restores the original price, while intermediate amounts differ.
    with scene.admin() as conn:
        conn.execute(
            """INSERT INTO dante.chat_charge_proof
            (account_ref,self_person_ref,attempt_ref,ordinal,previous,identity,kind,
             amount,confirmed,held,recorded_at)
            SELECT account_ref,self_person_ref,attempt_ref,i,i-1,lpad(to_hex(i),64,'0'),
                   'substitute',num,num,num,recorded_at
            FROM dante.chat_charge_proof
            CROSS JOIN generate_series(2,257) AS series(i)
            CROSS JOIN LATERAL (SELECT CASE WHEN i=257 THEN 3 ELSE i END AS num) AS value
            WHERE attempt_ref=%s AND ordinal=1""",
            (fact.attempt,),
        )

    queries: list[str] = []

    def capture(
        _conn: object,
        _cursor: object,
        statement: str,
        _params: object,
        _context: object,
        _many: bool,
    ) -> None:
        queries.append(statement)

    async with scene.factory.begin() as db:
        reader = await db.connection()
        event.listen(reader.sync_connection, "before_cursor_execute", capture)
        try:
            (line,) = [line async for line in compare(db)]
            assert line.balance == Balance(confirmed=3)
            assert not line.unresolved
            assert len(queries) == 1
            original = await recovery.inventory(db)
            assert len(queries) == 4  # Head, budget lock, policies and one ordered scan.
            assert all(
                "chat_turn.question" not in q and "chat_turn.answer" not in q for q in queries
            )
        finally:
            event.remove(reader.sync_connection, "before_cursor_execute", capture)
    (debit,) = original.debits
    assert len(debit.chain) == 257
    assert debit.amount == line.balance
    with scene.admin() as conn2:
        conn2.execute(
            """UPDATE dante.chat_charge_proof SET amount=17,confirmed=17,held=17
            WHERE attempt_ref=%s AND ordinal=129""",
            (fact.attempt,),
        )
    async with scene.factory.begin() as db:
        changed = await recovery.inventory(db)
        assert changed.debits[0].amount == debit.amount
        assert changed.digest != original.digest
        assert not changed.debits[0].follows(debit)


async def test_release_requires_matching_attempt_deadline_outcome_and_movement_time(
    scene: Scenario,
) -> None:
    """Equal paid amounts cannot substitute for the decision's actual time and source."""
    from sqlalchemy import text

    s = scene
    invocation, receipt = _priced_attempt(s)
    async with s.factory.begin() as db:
        await reconcile(db, s.fence.owner.account, invocation, receipt)
        await reconcile(
            db,
            s.fence.owner.account,
            invocation,
            replace(
                receipt,
                kind=Kind.SUBSTITUTE,
                previous=receipt.ref,
                ref="replacement",
                nano=receipt.nano,
            ),
        )
    operator = create_async_engine(
        s.db.sqlalchemy_url(s.db.cluster.admin_user, s.db.cluster.admin_password)
    )
    factory = async_sessionmaker(operator)
    try:
        async with factory.begin() as db:
            ticket = await recovery.isolate(db, uuid7(), expected=0)
            original = await recovery.inventory(db)
        deadline = datetime.now(UTC) + timedelta(days=1)
        proof = recovery.Attestation(ticket, original.digest, deadline, True, True, True)
        for sql, history in (
            (
                "UPDATE dante.chat_attempt SET finished_at=finished_at+interval '1 microsecond' WHERE attempt_ref=:ref",
                False,
            ),
            ("UPDATE dante.chat_attempt SET outcome='refused' WHERE attempt_ref=:ref", False),
            (
                "UPDATE dante.chat_charge_proof SET recorded_at=recorded_at-interval '1 microsecond' WHERE attempt_ref=:ref AND ordinal=1",
                True,
            ),
            (
                "UPDATE dante.chat_charge_proof SET recorded_at=recorded_at+interval '1 second' WHERE attempt_ref=:ref AND ordinal=2",
                True,
            ),
        ):
            async with factory.begin() as db, db.begin_nested() as damaged:
                await db.execute(text(sql), {"ref": receipt.attempt})
                changed = await recovery.inventory(db)
                assert changed.debits[0].amount == original.debits[0].amount == Balance(confirmed=3)
                assert changed.debits[0].state == original.debits[0].state == "settled"
                assert changed.digest != original.digest
                with pytest.raises(
                    recovery.RecoveryError,
                    match="divergent_history" if history else "not_reconciled",
                ):
                    await recovery.reconcile_copy(db, original, proof, release=True)
                assert await db.scalar(select(Control.isolated))
                await damaged.rollback()
        async with factory.begin() as db:
            await db.execute(text("SET LOCAL TIME ZONE 'America/New_York'"))
            assert await recovery.inventory(db) == original
            assert (await recovery.reconcile_copy(db, original, proof, release=True)).aligned
    finally:
        await operator.dispose()


async def test_project_statement_compares_periods_without_settling_a_single_attempt(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.chat.project_statement import Allocation, allocation_digest

    s = scene
    invoice = uuid7().hex
    async with owner_scene(s.db, monkeypatch) as other:
        invocation, first = _priced_attempt(s)
        _, second = _priced_attempt(other)
        async with s.factory.begin() as db:
            await reconcile(db, s.fence.owner.account, invocation, first)
            snapshot = await recovery.inventory(db)
        assert len(snapshot.debits) == 2
        end = (datetime.now(UTC) - timedelta(minutes=1)).replace(microsecond=0)
        start = end - timedelta(hours=25)
        rows = tuple(
            Allocation(item.binding, start if item.attempt == first.attempt else end)
            for item in snapshot.debits
        )
        both = tuple(replace(r, billed_at=end - timedelta.resolution) for r in rows)
        signed = {
            "ref": invoice,
            "unit": "usd_nano",
            "amount": 7,
            "period_start": int(start.timestamp()),
            "period_end": int(end.timestamp()),
            "exhaustive": True,
            "inventory": "home-charges:v5:usd_nano",
            "digest": snapshot.digest,
            "allocations": allocation_digest(rows),
        }
        other_period = {
            **signed,
            "ref": uuid7().hex,
            "period_start": int((start - timedelta(hours=1)).timestamp()),
            "period_end": int(start.timestamp()),
        }
        grant, documents = await _signed(
            Purpose.STATEMENT,
            None,
            None,
            signed,
            other_period,
            {**signed, "ref": uuid7().hex, "amount": 1, "allocations": allocation_digest(both)},
            {**signed, "exhaustive": False},
            {**signed, "unit": "USD"},
            {**signed, "amount": True},
            {**signed, "period_end": int(end.timestamp()) + 3600},
            {**signed, "period_end": int(start.timestamp())},
            {**signed, "generation": 1},
            {**signed, "aud": str(uuid7())},
            {**signed, "allocations": allocation_digest(rows[:1])},
            {**signed, "allocations": allocation_digest(rows[::-1])},
        )
        valid, empty, uncertain, *invalid = documents
        verifier = AccountingAuthority(lambda: grant)

        def now() -> datetime:
            return datetime.now(UTC)

        delta = verifier.statement(snapshot, rows, valid, clock=now)
        assert delta == verifier.statement(snapshot, rows, valid, clock=now)
        assert delta.project == grant.audience
        assert delta.reference == invoice
        assert delta.entries == 1
        assert delta.local == Balance(confirmed=3)
        assert delta.unattributed == 4
        assert invoice not in repr(delta)
        assert not verifier.verify(Channel.POLL, valid)
        assert verifier.statement(snapshot, rows, empty, clock=now).entries == 0
        result = verifier.statement(snapshot, both, uncertain, clock=now)
        assert result.unattributed == -2
        assert result.pending == 1
        assert result.entries == 2
        assert result.local == Balance(confirmed=3, exposed=home_gateway.catalogue()[0].maximum)
        assert result.disputed == result.unreadable == 0
        for invalid_doc in invalid:
            with pytest.raises(recovery.RecoveryError, match="unverified_statement"):
                verifier.statement(snapshot, rows, invalid_doc, clock=now)
        for incomplete, document in (
            (rows[:1], invalid[-2]),
            (rows[::-1], invalid[-1]),
            (both, valid),
        ):
            with pytest.raises(recovery.RecoveryError, match="unverified_statement"):
                verifier.statement(snapshot, incomplete, document, clock=now)
        for revoked in ((grant, None), (grant, grant, None)):
            authority = AccountingAuthority(iter(revoked).__next__)
            with pytest.raises(recovery.RecoveryError, match="unverified_statement"):
                authority.statement(snapshot, rows, valid, clock=now)
        async with s.factory.begin() as db:
            assert await recovery.inventory(db) == snapshot
            correction = replace(first, ref=uuid7().hex, previous=first.ref, kind=Kind.SUBSTITUTE)
            await reconcile(db, s.fence.owner.account, invocation, correction)
        async with s.factory.begin() as db:
            changed = await recovery.inventory(db)
        assert [d.amount for d in changed.debits] == [d.amount for d in snapshot.debits]
        assert changed.digest != snapshot.digest
        with pytest.raises(recovery.RecoveryError, match="unverified_statement"):
            verifier.statement(changed, rows, valid, clock=now)
        assert any(d.attempt == second.attempt and d.amount.exposed for d in changed.debits)


@pytest.mark.asyncio
async def test_daily_provider_costs_require_independent_period_and_allocation_proof(
    scene: Scenario,
) -> None:
    from tooling.openai_costs import collect

    from dante.modules.chat.project_statement import Allocation, allocation_digest

    s = scene
    invocation, first = _priced_attempt(s)
    async with s.factory.begin() as db:
        await reconcile(db, s.fence.owner.account, invocation, first)
        snapshot = await recovery.inventory(db)
    end = datetime(2026, 10, 26, tzinfo=UTC)
    start = end - timedelta(days=2)
    rows = (Allocation(snapshot.debits[0].binding, start),)

    def now() -> datetime:
        return datetime.now(UTC)

    def daily(one: int, two: int) -> bytes:
        import json

        return json.dumps(
            {
                "object": "page",
                "has_more": False,
                "data": [
                    {
                        "object": "bucket",
                        "start_time": int(day.timestamp()),
                        "end_time": int(day.timestamp()) + 86400,
                        "results": [
                            {
                                "object": "organization.costs.result",
                                "project_id": "proj_operator",
                                "amount": {"currency": "usd", "value": value},
                            }
                        ],
                    }
                    for day, value in ((start, one), (start + timedelta(days=1), two))
                ],
            }
        ).encode()

    report = collect(
        "proj_operator", start.date(), end.date(), now=now(), fetch=lambda _: daily(1, 2)
    )
    changed = collect(
        "proj_operator", start.date(), end.date(), now=now(), fetch=lambda _: daily(2, 1)
    )
    assert report.amount == changed.amount
    signed = {
        "ref": report.reference,
        "amount": report.amount,
        "unit": "usd_nano",
        "period_start": report.start,
        "period_end": report.end,
        "exhaustive": True,
        "inventory": "home-charges:v5:usd_nano",
        "digest": snapshot.digest,
        "allocations": allocation_digest(rows),
    }
    grant, (valid, wrong_amount, wrong_end) = await _signed(
        Purpose.STATEMENT,
        None,
        None,
        signed,
        {**signed, "amount": report.amount + 1},
        {**signed, "period_end": report.end - 1},
    )
    authority = AccountingAuthority(lambda: grant)
    result = report.compare(
        authority, snapshot, rows, valid, project=grant.audience, source=grant.source, clock=now
    )
    assert result.unattributed == 2_999_999_997
    for observed, payload, project, source in (
        (changed, valid, grant.audience, grant.source),
        (report, wrong_amount, grant.audience, grant.source),
        (report, wrong_end, grant.audience, grant.source),
        (report, valid, uuid7(), grant.source),
        (report, valid, grant.audience, uuid7()),
    ):
        with pytest.raises(recovery.RecoveryError, match="statement_mismatch"):
            observed.compare(
                authority, snapshot, rows, payload, project=project, source=source, clock=now
            )
    with pytest.raises(recovery.RecoveryError, match="unverified_statement"):
        report.compare(
            AccountingAuthority(lambda: None),
            snapshot,
            rows,
            valid,
            project=grant.audience,
            source=grant.source,
            clock=now,
        )
    async with s.factory.begin() as db:
        assert await recovery.inventory(db) == snapshot
