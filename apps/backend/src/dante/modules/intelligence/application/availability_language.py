"""Exact lengths for a single free interval. No clock, model or agenda authority."""

import re


# Source constituents only. Words with approximate meanings and additive
# requests for disjoint intervals do not denote an exact continuous length.
def _cardinals() -> dict[str, int]:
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
    result = {"un": 1, "una": 1, "un'": 1, "a": 1, "an": 1}
    for words in (italian, english):
        result.update((word, i) for i, word in enumerate(words, 1))
    for tens, (it, en) in enumerate(zip(it_tens, en_tens, strict=True), 2):
        result[it] = result[en] = 10 * tens
        for unit in range(1, 10):
            stem = it[:-1] if unit in (1, 8) else it
            n = 10 * tens + unit
            result[stem + italian[unit - 1]] = n
            if unit == 3:
                result[stem + "tré"] = n
            for separator in (" ", "-"):
                result[en + separator + english[unit - 1]] = n
    return result


_NUMBERS = _cardinals()
# Match bounded word shapes before dictionary validation. Avoid expanding the
# regex grammar by hundreds of number alternatives for each position.
_CARDINAL = r"[a-zé]{1,20}(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?"
_MINUTE = (
    r"(?:[0-9]{1,4} *(?:minut[io]|minutes?|min|m)|(?:" + _CARDINAL + r") (?:minut[io]|minutes?))"
)
_HOUR = (
    r"(?:[0-9]{1,2} *(?:ore|ora|hours?|h)|un['\u2019]ora|(?:" + _CARDINAL + r") (?:ore|ora|hours?))"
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
_AMOUNT = rf"(?:{_FRACTION}|{_COMPOUND}|{_MINUTE})"
_HOURS = re.compile(rf"({_HOUR})(?:{_JOIN}({_MINUTE}|{_REMAINDER}))?")
_QUANTITY = re.compile(
    rf"([0-9]+|un'|{_CARDINAL})(?: *(?:minutes?|minut[io]|min|m|ore|ora|hours?|h))?"
)
_PREFIX = r"(?:ho |i have |for )?"
_SLOT = (
    r"(?:(?:uno (?:spazio|slot)|un (?:intervallo|blocco|buco))"
    r"(?: libero)? (?:di|da)|a (?:free )?(?:slot|window|block) of)"
)
_CONTINUITY = (
    r"(?:consecutiv[ioae]|di fila|di seguito|ininterrott[ioae]|liber[ioae]"
    r"|straight|in a row|consecutive|uninterrupted|free)"
)

# One duration, one continuity witness. When both slot and adjective are
# present the adjective remains the witness, as in the original profile.
LENGTHS = (
    rf"{_PREFIX}(?:{_SLOT} )?(?P<duration>{_AMOUNT}) (?P<continuous>{_CONTINUITY})",
    rf"{_PREFIX}(?:{_SLOT} )?(?P<duration>[0-9]{{1,4}}|{_CARDINAL}) (?P<continuous>consecutive|free|uninterrupted) minutes?",
    rf"{_PREFIX}(?:{_SLOT} )?(?P<duration>[0-9]{{1,2}}|{_CARDINAL}) (?P<continuous>(?:consecutive|free|uninterrupted) hours?)",
    rf"{_PREFIX}(?P<continuous>{_SLOT}|liber[oa] per|free for) (?P<duration>{_AMOUNT})",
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


def minutes(duration: str, continuous: str) -> int:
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


# Endpoints are a pair. Keep the introducers in the source anchors. Compact
# ranges require minutes or an explicit meridiem at both ends so a bare
# difference, date or identifier cannot be interpreted as a pair of clocks.
_HH = r"(?:[01]?[0-9]|2[0-3])"
_MM = r"[:.][0-5][0-9]"
_HALF = r" ?[ap]m"
_TIME = rf"{_HH}(?:{_MM})?(?:{_HALF})?"
_EXPLICIT = rf"{_HH}(?:{_MM}(?:{_HALF})?|{_HALF})"
WINDOWS = (
    rf"(?P<window_start>(?:[tf]ra (?:le (?:ore )?)?|between ){_TIME}) (?P<window_end>(?:e (?:le (?:ore )?)?|and ){_TIME})",
    rf"(?P<window_start>(?:dalle (?:ore )?|from ){_TIME}) (?P<window_end>(?:(?:fino )?alle (?:ore )?|to |until ){_TIME})",
    rf"(?P<window_start>{_EXPLICIT})(?: *[-\u2013\u2014] *| to )(?P<window_end>{_EXPLICIT})",
)
_ENDPOINT = re.compile(rf"(?<!\S)({_HH}(?:{_MM})?)(?: ?([ap]m))?$", re.I)


_WINDOW_HINTS = tuple(re.compile(rf"\b{pattern}\b", re.I) for pattern in WINDOWS)


def has_window(text: str) -> bool:
    return any(pattern.search(text) for pattern in _WINDOW_HINTS)


def window_clocks(start: str, end: str) -> tuple[str, str]:
    """Preserve both civil readings. Never infer the missing half of a 12h pair."""
    left, right = _ENDPOINT.search(start), _ENDPOINT.search(end)
    if not left or not right or bool(left[2]) != bool(right[2]):
        raise ValueError("clock pair")

    def clock(part: re.Match[str]) -> str:
        value = part[1].replace(".", ":")
        if not part[2]:
            return value
        if not 1 <= int(value.partition(":")[0]) <= 12:
            raise ValueError("meridiem")
        return f"{value} {part[2].lower()}"

    return clock(left), clock(right)


# Evidence for refusing an unsafe fallback, not an input grammar. A signal
# may be incomplete, unparseable or in a different direct clause. Never
# concatenate clauses into a request to read the calendar.
_LENGTH_HINTS = tuple(re.compile(rf"(?<!\w){pattern}(?!\w)", re.I) for pattern in LENGTHS)
_CAPACITY = re.compile(
    r"\b(?:(?:tempo|spazio|slot|blocco|buco|intervallo|minut[oi]|or[ae]) (?:liber[oaie]|disponibil[ei]|consecutiv[oiae])"
    r"|(?:free|available|consecutive) (?:time|slots?|windows?|blocks?|hours?|minutes?)"
    r"|(?:hours?|minutes?) (?:free|available|straight|in a row)"
    r"|(?:spazio|buco|slot|intervallo|blocco) (?:di|da) (?:\d+|un[oa]?|mezz)"
    r"|(?:slot|window|block) of (?:\d+|an?|one)"
    r"|liber[oa] per|free for|am i (?:free|available)|i(?:['\u2019]m| am) (?:free|available)"
    r"|disponibilità|availability)\b",
    re.I,
)
_OPEN_EDGE = re.compile(
    r"\b(?:(?:dalle|alle|prima delle|(?:tra|fra|dopo|entro) le|from|between|after|before|until) (?:ore )?\d"
    r"|\d{1,2}[:.]\d{2} *[-\u2013\u2014])",
    re.I,
)


# A single time in an assertion needs a further availability signal. In
# particular, an auxiliary verb and a clock do not imply a calendar request.
_SLOT_HINT = re.compile(
    r"\b(?:temp[oi]|spazi[oi]|slot|buchi|buco|intervall[oi]|blocchi|blocco|"
    r"liber[oaie]|disponibil[ei]|occupat[oaie]|impegn[oi]|disponibilità)\b",
    re.I,
)


def availability_hint(text: str, *, assertion: bool = False) -> bool:
    return bool(
        _CAPACITY.search(text)
        or (_OPEN_EDGE.search(text) and (not assertion or _SLOT_HINT.search(text)))
        or any(pattern.search(text) for pattern in _LENGTH_HINTS)
    )


REQUEST_PREFIX = (
    r"(?:(?:(?:(?:mi )?(?:puoi|potresti)|riesci a|riusciresti a)(?: per favore)?"
    r"|(?:can|could|would) you(?: please)?|please|per favore) )?"
)
SPOKEN_REQUEST = (
    rf"(?<!\w)(?P<ask>{REQUEST_PREFIX}(?:trova(?:mi)?|cerca(?:mi)?|(?:find|look for)(?: me)?)"
    r"|mi (?:trovi|cerchi)"
    r"|(?:(?:mi )?(?:puoi|potresti)|riesci a|riusciresti a)(?: per favore)? (?:trovare|cercare|trovarmi|cercarmi)"
    r"|(?:can|could|would) you (?:please )?(?:check|see) (?:if|whether)"
    r"|(?:puoi|potresti|riesci a) (?:verificare|controllare) se)"
)
# Broad signals belong only to the non-disclosure decision. A complete
# inventory of day, window, request and duration is still required for P2.
_INDIRECT = re.compile(
    r"\b(?:avrei|avremmo|quando (?:posso|potrei|potremmo)|c['\u2019]è (?:modo|tempo|spazio)|"
    r"any chance|would i have|could i|could we|is it possible)\b",
    re.I,
)
_FIT = re.compile(
    r"\b(?:ritaglia(?:re|rmi|mi)|mi (?:cercheresti|troveresti)|fit me in|can i fit)\b",
    re.I,
)
_TIME_AMOUNT = re.compile(rf"(?<!\w)(?:{_AMOUNT})(?!\w)", re.I)


def indirect_request(direct: list[str]) -> bool:
    # A generic modal and an amount (e.g. cooking time) are not a request
    # for availability. Only explicit scheduling verbs can bind a bare amount.
    fit = any(_FIT.search(text) for text in direct)
    if not fit and not any(_INDIRECT.search(text) for text in direct):
        return False
    if any(availability_hint(text, assertion=True) for text in direct):
        return True
    return any(_TIME_AMOUNT.search(text) for text in direct) and (
        fit or any(has_window(text) for text in direct)
    )


# These forms can also be assertions. Only punctuation on this very segment
# can make them questions. Do not treat a later question as authority.
_INVERTED = r"am i|do i have|is there|are there"
INVERTED_HINT = re.compile(rf"(?<!\w)(?:{_INVERTED})(?=$|[, ])", re.I)
INTERROGATIVE = re.compile(
    rf"(?<!\w)(?P<ask>ho|sono|ci sono|c['\u2019]è|{_INVERTED})(?=$|[, ])",
    re.I,
)

_ANSWER = re.compile(rf"(?:{_AMOUNT}|[0-9]{{1,4}})", re.I)


_FIRST = re.compile(
    r"(?:(?:la )?prima(?: volta| occorrenza)?|(?:the )?first(?: one| occurrence)?)", re.I
)
_SECOND = re.compile(
    r"(?:(?:la )?seconda(?: volta| occorrenza)?|(?:the )?second(?: one| occurrence)?)", re.I
)
_NEW_CLOCK = re.compile(rf"(?:(?:alle|ore|at) )?({_TIME})", re.I)


_ANSWER_PREFIX = re.compile(rf"(?:{_AMOUNT}|[0-9]{{1,4}})(?!\w)", re.I)


_REPLY_HINTS = (
    _ANSWER_PREFIX,
    re.compile(rf"(?:{_FIRST.pattern}|{_SECOND.pattern}|{_NEW_CLOCK.pattern})(?!\w)", re.I),
    *_LENGTH_HINTS,
)


def reply_hint(text: str) -> bool:
    """Reserve possible answers for the parent check. A prefix never grants a read."""
    value = text.strip()
    return any(p.match(value) for p in _REPLY_HINTS)


def reply_minutes(text: str) -> int | None:
    """Only for an immediate answer to a question explicitly asking for minutes."""
    value = text.strip().removesuffix(".")
    try:
        if _ANSWER.fullmatch(value):
            return minutes(value, "")
        for pattern in _LENGTH_HINTS:
            if matched := pattern.fullmatch(value):
                return minutes(matched["duration"], matched["continuous"])
        return None
    except ValueError:
        return None


def clock_choice(text: str) -> int | None:
    value = text.strip().removesuffix(".")
    if _FIRST.fullmatch(value):
        return 0
    if _SECOND.fullmatch(value):
        return 1
    return None


def replacement_clock(text: str) -> str | None:
    match = _NEW_CLOCK.fullmatch(text.strip().removesuffix("."))
    if not match:
        return None
    try:
        return window_clocks(match[1], match[1])[0]
    except ValueError:
        return None
