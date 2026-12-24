"""First-person habitual times. Interpret the whole utterance, never a substring."""

import re
from dataclasses import dataclass

from .admission import normalized
from .rules import Habit, Situation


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
    friday: bool = False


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
_PLACE = "|".join(map(re.escape, _PLACES))
_ACTION = "|".join(map(re.escape, _VERBS))
_STATEMENT = re.compile(
    r"(?P<change>da questo mese |da oggi |from now on |starting this month )?"
    r"(?:(?P<leading>di solito|abitualmente|ogni giorno|ogni mattina|ogni sera|usually|every day),? )?"
    rf"(?:(?P<place>{_PLACE}),? )?"
    r"(?P<subject>i )?(?P<before>always |usually |normally |di solito |normalmente )?"
    rf"(?P<action>{_ACTION}) (?P<after>sempre |di solito |abitualmente )?"
    r"(?P<at>alle|all'|at) ?(?P<hour>[01]?[0-9]|2[0-3])(?:[:.](?P<minute>[0-5][0-9]))?"
    r"(?P<period> am| pm)?"
    rf"(?: (?P<suffix>{_PLACE}|ogni giorno|every day))?"
    r"(?P<variable>, a casa dipende|, at home it depends)?"
)
_QUESTION = re.compile(
    r"(?P<intro>a che ora|quando|when do i|what time do i) (?:di solito |usually )?"
    rf"(?P<action>{_ACTION})(?: (?:di solito|usually))?"
    r"(?P<friday> (?:il )?venerdì| on fridays)?"
    rf"(?: (?P<place>{_PLACE}))?"
)


def statement(question: str) -> Statement | None:
    """Live intake may evolve independently of the pre-v5 pointer reader."""
    return statement_v1(question)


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
    suffix = _PLACES.get(match["suffix"])
    if match["place"] and suffix:
        return None
    place = _PLACES.get(match["place"]) or suffix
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
    match = _QUESTION.fullmatch(normalized(question))
    if not match:
        return None
    place = _PLACES.get(match["place"])
    if match["friday"] and not place:
        if match["friday"] == " venerdì":
            return None
        place = "friday"
    return Question(_VERBS[match["action"]], place, bool(match["friday"] and place != "friday"))
