"""Recover an already delivered follow-up on a stale, isolated PostgreSQL copy."""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from fractions import Fraction
from typing import Any
from uuid import UUID, uuid4, uuid7
from zoneinfo import ZoneInfo

import psycopg
import pytest
from psycopg import sql
from sqlalchemy import event as sql_event
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from tests.integration.database.watch_support import Scenario, materialize_routine, owner_scene
from tests.integration.database.watch_support import scene as scene

from dante.modules.chat import move_receipt as receipt
from dante.modules.chat import move_recovery as recovery
from dante.modules.chat.billing import reconcile as settle_charge
from dante.modules.chat.contracts import ChatChange, ChatOutcomeQuery, ChatSend, MovePart
from dante.modules.chat.cost_diagnosis import explain_cost
from dante.modules.chat.history import change, outcome
from dante.modules.chat.move_diagnosis import (
    Display,
    NoticeFact,
    Rendering,
    explain_move_notice,
    inspect_move,
    publication_health,
    publication_report,
)
from dante.modules.chat.service import admit
from dante.modules.chat.service_inventory import snapshot as service_stock
from dante.modules.intelligence.application.exposure import Kind, Proof
from dante.modules.intelligence.application.service_health import Condition, Objective
from dante.modules.intelligence.application.service_inventory import (
    Acceptance,
    Destination,
    Family,
    Outstanding,
)
from dante.modules.intelligence.application.service_report import (
    Exclusion,
    Population,
    Qualification,
    Stage,
)
from dante.modules.temporal.activity_replan_api import (
    ActivityReplanCommand,
    ReplanRow,
    apply_activity_replan_in_session,
)
from dante.modules.temporal.availability import personal_day
from dante.modules.watches.authority import Fence, WorkError
from dante.modules.watches.recovery import Attestation, Continuity
from dante.platform.database.mappings.chat import ChatConversationRow
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Row
from dante.platform.database.runtime import create_database_runtime

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


def _fixed(value: Attestation | None) -> Callable[[], Attestation | None]:
    return lambda: value


@asynccontextmanager
async def _replica(s: Scenario) -> AsyncIterator[tuple[Any, async_sessionmaker[AsyncSession]]]:
    source = s.db
    assert source.name.startswith("dante_test_")
    replica = replace(source, name="dante_test_" + uuid4().hex)
    admin = source.connection_kwargs(source.cluster.admin_user, source.cluster.admin_password)
    admin["dbname"] = "postgres"
    await s.factory.kw["bind"].dispose()
    with psycopg.connect(**admin, autocommit=True) as conn:
        conn.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                sql.Identifier(replica.name), sql.Identifier(source.name)
            )
        )
    restored = create_database_runtime(replica.runtime_settings())
    try:
        yield replica, restored.session_factory
    finally:
        await restored.dispose()
        with psycopg.connect(**admin, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(replica.name)))


@asynccontextmanager
async def _operator(database: Any) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        database.sqlalchemy_url(database.cluster.admin_user, database.cluster.admin_password)
    )
    try:
        yield async_sessionmaker(engine)
    finally:
        await engine.dispose()


async def _move(s: Scenario) -> ChatSend:
    day = datetime.now(UTC).date() + timedelta(days=18)
    await materialize_routine(s, day, "Ceramica", s.ctx.effective_zone_id)
    turn = s.origin.turn
    for question in (
        f"Sposta solo Ceramica del {day} alle 13:15. Mandami una notifica",
        "Confermo",
    ):
        message = ChatSend(id=s.chat, request=uuid7(), head=turn, parent=turn, question=question)
        async with s.factory.begin() as db:
            accepted, job = await admit(
                db, s.ctx.principal, message, 3600, identity=s.ctx, notices_available=True
            )
            assert job is None
            assert accepted.turn
            turn = accepted.turn
    assert accepted.timeline_changed
    return message


async def test_manual_revision_keeps_original_commit_and_does_not_create_new_chat_effect(
    scene: Scenario,
) -> None:
    s = scene
    approval = await _move(s)
    zone = ZoneInfo(s.ctx.effective_zone_id)
    async with s.factory.begin() as db:
        initial = (await db.scalars(select(Row))).one()
        day = initial.starts_at.astimezone(zone).date()
        timeline = await personal_day(db, s.ctx, day)
        assert timeline
        (instance,) = timeline.occupied
        assert instance.state == initial.result_state
        assert initial.starts_at.astimezone(zone).time() == time(13, 15)
        historical = receipt.CommittedMove.from_receipt(initial)
    start = datetime.combine(day, time(16, 25))
    async with s.factory.begin() as db:
        await apply_activity_replan_in_session(
            db,
            actor=s.ctx.self_person_ref,
            activity_ref=instance.subject,
            body=ActivityReplanCommand(
                operation_id=f"editor:{uuid7()}",
                envelope=ReplanRow(
                    schedule_ref=instance.schedule,
                    expected_material_state_ref=instance.state,
                    starts_local_at=start,
                    ends_local_at=start + timedelta(minutes=70),
                ),
            ),
        )
    (published,) = await receipt.recover(s.factory, s.ctx, 3600)
    async with s.factory.begin() as db:
        verified = (await db.scalars(select(Row))).one()
        assert receipt.CommittedMove.from_receipt(verified) == historical
        (card,) = await receipt.cards(db, s.ctx, 3600)
        assert card.ref == published.card
        assert card.starts == verified.starts_at
        assert card.starts.astimezone(zone).time() == time(13, 15)
        query = ChatOutcomeQuery(id=s.chat, request=approval.request, include_current=True)
        (part,) = (await outcome(db, historical.account, query, person=historical.person)).parts
        assert isinstance(part, MovePart)
        assert part.current
        assert part.current.start.astimezone(zone).replace(tzinfo=None) == start
        assert part.current.end - part.current.start == timedelta(minutes=70)
        plain = query.model_copy(update={"include_current": False})
        (prior,) = (await outcome(db, historical.account, plain, person=historical.person)).parts
        assert prior == part.model_copy(update={"current": None})


