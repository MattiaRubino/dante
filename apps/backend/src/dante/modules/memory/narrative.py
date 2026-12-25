"""Turn-limited intent and circumstance. A reported purchase never implies ownership."""

import re
from dataclasses import dataclass

from .admission import normalized

# A subject has no authority. Keep it separate from the time and never
# reconstruct an object, recipient, or event from the report.
_GOAL = re.compile(
    r"(?:oggi (?:voglio|vorrei) (?:andare a )?|today i (?:want to|would like to) )(?P<activity>.+)"
)
_MEAL = re.compile(
    r"(?:(?:mangio|pranzo) alle|i (?:eat|have lunch) at) ([01]?[0-9]|2[0-3])(?:[:.]([0-5][0-9]))?"
)
_CLAIM = r" (?:e ho (?:comprato|acquistato)|and i bought) "
_REPORT = re.compile(_CLAIM)
_DAY = re.compile(r"([^,]+), ([^,]+?)(?:" + _CLAIM + r"[\w '-]{1,120})?")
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
            r"\b(?:e|and|oggi|today|alle|at|before|prima|dopo|after|io|lei|lui|she|he)\b", value
        )
    ):
        return None
    return value


def _intent(text: str) -> tuple[str, int] | None:
    if len(text) > 350 or any(ch in text for ch in "?\n\r;"):
        return None
    value = normalized(text)
    if _RESIDUAL.search(value):
        return None
    clauses = _DAY.fullmatch(value)
    if not clauses:
        return None
    for goal, meal in ((clauses[1], clauses[2]), (clauses[2], clauses[1])):
        intent = _GOAL.fullmatch(goal)
        clock = _MEAL.fullmatch(meal)
        if intent and clock and (subject := activity(intent["activity"])):
            return subject, int(clock[1]) * 60 + int(clock[2] or 0)
    return None


def matches(text: str) -> bool:
    return _intent(text) is not None


@dataclass(frozen=True, slots=True, repr=False)
class DailyIntent:
    lunch_minute: int
    purchase_reported: bool
    activity: str


def plan(text: str, *, exclude_purchases: bool) -> DailyIntent | None:
    parts = _intent(text)
    if not parts:
        return None
    subject, minute = parts
    return DailyIntent(
        minute, not exclude_purchases and bool(_REPORT.search(normalized(text))), subject
    )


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
