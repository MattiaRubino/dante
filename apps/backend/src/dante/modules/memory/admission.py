"""Personal activity proposals. Only the source and a separate direct reply can bind a change."""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo

from dante.modules.intelligence.application import coordinated_turn, preference_parts
from dante.modules.intelligence.application import preference_language as forms
from dante.modules.intelligence.application.change_intent import Change, changes
from dante.modules.intelligence.application.interpretation_routes import Verified
from dante.modules.intelligence.application.timeline_intent import Request, parse, qualified
from dante.modules.intelligence.application.turn_graph import (
    ClauseGraph,
    Intake,
    accepted_at,
    prepare,
)
from dante.platform.time import local_day_utc_bounds

from .claims import (
    MAX_CLAIMS,
    Profile,
    direct_source,
    locate,
    ordered_evidence,
    preference_profile,
    primary_evidence,
    weekly_evidence,
)
from .rules import Dimension, FieldChange, MemoryChange, Period, SeriesKind, expiry

_DECLARATION_LIMIT = 350
_PERIOD: dict[str, Period] = {
    "al mattino": "morning",
    "la mattina": "morning",
    "di mattina": "morning",
    "nel pomeriggio": "afternoon",
    "il pomeriggio": "afternoon",
    "al pomeriggio": "afternoon",
    "la sera": "evening",
    "di sera": "evening",
    "in the morning": "morning",
    "in the afternoon": "afternoon",
    "in the evening": "evening",
    "mornings": "morning",
    "afternoons": "afternoon",
    "evenings": "evening",
}
_NAME = forms.NAME
_TITLE = f"({_NAME})"
_CANCEL = re.compile(
    r"(?:annulla (?:il )?cambio (?:di )?(durata|fascia(?: oraria)?) per |cancel (?:the )?(duration|time of day) change for )"
    + _TITLE
    + r" ("
    + forms.DATE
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
                i
                for i, d in enumerate(forms.DAYS)
                if d.replace("ì", "i") == value.replace("ì", "i")
            )
            day = today + timedelta(days=(index - today.weekday()) % 7 or 7)
        if day <= today:
            return None
        return local_day_utc_bounds(day, zone)[0]
    except ValueError, OverflowError, StopIteration:
        return None


