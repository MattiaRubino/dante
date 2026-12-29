"""Narrow factual questions. Neither memory nor generated history can establish the answer."""

import re
from contextlib import suppress
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import ReadDecision, ReadOperation
from dante.modules.temporal.availability_guard import lock_roots
from dante.modules.temporal.recorded_total import RecordedTotal
from dante.platform.time import classify_local_time, local_day_utc_bounds
from dante.platform.titles import title_key

from .session_proof import session_total
from .temporal_gateway import placement
from .timeline_checks import window

_IT = [
    "gennaio",
    "febbraio",
    "marzo",
    "aprile",
    "maggio",
    "giugno",
    "luglio",
    "agosto",
    "settembre",
    "ottobre",
    "novembre",
    "dicembre",
]
_EN = [
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
]


@dataclass(frozen=True, slots=True)
class Question:
    operation: ReadOperation
    day: date | None
    title: str = ""
    historical: bool = False
    selection: str = ""
    routine: bool = False


def month_number(name: str) -> int | None:
    names = _IT + _EN
    return names.index(name) % 12 + 1 if name in names else None


@dataclass(frozen=True, slots=True)
class MonthChange:
    month: int
    year: int | None

    def apply(self, previous: date) -> date:
        return date(self.year or previous.year, self.month, 1)


def month_change(text: str) -> MonthChange | None:
    """A correction needs an existing scope. It cannot start a calendar-wide read."""
    if len(text) > 160 or any(ch in text for ch in "\r\n;"):
        return None
    match = re.fullmatch(
        r"(?:correggi il totale (?:a|ad|per)|il totale (?:però |pero )?era di|"
        r"(?:correct|change) the total to|(?:actually,? )?the total was for) "
        r"([a-z]+)(?: (?:del )?([0-9]{4}))?",
        " ".join(title_key(text).split()).removesuffix("."),
    )
    if not match or not (month := month_number(match[1])):
        return None
    year = int(match[2]) if match[2] else None
    if year is not None and not 1 < year < 9999:
        return None
    return MonthChange(month, year)


def recognize(text: str, today: date) -> Question | None:
    value = " ".join(title_key(text).split()).rstrip("?.!")
    activity = re.fullmatch(
        r"(?:quanto (?:tempo )?ho registrato per|quanto tempo ho dedicato a|how much time did i record for) "
        r"([\wÀ-ÿ'\u2019 -]{1,80}?) (?:a|ad|nel|in) ([a-z]+)(?: (?:del )?(\d{4}))?",
        value,
    )
    if activity and (month := month_number(activity[2])):
        year = int(activity[3] or 0)
        routine = re.fullmatch(r"(?:(?:la|the) )?routine (.+)", activity[1])
        return Question(
            ReadOperation.SESSIONS,
            date(year, month, 1) if 1 < year < 9999 else None,
            routine[1] if routine else activity[1],
            routine=bool(routine),
        )
    match = re.fullmatch(
        r"(quanto ho fatto|quanto risulta adesso|quanto risultava allora|quanto tempo ho registrato|"
        r"how much time did i record|how much had i recorded) (?:a |ad |in |per |nel )?"
        r"([a-z]+)(?: (?:del )?(\d{4}))?",
        value,
    )
    if match and (month := month_number(match[2])):
        year = int(match[3] or 0)
        return Question(
            ReadOperation.SESSIONS,
            date(year, month, 1) if 1 < year < 9999 else None,
            historical=match[1] in {"quanto risultava allora", "how much had i recorded"},
        )
    at = re.fullmatch(
        r"(?:a che ora (?:è|ho)|what time is) (?:(?:la|il|the) )?([\wÀ-ÿ'\u2019 -]{1,80}?)"
        r"(?: (?:il |on )?(oggi|domani|today|tomorrow|\d{4}-\d\d-\d\d))?",
        value,
    )
    if not at:
        return None
    token = at[2]
    day = None
    if token:
        with suppress(ValueError):
            day = (
                date.fromisoformat(token)
                if token[0].isdigit()
                else today + timedelta(days=int(token in {"domani", "tomorrow"}))
            )
    return Question(ReadOperation.DAY, day if day not in (date.min, date.max) else None, at[1])


