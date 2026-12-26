"""Closed bilingual planning grammar. A partial match is never executable."""

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from uuid import UUID, uuid5

from .timeline_intent import qualified

Span = tuple[int, int]
_DATE = r"(?:\d{4}-\d\d-\d\d|oggi|domani|today|tomorrow)"
_CLOCK = r"(?:[01]?\d|2[0-3])(?::[0-5]\d)?"
_RANGE = rf"({_CLOCK})\s*(?:-|alle|to)\s*({_CLOCK})"
_PREFIX = (
    r"(?:(?:simula|simulate|anteprima|preview) )?(?:organizza|pianifica|plan|schedule|organize)"
)
_HEADER = re.compile(
    rf"({_PREFIX}) (?:(?:da|dal|il|from|on) )?({_DATE})(?: (?:per|for) ([1-7]) (?:giorn[oi]|days?))? (?:dalle |from )?{_RANGE}",
    re.I,
)
_MIN = r"(?:minuti|minuto|minutes?|mins?)"
_TITLE = r"[\wÀ-ÿ][\wÀ-ÿ '\u2019.-]{0,89}"
_TASK = re.compile(
    rf"(?:(evento|event|attività|activity) )?({_TITLE}?) (?:per |for )?(\d{{1,4}}) {_MIN}(.*)", re.I
)
_SAVED = re.compile(
    rf"(?:(?:attività|activity) )?({_TITLE}?)(?: (?:con la durata preferita|with preferred duration)(.*))?",
    re.I,
)
_MOVE = re.compile(
    rf"(?:sposta|move) (?:(solo|only) )?(?:attività |activity )?({_TITLE}) "
    rf"(?:del|di|on) ({_DATE})(.*)",
    re.I,
)


@dataclass(frozen=True)
class Item:
    title: str
    minutes: int
    event: bool = False
    source: date | None = None
    optional: int | None = None
    prefer: Span | None = None
    only: Span = (0, 1440)
    after: int | None = None
    focused: bool = False
    recovery: bool = False
    due: int | None = None
    # Keep historical week/v2 fingerprints stable. Conditional plans bind
    # the target explicitly under their own version in the Home snapshot.
    if_needed: bool = field(default=False, repr=False)
    single_instance: bool = field(default=False, repr=False)


@dataclass(frozen=True)
class Request:
    first: date
    days: int
    window: Span
    items: tuple[Item, ...]
    simulate: bool
    gap: int = 0
    rest: int = 0
    limit: int = 1440
    free: int = 0
    focus: int = 10

    @property
    def protected_move(self) -> int | None:
        return next((i for i, item in enumerate(self.items) if item.if_needed), None)


def option_ref(session: UUID, stamp: str, revision: int, starts: tuple[int | None, ...]) -> UUID:
    """Same immutable option identity in planning, display and evidence review."""
    return uuid5(session, repr((stamp, revision, starts)))


def looks_like(text: str) -> bool:
    return bool(
        re.match(
            rf"^{_PREFIX} (?:da |dal |il |on |from |{_DATE}\b|la settimana\b|my week\b|la giornata\b|my day\b)",
            " ".join(text.split()),
            re.I,
        )
    )


def when(s: str, today: date) -> date:
    return (
        date.fromisoformat(s)
        if s[0].isdigit()
        else today + timedelta(days=int(s in ("domani", "tomorrow")))
    )


def minute(s: str) -> int:
    a, _, b = s.partition(":")
    return int(a) * 60 + int(b or 0)


def span(a: str, b: str) -> Span:
    if minute(a) >= minute(b):
        raise ValueError("Empty window")
    return minute(a), minute(b)


def parse(text: str, today: date) -> Request:
    clean = " ".join(text.split()).rstrip(".")
    # A colon in a clock is part of the header.
    parts = re.split(r":(?!\d)", clean, maxsplit=1)
    if len(parts) != 2 or not (header := _HEADER.fullmatch(parts[0].strip())):
        raise ValueError("Incomplete planning request")
    prefix, start, n, a, b = header.groups()
    first = when(start.lower(), today)
    days = int(n or 1)
    if first < today or first.year > 9998:
        raise ValueError("Invalid horizon")
    window = span(a, b)
    items: list[Item] = []
    settings: dict[str, int] = {}
    for raw in re.split("[,;]", parts[1]):
        clause = raw.strip()
        for name, pattern in (
            ("gap", rf"(?:pausa|break|gap) (\d{{1,4}}) {_MIN}"),
            ("rest", rf"(?:riposo|rest) (\d{{1,4}}) {_MIN}"),
            ("limit", rf"(?:massimo|max) (\d{{1,4}}) {_MIN} (?:al giorno|per day)"),
            ("focus", r"(?:concentrazione|focus) (\d{1,2}) (?:al giorno|per day)"),
            ("free", r"([1-7]) (?:fasce libere|fascia libera|free windows?)"),
        ):
            if match := re.fullmatch(pattern, clause, re.I):
                if name in settings:
                    raise ValueError("Repeated limit")
                settings[name] = int(match[1])
                break
        else:
            items.extend(parse_item(clause, first, days, today, items))
    if not 1 <= len(items) <= 10 or sum(j.source is not None for j in items) > 1:
        raise ValueError("Unsupported scope")
    return Request(
        first,
        days,
        window,
        tuple(items),
        prefix.lower().startswith(("simula", "anteprima", "preview")),
        **settings,
    )


