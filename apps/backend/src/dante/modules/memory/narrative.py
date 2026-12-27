"""Turn-limited intent and circumstance. A reported purchase never implies ownership."""

import re
from dataclasses import dataclass

from .admission import normalized
from .habit_language import civil_time
from .rules import Habit, Situation

# A subject has no authority. Keep it separate from the time and never
# reconstruct an object, recipient, or event from the report.
_GOAL = re.compile(
    r"(?:(?:voglio|vorrei) (?:andare a )?|i(?: want to| would like to|'d like to) )(?P<activity>.+)"
)
_MEAL = re.compile(r"(?P<action>mangio|pranzo|i eat(?: lunch)?|i have lunch) (?P<clock>.+)")
_PURCHASE = r"(?:ho (?:comprato|acquistato)|i (?:bought|purchased)) "
_REPORT = re.compile(_PURCHASE)
_SEPARATOR = re.compile(r"(?:[.,] +(?:(?:e|and) )?| (?:e|and) )")
_TODAY = re.compile(r"^(?:oggi|today) | (?:oggi|today)$")
# Discard objects. Require a single independently delimited report even
# under exclusion, without resolving the purchase, its owner or its use.
_OPAQUE = re.compile(_PURCHASE + r"[\w '-]{1,120}")
_OTHER = re.compile(r"\b(?:lei|lui|she|he|you|they|noi|loro|tu|voi|domani|tomorrow|oggi|today)\b")
_RESIDUAL = re.compile(
    r"\b(?:non|ricorda(?:ti|re)?|salva(?:re)?|save|remember|don't|never|not|ma|but|poi|then|"
    r"cancella(?:re)?|prenota(?:re)?|sposta(?:re)?|elimina(?:re)?|aggiung[io]|delete|book|move|"
    r"confermo|confirm|se|if|oppure|invece|domani|tomorrow|ieri|yesterday|o|or)\b"
)


def activity(value: str) -> str | None:
    if (
        len(value) > 96
        or not re.fullmatch(r"[^\W\d_][^\W_]*(?:[ '\-][^\W_]+)*", value)
        or _RESIDUAL.search(value)
        or re.search(
            r"\b(?:e|and|oggi|today|alle|at|before|prima|dopo|after|io|lei|lui|she|he|i (?:bought|purchased)|ho (?:comprato|acquistato)|you|they)\b",
            value,
        )
    ):
        return None
    return value


@dataclass(frozen=True, slots=True, repr=False)
class DailyIntent:
    lunch_minute: int
    purchase_reported: bool
    activity: str


def _intent(text: str, *, exclude_purchases: bool) -> DailyIntent | None:
    if len(text) > 350 or any(ch in text for ch in "?\n\r;"):
        return None
    value = normalized(text)
    if _RESIDUAL.search(value):
        return None
    clauses = _SEPARATOR.split(value, maxsplit=3)
    if len(clauses) not in (2, 3):
        return None
    today = False
    subject = None
    minute = None
    report = None
    for clause in clauses:
        core, days = _TODAY.subn("", clause)
        if days:
            if today or days != 1:
                return None
            today = True
        if _OTHER.search(core):
            return None
        if goal := _GOAL.fullmatch(core):
            if subject or not (subject := activity(goal["activity"])):
                return None
        elif meal := _MEAL.fullmatch(core):
            if minute is not None:
                return None
            minute = civil_time(
                meal["clock"], english=meal["action"].startswith("i "), allow_bare=True
            )
            if minute is None:
                return None
        elif not days and report is None and _OPAQUE.fullmatch(core):
            report = core
        else:
            return None
    if not today or not subject or minute is None:
        return None
    return DailyIntent(
        minute,
        not exclude_purchases and report is not None and bool(_REPORT.match(report)),
        subject,
    )


_TOMORROW = re.compile(
    r"(?:domani sarò|tomorrow i(?: will|'ll) be) (in ufficio|a casa|at the office|at home)"
)
_BEFORE = re.compile(
    r"(?:trovami (?:un posto|tempo|uno spazio) per|vorrei|find time (?:for|to)|i(?: want to|'d like to)) "
    r"(?P<activity>.+?) (?:prima |before )(?P<boundary>.+)"
)
_BOUNDARIES: dict[str, Habit] = {
    "di svegliarmi": "wake",
    "i wake up": "wake",
    "di alzarmi": "rise",
    "i get up": "rise",
    "di colazione": "breakfast",
    "di fare colazione": "breakfast",
    "breakfast": "breakfast",
    "di pranzo": "lunch",
    "di pranzare": "lunch",
    "lunch": "lunch",
    "di cena": "dinner",
    "di cenare": "dinner",
    "dinner": "dinner",
    "di andare a letto": "bedtime",
    "i go to bed": "bedtime",
    "bedtime": "bedtime",
}


def before_time(value: str) -> tuple[Situation, Habit, str] | None:
    parts = re.split(r"[.,] +", value, maxsplit=2)
    if len(parts) != 2:
        return None
    for context, request in (parts, parts[::-1]):
        if not (place := _TOMORROW.fullmatch(context)) or not (goal := _BEFORE.fullmatch(request)):
            continue
        if (kind := _BOUNDARIES.get(goal["boundary"])) and (subject := activity(goal["activity"])):
            return (
                "office" if place[1] in ("in ufficio", "at the office") else "home",
                kind,
                subject,
            )
    return None


def matches(text: str) -> bool:
    return _intent(text, exclude_purchases=True) is not None


def plan(text: str, *, exclude_purchases: bool) -> DailyIntent | None:
    return _intent(text, exclude_purchases=exclude_purchases)


def gift(text: str) -> bool:
    value = normalized(text)
    return (
        not any(ch in text for ch in "?\n\r;")
        and not _RESIDUAL.search(value)
        and bool(
            re.fullmatch(
                r"(?:era un regalo(?: per [\w '-]{1,60})?|it was a gift(?: for [\w '-]{1,60})?)",
                value,
            )
        )
    )
