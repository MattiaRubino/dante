"""Aggregate completed Session activity in a civil interval, never Schedule durations."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext

from .availability_guard import lock_roots
from .execution_window import SESSION_VISUAL_READ, SessionPanelVisual
from .home_read_plan import prepare_home_read


@dataclass(frozen=True, slots=True)
class RecordedTotal:
    active: timedelta
    completed: int
    open_count: int


def aggregate(
    rows: tuple[SessionPanelVisual, ...], start: datetime, end: datetime
) -> RecordedTotal:
    if start.utcoffset() is None or end.utcoffset() is None or start >= end:
        raise ValueError("invalid recording interval")
    seen: dict[UUID, SessionPanelVisual] = {}
    total = timedelta()
    pending = completed = 0

    def clipped(left: datetime, right: datetime) -> timedelta:
        return max(timedelta(), min(end, right) - max(start, left))

    for row in rows:
        if row.session_ref in seen:
            if row != seen[row.session_ref]:
                raise ValueError("conflicting session revisions")
            continue
        seen[row.session_ref] = row
        stop = row.ended_at
        if row.started_at >= end or (stop and stop <= start):
            continue
        if stop is None:
            pending += 1
            continue
        if stop <= row.started_at:
            raise ValueError("unverified session")
        cursor = row.started_at
        for pause in row.pause_ranges:
            if pause.ended_at is None or not cursor <= pause.started_at <= pause.ended_at <= stop:
                raise ValueError("unverified pause")
            total += clipped(cursor, pause.started_at)
            cursor = pause.ended_at
        total += clipped(cursor, stop)
        completed += 1
    return RecordedTotal(total, completed, pending)


async def recorded_total(
    db: AsyncSession, ctx: DanteContext, start: datetime, end: datetime
) -> RecordedTotal | None:
    if not timedelta() < end - start <= timedelta(days=32):
        return None
    await lock_roots(db, ctx.self_person_ref)
    await prepare_home_read(db)
    rows: list[SessionPanelVisual] = []
    left = start
    # A local month can exceed the routine's 31-day absolute bound across DST.
    while left < end:
        right = min(end, left + timedelta(days=16))
        batch = (
            (
                await db.execute(
                    SESSION_VISUAL_READ,
                    {
                        "actor": ctx.self_person_ref,
                        "start_at": left,
                        "end_at": right,
                    },
                )
            )
            .mappings()
            .all()
        )
        if len(batch) >= 2000:
            return None
        rows.extend(SessionPanelVisual.model_validate(dict(row)) for row in batch)
        left = right
    return aggregate(tuple(rows), start, end)
