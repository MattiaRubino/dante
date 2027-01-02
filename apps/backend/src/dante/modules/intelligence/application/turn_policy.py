"""Pure C06 partition and C07 domain resolution. No storage, provider or command port."""

import re
from collections.abc import Callable, Iterator
from contextlib import suppress
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from dante.platform.time import (
    AmbiguousLocalTimeError,
    NonexistentLocalTimeError,
    classify_local_time,
    resolve_local_time,
)

from . import availability_language, change_intent, timeline_intent, week_intent
from .duration_language import explicit_minutes
from .interpretation import Anchor, Candidate, ProposalError
from .interpretation_profiles import Profile
from .preference_language import ADDITIVE
from .turn_graph import (
    ClauseGraph,
    Intake,
    Link,
    Mode,
    Part,
    Relation,
    RevisionState,
    State,
    compact_spacing,
    direct_source,
    discussion,
    revise,
)


@dataclass(frozen=True, slots=True)
class Monitoring:
    publish_before: datetime
    when: str = field(default="verified_no_window_now", init=False)
    observe: str = field(default="sample_current_state", init=False)
    surface: str = field(default="private_panel", init=False)
    max_publications: int = field(default=1, init=False)


@dataclass(frozen=True, slots=True)
class ResolvedIntent:
    zone: str
    window_start: datetime
    window_end: datetime
    duration_minutes: int
    conditional_request: Monitoring | None
    future_slot: bool = False
    schema_version: int = field(default=1, init=False)
    question: str = field(default="continuous_availability", init=False)
    calendar_scope: str = field(default="own_dante_calendar", init=False)
    protected_constraints: tuple[str, ...] = field(
        default=("no_calendar_mutation", "no_external_delivery"), init=False
    )


@dataclass(frozen=True, slots=True)
class Occurrence:
    label: str = field(repr=False)
    ref: UUID
    placement: UUID
    policy: UUID
    start: datetime
    end: datetime

    @property
    def elapsed(self) -> timedelta:
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("unresolved_time")
        return self.end.astimezone(UTC) - self.start.astimezone(UTC)


@dataclass(frozen=True, slots=True)
class Preview:
    basis: Occurrence
    start: datetime
    end: datetime
    only_if_free: bool

    def matches(self, current: Occurrence, start: datetime, end: datetime) -> bool:
        """Compare owner placement and full elapsed time, including preparation."""
        return (
            self.basis == current
            and start.utcoffset() is not None
            and end.utcoffset() is not None
            and self.start.astimezone(UTC) == start.astimezone(UTC)
            and self.end.astimezone(UTC) == end.astimezone(UTC)
            and end.astimezone(UTC) - start.astimezone(UTC) == current.elapsed
        )


@dataclass(frozen=True, slots=True)
class Scope:
    # Supplied only by the owner after authorization. No default monitoring profile.
    cadence_minutes: int | None = None
    own_calendar: bool = False
    # None means no operational profile was advertised. Only False proves denial.
    panel: bool | None = False
    occurrences: tuple[Occurrence, ...] = field(default=(), repr=False)


@dataclass(frozen=True, slots=True)
class Decision:
    graph: ClauseGraph
    intent: ResolvedIntent | None = None
    preview: Preview | None = None
    condition_known: bool = False
    cadence_minutes: int | None = None

    @property
    def alert_unavailable(self) -> bool:
        query = self.part("availability")
        return (
            self.intent is None
            and query is not None
            and query.state is State.BLOCKED
            and query.reason == "alert_required"
        )

    @property
    def open_question(self) -> Part | None:
        """Only one unresolved semantic premise may receive the next reply."""
        query = self.part("availability")
        if not query:
            return None
        if query.state is State.NEEDS_INPUT and query.reason in {
            "duration",
            "missing_time",
            "repeated_time",
        }:
            return query
        if query.state is State.READY and self.condition_known:
            watch = self.part("watch")
            if (
                watch
                and watch.state is State.NEEDS_INPUT
                and watch.reason in {"missing_time", "repeated_time"}
            ):
                return watch
        return None

    def part(self, goal: str) -> Part | None:
        return next((p for p in self.graph.parts if p.goal == goal), None)


def _node(
    turn: Intake, refs: tuple[str, ...], goal: str, state: State, reason: str, *limits: str
) -> Part:
    return Part(
        turn.key(refs[0], goal), refs, goal, state, reason, turn.revision, frozenset(limits)
    )


def _single(turn: Intake, goal: str, state: State, reason: str) -> Decision:
    part = _node(turn, tuple(s.ref for s in turn.segments), goal, state, reason)
    return Decision(ClauseGraph(turn, (part,)))


_CLOCK = r"(?:[01]?[0-9]|2[0-3])(?:[:.][0-5][0-9])?(?: [ap]m)?"
_ASK = r"(?P<ask>controlla se|verifica se|check(?: if)?)"
_DAY = r"(?P<day>oggi|today|domani|tomorrow)"
_NO_LENGTH = (
    r"(?:(?:ho |i have |for )?(?:minuti|minutes)(?: consecutivi| consecutive)?"
    r"|(?:ho |c[\u2019']è )?(?:uno spazio|uno slot|un intervallo|un buco|un blocco|tempo) libero"
    r"|(?:i have |there is |for )?(?:a free slot|a free window|a free block|free time))"
)
_BLOCKS = tuple(
    re.compile(rf"(?:{pattern})(?=$|[, ])", re.I)
    for pattern in (
        _ASK,
        _DAY,
        *availability_language.WINDOWS,
        *availability_language.LENGTHS,
        _NO_LENGTH,
    )
)
# A missing amount may be clarified locally. This grammar cannot authorize
# a read of a complete question that belongs to the masked interpreter.
_MISSING = tuple(
    re.compile(rf"(?:{pattern})(?=$|[, ])", re.I)
    for pattern in (
        availability_language.SPOKEN_REQUEST,
        _DAY,
        *availability_language.WINDOWS,
        _NO_LENGTH,
    )
)
_MISSING_QUESTION = (availability_language.INTERROGATIVE, *_MISSING)
# Explicit requests to find time imply one continuous slot. Never add a
# synthetic continuity anchor to the masked interpretation contract.
_FIND = re.compile(rf"{availability_language.SLOT_REQUEST}(?=$|[, ])", re.I)
_PLAIN = re.compile(rf"{availability_language.PLAIN_LENGTH}(?=$|[, ])", re.I)
_TIMED_SEARCH = (
    _FIND,
    re.compile(rf"{_DAY}(?=$|[, ])", re.I),
    *(re.compile(rf"{p}(?=$|[, ])", re.I) for p in availability_language.WINDOWS),
    _PLAIN,
)
_WEEK_SEARCH = (
    _FIND,
    re.compile(rf"{availability_language.WEEK}(?=$|[, ])", re.I),
    *(re.compile(rf"{p}(?=$|[, ])", re.I) for p in availability_language.LENGTHS),
    _PLAIN,
)
_DELIMITER = re.compile(r"(?:, *| +)")
_QUERY_HINT = re.compile(rf"\b{_ASK}\b", re.I)


