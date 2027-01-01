"""Personal availability through real native writers on disposable PostgreSQL."""

import asyncio
import secrets
from collections.abc import AsyncIterator
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Literal
from uuid import UUID, uuid7

import psycopg
import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.integration.temporal._u6_policy import enable_live_capture
from tests.integration.temporal.support.life_area import ensure_test_life_area

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.context.service import DanteContextService
from dante.modules.temporal import availability
from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.availability import (
    AvailabilityEvidence,
    Question,
    Status,
    Window,
    assess,
    first_window,
    verify,
)
from dante.modules.temporal.availability_cycle import claim_step
from dante.modules.temporal.availability_guard import UnprotectedError, lock_roots, restartable
from dante.modules.temporal.availability_necessity import Freedom, Necessity, Problem, compare
from dante.modules.temporal.event_occurrence_policy import EventOccurrencePolicyApplication
from dante.modules.temporal.occurrence import OccurrenceApplication, OccurrencePersistenceError
from dante.modules.temporal.recurrence import CalendarRecurrence
from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
from dante.modules.temporal.routine import RoutineApplication
from dante.modules.temporal.routine_occurrence_materialization import (
    RoutineOccurrenceMaterializationApplication as Materializer,
)
from dante.modules.temporal.schedule import (
    AbsoluteIntervalPlacement,
    DateSpanPlacement,
    NamedZoneLocalIntervalPlacement,
    TemporalScheduleApplication,
)
from dante.modules.temporal.session_runtime import SessionApplication
from dante.platform.database.references import NativeRef
from dante.platform.database.runtime import create_database_runtime
from dante.platform.time import AmbiguousLocalTimeError, NonexistentLocalTimeError

pytestmark = pytest.mark.postgres
ZONE = "Europe/Rome"
START = datetime(2027, 1, 14, 14, tzinfo=UTC)
MIN = timedelta(minutes=1)
QUESTION = Question(Window(START, START + 60 * MIN), 45, ZONE)
DEADLINE = datetime(2099, 1, 1, tzinfo=UTC)


@dataclass
class Calendar:
    factory: async_sessionmaker[AsyncSession]
    ctx: DanteContext
    area: UUID
    db: Any

    async def read(self, q: Question = QUESTION) -> AvailabilityEvidence:
        async with self.factory.begin() as s:
            return await assess(s, self.ctx, q, until=DEADLINE)

    async def create(self, start: datetime = START) -> Any:
        return await TemporalActivityApplication(self.factory).create_activity_with_schedule(
            self_person_ref=self.ctx.self_person_ref,
            life_area_ref=self.area,
            operation_id=f"availability:{uuid7()}",
            title="Not for export",
            placement=AbsoluteIntervalPlacement(start, start + 40 * MIN),
        )

    def admin(self) -> psycopg.Connection[Any]:
        return psycopg.connect(
            **self.db.connection_kwargs(self.db.cluster.admin_user, self.db.cluster.admin_password)
        )


