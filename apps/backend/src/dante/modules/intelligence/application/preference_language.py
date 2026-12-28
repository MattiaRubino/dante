"""Shared lexical forms only. Dates, permission and adoption belong to Memory."""

import re

from . import duration_language as lengths

DAYS = (
    "lunedì",
    "martedì",
    "mercoledì",
    "giovedì",
    "venerdì",
    "sabato",
    "domenica",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
DATE = (
    r"(?:da |dal |from |starting )(?:domani|tomorrow|\d{4}-\d\d-\d\d|"
    + "|".join(day.replace("ì", "[iì]") for day in DAYS)
    + ")"
)

BLOCK = r"(?:blocchi da |blocks of |sessioni da |sessions of )?"
AMOUNT = lengths.AMOUNT
_DURATION = re.compile(rf"{BLOCK}(?P<value>{AMOUNT})", re.I)
# A single m outside an explicitly timed context can also mean metres.
_METRES = re.compile(r"[0-9]+ *m", re.I)


def duration(literal: str) -> int | None:
    match = _DURATION.fullmatch(literal)
    if not match or _METRES.fullmatch(match["value"]):
        return None
    try:
        result = lengths.minutes(match["value"])
    except ValueError:
        return None
    return result if 1 <= result <= 1440 else None


# A failed duration parse between two connectors cannot become a title.
# A final bare number can be a genuine title only when its role is explicit.
_UNRESOLVED = re.compile(
    r"\b(?:minut[io]|minutes?|hours?|ore|ora|min) +(?:per|for)\b|"
    r"\b(?:per|for|da|di) +(?:\w+ +){0,4}(?:minut[io]|minutes?|hours?|ore|ora|min)$|"
    r"\b[0-9]+ *(?:minut[io]|minutes?|hours?|ore|ora|min|h|m)\b|"
    r"^[0-9]+(?: *[mh])? +(?:per|for)\b|"
    r"\b(?:per|for|da|di) +[0-9]+(?: *[mh])?$",
    re.I,
)


_IN_TITLE = re.compile(rf"\b{AMOUNT}\b", re.I)


def unresolved_length(text: str) -> bool:
    # The lexical shape alone also matches titles such as "Happy Hours".
    return bool(_UNRESOLVED.search(text)) or any(
        duration(match[0]) is not None for match in _IN_TITLE.finditer(text)
    )


CONTRAST = r"(?:ma|però|invece|but|however|instead)"
WEEK = r"(?:questa settimana|this week)"
WEEK_MARKER = re.compile(rf"\b{WEEK}\b", re.I)
VALIDITY = rf"(?:{WEEK}|{DATE})"
ATTITUDE = r"preferisco|i (?:always )?prefer|la mia preferenza è|my preference is"
_WEEK = r"(?P<validity>questa settimana(?: però| invece)?|this week(?: however| instead)?)"
_ATTITUDE = rf"(?P<attitude>{ATTITUDE})"


def preference_orders(amount: str, period: str) -> tuple[str, str]:
    """One or two distinct dimensions, in spoken order. Consume the entire clause."""
    return (
        rf"{amount}(?: (?:e |and )?{period})?",
        rf"{period}(?: (?:per |for |e |and )?{amount})?",
    )


def weekly_exceptions(amount: str, period: str) -> tuple[re.Pattern[str], ...]:
    """Bind the time qualifier to a complete second declaration, in source order."""
    return tuple(
        re.compile(rf"(?:{CONTRAST},? +)?{pattern}", re.I)
        for values in preference_orders(amount, period)
        for pattern in (
            rf"{_WEEK},? +{_ATTITUDE} +{values}",
            rf"{_ATTITUDE} +{_WEEK},? +{values}",
            rf"{_ATTITUDE} +{values},? +{_WEEK}",
        )
    )


NAME = r"[^\n,;!?]{1,160}?"
PERIOD = r"al mattino|la mattina|di mattina|nel pomeriggio|il pomeriggio|al pomeriggio|la sera|di sera|in the (?:morning|afternoon|evening)|mornings|afternoons|evenings"
SERIES_KIND = r"serie|series|routine|evento ricorrente|recurring event"
SERIES = re.compile(rf"(?:(?:questa|questo|la|this|the) |l')?({SERIES_KIND})(?: (.+))?")
SERIES_START = re.compile(
    r"(?:(.+) )?(?:(?:iniziat[ao]|partit[ao]) (?:il |dal )?|dal |del |starting (?:on )?|started (?:on )?|from )(\d{4}-\d\d-\d\d)"
)


_SCOPE = re.compile(rf"\b{VALIDITY}\b", re.I)


def scope_in_name(name: str) -> re.Match[str] | None:
    """A dated series selector identifies an object, not the rule's validity."""
    scope = _SCOPE.search(name)
    if scope and scope.end() == len(name):
        series = SERIES.fullmatch(name.lower().replace("\u2019", "'"))
        if series and series[2] and SERIES_START.fullmatch(series[2]):
            return None
    return scope


_NATIVE_ATTITUDE = rf"(?:{ATTITUDE}|vorrei)"
_NESTED_ATTITUDE = re.compile(rf"\b{_NATIVE_ATTITUDE}\b", re.I)
_HEADER = (
    r"(?:(?:ricorda(?:ti)?(?: che)?|correggi|aggiorna|remember(?: that)?|update)[: ,]+)?"
    rf"(?:(?P<week>{VALIDITY})[, ]+)?(?:per (?!quanto riguarda )|for )"
    rf"(?P<title>{NAME})[, ]+"
    rf"(?P<attitude>{_NATIVE_ATTITUDE}) (?:sempre )?"
)
NATIVE_AMOUNT = rf"{BLOCK}(?P<amount>{AMOUNT})"
NATIVE_TIME = "(?P<period>" + PERIOD + ")"
_END = rf"(?:,? (?P<last>{VALIDITY}))?"
# Consume a complete statement. Both orders produce the same named evidence.
_ORDERS = preference_orders(NATIVE_AMOUNT, NATIVE_TIME)
DECLARATIONS = tuple(re.compile(_HEADER + order + _END) for order in _ORDERS)


def native_match(text: str) -> re.Match[str] | None:
    """Match the entire normalized base. The owner still verifies its meaning."""
    match = next((match for rule in DECLARATIONS if (match := rule.fullmatch(text))), None)
    # The final verb can also fit the header after backtracking over an
    # entire first declaration. Never resolve that declaration as a title.
    if match and not scope_in_name(match["title"]) and not _NESTED_ATTITUDE.search(match["title"]):
        return match
    return None