def _query(
    text: str,
    ref: str,
    start: int,
    *,
    blocks: tuple[re.Pattern[str], ...] = _BLOCKS,
    weekly: bool = False,
) -> dict[str, Anchor] | None:
    """Consume complete blocks, retaining original spans and paired endpoints.

    There is no ordering assumption between blocks. Within a block no
    endpoint or qualifier may be detached from its governing phrase.
    """
    parts: dict[str, Anchor] = {}
    offset = 0
    for index in range(3 if weekly else 4):
        if index:
            separator = _DELIMITER.match(text, offset)
            if not separator:
                return None
            offset = separator.end()
        for pattern in blocks:
            match = pattern.match(text, offset)
            if not match:
                continue
            if "duration" in pattern.groupindex:
                # A word-shaped constituent still needs an exact quantity.
                # Otherwise "ho minuti" must reach the missing-duration rule.
                if "continuous" not in pattern.groupindex:
                    if explicit_minutes(match["duration"]) is None:
                        continue
                else:
                    try:
                        availability_language.minutes(match["duration"], match["continuous"])
                    except ValueError:
                        continue
            break
        else:
            return None
        anchors = _anchors(match, ref, start, "query")
        if any(a.role in parts for a in anchors):
            return None
        parts.update((a.role, a) for a in anchors)
        offset = match.end()
    required = (
        {"ask", "week", "duration"} if weekly else {"ask", "day", "window_start", "window_end"}
    )
    if offset != len(text) or not required <= parts.keys():
        return None
    return parts


_ALERT_REQUIRED = re.compile(
    r"(?:(?:controlla|verifica) (?:soltanto|solo) se puoi (?:anche )?avvisarmi"
    r"|(?:check only|only check) if you can (?:also )?(?:notify|alert) me)",
    re.I,
)
_ALERT_SUFFIX = re.compile(
    r",? (?:(?:soltanto|solo) se puoi (?:anche )?avvisarmi"
    r"|only if you can (?:also )?(?:notify|alert) me)",
    re.I,
)
_FOLLOW_UP = (
    r"(?P<recheck>ricontrolla|check again|recheck) (?:e|and) "
    r"(?P<publish>pubblica|publish|post) (?P<at_most_one>un solo avviso|one alert|a single alert) "
    rf"(?P<private_panel>in notifiche|in notifications|nel mio pannello|in my (?:private )?panel)(?: (?P<before>(?:prima delle|before) {_CLOCK}))?"
)
_WHEN_ABSENT = r"(?P<when_absent>se ora non ci sono|if (?:there is no window now|not now|none now))"
_SUMMARY_IT = r"(?:(?:mandami|inviami|pubblica|dammi) )?(?:(?:un|il) )?riepilogo (?:finale|alla fine|al termine)"
_SUMMARY_EN = (
    r"(?:(?:send me|give me|publish|post) )?(?:(?:a|the) )?(?:final summary|summary at the end)"
)
_DETECTION_IT = (
    r"(?:(?:mandami|inviami|pubblica) )?(?:un (?:solo )?avviso|una notifica)(?: al rilevamento)?"
    r"|(?:avvisami|notificami) (?:se|quando|appena) si libera (?:uno spazio|un intervallo|un posto|lo spazio)"
)
_DETECTION_EN = (
    r"(?:(?:send me|publish|post) )?(?:an alert|a notification|one alert)(?: on detection)?"
    r"|(?:notify|alert) me (?:if|when|as soon as) (?:a|the) (?:slot|window) opens"
)
_ALTERNATIVE = rf"(?:o(?:ppure)? {_SUMMARY_IT}|or {_SUMMARY_EN})"
_WATCH = re.compile(rf"{_WHEN_ABSENT},? {_FOLLOW_UP}(?:,? (?P<unresolved>{_ALTERNATIVE}))?", re.I)


def _either(first: str, second: str, conjunction: str) -> str:
    return rf"(?:{first}),? (?:{conjunction}) (?:{second})|(?:{second}),? (?:{conjunction}) (?:{first})"


