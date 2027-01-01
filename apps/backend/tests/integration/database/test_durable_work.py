"""PostgreSQL authority, receipt and recovery boundaries for private work."""

import asyncio
import os
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any, override
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
from psycopg import sql
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from tests.integration.database.watch_support import (
    BASE,
    MIN,
    SPEC,
    PlanSource,
    Scenario,
    plan_request,
    plan_source,
    retire_stopped_watch,
)
from tests.integration.database.watch_support import scene as scene

from dante.modules.chat.contracts import ChatOutcomeQuery, WatchPart
from dante.modules.chat.history import outcome
from dante.modules.intelligence.application.automation import Rules
from dante.modules.watches import plan_watch, worker
from dante.modules.watches.authority import Fence, Owner, Profile, WorkError
from dante.modules.watches.commands import Control, apply
from dante.modules.watches.queue import Ceiling, Signal, consume
from dante.modules.watches.receipts import lookup
from dante.modules.watches.recovery import Continuity, isolate_restored, preflight
from dante.modules.watches.worker import Claim, Observation, Worker, claim, finish, renew
from dante.platform.config.database import DatabaseSettings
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


class Exposure:
    """Grant card visibility only for this owner's specific mandate."""

    def __init__(self, scene: Scenario, watch: UUID) -> None:
        self.scene = scene
        self.watch = watch

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.scene.current(owner, epoch)

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        return Profile(15, 8, expose=fence == self.scene.fence and watch == self.watch)


class PublicationAccess(Exposure):
    """Test issuer with independent check and publication rights on one mandate."""

    @override
    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        return Profile(
            15,
            8,
            controls=True,
            check=True,
            publish=True,
            expose=super().profile(fence, watch).expose,
            source="AVAILABLE",
        )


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
        await finish(s.factory, PublicationAccess(s, old.watch), old, s.window(), s)
    s.at += 2 * MIN
    with pytest.raises(WorkError, match="expired_claim"):
        await renew(s.factory, s, renewed, MIN)
    new = await s.acquire()
    assert new
    assert old.check == new.check
    assert new.generation == old.generation + 1
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, PublicationAccess(s, old.watch), old, s.window(), s)
    s.protected = False
    with pytest.raises(WorkError, match="unverified_basis"):
        await finish(s.factory, PublicationAccess(s, new.watch), new, s.window(), s)
    s.protected = True
    # Neither a valid fence nor display access confers publication rights.
    for restricted in (s, Exposure(s, new.watch), PublicationAccess(s, uuid7())):
        with pytest.raises(WorkError, match="stale_publication"):
            await finish(s.factory, restricted, new, s.window(), s)
    assert (
        await finish(s.factory, PublicationAccess(s, new.watch), new, s.window(), s) == "PUBLISHED"
    )
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, PublicationAccess(s, new.watch), new, s.window(), s)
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
        assert result.state == "PUBLISHED"
        assert result.card is None
        visible = await lookup(db, Exposure(s, a.watch), s.fence.owner, key)
        assert visible.card is not None
        assert visible.card == await db.scalar(select(Publication.card_ref))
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
        await finish(s.factory, PublicationAccess(s, first.watch), first, s.window(), s)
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
        await finish(s.factory, PublicationAccess(s, second.watch), second, s.window(), s)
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
@pytest.mark.parametrize("observer", ["queue", "worker"])
@pytest.mark.parametrize("late", [0, 17])
async def test_expired_backlog_releases_claim_and_pending_check(
    scene: Scenario, observer: str, late: int
) -> None:
    s = scene
    key = await s.envelope()
    issued = await s.submit(key)
    extra = Signal(issued.watch, uuid7(), 1, 2, 1)
    async with s.factory.begin() as db:
        reserved = await consume(db, s, s.fence, extra, live=Ceiling(2, 2))
        assert reserved.result == "RESERVED"
    s.at = BASE + 15 * MIN
    cached = await s.acquire()
    assert cached
    sample = s.window()
    async with s.factory.begin() as db:
        checks = (await db.scalars(select(Check).order_by(Check.slot))).all()
        assert [c.state for c in checks] == ["HELD", "DUE"]
        before = {c.check_ref: c.generation for c in checks}
    s.at = SPEC.deadline + late * MIN
    if observer == "queue":
        assert await s.acquire() is None
    else:
        assert (
            await finish(s.factory, PublicationAccess(s, cached.watch), cached, sample, s)
            == "EXPIRED"
        )
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, PublicationAccess(s, cached.watch), cached, sample, s)
    assert await s.acquire() is None
    assert await s.submit(key) == replace(issued, current="EXPIRED")
    async with s.factory.begin() as db:
        checks = (await db.scalars(select(Check))).all()
        assert {c.check_ref: c.generation for c in checks} == {
            ref: g + 1 for ref, g in before.items()
        }
        for c in checks:
            assert c.state == "CANCELLED"
            assert c.worker_ref is None
            assert c.lease_until is None
        assert (await lookup(db, s, s.fence.owner, key)).state == "EXPIRED"
        assert not await db.scalar(select(Publication))
        with pytest.raises(WorkError, match="stale_mandate"):
            await consume(db, s, s.fence, extra, live=Ceiling(2, 2))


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
    assert (
        await finish(s.factory, PublicationAccess(s, c.watch), c, Observation("NO_WINDOW", s.at), s)
        == "ACTIVE"
    )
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
    assert (
        await finish(s.factory, PublicationAccess(s, current.watch), current, s.window(), s)
        == "PUBLISHED"
    )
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
        await finish(s.factory, PublicationAccess(s, old.watch), old, s.window(), s)
    previous = s.fence
    with pytest.raises(WorkError, match="unproven_history"):
        await Worker.resume_assignment(s.factory, s, previous)
    s.fence = replace(previous, generation=2, history=uuid7())
    with pytest.raises(WorkError, match="unproven_history"):
        await Worker.resume_assignment(s.factory, s, previous)
    s.fence = replace(previous, generation=3)
    with pytest.raises(WorkError, match="stale_generation"):
        await Worker.resume_assignment(s.factory, s, previous)
    s.fence = replace(previous, generation=2)
    recovered = await Worker.resume_assignment(s.factory, s, previous)
    assert recovered.fence == s.fence
    assert await claim(s.factory, s, recovered.fence, recovered.identity, MIN) is None
    s.at += MIN
    fresh = await claim(s.factory, s, recovered.fence, recovered.identity, MIN)
    assert fresh
    assert fresh.check == old.check
    assert (
        await finish(s.factory, PublicationAccess(s, fresh.watch), fresh, s.window(), s)
        == "PUBLISHED"
    )
    async with s.factory.begin() as db:
        assert await preflight(db, s, s.fence) == 1
        assert await db.scalar(select(Watch.units)) == 1


