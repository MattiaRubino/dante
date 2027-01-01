"""Owner-only continuous availability. An observation never reserves time."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from typing import Protocol
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import Integer, func, select, text
from sqlalchemy.engine import RowMapping
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.platform.time import (
    local_day_utc_bounds,
    normalize_utc_instant,
    resolve_local_time,
    validate_iana_timezone,
)

from .availability_guard import Root, UnprotectedError, lock_roots, restartable
from .availability_sources import IncompleteError, placements, verify_expansion
from .contracts import MAX_TIMELINE_WINDOW_DAYS
from .occurrence import OccurrenceCheckpointLimitError


class Status(StrEnum):
    WINDOW = "WINDOW"
    NO_WINDOW = "NO_WINDOW"
    UNKNOWN = "UNKNOWN"
    DENIED = "DENIED"


@dataclass(frozen=True, slots=True)
class Window:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "start", normalize_utc_instant(self.start))
        object.__setattr__(self, "end", normalize_utc_instant(self.end))
        if self.end <= self.start:
            raise ValueError("invalid_interval")


@dataclass(frozen=True, slots=True)
class Question:
    span: Window
    minutes: int
    zone: str
    before: timedelta = timedelta()
    after: timedelta = timedelta()

    def __post_init__(self) -> None:
        validate_iana_timezone(self.zone)
        if (
            type(self.minutes) is not int
            or self.minutes <= 0
            or (
                self.minutes > (self.span.end - self.span.start) // timedelta(minutes=1)
                or min(self.before, self.after) < timedelta()
            )
        ):
            raise ValueError("invalid_duration")

    @classmethod
    def civil(cls, start: datetime, end: datetime, zone: str, minutes: int) -> Question:
        """Require a valid wall time and, on a fold, an explicit matching offset."""

        def bound(t: datetime) -> datetime:
            if t.tzinfo is None:
                return resolve_local_time(t, zone)
            value = normalize_utc_instant(t)
            if value.astimezone(validate_iana_timezone(zone)).replace(tzinfo=None) != t.replace(
                tzinfo=None
            ):
                raise ValueError("offset_mismatch")
            return value

        return cls(Window(bound(start), bound(end)), minutes, zone)


@dataclass(frozen=True, slots=True)
class Occupation:
    schedule: UUID
    state: UUID
    occurrence: UUID | None
    interval: Window
    origin: str
    destination: str
    # Owner-side reconciliation only. Keep personal identifiers out of repr
    # and preserve fingerprints stored by existing availability consumers.
    subject: UUID = field(repr=False)


@dataclass(frozen=True, slots=True)
class Basis:
    roots: tuple[Root, ...]
    account: UUID
    session: UUID | None
    access_revision: int
    display_zone: str
    request: Question
    occupied: tuple[Occupation, ...]
    policy: str = "own_dante_calendar/continuous/v1"
    expansion: str = "native_calendar/v2"


@dataclass(frozen=True, slots=True)
class AvailabilityEvidence:
    status: Status
    observed: datetime
    basis: Basis | None = None
    first: Window | None = None
    limit: str | None = None

    def covers(
        self,
        account: UUID,
        person: UUID,
        session: UUID | None,
        display_zone: str,
        request: Question,
        *,
        until: datetime | None = None,
    ) -> bool:
        """A complete answer must be reproducible for the authorized request.

        Compare the owner's policy versions, not just the presence of a basis.
        The caller still owns the live lock and the authorization boundary.
        """
        basis = self.basis
        if (
            not isinstance(self.status, Status)
            or not self.complete
            or self.limit is not None
            or not isinstance(basis, Basis)
            or type(basis.roots) is not tuple
            or len(basis.roots) != 1
            or not isinstance(basis.roots[0], Root)
            or self.observed.utcoffset() is None
            or (until is not None and self.observed.astimezone(UTC) >= normalize_utc_instant(until))
            or type(basis.access_revision) is not int
            or basis.access_revision < 0
            or basis
            != Basis(
                basis.roots,
                account,
                session,
                basis.access_revision,
                display_zone,
                request,
                basis.occupied,
            )
        ):
            return False
        root = basis.roots[0]
        if (
            root.person != person
            or type(root.change) is not int
            or root.change < 0
            or any(type(n) is not int or n < 1 for n in (root.membership, root.basis, root.epoch))
            or type(basis.occupied) is not tuple
            or any(
                not isinstance(item, Occupation) or not isinstance(item.interval, Window)
                for item in basis.occupied
            )
        ):
            return False
        expected = first_window(request, tuple(item.interval for item in basis.occupied))
        return self.first == expected and (self.status is Status.WINDOW) == (expected is not None)

    def supports(
        self, ctx: DanteContext, request: Question, *, until: datetime | None = None
    ) -> bool:
        return self.covers(
            ctx.principal.account_ref,
            ctx.self_person_ref,
            ctx.principal.auth_session_ref,
            ctx.effective_zone_id,
            request,
            until=until,
        )

    @property
    def complete(self) -> bool:
        return self.status in (Status.WINDOW, Status.NO_WINDOW)


def first_window(request: Question, busy: tuple[Window, ...]) -> Window | None:
    """Clip the union. Equality is a valid fit, including at the right edge."""
    start = request.span.start
    end = request.span.end
    duration = timedelta(minutes=request.minutes)
    for block in sorted(busy, key=lambda item: item.start):
        left = max(start, block.start - request.before)
        right = min(end, block.end + request.after)
        if left >= right:
            continue
        if start + duration <= left:
            return Window(start, start + duration)
        start = max(start, right)
    return Window(start, start + duration) if start + duration <= end else None


def _instant(wall: datetime, zone: str, stored: datetime | None) -> datetime:
    if stored is None or stored.astimezone(ZoneInfo(zone)).replace(tzinfo=None) != wall:
        raise IncompleteError("civil_resolution")
    return stored


def _block(row: RowMapping, request: Question) -> Occupation | None:
    zone = request.zone
    left = (request.span.start - request.after).astimezone(ZoneInfo(zone)).date()
    right = (
        (request.span.end + request.before - timedelta(microseconds=1))
        .astimezone(ZoneInfo(zone))
        .date()
    )
    origin = destination = zone
    match row.form:
        case "absolute":
            origin = destination = "UTC"
            start, end = row.starts_at, row.ends_at
        case "named_zone_local":
            origin = row.zone_id
            destination = row.end_zone_id or origin
            start = _instant(row.starts_local_at, origin, row.resolved_start_at)
            end = _instant(row.ends_local_at, destination, row.resolved_end_at)
        case "floating_local":
            if row.floating_end is None:
                raise IncompleteError("open_interval")
            start = resolve_local_time(row.floating_start, zone)
            end = resolve_local_time(row.floating_end, zone)
        case "date_span":
            if row.first_day > right or row.after_day <= left:
                return None
            # A civil label alone is not a claim on the whole day.
            raise IncompleteError("day_policy")
        case "coarse_local_period":
            if not left <= row.local_date <= right:
                return None
            raise IncompleteError("coarse_time")
        case _:
            raise IncompleteError("form")
    if start is None or end is None:
        raise IncompleteError("open_interval")
    interval = Window(start, end)
    if (
        interval.end + request.after <= request.span.start
        or interval.start - request.before >= request.span.end
    ):
        return None
    if row.role_code == "planned":
        raise IncompleteError("planned_capacity")
    return Occupation(
        row.schedule_ref,
        row.material_state_ref,
        row.occurrence_ref,
        interval,
        origin,
        destination,
        row.subject,
    )


# Fingerprint of the 111 Dictionary bindings, ordered by table name (C).
# Each entry is table:hex(NUL-terminated trigger arguments), comma separated.
# The second fingerprint binds the actual PL/pgSQL body to revision 210.
# Check the definition once per inventory, not per trigger. Maintenance must
# still drain strong readers before changing any binding or its function.
_COVERED = text("""
 SELECT EXISTS (
   SELECT FROM pg_catalog.pg_proc p
   JOIN pg_catalog.pg_language l ON l.oid=p.prolang
   WHERE p.oid=to_regprocedure('dante.invalidate_availability()')
     AND p.prosecdef AND p.provolatile='v' AND l.lanname='plpgsql'
     AND p.proconfig=ARRAY['search_path=pg_catalog, dante, pg_temp']
     AND encode(sha256(convert_to(replace(p.prosrc, chr(13)||chr(10), chr(10)), 'UTF8')), 'hex')
        = '1b116e5b5c1fde81761291e5327f9204877d3a02c3b3f46fc9629e13f2ea30bc'
 ) AND count(*)=111 AND
     encode(sha256(convert_to(string_agg(c.relname||':'||encode(t.tgargs,'hex'),
       ',' ORDER BY c.relname COLLATE "C"),'UTF8')),'hex')
       = 'c91c4e8b6a2848d404e4fe583ebb7f540b39a46b1a68bbb56387701debe4cb1e' AND bool_and(t.tgenabled='O' AND t.tgname='av_'||c.relname
     AND t.tgqual IS NULL AND cardinality(t.tgattr)=0
     AND NOT t.tgisinternal AND NOT t.tgdeferrable
     AND t.tgtype=CASE WHEN c.relname='person' THEN 5 ELSE 29 END) AS covered,
     EXISTS(SELECT FROM dante.availability_cycle
            WHERE self_person_ref=:actor AND phase='pending') AS pending
 FROM pg_catalog.pg_trigger t
 JOIN pg_catalog.pg_class c ON c.oid=t.tgrelid
 WHERE t.tgfoid=to_regprocedure('dante.invalidate_availability()')
   AND c.relnamespace='dante'::regnamespace
