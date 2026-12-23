"""Turn-limited intent and circumstance. A reported purchase never implies ownership."""

import re
from dataclasses import dataclass

from .admission import normalized

# Match the daily request separately. No object or third-party slot is extracted
# while routing, before the personal control has been read.
_DAY = re.compile(
    r"(?:oggi (?:voglio|vorrei) (?:andare a )?correre, (?:mangio|pranzo) alle|"
    r"today i (?:want to|would like to) (?:go for a run|run), i eat at) "
    r"([01]?\d|2[0-3])(?:[:.]([0-5]\d))?"
    r"(?: (?:e ho (?:comprato|acquistato)|and i bought) [\w '-]{1,120})?"
)
_REPORT = re.compile(r" (?:e ho (?:comprato|acquistato)|and i bought) ")


def matches(text: str) -> bool:
    if "?" in text or "\n" in text or len(text) > 350:
        return False
    value = normalized(text)
    if re.search(
        r"\b(?:non|ricorda(?:ti)?|salva|save|remember|don't|never|not|ma|but|poi|then)\b", value
    ):
        return False
    return bool(_DAY.fullmatch(value))


@dataclass(frozen=True, slots=True, repr=False)
class DailyRun:
    lunch_minute: int
    purchase_reported: bool


def plan(text: str, *, exclude_purchases: bool) -> DailyRun | None:
    if not matches(text):
        return None
    value = normalized(text)
    match = _DAY.fullmatch(value)
    if not match:
        return None
    return DailyRun(
        int(match[1]) * 60 + int(match[2] or 0),
        not exclude_purchases and bool(_REPORT.search(value)),
    )


def gift(text: str) -> bool:
    return "?" not in text and bool(
        re.fullmatch(
            r"(?:era un regalo(?: per [\w '-]{1,60})?|it was a gift(?: for [\w '-]{1,60})?)",
            normalized(text),
        )
    )
