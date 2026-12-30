"""Owned recording projection. No schedule duration, title or inferred outcome."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.time import covered_duration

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


class Capture(StrEnum):
    MANUAL = "manual"
    TIMER = "timer"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True, repr=False)
class RecordingOrigin:
    session: UUID
    revision: UUID
    capture: Capture
    corrected: bool


@dataclass(frozen=True, slots=True)
class Recordings:
    root: Root
    versions: tuple[tuple[UUID, str], ...] = field(repr=False)
    attempts: dict[UUID, list[Attempt]] = field(repr=False)
    skipped: frozenset[UUID]
    partial_marks: frozenset[UUID] = frozenset()
    origins: tuple[RecordingOrigin, ...] = field(default=(), repr=False)

    def covers_targets(self) -> bool:
        targets = self.attempts.keys()
        return (
            len(targets) == len(self.versions)
            and targets == {ref for ref, _ in self.versions}
            and self.skipped <= targets
            and self.partial_marks <= targets
        )


async def recordings(
    db: AsyncSession,
    ctx: DanteContext,
    refs: frozenset[UUID],
    *,
    max_attempts: int | None = None,
    include_parts: bool = False,
    include_origins: bool = False,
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
    # Resolve whole-activity and schedule-level outcomes in one native read.
    # Consumers which only need the root do not receive partial outcomes.
    marks = await db.execute(
        text("""
        SELECT activity_ref, bool_or(planned_schedule_ref IS NULL) AS whole
        FROM dante.list_self_session_not_performed(:actor)
        WHERE activity_ref=ANY(CAST(:refs AS uuid[]))
          AND (:parts OR planned_schedule_ref IS NULL)
        GROUP BY activity_ref
    """),
        dict(args, parts=include_parts),
    )
    skipped: set[UUID] = set()
    partial: set[UUID] = set()
    for ref, whole in marks:
        (skipped if whole else partial).add(ref)
    # Both reads return the same current timing projection. Only a
    # recording review needs the extra receipt lookups.
    query = (
        text("""
            SELECT ref, s.* FROM unnest(CAST(:refs AS uuid[])) AS ref
            CROSS JOIN LATERAL dante.list_self_activity_estimate_attempts(:actor,ref) AS s
            ORDER BY ref, s.started_at, s.session_ref LIMIT CAST(:bound AS integer)
        """)
        if include_origins
        else text("""
            SELECT ref, s.* FROM unnest(CAST(:refs AS uuid[])) AS ref
            CROSS JOIN LATERAL dante.list_self_activity_session_editor_attempts(:actor,ref) AS s
            ORDER BY ref, s.started_at, s.session_ref LIMIT CAST(:bound AS integer)
        """)
    )
    origins = []
    rows = await db.execute(
        query, dict(args, bound=None if max_attempts is None else max_attempts + 1)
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
        if include_origins:
            origins.append(
                RecordingOrigin(
                    r.session_ref,
                    r.timing_material_state_ref,
                    Capture(r.capture_origin),
                    r.corrected,
                )
            )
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
    return Recordings(
        root,
        tuple(versions.tuples()),
        attempts,
        frozenset(skipped),
        frozenset(partial),
        tuple(origins),
    )


@dataclass(frozen=True)
class TimeSlice:
    intervals: tuple[tuple[datetime, datetime], ...]
    closed: int
    opened: int


@dataclass(frozen=True, slots=True)
class RecordingPage:
    """A half-open range with full native attempts, never precomputed totals."""

    start: datetime
    end: datetime
    cut: Recordings


def _instant(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("invalid measurement window")
    return value.astimezone(UTC)


def _same_attempt(left: Attempt, right: Attempt) -> bool:
    # Equal wall clocks during a fold can denote different instants.
    # A repeated object from the same cut needs no new conversions.
    if left is right:
        return True
    return (
        left.revision == right.revision
        and left.schedule == right.schedule
        and _instant(left.start) == _instant(right.start)
        and (_instant(left.end) if left.end else None)
        == (_instant(right.end) if right.end else None)
        and len(left.active) == len(right.active)
        and all(
            _instant(a) == _instant(c) and _instant(b) == _instant(d)
            for (a, b), (c, d) in zip(left.active, right.active, strict=True)
        )
    )


def measure(cut: Recordings, start: datetime, end: datetime, now: datetime) -> TimeSlice:
    """A complete monthly cut needs no extra round trips or artificial page breaks."""
    return measure_pages((RecordingPage(start, end, cut),), start, end, now)


def measure_pages(
    pages: Iterable[RecordingPage], start: datetime, end: datetime, now: datetime
) -> TimeSlice:
    """Reconcile a contiguous read before exposing counts or intervals.

    Pages carry the same owner-locked source revisions. An attempt spanning
    a boundary has the same full native identity on both sides. Clip once to
    the requested interval, then let the personal-time consumer take the union.
    """
    start, end, now = _instant(start), _instant(end), _instant(now)
    if not start < end <= now:
        raise ValueError("invalid measurement window")
    seen: dict[UUID, tuple[UUID, Attempt]] = {}
    spans: list[tuple[datetime, datetime]] = []
    opened = closed = 0
    cursor = start
    basis = None
    for page in pages:
        left, right = _instant(page.start), _instant(page.end)
        if left != cursor or not left < right <= end:
            raise ValueError("incomplete recording coverage")
        cursor = right
        cut = page.cut
        version = (cut.root, cut.versions, cut.skipped, cut.partial_marks)
        if basis is None:
            basis = version
        elif basis != version:
            raise ValueError("changed recording basis")
        if not cut.covers_targets():
            raise ValueError("incomplete recording scope")
        for ref, attempts in cut.attempts.items():
            if attempts and ref in cut.skipped:
                raise ValueError("inconsistent attempt")
            for attempt in attempts:
                if attempt.session in seen:
                    old_ref, previous = seen[attempt.session]
                    if old_ref != ref or not _same_attempt(previous, attempt):
                        raise ValueError("conflicting attempt")
                    continue
                began = _instant(attempt.start)
                stopped = _instant(attempt.end) if attempt.end else None
                if began >= right or (stopped and stopped <= left):
                    continue
                seen[attempt.session] = (ref, attempt)
                if stopped is None:
                    if attempt.active:
                        raise ValueError("open measurement")
                    opened += 1
                    continue
                if not attempt.active or stopped <= began or stopped > now:
                    raise ValueError("invalid recording interval")
                closed += 1
                edge = began
                for a, b in attempt.active:
                    a, b = _instant(a), _instant(b)
                    if not edge <= a <= b <= stopped:
                        raise ValueError("invalid active interval")
                    edge = b
                    if a < b and a < end and b > start:
                        spans.append((max(a, start), min(b, end)))
    if cursor != end:
        raise ValueError("incomplete recording coverage")
    return TimeSlice(tuple(spans), closed, opened)


@dataclass(frozen=True, slots=True, repr=False)
class RecordedWindow:
    """Authorized internal result, valid only under the caller's current root lock."""

    root: Root
    versions: tuple[tuple[UUID, str], ...]
    start: datetime
    end: datetime
    as_of: datetime
    active: timedelta
    closed: int
    opened: int

    @property
    def final(self) -> timedelta | None:
        """A total over all attempts cannot be final while an attempt is open."""
        return None if self.opened else self.active


def recorded_window(
    cut: Recordings, start: datetime, end: datetime, now: datetime
) -> RecordedWindow:
    """Keep provenance through local use. Do not retain or publish raw intervals."""
    sample = measure(cut, start, end, now)
    return RecordedWindow(
        cut.root,
        cut.versions,
        _instant(start),
        _instant(end),
        _instant(now),
        covered_duration(sample.intervals),
        sample.closed,
        sample.opened,
    )