@pytest.mark.parametrize("already_published", [False, True])
async def test_recover_original_card_and_first_open_without_dispatch(
    scene: Scenario, already_published: bool
) -> None:
    s = scene
    await _move(s)
    origin = recovery.Channel(s.fence.owner, uuid7(), 4, 11)
    if already_published:
        assert len(await receipt.recover(s.factory, s.ctx, 3600)) == 1
    async with _replica(s) as (replica, runtime):
        if not already_published:
            assert len(await receipt.recover(s.factory, s.ctx, 3600)) == 1
        async with s.factory.begin() as db:
            (card,) = await receipt.cards(db, s.ctx, 3600)
            (opened,) = await receipt.cards(db, s.ctx, 3600, open_ref=card.ref)
            assert opened.opened
        async with _operator(s.db) as source, source.begin() as db:
            final = await recovery.inventory(db, origin)
        grant = Fence(origin.owner, uuid7(), 5, 12, datetime.now(UTC) + timedelta(minutes=5))
        coverage = Continuity(grant, True, True, True, True, False)
        witness = Attestation(final.digest, coverage)
        async with runtime.begin() as db:
            with pytest.raises(WorkError, match="operator_required"):
                await recovery.inventory(db, origin)
        async with _operator(replica) as operator:
            # Even an operator must not proceed while the old publisher holds a write lock.
            async with operator.begin() as contender:
                await contender.execute(
                    text("LOCK TABLE dante.plan_move_receipt IN ROW EXCLUSIVE MODE")
                )
                with pytest.raises(DBAPIError) as busy:
                    async with operator.begin() as db:
                        await recovery.reconcile(db, origin, final, lambda: witness)
                assert getattr(busy.value.orig, "sqlstate", None) == "55P03"
            async with operator.begin() as db:
                stale = await recovery.inventory(db, origin)
                assert stale != final
                assert stale.entries[0].opened is None
                assert stale.entries[0].card == (card.ref if already_published else None)
                for invalid in (
                    None,
                    replace(witness, digest=stale.digest),
                    replace(witness, continuity=replace(coverage, outputs_complete=False)),
                    replace(witness, continuity=replace(coverage, primary_exclusive=False)),
                    replace(
                        witness,
                        continuity=replace(
                            coverage, grant=replace(grant, valid_until=datetime.now(UTC))
                        ),
                    ),
                    replace(
                        witness,
                        continuity=replace(coverage, grant=replace(grant, history=origin.history)),
                    ),
                ):
                    with pytest.raises(WorkError, match="unproven_history"):
                        await recovery.reconcile(db, origin, final, _fixed(invalid))
                for mismatch in (
                    replace(origin, epoch=3),
                    replace(origin, history=uuid7()),
                    replace(origin, generation=12),
                    replace(origin, owner=replace(origin.owner, person=uuid7())),
                ):
                    with pytest.raises(WorkError, match="divergent_history"):
                        await recovery.reconcile(db, mismatch, final, lambda: witness)
                entry = final.entries[0]
                for bad in (
                    (),
                    (entry, entry),
                    (replace(entry, binding="0" * 64),),
                    (replace(entry, operation="other"),),
                ):
                    divergent = replace(final, entries=bad)
                    with pytest.raises(
                        WorkError, match=r"native_recovery_required|divergent_history"
                    ):
                        await recovery.reconcile(
                            db,
                            origin,
                            divergent,
                            _fixed(replace(witness, digest=divergent.digest)),
                        )
                # Revocation after the update rolls back only the recovery savepoint.
                proof = iter((witness, witness, None))
                with pytest.raises(WorkError, match="unproven_history"):
                    await recovery.reconcile(db, origin, final, lambda: next(proof))
                assert await recovery.inventory(db, origin) == stale
            async with operator.begin() as db:
                assert await recovery.reconcile(db, origin, final, lambda: witness) == 1
            async with operator.begin() as db:
                assert await recovery.reconcile(db, origin, final, lambda: witness) == 0
                for conflict in (
                    replace(entry, card=uuid7()),
                    replace(entry, opened=None),
                    replace(entry, opened=opened.opened + timedelta(seconds=1)),
                    stale.entries[0],
                ):
                    regressed = replace(final, entries=(conflict,))
                    with pytest.raises(WorkError, match="divergent_history"):
                        await recovery.reconcile(
                            db,
                            origin,
                            regressed,
                            _fixed(replace(witness, digest=regressed.digest)),
                        )
                assert await recovery.inventory(db, origin) == final
        assert not await receipt.recover(runtime, s.ctx, 3600)
        async with runtime.begin() as db:
            assert await receipt.cards(db, s.ctx, 3600) == (opened,)
            assert await receipt.unread(db, s.ctx, 3600) == 0
            assert len((await db.scalars(select(Row))).all()) == 1