def parse_item(
    clause: str, first: date, days: int, today: date, previous: list[Item]
) -> list[Item]:
    source = None
    single = False
    if move := _MOVE.fullmatch(clause):
        scope, title, start, tail = move.groups()
        single = scope is not None
        source = when(start.lower(), today)
        if not 0 <= (source - first).days < days:
            raise ValueError("Outside scope")
        minutes = 0
        event = False
    elif task := _TASK.fullmatch(clause):
        noun, title, length, tail = task.groups()
        minutes = int(length)
        event = (noun or "").lower() in ("evento", "event")
        if not 1 <= minutes < 1440:
            raise ValueError("Invalid duration")
    elif saved := _SAVED.fullmatch(clause):
        title, modifiers = saved.groups()
        if (modifiers is None and " " in title) or re.search(
            r"\b(?:event|evento|per|for|minutes?|minuti|ore|hours?|pausa|break|rest|riposo|gap|x\s*\d+|cancella|cancel|annulla|remove|delete|ignora|ignore)\b",
            title,
            re.I,
        ):
            raise ValueError("Ambiguous title")
        # No implicit recurrence or fallback to another task's duration.
        minutes = 0
        event = False
        tail = modifiers or ""
    else:
        raise ValueError("Unknown planning clause")
    title = title.strip()
    if (
        not title
        or qualified(title)
        or re.search(
            r"\b(?:se|if|non|not|escludi|tranne|senza|sposta|elimina|move|delete|only|solo|prima|dopo|after|before|alle|at|ogni|every|except|unless|domani|oggi|today|tomorrow)\b",
            title,
            re.I,
        )
    ):
        raise ValueError("Ambiguous title")
    flags: dict[str, str] = {}
    while tail:
        for key, pattern in (
            (
                "conditional",
                r"(?:solo se (?:strettamente )?(?:necessario|indispensabile)"
                r"|only if (?:strictly )?(?:necessary|needed))",
            ),
            ("count", r"x ?([1-9]|10)"),
            ("priority", r"(?:facoltativ[ao]|optional)(?: (?:priorità|priority) (10|[1-9]))?"),
            ("prefer", rf"(?:preferibilmente|prefer) {_RANGE}"),
            ("only", rf"(?:solo|only) {_RANGE}"),
            ("after", r"(?:dopo|after) (10|[1-9])"),
            ("focus", r"(?:concentrazione|focus)"),
            ("recovery", r"(?:non consecutiv[ioe]|nonconsecutive)"),
            ("due", rf"(?:entro|by) ({_DATE})"),
        ):
            if m := re.match(" " + pattern + r"(?= |$)", tail, re.I):
                if key in flags:
                    raise ValueError("Repeated condition")
                flags[key] = " ".join(x.lower() for x in m.groups() if x)
                tail = tail[m.end() :]
                break
        else:
            raise ValueError("Unrecognized condition")
    count = int(flags.get("count", "1"))
    optional = int(flags["priority"] or "1") if "priority" in flags else None
    if "conditional" in flags and not source:
        raise ValueError("A conditional move needs an existing target")
    if single and ("conditional" not in flags or "due" in flags):
        raise ValueError("A single instance needs an explicit same-day conditional move")
    if source and (count != 1 or optional is not None):
        raise ValueError("Cannot repeat or omit a move")
    after = int(flags["after"]) - 1 if "after" in flags else None
    if after is not None and after >= len(previous):
        raise ValueError("Unknown predecessor")
    due = (when(flags["due"], today) - first).days if "due" in flags else None
    if due is not None and not 0 <= due < days:
        raise ValueError("Deadline outside horizon")
    return [
        Item(
            title,
            minutes,
            event,
            source,
            optional,
            span(*flags["prefer"].split()) if "prefer" in flags else None,
            span(*flags["only"].split()) if "only" in flags else (0, 1440),
            after,
            "focus" in flags,
            "recovery" in flags,
            due,
            if_needed="conditional" in flags,
            single_instance=single,
        )
    ] * count
