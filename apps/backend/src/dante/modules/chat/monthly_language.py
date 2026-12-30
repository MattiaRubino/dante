"""Explicit personal recording targets and bounded calendar windows for Home."""

import re
from dataclasses import dataclass
from datetime import date, timedelta
from heapq import merge
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dante.modules.intelligence.application.availability_language import (
    WINDOWS,
    reply_minutes,
    window_clocks,
)
from dante.platform.titles import title_key

from .facts import month_number


class Band(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    days: tuple[int, ...] = ()
    on: date | None = None
    start: int = Field(ge=0, lt=1440)
    end: int = Field(gt=0, le=1440)

    @model_validator(mode="after")
    def valid(self) -> Self:
        if (
            bool(self.on) == bool(self.days)
            or self.start >= self.end
            or not set(self.days) <= set(range(7))
        ):
            raise ValueError("civil range")
        return self


_DAYS = {
    name: index
    for names in (
        "lunedì martedì mercoledì giovedì venerdì sabato domenica",
        "lunedi martedi mercoledi giovedi venerdi sabato domenica",
        "monday tuesday wednesday thursday friday saturday sunday",
        "mondays tuesdays wednesdays thursdays fridays saturdays sundays",
    )
    for index, name in enumerate(names.split())
}
_DAILY = {"tutti i giorni", "ogni giorno", "every day", "daily"}
_RELATIVE = {"oggi": 0, "today": 0, "domani": 1, "tomorrow": 1}
_PAIR = tuple(re.compile(pattern) for pattern in WINDOWS)
_CONNECT = re.compile(r"(?:, ?|; ?| (?:e|and) )")
_TARGET = re.compile(
    r"(?:(?:voglio|vorrei|devo) (?:arrivare a|raggiungere|registrare|totalizzare)|"
    r"(?:i want|i need|i'd like) to (?:reach|log|record|get to)|(?:obiettivo|target|goal) *:?|"
    r"(?:per|to) (?:raggiungere|reach)) "
    r"(?P<amount>[^,.:;]{1,90}?)"
    r"(?: (?:di (?:tempo|attività) registrat[oa]|registrat[ei]|recorded|logged|of recorded time))? "
    r"(?P<month>(?:per |in |a |ad |nel |for )?(?:questo mese|il mese scorso|mese scorso|this month|last month|[a-z]+ (?:del )?[0-9]{4}))"
)
_SEARCH = re.compile(
    r"(?:puoi |can you |please )?(?:trova(?:mi)?|cercami|cerca|proponimi|find(?: me)?|look for|suggest) "
    r"(?:(?:un |uno |degli |del |i |gli |a |some |the )?(?:spazi[oi]|tempo|orari|fasce|buchi|time|space|slots?|windows?)"
    r"(?: (?:liber[io]|disponibil[ie]|free|available))?|(?:free|available) (?:slots?|time|windows?))"
    r"(?: (?:per (?:quell[ei] che (?:mi )?mancano|(?:le ore|i minuti|il tempo) (?:che (?:mi )?mancano?|mancant[ei]|rimanent[ei])|il resto|il residuo|recuperare)|"
    r"for (?:the (?:rest|remainder|remaining (?:time|hours|minutes))|what(?:'s| is) (?:missing|left))))?"
)


def _clean(text: str) -> str:
    if "\n" in text or "\r" in text:
        return ""
    return " ".join(title_key(text).replace("\u2019", "'").split()).rstrip("?.!")


def unresolved_target(text: str) -> bool:
    """A hint can withhold an incomplete request. It cannot authorize either read."""
    value = " ".join(title_key(text).replace("\u2019", "'").split())
    return bool(_SEARCH.search(value) and _TARGET.search(value))


def constrained_reply(text: str) -> bool:
    """Recognize the start of a window with leftover constraints only in context."""
    value = " ".join(title_key(text).split())
    first = value.partition(" ")[0]
    return bool(
        (
            first in _DAYS
            or first in _RELATIVE
            or first in {"il", "on", "ogni", "di", "every", "daily", "tutti"}
            or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", first)
        )
        and any(p.search(value) for p in _PAIR)
    )


def _minute(token: str) -> int:
    value, _, half = token.partition(" ")
    h, _, m = value.partition(":")
    hour = int(h)
    if half:
        hour = hour % 12 + 12 * (half == "pm")
    return hour * 60 + int(m or 0)


def _days(value: str, today: date) -> tuple[tuple[int, ...], date | None]:
    if value in _DAILY:
        return tuple(range(7)), None
    value = re.sub(r"^(?:il |on |ogni |di )", "", value)
    if value in _RELATIVE:
        return (), today + timedelta(days=_RELATIVE[value])
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return (), date.fromisoformat(value)
    return tuple(sorted({_DAYS[name] for name in _CONNECT.split(value)})), None


def bands(text: str, today: date) -> tuple[Band, ...]:
    """Consume the entire reply. A malformed second constraint invalidates the first."""
    value = _clean(text)
    result = []
    # Each grammar traverses the source once. Preserve pattern priority on
    # ties and skip compact ranges already inside a longer "from ... to ...".
    matches = merge(*(pattern.finditer(value) for pattern in _PAIR), key=lambda m: m.start())
    cursor = 0
    try:
        for match in matches:
            if match.start() < cursor:
                continue
            if match.start() == cursor or value[match.start() - 1] != " ":
                return ()
            days, on = _days(value[cursor : match.start()].strip(), today)
            left, right = window_clocks(match["window_start"], match["window_end"])
            result.append(Band(days=days, on=on, start=_minute(left), end=_minute(right)))
            if match.end() == len(value):
                return tuple(result)
            delimiter = _CONNECT.match(value, match.end())
            if not delimiter:
                return ()
            cursor = delimiter.end()
    except ValueError, KeyError, OverflowError:
        return ()
    # Missing final window or a dangling connector.
    return ()


@dataclass(frozen=True, slots=True)
class Request:
    month: date
    minutes: int
    windows: tuple[Band, ...]


def recognize(text: str, today: date) -> Request | None:
    value = _clean(text)
    if not value:
        return None
    first = _TARGET.match(value)
    search = _SEARCH.match(value)
    if first:
        separator = re.match(r"^(?:[,.:] ?| (?:e |and )?)", value[first.end() :])
        if not separator:
            return None
        rest = value[first.end() + separator.end() :]
        search = _SEARCH.match(rest)
        if not search:
            return None
        suffix = rest[search.end() :]
    elif search:
        rest = value[search.end() :].lstrip(" ,")
        first = _TARGET.match(rest)
        if not first:
            return None
        suffix = rest[first.end() :]
    else:
        return None
    if suffix and suffix[0] not in " ,":
        return None
    windows = bands(suffix.lstrip(" ,"), today) if suffix else ()
    if suffix and not windows:
        return None
    amount = first["amount"]
    minutes = reply_minutes(amount)
    if minutes is None:
        # A monthly target can exceed the size of a single availability query.
        if whole := re.fullmatch(
            r"([0-9]+) *(?:ore|hours?|h)(?: (?:e |and )?([0-9]{1,2}) *(?:minuti|min|minutes?|m))?",
            amount,
        ):
            tail = int(whole[2] or 0)
            if tail < 60:
                minutes = 60 * int(whole[1]) + tail
        elif total := re.fullmatch(r"([0-9]+) *(?:minuti|min|minutes?|m)", amount):
            minutes = int(total[1])
    if not minutes or amount.isdecimal():
        return None
    key = re.sub(r"^(?:per |in |a |ad |nel |for )", "", first["month"])
    month = today.replace(day=1)
    if key in {"il mese scorso", "mese scorso", "last month"}:
        month = (month - timedelta(days=1)).replace(day=1)
    elif key not in {"questo mese", "this month"}:
        name, year = key.split()[0], int(key.split()[-1])
        number = month_number(name)
        if not number or not 1 < year < 9999:
            return None
        month = date(year, number, 1)
    return Request(month, minutes, windows)


def continuation(text: str, today: date) -> bool | tuple[Band, ...] | None:
    value = _clean(text)
    if value in {"sì", "si", "yes", "sì grazie", "yes please", "sì, grazie", "yes, please"}:
        return True
    if value in {"no", "no grazie", "no thanks", "no, grazie", "no, thanks"}:
        return False
    return bands(value, today) or None
