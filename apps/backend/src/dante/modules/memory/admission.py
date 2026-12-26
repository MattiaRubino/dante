"""Personal activity proposals. Only the source and a separate direct reply can bind a change."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo

from dante.modules.intelligence.application.change_intent import Change, changes
from dante.modules.intelligence.application.interpretation_routes import Verified
from dante.modules.intelligence.application.timeline_intent import Request, parse, qualified
from dante.modules.intelligence.application.turn_graph import Intake, Mode
from dante.platform.time import local_day_utc_bounds

from .claims import Profile, preference_profile
from .rules import Dimension, FieldChange, MemoryChange, Period, SeriesKind, expiry

_PERIOD: dict[str, Period] = {
    "al mattino": "morning",
    "la mattina": "morning",
    "di mattina": "morning",
    "nel pomeriggio": "afternoon",
    "al pomeriggio": "afternoon",
    "la sera": "evening",
    "di sera": "evening",
    "in the morning": "morning",
    "in the afternoon": "afternoon",
    "in the evening": "evening",
    "mornings": "morning",
    "evenings": "evening",
}
_TITLE = r"([^\n,;!?]{1,160}?)"
_DAYS = (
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
_DATE = (
    r"(?:da |dal |from |starting )(?:domani|tomorrow|\d{4}-\d\d-\d\d|"
    + "|".join(day.replace("ì", "[iì]") for day in _DAYS)
    + ")"
)
_CANCEL = re.compile(
    r"(?:annulla (?:il )?cambio (?:di )?(durata|fascia(?: oraria)?) per |cancel (?:the )?(duration|time of day) change for )"
    + _TITLE
    + r" ("
    + _DATE
    + r")"
)


def starts_on(token: str, accepted: datetime, zone: str) -> datetime | None:
    today = accepted.astimezone(ZoneInfo(zone)).date()
    value = token.split(" ", 1)[1]
    try:
        if value in {"tomorrow", "domani"}:
            day = today + timedelta(days=1)
        elif value[0].isdigit():
            day = date.fromisoformat(value)
        else:
            index = next(
                i for i, d in enumerate(_DAYS) if d.replace("ì", "i") == value.replace("ì", "i")
            )
            day = today + timedelta(days=(index - today.weekday()) % 7 or 7)
        if day <= today:
            return None
        return local_day_utc_bounds(day, zone)[0]
    except ValueError, OverflowError, StopIteration:
        return None


_DECLARATION = re.compile(
    r"(?:(?:ricorda(?:ti)?(?: che)?|correggi|aggiorna|remember(?: that)?|update)[: ,]+)?"
    r"(?:(questa settimana|this week|"
    + _DATE
    + r")[, ]+)?(?:per |for )"
    + _TITLE
    + r"[, ]+(?:preferisco|i prefer|i always prefer|vorrei) (?:sempre )?(?:blocchi da |blocks of )?"
    r"(?:(\d{1,4}) (?:minuti|min|minutes)|(" + r"mezz'ora|half an hour|un'ora|an hour" + r"))?"
    r" ?(" + "|".join(_PERIOD) + r")?(?: (questa settimana|this week|" + _DATE + r"))?"
)
_ACTIVITY_DURATION = re.compile(
    r"("
    + _DATE
    + r")[, ]+(?:preferisco (?:studiare|fare)|i prefer (?:studying|doing)) "
    + _TITLE
    + r" (?:per|for) (\d{1,4}) (?:minuti|min|minutes)"
)
YES = {
    "sì",
    "si",
    "sì grazie",
    "sì, salva",
    "si salva",
    "salva",
    "yes",
    "yes, save it",
    "save it",
    "confermo",
    "confirm",
}
TARGET = re.compile(
    r"(dimentica|forget|cosa ricordi (?:di|per)|che cosa ricordi (?:di|per)|(?:quali sono le mie )?preferenze per|quanto tempo preferisco per|quanto tempo dedicare a|quando preferisco fare|quale preferenza vale per|how long do i prefer for|what do you remember (?:about|for)|preferences for|what do i prefer for) (?:la preferenza per |le preferenze per )?"
    + _TITLE
)


@dataclass(frozen=True, slots=True, repr=False)
class Choice:
    title: str
    minutes: int | None
    period: Period | None
    weekly: bool
    exception: Period | None = None
    date_phrase: str | None = None
    cancel: Dimension | None = None

    @property
    def bounded(self) -> bool:
        return self.weekly or self.exception is not None

    def fields(self) -> tuple[FieldChange, ...]:
        if self.cancel:
            return (FieldChange(dimension=self.cancel, weekly=False, operation="CANCEL_PENDING"),)
        updates = []
        if self.minutes is not None:
            updates.append(
                FieldChange(
                    dimension="minutes", weekly=self.weekly, operation="SET", minutes=self.minutes
                )
            )
        if self.period is not None:
            updates.append(
                FieldChange(
                    dimension="period", weekly=self.weekly, operation="SET", period=self.period
                )
            )
        if self.exception:
            updates.append(
                FieldChange(dimension="period", weekly=True, operation="SET", period=self.exception)
            )
        return tuple(updates)


def normalized(text: str) -> str:
    return " ".join(text.casefold().replace("\u2019", "'").split()).strip(" .!?")


_IGNORE = (
    r"(?:ignora (?:le )?mie preferenze per questa risposta"
    r"|per questa risposta[,]? ignora (?:le )?mie preferenze"
    r"|ignore my preferences for this (?:answer|response)"
    r"|for this (?:answer|response)[,]? ignore my preferences)"
)
_BEFORE = re.compile(rf"^{_IGNORE}(?:[.:,;!] |$)")
_AFTER = re.compile(rf"(?:^|[?.!,;] ){_IGNORE}$")


def read_scope(question: str) -> tuple[str, bool]:
    """Narrow one native read before lookup. Never strip a clause for a write."""
    text = normalized(question)
    if prefix := _BEFORE.match(text):
        return text[prefix.end() :], False
    if suffix := _AFTER.search(text):
        return text[: suffix.start()], False
    return text, True


def _parse(text: str) -> tuple[Choice, re.Match[str], str | None] | None:
    if len(text) > 350 or "\n" in text or "?" in text:
        return None
    if period_revision(text):
        return None
    first, *rest = re.split(r"[.;]\s+", normalized(text))
    if len(rest) > 1:
        return None
    exception = None
    phrase = None
    if rest:
        extra = re.fullmatch(
            r"(?:questa settimana(?: però)? preferisco|this week(?: however)? i prefer) (.+)",
            rest[0],
        )
        if not extra or not (exception := _PERIOD.get(extra[1])):
            return None
        phrase = extra[1]
    if not rest and (timed := _ACTIVITY_DURATION.fullmatch(first)):
        when, title, raw = timed.groups()
        if qualified(title) or not 1 <= int(raw) <= 1440:
            return None
        return Choice(title.strip(), int(raw), None, False, date_phrase=when), timed, None
    m = _DECLARATION.fullmatch(first)
    if not m:
        return None
    week, title, duration, hour, period, last = m.groups()
    if qualified(title):
        return None
    minutes = (
        int(duration)
        if duration
        else (30 if hour.startswith(("mezz", "half")) else 60)
        if hour
        else None
    )
    if (minutes is None and not period) or (minutes is not None and not 1 <= minutes <= 1440):
        return None
    if (week and last) or (exception and (week or last)):
        return None
    validity = week or last
    weekly = validity in {"questa settimana", "this week"}
    choice = Choice(
        title.strip(), minutes, _PERIOD.get(period), weekly, exception, None if weekly else validity
    )
    return choice, m, phrase


def declaration(text: str) -> Choice | None:
    result = _parse(text)
    if result:
        return result[0]
    if len(text) > 350 or "?" in text or "\n" in text:
        return None
    match = _CANCEL.fullmatch(normalized(text))
    if not match:
        return None
    it, en, name, when = match.groups()
    if qualified(name):
        return None
    return Choice(
        name.strip(),
        None,
        None,
        False,
        date_phrase=when,
        cancel="minutes" if (it or en) in {"duration", "durata"} else "period",
    )


@dataclass(frozen=True, slots=True, repr=False)
class SeriesPair:
    agenda: str
    change: Change
    memory: str
    ambiguous: bool
    series: SeriesKind | None = None

    def binding(self, revision: UUID | None, zone: str) -> str:
        # The source does not exist until Temporal accepts the proposal.
        identity = (self.change.model_dump_json(), self.series, self.memory, revision, zone)
        return sha256(repr(identity).encode()).hexdigest()


def scope_answer(text: str) -> str | None:
    if any(c in text for c in "?\r\n"):
        return None
    token = normalized(text)
    if token in {"attività", "l'attività", "attivita", "l'attivita", "the activity", "activity"}:
        return "activity"
    if token in {"la serie", "serie", "questa serie", "the series", "series", "this series"}:
        return "series"
    return None


def series_pair(text: str, accepted: datetime, zone: str) -> SeriesPair | None:
    """One direct creation and one independent declaration, in either order."""
    if re.search(r"""[\r\n?!«»“”"\u2018\x60]|(?:^|\s)'""", text):
        return None
    clauses = re.split(
        r"[.;]\s+|,?\s+(?:e|and)\s+(?=(?:ricorda(?:ti)?|remember|crea|create|per|for)\b)",
        text.strip().removesuffix("."),
        flags=re.I,
    )
    if not 2 <= len(clauses) <= 3:
        return None
    # Keep a time-bounded exception with its own declaration.
    for index in (0, -1):
        agenda = clauses[index]
        if not re.match(r"^(?:crea|create)\s+", agenda, re.I):
            continue
        parsed = changes(agenda, accepted.astimezone(ZoneInfo(zone)).date())
        if not parsed or parsed[0] or len(parsed[1]) != 1:
            continue
        (change,) = parsed[1]
        if change.kind != "routine":
            continue
        memory = ". ".join(clauses[1:] if index == 0 else clauses[:-1])
        # Only an explicit activity qualifier resolves an otherwise ambiguous title.
        memory, explicit = re.subn(
            r"\b(per|for)\s+(?:l['\u2019]attivit[àa]|(?:the )?activity)\s+",
            r"\1 ",
            memory,
            count=1,
            flags=re.I,
        )
        choice = declaration(memory)
        if not choice or choice.cancel:
            continue
        name = normalized(choice.title)
        kind: SeriesKind = "event" if change.event else "routine"
        if not explicit:
            marker = re.fullmatch(
                r"(?:(?:questa|questo|la|this|the) |l')?(serie|series|routine|evento ricorrente|recurring event)(?: (.+))?",
                name,
            )
            if marker:
                noun, subject = marker.groups()
                if subject and subject != normalized(change.title):
                    continue
                if (noun == "routine" and change.event) or (
                    noun in {"evento ricorrente", "recurring event"} and not change.event
                ):
                    continue
                return SeriesPair(agenda, change, memory, False, kind)
        return SeriesPair(
            agenda,
            change,
            memory,
            not explicit and normalized(change.title) == normalized(choice.title),
        )
    return None