""")
_ACCESS = text("""
 SELECT COALESCE(ctx.preferences_revision,0)
 FROM dante.account_application_context ctx
 JOIN dante.account a USING(account_ref)
 JOIN dante.auth_session s USING(account_ref)
 WHERE ctx.account_ref=:account AND ctx.self_person_ref=:actor AND a.status_code='active'
 AND s.auth_session_ref=:session AND s.revoked_at IS NULL AND s.expires_at>clock_timestamp()
 AND (ctx.fixed_zone_id IS NULL OR ctx.fixed_zone_id=:display)
 FOR SHARE OF ctx
""")


_SCHEDULED = text("""
 SELECT COALESCE(ctx.preferences_revision,0)
 FROM dante.account_application_context ctx
 JOIN dante.account a USING(account_ref)
 WHERE ctx.account_ref=:account AND ctx.self_person_ref=:actor AND a.status_code='active'
 AND (ctx.fixed_zone_id IS NULL OR ctx.fixed_zone_id=:display)
 FOR SHARE OF ctx
""")


# Only a fixed snapshot needs to pin the security rows. In READ COMMITTED
# a fresh access query must still be able to observe logout before delivery.
_FIXED_SNAPSHOT = select(
    func.current_setting("transaction_isolation").in_(("repeatable read", "serializable"))
)
_ENTER = _FIXED_SNAPSHOT.select_from(_ACCESS.columns(revision=Integer).subquery())
_ENTER_SCHEDULED = _FIXED_SNAPSHOT.select_from(_SCHEDULED.columns(revision=Integer).subquery())
_LOCK_ACCOUNT = text("SELECT dante.acquire_account_security_lock(:account)")
_LOCK_SESSION = text("""
    SELECT auth_session_ref FROM dante.auth_session
     WHERE account_ref=:account AND auth_session_ref=:session
       AND revoked_at IS NULL AND expires_at>clock_timestamp()
     FOR SHARE
