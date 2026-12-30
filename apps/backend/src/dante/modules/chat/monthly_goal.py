"""Private, read-only suggestions derived from a personal monthly total."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import (
    PrivateRead,
    ReadDecision,
    ReadOperation,
)
from dante.modules.temporal.availability import Question, Window, assess
from dante.platform.time import resolve_local_time

from . import facts
from .access import private_read
from .availability import free_windows
from .monthly_language import Band
from .session_proof import session_total

_MIN = timedelta(minutes=1)
_DAY = timedelta(days=1)
type Interval = tuple[datetime, datetime]


class Prompt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: Literal["recover", "split"]
    basis: UUID
    month: date


class Goal(BaseModel):
    """Question parameters only. Consent to divide is local to one unchanged offer."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    minutes: int = Field(gt=0, strict=True)
    session: UUID
    windows: tuple[Band, ...] = ()
    recovery: date | None = None
    pending: Prompt | None = None
    split: UUID | None = None

    def revise(self, session: UUID) -> Goal:
        return Goal(minutes=self.minutes, session=session, windows=self.windows)

    def follow(self, choice: bool | tuple[Band, ...], current: date) -> Goal | None:
        if not isinstance(choice, bool):
            return self.model_copy(update={"windows": choice, "pending": None, "split": None})
        if not choice:
            return None
        if not self.pending or self.pending.month != current:
            return self.model_copy(update={"pending": None, "split": None})
        if self.pending.kind == "recover":
            return self.model_copy(update={"recovery": current, "pending": None, "split": None})
        return self.model_copy(update={"split": self.pending.basis, "pending": None})


@dataclass(frozen=True, slots=True)
class View:
    text: str
    prompt: Prompt | None = None


def _ceil(value: datetime) -> datetime:
    base = value.replace(second=0, microsecond=0)
    return base + _MIN if base < value else base


def _ranges(
    windows: tuple[Band, ...], now: datetime, zone: str, *, stop: date | None = None
) -> list[Interval]:
    """Union overlapping civil restrictions before counting any elapsed minute."""
    day = now.astimezone(ZoneInfo(zone)).date()
    ranges = []
    if stop is None:
        stop = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
    while day < stop:
        midnight = datetime.combine(day, time())
        for band in windows:
            if band.on != day and day.weekday() not in band.days:
                continue
            start = resolve_local_time(midnight + band.start * _MIN, zone)
            end = resolve_local_time(midnight + band.end * _MIN, zone)
            if end > max(start, _ceil(now)):
                ranges.append((max(start, _ceil(now)), end))
        day += _DAY
    merged: list[Interval] = []
    for left, right in sorted(ranges):
        if merged and left <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
        else:
            merged.append((left, right))
    return merged


def _intersect(ranges: list[Interval], free: tuple[Interval, ...]) -> list[Interval]:
    result = []
    i = j = 0
    while i < len(ranges) and j < len(free):
        left, right = ranges[i]
        a, b = free[j]
        start, end = _ceil(max(left, a)), min(right, b).replace(second=0, microsecond=0)
        if start < end:
            result.append((start, end))
        if right <= b:
            i += 1
        else:
            j += 1
    return result


def _slots(items: list[Interval], zone: str) -> str:
    local = ZoneInfo(zone)
    return "\n".join(
        f"{a.astimezone(local):%Y-%m-%d %H:%M %z} \u2013 {b.astimezone(local):%Y-%m-%d %H:%M %z}"
        for a, b in items
    )


