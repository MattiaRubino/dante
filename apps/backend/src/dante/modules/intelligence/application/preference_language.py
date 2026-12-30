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


# Probe each word boundary independently. A duration-shaped title can
# otherwise consume the start of the actual value in a failed match.
_IN_TITLE = re.compile(rf"(?=\b({AMOUNT})\b)", re.I)


def unresolved_length(text: str) -> bool:
    # The lexical shape alone also matches titles such as "Happy Hours".
    return bool(_UNRESOLVED.search(text)) or any(
        duration(match[1]) is not None for match in _IN_TITLE.finditer(text)
    )


CONTRAST = r"(?:ma|però|invece|but|however|instead)"
WEEK = r"(?:questa settimana|this week)"
WEEK_MARKER = re.compile(rf"\b{WEEK}\b", re.I)
VALIDITY = rf"(?:{WEEK}|{DATE})"
# Keep the entire first-person predicate together. Otherwise the lazy title
# can capture a subject or an adverb before the shortest matching verb.
_USUAL_IT = r"(?:di solito|in genere|normalmente|generalmente|solitamente)"
_USUAL_EN = r"(?:usually|generally|normally|typically)"
PREFER_IT = rf"(?:(?:io )?(?:{_USUAL_IT} )?|{_USUAL_IT} io )preferisco"
PREFER_EN = rf"(?:i (?:(?:always|{_USUAL_EN}) )?|{_USUAL_EN} i )prefer"
ATTITUDE = rf"{PREFER_IT}|{PREFER_EN}|la mia preferenza è|my preference is"

PREDICATE = re.compile(rf"\b(?:{ATTITUDE}|i would prefer|i['\u2019]d prefer)\b", re.I)

# A negative routing signal is deliberately broader than a declaration.
# It never supplies an attitude, resolves a subject or authorizes storage.
PREFERENCE_HINT = re.compile(
    r"\b(?:prefer(?:s|red|ring|ences?)?|preferi(?:sco|sc[ei]|scono|rei|remmo|rebbe|re|vo)|preferenz[ae])\b",
    re.I,
)
_REPORTED_OR_LIMITED = re.compile(
    r"\b(?:dice|dicono|detto|sostiene|scrive|riferisce|secondo|esempio|ipotizziamo|"
    r"said|says?|told|writes?|claims?|according to|example|suppose|"
    r"ogni tanto|a volte|talvolta|raramente|mai|sometimes|occasionally|rarely|never|vorrei|would rather)\b",
    re.I,
)


# Negative routing only. In particular, "remember" after a first-person
# subject can be a recollection, and "remind me" can request an alert.
_MEMORY_COMMAND = re.compile(
    r"(?:^|[,;:!?]\s*|\b(?:e|poi|ma|and|then|but|please|per favore|per piacere) )"
    r"(?:please |per favore |per piacere )?"
    r"(?:ricorda(?:ti)?|memorizza|dimentica|tieni(?:lo|la)? a mente|"
    r"remember|forget|keep in mind|"
    r"(?:aggiorna|correggi|salva) (?:la mia preferenza|le mie preferenze)|"
    r"(?:save|update|correct) my preferences?)\b|"
    r"\b(?:non (?:salvare|memorizzare|ricordare|conservare|tenere a mente)|"
    r"(?:never|do not|don['\u2019]t) (?:remember|store|save|keep|record))\b",
    re.I,
)
_STORE_VERB = re.compile(r"\b(?:(?:tieni|tener|salva|conserva)\w*|save|keep|store)\b", re.I)
_MEMORY_DESTINATION = re.compile(r"\bin (?:memoria|(?:your )?memory)\b", re.I)


def memory_directive(text: str) -> bool:
    """An unresolved instruction may prevent disclosure, never authorize storage."""
    if _MEMORY_COMMAND.search(text):
        return True
    verb = _STORE_VERB.search(text)
    return bool(verb and _MEMORY_DESTINATION.search(text, verb.end()))


# "This series" is a typed reference resolved against a native creation.
# A bare pronoun or a relative position is never a lookup key by itself.
_POINTING = re.compile(
    r"(?:(?:l['\u2019]|la |il )?(?:stess[ao]|precedente)|"
    r"(?:la )?(?:stessa|precedente) attivit[àa]|(?:l['\u2019])?attivit[àa] (?:precedente|di prima)|"
    r"quell[ao]|quest[ao]|quell[ao] di prima|(?:questa |quell['\u2019])attivit[àa]|"
    r"this|that|it|(?:this|that|the same|the previous) (?:one|activity)|"
    r"(?:the )?(?:same|previous)|(?:the )?activity (?:above|before))",
    re.I,
)