@pytest_asyncio.fixture
async def calendar(migrated_database: Any) -> AsyncIterator[Calendar]:
    db = migrated_database
    # Exactly one parent and one child. Even concurrent checkpoints have
    # to reserve both connections before entering a source gate.
    runtime = create_database_runtime(
        db.runtime_settings().model_copy(
            update={"pool_size": 2, "max_overflow": 0, "pool_timeout_seconds": 5.0}
        )
    )
    try:
        now = datetime.now(UTC)
        user = Principal(uuid7(), uuid7(), now, now)
        with psycopg.connect(
            **db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
        ) as conn:
            conn.execute(
                "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES(%s,'active',%s)",
                (user.account_ref, now),
            )
            conn.execute(
                """INSERT INTO dante.auth_session(auth_session_ref,account_ref,secret_verifier,created_at,authenticated_at,recent_auth_at,last_user_activity_at,expires_at)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    user.auth_session_ref,
                    user.account_ref,
                    secrets.token_bytes(32),
                    now,
                    now,
                    now,
                    now,
                    now + timedelta(days=1),
                ),
            )
        factory = runtime.session_factory
        ctx = await DanteContextService(factory).resolve(principal=user, device_zone_id=ZONE)
        yield Calendar(factory, ctx, ensure_test_life_area(db, ctx.self_person_ref), db)
    finally:
        await runtime.dispose()


def test_half_open_union_real_duration_and_civil_ambiguity() -> None:
    span = Window(START, START + 90 * MIN)
    q = Question(span, 45, ZONE)
    blocks = (
        Window(START - 60 * MIN, START + 45 * MIN),
        Window(START, START + 10 * MIN),
        Window(span.end, span.end + MIN),
    )
    assert first_window(q, blocks) == Window(START + 45 * MIN, span.end)
    assert first_window(replace(q, before=15 * MIN), blocks) is None
    assert first_window(replace(q, after=15 * MIN), blocks) is None
    first = datetime.fromisoformat("2027-10-31T02:10:00+02:00")
    second = datetime.fromisoformat("2027-10-31T02:10:00+01:00")
    assert Question.civil(first, second, ZONE, 60).span.end - first == 60 * MIN
    with pytest.raises(AmbiguousLocalTimeError):
        Question.civil(first.replace(tzinfo=None), second, ZONE, 60)
    with pytest.raises(NonexistentLocalTimeError):
        Question.civil(datetime.fromisoformat("2027-03-28T02:30"), second, ZONE, 60)
    with pytest.raises(ValueError, match="offset_mismatch"):
        Question.civil(START, second, ZONE, 60)


@pytest.mark.asyncio
async def test_empty_root_and_denial_do_not_disclose_the_calendar(calendar: Calendar) -> None:
    evidence = await calendar.read()
    assert evidence.status == Status.WINDOW
    assert evidence.first == Window(START, START + 45 * MIN)
    assert evidence.basis
    assert not evidence.basis.occupied
    async with calendar.factory.begin() as db:
        other = replace(calendar.ctx, self_person_ref=NativeRef(uuid7()))
        denied = await assess(db, other, QUESTION, until=DEADLINE)
        assert denied.status == Status.DENIED
        assert not denied.basis
        assert not denied.first
        expired = await assess(db, calendar.ctx, QUESTION, until=datetime(2000, 1, 1, tzinfo=UTC))
        assert not expired.complete
        assert expired.limit == "deadline"
        with pytest.raises(UnprotectedError):
            await lock_roots(db, calendar.ctx.self_person_ref, uuid7())
    with calendar.admin() as conn:
        conn.execute(
            "UPDATE dante.account_application_context SET timezone_mode='fixed',fixed_zone_id='Europe/Rome' WHERE account_ref=%s",
            (calendar.ctx.principal.account_ref,),
        )
    current = await calendar.read()
    assert current.basis
    assert current.basis.roots[0].membership == evidence.basis.roots[0].membership + 1
    async with calendar.factory.begin() as db:
        assert not await verify(db, calendar.ctx, evidence, until=DEADLINE)


@pytest.mark.asyncio
@pytest.mark.parametrize("offset", [0, 45, 60])
async def test_first_insert_invalidates_retained_empty_calendar(
    calendar: Calendar, offset: int
) -> None:
    empty = await calendar.read()
    assert empty.first == Window(START, START + 45 * MIN)
    assert empty.basis
    assert empty.basis.occupied == ()
    async with calendar.factory.begin() as db:
        assert await verify(db, calendar.ctx, empty, until=DEADLINE)

    await calendar.create(START + offset * MIN)
    current = await calendar.read()
    assert current.basis
    assert current.basis.roots[0].basis == empty.basis.roots[0].basis + 1
    assert len(current.basis.occupied) == int(offset < 60)
    assert current.first == (None if offset == 0 else empty.first)
    async with calendar.factory.begin() as db:
        assert not await verify(db, calendar.ctx, empty, until=DEADLINE)
        assert await verify(db, calendar.ctx, current, until=DEADLINE)


@pytest.mark.asyncio
async def test_empty_interval_insert_is_reloaded_after_guard_wait(calendar: Calendar) -> None:
    old = await calendar.read()
    assert old.status == Status.WINDOW
    # Hold the real writer transaction after native authoring. Observe an
    # actual lock wait before committing rather than ordering by sleeps.
    async with calendar.factory.begin() as writer:
        joined = async_sessionmaker(
            await writer.connection(), join_transaction_mode="create_savepoint"
        )
        await replace(calendar, factory=joined).create()
        async with calendar.factory() as reader:
            await reader.begin()
            pid = await reader.scalar(text("SELECT pg_backend_pid()"))
            task = asyncio.create_task(assess(reader, calendar.ctx, QUESTION, until=DEADLINE))
            try:
                async with asyncio.timeout(8):
                    # Only PostgreSQL observes a competing backend entering its lock queue.
                    while not await writer.scalar(
                        text("SELECT pg_backend_pid()=ANY(pg_blocking_pids(:pid))"), {"pid": pid}
                    ):
                        if task.done():
                            pytest.fail(f"Reader did not wait: {task.result()}")
                        await asyncio.sleep(0.01)
                await writer.commit()
                current = await task
            finally:
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
    assert current.status == Status.NO_WINDOW
    assert current.first is None
    assert old.basis
    assert current.basis
    assert current.basis.roots[0].basis == old.basis.roots[0].basis + 1
    assert "Not for export" not in repr(current)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("case", "attempts", "status"),
    [
        ("insert", 2, Status.NO_WINDOW),
        ("scope", 2, Status.DENIED),
        ("exhausted", 3, Status.UNKNOWN),
        ("cancelled", 1, Status.UNKNOWN),
    ],
)
async def test_retry_recalculates_the_window_in_a_new_transaction(
    calendar: Calendar,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    attempts: int,
    status: Status,
) -> None:
    transactions: list[str] = []

    async def interrupted(
        db: AsyncSession, ctx: DanteContext, request: Question, *, until: datetime
    ) -> AvailabilityEvidence:
        assert (ctx, request, until) == (calendar.ctx, QUESTION, DEADLINE)
        if len(transactions) == 1:
            if case == "insert":
                await calendar.create()
            elif case == "scope":
                with calendar.admin() as conn:
                    conn.execute(
                        "UPDATE dante.account_application_context SET timezone_mode='fixed',"
                        "fixed_zone_id='Europe/London' WHERE account_ref=%s",
                        (ctx.principal.account_ref,),
                    )
        xid = await db.scalar(text("SELECT pg_current_xact_id()::text"))
        assert xid
        assert xid not in transactions
        transactions.append(xid)
        result = await assess(db, ctx, request, until=until)
        if len(transactions) == 1 or case == "exhausted":
            assert result.status == Status.WINDOW
            assert result.first == Window(START, START + 45 * MIN)
            abort = {
                "scope": text("DO $$ BEGIN RAISE SQLSTATE '40P01'; END $$"),
                "cancelled": text("DO $$ BEGIN RAISE SQLSTATE '57014'; END $$"),
            }.get(case, text("DO $$ BEGIN RAISE SQLSTATE '40001'; END $$"))
            await db.execute(abort)
            pytest.fail("PostgreSQL did not abort the transaction")
        return result

    monkeypatch.setattr(availability, "assess", interrupted)
    result = await availability.observe(calendar.factory, calendar.ctx, QUESTION, until=DEADLINE)
    assert len(transactions) == attempts
    assert result.status == status
    assert result.first is None
    if status == Status.NO_WINDOW:
        assert result.basis
        assert result.basis.occupied
    else:
        assert result.basis is None
    if status == Status.UNKNOWN:
        assert result.limit == "source"


@pytest.mark.asyncio
async def test_serializable_snapshot_cannot_certify_a_concurrent_insert(calendar: Calendar) -> None:
    async def fixed_snapshot() -> None:
        async with calendar.factory.begin() as db:
            await db.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
            await db.execute(text("SELECT txid_current_snapshot()"))
            await calendar.create()
            await assess(db, calendar.ctx, QUESTION, until=DEADLINE)

    with pytest.raises(DBAPIError) as caught:
        await fixed_snapshot()
    assert restartable(caught.value)
    assert (await calendar.read()).status == Status.NO_WINDOW


@pytest.mark.asyncio
async def test_session_and_off_window_changes_invalidate_an_unchanged_solution(
    calendar: Calendar,
) -> None:
    item = await calendar.create(START + timedelta(days=1))
    actor = calendar.ctx.self_person_ref
    ref = item.activity.activity_ref
    await enable_live_capture(calendar.factory, actor=actor, activity_ref=ref)
    before = await calendar.read()
    start = SessionApplication(calendar.factory).start
    await start(
        self_person_ref=actor,
        subject_kind="activity",
        subject_native_ref=ref,
        operation_id="protected:start",
    )
    after = await calendar.read()
    assert after.first == before.first
    assert before.complete
    assert before.basis != after.basis
    await start(
        self_person_ref=actor,
        subject_kind="activity",
        subject_native_ref=ref,
        operation_id="protected:start",
    )
    async with calendar.factory.begin() as db:
        assert not await verify(db, calendar.ctx, before, until=DEADLINE)
        assert await verify(db, calendar.ctx, after, until=DEADLINE)


@pytest.mark.asyncio
async def test_unqualified_day_and_disabled_writer_are_not_negative_proofs(
    calendar: Calendar,
) -> None:
    await TemporalActivityApplication(calendar.factory).create_activity_with_schedule(
        self_person_ref=calendar.ctx.self_person_ref,
        life_area_ref=calendar.area,
        operation_id="protected:day",
        title="Day",
        placement=DateSpanPlacement(START.date(), START.date() + timedelta(days=1)),
    )
    reading = await calendar.read()
    assert reading.status == Status.UNKNOWN
    assert reading.limit == "day_policy"
    with calendar.admin() as conn:
        conn.execute("ALTER TABLE dante.schedule DISABLE TRIGGER av_schedule")
    try:
        assert (await calendar.read()).limit == "writer"
    finally:
        with calendar.admin() as conn:
            conn.execute("ALTER TABLE dante.schedule ENABLE TRIGGER av_schedule")


def _daily_rule() -> CalendarRecurrence:
    return CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="open",
        expected_occurrence_count=None,
        effective_from=date(2027, 1, 13),
        effective_until=None,
        pattern_code="daily",
        interval_count=1,
        clock_basis_code="named_zone",
        zone_id=ZONE,
        pattern_anchor_date=None,
        wall_times=(time(10),),
        weekdays=(),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy="skip_civil_candidate",
        ambiguous_local_time_policy="earlier",
    )


@pytest.mark.asyncio
async def test_interruption_generation_and_exception_from_another_day(
    calendar: Calendar, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory = calendar.factory
    actor = calendar.ctx.self_person_ref
    rule = _daily_rule()
    created = await RecurringAuthoringApplication(factory).create_event(
        self_person_ref=actor,
        operation_id="protected:event",
        title="Series",
        life_area_intent=None,
        agenda_parts=(),
        description=None,
        location=None,
        item_color_code=None,
        recurrence=rule,
    )
    await EventOccurrencePolicyApplication(factory).set(
        self_person_ref=actor,
        event_ref=created.source_ref,
        placement_kind="timed",
        duration_minutes=60,
        duration_days=None,
        reminder_lead_minutes=None,
    )
    assert (await calendar.read()).limit == "unproven_expansion"

    async def run() -> None:
        await Materializer(factory).checkpoint_window(
            self_person_ref=actor,
            operation_id="protected:checkpoint",
            start_date=date(2027, 1, 13),
            end_date_exclusive=date(2027, 1, 15),
            effective_zone_id=ZONE,
        )

    async def interrupted(*args: Any, **kwargs: Any) -> None:
        raise OccurrencePersistenceError

    with monkeypatch.context() as patch:
        patch.setattr(Materializer, "_apply_event_policy", interrupted)
        with pytest.raises(OccurrencePersistenceError):
            await run()
    assert (await calendar.read()).limit == "pending"
    with calendar.admin() as conn:
        old = conn.execute(
            "SELECT operation_id FROM dante.availability_cycle WHERE self_person_ref=%s AND phase='pending'",
            (actor,),
        ).fetchone()
        assert old
    await run()
    async with factory.begin() as s:
        with pytest.raises(UnprotectedError):
            await claim_step(s, actor, created.source_ref, old[0], 1)
    prior = await calendar.read()
    assert prior.status == Status.WINDOW, prior
    async with asyncio.timeout(15):
        await asyncio.gather(run(), run())
    assert (await calendar.read()).basis == prior.basis
    with calendar.admin() as conn:
        original = conn.execute(
            """SELECT s.schedule_ref,h.material_state_ref,g.occurrence_ref
            FROM dante.occurrence_generation g JOIN dante.schedule s ON s.subject_native_ref=g.occurrence_ref
            JOIN dante.schedule_placement_current_history h USING(schedule_ref)
            JOIN dante.occurrence_generation_calendar c USING(occurrence_ref)
            WHERE g.source_native_ref=%s AND h.current_until_at IS NULL AND c.generated_date='2027-01-13'""",
            (created.source_ref,),
        ).fetchone()
        assert original
    await TemporalScheduleApplication(factory).revise_schedule(
        self_person_ref=actor,
        operation_id="protected:exception",
        schedule_ref=original[0],
        expected_material_state_ref=original[1],
        placement=AbsoluteIntervalPlacement(START, START + 60 * MIN),
    )
    moved = await calendar.read()
    assert moved.status == Status.NO_WINDOW
    assert moved.basis
    assert moved.basis.occupied[0].occurrence == original[2]
    async with factory.begin() as s:
        assert not await verify(s, calendar.ctx, prior, until=DEADLINE)


@pytest.mark.asyncio
async def test_two_roots_follow_person_order_and_a_direct_transfer_invalidates_both(
    calendar: Calendar,
) -> None:
    first = calendar.ctx.self_person_ref
    second = uuid7()
    with calendar.admin() as conn:
        conn.execute("INSERT INTO dante.person VALUES (%s)", (second,))
        conn.execute("INSERT INTO dante.native_address VALUES (%s,'person')", (second,))

    async def acquire(a: UUID, b: UUID) -> tuple[UUID, ...]:
        async with calendar.factory.begin() as s:
            return tuple(r.person for r in await lock_roots(s, a, b, a))

    expected = tuple(sorted((first, second)))
    assert list(await asyncio.gather(acquire(first, second), acquire(second, first))) == [
        expected,
        expected,
    ]
    created = await calendar.create()
    with calendar.admin() as conn:
        # Owner maintenance can enter below the Python service. Roll it
        # back after inspecting both OLD and NEW routes in the transaction.
        def revisions() -> dict[UUID, int]:
            return dict(
                conn.execute("SELECT self_person_ref,basis_rev FROM dante.availability_guard")
            )

        before = revisions()
        conn.execute(
            "UPDATE dante.activity_intention SET self_person_ref=%s WHERE activity_ref=%s",
            (second, created.activity.activity_ref),
        )
        after = revisions()
        assert {k for k in after if after[k] != before[k]} == {first, second}
        conn.rollback()
        assert revisions() == before
    async with calendar.factory.begin() as s:
        assert not await s.scalar(
            text(
                "SELECT has_column_privilege('dante.availability_guard','epoch','UPDATE') "
                "OR has_column_privilege('dante.availability_guard','basis_rev','UPDATE') "
                "OR has_function_privilege('dante.invalidate_availability()','EXECUTE')"
            )
        )


@pytest.mark.asyncio
async def test_freed_alternative_outside_the_target_and_changed_epoch_require_new_evidence(
    calendar: Calendar,
) -> None:
    item = await calendar.create(START + timedelta(days=1))
    prior = await calendar.read()
    assert prior.status == Status.WINDOW
    await TemporalScheduleApplication(calendar.factory).unschedule(
        self_person_ref=calendar.ctx.self_person_ref,
        operation_id="protected:release",
        schedule_ref=item.schedule.schedule_ref,
        expected_material_state_ref=item.schedule.material_state_ref,
    )
    current = await calendar.read()
    assert current.first == prior.first
    async with calendar.factory.begin() as db:
        assert not await verify(db, calendar.ctx, prior, until=DEADLINE)
        assert await verify(db, calendar.ctx, current, until=DEADLINE)
    with calendar.admin() as conn:
        conn.execute(
            "UPDATE dante.availability_guard SET epoch=epoch+1 WHERE self_person_ref=%s",
            (calendar.ctx.self_person_ref,),
        )
    async with calendar.factory.begin() as db:
        assert not await verify(db, calendar.ctx, current, until=DEADLINE)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("day", "hours"), [(date(2027, 3, 28), 23), (date(2027, 10, 31), 25), (date(2027, 5, 20), 24)]
)
async def test_personal_day_closes_at_the_next_civil_midnight(
    calendar: Calendar, day: date, hours: int
) -> None:
    from dante.modules.temporal.availability import personal_day

    tomorrow = day + timedelta(days=1)
    whole = Question.civil(
        datetime.combine(day, time()), datetime.combine(tomorrow, time()), ZONE, hours * 60
    )
    assert whole.span.end - whole.span.start == timedelta(hours=hours)
    assert (await calendar.read(whole)).first == whole.span
    await calendar.create(whole.span.end - MIN)
    assert (await calendar.read(whole)).status == Status.NO_WINDOW
    async with calendar.factory.begin() as db:
        current = await personal_day(db, calendar.ctx, day)
        following = await personal_day(db, calendar.ctx, tomorrow)
        assert current
        assert following
        assert current.request.span == whole.span
        assert following.request.span.start == whole.span.end
        (last,) = current.occupied
        (first,) = following.occupied
        assert last.schedule == first.schedule
        assert last.state == first.state
        assert last.interval.start == whole.span.end - MIN
        assert first.interval.end == whole.span.end + 39 * MIN


@pytest.mark.asyncio
async def test_dual_zone_fold_and_previous_day_carry_in_keep_absolute_bounds(
    calendar: Calendar,
) -> None:
    first = datetime.fromisoformat("2027-10-31T02:10:00+02:00")
    second = datetime.fromisoformat("2027-10-31T02:10:00+01:00")
    slot = NamedZoneLocalIntervalPlacement(
        first.replace(tzinfo=None),
        datetime.fromisoformat("2027-10-31T01:10"),
        ZONE,
        disambiguation="earlier",
        end_zone_id="UTC",
    )
    await TemporalActivityApplication(calendar.factory).create_activity_with_schedule(
        self_person_ref=calendar.ctx.self_person_ref,
        life_area_ref=calendar.area,
        operation_id="protected:fold",
        title="Fold",
        placement=slot,
    )
    proof = await calendar.read(Question.civil(first, second, ZONE, 60))
    assert proof.status == Status.NO_WINDOW
    assert proof.basis
    (block,) = proof.basis.occupied
    assert (block.origin, block.destination) == (ZONE, "UTC")
    assert block.interval.end - block.interval.start == 60 * MIN
    midnight = datetime.fromisoformat("2027-01-14T00:00:00+01:00")
    await calendar.create(midnight - 10 * MIN)
    carry = await calendar.read(Question(Window(midnight, midnight + 60 * MIN), 30, ZONE))
    assert carry.first == Window(midnight + 30 * MIN, midnight + 60 * MIN)


@pytest.mark.asyncio
async def test_fixed_target_allows_other_moves_and_budget_never_proves_necessity(
    calendar: Calendar,
) -> None:
    x = await calendar.create()
    y = await calendar.create(START + 40 * MIN)
    evidence = await calendar.read(Question(Window(START, START + 200 * MIN), 40, ZONE))
    assert evidence.complete
    job = Question(Window(START, START + 80 * MIN), 40, ZONE)
    destination = Window(START + 80 * MIN, START + 120 * MIN)
    target = Freedom(
        x.schedule.schedule_ref, (destination, Window(destination.end, destination.end + 40 * MIN))
    )
    other = Freedom(y.schedule.schedule_ref, (destination,))
    problem = Problem(evidence, job, target.schedule, (target, other), True, uuid7())
    fixed = compare(problem, limit=6)
    assert fixed.status == Necessity.FIXED_FEASIBLE
    assert fixed.changes == ((other.schedule, destination),)
    constrained = replace(problem, movable=(target,))
    assert compare(constrained, limit=2).status == Necessity.UNKNOWN
    assert compare(replace(constrained, exact_domain=False), limit=3).status == Necessity.UNKNOWN
    assert compare(constrained, limit=3).status == Necessity.MUST_MOVE
    impossible = replace(constrained, movable=(Freedom(target.schedule, ()),))
    assert compare(impossible, limit=1).status == Necessity.NO_SOLUTION
    await TemporalScheduleApplication(calendar.factory).unschedule(
        self_person_ref=calendar.ctx.self_person_ref,
        operation_id="protected:unlock",
        schedule_ref=y.schedule.schedule_ref,
        expected_material_state_ref=y.schedule.material_state_ref,
    )
    async with calendar.factory.begin() as s:
        assert not await verify(s, calendar.ctx, constrained.calendar, until=DEADLINE)


@pytest.mark.asyncio
@pytest.mark.parametrize("entry", ["native", "routine", "event"])
async def test_source_creation_waits_for_checkpoint_root_before_locking_person(
    calendar: Calendar, entry: str
) -> None:
    actor = calendar.ctx.self_person_ref
    operation = f"availability:source:{entry}"
    rule = CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="open",
        expected_occurrence_count=None,
        effective_from=START.date(),
        effective_until=None,
        pattern_code="daily",
        interval_count=1,
        clock_basis_code="floating_local",
        zone_id=None,
        pattern_anchor_date=None,
        wall_times=(time(10),),
        weekdays=(),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy=None,
        ambiguous_local_time_policy=None,
    )

    async def create() -> tuple[UUID, bool]:
        if entry == "native":
            source = await RoutineApplication(calendar.factory).create(
                self_person_ref=actor,
                operation_id=operation,
                title="Source",
                life_area_ref=None,
                starts_on=START.date(),
            )
            return source.routine_ref, source.replayed
        author = RecurringAuthoringApplication(calendar.factory)
        method = author.create_routine if entry == "routine" else author.create_event
        result = await method(
            self_person_ref=actor,
            operation_id=operation,
            title="Source",
            life_area_intent=None,
            recurrence=rule,
        )
        return result.source_ref, result.replayed

    # Hold the checkpoint's first row lock. If the writer took person first,
    # NOWAIT detects the inverted order without requiring a deadlock victim.
    async with calendar.factory.begin() as checkpoint:
        await lock_roots(checkpoint, actor)
        waiting = asyncio.create_task(create())
        try:
            async with asyncio.timeout(8):
                while not await checkpoint.scalar(
                    text("""
                        SELECT EXISTS (SELECT FROM pg_locks
                         WHERE NOT granted
                           AND pg_backend_pid()=ANY(pg_blocking_pids(pid)))
                    """)
                ):
                    if waiting.done():
                        pytest.fail(f"Writer bypassed the root: {waiting.result()}")
                    await asyncio.sleep(0.01)
            with calendar.admin() as admin:
                assert admin.execute(
                    "SELECT person_ref FROM dante.person WHERE person_ref=%s FOR UPDATE NOWAIT",
                    (actor,),
                ).fetchone() == (actor,)
            await checkpoint.commit()
            ref, replayed = await waiting
        finally:
            if not waiting.done():
                waiting.cancel()
                await asyncio.gather(waiting, return_exceptions=True)
    assert not replayed
    async with calendar.factory.begin() as db:
        committed = await lock_roots(db, actor)
    assert await create() == (ref, True)
    async with calendar.factory.begin() as db:
        assert await lock_roots(db, actor) == committed


@pytest.mark.asyncio
@pytest.mark.parametrize("owner", ["event", "routine"])
async def test_explicit_skips_cover_only_exact_owned_calendar_candidates(
    calendar: Calendar,
    owner: Literal["event", "routine"],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    actor = calendar.ctx.self_person_ref
    author = RecurringAuthoringApplication(calendar.factory)
    method = author.create_routine if owner == "routine" else author.create_event
    rule = replace(_daily_rule(), wall_times=(time(10), time(16)))
    first = rule.effective_from
    stop = first + timedelta(days=2)
    result = await method(
        self_person_ref=actor,
        operation_id="skips:create",
        title="Series",
        life_area_intent=None,
        recurrence=rule,
    )
    native = OccurrenceApplication(calendar.factory)
    batch = await native.checkpoint(
        owner=owner,
        self_person_ref=actor,
        source_ref=result.source_ref,
        operation_id="skips:checkpoint",
        start_date=first,
        end_date_exclusive=stop,
        effective_zone_id=ZONE,
    )
    assert len(batch.occurrences) == 4
    for i, item in enumerate(batch.occurrences):
        assert (await calendar.read()).limit == "unproven_expansion"
        await native.skip(
            self_person_ref=actor,
            occurrence_ref=item.occurrence_ref,
            operation_id=f"skips:skip:{i}",
            reason="private",
        )
    proof = await calendar.read()
    assert proof.status == Status.WINDOW, proof.limit
    async with calendar.factory.begin() as db:

        async def repeated(*args: Any, **kwargs: Any) -> AvailabilityEvidence:
            current = await assess(*args, **kwargs)
            assert current.status == proof.status, current.limit
            assert current.basis == proof.basis
            assert current.first == proof.first
            assert current.observed >= proof.observed
            return current

        with monkeypatch.context() as checks:
            checks.setattr(availability, "assess", repeated)
            # Cross the driver's prepared-statement threshold with the same basis.
            for _ in range(8):
                assert await verify(db, calendar.ctx, proof, until=DEADLINE)

        async def sample(session: AsyncSession) -> datetime:
            return at

        with monkeypatch.context() as clock:
            clock.setattr(availability, "_now", sample)
            at = proof.observed
            assert await verify(db, calendar.ctx, proof, until=DEADLINE)
            at -= timedelta.resolution
            assert not await verify(db, calendar.ctx, proof, until=DEADLINE)
        for person, source, expected in (
            (actor, result.source_ref, 2),
            (uuid7(), result.source_ref, 0),
            (actor, uuid7(), 0),
        ):
            rows = (
                (
                    await db.execute(
                        text(
                            "SELECT * FROM dante.list_self_skipped_calendar_coordinates(:actor,CAST(:sources AS uuid[]),:start,:stop)"
                        ),
                        {
                            "actor": person,
                            "sources": [source],
                            "start": first,
                            "stop": first + timedelta(days=1),
                        },
                    )
                )
                .mappings()
                .all()
            )
            assert len(rows) == expected
            if expected:
                assert {row["generated_wall_time"] for row in rows} == set(rule.wall_times)
            for row in rows:
                assert row["generated_date"] == first
                assert "reason" not in row
    await calendar.create()
    assert (await calendar.read()).status == Status.NO_WINDOW
    async with calendar.factory.begin() as db:
        assert not await verify(db, calendar.ctx, proof, until=DEADLINE)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("day", "hours"), [(date(2027, 3, 28), 23), (date(2027, 10, 31), 25), (date(2027, 6, 9), 24)]
)
async def test_civil_range_has_one_protected_inventory_and_includes_carry_in(
    calendar: Calendar, monkeypatch: pytest.MonkeyPatch, day: date, hours: int
) -> None:
    from dante.platform.time import local_day_utc_bounds

    start, _ = local_day_utc_bounds(day, ZONE)
    last = day + timedelta(days=6)
    _, end = local_day_utc_bounds(last, ZONE)
    await calendar.create(start - 40 * MIN)
    await calendar.create(start - MIN)
    await calendar.create(end - MIN)
    await calendar.create(end)
    calls = 0
    from dante.modules.temporal.availability_sources import placements as original

    async def read(*args: Any, **kwargs: Any) -> Any:
        nonlocal calls
        calls += 1
        return await original(*args, **kwargs)

    monkeypatch.setattr(availability, "placements", read)
    async with calendar.factory.begin() as db:
        result = await availability.personal_period(db, calendar.ctx, day, 7)
        assert result
        assert calls == 1
        assert result.request.span == Window(start, end)
        assert end - start == timedelta(hours=hours + 6 * 24)
        assert {o.interval.start for o in result.occupied} == {start - MIN, end - MIN}
        assert len({o.subject for o in result.occupied}) == 2
        for invalid in (False, 0, -1, 100000):
            with pytest.raises(ValueError, match="invalid civil horizon"):
                await availability.personal_period(db, calendar.ctx, day, invalid)
        assert calls == 1


@pytest.mark.parametrize(
    ("zone", "left", "right", "minutes"),
    [
        ("Europe/Rome", "2027-10-31T02:15:00+02:00", "2027-10-31T02:45:00+01:00", 90),
        ("America/New_York", "2027-11-07T01:10:00-04:00", "2027-11-07T01:55:00-05:00", 105),
        ("Australia/Lord_Howe", "2027-04-04T01:35:00+11:00", "2027-04-04T01:55:00+10:30", 50),
    ],
)
def test_each_repeated_boundary_needs_an_offset_before_counting_elapsed_minutes(
    zone: str, left: str, right: str, minutes: int
) -> None:
    start, end = map(datetime.fromisoformat, (left, right))
    request = Question.civil(start, end, zone, minutes)
    assert request.span.end - request.span.start == minutes * MIN
    assert first_window(request, ()) == request.span
    for a, b in (
        (start.replace(tzinfo=None), end),
        (start, end.replace(tzinfo=None)),
        (start.replace(tzinfo=None), end.replace(tzinfo=None)),
    ):
        with pytest.raises(AmbiguousLocalTimeError):
            Question.civil(a, b, zone, minutes)
    with pytest.raises(ValueError, match="invalid_duration"):
        Question.civil(start, end, zone, minutes + 1)


@pytest.mark.asyncio
async def test_real_dual_zone_placement_spans_both_passages_in_the_owner_inventory(
    calendar: Calendar,
) -> None:
    start = datetime.fromisoformat("2027-10-31T02:15+02:00")
    end = datetime.fromisoformat("2027-10-31T02:45+01:00")
    slot = NamedZoneLocalIntervalPlacement(
        start.replace(tzinfo=None),
        end.astimezone(UTC).replace(tzinfo=None),
        ZONE,
        disambiguation="earlier",
        end_zone_id="UTC",
    )
    placed = await TemporalActivityApplication(calendar.factory).create_activity_with_schedule(
        self_person_ref=calendar.ctx.self_person_ref,
        life_area_ref=calendar.area,
        operation_id="calendar:fold-crossing",
        title="Trasferimento",
        placement=slot,
    )
    proof = await calendar.read(Question.civil(start, end, ZONE, 90))
    assert proof.status == Status.NO_WINDOW
    assert proof.basis
    async with calendar.factory.begin() as db:
        horizon = await availability.personal_period(
            db, calendar.ctx, start.date() - timedelta(days=1), 3
        )
        assert horizon
        assert horizon.occupied == proof.basis.occupied
        (actual,) = horizon.occupied
        assert actual.schedule == placed.schedule.schedule_ref
        assert actual.subject == placed.activity.activity_ref
        assert (actual.origin, actual.destination) == (ZONE, "UTC")
        assert actual.interval == Window(start, end)
        assert actual.interval.end - actual.interval.start == 90 * MIN


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    [
        "conditional",
        "column",
        "function",
        "path",
        "invoker",
    ],
)
async def test_partial_writer_never_certifies_an_empty_or_retained_window(
    calendar: Calendar, change: str
) -> None:
    """Disposable catalog drift. Keep names, routine signature, arguments and event bits."""
    prior = await calendar.read()
    assert prior.status is Status.WINDOW
    trigger = change in {"conditional", "column"}
    with calendar.admin() as conn:
        if trigger:
            restore = """CREATE OR REPLACE TRIGGER av_schedule AFTER INSERT OR UPDATE OR DELETE
                ON dante.schedule FOR EACH ROW
                EXECUTE FUNCTION dante.invalidate_availability('subject_native_ref','subject')"""
            if change == "conditional":
                conn.execute("""CREATE OR REPLACE TRIGGER av_schedule AFTER INSERT OR UPDATE OR DELETE
                ON dante.schedule FOR EACH ROW WHEN (false)
                EXECUTE FUNCTION dante.invalidate_availability('subject_native_ref','subject')""")
            else:
                conn.execute("""CREATE OR REPLACE TRIGGER av_schedule AFTER INSERT OR UPDATE OF schedule_ref OR DELETE
                ON dante.schedule FOR EACH ROW
                EXECUTE FUNCTION dante.invalidate_availability('subject_native_ref','subject')""")
        else:
            row = conn.execute(
                "SELECT pg_get_functiondef('dante.invalidate_availability()'::regprocedure)"
            ).fetchone()
            assert row
            restore = row[0]
            if change == "function":
                conn.execute("""CREATE OR REPLACE FUNCTION dante.invalidate_availability() RETURNS trigger
                   LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, dante, pg_temp
                   AS $$ BEGIN RETURN NULL; END $$""")
            elif change == "path":
                conn.execute(
                    "ALTER FUNCTION dante.invalidate_availability() SET search_path TO pg_catalog, dante"
                )
            else:
                conn.execute("ALTER FUNCTION dante.invalidate_availability() SECURITY INVOKER")
    try:
        reading = await calendar.read()
        assert reading.status is Status.UNKNOWN
        assert reading.limit == "writer"
        assert reading.basis is None
        assert reading.first is None
        async with calendar.factory.begin() as db:
            assert not await verify(db, calendar.ctx, prior, until=DEADLINE)
    finally:
        with calendar.admin() as conn:
            conn.execute(psycopg.sql.SQL(restore))
    assert (await calendar.read()).status is Status.WINDOW


@pytest.mark.asyncio
@pytest.mark.parametrize("occupied", [True, False])
async def test_last_authorization_wait_counts_towards_availability_deadline(
    calendar: Calendar, monkeypatch: pytest.MonkeyPatch, occupied: bool
) -> None:
    if occupied:
        await calendar.create()
    async with calendar.factory.begin() as db:
        scalar = db.scalar
        accesses = 0

        async def sample(session: AsyncSession) -> datetime:
            assert session is db
            return DEADLINE if accesses >= 3 else DEADLINE - timedelta(seconds=1)

        async def read(query: Any, *args: Any, **kwargs: Any) -> Any:
            nonlocal accesses
            result = await scalar(query, *args, **kwargs)
            if query is availability._ACCESS or query is availability._ENTER:
                accesses += 1
            return result

        monkeypatch.setattr(availability, "_now", sample)
        monkeypatch.setattr(db, "scalar", read)
        result = await assess(db, calendar.ctx, QUESTION, until=DEADLINE)
        assert accesses == 3
        assert result.status is Status.UNKNOWN
        assert result.limit == "deadline"
        assert result.first is None
        assert result.basis is None


@pytest.mark.asyncio
async def test_mixed_series_read_history_in_groups_without_skipping_the_last_source(
    calendar: Calendar, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.temporal import availability_sources

    actor = calendar.ctx.self_person_ref
    author = RecurringAuthoringApplication(calendar.factory)
    for i in range(7):
        method = author.create_routine if i % 2 else author.create_event
        await method(
            self_person_ref=actor,
            operation_id=f"history-{i}",
            title=f"Series {i}",
            life_area_intent=None,
            recurrence=replace(_daily_rule(), effective_from=date(2027, 2, 1)),
        )
    calls = 0

    async def read() -> AvailabilityEvidence:
        nonlocal calls
        calls = 0
        async with calendar.factory.begin() as db:
            execute = db.execute

            async def count(statement: Any, *args: Any, **kwargs: Any) -> Any:
                nonlocal calls
                if "_recurrence_history(" in str(statement):
                    calls += 1
                return await execute(statement, *args, **kwargs)

            monkeypatch.setattr(db, "execute", count)
            return await assess(db, calendar.ctx, QUESTION, until=DEADLINE)

    assert (await read()).status is Status.WINDOW
    assert calls == 1
    monkeypatch.setattr(availability_sources, "_HISTORY_BATCH", 3)
    assert (await read()).status is Status.WINDOW
    assert calls == 3
    await author.create_routine(
        self_person_ref=actor,
        operation_id="history-missing",
        title="Another",
        life_area_intent=None,
        recurrence=_daily_rule(),
    )
    incomplete = await read()
    assert incomplete.status is Status.UNKNOWN
    assert incomplete.limit == "unproven_expansion"
    assert calls == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("isolation", ["repeatable read", "serializable"])
@pytest.mark.parametrize("change", ["logout", "disable"])
async def test_fixed_snapshot_rejects_retired_authority_before_inventory(
    calendar: Calendar,
    monkeypatch: pytest.MonkeyPatch,
    isolation: str,
    change: str,
) -> None:
    principal = calendar.ctx.principal
    level = text(
        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
        if isolation == "repeatable read"
        else "SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"
    )

    async def inventory(*args: object) -> None:
        pytest.fail("A retired login reached private placements")

    async with calendar.factory.begin() as db:
        await db.execute(level)
        assert (await assess(db, calendar.ctx, QUESTION, until=DEADLINE)).complete

    monkeypatch.setattr(availability, "placements", inventory)

    async def read_after_change() -> None:
        async with calendar.factory.begin() as db:
            await db.execute(level)
            await db.execute(text("SELECT pg_current_snapshot()"))
            with calendar.admin() as conn:
                if change == "logout":
                    retired = conn.execute(
                        "UPDATE dante.auth_session SET revoked_at=clock_timestamp(),revocation_reason_code='logout' WHERE auth_session_ref=%s",
                        (principal.auth_session_ref,),
                    )
                else:
                    retired = conn.execute(
                        "UPDATE dante.account SET status_code='disabled',disabled_at=clock_timestamp() WHERE account_ref=%s",
                        (principal.account_ref,),
                    )
                assert retired.rowcount == 1
            await assess(db, calendar.ctx, QUESTION, until=DEADLINE)

    with pytest.raises(DBAPIError) as caught:
        await read_after_change()
    assert isinstance(caught.value.orig, psycopg.errors.SerializationFailure)
    assert restartable(caught.value)
    denied = await calendar.read()
    assert denied.status == Status.DENIED
    assert denied.basis is None
    assert denied.first is None
