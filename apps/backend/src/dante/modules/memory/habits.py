"""First-person habitual times. Interpret the whole utterance, never a substring."""

import re
from dataclasses import dataclass

from .admission import normalized
from .rules import Habit, Situation, Weekday


@dataclass(frozen=True, slots=True)
class Statement:
    habit: Habit
    condition: Situation
    minute: int
    variable_home: bool = False


@dataclass(frozen=True, slots=True)
class Question:
    habit: Habit
    condition: Situation | None
    weekday: Weekday | None = None


_PLACES: dict[str, Situation] = {
    "quando sono in ufficio": "office",
    "nei giorni in ufficio": "office",
    "in ufficio": "office",
    "a casa": "home",
    "quando sono a casa": "home",
    "il venerdì": "friday",
    "at the office": "office",
    "when i'm at the office": "office",
    "at home": "home",
    "on fridays": "friday",
}
_VERBS: dict[str, Habit] = {
    "mi alzo": "rise",
    "get up": "rise",
    "mi sveglio": "wake",
    "wake up": "wake",
    "faccio colazione": "breakfast",
    "have breakfast": "breakfast",
    "eat breakfast": "breakfast",
    "pranzo": "lunch",
    "have lunch": "lunch",
    "eat lunch": "lunch",
    "ceno": "dinner",
    "have dinner": "dinner",
    "eat dinner": "dinner",
    "vado a letto": "bedtime",
    "go to bed": "bedtime",
}
_ACTION = "|".join(map(re.escape, _VERBS))


def _statement_pattern(
    conditions: dict[str, Situation], *, live: bool, clock_first: bool = False
) -> re.Pattern[str]:
    place = "|".join(map(re.escape, conditions))
    between = rf"(?:(?P<middle>{place}) )?" if live else ""
    subject = (
        r"(?P<subject>i )?(?P<before>always |usually |normally |di solito |normalmente )?"
        rf"(?P<action>{_ACTION})"
    )
    clock = (
        r"(?P<at>alle|all'|at) ?(?P<hour>[01]?[0-9]|2[0-3])(?:[:.](?P<minute>[0-5][0-9]))?"
        r"(?P<period> am| pm)?"
    )
    body = (
        clock + ",? " + subject + r"(?P<after> sempre| di solito| abitualmente)?"
        if clock_first
        else subject + r" (?P<after>sempre |di solito |abitualmente )?" + between + clock
    )
    return re.compile(
        r"(?P<change>da questo mese |da oggi |from now on |starting this month )?"
        r"(?:(?P<leading>di solito|abitualmente|ogni giorno|ogni mattina|ogni sera|usually|every day),? )?"
        rf"(?:(?P<place>{place}),? )?"
        rf"{body}(?: (?P<suffix>{place}|ogni giorno|every day))?"
        r"(?P<variable>, a casa dipende|, at home it depends)?"
    )


_STATEMENT = _statement_pattern(_PLACES, live=False)
# Keep the old grammar immutable for source conversion. Only live statements
# admit the expanded set of recurring weekdays.
WEEKDAYS: dict[Weekday, str] = {
    "monday": "lunedì",
    "tuesday": "martedì",
    "wednesday": "mercoledì",
    "thursday": "giovedì",
    "friday": "venerdì",
    "saturday": "sabato",
    "sunday": "domenica",
}
DAY_LABELS: dict[Weekday, tuple[str, str]] = {
    day: (("la " if day == "sunday" else "il ") + name, "on " + day.title() + "s")
    for day, name in WEEKDAYS.items()
}
_RECURRING: dict[str, Weekday] = {
    form: day
    for day, name in WEEKDAYS.items()
    for form in (*[label.casefold() for label in DAY_LABELS[day]], "ogni " + name, "every " + day)
}
_LOCATIONS = {key: scope for key, scope in _PLACES.items() if scope in ("office", "home")}
_LIVE: dict[str, Situation] = {**_LOCATIONS, **_RECURRING}
_LIVE_STATEMENT = _statement_pattern(_LIVE, live=True)
_CLOCK_FIRST = _statement_pattern(_LIVE, live=True, clock_first=True)
_DAY_NAMES = {name: day for day, name in WEEKDAYS.items()}
_DAY = "|".join(map(re.escape, (*_RECURRING, *_DAY_NAMES)))
_LOCATION = "|".join(map(re.escape, _LOCATIONS))
_QUESTION = re.compile(
    rf"(?:(?P<prefix>{_DAY}|{_LOCATION}),? )?"
    r"(?P<intro>a che ora|quando|when do i|what time do i) (?:di solito |usually )?"
    rf"(?P<action>{_ACTION})(?: (?:di solito|usually))?"
    rf"(?: (?P<first>{_DAY}|{_LOCATION}))?(?: (?P<second>{_DAY}|{_LOCATION}))?"
)