def complete_date(previous: str, reply: str, today: date) -> Question | None:
    original = recognize(previous, today)
    if not original or original.day or original.historical:
        return None
    joined = recognize(previous.rstrip(" .!?") + " " + reply, today)
    if (
        not joined
        or joined.operation != original.operation
        or joined.title != original.title
        or joined.routine != original.routine
    ):
        return None
    return joined


def month_bounds(month: date, zone: str) -> tuple[datetime, datetime]:
    """The same civil interval for the displayed total and any authorized dependent."""
    if type(month) is not date or month.day != 1 or not 1 < month.year < 9999:
        raise ValueError("invalid recording month")
    following = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    return local_day_utc_bounds(month, zone)[0], local_day_utc_bounds(following, zone)[0]


async def answer(
    db: AsyncSession,
    ctx: DanteContext,
    q: Question,
    it: bool,
    now: datetime,
    *,
    work: UUID,
    access: ReadDecision,
) -> str:
    zone = ctx.effective_zone_id
    if q.historical:
        return (
            "Non posso ricostruire il totale noto allora. Posso calcolare le registrazioni attuali del mese."
            if it
            else "I can\u2019t reconstruct the total known then. I can calculate the current records for that month."
        )
    if q.operation is ReadOperation.SESSIONS:
        if not q.day:
            return "Di quale anno?" if it else "Which year?"
        if q.title:
            raise ValueError("activity scope cannot fall back to the full calendar")
        left, right = month_bounds(q.day, zone)
        if left >= now:
            return "Il periodo non è ancora iniziato." if it else "That period has not started."
        total = await session_total(db, ctx, left, min(right, now), work=work, access=access)
        if total is None:
            return (
                "Non posso verificare tutto il periodo."
                if it
                else "I can\u2019t verify the entire period."
            )
        return describe(q.day, zone, total, it)
    if not q.day:
        return "Per quale giorno?" if it else "Which day?"
    await lock_roots(db, ctx.self_person_ref)
    matching = [item for item in await window(db, ctx, q.day) if title_key(item.title) == q.title]
    if len(matching) > 1:
        return "Quale appuntamento intendi?" if it else "Which appointment do you mean?"
    if matching:
        _, record = placement(matching[0], q.day, ZoneInfo(zone), occupancy=True)
        fields = {f.name: f.value for f in record.fields}
        minute = fields.get("start")
        if fields.get("form") == "clock" and type(minute) is int:
            local = datetime.combine(q.day, time.min) + timedelta(minutes=minute)
            if classify_local_time(local, zone).kind != "unique":
                return (
                    "L'orario locale è ambiguo. Puoi indicare lo scarto da UTC?"
                    if it
                    else "The local time is ambiguous. Which UTC offset do you mean?"
                )
            return f"{q.day} · {minute // 60:02d}:{minute % 60:02d} · {zone}"
    return (
        "Non posso determinare l\u2019orario dall\u2019agenda."
        if it
        else "I can\u2019t establish the time from the calendar."
    )


def describe(month: date, zone: str, total: RecordedTotal, it: bool) -> str:
    minutes, seconds = divmod(int(total.active.total_seconds()), 60)
    duration = f"{minutes} min {seconds} s"
    return (
        f"{month:%Y-%m} · {zone} · {duration} di attività registrata nelle {total.completed} sessioni concluse, al netto delle pause. "
        f"Sessioni aperte escluse {total.open_count}. Le attività solo pianificate, non svolte o da verificare non aggiungono tempo."
        if it
        else f"{month:%Y-%m} · {zone} · {duration} recorded across {total.completed} completed sessions, excluding pauses. "
        f"Open sessions excluded {total.open_count}. Planned, skipped or unverified activities add no time."
    )
