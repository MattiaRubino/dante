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


@dataclass(frozen=True, slots=True, repr=False)
class Clause:
    start: int
    end: int
    value: Statement


@dataclass(frozen=True, slots=True, repr=False)
class Bundle:
    items: tuple[Clause, ...]
    values: tuple[Statement, ...]
    conflict: bool


# Keep clock punctuation, introductory commas and the explicit home exception.
# Offsets always refer to the unnormalized message.
_JOIN = re.compile(
    r"(?P<sentence>[;!\n]|\.(?!\d))\s*|"
    r"(?P<comma>,)(?!\s*(?:a casa dipende|at home it depends)\b)\s*(?:(?:e|and)\s+)?|"
    r"\b(?:e|and)\s+",
    re.I,
)


def contains_time_claim(text: str) -> bool:
    """A partial match can only block unmasked dialogue, never supply a value."""
    value = normalized(text)

    def starts_at(offset: int) -> bool:
        for grammar in (_LIVE_STATEMENT, _CLOCK_FIRST):
            match = grammar.match(value, offset)
            if match and _statement(match[0], grammar, _LIVE):
                return True
        return False

    return starts_at(0) or any(starts_at(boundary.end()) for boundary in _JOIN.finditer(value))


def bundle(text: str) -> Bundle | None:
    """Only complete, independently scoped clauses can share a transaction."""
    if "?" in text:
        return None
    items: list[Clause] = []
    distinct: dict[tuple[Habit, Situation], Statement] = {}
    conflict = False
    start = 0
    coordinated = False
    clean_end = len(text.rstrip(" .!\t\r\n"))
    prefix_commas = 0
    for boundary in _JOIN.finditer(text, 0, clean_end):
        part = _clause(text, start, boundary.start())
        if not part:
            # The live grammar permits one comma after each of the
            # frequency, condition and leading clock. Bound rescans.
            if boundary["comma"] and prefix_commas < 3:
                prefix_commas += 1
                continue
            return None
        if coordinated and not _compatible(text, items[-1], part):
            return None
        items.append(part)
        coordinated = not boundary["sentence"]
        start = boundary.end()
        prefix_commas = 0
    tail = _clause(text, start, clean_end)
    if not tail or (coordinated and not _compatible(text, items[-1], tail)):
        return None
    items.append(tail)
    for part in items:
        value = part.value
        key = value.habit, value.condition
        prior = distinct.get(key)
        if prior and prior.minute != value.minute:
            conflict = True
        if not prior or value.variable_home:
            distinct[key] = value
    if ("lunch", "home") in distinct and any(v.variable_home for v in distinct.values()):
        conflict = True
    return Bundle(tuple(items), () if conflict else tuple(distinct.values()), conflict)


def _compatible(text: str, left: Clause, right: Clause) -> bool:
    # A bare adjacent action could share the stated weekday or location.
    # Require explicit frequency for the general claim in either order.
    if (left.value.condition == "usual") == (right.value.condition == "usual"):
        return True
    general = left if left.value.condition == "usual" else right
    raw = text[general.start : general.end]
    return any(
        _statement(raw, pattern, _LIVE, require_frequency=True)
        for pattern in (_LIVE_STATEMENT, _CLOCK_FIRST)
    )


def _clause(text: str, start: int, end: int) -> Clause | None:
    raw = text[start:end]
    value = statement(raw.strip())
    if not value:
        return None
    return Clause(end - len(raw.lstrip()), start + len(raw.rstrip()), value)


def statement_v1(question: str) -> Statement | None:
    """Frozen semantics of admitted time statements for v1-4 conversion.

    Keep the statement grammar, civil clock and normalization compatible.
    New forms belong to live intake, never to the migration of old turns.
    """
    return _statement(question, _STATEMENT, _PLACES)


def _statement(
    question: str,
    pattern: re.Pattern[str],
    places: dict[str, Situation],
    *,
    require_frequency: bool = False,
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
        if not habitual and (
            require_frequency or pattern is _CLOCK_FIRST or habit not in {"rise", "wake", "bedtime"}
        ):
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