# A choice concerns delivery, even when the person also supplied a trigger.
# Only these closed alternatives can be isolated from the calendar question.
_DELIVERY_CHOICE = re.compile(
    rf"(?:{_WHEN_ABSENT},? )?(?P<unresolved>"
    + _either(_DETECTION_IT, _SUMMARY_IT, "o|oppure")
    + "|"
    + _either(_DETECTION_EN, _SUMMARY_EN, "or")
    + ")",
    re.I,
)
_OTHER_CONDITION = re.compile(r"(?:se domani non ci sono|if none tomorrow),? " + _FOLLOW_UP, re.I)
_BAN = re.compile(
    r"(?P<forbid_move>non spostare (?:niente|nulla)|do not move anything|don't move anything)", re.I
)
_CANCEL = re.compile(
    r"(?:ma |but )?(?:non attivare (?:alcun avviso|l.avviso)|non pubblicare|do not activate (?:any |the )?alert|do not publish)",
    re.I,
)
# Only an independently delimited monitoring request can leave the query intact.
_UNRESOLVED_WATCH = re.compile(
    r"(?:avvisami|ricontrolla|notify me|recheck|check again)(?: (?:più tardi|later))?", re.I
)
_MOVE = re.compile(
    rf"(?P<move>sposta|move) (?P<target>(?P<one_occurrence>solo|only) [\w\u2019' -]+?) (?P<new_start>(?:alle|to|at) {_CLOCK})(?:,? (?P<only_if_free>se c[\u2019']è ancora spazio|if (?:still )?free))?",
    re.I,
)
_FOLLOW = re.compile(
    r"(?P<panel_after_success>poi avvisami qui nel pannello|then notify me (?:here )?in the panel|"
    r"(?:(?:e|poi) )?(?:(?:mandami|inviami|metti|crea|pubblica) (?:una notifica|un alert)(?: quando hai fatto)?|avvisami in notifiche)|"
    r"(?:(?:and|then) )?(?:send me (?:a notification|an alert)|notify me in notifications)(?: when done)?)",
    re.I,
)
_SERIES = re.compile(
    r"(?P<protect_series>non toccare (?:il resto della |la )serie|do not (?:change|touch) the series)",
    re.I,
)
_PREVIEW = re.compile(
    r"(?P<preview_only>(?:anzi,? |actually,? )?(?:(?:fammi|lasciami) (?:solo|prima) vedere(?: cosa cambierebbe)?|solo (?:un.)?anteprima|preview only|just show me(?: what would change)?))",
    re.I,
)


def _clock_time(value: str) -> time:
    raw = re.search(_CLOCK + r"$", value, re.I)
    if not raw:
        raise ValueError("clock")
    clock, _, suffix = raw[0].lower().partition(" ")
    h, _, m = clock.replace(".", ":").partition(":")
    hour = int(h)
    if suffix:
        if not 1 <= hour <= 12:
            raise ValueError("clock")
        hour = hour % 12 + 12 * (suffix == "pm")
    return time(hour, int(m or 0))


def _civil(value: str, base: datetime, zone: str) -> datetime:
    local = datetime.combine(base.astimezone(ZoneInfo(zone)).date(), _clock_time(value))
    return resolve_local_time(local, zone).astimezone(ZoneInfo(zone))


def _corrected_clock(value: str, day: datetime, zone: str, answer: str) -> datetime:
    """An ordinal selects an instant. A replacement changes only a skipped wall time."""
    local = datetime.combine(day.date(), _clock_time(value))
    classification = classify_local_time(local, zone)
    choice = availability_language.clock_choice(answer)
    if classification.kind == "ambiguous" and choice is not None:
        return classification.candidate_instants[choice].astimezone(ZoneInfo(zone))
    if classification.kind == "nonexistent" and (
        replacement := availability_language.replacement_clock(answer)
    ):
        try:
            return _civil(replacement, day, zone)
        except (NonexistentLocalTimeError, AmbiguousLocalTimeError) as exc:
            raise ValueError("unresolved replacement") from exc
    raise ValueError("unresolved clock")


def _window_times(
    left: str, right: str, day: datetime, zone: str, responses: list[str]
) -> tuple[datetime, datetime]:
    if not responses:
        return _civil(left, day, zone), _civil(right, day, zone)
    # A single ordinal cannot choose both endpoints. A reply still unused
    # here can only belong to the independently requested alert deadline.
    issues = [
        classify_local_time(datetime.combine(day.date(), _clock_time(bound)), zone).kind != "unique"
        for bound in (left, right)
    ]
    if all(issues):
        raise ValueError("multiple clocks")
    if issues[0]:
        return _corrected_clock(left, day, zone, responses.pop(0)), _civil(right, day, zone)
    if issues[1]:
        return _civil(left, day, zone), _corrected_clock(right, day, zone, responses.pop(0))
    return _civil(left, day, zone), _civil(right, day, zone)


def _check(
    proposal: Candidate | None, expected: set[Anchor], *, recoverable: frozenset[str] = frozenset()
) -> None:
    if proposal is None:
        return
    actual = set(proposal.anchors)
    if actual - expected or any(a.role not in recoverable for a in expected - actual):
        raise ProposalError("semantic_coverage")


def _anchors(match: re.Match[str], ref: str, start: int, scope: str) -> set[Anchor]:
    return {
        Anchor(ref, start + match.start(role), value, role, scope)
        for role, value in match.groupdict().items()
        if value is not None
    }


def calendar_surface(turn: Intake) -> Intake:
    """Parse horizontal gaps without ever joining clauses or changing the source record."""
    raw = turn.text
    compact = compact_spacing(raw)
    if raw == compact:
        return turn
    # Segments always end at punctuation or a newline, never inside a gap.
    segments = []
    offset = 0
    for segment in turn.segments:
        text = compact_spacing(segment.text)
        segments.append(replace(segment, start=offset, text=text))
        offset += len(text)
    return replace(turn, segments=tuple(segments))


def _requires_alert(turn: Intake) -> bool:
    """The alert is a prerequisite, never a stand-alone grant to start monitoring."""
    required = False
    for segment in turn.segments:
        text = segment.text.strip(" \t\r\n.?!;")
        if _ALERT_REQUIRED.fullmatch(text):
            required = True
            continue
        if _BAN.fullmatch(text) or _WATCH.fullmatch(text):
            continue
        suffix = _ALERT_SUFFIX.search(text)
        if suffix and suffix.end() == len(text):
            required = True
            text = text[: suffix.start()]
        if not _query(text, segment.ref, segment.start):
            return False
    return required


_AVAILABILITY_GUARDS = (
    _BAN,
    _WATCH,
    _DELIVERY_CHOICE,
    _OTHER_CONDITION,
    _UNRESOLVED_WATCH,
    _CANCEL,
)
_COMMA = re.compile(r", *")


