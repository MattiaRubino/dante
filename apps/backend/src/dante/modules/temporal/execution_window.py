"""Read the same recorded session intervals as the Home execution panel."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.activity import ActivityIntentionRow as Intention

from .home_read_plan import prepare_home_read


class SessionPanelPauseRange(BaseModel):
    started_at: datetime
    ended_at: datetime | None


class SessionPanelVisual(BaseModel):
    activity_ref: UUID
    session_ref: UUID
    planned_schedule_ref: UUID | None
    started_at: datetime
    ended_at: datetime | None
    pause_ranges: list[SessionPanelPauseRange]


SESSION_VISUAL_READ = text(
    "SELECT * FROM dante.list_self_activity_session_visuals(:actor,:start_at,:end_at)"
)


async def recorded_sessions(
    db: AsyncSession, ctx: DanteContext, start: datetime, end: datetime
) -> list[tuple[str, SessionPanelVisual]]:
    await prepare_home_read(db)
    rows = (
        await db.execute(
            SESSION_VISUAL_READ, {"actor": ctx.self_person_ref, "start_at": start, "end_at": end}
        )
    ).mappings()
    sessions = [SessionPanelVisual.model_validate(dict(row)) for row in rows]
    if not sessions:
        return []
    names: dict[UUID, str] = dict(
        (
            await db.execute(
                select(Intention.activity_ref, Intention.title).where(
                    Intention.self_person_ref == ctx.self_person_ref,
                    Intention.activity_ref.in_({s.activity_ref for s in sessions}),
                )
            )
        )
        .tuples()
        .all()
    )
    return [(names[s.activity_ref], s) for s in sessions]