@pytest.mark.asyncio
async def test_copy_before_revocation_and_publication_cannot_restore_an_old_worker(
    scene: Scenario,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A PostgreSQL database copy from before both events, never the owner's databases."""
    s = scene
    key = await s.envelope()
    await s.submit(key)
    s.origin = replace(s.origin, clause=uuid7())
    other = await s.submit(await s.envelope())
    from tests.integration.database.delegation_support import Issuance

    from dante.modules.integrations import delegation
    from dante.modules.intelligence.application.delegation import Target

    issuer = Issuance(
        s,
        Target(
            family="allocate",
            subject=uuid7(),
            channel=uuid7(),
            recipient=s.fence.owner.person,
            indirect=False,
        ),
    )
    await delegation.install(s.factory, issuer, s.fence, issuer.live)
    async with s.factory.begin() as db:
        with pytest.raises(WorkError, match="isolation_required"):
            await delegation.isolated_head(db, s.fence.owner, s.fence.epoch)
    monitored = plan_source(s, monkeypatch)
    # Identical local references in the two families must never mask one another.
    monitored.item = replace(monitored.item, terms=replace(monitored.item.terms, ref=other.watch))
    halted = PlanSource(s, plan_request(s, 3, 41, 7))
    await monitored.activate()
    await halted.activate()
    from dante.modules.intelligence.application.attention import Decision, Route
    from dante.modules.watches import attention_budget as budget
    from dante.platform.database.mappings.attention import AttentionProgressRow

    # Technical rows exercise the inventory across multiple pages of each ledger.
    # Actual arbitration and loss of the acknowledgement live in test_private_suggestions.
    owner = s.fence.owner
    topic, limit = uuid7(), s.at + 90 * MIN
    pending = budget.entry(owner, "SLOT", uuid7(), topic, uuid7(), "RESERVED", s.at, limit)
    selected = budget.Selection(
        Decision(Route.INTERRUPT, "reserve"), pending.entry_ref, pending.version_ref
    )
    hidden = budget.entry(owner, "PANEL", uuid7(), topic, uuid7(), "DISMISSED", s.at, limit)
    muted = budget.entry(owner, "TOPIC", topic, topic, uuid7(), "OFF", s.at)
    async with s.factory.begin() as db:
        db.add_all((pending, hidden, muted))
        for i in range(65):
            db.add(budget.entry(owner, "PANEL", uuid7(), topic, uuid7(), "SHOWN", s.at, limit))
            db.add(
                AttentionProgressRow(
                    account_ref=owner.account,
                    self_person_ref=owner.person,
                    kind="PERIOD" if i % 2 else "TRANSITION",
                    stream_ref=uuid7(),
                    topic_ref=topic,
                    history_ref=s.fence.history,
                    through_position=i + 1,
                    boundary_ref=uuid7(),
                    batch_ref=uuid7(),
                    changed_at=s.at,
                )
            )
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
        await delegation.install(s.factory, issuer, s.fence, issuer.revise(state="revoked"))
        stop = Control(other.watch, 1)
        await s.submit(await s.envelope(stop), stop)
        s.at += 15 * MIN
        assert (await plan_watch.stop(halted.panel, halted.ref)).state == "stopped"
        monitored.item = replace(monitored.item, closures=())
        publication = await monitored.tick()
        assert publication.receipt
        original = await s.acquire()
        assert original
        assert (
            await finish(s.factory, PublicationAccess(s, original.watch), original, s.window(), s)
            == "PUBLISHED"
        )
        # Share the plan fixture's session horizon across both simulated clocks.
        # Only the original mandate grants visibility of its notification.
        panel = replace(monitored.panel, policy=Exposure(s, original.watch))
        await budget.settle_attempt(panel, selected, None)
        later = budget.entry(owner, "PANEL", uuid7(), topic, uuid7(), "LATER", s.at, limit)
        later.resume_at = s.at + MIN
        new_key = uuid7()
        async with s.factory.begin() as db:
            db.add(later)
            db.add(budget.entry(owner, "SLOT", new_key, topic, uuid7(), "RESERVED", s.at, limit))
        item = await panel.read(original.watch)
        assert item.card
        opened = await panel.opened(original.watch, item.card.ref)
        assert await panel.unread() == 0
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

        # The independent head is a host substitute. The old and final cuts
        # are read from different real PostgreSQL databases, both fenced.
        from dante.modules.watches import recovery

        with s.admin() as conn:
            conn.execute("UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1")
        async with s.factory.begin() as db:
            head = await delegation.isolated_head(db, s.fence.owner, s.fence.epoch)
            final = await recovery.read_isolated(db, s.fence.owner, s.fence.epoch)
            assert final == await recovery.read_isolated(db, s.fence.owner, s.fence.epoch)
        async with restored.session_factory.begin() as db:
            earlier = await recovery.read_isolated(db, s.fence.owner, s.fence.epoch)
            assert earlier != final
            stale = await delegation.isolated_head(db, s.fence.owner, s.fence.epoch)
            assert stale.records == head.records == 1
            assert stale.digest != head.digest
            witness = recovery.Attestation(
                final.digest,
                replace(
                    trusted,
                    grant=replace(
                        s.fence,
                        generation=final.generation + 1,
                        epoch=s.fence.epoch + 1,
                        history=uuid7(),
                    ),
                ),
            )
            current = replace(witness, digest=head.digest)
            for attestation in (None, current, witness):
                with pytest.raises(WorkError, match="unproven_history"):
                    await delegation.compare_isolated(db, s.fence.owner, s.fence.epoch, attestation)
            async with s.factory.begin() as live:
                assert (
                    await delegation.compare_isolated(live, s.fence.owner, s.fence.epoch, current)
                    == head
                )
                with pytest.raises(WorkError, match="unproven_history"):
                    await delegation.compare_isolated(live, s.fence.owner, s.fence.epoch, witness)
            for invalid in (
                None,
                replace(witness, digest=earlier.digest),
                replace(witness, continuity=trusted),
                replace(
                    witness,
                    continuity=replace(
                        witness.continuity,
                        grant=replace(witness.continuity.grant, valid_until=s.at),
                    ),
                ),
                replace(
                    witness,
                    continuity=replace(
                        witness.continuity, grant=replace(witness.continuity.grant, version=2)
                    ),
                ),
                replace(
                    witness,
                    continuity=replace(
                        witness.continuity,
                        grant=replace(witness.continuity.grant, owner=Owner(uuid7(), uuid7())),
                    ),
                ),
                replace(witness, continuity=replace(witness.continuity, outputs_complete=False)),
                replace(
                    witness, continuity=replace(witness.continuity, revocations_complete=False)
                ),
            ):
                with pytest.raises(WorkError, match="unproven_history"):
                    await recovery.reconcile(db, s.fence.owner, s.fence.epoch, final, invalid)
            ledger = final.attention
            assert len(ledger.records) == 70
            assert len(ledger.cursors) == 65
            assert len(earlier.attention.records) == 68
            assert earlier.attention.unresolved == (selected.key,)
            assert set(ledger.unresolved) == {selected.key, new_key}

            def change_state(old: str, new: str) -> recovery.IsolatedCut:
                records = tuple(
                    r._replace(state=new, version=uuid7()) if r.state == old else r
                    for r in ledger.records
                )
                return replace(final, attention=replace(ledger, records=records))

            for damaged in (
                replace(final, attention=replace(ledger, records=())),
                replace(final, attention=replace(ledger, cursors=ledger.cursors[:-1])),
                replace(final, attention=replace(ledger, records=ledger.records * 2)),
                replace(
                    final,
                    attention=replace(
                        ledger, cursors=tuple(c._replace(boundary=uuid7()) for c in ledger.cursors)
                    ),
                ),
                change_state("DISMISSED", "SHOWN"),
                change_state("UNKNOWN", "RELEASED"),
                replace(final, plans=()),
                replace(final, plans=final.plans + final.plans),
                replace(final, plans=tuple(replace(p, admission="different") for p in final.plans)),
                replace(final, entries=final.entries[:1]),
                replace(final, history=uuid7()),
                replace(final, entries=final.entries + final.entries),
                replace(
                    final,
                    entries=(
                        replace(final.entries[0], revisions=("divergent",)),
                        *final.entries[1:],
                    ),
                ),
            ):
                with pytest.raises(WorkError, match="unproven_history"):
                    await recovery.reconcile(db, s.fence.owner, s.fence.epoch, damaged, witness)
                with pytest.raises(WorkError, match="divergent_history"):
                    await recovery.reconcile(
                        db,
                        s.fence.owner,
                        s.fence.epoch,
                        damaged,
                        replace(witness, digest=damaged.digest),
                    )
            report = await recovery.reconcile(db, s.fence.owner, s.fence.epoch, final, witness)
            assert report.attention == ledger
            assert ledger.totals.publications == 67
            assert ledger.totals.deferred == ledger.totals.dismissed == 1
            assert ledger.totals.unknown == ledger.totals.reserved == 1
            assert ledger.totals.accepted == ledger.totals.released == 0
            assert sum(r.state == "LATER" for r in ledger.records) == 1
            assert sum(r.state == "OFF" for r in ledger.records) == 1
            assert set(report.plan_states) == {
                (monitored.ref, "PUBLISHED", publication.receipt),
                (halted.ref, "STOPPED", None),
            }
            assert all(p.state == "ACTIVE" and p.card is None for p in earlier.plans)
            assert len(earlier.plans) == 2
            assert report.withdrawn == (other.watch,)
            assert report.published == ((original.watch, item.card.ref, opened),)
            assert not report.unresolved
            assert await db.scalar(select(func.count()).select_from(Publication)) == 0
        await restored.engine.dispose()
        async with restored.session_factory.begin() as db:
            assert (
                await recovery.reconcile(db, s.fence.owner, s.fence.epoch, final, witness) == report
            )
        with pytest.raises(WorkError, match="isolated"):
            await claim(restored.session_factory, trusted, s.fence, uuid7(), MIN)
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


def _unsettled_attempt(s: Scenario) -> tuple[UUID, UUID]:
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
    return attempt, invocation


@pytest.mark.asyncio
@pytest.mark.parametrize("retire", [False, True])
async def test_worker_and_day_change_do_not_duplicate_a_late_charge_or_a_correction(
    scene: Scenario,
    retire: bool,
) -> None:
    from dante.modules.chat.balance import compare
    from dante.modules.chat.billing import reconcile
    from dante.modules.intelligence.application.exposure import Balance, Kind, Proof
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
    from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
    from dante.platform.database.mappings.chat import ChatTurnRow as Turn

    s = scene
    account = s.ctx.principal.account_ref
    attempt, invocation = _unsettled_attempt(s)

    async def deliver(proof: Proof) -> int:
        async with s.factory.begin() as db:
            return await reconcile(db, account, invocation, proof)

    partial = Proof("owner", str(account), "one", attempt, Kind.PARTIAL, 3)
    assert await deliver(partial) == 10
    if retire:
        # Retire the source and transfer the worker generation before late settlement.
        from dante.modules.chat.contracts import ChatChange
        from dante.modules.chat.history import change

        async with s.factory.begin() as db:
            await change(
                db, account, ChatChange(id=s.chat, action="delete", revision=1, turn=s.origin.turn)
            )
        with s.admin() as conn:
            conn.execute("UPDATE dante.watch_epoch SET generation=generation+1")
        with pytest.raises(WorkError, match="stale_generation"):
            await s.acquire()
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
        if retire:
            assert (row.status, row.question, row.answer, row.charge) == ("deleted", "", None, 11)
        else:
            assert (row.status, row.answer, row.charge) == ("unknown", None, 11)
        assert await db.scalar(select(func.count()).select_from(Attempt)) == 1
        assert await db.scalar(select(func.count()).select_from(Watch)) == 0
        assert await db.scalar(select(func.count()).select_from(Publication)) == 0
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
            await finish(s.factory, PublicationAccess(s, lease.watch), lease, s.window(), s)
    async with s.factory.begin() as db:
        state = await lookup(db, s, s.fence.owner, key)
        assert state.state == "ACTIVE"
        assert state.card is None
        assert await db.scalar(select(Check.state)) == "HELD"
        assert await db.scalar(select(Check.observed_at)) is None
    assert (
        await finish(s.factory, PublicationAccess(s, lease.watch), lease, s.window(), s)
        == "PUBLISHED"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("committed", [True, False], ids=["published", "rolled-back"])
async def test_lost_publication_acknowledgement_requires_authoritative_recovery(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, committed: bool
) -> None:
    s = scene
    key = await s.envelope()
    accepted = await s.submit(key)
    s.at += 15 * MIN
    lease = await s.acquire()
    assert lease
    initial = s.window()
    pending: list[UUID] = []

    async with s.factory() as session:
        engine = session.bind
        assert isinstance(engine, AsyncEngine)
    async with engine.connect() as conn:
        raw = (await conn.get_raw_connection()).driver_connection
        assert isinstance(raw, psycopg.AsyncConnection)
        commit = raw.commit

        async def lose_ack() -> None:
            # T3 flushed a complete card. It is still invisible on another connection.
            cur = await raw.execute("SELECT card_ref FROM dante.watch_publication")
            (card,) = await cur.fetchall()
            pending.append(card[0])
            s.at = lease.until
            async with s.factory.begin() as db:
                assert await db.scalar(select(Publication.card_ref)) is None

            # Even with an expired lease neither a receipt nor a restart can
            # decide from that empty read while T3 still holds the owner lock.
            async def recover(restart: bool) -> None:
                async with s.factory.begin() as db:
                    await db.execute(text("SET LOCAL lock_timeout = '250ms'"))
                    if restart:
                        await preflight(db, s, s.fence)
                    else:
                        await lookup(db, s, s.fence.owner, key)

            for restart in (False, True):
                with pytest.raises(OperationalError) as blocked:
                    await recover(restart)
                assert isinstance(blocked.value.orig, psycopg.errors.LockNotAvailable)
            if committed:
                await commit()
            await raw.close()
            raise psycopg.OperationalError("lost T3 acknowledgement")

        with monkeypatch.context() as fault:
            fault.setattr(raw, "commit", lose_ack)
            factory = async_sessionmaker(conn, expire_on_commit=False, autobegin=False)
            with pytest.raises(OperationalError, match="lost T3 acknowledgement") as lost:
                await finish(factory, PublicationAccess(s, lease.watch), lease, initial, s)
            assert lost.value.connection_invalidated

    (attempted,) = pending
    restarted = await Worker.start(s.factory, PublicationAccess(s, lease.watch), s.fence)
    async with s.factory.begin() as db:
        exposure = Exposure(s, accepted.watch)
        state = await lookup(db, exposure, s.fence.owner, key)
        assert state.watch == accepted.watch
        assert state.state == ("PUBLISHED" if committed else "ACTIVE")
        assert state.card == (attempted if committed else None)
        assert await db.scalar(select(Check.observed_at)) == (
            initial.observed if committed else None
        )

    observations: list[Claim] = []

    class FreshWindow:
        async def observe(self, current: Claim) -> Observation:
            observations.append(current)
            return Observation("WINDOW", s.at, SPEC.starts + MIN, SPEC.starts + 46 * MIN)

        async def verify(self, db: AsyncSession, current: Claim, observation: Observation) -> bool:
            return await s.verify(db, current, observation)

    verifier = FreshWindow()
    result = await restarted.run_once(MIN, verifier)
    if committed:
        assert result is None
        assert not observations
    else:
        assert result == "PUBLISHED"
        (replacement,) = observations
        assert replacement.check == lease.check
        assert replacement.generation == lease.generation + 1
    assert await restarted.run_once(MIN, verifier) is None
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, PublicationAccess(s, lease.watch), lease, initial, s)
    async with s.factory.begin() as db:
        final = await lookup(db, exposure, s.fence.owner, key)
        assert await lookup(db, s, s.fence.owner, key) == replace(final, card=None)
        publication = (await db.scalars(select(Publication))).one()
        assert final.state == "PUBLISHED"
        assert final.card == publication.card_ref
        assert (final.card == attempted) is committed
        assert publication.window_start == (SPEC.starts if committed else SPEC.starts + MIN)
        assert await db.scalar(select(Check.observed_at)) == (
            initial.observed if committed else s.at
        )
        watch = await db.get(Watch, (*s.fence.owner.key, accepted.watch))
        assert watch
        assert (watch.exams, watch.nodes, watch.units) == (1, 1, 1)


def test_repeated_hour_observations_and_fences_compare_elapsed_instants() -> None:
    from datetime import UTC, datetime
    from zoneinfo import ZoneInfo

    zone = ZoneInfo("Europe/Rome")
    first = datetime(2027, 10, 31, 2, 45, tzinfo=zone)
    later = first.replace(minute=15, fold=1)
    assert later.astimezone(UTC) - first.astimezone(UTC) == 30 * MIN
    value = Observation("WINDOW", BASE, first, later)
    assert value.start is not None
    assert value.end is not None
    assert value.end - value.start == 30 * MIN
    with pytest.raises(WorkError, match="bad_window"):
        Observation("WINDOW", BASE, later, first)
    owner = Owner(uuid7(), uuid7())
    fence = Fence(owner, uuid7(), 1, 1, first)
    assert fence != replace(fence, valid_until=first.replace(fold=1))
    assert fence == replace(fence, valid_until=first.astimezone(UTC))
    lease = Claim(fence, uuid7(), 1, uuid7(), 1, uuid7(), first)
    assert lease != replace(lease, until=first.replace(fold=1))
    for flag in (True, False):
        with pytest.raises(WorkError, match="bad_claim"):
            replace(lease, generation=flag)
        with pytest.raises(WorkError, match="bad_claim"):
            replace(lease, revision=flag)


@pytest.mark.asyncio
async def test_expired_backlog_does_not_hide_the_live_due_watch(scene: Scenario) -> None:
    s = scene
    retired = []
    for minutes in (30, 45):
        s.origin = replace(s.origin, clause=uuid7())
        mandate = replace(SPEC, deadline=BASE + minutes * MIN)
        retired.append((await s.submit(await s.envelope(mandate), mandate)).watch)
    s.origin = replace(s.origin, clause=uuid7())
    current = await s.submit(await s.envelope())
    s.at = BASE + 45 * MIN
    picked = await s.acquire()
    assert picked
    assert picked.watch == current.watch
    assert await s.acquire() is None
    async with s.factory.begin() as db:
        for ref in retired:
            watch = await db.get(Watch, (*s.fence.owner.key, ref))
            assert watch
            assert watch.state == "EXPIRED"
            pending = (await db.scalars(select(Check).where(Check.watch_ref == ref))).one()
            assert pending.state == "CANCELLED"
            assert pending.generation == 1
        assert not await db.scalar(select(Publication))
    assert (
        await finish(s.factory, PublicationAccess(s, picked.watch), picked, s.window(), s)
        == "PUBLISHED"
    )
    assert await s.acquire() is None


@pytest.mark.asyncio
async def test_retired_commands_cannot_return_after_physical_receipt_removal(
    scene: Scenario,
) -> None:
    s = scene
    retired = s.fence
    create = await s.envelope()
    issued = await s.submit(create)
    stop = Control(issued.watch, 1)
    cancel = await s.envelope(stop)
    assert (await s.submit(cancel, stop)).current == "STOPPED"
    assert (await s.submit(create)).current == "STOPPED"
    retire_stopped_watch(s, issued.watch)

    for fence, error in (
        (retired, "isolated"),
        (replace(retired, epoch=2, generation=2), "missing"),
    ):
        s.fence = fence
        for key, command in ((create, SPEC), (create, replace(SPEC, seconds=1800)), (cancel, stop)):
            with pytest.raises(WorkError, match=error):
                await s.submit(key, command)
        async with s.factory.begin() as db:
            with pytest.raises(WorkError, match="missing"):
                await lookup(db, s, retired.owner, create)
            for table in (Watch, Revision, Check, Publication):
                assert await db.scalar(select(func.count()).select_from(table)) == 0
    assert await s.acquire() is None
    s.origin = replace(s.origin, clause=uuid7())
    fresh = await s.envelope()
    assert fresh not in (create, cancel)
    assert (await s.submit(fresh)).watch != issued.watch
    with pytest.raises(WorkError, match="missing"):
        await s.submit(create)
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Revision)) == 1
        assert await db.scalar(select(func.count()).select_from(Check)) == 1


