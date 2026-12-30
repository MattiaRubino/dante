"""Day-bound activity identity shared by calendar and knowledge owners."""

from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.platform.titles import title_key

from . import application as temporal
from . import personal_plan
from .contracts import TimelineWindowQuery


async def window(db: AsyncSession, ctx: DanteContext, day: date) -> list[temporal.TimelineItem]:
    factory = async_sessionmaker(await db.connection(), join_transaction_mode="create_savepoint")
    view = await temporal.TemporalTimelineApplication(factory).read_window(
        query=TimelineWindowQuery(day, day + timedelta(days=1)), context=ctx
    )
    if (view.self_person_ref, view.effective_zone_id, view.start_date, view.end_date_exclusive) != (
        ctx.self_person_ref,
        ctx.effective_zone_id,
        day,
        day + timedelta(days=1),
    ):
        raise personal_plan.ProtectedPlanError
    return list(view.items)


def matching(rows: list[temporal.TimelineItem], title: str) -> list[temporal.TimelineItem]:
    """Never use the first homonym, nor an Event with a matching title."""
    key = title_key(title)
    return [row for row in rows if hasattr(row, "activity_ref") and title_key(row.title) == key]
