"""Compose a weekly objective, an optional addition and explicit search constraints."""

import re
from dataclasses import dataclass
from datetime import date

from dante.modules.intelligence.application.duration_language import AMOUNT, explicit_minutes

from .monthly_language import SEARCH, Band, bands, clean

_WEEK = re.compile(r"\b(?:questa settimana|this week)\b")
_GOAL = re.compile(
    r"\b(?:(?:(?:voglio|vorrei|devo) |per )?(?:arrivare a|raggiungere|totalizzare)|"
    r"(?:voglio|vorrei|devo) registrare|(?:i want|i need|i'd like) to (?:reach|log|record|get to)|"
    r"(?:to )?reach|(?:il mio |my )?(?:obiettivo|target|goal)(?: è| is| di| of)? *:?) +"
)
_ADDITION = re.compile(
    r"\b(?:puoi |can you |please )?(?P<verb>aggiungi(?:mi)?|trova(?:mi)?|cerca(?:mi)?|"
    r"add|find(?: me)?|look for) (?P<before>altr[aei] |another |an extra |extra |an additional )?"
)
_AMOUNT = re.compile(rf"(?P<amount>{AMOUNT})(?=$|[\s,.;?!])")
_MORE = re.compile(r" (?:in più|aggiuntiv[ei]|extra|more|additional)\b")
_REST = re.compile(
    r"(?:quanto (?:tempo )?(?:(?:mi )?manca|(?:mi )?resta)|quanti minuti (?:mi )?(?:restano|mancano)|"
    r"how much(?: time)? (?:is left|remains|do i (?:still )?need|do i have left)|what's left)"
)
_PERSONAL = {
    "tempo personale",
    "tempo personale registrato",
    "tutte le attività",
    "totale personale",
    "personal time",
    "all activities",
    "my personal time",
    "my recorded time",
}
_SCOPE = re.compile(r"(?:di|per|of|for|on|across|su) (.+)")
_DETAIL = re.compile(r"(?:l'attività |la mia attività |(?:the |my )?activity )")
_LINK = re.compile(r"^(?:e |and )")
_PUNCT = " ,;.:?!"
_CHOICE = {
    "il residuo",
    "il resto",
    "per raggiungere l'obiettivo",
    "in totale",
    "totale",
    "the remainder",
    "the rest",
    "to reach the goal",
    "total",
    "in total",
}
_EXTRA = {"in più", "aggiuntivi", "extra", "additional", "more", "in addition"}


@dataclass(frozen=True, slots=True)
class Request:
    target: int | None
    extra: int | None
    title: str | None
    personal: bool
    search: bool
    windows: tuple[Band, ...]


def subject(value: str) -> tuple[str | None, bool]:
    match = _SCOPE.fullmatch(value)
    title = match[1] if match else value
    if title in _PERSONAL:
        return None, True
    return _DETAIL.sub("", title, count=1) or None, False


def _tail(value: str) -> str:
    return _LINK.sub("", value.strip(_PUNCT))


def _addition(value: str) -> tuple[int, str] | None:
    verb = _ADDITION.match(value)
    if not verb:
        return None
    source = value[verb.end() :]
    # English places "more" between the cardinal and the unit.
    source, inside = re.subn(
        r"^([a-z0-9é-]+(?: [a-z]+)?) (?:more|additional|extra) (?=hours?\b|minutes?\b)",
        r"\1 ",
        source,
        count=1,
    )
    amount = _AMOUNT.match(source)
    if not amount or not (minutes := explicit_minutes(amount["amount"])):
        return None
    after = _MORE.match(source, amount.end())
    if not (inside or after or verb["before"] or verb["verb"] in {"add", "aggiungi", "aggiungimi"}):
        return None
    return minutes, source[after.end() if after else amount.end() :]


def hint(text: str) -> bool:
    value = clean(text)
    return bool(
        _WEEK.search(value)
        and (_GOAL.search(value) or _REST.search(value))
        and _AMOUNT.search(value)
    )


def recognize(text: str, today: date) -> Request | None:
    value = clean(text)
    if not value:
        return None
    value, count = _WEEK.subn(" ", value)
    if count != 1:
        return None
    value = " ".join(value.strip(_PUNCT).split())
    leading = SEARCH.match(value)
    if leading:
        value = _tail(value[leading.end() :])
    if question := _REST.match(value):
        value = _tail(value[question.end() :])
    value = re.sub(r"^(?:please |per favore )", "", value)
    match = _GOAL.search(value)
    start = match or _ADDITION.search(value)
    if not start:
        return None
    prefix = value[: start.start()].strip(_PUNCT)
    extra = None
    if match and (first := _ADDITION.search(prefix)):
        prior = _addition(prefix[first.start() :])
        if not prior or _tail(prior[1]) not in {"", "and", "e"}:
            return None
        extra = prior[0]
        prefix = prefix[: first.start()].strip(_PUNCT)
    if prefix and not _SCOPE.fullmatch(prefix):
        return None
    target = None
    if match:
        amount = _AMOUNT.match(value, match.end())
        if not amount or not (target := explicit_minutes(amount["amount"])):
            return None
        rest = re.sub(r"^ (?:registrat[ei]|recorded|logged)\b", "", value[amount.end() :])
    else:
        addition = _addition(value[start.start() :])
        if not addition:
            return None
        extra, rest = addition
    tail = rest.strip(_PUNCT)
    subject_text = prefix
    if _SCOPE.fullmatch(tail) and not SEARCH.match(tail):
        if prefix:
            return None
        end = min(
            (
                m.start()
                for pattern in (_REST, SEARCH, _ADDITION, re.compile(r"[,;?!]|\.(?: |$)"))
                if (m := pattern.search(tail))
            ),
            default=len(tail),
        )
        subject_text = re.sub(r" (?:e|and)$", "", tail[:end].strip(_PUNCT))
        if not _SCOPE.fullmatch(subject_text):
            return None
        tail = tail[end:]
    title, personal = subject(subject_text)
    if not target and not subject_text:
        # A plain availability request needs neither an activity nor progress.
        return None
    tail = _tail(tail)
    if query := _REST.match(tail):
        tail = _tail(tail[query.end() :])
    if target and (alternative := _addition(tail)):
        if extra:
            return None
        extra, tail = alternative
        tail = _tail(tail)
    search = SEARCH.match(tail)
    if search:
        tail = tail[search.end() :].strip(_PUNCT)
    wants_space = bool(leading or search or extra)
    windows = bands(tail, today) if wants_space and tail else ()
    if tail and not windows:
        return None
    return Request(target, extra, title, personal, wants_space, windows)


def selection(text: str) -> int | str | None:
    value = clean(text)
    if value in _CHOICE:
        return "minimum"
    if value in _EXTRA:
        return "additional"
    value = re.sub("^(?:per |for )", "", value)
    return int(value) if re.fullmatch("[0-9]{1,5}", value) else explicit_minutes(value)