def calendar_clauses(
    turn: Intake, guards: tuple[re.Pattern[str], ...]
) -> Iterator[tuple[str, int, str, re.Match[str] | None]]:
    """Preserve source offsets, including commas inside a query or a condition."""
    for segment in turn.segments:
        text = segment.text.strip(" \t\r\n.?!;")
        start = segment.start + segment.text.find(text)
        pos = 0
        while True:
            for pattern in guards:
                match = pattern.match(text, pos)
                if match and (match.end() == len(text) or text[match.end()] == ","):
                    end = match.end()
                    break
            else:
                match = None
                end = next(
                    (
                        gap.start()
                        for gap in _COMMA.finditer(text, pos)
                        if any(rule.match(text, gap.end()) for rule in guards)
                    ),
                    len(text),
                )
            yield segment.ref, start + pos, text[pos:end], match
            if end == len(text):
                break
            # end points at a comma. A dangling comma produces an empty
            # residual clause, which callers must reject rather than skip.
            pos = end + 1
            while pos < len(text) and text[pos] == " ":
                pos += 1


def minute_ceiling(value: datetime) -> datetime:
    """Choose a representable future slot in elapsed time, including UTC offset changes."""
    instant = value.astimezone(UTC)
    base = instant.replace(second=0, microsecond=0)
    return base + timedelta(minutes=1) if base < instant else base


def _week_bounds(day: datetime, zone: str, week: str) -> tuple[datetime, datetime]:
    following = "next" in week.lower() or "prossima" in week.lower()
    monday = day.date() + timedelta(days=7 - day.weekday())
    start = (
        resolve_local_time(datetime.combine(monday, time.min), zone)
        if following
        else minute_ceiling(day)
    )
    stop = monday + timedelta(days=7) if following else monday
    end = resolve_local_time(datetime.combine(stop, time.min), zone)
    return start.astimezone(ZoneInfo(zone)), end.astimezone(ZoneInfo(zone))


def _availability(
    t: Intake, scope: Scope, candidate: Candidate | None, *, replies: tuple[Intake, ...] = ()
) -> Decision:
    surface = calendar_surface(t) if candidate is None else t
    if _requires_alert(surface):
        if scope.panel is not True:
            return _single(t, "availability", State.BLOCKED, "alert_required")
        # A channel by itself supplies neither terms nor an authorized mandate.
        return _single(t, "availability", State.NEEDS_INPUT, "scope")
    expected: set[Anchor] = set()
    query = None
    watch = None
    qrefs: list[str] = []
    wrefs: list[str] = []
    bans: list[str] = []
    cancelled = unknown = choice = False
    for ref, start, text, guard in calendar_clauses(surface, _AVAILABILITY_GUARDS):
        if not guard:
            parts_here = _query(text, ref, start)
            if not parts_here and candidate is None and availability_language.slot_hint(text):
                parts_here = _query(text, ref, start, blocks=_WEEK_SEARCH, weekly=True) or _query(
                    text, ref, start, blocks=_TIMED_SEARCH
                )
            if not parts_here and candidate is None:
                question = any(s.ref == ref and s.text.rstrip().endswith("?") for s in t.segments)
                parts_here = _query(
                    text, ref, start, blocks=_MISSING_QUESTION if question else _MISSING
                )
            if not parts_here:
                return _single(t, "availability", State.NEEDS_INPUT, "residual_scope")
            if query or wrefs:
                return _single(t, "availability", State.NEEDS_INPUT, "scope")
            query = {key: a.quote for key, a in parts_here.items()}
            qrefs.append(ref)
            expected.update(parts_here.values())
        elif guard.re is _BAN:
            bans.append(ref)
            expected.update(_anchors(guard, ref, start - guard.start(), "both"))
        elif not query or (guard.re is _CANCEL) != bool(wrefs) or cancelled:
            return _single(t, "availability", State.NEEDS_INPUT, "residual_scope")
        else:
            wrefs.append(ref)
            if guard.re is _CANCEL:
                cancelled = True
                expected.add(Anchor(ref, start, text, "other", "watch"))
            elif guard.re in (_UNRESOLVED_WATCH, _OTHER_CONDITION):
                unknown = True
                expected.add(Anchor(ref, start, text, "unresolved", "watch"))
            else:
                choice = guard["unresolved"] is not None
                watch = guard if guard["when_absent"] else None
                expected.update(_anchors(guard, ref, start - guard.start(), "watch"))
    if query is None:
        return _single(t, "availability", State.NEEDS_INPUT, "query")
    _check(candidate, expected, recoverable=frozenset({"forbid_move"}))
    day = t.accepted.astimezone(ZoneInfo(t.zone))
    search = "duration" in query and ("week" in query or "continuous" not in query)
    if search and wrefs:
        return _single(t, "availability", State.NEEDS_INPUT, "scope")
    if query.get("day", "").lower() in {"domani", "tomorrow"}:
        day += timedelta(days=1)
    # Resolve relative dates on the original turn. Carry independent revisions
    # into the new graph, whose clock and access are those of the final reply.
    responses: list[str] = []
    for answer in replies:
        delta = replace(answer.segments[0], ref=f"reply{len(responses)}", start=len(t.text))
        t = replace(answer, segments=(*t.segments, delta))
        qrefs.append(delta.ref)
        responses.append(answer.text)
    if "duration" in query:
        duration = availability_language.minutes(query["duration"], query.get("continuous", ""))
    elif not responses:
        return _single(t, "availability", State.NEEDS_INPUT, "duration")
    else:
        amount = availability_language.reply_minutes(responses.pop(0))
        if not amount:
            return _single(t, "availability", State.NEEDS_INPUT, "scope")
        duration = amount
    try:
        if "week" in query:
            begin, end = _week_bounds(day, t.zone, query["week"])
        else:
            left, right = availability_language.window_clocks(
                query["window_start"], query["window_end"]
            )
            begin, end = _window_times(left, right, day, t.zone, responses)
        elapsed = end.astimezone(UTC) - begin.astimezone(UTC)
        if replies and begin.astimezone(UTC) < t.accepted.astimezone(UTC):
            return _single(t, "availability", State.NEEDS_INPUT, "interval")
        if duration <= 0 or elapsed <= timedelta(0):
            return _single(t, "availability", State.NEEDS_INPUT, "interval")
        if elapsed < timedelta(minutes=duration):
            return _single(t, "availability", State.NEEDS_INPUT, "duration_exceeds_window")
    except NonexistentLocalTimeError:
        return _single(t, "availability", State.NEEDS_INPUT, "missing_time")
    except AmbiguousLocalTimeError:
        return _single(t, "availability", State.NEEDS_INPUT, "repeated_time")
    except ValueError, OverflowError:
        return _single(t, "availability", State.NEEDS_INPUT, "interval")
    if responses:
        # Only the deadline may still need an answer. Preserve its own source
        # on the watch node, not on the independent availability observation.
        if len(responses) != 1 or not wrefs:
            return _single(t, "availability", State.NEEDS_INPUT, "scope")
        wrefs.append(qrefs.pop())
    constraints = ["no_calendar_mutation", "no_external_delivery"]
    if bans:
        constraints.append("explicit_no_move")
    q = _node(
        t,
        tuple(dict.fromkeys(qrefs + bans)),
        "availability",
        State.READY if scope.own_calendar else State.BLOCKED,
        "resolved" if scope.own_calendar else "access",
        *constraints,
    )
    parts = [q]
    links = []
    monitor = None
    if wrefs:
        reason = "condition"
        status = State.NEEDS_INPUT
        if cancelled:
            status, reason = State.SUPERSEDED, "withdrawn"
        elif scope.panel is False or not scope.own_calendar:
            status, reason = State.BLOCKED, "access"
        elif scope.panel is not True:
            status, reason = State.BLOCKED, "channel_unavailable"
        elif choice:
            reason = "observation"
        elif watch and not unknown:
            cadence = scope.cadence_minutes
            if not watch["before"]:
                reason = "deadline"
            elif type(cadence) is not int or not 0 < cadence <= 1440:
                reason = "observation"
            else:
                try:
                    if responses:
                        try:
                            deadline = _corrected_clock(
                                watch["before"], day, t.zone, responses.pop(0)
                            )
                        except ValueError:
                            return _single(t, "availability", State.NEEDS_INPUT, "scope")
                    else:
                        deadline = _civil(watch["before"], day, t.zone)
                    if deadline.astimezone(UTC) > begin.astimezone(UTC):
                        raise ValueError("deadline")
                    if t.accepted.astimezone(UTC) + timedelta(
                        minutes=cadence
                    ) >= deadline.astimezone(UTC):
                        status, reason = State.BLOCKED, "no_future_check"
                    else:
                        monitor = Monitoring(deadline)
                        status, reason = State.READY, "conditional"
                except NonexistentLocalTimeError:
                    reason = "missing_time"
                except AmbiguousLocalTimeError:
                    reason = "repeated_time"
                except ValueError:
                    reason = "deadline"
        w = _node(t, tuple(dict.fromkeys(wrefs + bans)), "watch", status, reason, *constraints)
        parts.append(w)
        links.append(
            Link(
                q.ref,
                w.ref,
                Relation.WHEN,
                "verified_no_window_now" if watch and not unknown else "unresolved",
            )
        )
    if responses:
        return _single(t, "availability", State.NEEDS_INPUT, "scope")
    intent = (
        ResolvedIntent(t.zone, begin, end, duration, monitor, future_slot=search)
        if scope.own_calendar
        else None
    )
    return Decision(
        ClauseGraph(t, tuple(parts), tuple(links)),
        intent,
        condition_known=bool(watch and not unknown),
        cadence_minutes=scope.cadence_minutes if monitor else None,
    )