@pytest.mark.asyncio
async def test_private_recipient_requires_the_original_mandate_even_after_claim(
    scene: Scenario,
) -> None:
    """A running worker must not route a legacy obligation by current session alone."""
    from dante.modules.watches.receipts import load_proofs

    s = scene
    key = await s.envelope()
    initial = await s.submit(key)
    revision = Control(initial.watch, 1, SPEC.deadline - MIN)
    await s.submit(await s.envelope(revision), revision)
    s.at += 15 * MIN
    claimed = await s.acquire()
    assert claimed
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET format_version=2")
    with pytest.raises(WorkError, match="stale_generation"):
        await finish(s.factory, PublicationAccess(s, claimed.watch), claimed, s.window(), s)
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET format_version=1")
        original = conn.execute(
            "SELECT intent FROM dante.watch_command WHERE envelope_ref=%s", (key,)
        ).fetchone()
        assert original
        conn.execute(
            "UPDATE dante.watch_command SET intent=repeat('0',64) WHERE envelope_ref=%s", (key,)
        )
    with pytest.raises(WorkError, match="unproven_watch"):
        await finish(s.factory, PublicationAccess(s, claimed.watch), claimed, s.window(), s)
    with s.admin() as conn:
        assert conn.execute("SELECT count(*) FROM dante.watch_publication").fetchone() == (0,)
        assert conn.execute(
            "SELECT state FROM dante.watch_check WHERE check_ref=%s", (claimed.check,)
        ).fetchone() == ("HELD",)
        conn.execute(
            "UPDATE dante.watch_command SET intent=%s WHERE envelope_ref=%s", (original[0], key)
        )
    async with s.factory.begin() as db:
        proof = (await load_proofs(db, s.fence.owner, {initial.watch: s.fence.epoch}, s.at))[
            initial.watch
        ]
        assert proof.recipient == s.fence.owner
        assert proof.watch.revision == 2
        assert proof.watch.deadline == revision.deadline
    assert (
        await finish(s.factory, PublicationAccess(s, claimed.watch), claimed, s.window(), s)
        == "PUBLISHED"
    )
    async with s.factory.begin() as db:
        (card,) = (await db.scalars(select(Publication))).all()
        assert (card.account_ref, card.self_person_ref) == s.fence.owner.key
        assert await preflight(db, s, s.fence) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("winner", ["deadline", "stop", "publication"])
