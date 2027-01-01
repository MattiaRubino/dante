"""Owner fixture for private work and projection checks."""

import secrets
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from time import monotonic
from typing import Any, Self, override
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
)

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.context.service import DanteContextService
from dante.modules.chat import access, temporal_gateway
from dante.modules.chat.contracts import ChatSend
from dante.modules.chat.service import admit
from dante.modules.temporal import availability
from dante.modules.temporal.availability import Window
from dante.modules.temporal.course_plan import Problem
from dante.modules.temporal.recurrence import CalendarRecurrence
from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
from dante.modules.temporal.routine_occurrence_materialization import (
    RoutineOccurrenceMaterializationApplication,
)
from dante.modules.temporal.routine_occurrence_policy import RoutineOccurrencePolicyApplication
from dante.modules.watches import authority
from dante.modules.watches import plan_watch as plans
from dante.modules.watches.authority import Fence, Owner, Profile
from dante.modules.watches.commands import Control, Mandate, Origin, Receipt, apply, issue
from dante.modules.watches.panel import Panel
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


def continuous_read_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Share elapsed UTC across the three private read boundaries in a stable-clock scene."""
    anchor = datetime.now(UTC).timestamp()
    started = monotonic()

    class ReadClock(datetime):
        @classmethod
        @override
        def now(cls, tz: tzinfo | None = None) -> Self:
            return cls.fromtimestamp(anchor + (monotonic() - started), tz)

    monkeypatch.setattr(access, "datetime", ReadClock)
    monkeypatch.setattr(temporal_gateway, "datetime", ReadClock)


@pytest_asyncio.fixture
async def scene(migrated_database: Any, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Scenario]:
    """Only clock and the future Temporal and independent authority ports are synthetic."""
    async with owner_scene(migrated_database, monkeypatch) as sc:
        yield sc


@asynccontextmanager
async def owner_scene(
    database: Any,
    monkeypatch: pytest.MonkeyPatch,
    *,
    historical_turn: bool = False,
    watch_start: datetime = BASE,
) -> AsyncIterator[Scenario]:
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
        fence = Fence(owner, uuid7(), 1, 1, watch_start + 300 * MIN)
        with psycopg.connect(**credentials) as conn:
            conn.execute(
                """INSERT INTO dante.watch_epoch VALUES (%s,%s,1,%s,1,'OPEN',%s,%s,1,1)""",
                (*owner.key, fence.history, watch_start - MIN, watch_start + 240 * MIN),
            )
        q = ChatSend(id=uuid4(), request=uuid4(), question="Agenda 2027-03-07")
        if historical_turn:
            # The upgrade starts before presentation_state exists. Seed the
            # old conversation only, never dispatch today's reader against it.
            chat, turn = uuid7(), uuid7()
            with psycopg.connect(**credentials) as conn:
                conn.execute(
                    """INSERT INTO dante.chat_conversation
                    (chat_ref, account_ref, client_ref, title, pinned, archived, deleted,
                     revision, updated_at)
                    VALUES (%s,%s,%s,'Agenda',false,false,false,1,now())""",
                    (chat, actor.account_ref, q.id),
                )
                conn.execute(
                    """INSERT INTO dante.chat_turn
                    (turn_ref,chat_ref,request_ref,question,answer,status,model,reserved,charge,
                     created_at,finished_at,request_language)
                    VALUES (%s,%s,%s,%s,'Agenda','completed','fixture',0,0,now(),now(),%s)""",
                    (turn, chat, q.request, q.question, q.language),
                )
                conn.execute(
                    "UPDATE dante.chat_conversation SET head_ref=%s WHERE chat_ref=%s",
                    (turn, chat),
                )
        else:
            # Bootstrap a positive chat receipt inside this session. Keep the
            # scenario's own clocks and all revocation tests independent.
            async with factory.begin() as db:
                with monkeypatch.context() as clock:
                    continuous_read_clock(clock)
                    receipt, job = await admit(db, actor, q, 3600, identity=ctx)
                assert job is None
                assert receipt.turn
                turn = receipt.turn
        sc = Scenario(
            database, factory, ctx, fence, Origin(turn, q.request, uuid7()), q.id, at=watch_start
        )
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


async def materialize_routine(
    s: Scenario,
    day: date,
    title: str,
    zone: str,
    *,
    count: int = 2,
    materialized_days: int | None = None,
    template: dict[str, object] | None = None,
) -> UUID:
    actor = s.ctx.self_person_ref
    routine = await RecurringAuthoringApplication(s.factory).create_routine(
        self_person_ref=actor,
        operation_id="study:series",
        title=title,
        life_area_intent=None,
        recurrence=CalendarRecurrence(
            family_code="calendar_wall_clock",
            range_kind="expected_count",
            expected_occurrence_count=count,
            effective_from=day,
            effective_until=None,
            pattern_code="daily",
            interval_count=1,
            clock_basis_code="named_zone",
            zone_id=zone,
            pattern_anchor_date=None,
            wall_times=(time(10),),
            weekdays=(),
            month_days=(),
            ordinal_weekdays=(),
            year_month_days=(),
            nonexistent_local_time_policy="skip_civil_candidate",
            ambiguous_local_time_policy="earlier",
        ),
    )
    # Sixty active minutes and ten preparation minutes occupy one native envelope.
    await RoutineOccurrencePolicyApplication(s.factory).set(
        self_person_ref=actor,
        routine_ref=routine.source_ref,
        duration_minutes=70,
        reminder_lead_minutes=None,
        activity_template=template
        if template is not None
        else {"version": 1, "session_capture_mode": "record_and_live"},
    )
    await RoutineOccurrenceMaterializationApplication(s.factory).checkpoint_window(
        self_person_ref=actor,
        operation_id="study:two",
        start_date=day,
        end_date_exclusive=day
        + timedelta(days=count if materialized_days is None else materialized_days),
        effective_zone_id=zone,
    )

    return routine.source_ref


@dataclass
class PlanSource:
    scene: Scenario
    item: plans.Sample
    enabled: bool = True

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.scene.current(owner, epoch)

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        # Interval monitoring is deliberately disabled in these tests.
        return Profile(15, 0)

    @property
    def panel(self) -> Panel:
        return Panel(self.scene.factory, self, self.scene.ctx, 100_000_000)

    @property
    def ref(self) -> UUID:
        return self.item.terms.ref

    def read(self, fence: Fence, ref: UUID) -> plans.Sample | None:
        return self.item if self.enabled and fence == self.scene.fence and ref == self.ref else None

    async def activate(self) -> UUID:
        result = await plans.admit(self.panel, self.ref, self.read)
        assert result.state == "confirm"
        assert result.offer
        self.item = replace(self.item, confirmation=result.offer)
        confirmed = await plans.admit(self.panel, self.ref, self.read, confirm=result.offer)
        assert confirmed.state == "active"
        return result.offer

    async def tick(self) -> plans.Answer:
        return await plans.sample(self.scene.factory, self, self.scene.fence, self.ref, self.read)


def plan_request(s: Scenario, count: int, active: int, prep: int) -> plans.Sample:
    width = active + prep
    slots = tuple(
        Window(BASE + (i + 1) * timedelta(days=1), BASE + (i + 1) * timedelta(days=1) + width * MIN)
        for i in range(count)
    )
    p = Problem(
        uuid7(),
        s.ctx.self_person_ref,
        uuid7(),
        uuid7(),
        "Europe/Rome",
        slots,
        count * active,
        1,
        active,
        prep,
        count,
        complete=True,
    )
    terms = plans.Terms(uuid7(), p, BASE + 90 * MIN, 900, "all_sittings")
    policy = Profile(
        15, 5, controls=True, admit=True, check=True, publish=True, expose=True, source="AVAILABLE"
    )
    return plans.Sample(
        terms,
        s.fence,
        uuid7(),
        s.at,
        BASE + 180 * MIN,
        (Window(slots[-1].end - min(20, width) * MIN, slots[-1].end),),
        policy,
    )


def plan_source(scene: Scenario, monkeypatch: pytest.MonkeyPatch) -> PlanSource:
    with scene.admin() as conn:
        conn.execute(
            "UPDATE dante.auth_session SET expires_at=%s WHERE auth_session_ref=%s",
            (BASE + timedelta(days=500), scene.ctx.principal.auth_session_ref),
        )
    monkeypatch.setattr(availability, "_now", scene.clock)
    return PlanSource(scene, plan_request(scene, 2, 60, 10))


@contextmanager
def expire_after_sql(
    scene: Scenario, panel: Panel, statement: str, *, occurrence: int = 1
) -> Iterator[Panel]:
    """Only the database-time grant expires. The untimed host grant stays valid."""
    boundary = scene.at + timedelta.resolution
    engine = scene.factory.kw["bind"].sync_engine
    expired = False

    class TimedPolicy:
        def current(self, owner: Owner, epoch: int) -> Fence | None:
            return panel.policy.current(owner, epoch)

        def current_at(self, owner: Owner, epoch: int, database_at: datetime) -> Fence | None:
            return self.current(owner, epoch) if database_at < boundary else None

        def profile(self, fence: Fence, watch: UUID | None) -> Profile:
            return panel.policy.profile(fence, watch)

    def advance(_conn: object, _cursor: object, sql: str, *args: object) -> None:
        nonlocal expired, occurrence
        if not expired and statement in " ".join(sql.split()):
            occurrence -= 1
            if not occurrence:
                expired = True
                scene.at = boundary

    event.listen(engine, "after_cursor_execute", advance)
    try:
        yield replace(panel, policy=TimedPolicy())
        assert expired, statement
    finally:
        event.remove(engine, "after_cursor_execute", advance)
