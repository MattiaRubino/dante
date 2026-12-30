"""Exact, unit-bearing lengths in Italian and English. No owner or scheduling policy."""

import re


# Source constituents only. Words with approximate meanings and additive
# requests for disjoint intervals do not denote an exact continuous length.
def _cardinals() -> tuple[dict[str, int], dict[str, int]]:
    """Closed vocabulary for single- and double-digit quantities, independent of unit."""
    italian = [
        "uno",
        "due",
        "tre",
        "quattro",
        "cinque",
        "sei",
        "sette",
        "otto",
        "nove",
        "dieci",
        "undici",
        "dodici",
        "tredici",
        "quattordici",
        "quindici",
        "sedici",
        "diciassette",
        "diciotto",
        "diciannove",
    ]
    english = [
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "eleven",
        "twelve",
        "thirteen",
        "fourteen",
        "fifteen",
        "sixteen",
        "seventeen",
        "eighteen",
        "nineteen",
    ]
    it_tens = [
        "venti",
        "trenta",
        "quaranta",
        "cinquanta",
        "sessanta",
        "settanta",
        "ottanta",
        "novanta",
    ]
    en_tens = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
    it_words = {word: i for i, word in enumerate(italian, 1)}
    en_words = {word: i for i, word in enumerate(english, 1)}
    for tens, (it, en) in enumerate(zip(it_tens, en_tens, strict=True), 2):
        it_words[it] = en_words[en] = 10 * tens
        for unit in range(1, 10):
            stem = it[:-1] if unit in (1, 8) else it
            n = 10 * tens + unit
            it_words[stem + italian[unit - 1]] = n
            if unit == 3:
                it_words[stem + "tré"] = n
            for separator in (" ", "-"):
                en_words[en + separator + english[unit - 1]] = n
    return it_words, en_words


ITALIAN, ENGLISH = _cardinals()
_NUMBERS = {**ITALIAN, **ENGLISH, "un": 1, "una": 1, "un'": 1, "a": 1, "an": 1}
# Match bounded word shapes before dictionary validation. Avoid expanding the
# regex grammar by hundreds of number alternatives for each position.
# Only an English multiple of ten can introduce a second word. Otherwise
# scanning a sentence would absorb the word preceding "one hour".
_TENS = "|".join(word for word, n in ENGLISH.items() if n >= 20 and n % 10 == 0)
_UNITS = "|".join(word for word, n in ENGLISH.items() if n < 10)
CARDINAL = rf"(?:(?:{_TENS})[ -](?:{_UNITS})|[a-zé]{{1,20}})"
_MINUTE = (
    r"(?:[0-9]{1,4} *(?:minut[io]|minutes?|min|m)|(?:" + CARDINAL + r") (?:minut[io]|minutes?))"
)
_HOUR = (
    r"(?:[0-9]{1,2} *(?:ore|ora|hours?|h)|un['\u2019]ora|(?:" + CARDINAL + r") (?:ore|ora|hours?))"
)
_FRACTIONS = {
    "un quarto d'ora": 15,
    "a quarter of an hour": 15,
    "a quarter hour": 15,
    "mezz'ora": 30,
    "half an hour": 30,
    "half hour": 30,
    "tre quarti d'ora": 45,
    "three quarters of an hour": 45,
}
_FRACTION = "|".join(re.escape(key).replace("'", "['\u2019]") for key in _FRACTIONS)
_REMAINDERS = {
    "un quarto": 15,
    "a quarter": 15,
    "mezza": 30,
    "mezzo": 30,
    "a half": 30,
    "tre quarti": 45,
    "three quarters": 45,
}
_REMAINDER = "|".join(_REMAINDERS)
_JOIN = r"(?: (?:e |and )?|(?<=h)(?=[0-9]))"
_COMPOUND = rf"{_HOUR}(?:{_JOIN}(?:{_MINUTE}|{_REMAINDER}))?"
AMOUNT = rf"(?:{_FRACTION}|{_COMPOUND}|{_MINUTE})"
# A correction without a subject may have a second independent delta.
# Require explicit coordination or compact notation for its remainder.
_LINKED = r"(?: (?:e|and) |(?<=h)(?=[0-9]))"
DELTA = rf"(?:{_FRACTION}|{_HOUR}(?:{_LINKED}(?:{_MINUTE}|{_REMAINDER}))?|{_MINUTE})"
_HOURS = re.compile(rf"({_HOUR})(?:{_JOIN}({_MINUTE}|{_REMAINDER}))?")
_QUANTITY = re.compile(
    rf"([0-9]+|un'|{CARDINAL})(?: *(?:minutes?|minut[io]|min|m|ore|ora|hours?|h))?"
)


def _quantity(text: str) -> int:
    quantity = _QUANTITY.fullmatch(text)
    if quantity is None:
        raise ValueError("duration")
    number = quantity[1]
    if number.isdigit():
        return int(number)
    if number not in _NUMBERS:
        raise ValueError("duration")
    return _NUMBERS[number]


def minutes(duration: str, continuous: str = "") -> int:
    """Resolve only a whole, matched length. Never truncate a compound to its first value."""
    value = duration.lower().replace("\u2019", "'")
    if value in _FRACTIONS:
        return _FRACTIONS[value]
    hours = _HOURS.fullmatch(value)
    if hours:
        tail = hours[2]
        extra = 0
        if tail is not None:
            extra = _REMAINDERS[tail] if tail in _REMAINDERS else _quantity(tail)
        if extra >= 60:
            raise ValueError("duration")
        return _quantity(hours[1]) * 60 + extra
    # In "two consecutive hours" the number and unit straddle the qualifier.
    if continuous.lower().endswith((" hour", " hours")):
        return _quantity(value) * 60
    return _quantity(value)


def explicit_minutes(literal: str) -> int | None:
    """Resolve a complete amount without applying an owner's range policy."""
    # A standalone m can mean metres. Keep it only inside a compound time.
    if not re.fullmatch(AMOUNT, literal, re.I) or re.fullmatch(r"[0-9]+ *m", literal, re.I):
        return None
    try:
        return minutes(literal)
    except ValueError:
        return None
