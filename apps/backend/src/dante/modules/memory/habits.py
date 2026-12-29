"""First-person habitual times. Interpret the whole utterance, never a substring."""

import re
from dataclasses import dataclass, replace

from . import habit_language as language
from .admission import PreferenceSplit, interior_preference, normalized, preference_splits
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


def _legacy_pattern() -> re.Pattern[str]:
    place = "|".join(map(re.escape, _PLACES))
    subject = (
        r"(?P<subject>i )?(?P<before>always |usually |normally |di solito |normalmente )?"
        rf"(?P<action>{_ACTION})"
    )
    clock = (
        r"(?P<at>alle|all'|at) ?(?P<hour>[01]?[0-9]|2[0-3])(?:[:.](?P<minute>[0-5][0-9]))?"
        r"(?P<period> am| pm)?"
    )
    body = subject + r" (?P<after>sempre |di solito |abitualmente )?" + clock
    return re.compile(
        r"(?P<change>da questo mese |da oggi |from now on |starting this month )?"
        r"(?:(?P<leading>di solito|abitualmente|ogni giorno|ogni mattina|ogni sera|usually|every day),? )?"
        rf"(?:(?P<place>{place}),? )?"
        rf"{body}(?: (?P<suffix>{place}|ogni giorno|every day))?"
        r"(?P<variable>, a casa dipende|, at home it depends)?"
    )


_STATEMENT = _legacy_pattern()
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
_DAY_NAMES = {name: day for day, name in WEEKDAYS.items()}
_LANGUAGE = language.Language(
    tuple(_VERBS), tuple(_LOCATIONS), tuple(_RECURRING), tuple(_DAY_NAMES)
)


def _english(verb: str) -> bool:
    return verb.split()[0] in {"get", "wake", "have", "eat", "go"}


def statement(question: str) -> Statement | None:
    """Live intake may evolve independently of the pre-v5 pointer reader."""
    clause = _clause(question, 0, len(question))
    return clause.value if clause else None


@dataclass(frozen=True, slots=True, repr=False)
class Clause:
    start: int
    end: int
    value: Statement
    parts: tuple[language.Part, ...]
    habitual: bool


@dataclass(frozen=True, slots=True, repr=False)
class Correction:
    antecedent: int
    parts: tuple[language.Part, ...]


@dataclass(frozen=True, slots=True, repr=False)
class Bundle:
    items: tuple[Clause, ...]
    values: tuple[Statement, ...]
    conflict: bool
    correction: Correction | None = None


@dataclass(frozen=True, slots=True, repr=False)
class Combined:
    times: Bundle
    preference: PreferenceSplit


def _shift(values: Bundle, offset: int) -> Bundle:
    if not offset:
        return values

    def shifted(parts: tuple[language.Part, ...]) -> tuple[language.Part, ...]:
        return tuple(replace(p, start=p.start + offset, end=p.end + offset) for p in parts)

    change = values.correction
    return replace(
        values,
        items=tuple(
            replace(
                item, start=item.start + offset, end=item.end + offset, parts=shifted(item.parts)
            )
            for item in values.items
        ),
        correction=replace(change, parts=shifted(change.parts)) if change else None,
    )


def combined(text: str) -> Combined | None:
    """Bind each direct declaration in the coordinates of the original request."""
    if not contains_time_claim(text):
        return None
    found = None
    for pref in preference_splits(text, require_directive=False):
        start, end = pref.remainder
        times = bundle(text[start:end])
        if not times:
            continue
        if found:
            return None
        found = Combined(_shift(times, start), pref)
    for pref in interior_preference(text, lambda prefix: _statements(prefix) is not None):
        if not pref.trailing:
            continue
        # Each side must stand alone. Preserve the original offsets when
        # checking duplicate and contradictory claims across the boundary.
        suffix = bundle(text[slice(*pref.trailing)])
        if not suffix:
            continue
        if found:
            return None
        prefix = _statements(text[: pref.remainder[1]])
        if not prefix:
            continue
        suffix = _shift(suffix, pref.trailing[0])
        items = (*prefix.items, *suffix.items)
        if suffix.correction:
            # The right-hand correction must have a unique antecedent
            # even when the other side mentions the same habit.
            index = len(prefix.items) + suffix.correction.antecedent
            subject = items[index].value
            if any(
                (p.value.habit, p.value.condition) == (subject.habit, subject.condition)
                for p in prefix.items
            ):
                return None
            revised = next(
                v
                for v in suffix.values
                if (v.habit, v.condition) == (subject.habit, subject.condition)
            )
            corrected = list(items)
            corrected[index] = replace(items[index], value=revised)
            merged = replace(
                _group(corrected),
                items=items,
                correction=replace(suffix.correction, antecedent=index),
            )
        else:
            merged = _group(list(items))
        found = Combined(merged, pref)
    return found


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
    return _LANGUAGE.private_fragment(text)