_DATED_SUBJECT = re.compile(
    r"(?:solo|only) (?:l['\u2019]occorrenza |the occurrence )?(.{1,160}?) (?:del|il|on) (\d{4}-\d{2}-\d{2}|oggi|domani|today|tomorrow)",
    re.I,
)
_ACK = re.compile(r"(?:(?:e|poi) )?avvisami quando hai fatto|(?:then )?let me know when done", re.I)


def _move(t: Intake, scope: Scope, candidate: Candidate | None) -> Decision:
    expected: set[Anchor] = set()
    sources: list[str] = []
    follow: list[str] = []
    move = None
    preview = False
    surface = calendar_surface(t) if candidate is None else t
    for s in surface.segments:
        text = s.text.strip(" \t\r\n.?!;")
        start = s.start + s.text.find(text)
        correction = re.search(r",\s*(?=(?:anzi|actually)\b)", text, re.I)
        if correction:
            text, tail = text[: correction.start()], text[correction.end() :]
            if not (p := _PREVIEW.fullmatch(tail)):
                return _single(t, "move", State.NEEDS_INPUT, "correction")
            expected.update(_anchors(p, s.ref, start + correction.end(), "change"))
            preview = True
        if not move and ", " in text:
            prefix, _, tail = text.rpartition(", ")
            if extra := _FOLLOW.fullmatch(tail):
                follow.append(s.ref)
                expected.update(_anchors(extra, s.ref, start + len(prefix) + 2, "followup"))
                text = prefix
            elif _ACK.fullmatch(tail):
                text = prefix
        if move and _ACK.fullmatch(text):
            sources.append(s.ref)
            continue
        if (m := _MOVE.fullmatch(text)) and not move:
            move = m
        elif (m := _FOLLOW.fullmatch(text)) and move and not follow:
            follow.append(s.ref)
            expected.update(_anchors(m, s.ref, start, "followup"))
            continue
        elif m := _PREVIEW.fullmatch(text):
            preview = True
        elif not (m := _SERIES.fullmatch(text)):
            return _single(t, "move", State.NEEDS_INPUT, "residual_scope")
        sources.append(s.ref)
        expected.update(_anchors(m, s.ref, start, "change"))
    if not move:
        return _single(t, "move", State.NEEDS_INPUT, "target")
    dated = _DATED_SUBJECT.fullmatch(move["target"])
    subject = dated[1] if dated else move["target"].partition(" ")[2]
    if timeline_intent.qualified(subject) or timeline_intent.unresolved_coordinates(subject):
        return _single(t, "move", State.NEEDS_INPUT, "residual_scope")
    _check(candidate, expected, recoverable=frozenset({"preview_only", "protect_series"}))
    selected = [item for item in scope.occurrences if item.label == move["target"]]
    result = None
    if scope.own_calendar and len(selected) == 1:
        basis = selected[0]
        with suppress(ValueError, OverflowError):
            if basis.elapsed > timedelta():
                new_start = _civil(move["new_start"], basis.start, t.zone)
                new_end = (new_start.astimezone(UTC) + basis.elapsed).astimezone(ZoneInfo(t.zone))
                result = Preview(basis, new_start, new_end, bool(move["only_if_free"]))
    change = _node(
        t,
        tuple(sources),
        "move",
        State.READY if result else State.NEEDS_INPUT,
        "preview" if result else "target_or_time",
        "protect_series",
        "preview_only" if preview else "requires_confirmation",
    )
    if not follow:
        return Decision(ClauseGraph(t, (change,)), preview=result)
    panel = _node(
        t,
        tuple(follow),
        "panel",
        State.SUPERSEDED if preview else State.BLOCKED,
        "preview_only" if preview else "requires_verified_commit",
    )
    return Decision(
        ClauseGraph(t, (change, panel), (Link(change.ref, panel.ref, Relation.WHEN, "committed"),)),
        preview=result,
    )


