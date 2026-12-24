"""Owned recording projection. No schedule duration, title or inferred outcome."""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity

from .availability_guard import Root, lock_roots
from .execution_window import SessionPanelPauseRange
from .home_read_plan import prepare_home_read


@dataclass(frozen=True, slots=True)
class Attempt:
    session: UUID
    schedule: UUID | None
    revision: UUID
    start: datetime
    end: datetime | None
    active: tuple[tuple[datetime, datetime], ...]


@dataclass(frozen=True, slots=True)
class Recordings:
    root: Root
    versions: tuple[tuple[UUID, str], ...] = field(repr=False)
    attempts: dict[UUID, list[Attempt]] = field(repr=False)
    skipped: frozenset[UUID]


async def recordings(
    db: AsyncSession, ctx: DanteContext, refs: frozenset[UUID], *, max_attempts: int | None = None
) -> Recordings:
    """One current cut including empty targets, pauses, revisions and withdrawals."""
    person = ctx.self_person_ref
    (root,) = await lock_roots(db, person)
    await prepare_home_read(db)
    owned = frozenset(
        await db.scalars(
            select(Activity.activity_ref).where(
                Activity.self_person_ref == person,
                Activity.activity_ref.in_(refs),
                Activity.retired_at.is_(None),
            )
        )
    )
    if not owned or owned != refs:
        raise PermissionError("recording basis unavailable")
    args = {"actor": person, "refs": sorted(owned)}
    versions = await db.execute(
        text("""
        SELECT ref,dante.get_self_activity_recording_impact_hash(:actor,ref)
        FROM unnest(CAST(:refs AS uuid[])) AS ref ORDER BY ref
    """),
        args,
    )
    skipped = frozenset(
        await db.scalars(
            text("""
        SELECT activity_ref FROM dante.list_self_session_not_performed(:actor)
        WHERE activity_ref=ANY(CAST(:refs AS uuid[])) AND planned_schedule_ref IS NULL
    """),
            args,
        )
    )
    rows = await db.execute(
        text("""
        SELECT ref, s.* FROM unnest(CAST(:refs AS uuid[])) AS ref
        CROSS JOIN LATERAL dante.list_self_activity_session_editor_attempts(:actor,ref) AS s
        ORDER BY ref, s.started_at, s.session_ref LIMIT CAST(:bound AS integer)
    """),
        dict(args, bound=None if max_attempts is None else max_attempts + 1),
    )
    attempts: dict[UUID, list[Attempt]] = {ref: [] for ref in owned}
    for n, r in enumerate(rows, 1):
        if max_attempts is not None and n > max_attempts:
            raise ValueError("unverified recording coverage")
        active = []
        if r.ended_at is not None:
            cursor = r.started_at
            for raw in r.pause_ranges:
                pause = SessionPanelPauseRange.model_validate(raw)
                if (
                    pause.ended_at is None
                    or not cursor <= pause.started_at <= pause.ended_at <= r.ended_at
                ):
                    raise ValueError("unverified pause")
                active.append((cursor, pause.started_at))
                cursor = pause.ended_at
            active.append((cursor, r.ended_at))
        attempts[r.ref].append(
            Attempt(
                r.session_ref,
                r.planned_schedule_ref,
                r.timing_material_state_ref,
                r.started_at,
                r.ended_at,
                tuple(active),
            )
        )
    return Recordings(root, tuple(versions.tuples()), attempts, skipped)


@dataclass(frozen=True)
class TimeSlice:
    intervals: tuple[tuple[datetime, datetime], ...]
    closed: int
    opened: int


def measure(cut: Recordings, start: datetime, end: datetime, now: datetime) -> TimeSlice:
    """Clip by execution time, verifying each native attempt before union."""
    if start.tzinfo is None or end.tzinfo is None or not start < end <= now:
        raise ValueError("invalid measurement window")
    seen: dict[UUID, tuple[UUID, Attempt]] = {}
    spans: list[tuple[datetime, datetime]] = []
    opened = closed = 0
    for ref, attempts in cut.attempts.items():
        for attempt in attempts:
            if attempt.session in seen:
                if seen[attempt.session] != (ref, attempt):
                    raise ValueError("conflicting attempt")
                continue
            seen[attempt.session] = (ref, attempt)
            if attempt.start >= end or (attempt.end and attempt.end <= start):
                continue
            if not attempt.end:
                opened += 1
                continue
            if attempt.end <= attempt.start or attempt.end > now:
                raise ValueError("invalid recording interval")
            closed += 1
            spans.extend(
                (max(left, start), min(right, end))
                for left, right in attempt.active
                if left < end and right > start
            )
    return TimeSlice(tuple(spans), closed, opened)