_CORRECTION = re.compile(
    r"(?<!\w)(?P<cue>anzi|mi[ \t]+correggo|rettifica|actually|correction|i[ \t]+mean)\b[:,]?\s+",
    re.I,
)


def _fits_daily(daily: str | None, minute: int) -> bool:
    if daily in {"ogni mattina", "every morning"}:
        return 360 <= minute < 720
    return daily not in {"ogni sera", "every evening"} or minute >= 1080


def bundle(text: str) -> Bundle | None:
    """Bind one explicit revision to its source, never to the nearest clock."""
    if "?" in text:
        return None
    cue = _CORRECTION.search(text)
    if not cue:
        return _statements(text)
    if _CORRECTION.search(text, cue.end()):
        return None
    original = _statements(text[: cue.start()].rstrip(" \t,;"))
    if not original or original.conflict:
        return None
    start, end = cue.end(), len(text.rstrip(" .!\t\r\n"))
    clock = _LANGUAGE.clock_only(text, start, end)
    parts: tuple[language.Part, ...]
    minute: int | None = None
    if clock:
        if len(original.items) != 1:
            return Bundle(original.items, (), True)
        index = 0
        parts = (language.Part("clock", start, end),)
    else:
        stated = _clause(text, start, end)
        if not stated:
            return None
        matches = [
            i
            for i, item in enumerate(original.items)
            if (item.value.habit, item.value.condition, item.value.variable_home)
            == (stated.value.habit, stated.value.condition, stated.value.variable_home)
        ]
        if len(matches) != 1:
            return None
        index, parts, minute = matches[0], stated.parts, stated.value.minute
    target = original.items[index]
    reading = _LANGUAGE.read(text, target.start, target.end)
    if not reading:
        return None
    if clock:
        minute = language.civil_time(
            clock,
            english=_english(reading.tokens["verb"]),
            allow_bare=target.value.condition in {"home", "office"}
            and target.value.habit == "lunch",
        )
    if minute is None or not _fits_daily(reading.tokens.get("daily"), minute):
        return None
    revision = Correction(index, (language.Part("revision", cue.start(), cue.end("cue")), *parts))
    values = tuple(replace(v, minute=minute) if v == target.value else v for v in original.values)
    return Bundle(original.items, values, False, revision)


def _statements(text: str) -> Bundle | None:
    """Only complete, independently scoped clauses can share a transaction."""
    items: list[Clause] = []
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
        if coordinated and not _compatible(items[-1], part):
            return None
        items.append(part)
        coordinated = not boundary["sentence"]
        start = boundary.end()
        prefix_commas = 0
    tail = _clause(text, start, clean_end)
    if not tail or (coordinated and not _compatible(items[-1], tail)):
        return None
    items.append(tail)
    return _group(items)


def _group(items: list[Clause]) -> Bundle:
    distinct: dict[tuple[Habit, Situation], Statement] = {}
    conflict = False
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


def _compatible(left: Clause, right: Clause) -> bool:
    # A bare adjacent action could share the stated weekday or location.
    if (left.value.condition == "usual") == (right.value.condition == "usual"):
        return True
    general = left if left.value.condition == "usual" else right
    return general.habitual