def resume_availability(history: tuple[Intake, ...], reply: Intake, scope: Scope) -> Decision:
    """The owner checks adjacency and receipts. No answer can grant a new scope."""
    previous = (*history, reply)
    if (
        not history
        or len(history) > 3
        or len({turn.request for turn in previous}) != len(previous)
        or any(
            turn.owner != reply.owner
            or turn.branch != reply.branch
            or turn.zone != reply.zone
            or not direct_source(turn)
            for turn in previous
        )
        or any(
            len(new.segments) != 1
            or old.revision + 1 != new.revision
            or old.accepted.astimezone(UTC) > new.accepted.astimezone(UTC)
            for old, new in zip(history, previous[1:], strict=True)
        )
    ):
        return _single(reply, "availability", State.NEEDS_INPUT, "scope")
    # Reconstruct each question on the original civil date, with today's
    # authority. No provider, observation or effect is replayed here.
    decision = partition(history[0], scope)
    for index, answer in enumerate(previous[1:], 1):
        changed = decision.open_question
        if changed is None:
            return _single(reply, "availability", State.NEEDS_INPUT, "scope")
        delta = revise(decision.graph, frozenset({changed.ref}), answer.revision - 1)
        if delta.state is not RevisionState.UPDATED:
            return _single(reply, "availability", State.NEEDS_INPUT, "scope")
        updated = _availability(history[0], scope, None, replies=previous[1 : index + 1])
        # A reply to a deadline cannot revise the window. Keep the semantic
        # revision of unaffected parts but bind the new read to this request.
        for part in decision.graph.parts:
            if part.ref in delta.invalidated:
                continue
            current = updated.part(part.goal)
            if not current or replace(current, ref=part.ref, revision=part.revision) != part:
                return _single(reply, "availability", State.NEEDS_INPUT, "scope")
            parts = tuple(
                replace(p, revision=part.revision) if p is current else p
                for p in updated.graph.parts
            )
            updated = replace(updated, graph=replace(updated.graph, parts=parts))
        decision = updated
    return decision


def partition(turn: Intake, scope: Scope, proposal: Candidate | None = None) -> Decision:
    if proposal and proposal.intake != turn:
        raise ProposalError("stale")
    if any(s.mode is Mode.UNCERTAIN for s in turn.segments):
        return _single(turn, "dialogue", State.NEEDS_INPUT, "quotation")
    if any(s.mode is not Mode.DIRECT for s in turn.segments):
        return _single(turn, "dialogue", State.INFORMATION_ONLY, "reported")
    if proposal and proposal.profile is Profile.MEMORY:
        return _single(turn, "memory", State.INFORMATION_ONLY, "candidate_only")
    if (proposal and proposal.profile is Profile.MOVE) or (
        not proposal and _MOVE.match(compact_spacing(turn.text.strip()))
    ):
        return _move(turn, scope, proposal)
    return _availability(turn, scope, proposal)


@dataclass(frozen=True, slots=True)
class InstanceRequest:
    label: str
    title: str
    start: datetime
    simulate: bool
    notify: bool


@dataclass(frozen=True, slots=True)
class FollowingRequest:
    """Only for assessing a whole series scope. Never a single-item intent."""

    subject: str
    day: date | None
    include_anchor: bool


_ALL_NEXT = (
    r"(?:tutte (?:le )?(?:(?:prossime|successive|future)(?: occorrenze)?|"
    r"occorrenze(?: successive| future)?) (?:di |del |della |dell['\u2019])?"
    r"|all (?:the )?(?:(?:following|upcoming|future|next) (?:occurrences|instances)|"
    r"occurrences|instances) (?:of )?(?:the )?)"
)
_FOLLOWING = re.compile(
    r"(?:(?:per favore|please|puoi|potresti|could you|can you) )?"
    r"(?:sposta(?:re)?|cambia(?:re)?|modifica(?:re)?|anticipa(?:re)?|posticipa(?:re)?|"
    r"move|reschedule|change|update|shift) "
    rf"(?:{_ALL_NEXT}(?P<subject>.{{1,160}}?)"
    r"(?: (?P<edge>a partire dal|dal|dopo il|from|after) (?P<day>\d{4}-\d\d-\d\d|oggi|domani|today|tomorrow))?"
    r"|(?P<anchor>.{1,160}?) (?:del|il|on) (?P<date>\d{4}-\d\d-\d\d|oggi|domani|today|tomorrow)"
    r" (?:e tutte le (?:occorrenze )?successive|and all following(?: occurrences| instances)?))"
    rf"(?: (?:alle|per le|at|to) {_CLOCK})?",
    re.I,
)