async def test_display_replays_and_late_cost_never_recount_a_native_move(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = scene
    await _move(s)
    account, person = s.fence.owner.key
    (notice,) = await receipt.recover(s.factory, s.ctx, 3600)
    assert notice.card
    turn = UUID(notice.operation.split(":", 1)[1])
    event = Display(account, person, notice.card, uuid7(), uuid7())
    other = replace(event, event=uuid7())
    async with s.factory.begin() as db:
        initial = await inspect_move(db, s.ctx, 3600, turn)
        assert initial
        assert initial.rendering == Rendering.UNKNOWN
        assert initial.counts == Population(1, 0, 0)
        assert initial.delivery.opened is None
        assert initial.decision.placement == notice.result
        for field in ("account", "person", "card"):
            unrelated = replace(event, **{field: uuid7()})
            assert await inspect_move(db, s.ctx, 3600, turn, (unrelated,)) == initial
        replay = await inspect_move(db, s.ctx, 3600, turn, (event, event))
        assert replay
        assert replay.rendering == Rendering.OBSERVED
        assert replay.counts.reads == 1
        distinct = await inspect_move(
            db, s.ctx, 3600, turn, (event, replace(other, surface=uuid7()))
        )
        assert distinct
        assert distinct.rendering == Rendering.DISTINCT_SURFACES
        with pytest.raises(ValueError, match="conflicting_display"):
            await inspect_move(db, s.ctx, 3600, turn, (event, replace(event, surface=uuid7())))
    async with owner_scene(s.db, monkeypatch) as stranger, stranger.factory.begin() as db:
        assert await inspect_move(db, stranger.ctx, 3600, turn, (event, other)) is None
        assert await explain_cost(db, stranger.ctx, 3600, turn) is None

    # Synthetic accounting boundary only. No provider request, no change to e1/e2.
    attempt, invocation = uuid7(), uuid7()
    with s.admin() as conn:
        conn.execute("UPDATE dante.chat_turn SET charge=17,reserved=17 WHERE turn_ref=%s", (turn,))
        conn.execute(
            """INSERT INTO dante.chat_attempt
            (attempt_ref,turn_ref,invocation_ref,ordinal,policy,strategy,route,model,tariff,reserved,created_at,outcome,charge,finished_at)
            VALUES (%s,%s,%s,1,'synthetic','test',repeat('a',64),'fixture','units',17,now(),'unknown',17,now())""",
            (attempt, turn, invocation),
        )
    partial = Proof("owner", str(account), str(uuid7()), attempt, Kind.PARTIAL, 4)
    final = replace(partial, kind=Kind.FINAL, ref=str(uuid7()))
    async with s.factory.begin() as db:
        assert await settle_charge(db, account, invocation, partial) == 17
    async with s.factory.begin() as support:
        earlier = await inspect_move(support, s.ctx, 3600, turn, (event, other, event))
        assert earlier
        cost = await explain_cost(support, s.ctx, 3600, turn)
        assert cost is not None
        assert cost.nano_usd == earlier.billing.balance
        assert cost.pricing == (None,)
        assert cost.unresolved
        assert (cost.invocations, cost.attempts) == (1, 1)
        assert await explain_cost(support, s.ctx, 3600, attempt) is None
        assert await explain_cost(support, s.ctx, 3600, invocation) is None
        assert earlier.billing.balance.confirmed == 4
        assert earlier.billing.balance.exposed == 13
        held_stock = await service_stock(
            support,
            s.ctx,
            3600,
            window=timedelta(days=1),
            age_limit=timedelta(days=1),
            complete=True,
            heartbeat=True,
        )
        assert held_stock
        assert held_stock.inventory.outstanding == ((Family.TURN, Outstanding.UNSETTLED, False, 1),)
        assert held_stock.inventory.attempts == ((Destination.MODEL, Acceptance.UNCERTAIN, 1),)
        assert str(attempt) not in repr(held_stock)
        assert earlier.rendering == Rendering.REPEATED_ON_SURFACE
        assert earlier.counts == Population(1, 1, 2)
    async with s.factory.begin() as db:
        assert await settle_charge(db, account, invocation, final) == 4
        assert await settle_charge(db, account, invocation, final) == 4
    async with s.factory.begin() as db:
        later = await inspect_move(db, s.ctx, 3600, turn, (other, event))
        assert later
        assert later.billing.attempts == (attempt,)
        assert later.billing.balance.confirmed == 4
        assert later.billing.balance.exposed == 0
        settled_stock = await service_stock(
            db,
            s.ctx,
            3600,
            window=timedelta(days=1),
            age_limit=timedelta(days=1),
            complete=True,
            heartbeat=True,
        )
        assert settled_stock
        assert not settled_stock.inventory.outstanding
        assert settled_stock.inventory.attempts == held_stock.inventory.attempts
        refreshed = await explain_cost(db, s.ctx, 3600, turn)
        assert refreshed == replace(cost, nano_usd=later.billing.balance)
        assert later == replace(earlier, billing=later.billing)
        assert later.delivery == initial.delivery
        assert later.decision == initial.decision
        assert await receipt.unread(db, s.ctx, 3600) == 1
    assert not await receipt.recover(s.factory, s.ctx, 3600)
    async with s.factory.begin() as db:
        chat = await db.get(ChatConversationRow, later.billing.chat)
        assert chat
        await change(
            db, account, ChatChange(id=s.chat, action="delete", revision=chat.revision, turn=turn)
        )
    async with s.factory.begin() as db:
        assert await inspect_move(db, s.ctx, 3600, turn, (event, other)) is None
        assert await explain_cost(db, s.ctx, 3600, turn) is None
        assert await receipt.unread(db, s.ctx, 3600) == 1


async def _historical_receipts(s: Scenario, start: datetime, end: datetime) -> None:
    hour = timedelta(hours=1)
    async with s.factory.begin() as db:
        # Seed historical technical receipts only. No planner, scheduler or issuer.
        for plan in (True, False):
            for state in ("PUBLISHED", "EXPIRED", "WITHDRAWN", "PENDING", "outside"):
                proposal = uuid7()
                due = end if state == "outside" else start
                db.add(
                    Row(
                        account_ref=s.fence.owner.account,
                        self_person_ref=s.fence.owner.person,
                        operation_id=f"plan:{proposal}" if plan else f"chat:{uuid7()}",
                        native_operation=f"b12c-confirm:{uuid7()}" if plan else f"replan:{uuid7()}",
                        proposal_ref=proposal,
                        intent_fingerprint="a" * 64,
                        schedule_ref=uuid7(),
                        occurrence_ref=None if plan else uuid7(),
                        prior_state=uuid7(),
                        result_state=uuid7(),
                        starts_at=due,
                        ends_at=due + hour,
                        zone_id="UTC",
                        committed_at=due - 3 * hour,
                        notice_state="PENDING" if state == "outside" else state,
                        due_before=due,
                        card_ref=uuid7() if state == "PUBLISHED" else None,
                        published_at=due - hour if state == "PUBLISHED" else None,
                        opened_at=due + hour if plan and state == "PUBLISHED" else None,
                    )
                )


async def test_publication_denominator_includes_both_families_once_and_excludes_prior_stop(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = scene
    start = datetime(2025, 5, 12, 10, tzinfo=UTC)
    end = start + timedelta(days=1)
    await _historical_receipts(s, start, end)
    async with s.factory.begin() as db:
        measured = await publication_report(
            db, s.ctx, 3600, start=start, end=end, complete=True, heartbeat=False
        )
        assert measured
        assert measured.check_telemetry
        assert measured.status == Qualification.MEASURED
        assert (
            measured.due,
            measured.timely,
            measured.late,
            measured.missed,
            measured.unknown,
        ) == (6, 2, 0, 2, 2)
        assert measured.bounds == (Fraction(1, 3), Fraction(2, 3))
        assert measured.excluded == ((Exclusion.STOPPED, 2),)
        missing = await publication_report(
            db, s.ctx, 3600, start=start, end=end, complete=False, heartbeat=True
        )
        assert missing
        assert missing.bounds is None
        assert missing.status == Qualification.INCOMPLETE
        assert await receipt.unread(db, s.ctx, 3600) == 1
    async with owner_scene(s.db, monkeypatch) as stranger, stranger.factory.begin() as db:
        empty = await publication_report(
            db, stranger.ctx, 3600, start=start, end=end, complete=True, heartbeat=True
        )
        assert empty
        assert empty.status == Qualification.NOT_APPLICABLE
        assert not empty.due
        assert not empty.check_telemetry


async def test_mixed_panel_recovers_proven_terminal_dispositions_atomically(
    scene: Scenario,
) -> None:
    s = scene
    start = datetime(2026, 1, 1, tzinfo=UTC)
    await _historical_receipts(s, start, start + timedelta(days=1))
    origin = recovery.Channel(s.fence.owner, uuid7(), 2, 3)
    grant = Fence(origin.owner, uuid7(), 3, 4, datetime.now(UTC) + timedelta(minutes=5))
    async with _operator(s.db) as source, source.begin() as db:
        final = await recovery.inventory(db, origin)
    from tooling.receipt_partition import capture

    account, person = origin.owner.account, origin.owner.person
    canonical = await capture(s.factory, account, person)
    assert canonical.count == len(final.entries) == 10
    assert canonical.minimum_reader == 2
    witness = Attestation(final.digest, Continuity(grant, True, True, True, True, False))
    async with _replica(s) as (replica, _runtime), _operator(replica) as operator:
        assert await capture(_runtime, account, person) == canonical
        # Simulate the earlier delivery cut on this throwaway clone only.
        async with operator.begin() as db:
            await db.execute(
                text("""UPDATE dante.plan_move_receipt
                SET notice_state='PENDING',card_ref=NULL,published_at=NULL,opened_at=NULL
                WHERE notice_state IN ('PUBLISHED','EXPIRED','WITHDRAWN')""")
            )
        async with operator.begin() as db:
            pending = await recovery.inventory(db, origin)
            assert all(item.state == "PENDING" for item in pending.entries)
        stale = await capture(_runtime, account, person)
        assert stale.count == canonical.count
        assert stale.manifest != canonical.manifest
        async with operator.begin() as db:
            assert await recovery.reconcile(db, origin, final, _fixed(witness)) == 6
            await db.rollback()
        async with operator.begin() as db:
            assert await recovery.inventory(db, origin) == pending
            assert await recovery.reconcile(db, origin, final, _fixed(witness)) == 6
        assert await capture(_runtime, account, person) == canonical
        async with operator.begin() as db:
            assert await recovery.inventory(db, origin) == final
            assert await recovery.reconcile(db, origin, final, _fixed(witness)) == 0
            with pytest.raises(WorkError, match="divergent_history"):
                await recovery.reconcile(
                    db, origin, pending, _fixed(replace(witness, digest=pending.digest))
                )


@pytest.mark.parametrize("cancel_first", [False, True])
async def test_resident_loss_does_not_reopen_committed_move_or_duplicate_notice(
    scene: Scenario, cancel_first: bool
) -> None:
    from dante.modules.intelligence.application.capacity import Admission as Claim
    from dante.modules.intelligence.application.capacity import (
        Capacity,
        Demand,
        Resident,
        Schedule,
        Slots,
    )

    s = scene
    approval = await _move(s)
    async with s.factory.begin() as db:
        initial = (await db.scalars(select(Row))).one()
        committed = receipt.CommittedMove.from_receipt(initial)
    now = datetime.now(UTC)
    terms = Schedule(now + timedelta(minutes=1), timedelta(), timedelta(), timedelta())
    pool = Slots(Capacity(3, 1, 0, 2, 2, 128, 256, 32))
    local = Resident(pool, ready=True)
    job = Demand(uuid7(), s.fence.owner.account, terms, 0, 120, 16)
    peer = replace(job, attempt=uuid7())
    for item in (job, peer):
        assert local.admit(item, now) is Claim.ACQUIRED
    if cancel_first:
        assert local.cancel(job)
    local.isolate()
    assert local.cancel(job)
    assert not local.release(job, confirmed=False)
    assert not local.permitted(peer, now)
    # A separate consumer may finish the independently authorized receipt.
    (published,) = await receipt.recover(s.factory, s.ctx, 3600)
    async with s.factory.begin() as db:
        replay, work = await admit(
            db, s.ctx.principal, approval, 3600, identity=s.ctx, notices_available=True
        )
        assert replay.turn
        assert work is None
    async with s.factory.begin() as db:
        row = (await db.scalars(select(Row))).one()
        assert receipt.CommittedMove.from_receipt(row) == committed
        (card,) = await receipt.cards(db, s.ctx, 3600)
        assert card.ref == published.card
        timeline = await personal_day(
            db, s.ctx, row.starts_at.astimezone(ZoneInfo(s.ctx.effective_zone_id)).date()
        )
        assert timeline
        (occupied,) = timeline.occupied
        assert occupied.state == row.result_state
    assert local.release(peer, confirmed=True)
    assert local.release(job, confirmed=True)
    assert not local.ready


async def test_explanation_rechecks_the_receipt_and_rejects_stronger_or_incomplete_claims(
    scene: Scenario,
) -> None:
    s = scene
    await _move(s)
    async with s.factory.begin() as db:
        native = (await db.scalars(select(Row))).one()
        turn = UUID(native.operation_id.removeprefix("chat:"))
        assert native.notice_state == "PENDING"
        for claim in NoticeFact:
            assert await explain_move_notice(db, s.ctx, 3600, turn, proposed=(claim,)) == (
                NoticeFact.ACCEPTED,
            )
        assert not await receipt.cards(db, s.ctx, 3600)
    (notice,) = await receipt.recover(s.factory, s.ctx, 3600)
    assert notice.card
    shown = Display(*s.fence.owner.key, notice.card, uuid7(), uuid7())
    canonical = (NoticeFact.IN_PANEL, NoticeFact.VISIBILITY_UNKNOWN)
    reversed_order = canonical[::-1]
    async with s.factory.begin() as db:
        assert (
            await explain_move_notice(db, s.ctx, 3600, turn, proposed=reversed_order)
            == reversed_order
        )
        for invalid in (
            "delivered",
            ("in_panel", "visibility_unknown"),
            (NoticeFact.IN_PANEL,),
            (NoticeFact.IN_PANEL, NoticeFact.IN_PANEL),
            (NoticeFact.IN_PANEL, NoticeFact.DELIVERED),
            (NoticeFact.IN_PANEL, NoticeFact.OPENED),
            (NoticeFact.DISPLAY_OBSERVED, NoticeFact.IN_PANEL),
            (*canonical, "private"),
        ):
            assert await explain_move_notice(db, s.ctx, 3600, turn, proposed=invalid) == canonical
        assert (
            await explain_move_notice(db, s.ctx, 3600, turn, (replace(shown, card=uuid7()),))
            == canonical
        )
        assert await explain_move_notice(
            db, s.ctx, 3600, turn, (shown,), proposed=reversed_order
        ) == (
            NoticeFact.IN_PANEL,
            NoticeFact.DISPLAY_OBSERVED,
        )
        assert await receipt.unread(db, s.ctx, 3600) == 1
        await receipt.cards(db, s.ctx, 3600, open_ref=notice.card)
        assert await explain_move_notice(db, s.ctx, 3600, turn, proposed=reversed_order) == (
            NoticeFact.IN_PANEL,
            NoticeFact.OPENED,
        )
    assert not await receipt.recover(s.factory, s.ctx, 3600)


async def test_retired_chat_leaves_only_the_authorized_card_without_reading_the_turn(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = scene
    await _move(s)
    (notice,) = await receipt.recover(s.factory, s.ctx, 3600)
    assert notice.card
    turn = UUID(notice.operation.removeprefix("chat:"))
    async with s.factory.begin() as db:
        (before,) = await receipt.cards(db, s.ctx, 3600)
        active = await inspect_move(db, s.ctx, 3600, turn)
        assert active
        chat = await db.get(ChatConversationRow, active.billing.chat)
        assert chat
        await change(
            db,
            s.fence.owner.account,
            ChatChange(id=s.chat, action="delete", revision=chat.revision, turn=turn),
        )
    async with owner_scene(s.db, monkeypatch) as stranger, stranger.factory.begin() as db:
        assert not await receipt.cards(db, stranger.ctx, 3600, open_ref=notice.card)
        assert await explain_move_notice(db, stranger.ctx, 3600, turn) is None
    async with s.factory.begin() as db:
        assert (
            await explain_move_notice(db, s.ctx, 3600, turn, proposed=(NoticeFact.IN_PANEL,))
            is None
        )
        connection = (await db.connection()).sync_connection
        reads: list[str] = []

        def capture(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
            if statement.lstrip().upper().startswith("SELECT"):
                reads.append(statement.lower())

        sql_event.listen(connection, "before_cursor_execute", capture)
        try:
            assert await receipt.cards(db, s.ctx, 3600) == (before,)
            assert await receipt.cards(db, s.ctx, 3600, before=notice.card) == ()
            (opened,) = await receipt.cards(db, s.ctx, 3600, open_ref=notice.card)
            assert opened.opened
            assert opened == replace(before, opened=opened.opened)
            assert await receipt.cards(db, s.ctx, 3600, open_ref=notice.card) == (opened,)
        finally:
            sql_event.remove(connection, "before_cursor_execute", capture)
        assert not any("chat_turn" in sql or "chat_conversation" in sql for sql in reads)
        projections = [sql.split("from")[0] for sql in reads if "plan_move_receipt" in sql]
        assert len(projections) == 4
        for projection in projections:
            assert projection.count("plan_move_receipt.") == 5
            assert "operation_id" not in projection
            assert "occurrence_ref" not in projection
        assert await receipt.unread(db, s.ctx, 3600) == 0
    assert not await receipt.recover(s.factory, s.ctx, 3600)


async def test_publication_health_uses_one_owner_snapshot_without_certifying_visibility(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = scene
    start = datetime(2025, 5, 12, 10, tzinfo=UTC)
    hour = timedelta(hours=1)
    end = start + 24 * hour
    await _historical_receipts(s, start, end)
    await _historical_receipts(s, end - hour, end)
    policy = Objective(Stage.PUBLICATION, Fraction(9, 10), Fraction(3), 24 * hour, hour, 5, 2, hour)
    calls: list[str] = []
    async with s.factory.begin() as db:

        def count_receipts(*args: object) -> None:
            statement = str(args[2])
            if "plan_move_receipt" in statement:
                calls.append(statement)

        connection = (await db.connection()).sync_connection
        sql_event.listen(connection, "before_cursor_execute", count_receipts)
        try:
            result = await publication_health(
                db,
                s.ctx,
                3600,
                policy=policy,
                end=end,
                complete=True,
                heartbeat=True,
                notification_probe=False,
            )
        finally:
            sql_event.remove(connection, "before_cursor_execute", count_receipts)
        assert len(calls) == 1
        calls.clear()
        sql_event.listen(connection, "before_cursor_execute", count_receipts)
        try:
            owner_stock = await service_stock(
                db, s.ctx, 3600, window=hour, age_limit=hour, complete=True, heartbeat=False
            )
        finally:
            sql_event.remove(connection, "before_cursor_execute", count_receipts)
        assert owner_stock
        assert owner_stock.inventory.check_observer
        assert owner_stock.inventory.outstanding == ((Family.NOTICE, Outstanding.EFFECT, True, 8),)
        assert len(calls) == 1
        assert all(
            field not in calls[0]
            for field in ("question", "answer", "card_ref", "quotation", "title")
        )
        assert result
        assert result.service is Condition.BREACH
        assert result.notification is Condition.BREACH
        assert result.windows.initial is None
        assert result.windows.oldest_unresolved == start
        total, short = result.windows.revised, result.windows.recent
        assert total.as_of == short.as_of
        assert (total.due, total.timely, total.missed, total.unknown) == (12, 4, 4, 4)
        assert (short.due, short.timely, short.missed, short.unknown) == (6, 2, 2, 2)
        assert result.long_burn == result.short_burn == (Fraction(10, 3), Fraction(20, 3))
        assert await receipt.unread(db, s.ctx, 3600) == 2
        with pytest.raises(ValueError, match="invalid_publication_objective"):
            await publication_health(
                db,
                s.ctx,
                3600,
                policy=replace(policy, stage=Stage.VISIBILITY),
                end=end,
                complete=True,
                heartbeat=True,
                notification_probe=True,
            )
    async with owner_scene(s.db, monkeypatch) as stranger, stranger.factory.begin() as db:
        empty = await publication_health(
            db,
            stranger.ctx,
            3600,
            policy=policy,
            end=end,
            complete=True,
            heartbeat=False,
            notification_probe=True,
        )
        assert empty
        assert empty.service is Condition.UNCERTAIN
        assert empty.windows.revised.status is Qualification.NOT_APPLICABLE
        assert empty.windows.oldest_unresolved is None
        isolated = await service_stock(
            db, stranger.ctx, 3600, window=hour, age_limit=hour, complete=False, heartbeat=True
        )
        assert isolated
        assert not isolated.inventory.complete
        assert not isolated.inventory.outstanding


@pytest.mark.parametrize("stage", ["publication", "badge", "opening"])
async def test_move_notice_session_must_survive_the_last_statement(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    from dante.modules.chat import access
    from dante.platform.http.problem import ProblemError

    s = scene
    await _move(s)
    async with s.factory.begin() as db:
        operation = (await db.execute(select(Row.operation_id))).scalar_one()
    if stage != "publication":
        (evidence,) = await receipt.recover(s.factory, s.ctx, 3600)
        assert evidence.card

    instant = datetime.now(UTC)
    expired = False

    class Clock:
        @staticmethod
        def now(tz: Any) -> datetime:
            return (instant + timedelta(hours=int(expired))).astimezone(tz)

    def advance(_conn: object, _cursor: object, statement: str, *args: object) -> None:
        nonlocal expired
        sql = " ".join(statement.lower().split())
        expected = (
            "from dante.plan_move_receipt" if stage == "badge" else "update dante.plan_move_receipt"
        )
        if expected in sql:
            expired = True

    async def perform() -> None:
        async with s.factory.begin() as db:
            if stage == "publication":
                await receipt.settle(db, s.ctx, 3600, operation)
            elif stage == "badge":
                await receipt.unread(db, s.ctx, 3600)
            else:
                await receipt.cards(db, s.ctx, 3600, open_ref=evidence.card)

    engine = s.factory.kw["bind"].sync_engine
    with monkeypatch.context() as patch:
        patch.setattr(access, "datetime", Clock)
        sql_event.listen(engine, "after_cursor_execute", advance)
        try:
            with pytest.raises(ProblemError) as error:
                await perform()
            assert error.value.status == 403
            assert expired
        finally:
            sql_event.remove(engine, "after_cursor_execute", advance)
    async with s.factory.begin() as db:
        (state, opened) = (await db.execute(select(Row.notice_state, Row.opened_at))).one()
        assert state == ("PENDING" if stage == "publication" else "PUBLISHED")
        assert opened is None
        published = await receipt.settle(db, s.ctx, 3600, operation)
        assert published.card
        assert await receipt.unread(db, s.ctx, 3600) == 1
        (card,) = await receipt.cards(db, s.ctx, 3600, open_ref=published.card)
        assert card.opened is not None
    async with s.factory.begin() as db:
        assert await receipt.unread(db, s.ctx, 3600) == 0
        assert await receipt.cards(db, s.ctx, 3600) == (card,)


async def test_mixed_receipt_cutover_rechecks_batches_and_fences_old_reader(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Source and destination are independent reads. Operator positions are synthetic."""
    import json

    from tooling import transition_review as tr
    from tooling.receipt_partition import capture, census

    s = scene
    start = datetime(2026, 1, 1, tzinfo=UTC)
    account, person = s.fence.owner.account, s.fence.owner.person
    await _historical_receipts(s, start, start + timedelta(days=1))
    # Cross the stream's fetch boundary using application credentials.
    async with s.factory.begin() as db:
        await db.execute(
            text("""
            INSERT INTO dante.plan_move_receipt
            (account_ref, self_person_ref, operation_id, native_operation, proposal_ref,
             intent_fingerprint, occurrence_ref, schedule_ref, prior_state, result_state,
             starts_at, ends_at, zone_id, committed_at, notice_state)
            SELECT account_ref, self_person_ref, 'chat:'||uuidv7(), 'replan:'||uuidv7(),
                   uuidv7(),intent_fingerprint,uuidv7(),uuidv7(),uuidv7(),uuidv7(),
                   starts_at,ends_at,zone_id,committed_at,'NONE'
            FROM dante.plan_move_receipt CROSS JOIN generate_series(1,270)
            WHERE occurrence_ref IS NOT NULL AND notice_state='EXPIRED'
        """)
        )
    original, due = await census(s.factory, account, person)
    assert len(due) == 4
    assert sorted(n.dependency.minimum_reader for n in due) == [1, 1, 2, 2]
    assert str(account) not in repr(due)
    assert str(person) not in repr(due)
    assert original.count == 280
    assert original.minimum_reader == 2
    async with owner_scene(s.db, monkeypatch) as other:
        foreign = await capture(other.factory, other.fence.owner.account, other.fence.owner.person)
        assert foreign.partition != original.partition
        assert not foreign.count
    writer, reader, format_ref = "1" * 64, "2" * 64, "3" * 64
    deps: dict[str, list[dict[str, Any]]] = {family: [] for family in tr.FAMILIES}
    for family, key in (("producers", writer), ("consumers", reader)):
        deps[family].append({"identity": key, "minimum_reader": 1})
    link = {"producer": writer, "consumer": reader, "contract": format_ref}
    proof = "4" * 64
    cut = {
        "owner": original.partition,
        "release": "5" * 64,
        "generation": 3,
        "frontier": 90,
        "observed_at": 30,
        "expires_at": 100,
        "previous_reader": 1,
    }
    commitments: list[dict[str, Any]] = []
    source = {
        "commitments": commitments,
        "cut": cut,
        "first_incompatible_write": None,
        "expected": deps,
        "links": [link],
        "interfaces": [{"contract": format_ref, "producers": [writer], "consumers": [reader]}],
        "partitions": [original.model_dump()],
    }

    def compare(observed: tr.Partition) -> tr.Review:
        actual: dict[str, list[dict[str, Any]]] = {
            family: [dict(row, state="drained", proof=proof) for row in rows]
            for family, rows in deps.items()
        }
        target = {
            "cut": cut,
            "first_incompatible_write": None,
            "actual": actual,
            "continuations": [
                dict(row, action="follow_up_only", proof=proof) for row in commitments
            ],
            "compatibility": [
                dict(
                    link,
                    proof=proof,
                    meaning_preserved=True,
                    conditions_preserved=True,
                    cardinality_preserved=True,
                    round_trip_preserved=True,
                )
            ],
            "actions_fenced": 40,
            "writers_drained": 45,
            "credentials_retired": 50,
            "destinations_closed": 55,
            "previous_constraints_preserved": True,
            "recovery_proof": proof,
            "partitions": [dict(observed.model_dump(), verified_at=60, proof=proof)],
        }
        for index, row in enumerate(actual["active"], start=1):
            row.update(state="transferred", target=f"{index:064x}", reader=2)
        return tr.review(
            json.dumps(source).encode(), json.dumps(target).encode(), now=80, receipts=True
        )

    assert compare(foreign) == tr.HOLD
    observed = await capture(s.factory, account, person)
    assert compare(observed) == tr.HOLD
    deps["active"] = [n.dependency.model_dump() for n in due]
    commitments.extend(n.commitment.model_dump() for n in due)
    assert compare(observed) == tr.Review(response="forward_only", retirement="reader_review")
    omitted = commitments.pop()
    last = deps["active"].pop()
    without_notice = compare(observed)
    assert without_notice == tr.HOLD
    commitments.append(dict(omitted, binding="0" * 64))
    deps["active"].append(last)
    assert compare(observed) == tr.HOLD
    commitments[-1] = omitted
    assert compare(observed).response == "forward_only"
    async with s.factory.begin() as db:
        await db.execute(
            text("""
            UPDATE dante.plan_move_receipt SET notice_state='WITHDRAWN'
            WHERE account_ref=:account AND self_person_ref=:person
              AND notice_state='PENDING' AND occurrence_ref IS NULL
        """),
            {"account": account, "person": person},
        )
    corrected = await capture(s.factory, account, person)
    assert corrected.count == original.count
    assert compare(corrected) == tr.HOLD


async def test_cutover_reads_every_receipt_partition_from_independent_databases(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Paired reads are real. The owner supplies the synthetic frontier and reader matrix."""
    import json
    from types import SimpleNamespace

    from tooling import receipt_partition as receipts
    from tooling import transition_review as tr

    s = scene
    start = datetime(2026, 1, 1, tzinfo=UTC)
    await _historical_receipts(s, start, start + timedelta(days=1))
    primary = s.fence.owner.account, s.fence.owner.person
    async with owner_scene(s.db, monkeypatch) as other:
        second = other.fence.owner.account, other.fence.owner.person
    subjects = frozenset({primary, second})
    original, due = await receipts.census(s.factory, *primary)
    empty = await receipts.capture(s.factory, *second)
    assert len(due) == 4
    assert empty.count == 0
    cut = {
        "owner": "1" * 64,
        "release": "2" * 64,
        "generation": 3,
        "frontier": 80,
        "observed_at": 100,
        "expires_at": 200,
        "previous_reader": 1,
    }
    writer, reader, contract, proof = ("3" * 64, "4" * 64, "5" * 64, "6" * 64)
    expected: dict[str, list[dict[str, Any]]] = {family: [] for family in tr.FAMILIES}
    expected["producers"] = [{"identity": writer, "minimum_reader": 1}]
    expected["consumers"] = [{"identity": reader, "minimum_reader": 2}]
    expected["active"] = [notice.dependency.model_dump() for notice in due]
    actual = {
        k: [dict(item, state="drained", proof=proof) for item in rows]
        for k, rows in expected.items()
    }
    for item in actual["active"]:
        item.update(state="transferred", target="7" * 64, reader=2)
    commitments = [n.commitment.model_dump() for n in due]
    link = {"producer": writer, "consumer": reader, "contract": contract}
    parts = [original.model_dump(), empty.model_dump()]
    inventory = {
        "cut": cut,
        "first_incompatible_write": None,
        "expected": expected,
        "commitments": commitments,
        "interfaces": [{"contract": contract, "producers": [writer], "consumers": [reader]}],
        "links": [link],
        "partitions": parts,
    }
    evidence: dict[str, Any] = {
        "cut": cut,
        "first_incompatible_write": None,
        "actual": actual,
        "actions_fenced": 40,
        "writers_drained": 45,
        "credentials_retired": 50,
        "destinations_closed": 55,
        "previous_constraints_preserved": True,
        "recovery_proof": proof,
        "continuations": [
            dict(c, action="follow_up_only", proof=proof) for c in reversed(commitments)
        ],
        "compatibility": [
            dict(
                link,
                proof=proof,
                meaning_preserved=True,
                conditions_preserved=True,
                cardinality_preserved=True,
                round_trip_preserved=True,
            )
        ],
        "partitions": [dict(p, verified_at=60, proof=proof) for p in reversed(parts)],
    }
    retained = tr.inventory_identity(json.dumps(inventory).encode())
    monkeypatch.setattr(receipts, "time", SimpleNamespace(time=lambda: 100))

    async def compare(
        destination: async_sessionmaker[AsyncSession], scope: receipts.Subjects = subjects
    ) -> tr.Review:
        return await receipts.review_copies(
            s.factory,
            destination,
            subjects=scope,
            retained_identity=retained,
            inventory=json.dumps(inventory).encode(),
            evidence=json.dumps(evidence).encode(),
        )

    assert await compare(s.factory) == tr.HOLD
    assert await compare(async_sessionmaker(s.factory.kw["bind"])) == tr.HOLD
    async with _replica(s) as (_, replica):
        ready = tr.Review(response="forward_only", retirement="reader_review")
        assert await compare(replica) == ready
        assert await compare(replica, frozenset({primary})) == tr.HOLD
        assert await compare(replica, frozenset({primary, (second[0], primary[1])})) == tr.HOLD
        # The independent anchor survives a coordinated edit in both documents.
        parts.pop()
        evidence["partitions"].pop(0)
        assert await compare(replica, frozenset({primary})) == tr.HOLD
        parts.append(empty.model_dump())
        evidence["partitions"].append(dict(empty.model_dump(), verified_at=60, proof=proof))
        with monkeypatch.context() as patch:
            patch.setattr(receipts, "time", SimpleNamespace(time=iter((199, 200)).__next__))
            assert await compare(replica) == tr.HOLD
        assert await compare(replica) == ready
        async with replica.begin() as db:
            await db.execute(
                text("""
              UPDATE dante.plan_move_receipt SET notice_state='WITHDRAWN'
              WHERE account_ref=:account AND self_person_ref=:person AND notice_state='PENDING'
            """),
                {"account": primary[0], "person": primary[1]},
            )
        assert await compare(replica) == tr.HOLD
        assert await receipts.capture(s.factory, *primary) == original
        changed = await receipts.capture(replica, *primary)
        assert changed.count == original.count
        assert changed.pending_digest != original.pending_digest