def _offer(
    goal: Goal,
    header: str,
    available: list[Interval],
    remaining: int,
    month: date,
    current: date,
    zone: str,
    it: bool,
    *,
    identity: tuple[object, ...] = (),
) -> View:
    label = "Spazi liberi" if it else "Free time"
    if not available:
        return View(
            header
            + (
                "\nNessuno spazio libero. In quali giorni e orari vuoi che cerchi?"
                if it
                else "\nNo free time. Which days and times should I check?"
            )
        )
    for start, end in available:
        if end - start >= remaining * _MIN:
            return View(f"{header}\n{label}\n" + _slots([(start, start + remaining * _MIN)], zone))
    text = f"{header}\n{label}\n" + _slots(available, zone)
    if sum((end - start) // _MIN for start, end in available) < remaining:
        return View(
            text
            + (
                "\nIl tempo libero non basta. In quali altri giorni e orari vuoi che cerchi?"
                if it
                else "\nThere isn't enough free time. Which other days and times should I check?"
            )
        )
    basis = uuid5(
        goal.session,
        repr(("split/v1", month, current, zone, goal.minutes, remaining, available, *identity)),
    )
    if goal.split != basis:
        return View(
            text
            + (
                "\nVuoi che divida il tempo tra questi spazi?"
                if it
                else "\nShould I split the time across these slots?"
            ),
            Prompt(kind="split", basis=basis, month=current),
        )
    pieces = []
    for start, end in available:
        take = min(remaining, (end - start) // _MIN)
        pieces.append((start, start + take * _MIN))
        remaining -= take
        if not remaining:
            break
    return View(f"{header}\n{label}\n" + _slots(pieces, zone))


async def project(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    month: date,
    goal: Goal,
    now: datetime,
    it: bool,
    *,
    access: ReadDecision,
) -> View:
    """Caller holds a SESSIONS decision. Read occupancy only after resolving the deficit."""
    zone = ctx.effective_zone_id
    current = now.astimezone(ZoneInfo(zone)).date().replace(day=1)
    unavailable = View(
        "Non posso verificare tutto il periodo." if it else "I can't verify the entire period."
    )
    expected = PrivateRead(
        turn,
        ReadOperation.SESSIONS,
        ctx.principal.account_ref,
        ctx.principal.auth_session_ref,
        ctx.self_person_ref,
        ctx.self_person_ref,
    )
    if goal.session != ctx.principal.auth_session_ref or not access.permits_use(
        expected, datetime.now(UTC)
    ):
        return unavailable
    if month > current:
        return View("Il periodo non è ancora iniziato." if it else "That period has not started.")
    header = ""
    remaining = goal.minutes
    periods = [month]
    if month < current and goal.recovery == current:
        periods.append(current)
    for period in periods:
        left, right = facts.month_bounds(period, zone)
        if now <= left:
            return unavailable
        total = await session_total(db, ctx, left, min(right, now), work=turn, access=access)
        if total is None:
            return unavailable
        header += facts.describe(period, zone, total, it) + "\n"
        active, fraction = divmod(total.active, _MIN)
        if total.open_count or fraction:
            return View(
                header
                + (
                    "Non posso verificare il residuo in minuti interi."
                    if it
                    else "I can't verify the remaining time in whole minutes."
                )
            )
        remaining -= active
        if remaining <= 0:
            return View(header + ("Obiettivo raggiunto." if it else "Target reached."))
    header += f"Restano {remaining} min." if it else f"{remaining} min remaining."
    if month < current and goal.recovery != current:
        prompt = Prompt(
            kind="recover",
            month=current,
            basis=uuid5(
                goal.session, repr(("recover/v1", month, current, goal.minutes, remaining, zone))
            ),
        )
        return View(
            header
            + (
                " Vuoi recuperare il tempo mancante questo mese?"
                if it
                else "Would you like to make up the remaining time this month?"
            ),
            prompt,
        )
    return await suggest(db, ctx, idle, turn, goal, header, remaining, month, current, now, it)


async def suggest(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    goal: Goal,
    header: str,
    remaining: int,
    month: date,
    current: date,
    now: datetime,
    it: bool,
    *,
    stop: date | None = None,
    identity: tuple[object, ...] = (),
) -> View:
    """Only after the caller has verified the requested scope and duration."""
    zone = ctx.effective_zone_id
    unavailable = View(
        "Non posso verificare tutto il periodo." if it else "I can't verify the entire period."
    )
    try:
        ranges = _ranges(goal.windows, now, zone, stop=stop) if goal.windows else []
    except ValueError:
        ranges = []
    if not ranges:
        return View(
            header
            + (
                " In quali giorni e orari vuoi che cerchi?"
                if it
                else " Which days and times should I check?"
            )
        )
    async with private_read(db, ctx, idle, turn, ReadOperation.AVAILABILITY) as grant:
        if not grant.valid_until:
            return unavailable
        query = Question(Window(ranges[0][0], ranges[-1][1]), 1, zone)
        evidence = await assess(db, ctx, query, until=grant.valid_until)
        if not evidence.supports(ctx, query, until=grant.valid_until):
            return unavailable
        if evidence.observed > now:
            # Waiting for the calendar lock may have consumed part of today's band.
            floor = _ceil(evidence.observed)
            ranges = [(max(left, floor), right) for left, right in ranges if right > floor]
        available = _intersect(ranges, free_windows(evidence))
        return _offer(
            goal, header, available, remaining, month, current, zone, it, identity=identity
        )