def following_request(turn: Intake) -> FollowingRequest | None:
    if len(turn.text) > 480 or any(part.mode is not Mode.DIRECT for part in turn.segments):
        return None
    match = _FOLLOWING.fullmatch(" ".join(turn.text.split()).rstrip(".!"))
    if not match:
        return None
    day = None
    if token := match["day"] or match["date"]:
        try:
            day = (
                date.fromisoformat(token)
                if token[0].isdigit()
                else (
                    turn.accepted.astimezone(ZoneInfo(turn.zone)).date()
                    + timedelta(days=int(token.casefold() in {"domani", "tomorrow"}))
                )
            )
        except ValueError, OverflowError:
            return None
    return FollowingRequest(
        match["subject"] or match["anchor"],
        day,
        (match["edge"] or "").casefold() not in {"dopo il", "after"},
    )


def instance_request(turn: Intake) -> InstanceRequest | None:
    """Bind the entire direct clause graph to a dated, uniquely resolvable title."""
    if (
        len(turn.text) > 480
        or "?" in turn.text
        or not (match := _MOVE.match(compact_spacing(turn.text.strip())))
    ):
        return None
    outcome = partition(turn, Scope())
    part = outcome.part("move")
    if not part or part.reason != "target_or_time":
        return None
    name = _DATED_SUBJECT.fullmatch(match["target"])
    if not name or timeline_intent.qualified(name[1]) or timeline_intent.calendar_pointer(name[1]):
        return None
    today = turn.accepted.astimezone(ZoneInfo(turn.zone)).date()
    token = name[2].lower()
    try:
        day = (
            date.fromisoformat(token)
            if token[0].isdigit()
            else today + timedelta(days=int(token in ("domani", "tomorrow")))
        )
        # Temporal validates both ends on the requested date, not the intake date.
        start = datetime.combine(day, _clock_time(match["new_start"]))
    except ValueError, OverflowError:
        return None
    simulation = "preview_only" in part.constraints
    return InstanceRequest(
        match["target"],
        name[1],
        start,
        simulation,
        not simulation and outcome.part("panel") is not None,
    )


# Match the act and its exact prospective scope independently. Do not apply
# these to quoted spans, conditionals, a topic or the whole conversation.
_NEXT_IT = (
    r"(?:il (?:mio )?(?:prossimo messaggio|messaggio successivo)"
    r"|(?:tutto )?(?:quello|ciò|quel) che (?:sto per (?:dirti|dire|scrivere|scriverti|raccontarti)"
    r"|ti (?:dirò|scriverò|racconterò|scrivo adesso|scrivo ora)))"
)
_NEXT_EN = (
    r"(?:(?:my|the) next message|what (?:i(?: am|'m) (?:about|going) to |i(?: will|'ll) )"
    r"(?:tell you|say|write|send)(?: next)?)"
)
_RETAIN_IT = r"(?:salva|memorizza|ricorda|registra|conserva)"
_RETAIN_EN = r"(?:save|store|remember|record|keep)"
_NEXT_MESSAGE = re.compile(
    r"(?:(?:per favore|per piacere|please),? )?"
    rf"(?:(?:non|evita di) (?:{_RETAIN_IT}re(?: in memoria)?|tenere a mente|mettere in memoria) {_NEXT_IT}"
    rf"|non ricordarti d(?:el|i) (?:mio )?(?:prossimo messaggio|messaggio successivo)"
    rf"|(?:tieni|lascia) fuori dalla memoria {_NEXT_IT}"
    rf"|(?:tieni|lascia) {_NEXT_IT} fuori dalla memoria"
    rf"|escludi {_NEXT_IT} dalla memoria"
    rf"|{_NEXT_IT},? non {_RETAIN_IT}rlo(?: in memoria)?"
    rf"|(?:do not|don't) (?:{_RETAIN_EN} {_NEXT_EN}(?: in memory)?|put {_NEXT_EN} in memory)"
    rf"|(?:keep|leave) {_NEXT_EN} out of memory"
    rf"|exclude {_NEXT_EN} from memory"
    rf"|(?:skip|avoid) (?:saving|storing|remembering|recording|keeping) {_NEXT_EN}(?: in memory)?"
    rf"|for {_NEXT_EN},? (?:do not|don't) {_RETAIN_EN} it(?: in memory)?)"
    r"(?:,? (?:per favore|per piacere|please))?[.!]?"
)


def excludes_next_message(text: str) -> bool:
    """A direct instruction only. Never arm on a quotation, condition or substring."""
    if len(text) > 8000 or len(text.strip().splitlines()) != 1:
        return False
    return (
        _NEXT_MESSAGE.fullmatch(" ".join(text.casefold().replace("\u2019", "'").split()))
        is not None
    )


# A turn-local exclusion never grants an operation and never changes account
# settings. Remove only an independent clause. A middle veto needs separate
# evidence for the entire calendar side before the caller can use it.
_MEMORY_VETO = re.compile(
    r"\b(?:(?:(?:non (?:salvare|memorizzare|ricordare|registrare)|senza (?:salvare|memorizzare|registrare))"
    r" (?:le (?:mie )?preferenze|questa preferenza|alcuna preferenza|nulla in memoria))"
    r"|(?:(?:(?:do not|don['\u2019]t) (?:save|store|remember|record)|without (?:saving|storing|recording))"
    r" (?:my preferences|any preferences|this preference|anything in memory)))\b".replace(
        " ", r"\s+"
    ),
    re.I,
)
_LINK_VETO = rf"(?:(?:ma|but)\s+|{ADDITIVE})"
_BEFORE_VETO = re.compile(rf"(?:[.;,]\s*(?:{_LINK_VETO})?|(?<!\S){_LINK_VETO})$", re.I)
_AFTER_VETO = re.compile(rf"^[.;,:]\s*(?:{_LINK_VETO})?", re.I)
# A line break may continue an explicit separator, never a predicate.
_UNBOUND_BREAK = re.compile(r"\r(?!\n)|(?<![.;,:])(?<!\r)\n|(?<![.;,:])\r\n")