""")


class ScheduledRead(Protocol):
    async def authorize(self, db: AsyncSession) -> tuple[UUID, UUID, Question, datetime]:
        """Verify and hold the owner, mandate, exact lease and revision until commit."""
        ...


async def assess_scheduled(db: AsyncSession, grant: ScheduledRead) -> AvailabilityEvidence:
    """No client-supplied scope, browser identity or sideloaded calendar query."""
    account, actor, query, until = await grant.authorize(db)
    result = await _assess(db, account, actor, None, query.zone, query, until, scheduled=True)
    if result.complete and not result.covers(account, actor, None, query.zone, query, until=until):
        return AvailabilityEvidence(Status.UNKNOWN, await _now(db), limit="basis")
    return result


async def assess(
    db: AsyncSession, ctx: DanteContext, request: Question, *, until: datetime
) -> AvailabilityEvidence:
    """Keep the caller's transaction open through a protected local decision.

    SQL failures propagate to the transaction boundary, never to a partial
    result. No solver, activation, provider call or native mutation here.
    """
    return await _assess(
        db,
        ctx.principal.account_ref,
        ctx.self_person_ref,
        ctx.principal.auth_session_ref,
        ctx.effective_zone_id,
        request,
        until,
    )


async def _assess(
    db: AsyncSession,
    account: UUID,
    actor: UUID,
    session: UUID | None,
    display: str,
    request: Question,
    until: datetime,
    *,
    scheduled: bool = False,
) -> AvailabilityEvidence:
    if not db.in_transaction():
        raise UnprotectedError
    deadline = normalize_utc_instant(until)
    access = _SCHEDULED if scheduled else _ACCESS
    params = {"account": account, "actor": actor, "session": session, "display": display}
    fixed = await db.scalar(_ENTER_SCHEDULED if scheduled else _ENTER, params)
    if fixed is None:
        return AvailabilityEvidence(Status.DENIED, await _now(db))
    if fixed:
        # The calendar guard cannot witness a changed Account or auth session.
        # PostgreSQL rejects a row changed since the snapshot with SQLSTATE 40001.
        await db.execute(_LOCK_ACCOUNT, params)
        if not scheduled and await db.scalar(_LOCK_SESSION, params) is None:
            return AvailabilityEvidence(Status.DENIED, await _now(db))
    try:
        roots = await lock_roots(db, actor)
    except UnprotectedError:
        return AvailabilityEvidence(Status.UNKNOWN, await _now(db), limit="guard")
    # New commands after FOR UPDATE. At fixed snapshots a changed guard
    # instead forces a serialization abort in PostgreSQL.
    revision = await db.scalar(access, params)
    at = await _now(db)
    if revision is None:
        return AvailabilityEvidence(Status.DENIED, at)
    if at >= deadline:
        return AvailabilityEvidence(Status.UNKNOWN, at, limit="deadline")
    covered, pending = (await db.execute(_COVERED, params)).one()
    if not covered:
        return AvailabilityEvidence(Status.UNKNOWN, at, limit="writer")
    if pending:
        return AvailabilityEvidence(Status.UNKNOWN, at, limit="pending")
    zone = ZoneInfo(request.zone)
    if max(request.before, request.after) > timedelta(days=MAX_TIMELINE_WINDOW_DAYS):
        return AvailabilityEvidence(Status.UNKNOWN, at, limit="horizon")
    try:
        end = (request.span.end + request.before - timedelta(microseconds=1)).astimezone(
            zone
        ).date() + timedelta(days=1)
        if (
            end - (request.span.start - request.after).astimezone(zone).date()
        ).days > MAX_TIMELINE_WINDOW_DAYS:
            return AvailabilityEvidence(Status.UNKNOWN, at, limit="horizon")
        rows = await placements(db, actor)
        await verify_expansion(
            db, actor, request.zone, end, {r.occurrence_ref for r in rows if r.occurrence_ref}
        )
        blocks = tuple(b for r in rows if (b := _block(r, request)) is not None)
        first = first_window(request, tuple(block.interval for block in blocks))
    except IncompleteError as exc:
        return AvailabilityEvidence(Status.UNKNOWN, at, limit=str(exc))
    except ValueError, ZoneInfoNotFoundError, OverflowError, OccurrenceCheckpointLimitError:
        return AvailabilityEvidence(Status.UNKNOWN, at, limit="unresolved")
    # The last access check can itself wait. Date the proof after that wait.
    current_revision = await db.scalar(access, params)
    at = await _now(db)
    if current_revision != revision:
        return AvailabilityEvidence(Status.DENIED, at)
    if at >= deadline:
        return AvailabilityEvidence(Status.UNKNOWN, at, limit="deadline")
    basis = Basis(
        roots,
        account,
        session,
        revision,
        display,
        request,
        blocks,
    )
    return AvailabilityEvidence(Status.WINDOW if first else Status.NO_WINDOW, at, basis, first)


async def personal_day(db: AsyncSession, ctx: DanteContext, day: date) -> Basis | None:
    return await personal_period(db, ctx, day, 1)


async def personal_period(
    db: AsyncSession, ctx: DanteContext, first: date, days: int
) -> Basis | None:
    """One protected inventory for an entire civil horizon, including carry-in."""
    if type(days) is not int or not 1 <= days <= MAX_TIMELINE_WINDOW_DAYS:
        raise ValueError("invalid civil horizon")
    # Interactive Home uses the authenticated session expiry, never a watch mandate.
    end = await db.scalar(
        text(
            "SELECT expires_at FROM dante.auth_session WHERE account_ref=:account AND auth_session_ref=:session AND revoked_at IS NULL"
        ),
        {"account": ctx.principal.account_ref, "session": ctx.principal.auth_session_ref},
    )
    if end is None:
        return None
    zone = ctx.effective_zone_id
    start, stop = local_day_utc_bounds(first, zone)
    if days > 1:
        _, stop = local_day_utc_bounds(first + timedelta(days=days - 1), zone)
    request = Question(Window(start, stop), 1, zone)
    result = await assess(db, ctx, request, until=end)
    return result.basis if result.supports(ctx, request, until=end) else None


async def _now(db: AsyncSession) -> datetime:
    value: datetime = (await db.execute(text("SELECT clock_timestamp()"))).scalar_one()
    return value


async def verify(
    db: AsyncSession, ctx: DanteContext, evidence: AvailabilityEvidence, *, until: datetime
) -> bool:
    """Revalidate the whole base, including *other* freed alternatives."""
    if not evidence.basis or not evidence.supports(ctx, evidence.basis.request, until=until):
        return False
    current = await assess(db, ctx, evidence.basis.request, until=until)
    return (
        current.supports(ctx, evidence.basis.request, until=until)
        and current.observed >= evidence.observed
        and current.status == evidence.status
        and current.basis == evidence.basis
        and current.first == evidence.first
    )


async def observe(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    request: Question,
    *,
    until: datetime,
) -> AvailabilityEvidence:
    """Stand-alone read only. No retries on uncertain commit or lost authority."""
    deadline = normalize_utc_instant(until)
    for attempt in range(3):
        try:
            async with factory.begin() as db:
                return await assess(db, ctx, request, until=deadline)
        except SQLAlchemyError as exc:
            if not restartable(exc) or attempt == 2 or datetime.now(UTC) >= deadline:
                break
    return AvailabilityEvidence(Status.UNKNOWN, datetime.now(UTC), limit="source")
