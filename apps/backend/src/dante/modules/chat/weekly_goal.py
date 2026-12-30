"""Weekly Home goals. Keep the question, recompute the evidence at delivery."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from fractions import Fraction
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.criteria import Bounds
from dante.modules.intelligence.application.private_read import (
    PrivateRead,
    ReadDecision,
    ReadOperation,
)
from dante.modules.temporal.availability_guard import lock_roots
from dante.platform.time import local_day_utc_bounds

from . import activity_time, monthly_goal, monthly_language, weekly_language
from .session_proof import session_total

_WEEK = timedelta(days=7)
_MIN = timedelta(minutes=1)


class Goal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    monday: date
    plan: monthly_goal.Goal
    search: bool
    personal: bool
    activity: activity_time.Identity | None = None
    extra: int | None = Field(default=None, gt=0, strict=True)
    mode: Literal["minimum", "additional"] | None = None

    def accepts(self, text: str, today: date) -> bool:
        if self.monday != _monday(today):
            return False
        if not self.personal:
            if not self.activity:
                return possible_title(text)
            if not self.activity.chosen:
                return activity_time.choice(text) is not None
        if not self.mode and weekly_language.selection(text) is not None:
            return True
        if not self.search:
            return False
        choice = monthly_language.continuation(text, today)
        return (
            bool(self.plan.pending)
            if isinstance(choice, bool)
            else bool(choice or monthly_language.constrained_reply(text))
        )


def possible_title(text: str) -> bool:
    return bool(text.strip()) and not any(mark in text for mark in ("?", "\n", "\r", ";", "!"))


@dataclass(frozen=True, slots=True)
class View:
    text: str
    options: list[str] | None = None
    prompt: monthly_goal.Prompt | None = None
    residual_choice: int | None = None


def _monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


async def start(
    db: AsyncSession, ctx: DanteContext, today: date, request: weekly_language.Request
) -> Goal:
    minutes = request.target or request.extra
    if not minutes:
        raise ValueError("missing weekly duration")
    return Goal(
        monday=_monday(today),
        personal=request.personal,
        plan=monthly_goal.Goal(
            session=ctx.principal.auth_session_ref, minutes=minutes, windows=request.windows
        ),
        activity=await activity_time.bind_activity(db, ctx, request.title),
        search=request.search,
        extra=request.extra,
        mode="additional" if not request.target else "minimum" if not request.extra else None,
    )


async def follow(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    now: datetime,
    goal: Goal,
    text: str,
    *,
    access: ReadDecision,
) -> Goal | None:
    today = now.astimezone(ZoneInfo(ctx.effective_zone_id)).date()
    if not goal.accepts(text, today) or goal.plan.session != ctx.principal.auth_session_ref:
        return None
    if not goal.personal:
        if not goal.activity:
            title, personal = weekly_language.subject(monthly_language.clean(text))
            return goal.model_copy(
                update={
                    "activity": await activity_time.bind_activity(db, ctx, title),
                    "personal": personal,
                }
            )
        if not goal.activity.chosen:
            token = activity_time.choice(text)
            chosen = (
                await activity_time.select_option(db, ctx, goal.activity, token) if token else None
            )
            return goal.model_copy(update={"activity": chosen or goal.activity})
    if not goal.mode and (selection := weekly_language.selection(text)) is not None:
        # Never turn a stale numeric answer into the other alternative.
        current = await project(db, ctx, idle, turn, goal, now, False, access=access)
        if current.residual_choice is None:
            return goal
        if isinstance(selection, int):
            if selection == goal.extra:
                selection = "additional"
            elif selection == current.residual_choice:
                selection = "minimum"
            else:
                return goal
        return goal.model_copy(update={"mode": selection})
    choice = monthly_language.continuation(text, today)
    if choice is None:
        return None
    if choice is False:
        # Keep the verified quantity when declining a split, just as for a monthly read.
        return goal.model_copy(
            update={
                "search": False,
                "plan": goal.plan.model_copy(
                    update={"windows": (), "pending": None, "split": None}
                ),
            }
        )
    plan = goal.plan.follow(choice, goal.monday)
    return goal.model_copy(update={"plan": plan}) if plan else None


async def project(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    goal: Goal,
    now: datetime,
    it: bool,
    *,
    access: ReadDecision,
) -> View:
    expected = PrivateRead(
        turn,
        ReadOperation.SESSIONS,
        ctx.principal.account_ref,
        ctx.principal.auth_session_ref,
        ctx.self_person_ref,
        ctx.self_person_ref,
    )
    zone = ctx.effective_zone_id
    plan = goal.plan
    unavailable = View(activity_time.unavailable(it))
    if (
        plan.session != ctx.principal.auth_session_ref
        or goal.monday != _monday(now.astimezone(ZoneInfo(zone)).date())
        or not access.permits_use(expected, datetime.now(UTC))
        or plan.recovery
    ):
        return unavailable
    stop = goal.monday + _WEEK
    left = local_day_utc_bounds(goal.monday, zone)[0]
    right = min(now, local_day_utc_bounds(stop, zone)[0])
    if left >= right:
        return unavailable
    identity = goal.activity
    additional = goal.mode == "additional"
    if goal.personal:
        if identity:
            return unavailable
        if not additional:
            total = await session_total(db, ctx, left, right, work=turn, access=access)
            if total is None or total.open_count:
                return unavailable
            elapsed = total.active
    else:
        if not identity:
            return View(activity_time.clarification(it))
        (root,) = await lock_roots(db, ctx.self_person_ref)
        fresh = await activity_time.options(db, ctx, identity.targets)
        if identity.routine or not fresh or fresh[0] != identity.basis:
            return unavailable
        if not identity.chosen:
            if len(fresh[1]) != 2:
                return unavailable
            return View(activity_time.clarification(it), sorted(fresh[1].values()))
        if identity.chosen not in identity.targets:
            return unavailable
        if not additional:
            measured = await activity_time.measure(db, ctx, identity.chosen, root, left, right, now)
            if measured is None or measured.opened:
                return unavailable
            elapsed = measured.active

    if additional:
        if not goal.extra:
            return unavailable
        remaining = goal.extra
        header = f"{remaining} min in più." if it else f"{remaining} additional min."
    else:
        active, partial = divmod(elapsed, _MIN)
        if partial:
            return unavailable
        progress = Bounds(Fraction(active), Fraction(active))
        dose = progress.planning_dose(Fraction(plan.minutes), mode="minimum")
        if not isinstance(dose, Fraction) or dose.denominator != 1:
            return unavailable
        remaining = int(dose)
        if not goal.mode and goal.extra != remaining:
            return View(
                f"Per raggiungere l'obiettivo mancano {remaining} minuti. Vuoi cercare spazio per {remaining} o per {goal.extra} minuti?"
                if it
                else f"You need {remaining} minutes to reach your goal. Should I look for {remaining} or {goal.extra} minutes?",
                residual_choice=remaining,
            )
        header = (
            f"Registrati {active} min. Restano {remaining} min."
            if it
            else f"Recorded {active} min. {remaining} min remaining."
        )
    if not goal.search or not remaining:
        return View(header)
    result = await monthly_goal.suggest(
        db,
        ctx,
        idle,
        turn,
        plan,
        header,
        remaining,
        goal.monday,
        goal.monday,
        now,
        it,
        stop=stop,
        identity=("weekly/v1", ctx.self_person_ref, identity, goal.mode),
    )
    return View(result.text, prompt=result.prompt)
