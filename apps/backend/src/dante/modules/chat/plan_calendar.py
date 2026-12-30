"""Join a live, authorized personal calendar to a read-only planning problem."""

from dataclasses import astuple, dataclass
from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.temporal.availability import personal_period
from dante.modules.temporal.contracts import MAX_TIMELINE_WINDOW_DAYS
from dante.modules.temporal.course_plan import Problem
from dante.modules.temporal.plan_projection import project_period

from .access import private_read


@dataclass(frozen=True, slots=True, repr=False)
class CalendarScope:
    """The issuer includes all necessary neighboring days and attests sites by state."""

    decision: UUID
    work: UUID
    calendar: UUID
    account: UUID
    subject: UUID
    session: UUID
    first: date
    days: int
    valid_until: datetime
    locations: tuple[tuple[UUID, UUID, str], ...] = ()

    def covers(self, ctx: DanteContext, decision: UUID, problem: Problem) -> bool:
        return (
            self.decision == decision
            and self.calendar == problem.calendar
            and isinstance(self.work, UUID)
            and self.work.int != 0
            and self.account == ctx.principal.account_ref
            and self.session == ctx.principal.auth_session_ref
            and self.subject == ctx.self_person_ref == problem.owner
            and problem.zone == ctx.effective_zone_id
            and type(self.first) is date
            and type(self.days) is int
            and 1 <= self.days <= MAX_TIMELINE_WINDOW_DAYS
            and self.first.toordinal() + self.days <= date.max.toordinal()
            and self.valid_until.utcoffset() is not None
            and datetime.now(UTC) < self.valid_until
            and type(self.locations) is tuple
            and len(self.locations) <= 32
            and all(
                type(item) is tuple
                and len(item) == 3
                and isinstance(item[0], UUID)
                and isinstance(item[1], UUID)
                and type(item[2]) is str
                and item[2]
                for item in self.locations
            )
        )


async def with_calendar(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    decision: UUID,
    problem: Problem,
    scope: CalendarScope | None,
) -> Problem | None:
    if scope is None:
        return problem
    if not scope.covers(ctx, decision, problem):
        return None
    async with private_read(db, ctx, idle, scope.work, ReadOperation.AVAILABILITY):
        basis = await personal_period(db, ctx, scope.first, scope.days)
        if basis is None or datetime.now(UTC) >= scope.valid_until:
            return None
        return project_period(problem, basis, astuple(scope), scope.locations)