def exclusion_parts(text: str) -> tuple[str, ...] | None:
    """Return complete neighbors of one unconditional veto. Never join them here."""
    matches = list(_MEMORY_VETO.finditer(text))
    if not matches:
        return None
    if (
        len(matches) != 1
        or re.search(r"""[?!«»“”"\x60]|(?:^|\s)['\u2018]""", text)
        or _UNBOUND_BREAK.search(text)
    ):
        return ()
    if re.search(
        r"\b(?:se|purché|a condizione che|a meno che|if|unless|provided that)\b", text, re.I
    ):
        return ()
    match = matches[0]
    left = text[: match.start()].lstrip()
    right = text[match.end() :].strip().removesuffix(".").rstrip()
    if left and not right:
        if sep := _BEFORE_VETO.search(left):
            return (left[: sep.start()].strip(),)
        if match[0].split(maxsplit=1)[0].casefold() in {"senza", "without"}:
            return (left.rstrip(),)
    if right and not left and (sep := _AFTER_VETO.match(right)):
        return (right[sep.end() :].strip(),)
    if (
        left
        and right
        and (before := _BEFORE_VETO.search(left))
        and (after := _AFTER_VETO.match(right))
    ):
        return left[: before.start()].strip(), right[after.end() :].strip()
    return ()


def memory_exclusion(text: str) -> str | None:
    """Only a standalone remaining clause is available without a second proof."""
    fragments = exclusion_parts(text)
    if fragments is None:
        return None
    return fragments[0] if len(fragments) == 1 else ""


@dataclass(frozen=True, slots=True)
class NativePlan[T]:
    graph: ClauseGraph
    reading: T | None = None

    @property
    def route(self) -> str:
        return self.graph.parts[0].goal

    def permits_interpretation(self, route: str) -> bool:
        """P2 may resolve one open scope, never replace a resolved or split plan."""
        if route != self.route or len(self.graph.parts) != 1:
            return False
        (part,) = self.graph.parts
        if route == "dialogue":
            return part.state is State.INFORMATION_ONLY
        if route == "propose":
            # The calendar projection independently excludes a resolved instance.
            # A generic title may still hide an occurrence qualifier.
            return part.state is State.READY
        return part.state is State.NEEDS_INPUT and part.reason in {
            "residual_scope",
            "correction",
            "query",
            "restricted",
        }


def home_plan[T](
    turn: Intake, recognize: Callable[[str, date], T | None], *, quoted: bool
) -> NativePlan[T]:
    """P1 consumes the whole source. A linguistic proposal never enters this gate."""
    text = turn.text

    def result(route: str, state: State = State.READY, reading: T | None = None) -> NativePlan[T]:
        return NativePlan(
            _single(turn, route, state, "native" if state is State.READY else "restricted").graph,
            reading,
        )

    if any(s.mode is Mode.UNCERTAIN for s in turn.segments):
        return result("clarify", State.NEEDS_INPUT)
    if all(s.mode is not Mode.DIRECT for s in turn.segments) or (
        discussion(text) and all(s.mode is not Mode.DIRECT for s in turn.segments[1:])
    ):
        return result("discussion", State.INFORMATION_ONLY)
    if any(s.mode is not Mode.DIRECT for s in turn.segments):
        return result("clarify", State.NEEDS_INPUT)
    if quoted:
        return result("dialogue", State.INFORMATION_ONLY)
    calendar = calendar_surface(turn)
    if _requires_alert(calendar):
        return NativePlan(partition(turn, Scope()).graph)
    day = turn.accepted.astimezone(ZoneInfo(turn.zone)).date()
    if timeline_intent.one_off_minutes(text) is not None:
        return result("revise_duration")
    if week_intent.looks_like(text):
        try:
            simulate = week_intent.parse(text, day).simulate
        except ValueError:
            return result("plan_clarification", State.NEEDS_INPUT)
        return result("simulate" if simulate else "propose")
    if following_request(turn):
        return result("series_scope")
    if instance := instance_request(turn):
        return result("simulate" if instance.simulate else "propose")
    reading = recognize(text, day)
    if reading is not None:
        return result("read", reading=reading)
    if re.search(
        r"\b(?:anzi|actually|preview only|solo (?:un.)?anteprima|fammi solo vedere)\b", text, re.I
    ) and re.search(r"\b(?:sposta|move|reschedule|crea|create)\b", text, re.I):
        return result("clarify", State.NEEDS_INPUT)
    operation = timeline_intent.parse(text, day)
    if operation:
        return result("simulate" if operation.simulate else "propose")
    batch = change_intent.changes(text, day)
    if batch:
        return result("simulate" if batch[0] else "propose")
    text = calendar.text
    if (
        (_QUERY_HINT.search(text) and availability_language.has_window(text))
        or _MOVE.match(text)
        or re.match(
            r"^(?:non controllare|do not check|controlla (?:soltanto |solo )?se|check only if)\b",
            text,
            re.I,
        )
    ):
        # This routing hint carries no authority. The owner resolves the read
        # again with its authenticated scope, never an execution grant.
        return NativePlan(partition(turn, Scope()).graph)
    if availability_language.slot_hint(text):
        decision = partition(turn, Scope())
        if decision.graph.parts[0].reason in {
            "access",
            "duration_exceeds_window",
            "missing_time",
            "repeated_time",
        }:
            return NativePlan(decision.graph)
    if availability_language.has_window(text) and any(
        _MISSING[-1].search(segment.text.rstrip(".?!; ")) for segment in calendar.segments
    ):
        decision = partition(turn, Scope())
        if decision.graph.parts[0].reason == "duration":
            return NativePlan(decision.graph)
    return result("dialogue", State.INFORMATION_ONLY)
