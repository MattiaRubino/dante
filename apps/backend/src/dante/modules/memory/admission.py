"""Personal activity proposals. Only the source and a separate direct reply can bind a change."""

import re
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from dante.modules.intelligence.application.timeline_intent import Request, parse
from dante.modules.intelligence.application.turn_graph import Intake, Mode

from .claims import Profile, preference_profile
from .rules import FieldChange, MemoryChange, Period, expiry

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
_DECLARATION = re.compile(
    r"(?:(?:ricorda(?:ti)?(?: che)?|correggi|aggiorna|remember(?: that)?|update)[: ,]+)?"
    r"(?:(questa settimana|this week)[, ]+)?(?:per |for )"
    + _TITLE
    + r"[, ]+(?:preferisco|i prefer|i always prefer|vorrei) (?:sempre )?(?:blocchi da |blocks of )?"
    r"(?:(\d{1,4}) (?:minuti|min|minutes)|(" + r"mezz'ora|half an hour|un'ora|an hour" + r"))?"
    r" ?(" + "|".join(_PERIOD) + r")?(?: (questa settimana|this week))?"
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

    @property
    def bounded(self) -> bool:
        return self.weekly or self.exception is not None

    def fields(self) -> tuple[FieldChange, ...]:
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
    m = _DECLARATION.fullmatch(first)
    if not m:
        return None
    week, title, duration, hour, period, last = m.groups()
    minutes = (
        int(duration)
        if duration
        else (30 if hour.startswith(("mezz", "half")) else 60)
        if hour
        else None
    )
    if (minutes is None and not period) or (minutes is not None and not 1 <= minutes <= 1440):
        return None
    if exception and (week or last):
        return None
    choice = Choice(title.strip(), minutes, _PERIOD.get(period), bool(week or last), exception)
    return choice, m, phrase


def declaration(text: str) -> Choice | None:
    result = _parse(text)
    return result[0] if result else None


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
        if not choice or re.search(
            r"\b(?:se|if|non|not|solo|only|unless|tranne|except)\b", choice.title, re.I
        ):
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
class ActivityClaim:
    """Only the currently enabled self-authored activity family can survive the turn."""

    title: str
    fields: tuple[FieldChange, ...]
    week_end: datetime | None
    erase: bool

    @classmethod
    def from_source(cls, source: Intake) -> ActivityClaim | None:
        parsed = _parse(source.text)
        choice = parsed[0] if parsed else None
        if parsed:
            if not preference_profile(source, parsed[1], parsed[2]):
                return None
        elif not direct(source):
            return None
        if choice:
            until = expiry(source.accepted, source.zone) if choice.bounded else None
            return cls(choice.title, choice.fields(), until, False)
        target = TARGET.fullmatch(normalized(source.text))
        if target and target[1] in {"dimentica", "forget"}:
            return cls(target[2], (), None, True)
        return None

    def permits(self, command: MemoryChange) -> bool:
        return (
            command.action == ("FORGET" if self.erase else "EDIT")
            and command.confirm_erasure == self.erase
            and command.effective_from is None
            and command.week_end == self.week_end
            and len(command.changes) == len(self.fields)
            and all(value in command.changes for value in self.fields)
        )
