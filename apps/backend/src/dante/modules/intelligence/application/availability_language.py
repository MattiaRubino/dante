"""Exact lengths for a single free interval. No clock, model or agenda authority."""

import re

from .duration_language import AMOUNT as _AMOUNT
from .duration_language import CARDINAL as _CARDINAL
from .duration_language import ENGLISH, ITALIAN
from .duration_language import minutes as minutes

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


# Endpoints are a pair. Keep the introducers in the source anchors. Compact
# ranges require minutes or an explicit meridiem at both ends so a bare
# difference, date or identifier cannot be interpreted as a pair of clocks.
_HH = r"(?:[01]?[0-9]|2[0-3])"
_MM = r"[:.][0-5][0-9]"
_HALF = r" ?[ap]m"
_DIGITS = rf"{_HH}(?:{_MM})?(?:{_HALF})?"


def _words(values: dict[str, int]) -> str:
    # Longer forms first so that a compound number is one constituent.
    return "(?:" + "|".join(map(re.escape, sorted(values, key=len, reverse=True))) + ")"


# A short hour in words requires its own half-day. Never infer it from
# the other endpoint or from the time at which the message arrived.
_IT_HOURS = {k: v for k, v in ITALIAN.items() if 12 <= v < 24}
_IT_SHORT = {k: v for k, v in ITALIAN.items() if 1 < v < 12} | {"una": 1}
_IT_MINUTES = {k: v for k, v in ITALIAN.items() if v < 60}
_IT_MINUTES.update({"un quarto": 15, "mezza": 30, "mezzo": 30, "tre quarti": 45})
_EN_HOURS = {k: v for k, v in ENGLISH.items() if v <= 12}
_EN_MINUTES = {k: v for k, v in ENGLISH.items() if 10 <= v < 60}
_EN_MINUTES.update({"oh " + k: v for k, v in ENGLISH.items() if v < 10})
_IT_TAIL = rf"(?: e {_words(_IT_MINUTES)})?"
_IT_TIME = rf"(?:{_words(_IT_HOURS)}{_IT_TAIL}|{_words(_IT_SHORT)}{_IT_TAIL} [ap]m)"
_EN_TIME = rf"{_words(_EN_HOURS)}(?: {_words(_EN_MINUTES)})? [ap]m"
_TIME = rf"(?:{_DIGITS}|{_IT_TIME}|{_EN_TIME})"
_EXPLICIT = rf"{_HH}(?:{_MM}(?:{_HALF})?|{_HALF})"


def _ranges(clock: str) -> tuple[str, ...]:
    return (
        rf"(?P<window_start>(?:[tf]ra (?:le (?:ore )?)?|between ){clock}) (?P<window_end>(?:e (?:le (?:ore )?)?|and ){clock})",
        rf"(?P<window_start>(?:dalle (?:ore )?|from ){clock}) (?P<window_end>(?:(?:fino )?alle (?:ore )?|to |until ){clock})",
        rf"(?P<window_start>{_EXPLICIT})(?: *[-\u2013\u2014] *| to )(?P<window_end>{_EXPLICIT})",
    )


WINDOWS = _ranges(_TIME)
# An additional, underspecified range must not be discarded as part of a
# supplied comparison. Ambiguous hours can block disclosure, never authorize a read.
_UNRESOLVED = rf"(?:{_TIME}|{_words(_IT_SHORT)}|{_words(_EN_HOURS)})"
_POSSIBLE_WINDOWS = tuple(re.compile(rf"\b{pattern}\b", re.I) for pattern in _ranges(_UNRESOLVED))


def possible_window(text: str) -> bool:
    return any(pattern.search(text) for pattern in _POSSIBLE_WINDOWS)


_ENDPOINT = re.compile(rf"(?<!\S)({_TIME})$", re.I)
_NUMERIC = re.compile(rf"({_HH}(?:{_MM})?)(?: ?([ap]m))?")


_WINDOW_HINTS = tuple(re.compile(rf"\b{pattern}\b", re.I) for pattern in WINDOWS)


def has_window(text: str) -> bool:
    return any(pattern.search(text) for pattern in _WINDOW_HINTS)


def _endpoint(text: str) -> tuple[str, str]:
    match = _ENDPOINT.search(text)
    if not match:
        raise ValueError("clock")
    raw = match[1].lower()
    if digits := _NUMERIC.fullmatch(raw):
        clock, suffix = digits[1].replace(".", ":"), digits[2] or ""
        if suffix and not 1 <= int(clock.partition(":")[0]) <= 12:
            raise ValueError("meridiem")
        return clock, suffix
    body, suffix = (raw[:-3], raw[-2:]) if raw.endswith((" am", " pm")) else (raw, "")
    hour, _, minute = body.partition(" ")
    try:
        if hour in _EN_HOURS:
            h = _EN_HOURS[hour]
            m = _EN_MINUTES[minute] if minute else 0
        else:
            hour, _, minute = body.partition(" e ")
            h = (_IT_SHORT if suffix else _IT_HOURS)[hour]
            m = _IT_MINUTES[minute] if minute else 0
    except KeyError as exc:
        # Unicode case-insensitive matches can fall outside the lexicon.
        raise ValueError("clock") from exc
    return f"{h}:{m:02}", suffix


