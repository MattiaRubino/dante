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
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.context.service import DanteContextService
from dante.modules.chat.contracts import ChatOutcomeQuery, ChatSend, WatchPart
from dante.modules.chat.history import outcome
from dante.modules.chat.service import admit
from dante.modules.watches import authority
from dante.modules.watches.authority import Fence, Owner, WorkError
from dante.modules.watches.commands import Control, Mandate, Origin, Receipt, apply, issue
from dante.modules.watches.queue import Signal, consume
from dante.modules.watches.receipts import lookup
from dante.modules.watches.worker import Claim, Observation, claim, finish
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
    s.at += MIN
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
    spec = replace(SPEC, nodes=nodes, units=units)
    a = await s.submit(await s.envelope(spec), spec)

    async def deliver(event: Signal) -> tuple[str, UUID | None]:
        async with s.factory.begin() as db:
            d = await consume(db, s, s.fence, event)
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