@dataclass(frozen=True, slots=True, repr=False)
class SeriesPreference:
    """A distinct declaration in the original turn, never inferred from a series."""

    turn: Intake
    work: UUID
    parent: UUID
    receipt: str
    session: UUID

    @staticmethod
    def binding(command: MemoryChange) -> str:
        # The request key belongs to the later accepted turn. Every other
        # element, including the owner's revision, must match the preview.
        return sha256(command.model_dump_json(exclude={"request"}).encode()).hexdigest()


@dataclass(frozen=True, slots=True, repr=False)
class Pair:
    agenda: str
    request: Request
    memory: str


def paired(text: str, accepted: datetime, zone: str) -> Pair | None:
    """Two standalone directives only. Reconstruct from the original local day on consent."""
    if len(text) > 720 or re.search(r"""[\r\n?!«»“”"\u2018\x60]|(?:^|\s)'""", text):
        return None
    parts = re.split(
        r"[.;]\s+|,?\s+(?:e|and)\s+(?=(?:ricorda(?:ti)?|remember|crea|sposta|create|move|add|schedule|aggiungi)\b)",
        text.strip().removesuffix("."),
        flags=re.I,
    )
    if len(parts) != 2:
        return None
    for agenda, memory in (parts, reversed(parts)):
        if not re.match(r"(?:ricorda(?:ti)?|remember)\b", memory, re.I):
            continue
        choice = declaration(memory)
        if not choice:
            continue
        request = parse(agenda, accepted.astimezone(ZoneInfo(zone)).date())
        if request and not request.simulate:
            return Pair(agenda, request, memory)
    return None