def window_clocks(start: str, end: str) -> tuple[str, str]:
    """Preserve both civil readings. Never infer the missing half of a 12h pair."""
    # In "tra X e Y e Z" the middle number can be minutes of X or
    # the hour of the second reading. Require a unique partition.
    if end.lower().startswith("e ") and " e " in start.lower():
        middle = start.lower().rpartition(" e ")[2]
        if middle in _IT_HOURS and end[2:].lower() in _IT_MINUTES:
            raise ValueError("ambiguous clock pair")
    left, first = _endpoint(start)
    right, last = _endpoint(end)
    if bool(first) != bool(last):
        raise ValueError("clock pair")
    if first:
        return f"{left} {first}", f"{right} {last}"
    return left, right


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
    r"\b(?:(?:dalle|alle|prima delle|(?:tra|fra|dopo|entro) le|from|between|after|before|until) "
    rf"(?:ore )?(?:\d|(?:{_IT_TIME}|{_EN_TIME})\b)"
    r"|\d{1,2}[:.]\d{2} *[-\u2013\u2014])",
    re.I,
)


# A single time in an assertion needs a further availability signal. In
# particular, an auxiliary verb and a clock do not imply a calendar request.
_SLOT_HINT = re.compile(
    r"\b(?:temp[oi]|spazi[oi]|slot|buchi|buco|intervall[oi]|blocchi|blocco|"
    r"liber[oaie]|disponibil[ei]|occupat[oaie]|impegn[oi]|disponibilità|"
    r"time|openings?|windows?|available|busy|free)\b",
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
_FIND = (
    rf"{REQUEST_PREFIX}(?:trova(?:mi)?|cerca(?:mi)?|(?:find|look for)(?: me)?)"
    r"|mi (?:trovi|cerchi)"
    r"|(?:(?:mi )?(?:puoi|potresti)|riesci a|riusciresti a)(?: per favore)? (?:trovare|cercare|trovarmi|cercarmi)"
)
SLOT_REQUEST = rf"(?<!\w)(?P<ask>{_FIND}|ritagliami|fit me in for)"
SPOKEN_REQUEST = (
    rf"(?<!\w)(?P<ask>{_FIND}"
    r"|mi (?:troveresti|cercheresti)"
    r"|(?:can|could|would) you (?:please )?(?:check|see) (?:if|whether)"
    r"|(?:puoi|potresti|riesci a) (?:verificare|controllare) se)"
)
# Broad signals belong only to the non-disclosure decision. A complete
# inventory of day, window, request and duration is still required for P2.
_INDIRECT = re.compile(
    r"\b(?:avrei|avremmo|quando (?:posso|potrei|potremmo)|c['\u2019]è (?:modo|tempo|spazio)|"
    r"mi serv(?:e|ono|irebbe|irebbero)|ho bisogno di|mi occorr(?:e|ono|erebbe|erebbero)|"
    r"i(?: would|['\u2019]d)? need|any chance|would i have|could i|could we|is it possible)\b",
    re.I,
)
_FIT = re.compile(
    r"\b(?:ritaglia(?:re|rmi|mi)|mi (?:cercheresti|troveresti)|fit me in|can i fit)\b",
    re.I,
)
_TIME_AMOUNT = re.compile(rf"(?<!\w)(?:{_AMOUNT})(?!\w)", re.I)
PLAIN_LENGTH = rf"(?P<duration>{_AMOUNT})"
WEEK = (
    r"(?P<week>(?:in |durante )?(?:questa settimana|(?:la )?prossima settimana|(?:la )?settimana prossima)"
    r"|(?:during )?(?:this|next) week)"
)
_SLOT_VERB = re.compile(rf"{SLOT_REQUEST}(?!\w)", re.I)
_WEEK_HINT = re.compile(rf"(?<!\w){WEEK}(?!\w)", re.I)
_SEARCH_LINK = rf"[, ]+(?:(?:{WEEK}|oggi|domani|today|tomorrow)[, ]+)?"
_SEARCH_AMOUNT = re.compile(rf"{_SEARCH_LINK}{_AMOUNT}(?!\w| (?:of|di)\b)", re.I)
_AMOUNT_SEARCH = re.compile(rf"(?<!\w){_AMOUNT}{_SEARCH_LINK}{SLOT_REQUEST}(?!\w)", re.I)


def _asks_for_time(text: str) -> bool:
    # The duration must be the object of the search, not an attribute
    # of another object. This guard never grants a calendar read.
    found = False
    for verb in _SLOT_VERB.finditer(text):
        found = True
        if _SEARCH_AMOUNT.match(text, verb.end()):
            return True
    return found and bool(_AMOUNT_SEARCH.search(text))


def slot_hint(text: str) -> bool:
    """Route candidates locally. Only a complete clause may authorize a read."""
    return bool(_SLOT_VERB.search(text) and (_WEEK_HINT.search(text) or has_window(text)))


def indirect_request(direct: list[str]) -> bool:
    # A generic modal and an amount (e.g. cooking time) are not a request
    # for availability. Only explicit scheduling verbs can bind a bare amount.
    if any(_asks_for_time(text) for text in direct):
        return True
    fit = any(_FIT.search(text) for text in direct)
    if not fit and not any(_INDIRECT.search(text) for text in direct):
        return False
    if any(availability_hint(text, assertion=True) for text in direct):
        return True
    if any(_SLOT_HINT.search(text) for text in direct) and any(
        _OPEN_EDGE.search(text) for text in direct
    ):
        return True
    return any(_TIME_AMOUNT.search(text) for text in direct) and (
        fit or any(has_window(text) for text in direct)
    )


# These forms can also be assertions. Only punctuation on this very segment
# can make them questions. Do not treat a later question as authority.
_INVERTED = r"am i|do i have|would i have|is there|are there|would there be"
INVERTED_HINT = re.compile(rf"(?<!\w)(?:{_INVERTED})(?=$|[, ])", re.I)
INTERROGATIVE = re.compile(
    rf"(?<!\w)(?P<ask>ho|avrei|sono|sarei|ci sono|ci sarebbero|c['\u2019]è|{_INVERTED})(?=$|[, ])",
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