def _clause(text: str, start: int, end: int) -> Clause | None:
    raw = text[start:end]
    if "?" in raw or len(raw.splitlines()) != 1 or "\n" in raw:
        return None
    start, end = end - len(raw.lstrip()), start + len(raw.rstrip(" .!\t"))
    reading = _LANGUAGE.read(text, start, end)
    if not reading:
        return None
    fields = reading.tokens
    if "clock" not in fields or fields.keys() & {"request", "day"}:
        return None
    english = _english(fields["verb"])
    if (english and fields.get("subject") != "i") or (
        not english and fields.get("subject") not in {None, "io"}
    ):
        return None
    habit = _VERBS[fields["verb"]]
    location = _LOCATIONS.get(fields.get("location", ""))
    weekday = _RECURRING.get(fields.get("weekday", ""))
    if weekday and (location or "daily" in fields):
        return None
    if "variable" in fields and (location != "office" or habit != "lunch"):
        return None
    # A leading clock on its own can be a plan for today.
    if not (location or weekday or reading.habitual) and (
        habit not in {"wake", "rise", "bedtime"}
        or next(p.role for p in reading.parts if p.role in {"clock", "action"}) == "clock"
    ):
        return None
    minute = language.civil_time(
        fields["clock"], english=english, allow_bare=bool(location and habit == "lunch")
    )
    if minute is None:
        return None
    if not _fits_daily(fields.get("daily"), minute):
        return None
    value = Statement(habit, location or weekday or "usual", minute, "variable" in fields)
    return Clause(start, end, value, reading.parts, reading.habitual)


def statement_v1(question: str) -> Statement | None:
    """Frozen semantics of admitted time statements for v1-4 conversion.

    Keep the statement grammar, civil clock and normalization compatible.
    New forms belong to live intake, never to the migration of old turns.
    """
    if "?" in question or len(question.splitlines()) != 1 or "\n" in question:
        return None
    value = " ".join(question.casefold().replace("\u2019", "'").split()).strip(" .!?")
    match = _STATEMENT.fullmatch(value)
    if not match:
        return None
    english = match["at"] == "at"
    if bool(match["subject"]) != english:
        return None
    if english != (match["action"].split()[0] in {"get", "wake", "have", "eat", "go"}):
        return None
    scopes = [_PLACES[v] for v in (match["place"], match["suffix"]) if v and v in _PLACES]
    if len(scopes) > 1:
        return None
    place = scopes[0] if scopes else None
    habit = _VERBS[match["action"]]
    if match["variable"] and (place != "office" or habit != "lunch"):
        return None
    hour = int(match["hour"])
    if match["period"]:
        if not english or not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if match["period"] == " pm" else 0)
    if (
        english
        and not match["period"]
        and 1 <= hour <= 12
        and not match["minute"]
        and not (place and habit == "lunch")
    ):
        return None
    if not place:
        habitual = any(match[key] for key in ("leading", "before", "after", "suffix"))
        # A bare first-person present can refer to today's plan. Require
        # explicit recurrence for meals and a precise clock for English.
        if not habitual and habit not in {"rise", "wake", "bedtime"}:
            return None
    if (match["leading"] == "ogni mattina" and not 6 <= hour < 12) or (
        match["leading"] == "ogni sera" and hour < 18
    ):
        return None
    return Statement(
        habit, place or "usual", hour * 60 + int(match["minute"] or 0), bool(match["variable"])
    )


def recall(question: str) -> Question | None:
    text = normalized(question)
    match = _LANGUAGE.read(text, 0, len(text))
    if not match:
        return None
    fields = match.tokens
    if "request" not in fields or fields.keys() & {
        "clock",
        "directive",
        "variable",
        "change",
        "subject",
    }:
        return None
    if _english(fields["verb"]) != fields["request"].endswith(" i"):
        return None
    if next(p.role for p in match.parts if p.role in {"action", "request"}) != "request":
        return None
    places = [_LOCATIONS[fields["location"]]] if "location" in fields else []
    days = [fields[k] for k in ("day", "weekday") if k in fields]
    if len(days) > 1 or "daily" in fields:
        return None
    weekday = None
    if days:
        if days[0] in _DAY_NAMES and not places:
            return None
        weekday = _RECURRING.get(days[0]) or _DAY_NAMES.get(days[0])
    return Question(
        _VERBS[fields["verb"]], places[0] if places else weekday, weekday if places else None
    )