def anchored(turn: Intake) -> Profile | None:
    parsed = _parse(turn.text)
    return preference_profile(turn, parsed[1], parsed[2]) if parsed else None


@dataclass(frozen=True, slots=True, repr=False)
class PeriodRevision:
    title: str | None
    previous: Period
    replacement: Period | None

    def change(self) -> FieldChange:
        if self.replacement:
            return FieldChange(
                weekly=False, dimension="period", operation="SET", period=self.replacement
            )
        return FieldChange(weekly=False, dimension="period", operation="RETIRE_BASE")


_BAND = "(" + "|".join(_PERIOD) + ")"
_REVISE = re.compile(
    r"(?:(?:per|for) " + _TITLE + r"[, ]+)?"
    r"(?:(?:non preferisco più|i no longer prefer) "
    + _BAND
    + r"|"
    + _BAND
    + r" (?:non è più la mia preferenza|is no longer my preference))"
    r"(?:[, ]+(?:ora |adesso |now )?(?:preferisco|i prefer) " + _BAND + r")?"
)


def period_revision(text: str) -> PeriodRevision | None:
    if len(text) > 350 or "?" in text or "\n" in text:
        return None
    match = _REVISE.fullmatch(normalized(text))
    if not match:
        return None
    title, first, second, new = match.groups()
    if title and qualified(title):
        return None
    old = _PERIOD[first or second]
    replacement = _PERIOD.get(new)
    if old == replacement:
        return None
    return PeriodRevision(title, old, replacement)