_EXCEPTIONS = forms.weekly_exceptions(forms.NATIVE_AMOUNT, forms.NATIVE_TIME)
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
    r"(dimentica|forget|cosa ricordi (?:di|per)|che cosa ricordi (?:di|per)|(?:quali sono le mie )?preferenze per|quanto tempo preferisco per|quanto tempo dedicare a|quando preferisco fare|when do i prefer (?:to do|doing)|quale preferenza vale per|how long do i prefer for|what do you remember (?:about|for)|preferences for|what do i prefer for) (?:la preferenza per |le preferenze per )?"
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
    exception_minutes: int | None = None

    @property
    def bounded(self) -> bool:
        return self.weekly or self.exception is not None or self.exception_minutes is not None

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
        if self.exception_minutes is not None:
            updates.append(
                FieldChange(
                    dimension="minutes",
                    weekly=True,
                    operation="SET",
                    minutes=self.exception_minutes,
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


def _minutes(match: re.Match[str]) -> int | None:
    amount = match["amount"]
    if not amount:
        return None
    # Zero is rejected by every caller. It must not be treated as an omitted field.
    return forms.duration(amount) or 0


def _parse(
    text: str, *, reference: bool = False
) -> tuple[Choice, re.Match[str], re.Match[str] | None] | None:
    if len(text) > _DECLARATION_LIMIT or "\n" in text or "?" in text:
        return None
    if period_revision(text):
        return None
    first, *rest = re.split(r"[.;]\s+", normalized(text))
    if len(rest) > 1:
        return None
    extra = None
    override = None
    if rest:
        extra = next((m for rule in _EXCEPTIONS if (m := rule.fullmatch(rest[0]))), None)
        if not extra:
            return None
        override = _minutes(extra)
        if override is not None and not 1 <= override <= 1440:
            return None
    m = forms.reference_match(first) if reference else forms.native_match(first)
    if not m:
        return None
    week, title, period, last = m.group("week", "title", "period", "last")
    minutes = _minutes(m)
    if qualified(title) or (minutes is not None and not 1 <= minutes <= 1440):
        return None
    if (week and last) or (extra and (week or last)):
        return None
    validity = week or last
    weekly = validity in {"questa settimana", "this week"}
    choice = Choice(
        title.strip(),
        minutes,
        _PERIOD.get(period),
        weekly,
        exception=_PERIOD.get(extra["period"]) if extra else None,
        exception_minutes=override,
        date_phrase=None if weekly else validity,
    )
    return choice, m, extra


def referenced_choice(text: str, *, source: Intake | None = None) -> Choice | None:
    """Linguistic candidate only. Require every original role before binding."""
    if not forms.PREFERENCE_HINT.search(text):
        return None
    if len(text) > _DECLARATION_LIMIT or not forms.REFERENCE_HINT.search(" ".join(text.split())):
        return None
    parsed = _parse(text, reference=True)
    if not parsed:
        if _QUOTED.search(text):
            return None
        raw = text.strip().removesuffix(".").rstrip()
        part = _personal_clause(raw, len(text) - len(text.lstrip()), has_parent=True)
        if not part or not forms.indirect_subject(part[1].title):
            return None
        if source and (source.text != text or not ordered_evidence(source, part[2])):
            return None
        return part[1]
    choice, base, extra = parsed
    if source and (source.text != text or not preference_profile(source, base, extra)):
        return None
    return choice


def unresolved_control(title: str) -> bool:
    """A read or destructive command requires its own unambiguous subject."""
    return forms.indirect_subject(title) or qualified(title)


def declaration(text: str) -> Choice | None:
    result = _parse(text)
    if result:
        return result[0]
    if len(text) > _DECLARATION_LIMIT or "?" in text or "\n" in text:
        return None
    match = _CANCEL.fullmatch(normalized(text))
    if not match:
        return None
    it, en, name, when = match.groups()
    if unresolved_control(name):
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
    parts: MixedParts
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


@dataclass(frozen=True, slots=True)
class SeriesName:
    title: str
    kind: SeriesKind | None = None
    start: date | None = None
    invalid: bool = False
    pointing: bool = False


_SERIES_HINT = re.compile(rf"\b(?:{forms.SERIES_KIND})\b")


def mentions_series(value: str) -> bool:
    """A hint for non-disclosure only. Never resolves a personal subject."""
    return bool(_SERIES_HINT.search(normalized(value)))


def series_name(value: str) -> SeriesName | None:
    """A reserved series marker cannot fall back to an Activity, even with no title."""
    matched = forms.SERIES.fullmatch(normalized(value))
    if not matched:
        return None
    noun, title = matched.groups()
    kind: SeriesKind | None = (
        "routine"
        if noun == "routine"
        else "event"
        if noun in {"evento ricorrente", "recurring event"}
        else None
    )
    start = None
    if title and (dated := forms.SERIES_START.fullmatch(title)):
        title = dated[1]
        try:
            start = date.fromisoformat(dated[2])
        except ValueError:
            return SeriesName("", kind, invalid=True)
    return SeriesName(
        title or "",
        kind,
        start,
        pointing=not title and normalized(value).startswith(("questa ", "questo ", "this ")),
    )


def activity_name(title: str) -> str | None:
    match = re.fullmatch(r"(?:l'attivit[àa]|(?:the )?activity) (.+)", normalized(title))
    return match[1] if match else None


def detail_minutes(value: str) -> int | None:
    value = value.strip().removesuffix(".").rstrip()
    if re.fullmatch(r"[0-9]{1,4}", value):
        return int(value) if 1 <= int(value) <= 1440 else None
    return forms.duration(value)


_ONLY_DATE = re.compile(r"(?:(?:il|dal|del|on|from) )?([0-9]{4}-[0-9]{2}-[0-9]{2})")


def narrow_series(subject: SeriesName, answers: tuple[str, ...]) -> SeriesName | None:
    """Combine independent type and start selectors without widening prior choices."""
    for answer in answers:
        if not detail_answer(answer):
            return None
        dated = _ONLY_DATE.fullmatch(normalized(answer))
        selected = series_name("series starting " + dated[1] if dated else answer)
        if (
            not selected
            or selected.invalid
            or selected.title
            or (subject.kind and selected.kind and selected.kind != subject.kind)
            or (subject.start and selected.start and selected.start != subject.start)
        ):
            return None
        subject = SeriesName(
            subject.title, selected.kind or subject.kind, selected.start or subject.start
        )
    return subject


def detail_answer(value: str) -> bool:
    if re.search(r"[?!;\r\n]", value):
        return False
    label = series_name(value)
    return bool(
        scope_answer(value)
        or _ONLY_DATE.fullmatch(normalized(value))
        or (
            label
            and not label.title
            and (
                label.start
                or label.invalid
                or normalized(value)
                in {
                    "routine",
                    "la routine",
                    "the routine",
                    "evento ricorrente",
                    "l'evento ricorrente",
                    "recurring event",
                    "the recurring event",
                }
            )
        )
    )


def clarified_declaration(original: str, answer: str, previous: tuple[str, ...] = ()) -> str | None:
    """Replace only the target of an admitted declaration, never its other fields."""
    parsed = _parse(original)
    if not parsed or not detail_answer(answer):
        return None
    choice, match, _ = parsed
    named = series_name(choice.title)
    title = named.title if named else choice.title
    if not title or activity_name(choice.title):
        return None
    if scope_answer(answer) == "activity":
        if named or previous:
            return None
        new = "the activity " + title
    else:
        if not named and not previous and _ONLY_DATE.fullmatch(normalized(answer)):
            return None
        narrowed = narrow_series(named or SeriesName(title), (*previous, answer))
        if not narrowed:
            return None
        kind, start = narrowed.kind, narrowed.start
        noun = {"routine": "routine", "event": "recurring event", None: "series"}[kind]
        new = noun + " " + title + (" starting " + start.isoformat() if start else "")
    text = normalized(original)
    left, right = match.span("title")
    result = text[:left] + new + text[right:]
    after = declaration(result)
    if not after or after.fields() != choice.fields() or after.date_phrase != choice.date_phrase:
        return None
    return result


@dataclass(frozen=True, slots=True, repr=False)
class MixedParts:
    """Character spans on the original turn. Never use an inferred title as evidence."""

    agenda: tuple[int, int]
    personal: tuple[int, int]
    anchors: tuple[preference_parts.Field, ...]


@dataclass(frozen=True, slots=True, repr=False)
class _Mixed:
    parts: MixedParts
    agenda: str
    memory: str
    choice: Choice
    operation: Request | Change


# A separator proposes a cut only. Neither its presence nor a verb inside a
# title establishes a command. Both owners must consume their entire side.
_SEPARATOR = coordinated_turn.SEPARATOR
_CLAUSE = re.compile(r"[.;]\s+")
_QUOTED = re.compile(r"""[\r\n?!«»“”"\u2018\x60]|(?:^|\s)'""")
_REMEMBER = coordinated_turn.REMEMBER


def _personal_clause(
    raw: str, offset: int, *, has_parent: bool
) -> tuple[str, Choice, tuple[preference_parts.Field, ...]] | None:
    if len(raw) > _DECLARATION_LIMIT:
        return None
    # Both operations are local. Only a complete, deterministic decomposition
    # qualifies. No provider, dialogue history or calendar name can fill gaps.
    split = _CLAUSE.search(raw)
    base = raw[: split.start()] if split else raw
    tail = (raw[split.end() :], offset + split.end()) if split else None
    native = _parse(raw)
    if not native and has_parent:
        # Keep the original pointer as evidence. Only the owner can bind it.
        native = _parse(raw, reference=True)
    if native:
        choice, match, extra = native
        _, primary = primary_evidence(match)
        sources = [("base", base, offset, primary)]
        if extra and tail:
            sources.append(("weekly", *tail, weekly_evidence(extra)))
        elif extra or tail:
            return None
        anchors = []
        for scope, clause, start, evidence in sources:
            for role, token in evidence:
                try:
                    hit = locate(clause, token)
                except ValueError:
                    return None
                anchors.append(preference_parts.Field(role, scope, start + hit.start(), hit[0]))
        return raw, choice, tuple(sorted(anchors, key=lambda x: x.start))
    parsed = preference_parts.preference(
        base,
        offset,
        tail,
        not re.search(r"\b(?:remember|prefer|preference)\b", base, re.I),
        allow_reference=has_parent,
    )
    if not parsed:
        return None
    fields, canonical = parsed
    last = offset
    for field in fields:
        end = field.start + len(field.literal)
        if field.start < last or raw[field.start - offset : end - offset] != field.literal:
            return None
        last = end
    relative = has_parent and any(
        f.role == "target" and forms.indirect_subject(f.literal) for f in fields
    )
    result = _parse(canonical, reference=relative)
    if not result:
        return None
    return (raw if relative else canonical), result[0], tuple(fields)


@dataclass(frozen=True, slots=True, repr=False)
class PreferenceSplit:
    span: tuple[int, int]
    remainder: tuple[int, int]
    memory: str
    choice: Choice
    anchors: tuple[preference_parts.Field, ...]
    trailing: tuple[int, int] | None = None

    @property
    def relative(self) -> bool:
        return forms.indirect_subject(self.choice.title)


def _unsafe_split(text: str, *, independent_lines: bool) -> bool:
    # Ignore complete line endings only for the negative quote check.
    # All offsets and both owner parsers continue to use the original text.
    if independent_lines:
        text = text.replace("\r\n", " ").replace("\n", " ")
    return bool(_QUOTED.search(text))


def preference_splits(
    text: str, *, require_directive: bool, has_parent: bool = False, independent_lines: bool = False
) -> Iterator[PreferenceSplit]:
    """The other owner must consume the entire remainder and rule out competing cuts."""
    if _unsafe_split(text, independent_lines=independent_lines):
        return
    body = text.strip().removesuffix(".").rstrip()
    predicate = forms.PREFERENCE_HINT.search(body) or re.search(r"\bvorrei\b", body, re.I)
    if not predicate:
        return
    offset = len(text) - len(text.lstrip())
    # Let each native parser decide which commands it accepts. Only try
    # cuts whose personal clause can fit its own admission limit.
    for gap in _SEPARATOR.finditer(body):
        # Only the personal side can contain a preference predicate.
        # Trim by index so a long input never copies a prefix per conjunction.
        stop = gap.start()
        while stop and body[stop - 1].isspace():
            stop -= 1
        left = (0, stop)
        right = (gap.end(), len(body))
        other, memo = (left, right) if predicate.start() >= gap.end() else (right, left)
        if not 0 < memo[1] - memo[0] <= _DECLARATION_LIMIT or other[1] <= other[0]:
            continue
        raw = body[slice(*memo)]
        if "\n" in raw or "\r" in raw:
            continue
        if require_directive and not _REMEMBER.match(raw):
            continue
        clause = _personal_clause(raw, offset + memo[0], has_parent=has_parent)
        if not clause:
            continue
        memory, choice, anchors = clause
        yield PreferenceSplit(
            (offset + memo[0], offset + memo[1]),
            (offset + other[0], offset + other[1]),
            memory,
            choice,
            anchors,
        )


def interior_preference(
    text: str, accepts_prefix: Callable[[str], bool], *, has_parent: bool = False
) -> Iterator[PreferenceSplit]:
    """Only try the bounded neighborhood of a preference with independent acts on both sides."""
    if _unsafe_split(text, independent_lines=True):
        return
    predicate = forms.PREFERENCE_HINT.search(text) or re.search(r"\bvorrei\b", text, re.I)
    if not predicate:
        return
    for gap in _SEPARATOR.finditer(text, 0, predicate.start()):
        start = gap.end()
        if predicate.start() - start >= _DECLARATION_LIMIT:
            continue
        lead = text[: gap.start()].rstrip()
        if not lead or not accepts_prefix(lead):
            continue
        # The suffix must also be a complete declaration. A short correction
        # following the preference cannot silently reach across it.
        for part in preference_splits(
            text[start:], require_directive=False, has_parent=has_parent, independent_lines=True
        ):
            if part.span[0] or part.span[1] > part.remainder[0]:
                continue
            yield PreferenceSplit(
                (start, start + part.span[1]),
                (0, len(lead)),
                part.memory,
                part.choice,
                tuple(replace(a, start=start + a.start) for a in part.anchors),
                (start + part.remainder[0], start + part.remainder[1]),
            )


def _mixed(text: str, day: date, *, recurring: bool, allow_link: bool = False) -> _Mixed | None:
    found = None
    for part in preference_splits(
        text, require_directive=not recurring, independent_lines=True, has_parent=allow_link
    ):
        # A line break alone has no authority to split off a calendar
        # operation. Only accept it inside an explicit clause boundary.
        left, right = sorted((part.span, part.remainder))
        if not text[left[1] : right[0]].strip():
            continue
        agenda = text[slice(*part.remainder)]
        if _CLAUSE.search(agenda) or forms.PREFERENCE_HINT.search(agenda):
            continue
        operation: Request | Change
        if recurring:
            batch = changes(agenda, day)
            if not batch or batch[0] or len(batch[1]) != 1 or batch[1][0].kind != "routine":
                continue
            operation = batch[1][0]
        else:
            request = parse(agenda, day)
            if not request or request.simulate:
                continue
            operation = request
        if part.relative and not (
            allow_link
            and isinstance(operation, Request)
            and operation.operation == "move"
            and part.remainder[1] <= part.span[0]
            and not part.choice.cancel
            and re.search(r"\b(?:activity|attivit[àa])\b", part.choice.title, re.I)
        ):
            continue
        if forms.indirect_subject(operation.title):
            continue
        if found:
            return None
        parts = MixedParts(part.remainder, part.span, part.anchors)
        found = _Mixed(parts, agenda, part.memory, part.choice, operation)
    return found


def series_pair(text: str, accepted: datetime, zone: str) -> SeriesPair | None:
    """One direct creation and one independent declaration, in either order."""
    split = _mixed(text, accepted.astimezone(ZoneInfo(zone)).date(), recurring=True)
    if not split or not isinstance(split.operation, Change):
        return None
    change = split.operation
    # Preserve the binding spelling of previously issued series previews.
    memory = _CLAUSE.sub(". ", split.memory)
    explicit = activity_name(split.choice.title)
    if explicit:
        memory = re.sub(
            r"\b(per|for)\s+(?:l['\u2019]attivit[àa]|(?:the )?activity)\s+",
            r"\1 ",
            memory,
            count=1,
            flags=re.I,
        )
    name = normalized(split.choice.title)
    kind: SeriesKind = "event" if change.event else "routine"
    if not explicit and (marker := series_name(name)):
        if (
            marker.invalid
            or marker.start
            or (marker.title and marker.title != normalized(change.title))
            or (marker.kind and marker.kind != kind)
        ):
            return None
        return SeriesPair(split.agenda, change, memory, False, split.parts, kind)
    return SeriesPair(
        split.agenda, change, memory, not explicit and normalized(change.title) == name, split.parts
    )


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
    parts: MixedParts
    linked_source: str | None = None

    @property
    def shared_activity(self) -> bool:
        return self.linked_source is not None

    def graph(self, turn: Intake) -> ClauseGraph | None:
        if (
            self.linked_source != turn.text
            or turn.text[slice(*self.parts.agenda)] != self.agenda
            or turn.text[slice(*self.parts.personal)] != self.memory
        ):
            return None
        return coordinated_turn.graph(
            turn,
            (
                coordinated_turn.Directive(*self.parts.agenda, False),
                coordinated_turn.Directive(*self.parts.personal, True),
            ),
            shared_activity=True,
        )


def paired(text: str, accepted: datetime, zone: str, *, allow_link: bool = False) -> Pair | None:
    """Separate directives, optionally linked through an explicit activity reference."""
    split = _mixed(
        text, accepted.astimezone(ZoneInfo(zone)).date(), recurring=False, allow_link=allow_link
    )
    if not split or not isinstance(split.operation, Request):
        return None
    return Pair(
        split.agenda,
        split.operation,
        split.memory,
        split.parts,
        text if forms.indirect_subject(split.choice.title) else None,
    )


@dataclass(frozen=True, slots=True, repr=False)
class Coordinated:
    agenda: str
    request: Request | None
    memory: str
    directives: tuple[coordinated_turn.Directive, ...]
    anchors: tuple[preference_parts.Field, ...]
    declarations: tuple[str, ...]
    original: str

    @property
    def spans(self) -> tuple[tuple[int, int], ...]:
        return tuple((p.start, p.end) for p in self.directives)

    def graph(self, turn: Intake) -> ClauseGraph | None:
        if turn.text != self.original:
            return None
        return coordinated_turn.graph(turn, self.directives)

    def separates(self, boundary: int) -> bool:
        return all(not start < boundary < end for start, end in self.spans)


def coordinated(text: str, accepted: datetime, zone: str) -> Coordinated | None:
    """Rebuild the two owner projections from a completely covered direct turn."""
    if _unsafe_split(text, independent_lines=True):
        return None
    parts = coordinated_turn.partition(text, MAX_CLAIMS)
    if not parts:
        return None
    day = accepted.astimezone(ZoneInfo(zone)).date()
    agenda = []
    declarations = []
    fields: list[preference_parts.Field] = []
    subjects: set[str] = set()
    for part in parts:
        raw = text[part.start : part.end]
        if "\n" in raw or "\r" in raw:
            return None
        if not part.personal:
            if forms.PREFERENCE_HINT.search(raw) or forms.memory_directive(raw):
                return None
            agenda.append(raw)
            continue
        claim = _personal_clause(raw, part.start, has_parent=False)
        if not claim:
            return None
        memory, choice, anchors = claim
        key = normalized(choice.title)
        if key in subjects or choice.cancel or forms.indirect_subject(key):
            return None
        subjects.add(key)
        declarations.append(memory)
        fields.extend(anchors)
    personal = "; ".join(declarations)
    if len(declarations) > 1 and independent_declarations(personal) != tuple(declarations):
        return None
    calendar = coordinated_turn.calendar_projection(agenda, day)
    if not calendar:
        return None
    return Coordinated(
        calendar.text,
        calendar.request,
        personal,
        parts,
        tuple(fields),
        tuple(declarations),
        text,
    )


def mixed_turn(text: str, accepted: datetime, zone: str) -> Pair | Coordinated | None:
    return coordinated(text, accepted, zone) or paired(text, accepted, zone, allow_link=True)


def independent_agenda(
    text: str, remaining: tuple[str, ...] | None, accepted: datetime, zone: str
) -> str | None:
    """Never complete a predicate across a veto, even for interleaved groups."""
    original = ". ".join(remaining) if remaining else text
    mixed = mixed_turn(original, accepted, zone) or series_pair(original, accepted, zone)
    if not mixed:
        return None
    if not remaining or len(remaining) == 1 or mixed.agenda in remaining:
        return mixed.agenda
    if isinstance(mixed, Coordinated) and mixed.separates(len(remaining[0])):
        return mixed.agenda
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
    if len(text) > _DECLARATION_LIMIT or "?" in text or "\n" in text:
        return None
    match = _REVISE.fullmatch(normalized(text))
    if not match:
        return None
    title, first, second, new = match.groups()
    if title and unresolved_control(title):
        return None
    old = _PERIOD[first or second]
    replacement = _PERIOD.get(new)
    if old == replacement:
        return None
    return PeriodRevision(title, old, replacement)


def direct(turn: Intake) -> bool:
    return (
        len(turn.segments) == 1
        and direct_source(turn)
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
            and accepted_at(self.turn, now)
            and direct(self.turn)
            and normalized(self.turn.text) in YES
        )


@dataclass(frozen=True, slots=True, repr=False)
class DirectPreference:
    """The current self-authored turn, never an assistant proposal or a settings payload."""

    turn: Intake
    work: UUID
    proof: Verified | None = None
    additional: tuple[MemoryChange, ...] = ()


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
        if target and target[1] in {"dimentica", "forget"} and not unresolved_control(target[2]):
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


def independent_declarations(text: str) -> tuple[str, ...]:
    """Bind the whole message or nothing, preserving each exact source span."""
    if "?" in text:
        return ()
    start = count = 0
    parts: list[str] = []
    # The same separators also occur inside titles, values and directives.
    # Require both a possible new subject and a complete preceding rule.
    for gap in _SEPARATOR.finditer(text):
        if gap.start() - start > _DECLARATION_LIMIT:
            return ()
        # Fold whitespace only for lookahead. Source, anchors and offsets
        # stay on the original turn. Never copy an unbounded suffix.
        lead = " ".join(text[gap.end() : gap.end() + _DECLARATION_LIMIT].split())
        if not forms.DECLARATION_START.match(lead):
            continue
        part = text[start : gap.start()].rstrip()
        parsed = _parse(part)
        if not parsed:
            continue
        count += 1 + int(parsed[2] is not None)
        if count >= MAX_CLAIMS:
            return ()
        parts.append(part)
        start = gap.end()
    if not parts or _parse(text):
        return ()
    last = text[start:]
    parsed = _parse(last)
    if not parsed or count + 1 + int(parsed[2] is not None) > MAX_CLAIMS:
        return ()
    return (*parts, last)


def preference_batch(turn: Intake) -> tuple[Coordinated | None, tuple[Intake, ...]]:
    """Rebuild the direct source before independently proving each claim."""
    group = coordinated(turn.text, turn.accepted, turn.zone)
    if not (group.graph(turn) if group else direct_source(turn)):
        return None, ()
    parts = group.declarations if group else independent_declarations(turn.text)
    if len(parts) < 2:
        return None, ()
    sources = []
    for part in parts:
        source = prepare(
            part,
            request=turn.request,
            owner=turn.owner,
            branch=turn.branch,
            revision=turn.revision,
            accepted=turn.accepted,
            zone=turn.zone,
            locale=turn.locale,
        )
        claim = ActivityClaim.from_source(source)
        if not claim or claim.erase or not direct_source(source):
            return None, ()
        sources.append(source)
    return group, tuple(sources)


def preference_sources(turn: Intake) -> tuple[Intake, ...]:
    return preference_batch(turn)[1]