def statement(question: str) -> Statement | None:
    """Live intake may evolve independently of the pre-v5 pointer reader."""
    return _statement(question, _LIVE_STATEMENT, _LIVE) or _statement(question, _CLOCK_FIRST, _LIVE)


def statement_v1(question: str) -> Statement | None:
    """Frozen semantics of admitted time statements for v1-4 conversion.

    Keep the statement grammar, civil clock and normalization compatible.
    New forms belong to live intake, never to the migration of old turns.
    """
    return _statement(question, _STATEMENT, _PLACES)


def _statement(
    question: str, pattern: re.Pattern[str], places: dict[str, Situation]
) -> Statement | None:
    if "?" in question or len(question.splitlines()) != 1 or "\n" in question:
        return None
    value = " ".join(question.casefold().replace("\u2019", "'").split()).strip(" .!?")
    match = pattern.fullmatch(value)
    if not match:
        return None
    english = match["at"] == "at"
    if bool(match["subject"]) != english:
        return None
    if english != (match["action"].split()[0] in {"get", "wake", "have", "eat", "go"}):
        return None
    middle = match.groupdict().get("middle")
    scopes = [places[v] for v in (match["place"], middle, match["suffix"]) if v and v in places]
    if len(scopes) > 1:
        return None
    place = scopes[0] if scopes else None
    if (
        place in WEEKDAYS
        and pattern is not _STATEMENT
        and (
            match["leading"] in {"ogni giorno", "ogni mattina", "ogni sera", "every day"}
            or match["suffix"] in {"every day", "ogni giorno"}
        )
    ):
        return None
    habit = _VERBS[match["action"]]
    if match["variable"] and (place != "office" or habit != "lunch"):
        return None
    hour = int(match["hour"])
    if match["period"]:
        if not english or not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if match["period"] == " pm" else 0)
    # Retain the original conditional lunch grammar. New English patterns
    # require an unambiguous civil clock rather than assuming morning/evening.
    if (
        english
        and not match["period"]
        and 1 <= hour <= 12
        and not match["minute"]
        and not (
            place and habit == "lunch" and (pattern is _STATEMENT or place in {"office", "home"})
        )
    ):
        return None
    if not place:
        habitual = any(match[key] for key in ("leading", "before", "after", "suffix"))
        # A bare first-person present can refer to today's plan. Require
        # explicit recurrence for meals and a precise clock for English.
        if not habitual and (pattern is _CLOCK_FIRST or habit not in {"rise", "wake", "bedtime"}):
            return None
    if (match["leading"] == "ogni mattina" and not 6 <= hour < 12) or (
        match["leading"] == "ogni sera" and hour < 18
    ):
        return None
    return Statement(
        habit, place or "usual", hour * 60 + int(match["minute"] or 0), bool(match["variable"])
    )


def recall(question: str) -> Question | None:
    match = _QUESTION.fullmatch(normalized(question))
    if not match:
        return None
    scopes = [v for v in (match["prefix"], match["first"], match["second"]) if v]
    places = [_LOCATIONS[v] for v in scopes if v in _LOCATIONS]
    days = [v for v in scopes if v not in _LOCATIONS]
    if len(places) > 1 or len(days) > 1:
        return None
    weekday = None
    if days:
        if days[0] in _DAY_NAMES and not places:
            return None
        weekday = _RECURRING.get(days[0]) or _DAY_NAMES.get(days[0])
    return Question(
        _VERBS[match["action"]], places[0] if places else weekday, weekday if places else None
    )