def direct(turn: Intake) -> bool:
    return (
        len(turn.segments) == 1
        and turn.segments[0].mode is Mode.DIRECT
        and turn.segments[0].revision == turn.revision
        and "?" not in turn.text
        and "\n" not in turn.text
    )


@dataclass(frozen=True, slots=True, repr=False)
class ChatApproval:
    """Ephemeral evidence of a reply to the active proposal, never a settings command."""

    turn: Intake
    work: UUID
    parent: UUID
    subject: UUID

    def matches(self, account: UUID, person: UUID, command: MemoryChange, now: datetime) -> bool:
        return (
            self.turn.owner == account
            and self.subject == person
            and self.work == command.request
            and self.turn.zone == command.zone
            and self.turn.accepted == now
            and direct(self.turn)
            and normalized(self.turn.text) in YES
        )


@dataclass(frozen=True, slots=True, repr=False)
class DirectPreference:
    """The current self-authored turn, never an assistant proposal or a settings payload."""

    turn: Intake
    work: UUID
    proof: Verified | None = None


@dataclass(frozen=True, slots=True, repr=False)
class ActivityClaim:
    """Only the currently enabled self-authored activity family can survive the turn."""

    title: str
    fields: tuple[FieldChange, ...]
    week_end: datetime | None
    erase: bool
    scheduled_for: datetime | None = None

    @classmethod
    def from_source(cls, source: Intake) -> ActivityClaim | None:
        parsed = _parse(source.text)
        choice = parsed[0] if parsed else declaration(source.text)
        if parsed:
            if not preference_profile(source, parsed[1], parsed[2]):
                return None
        elif not direct(source):
            return None
        if choice:
            until = expiry(source.accepted, source.zone) if choice.bounded else None
            when = None
            if choice.date_phrase:
                when = starts_on(choice.date_phrase, source.accepted, source.zone)
                if when is None:
                    return None
            return cls(choice.title, choice.fields(), until, False, when)
        target = TARGET.fullmatch(normalized(source.text))
        if target and target[1] in {"dimentica", "forget"} and not qualified(target[2]):
            return cls(target[2], (), None, True)
        return None

    def permits(self, command: MemoryChange) -> bool:
        return (
            command.action == ("FORGET" if self.erase else "EDIT")
            and command.confirm_erasure
            == (self.erase or any(c.operation == "CANCEL_PENDING" for c in self.fields))
            and command.scheduled_for == self.scheduled_for
            and command.effective_from is None
            and command.week_end == self.week_end
            and len(command.changes) == len(self.fields)
            and all(value in command.changes for value in self.fields)
        )