async def test_cancellable_observation_respects_lease_then_recovers_once(
    scene: Scenario, winner: str
) -> None:
    s = scene
    key = await s.envelope()
    accepted = await s.submit(key)
    budget = timedelta(milliseconds=500)
    expired = winner == "deadline"
    s.at = SPEC.deadline - budget if expired else BASE + 15 * MIN
    observed: list[Claim] = []
    cancelled = asyncio.Event()

    class Stalled:
        async def observe(self, current: Claim) -> Observation:
            observed.append(current)
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.set()
                raise
            raise AssertionError

        async def verify(self, db: AsyncSession, current: Claim, observation: Observation) -> bool:
            raise AssertionError("A cancelled observation has no result")

    runner = await Worker.start(s.factory, s, s.fence)
    async with asyncio.timeout(5):
        with pytest.raises(WorkError, match="expired_claim"):
            await runner.run_once(MIN if expired else budget, Stalled())
    assert cancelled.is_set()
    (old,) = observed
    assert old.until == s.at + budget
    async with s.factory.begin() as db:
        assert await db.scalar(select(Check.state)) == "HELD"
        assert await db.scalar(select(Check.observed_at)) is None
        assert await db.scalar(select(Publication.card_ref)) is None
    s.at = old.until
    with pytest.raises(WorkError, match="expired_claim"):
        await renew(s.factory, s, old, MIN)
    await Worker.start(s.factory, s, s.fence)
    recovered = await s.acquire()
    if expired:
        assert recovered is None
        assert (await s.submit(key)).current == "EXPIRED"
    else:
        assert recovered
        assert recovered.check == old.check
        assert recovered.generation == old.generation + 1
        with pytest.raises(WorkError, match="lost_claim"):
            await finish(s.factory, PublicationAccess(s, old.watch), old, s.window(), s)
        stop = Control(accepted.watch, 1)
        stop_key = await s.envelope(stop)
        if winner == "stop":
            assert (await s.submit(stop_key, stop)).current == "STOPPED"
            with pytest.raises(WorkError, match="lost_claim"):
                await finish(
                    s.factory, PublicationAccess(s, recovered.watch), recovered, s.window(), s
                )
        else:
            assert (
                await finish(
                    s.factory, PublicationAccess(s, recovered.watch), recovered, s.window(), s
                )
                == "PUBLISHED"
            )
            assert (await s.submit(stop_key, stop)).original == "ALREADY_TERMINAL"
    assert await s.acquire() is None
    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Check)) == 1
        assert await db.scalar(select(func.count()).select_from(Publication)) == int(
            winner == "publication"
        )
        assert (await db.execute(select(Watch.exams, Watch.nodes, Watch.units))).one() == (1, 1, 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("synthetic", [False, True])
async def test_publication_delivery_reloads_lineage_before_routing(
    scene: Scenario, synthetic: bool
) -> None:
    from dante.modules.intelligence.application.automation import Budget, RuleBook
    from dante.modules.watches import queue

    s = scene
    key = await s.envelope()
    accepted = await s.submit(key)
    s.at += 15 * MIN
    lease = await s.acquire()
    assert lease
    assert (
        await finish(s.factory, PublicationAccess(s, lease.watch), lease, s.window(), s)
        == "PUBLISHED"
    )
    policy = Exposure(s, accepted.watch)
    async with s.factory.begin() as db:
        card = (await lookup(db, policy, s.fence.owner, key)).card
        assert card
    # The source and its consumption counters are real. Only the two
    # prospective destinations and their inbox are test-local.
    rules = queue.PUBLICATION_RULES
    if synthetic:
        rules = RuleBook().publish(
            revision=2,
            rules=rules.rules | {"B", "C"},
            aliases=(("alternate", "C"), ("earlier", "watch")),
            ingress=rules.ingress,
            edges=frozenset({("watch", "published", "C"), ("C", "published", "B")}),
            maximum=Budget(3, 3, 6, 8, 4, 0, 0, 0, 0),
        )
    with s.admin() as conn:
        conn.execute("""CREATE TABLE dante.test_publication_inbox(
            origin uuid, producer uuid, event uuid, target text,
            PRIMARY KEY(origin,producer,event,target))""")
        conn.execute("GRANT INSERT, SELECT ON dante.test_publication_inbox TO dante_runtime")

    async def deliver(target: str) -> str:
        async with s.factory.begin() as db:
            origin = await queue.publication_origin(db, policy, s.fence, accepted.watch, card)
            assert origin.history.root == key
            assert origin.history.chain[0].ref == accepted.watch
            assert origin.event == card
            decision = (
                queue.review_publication(origin, target, pinned=rules, current=rules)
                if synthetic
                else origin.review(target)
            )
            if decision.recipient is not None:
                await db.execute(
                    text("""INSERT INTO dante.test_publication_inbox
                    VALUES (:origin,:producer,:event,:target) ON CONFLICT DO NOTHING"""),
                    {
                        "origin": origin.history.root,
                        "producer": origin.history.chain[0].ref,
                        "event": origin.event,
                        "target": decision.recipient,
                    },
                )
            return decision.reason

    await s.factory.kw["bind"].dispose()
    assert await deliver("watch") == "RULE_REENTRY"
    results = await asyncio.gather(*(deliver(t) for t in ("B", "C", "alternate", "B", "C")))
    allowed = "ELIGIBLE" if synthetic else "EDGE_DENIED"
    assert results == ["EDGE_DENIED", allowed, allowed, "EDGE_DENIED", allowed]
    async with s.factory.begin() as db:
        with pytest.raises(WorkError, match="unproven_publication"):
            await queue.publication_origin(db, policy, s.fence, accepted.watch, uuid7())
        with pytest.raises(WorkError, match="unproven_publication"):
            await queue.publication_origin(db, Exposure(s, uuid7()), s.fence, accepted.watch, card)
        with pytest.raises(WorkError, match="stale_generation"):
            await queue.publication_origin(
                db, policy, replace(s.fence, generation=2), accepted.watch, card
            )
    if synthetic:
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(
            max_workers=1, mp_context=multiprocessing.get_context("spawn")
        ) as pool:
            resumed = pool.submit(
                _resume_publication_chain, s.db.runtime_settings(), s.fence, rules, s.at
            )
            assert await asyncio.wait_for(asyncio.wrap_future(resumed), timeout=30) == (
                "RULE_REENTRY",
                "RULE_REENTRY",
                "ELIGIBLE",
            )
    with s.admin() as conn:
        assert conn.execute("SELECT * FROM dante.test_publication_inbox").fetchall() == (
            [(key, accepted.watch, card, "C")] if synthetic else []
        )
        assert (
            conn.execute("""SELECT (SELECT count(*) FROM dante.chat_attempt),
            (SELECT count(*) FROM dante.watch_check),(SELECT count(*) FROM dante.watch_consumption),
            (SELECT count(*) FROM dante.watch_publication),(SELECT count(*) FROM dante.private_watch)""").fetchone()
            == (0, 1, 1, 1, 1)
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("stage", ["envelope", "initial", "continuation", "renew"])
async def test_last_write_must_still_be_authorized(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    from dante.modules.watches import commands, queue
    from dante.platform.database.mappings.watches import WatchCommandRow

    s = scene
    key = await s.envelope()
    issued = await s.submit(key) if stage in {"continuation", "renew"} else None
    s.at += 15 * MIN if issued else timedelta()
    lease = await s.acquire() if stage == "renew" else None
    module, name = {
        "envelope": (AsyncSession, "flush"),
        "initial": (commands, "reserve"),
        "continuation": (queue, "reserve"),
        "renew": (AsyncSession, "flush"),
    }[stage]
    original = getattr(module, name)

    async def delayed(*args: Any, **kwargs: Any) -> Any:
        result = await original(*args, **kwargs)
        if lease:
            s.at = lease.until
        else:
            s.trusted = False
        return result

    async def attempt() -> None:
        if stage == "envelope":
            s.origin = replace(s.origin, clause=uuid7())
            await s.envelope()
        elif stage == "initial":
            await s.submit(key)
        elif lease:
            await renew(s.factory, s, lease, 2 * MIN)
        else:
            assert issued
            async with s.factory.begin() as db:
                await consume(
                    db, s, s.fence, Signal(issued.watch, uuid7(), 1, 2, 1), live=Ceiling(2, 2)
                )

    with monkeypatch.context() as layer:
        layer.setattr(module, name, delayed)
        with pytest.raises(WorkError, match="expired_claim" if lease else "unproven_history"):
            await attempt()

    async with s.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(WatchCommandRow)) == 1
        assert await db.scalar(select(func.count()).select_from(Check)) == int(bool(issued))
        if lease:
            assert await db.scalar(select(Check.lease_until)) == lease.until
        if issued:
            assert await db.scalar(select(Watch.units)) == 1


def _publish_then_exit(settings: DatabaseSettings, token: Claim, sample: Observation) -> None:
    """A fresh interpreter, no inherited connection and no business reply to the caller."""
    from dante.modules.watches import authority

    class Issuer:
        def current(self, owner: Owner, epoch: int) -> Fence | None:
            f = token.fence
            return f if (owner, epoch) == (f.owner, f.epoch) else None

        def profile(self, fence: Fence, watch: UUID | None) -> Profile:
            allowed = (fence, watch) == (token.fence, token.watch)
            return Profile(
                15,
                8,
                controls=allowed,
                check=allowed,
                publish=allowed,
                expose=allowed,
                source="AVAILABLE",
            )

        async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
            return claim == token and observation == sample

    async def clock(db: AsyncSession) -> datetime:
        return sample.observed

    async def close() -> None:
        runtime = create_database_runtime(settings)
        issuer = Issuer()
        with pytest.MonkeyPatch.context() as layer:
            layer.setattr(authority, "now", clock)
            result = await finish(runtime.session_factory, issuer, token, sample, issuer)
            assert result == "PUBLISHED"

    asyncio.run(close())
    # Simulate the crash between a committed publication and its acknowledgement.
    os._exit(23)


@pytest.mark.asyncio
async def test_worker_process_loss_after_publication_keeps_one_card(scene: Scenario) -> None:
    import multiprocessing

    s = scene
    key = await s.envelope()
    issued = await s.submit(key)
    s.at += 15 * MIN
    token = await s.acquire()
    assert token
    child = multiprocessing.get_context("spawn").Process(
        target=_publish_then_exit, args=(s.db.runtime_settings(), token, s.window())
    )
    child.start()
    try:
        await asyncio.to_thread(child.join, 30)
        assert child.exitcode == 23
    finally:
        if child.is_alive():
            child.terminate()
            await asyncio.to_thread(child.join, 5)
        child.close()

    s.at = token.until
    issuer = PublicationAccess(s, issued.watch)
    worker_after_loss = await Worker.start(s.factory, issuer, s.fence)
    async with s.factory.begin() as db:
        initial = await lookup(db, issuer, s.fence.owner, key)
        assert initial.state == "PUBLISHED"
        assert initial.card is not None

    class NoReplay:
        async def observe(self, claim: Claim) -> Observation:
            pytest.fail("a committed publication cannot be observed again")

        async def verify(self, db: AsyncSession, claim: Claim, observation: Observation) -> bool:
            pytest.fail("no second operation")

    assert await worker_after_loss.run_once(MIN, NoReplay()) is None
    with pytest.raises(WorkError, match="lost_claim"):
        await finish(s.factory, issuer, token, s.window(), s)
    async with s.factory.begin() as db:
        assert await lookup(db, issuer, s.fence.owner, key) == initial
        assert (await db.scalars(select(Publication.card_ref))).all() == [initial.card]
        assert await db.scalar(select(Watch.units)) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("adopted", [True, False])
async def test_retired_chat_blocks_first_admission_but_preserves_adopted_control(
    scene: Scenario, adopted: bool
) -> None:
    from dante.modules.chat.contracts import ChatChange
    from dante.modules.chat.history import change
    from dante.platform.database.mappings.chat import ChatTurnRow as Turn
    from dante.platform.database.mappings.watches import WatchCommandRow as Command

    s = scene
    key = await s.envelope()
    previous = await s.submit(key) if adopted else None
    async with s.factory.begin() as db:
        await change(
            db,
            s.fence.owner.account,
            ChatChange(id=s.chat, action="delete", revision=1, turn=s.origin.turn),
        )
    if previous:
        assert await s.submit(key) == previous
        stop = Control(previous.watch, 1)
        assert (await s.submit(await s.envelope(stop), stop)).current == "STOPPED"
        assert (await s.submit(key)).current == "STOPPED"
    else:
        with pytest.raises(WorkError, match="missing"):
            await s.submit(key)
        with pytest.raises(WorkError, match="missing"):
            await s.envelope()
    s.origin = replace(s.origin, clause=uuid7())
    with pytest.raises(WorkError, match="missing"):
        await s.envelope()
    async with s.factory.begin() as db:
        row = await db.get(Turn, s.origin.turn)
        assert row
        assert (row.question, row.answer, row.status) == ("", None, "deleted")
        assert await db.scalar(select(func.count()).select_from(Command)) == (2 if adopted else 1)
        assert await db.scalar(select(func.count()).select_from(Watch)) == int(adopted)
        assert await db.scalar(select(func.count()).select_from(Check)) == int(adopted)
        assert await db.scalar(select(func.count()).select_from(Publication)) == 0


@pytest.mark.asyncio
async def test_candidate_cursor_stops_before_materializing_the_next_signal(scene: Scenario) -> None:
    from dante.modules.watches.queue import Cursor, consume_page
    from dante.platform.database.mappings.watches import WatchConsumptionRow as Consumption

    s = scene
    receipt = await s.submit(await s.envelope())
    cursor = Cursor(receipt.watch, 1)
    live = Ceiling(3, 8)
    first = Signal(receipt.watch, uuid7(), 1, 2, 1)
    values = [first, first, replace(first, cause=uuid7())]
    values.extend(replace(first, slot=3 + i % 4, cause=uuid7()) for i in range(SPEC.exams - 3))
    visits: list[int] = []

    def at(index: int) -> Signal:
        visits.append(index)
        return values[index]  # no sentinel: reading past the exact quota fails

    async with s.factory.begin() as db:
        initial = await consume_page(db, s, s.fence, cursor, at, page_size=2, live=live)
        assert initial.following == replace(cursor, position=2)
        assert not initial.scan_closed
        assert initial.decisions[0] == initial.decisions[1]
        assert initial.decisions[0].result == "RESERVED"
    assert visits == [0, 1]
    visits.clear()
    with pytest.raises(WorkError, match="cause_conflict"):
        async with s.factory.begin() as db:
            await consume_page(
                db,
                s,
                s.fence,
                cursor,
                lambda n: values[3] if n == 0 else replace(first, units=2),
                page_size=2,
                live=live,
            )
    async with s.factory.begin() as db:
        assert await db.scalar(select(Watch.exams)) == 2
        assert await db.scalar(select(func.count()).select_from(Check)) == 2
        assert initial.following
        last = await consume_page(db, s, s.fence, initial.following, at, page_size=100, live=live)
        assert last.scan_closed
        assert last.following is None
        assert last.decisions[0].result == "LINKED"
        assert last.decisions[0].check == initial.decisions[0].check
        assert last.decisions[1].result == "RESERVED"
        assert "LIMIT" in {d.result for d in last.decisions}
    assert visits == list(range(2, len(values)))
    async with s.factory.begin() as db:
        closed = await consume_page(
            db,
            s,
            s.fence,
            cursor,
            lambda _: pytest.fail("closed scan read a signal"),
            page_size=2,
            live=live,
        )
        assert closed.scan_closed
        assert not closed.decisions
        assert await consume(db, s, s.fence, first, live=live) == initial.decisions[0]
        assert (
            await consume(db, s, s.fence, replace(first, cause=uuid7()), live=live)
        ).result == "SCAN_CLOSED"
        assert await db.scalar(select(func.count()).select_from(Consumption)) == SPEC.exams
        root = await db.get(Watch, (*s.fence.owner.key, receipt.watch))
        assert root
        assert (root.nodes, root.units, root.exams) == (3, 3, SPEC.exams)


@pytest.mark.asyncio
@pytest.mark.parametrize("leading", [0, 1])
@pytest.mark.parametrize("limiting", ["nodes", "cost"])
async def test_reversed_competing_slots_commit_only_the_winning_reservation(
    scene: Scenario, leading: int, limiting: str
) -> None:
    from dante.modules.watches.queue import Decision
    from dante.platform.database.mappings.watches import WatchConsumptionRow as Consumption

    s = scene
    ref = (await s.submit(await s.envelope())).watch
    candidates = [Signal(ref, uuid7(), 1, slot, 2) for slot in (2, 3)]
    live = Ceiling(2, 8) if limiting == "nodes" else Ceiling(8, 3)
    waiting = asyncio.Event()

    async def contend() -> Decision:
        async with s.factory.begin() as db:
            await db.connection()
            waiting.set()
            return await consume(db, s, s.fence, candidates[1 - leading], live=live)

    async with s.factory.begin() as db:
        winner = await consume(db, s, s.fence, candidates[leading], live=live)
        assert winner.result == "RESERVED"
        other = asyncio.create_task(contend())
        async with asyncio.timeout(10):
            await waiting.wait()
        assert not other.done()
    loser = await other
    assert loser == Decision("LIMIT", None)
    async with s.factory.begin() as db:
        assert await consume(db, s, s.fence, candidates[1 - leading], live=Ceiling(8, 8)) == loser
        assert await consume(db, s, s.fence, candidates[leading], live=live) == winner
        root = await db.get(Watch, (*s.fence.owner.key, ref))
        assert root
        checks = (await db.scalars(select(Check).order_by(Check.slot))).all()
        assert [v.slot for v in checks] == [1, candidates[leading].slot]
        assert winner.check == checks[-1].check_ref
        assert root.nodes == len(checks) == 2
        assert root.units == sum(c.units for c in checks) == 3
        assert root.exams == await db.scalar(select(func.count()).select_from(Consumption)) == 3


@pytest.mark.asyncio
async def test_normalization_change_suspends_both_admission_and_replay(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.watches import commands

    s = scene
    key = await s.envelope()
    receipt = await s.submit(key)
    previous = commands.intent(SPEC)
    with monkeypatch.context() as patch:
        patch.setattr(commands, "intent", lambda _: "0" * len(previous))
        assert commands.intent(SPEC) != previous
        with pytest.raises(WorkError, match="intent_conflict"):
            await s.envelope()
        with pytest.raises(WorkError, match="intent_conflict"):
            await s.submit(key)
    assert await s.envelope() == key
    assert await s.submit(key) == receipt
    async with s.factory.begin() as db:
        assert await preflight(db, s, s.fence) == 1
        assert await db.scalar(select(func.count()).select_from(Revision)) == 1
        assert await db.scalar(select(func.count()).select_from(Check)) == 1


def _resume_publication_chain(
    settings: DatabaseSettings, fence: Fence, pinned: Rules, at: datetime
) -> tuple[str, ...]:
    """A fresh process gets no predecessor data from the producer's memory."""
    from dante.modules.intelligence.application.automation import Budget, Node
    from dante.modules.watches import authority, queue

    class Issuer:
        def __init__(self, producer: UUID):
            self.producer = producer

        def current(self, owner: Owner, epoch: int) -> Fence | None:
            return fence if (owner, epoch) == (fence.owner, fence.epoch) else None

        def profile(self, f: Fence, watch: UUID | None) -> Profile:
            return Profile(15, 8, expose=f == fence and watch == self.producer)

    async def clock(_: AsyncSession) -> datetime:
        return at

    async def resume() -> tuple[str, ...]:
        runtime = create_database_runtime(settings)
        try:
            async with runtime.session_factory.begin() as db:
                root, parent, event, recipient = (
                    await db.execute(
                        text(
                            "SELECT origin,producer,event,target FROM dante.test_publication_inbox"
                        )
                    )
                ).one()
                original = await queue.publication_origin(db, Issuer(parent), fence, parent, event)
                assert original.history.root == root
                assert original.history.chain[0].ref == parent
                child = Node(root, event, parent, recipient, "published")
                history = replace(
                    original.history,
                    chain=(*original.history.chain, child),
                    consumed=Budget(2, 0, 2, 2, 2, 0, 0, 0, 0),
                )
                current = replace(pinned, revision=pinned.revision + 1)
                results = []
                for target in ("watch", "earlier", "B"):
                    delivery, resource = uuid7(), uuid7()
                    decision = queue.review_publication(
                        queue.PublicationOrigin(delivery, history, original.checked_at),
                        target,
                        pinned=pinned,
                        current=current,
                    )
                    results.append(decision.reason)
                    if target != "B" and decision.recipient is not None:
                        await db.execute(
                            text("""INSERT INTO dante.test_publication_inbox
                            VALUES (:root,:source,:event,:target)"""),
                            {
                                "root": root,
                                "source": resource,
                                "event": delivery,
                                "target": decision.recipient,
                            },
                        )
                return tuple(results)
        finally:
            await runtime.dispose()

    with pytest.MonkeyPatch.context() as layer:
        layer.setattr(authority, "now", clock)
        return asyncio.run(resume())


@pytest.mark.asyncio
async def test_late_charge_survives_transfer_without_reviving_withdrawn_publication(
    scene: Scenario,
) -> None:
    from dante.modules.chat.billing import reconcile
    from dante.modules.intelligence.application.exposure import Kind, Proof
    from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement

    s = scene
    key = await s.envelope()
    issued = await s.submit(key)
    s.at += 15 * MIN
    old = await s.acquire()
    assert old
    earlier = s.window()
    issuer = PublicationAccess(s, issued.watch)
    assert issuer.profile(old.fence, issued.watch).can_show_card
    attempt, invocation = _unsettled_attempt(s)
    owner = old.fence.owner.account
    fact = Proof("owner", str(owner), "after-transfer", attempt, Kind.FINAL, 7)
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET generation=2 WHERE generation=1")
    s.fence = replace(s.fence, generation=2)
    denied = Exposure(s, uuid7())
    assert not denied.profile(s.fence, issued.watch).can_show_card
    resumed = await Worker.resume_assignment(s.factory, denied, old.fence)
    assert resumed.fence == s.fence

    async def present() -> int:
        async with s.factory.begin() as db:
            return await reconcile(db, owner, invocation, fact)

    first, duplicate = await asyncio.gather(present(), present())
    assert first == duplicate == 7
    with pytest.raises(WorkError, match="stale_generation"):
        await finish(s.factory, issuer, old, earlier, s)
    s.at += MIN
    new = await claim(s.factory, s, resumed.fence, resumed.identity, MIN)
    assert new
    assert new.check == old.check
    with pytest.raises(WorkError, match="stale_publication"):
        await finish(s.factory, denied, new, s.window(), s)
    with pytest.raises(WorkError, match="stale_generation"):
        await renew(s.factory, s, old, 2 * MIN)
    assert await present() == 7
    async with s.factory.begin() as db:
        (entry,) = (await db.scalars(select(Movement))).all()
        assert (entry.attempt_ref, entry.confirmed) == (attempt, 7)
        assert await db.scalar(select(func.count()).select_from(Publication)) == 0
        assert await db.scalar(select(Watch.units)) == 1
        assert await preflight(db, s, resumed.fence) == 1


@pytest.mark.asyncio
async def test_committed_mandate_rejects_each_changed_term_on_issue_and_replay(
    scene: Scenario,
) -> None:
    key = await scene.envelope()
    receipt = await scene.submit(key)
    for changed in (
        replace(SPEC, starts=SPEC.starts + MIN),
        replace(SPEC, ends=SPEC.ends + MIN),
        replace(SPEC, seconds=SPEC.seconds - 60),
        replace(SPEC, zone="Europe/London"),
        replace(SPEC, deadline=SPEC.deadline - MIN),
        replace(SPEC, cadence=SPEC.cadence + 60),
        replace(SPEC, nodes=SPEC.nodes + 1),
        replace(SPEC, units=SPEC.units + 1),
        replace(SPEC, exams=SPEC.exams + 1),
    ):
        with pytest.raises(WorkError, match="intent_conflict") as issue_error:
            await scene.envelope(changed)
        with pytest.raises(WorkError, match="intent_conflict") as replay_error:
            await scene.submit(key, changed)
        assert str(issue_error.value) == str(replay_error.value) == "intent_conflict"
    assert await scene.envelope() == key
    assert await scene.submit(key) == receipt
    async with scene.factory.begin() as db:
        assert await db.scalar(select(func.count()).select_from(Revision)) == 1
        assert await db.scalar(select(func.count()).select_from(Check)) == 1
        assert await db.scalar(select(func.count()).select_from(Publication)) == 0
