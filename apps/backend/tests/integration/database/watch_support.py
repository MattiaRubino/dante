"""Owner fixture for private work and projection checks."""

import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
)

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.context.service import DanteContextService
from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.service import admit
from dante.modules.watches import authority
from dante.modules.watches.authority import Fence, Owner
from dante.modules.watches.commands import Control, Mandate, Origin, Receipt, apply, issue
from dante.modules.watches.worker import Claim, Observation, claim
from dante.platform.database.runtime import create_database_runtime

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
    async with owner_scene(migrated_database, monkeypatch) as sc:
        yield sc


@asynccontextmanager
async def owner_scene(database: Any, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Scenario]:
    """Allow a real owner to commit work at an explicit pre-upgrade revision."""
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


def retire_stopped_watch(s: Scenario, ref: UUID) -> None:
    """Replace the epoch after removing a stopped synthetic watch and its two commands."""
    from psycopg import sql

    assert s.db.name.startswith("dante_test_")
    retired = s.fence
    # Model completed retention only in this disposable database. No
    # production permission or retention interval is inferred from this.
    with s.admin() as conn:
        conn.execute(
            "UPDATE dante.watch_epoch SET state='ISOLATED' WHERE account_ref=%s AND epoch=1",
            (retired.owner.account,),
        )
        assert conn.execute(
            "SELECT state FROM dante.private_watch WHERE watch_ref=%s AND account_ref=%s",
            (ref, retired.owner.account),
        ).fetchone() == ("STOPPED",)
        for table in ("watch_consumption", "watch_check", "watch_revision", "private_watch"):
            removed = conn.execute(
                sql.SQL("DELETE FROM dante.{} WHERE watch_ref=%s").format(sql.Identifier(table)),
                (ref,),
            )
            assert removed.rowcount > 0
        assert (
            conn.execute(
                "DELETE FROM dante.watch_command WHERE account_ref=%s AND epoch=1",
                (retired.owner.account,),
            ).rowcount
            == 2
        )
        conn.execute(
            "INSERT INTO dante.watch_epoch VALUES (%s,%s,2,%s,2,'OPEN',%s,%s,1,1)",
            (*retired.owner.key, retired.history, BASE, BASE + 240 * MIN),
        )