_SERIES_NOUN = r"(?:serie|routine|evento ricorrente)"
_SERIES_POINTER = re.compile(
    r"(?:(?:la )?(?:stessa|precedente) (?:serie|routine)|"
    r"(?:(?:lo )?stesso|(?:il )?precedente) evento ricorrente|"
    rf"(?:la |il |l['\u2019])?{_SERIES_NOUN} (?:precedente|di prima)|"
    r"quella (?:serie|routine)|quell['\u2019]evento ricorrente|"
    r"(?:(?:the )?(?:same|previous)|that) (?:series|routine|recurring event)|"
    r"(?:the )?(?:series|routine|recurring event) (?:above|before))",
    re.I,
)


REFERENCE_HINT = re.compile(
    rf"(?<!\w)(?:{_POINTING.pattern}|{_SERIES_POINTER.pattern})(?!\w)", re.I
)


def indirect_subject(title: str) -> bool:
    normalized = " ".join(title.split())
    return bool(_POINTING.fullmatch(normalized) or _SERIES_POINTER.fullmatch(normalized))


def compatible_reference(title: str, series: str | None) -> bool:
    """Check the expressed type independently of the resolved object's name."""
    normalized = " ".join(title.casefold().split())
    if _SERIES_POINTER.fullmatch(normalized):
        if "routine" in normalized:
            return series == "routine"
        if "event" in normalized:
            return series == "event"
        return series in ("routine", "event")
    if not _POINTING.fullmatch(normalized):
        return False
    return series is None or not re.search(r"\b(?:activity|attivit[àa])\b", normalized)


def unresolved_subject(title: str) -> bool:
    """A second predicate or a qualifier in the target has no personal authority."""
    return bool(
        PREFERENCE_HINT.search(title)
        or indirect_subject(title)
        or memory_directive(title)
        or _REPORTED_OR_LIMITED.search(title)
        or _IN_TITLE_PERIOD.search(title)
        or unresolved_length(title)
    )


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
_IN_TITLE_PERIOD = re.compile(rf"\b(?:{PERIOD})\b", re.I)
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
_PREFIX = (
    r"(?:(?:ricorda(?:ti)?(?: che)?|correggi|aggiorna|remember(?: that)?|update)[: ,]+)?"
    rf"(?:(?P<week>{VALIDITY})[, ]+)?"
)
_TARGET_LEAD = r"(?:per (?!quanto riguarda )|for )"
_HEADER = (
    rf"{_PREFIX}{_TARGET_LEAD}"
    rf"(?P<title>{NAME})[, ]+"
    rf"(?P<attitude>{_NATIVE_ATTITUDE}) (?:sempre )?"
)
NATIVE_AMOUNT = rf"{BLOCK}(?P<amount>{AMOUNT})"
NATIVE_TIME = "(?P<period>" + PERIOD + ")"
_END = rf"(?:,? (?P<last>{VALIDITY}))?"
# Consume a complete statement. Both orders produce the same named evidence.
_ORDERS = preference_orders(NATIVE_AMOUNT, NATIVE_TIME)
# The verb identifies a preference construction, never the object's type.
# Both orders use the same evidence, validity and independent owner checks.
_ACTION_ATTITUDE = rf"{PREFER_IT} (?:studiare|fare)|{PREFER_EN} (?:studying|doing|to study|to do)"
_ACTION = rf"{_PREFIX}(?P<attitude>{_ACTION_ATTITUDE}) (?P<title>{NAME})[, ]+"
# A potential boundary only. Weekly exceptions without their own subject
# remain attached to their base, even after sentence punctuation.
DECLARATION_START = re.compile(rf"{_PREFIX}(?:{_TARGET_LEAD}|(?:{_ACTION_ATTITUDE}) )", re.I)
DECLARATIONS = tuple(
    re.compile(header + order + _END)
    for header, orders in (
        (_HEADER, _ORDERS),
        (_ACTION, (rf"(?:per|for) {_ORDERS[0]}", _ORDERS[1])),
    )
    for order in orders
)


_REFERENCE_ORDERS = tuple(
    re.compile(rf"{_PREFIX}(?P<attitude>{ATTITUDE}) {order} (?:per|for) (?P<title>{NAME}){_END}")
    for order in _ORDERS
)


def reference_match(text: str) -> re.Match[str] | None:
    """A reference is never a name. Only a separate owner lookup can bind it."""
    for rule in (*DECLARATIONS, *_REFERENCE_ORDERS):
        match = rule.fullmatch(text)
        if match and indirect_subject(match["title"]):
            return match
    return None


def native_match(text: str) -> re.Match[str] | None:
    """Match the entire normalized base. The owner still verifies its meaning."""
    # A trailing value can also fit an earlier header after backtracking.
    # Check every candidate split before accepting its target.
    for rule in DECLARATIONS:
        match = rule.fullmatch(text)
        if match and not scope_in_name(match["title"]) and not unresolved_subject(match["title"]):
            return match
    return None
