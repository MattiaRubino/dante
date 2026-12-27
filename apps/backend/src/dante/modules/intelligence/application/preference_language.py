"""Shared lexical forms only. Dates, permission and adoption belong to Memory."""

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
AMOUNT = r"(?:\d{1,4} (?:minuti|min|minutes)|1 (?:minuto|minute)|un minuto|one minute|mezz['\u2019]ora|half an hour|un['\u2019]ora|an hour)"
VALIDITY = r"(?:questa settimana|this week|" + DATE + ")"
EXCEPTION = r"(?P<validity>questa settimana(?: però)?|this week(?: however)?),? (?P<attitude>preferisco|i prefer) "


def preference_orders(amount: str, period: str) -> tuple[str, str]:
    """One or two distinct dimensions, in spoken order. Consume the entire clause."""
    return (
        rf"{amount}(?: (?:e |and )?{period})?",
        rf"{period}(?: (?:per |for |e |and )?{amount})?",
    )
