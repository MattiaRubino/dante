"""P2 projections. Retain the source locally and expose only a closed vocabulary.

An interpretation can only link existing constituents. No free string supplied
by the interpreter is ever used to construct a domain request.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from uuid import UUID

from ..contracts.bounded_json import Bounds
from . import availability_language, preference_parts, timeline_intent
from . import turn_policy as native
from .interpretation import (
    Answer,
    Candidate,
    Limits,
    MaskedIntake,
    ProposalError,
    Terminal,
    View,
    interpret,
    prepare_view,
)
from .interpretation_profiles import Profile
from .turn_graph import (
    Intake,
    Mode,
    Segment,
    compact_spacing,
    direct_source,
    matches_direct,
    prepare,
    source_edges,
)

_LIMITS = Limits(Bounds(8192, 6, 400, 5), 40, 180, 12000, 19968, 1536, 100, 45000, 100_000_000)


@dataclass(frozen=True, slots=True, repr=False)
class Piece:
    role: str
    scope: str
    start: int
    literal: str
    public: str


@dataclass(frozen=True, slots=True, repr=False)
class Projection:
    turn: Intake
    profile: Profile
    pieces: tuple[Piece, ...]
    canonical: str

    def current(self) -> bool:
        return (
            isinstance(self.profile, Profile)
            and all(type(piece.start) is int for piece in self.pieces)
            and build(self.turn) == self
        )

    def native_intake(self) -> Intake:
        return _rebuild(self.turn, self.canonical, self.turn.revision)

    def masked(self) -> MaskedIntake:
        return MaskedIntake.from_source(
            self.turn,
            segments=tuple(
                Segment(
                    chr(97 + i) if i < 26 else f"s{i + 1}",
                    p.start,
                    p.public,
                    Mode.DIRECT,
                    self.turn.revision,
                )
                for i, p in enumerate(self.pieces)
            ),
        )

    def payload(self, digest: str) -> str:
        return self.expose(self.turn.request, digest)[0]

    def expose(self, attempt: UUID, digest: str) -> tuple[str, View]:
        if not self.current():
            raise ProposalError("stale")
        view = prepare_view(
            self.masked(),
            self.profile,
            attempt,
            _LIMITS,
            allowed=True,
            composition=digest,
        )
        wire = json.loads(view.wire)
        payload = json.dumps(
            {"profile": self.profile, "segments": wire["segments"]},
            ensure_ascii=False,
            separators=(",", ":"),
        )

        return payload, view

    def verify(self, attempt: UUID, digest: str, body: str, elapsed: int) -> Verified:
        """Offline contract checks have no transport handoff."""
        _, view = self.expose(attempt, digest)
        return self.received(view, attempt, digest, body, elapsed)

    def received(self, view: View, attempt: UUID, digest: str, body: str, elapsed: int) -> Verified:
        if (
            view.binding.attempt != attempt
            or view.binding.profile is not self.profile
            or view.limits != _LIMITS
        ):
            raise ProposalError("stale")
        current = self.masked()
        candidate = interpret(
            view,
            Answer(view.binding, Terminal.COMPLETE, body.encode()),
            current=current,
            allowed=True,
            elapsed_ms=elapsed,
            composition=digest,
        )
        evidence = Verified(self, attempt, digest, candidate)
        evidence.require_coverage()
        return evidence


@dataclass(frozen=True, slots=True, repr=False)
class Verified:
    projection: Projection
    attempt: UUID
    digest: str
    candidate: Candidate

    def require_coverage(self) -> None:
        p = self.projection
        c = self.candidate
        if (
            not p.current()
            or c.profile is not p.profile
            or not isinstance(c.intake, MaskedIntake)
            or type(c.intake.source_digest) is not bytes
            or not matches_direct(c.intake, p.masked())
        ):
            raise ProposalError("stale")
        expected = tuple(zip(c.intake.segments, p.pieces, strict=True))
        # A missing, independently delimited preview can only narrow authority.
        if p.profile is Profile.MOVE and len(c.anchors) + 1 == len(expected):
            expected = tuple((s, x) for s, x in expected if x.role != "preview_only")
        if len(expected) != len(c.anchors):
            raise ProposalError("cardinality")
        # Model-local labels are opaque. Resolve them by the exact original
        # segment groups, independent of claim, anchor or link order.
        labels: dict[str, str] = {}
        for a, (s, x) in zip(c.anchors, expected, strict=True):
            if type(a.start) is not int or (a.segment, a.start, a.quote, a.role) != (
                s.ref,
                x.start,
                x.public,
                x.role,
            ):
                raise ProposalError("semantic_coverage")
            if p.profile is Profile.MEMORY:
                if labels.setdefault(x.scope, a.scope) != a.scope:
                    raise ProposalError("semantic_coverage")
            elif a.scope != x.scope:
                raise ProposalError("semantic_coverage")
        # A directive binds only its own claim, never a linked exception.
        acts = {
            x.scope: "correct"
            if preference_parts.is_revision(x.scope)
            or x.literal.casefold() in {"correggi", "aggiorna", "update"}
            else "remember"
            for x in p.pieces
            if x.role == "directive"
        }
        if (
            len(c.claims) != len(labels)
            or set(c.claims)
            != {
                (label, "preference", acts.get(scope, "declare")) for scope, label in labels.items()
            }
            or len(set(labels.values())) != len(labels)
        ):
            raise ProposalError("claim")
        links = {
            (label, labels["base"], "exception_to" if scope == "weekly" else "corrects")
            for scope, label in labels.items()
            if scope == "weekly" or preference_parts.is_revision(scope)
        }
        if len(c.relations) != len(links) or set(c.relations) != links:
            raise ProposalError("relation")

    def for_owner(self, source: Intake) -> Intake:
        self.require_coverage()
        p = self.projection
        if not matches_direct(source, _rebuild(p.turn, p.turn.text, p.turn.revision + 1)):
            raise ProposalError("stale")
        return _rebuild(source, p.canonical, source.revision)


def _rebuild(t: Intake, text: str, revision: int) -> Intake:
    return prepare(
        text,
        request=t.request,
        owner=t.owner,
        branch=t.branch,
        revision=revision,
        accepted=t.accepted,
        zone=t.zone,
        locale=t.locale,
    )


# Consume the whole utterance. Only vocabulary from these closed productions
# may be retained verbatim. Values, titles, dates and clocks stay local.
_NAME = r"[\w][\w '\u2019-]{0,159}?"
_CLOCK = native._CLOCK
_REQUEST = availability_language.REQUEST_PREFIX
_INTERROGATIVE = availability_language.INTERROGATIVE
_QUERY = tuple(
    re.compile(rf"(?:{block})(?=$|[, ])", re.I)
    for block in (
        availability_language.SPOKEN_REQUEST,
        native._DAY,
        *availability_language.WINDOWS,
        *availability_language.LENGTHS,
    )
)
_QUESTIONS = (_INTERROGATIVE, *_QUERY)
_MOVE_VERB = r"(?:(?:mi )?(?:sposti|riprogrammi)|sposta(?:re|rmi|mi)?|move|reschedule|riprogramma(?:re|rmi|mi)?)"
_VERB = rf"(?P<move>{_REQUEST}{_MOVE_VERB})"
_ONLY = r"(?P<one_occurrence>solo|soltanto|only|just)"
_ACTION = rf"{_VERB} {_ONLY}"
_TARGET = rf"(?P<target>{_NAME} (?:del|il|on) (?:\d{{4}}-\d\d-\d\d|oggi|domani|today|tomorrow))"
_DESTINATION = rf"(?P<new_start>(?:alle|to|at) {_CLOCK})"
_FREE = re.compile(r"(?P<only_if_free>se c[\u2019']è ancora spazio|if (?:still )?free)", re.I)
_MOVE_HINT = re.compile(rf"(?<!\w){_ACTION}\b", re.I)
# Outside the single-occurrence profile a rescheduling request can still
# contain private material. A bare verb or noun is insufficient.
_RESCHEDULE = re.compile(
    rf"(?:^|,\s*|\b(?:please|can you|would you|could you|puoi|potresti|riesci a|need to|want to|devo|vorrei|then|poi|today|tomorrow|oggi|domani) ){_REQUEST}{_MOVE_VERB}\b",
    re.I,
)
_PLACEMENT = re.compile(
    r"\b(?:oggi|domani|today|tomorrow|[0-9]{4}-[0-9]{2}-[0-9]{2}|"
    r"(?:alle|dalle|at|from|to) [0-9]{1,2}|occorrenza|occurrence|routine|ricorrenza|series|serie|appuntamento|appointment)\b",
    re.I,
)
# Destination may precede, interrupt or follow the request. Keep the
# exclusive qualifier attached to the full dated subject in every order.
_MOVE_FORMS = tuple(
    re.compile(rf"{expression}(?:,? {_FREE.pattern})?", re.I)
    for expression in (
        rf"{_ACTION} {_TARGET} {_DESTINATION}",
        rf"{_DESTINATION},? {_ACTION} {_TARGET}",
        rf"{_VERB} {_DESTINATION},? {_ONLY} {_TARGET}",
    )
)


def _move_request(text: str) -> re.Match[str] | None:
    return next((m for pattern in _MOVE_FORMS if (m := pattern.fullmatch(text))), None)


# Permission to publish or monitor requires its antecedent in source order.
_GUARDS = (
    *(
        (rule, Profile.AVAILABILITY, "both" if rule is native._BAN else "watch")
        for rule in native._AVAILABILITY_GUARDS
    ),
    (native._SERIES, Profile.MOVE, "change"),
    (native._PREVIEW, Profile.MOVE, "change"),
    (_FREE, Profile.MOVE, "change"),
    (native._FOLLOW, Profile.MOVE, "followup"),
)
_GUARD_ROLES = {rule: (kind, scope) for rule, kind, scope in _GUARDS}
_GUARD_PATTERNS = tuple(_GUARD_ROLES)


_MASK = {
    "unresolved": "[unclear monitoring]",
    "day": "[day]",
    "duration": "[amount] minutes",
    "period": "[time of day]",
    "validity": "[temporary validity]",
    "window_start": "from [time]",
    "window_end": "until [time]",
    "new_start": "to [time]",
    "before": "before [time]",
    "target": "[activity]",
}


def _pieces(m: re.Match[str], start: int, scope: str) -> list[Piece]:
    return [
        Piece(
            k,
            scope,
            start + m.start(k),
            v,
            _MASK.get(k, v),
        )
        for k, v in m.groupdict().items()
        if v is not None
    ]


def _question(
    text: str, start: int, *, interrogative: bool, it: bool
) -> tuple[list[Piece], str] | None:
    roles = native._query(text, "a", start, blocks=_QUERY)
    if roles is None and interrogative:
        roles = native._query(text, "a", start, blocks=_QUESTIONS)
    if not roles or not {"duration", "continuous"} <= roles.keys():
        return None
    length = availability_language.minutes(roles["duration"].quote, roles["continuous"].quote)
    if length <= 0:
        return None
    try:
        begin, end = availability_language.window_clocks(
            roles["window_start"].quote, roles["window_end"].quote
        )
    except ValueError:
        return None
    pieces = []
    for x in sorted(roles.values(), key=lambda x: x.start):
        public = _MASK.get(x.role, x.quote)
        if x.role == "ask" and interrogative and _INTERROGATIVE.fullmatch(x.quote):
            # The verb by itself is ambiguous after segmentation. The question
            # belongs to this source segment only, never to a later sentence.
            public = f"[question] {x.quote} ...?"
        elif x.role == "continuous" and x.quote.lower().endswith((" hour", " hours")):
            # The masked amount is already expressed in minutes.
            public = x.quote.split()[0]
        pieces.append(Piece(x.role, x.scope, x.start, x.quote, public))
    day = roles["day"].quote
    canonical = (
        f"Controlla se {day} tra le {begin} e le {end} ho {length} minuti consecutivi"
        if it
        else f"Check if I have {length} consecutive minutes between {begin} and {end} {day}"
    )
    return pieces, canonical


def _preference(
    text: str, start: int, tail: list[Segment], it: bool
) -> tuple[list[Piece], str] | None:
    secondary = None
    if tail:
        # Keep punctuation and original offsets between independent revisions.
        raw = "".join(segment.text for segment in tail)
        clause = raw.strip(" \t\r\n.!;")
        if not clause:
            return None
        secondary = clause, tail[0].start + raw.find(clause)
    parsed = preference_parts.preference(text, start, secondary, it)
    if not parsed:
        return None
    fields, canonical = parsed
    pieces = []
    for field in fields:
        role = field.role
        if role == "directive" and preference_parts.is_revision(field.scope):
            public = "[correction]"
        elif role == "validity" and field.scope == "base":
            public = "[validity]"
        elif role in {"directive", "attitude"}:
            public = " ".join(field.literal.split())
        else:
            public = _MASK[role]
        pieces.append(Piece(role, field.scope, field.start, field.literal, public))
    return pieces, canonical


_COMPARE = re.compile(
    r"^(?:per favore[, ]+|please )?(?:confronta(?:mi)?|paragona|metti a confronto|"
    r"puoi confrontare|potresti confrontare|compare|contrast|weigh|(?:can|could) you compare)\b",
    re.I,
)
_GIVEN_WINDOWS = tuple(
    re.compile(rf"ho (?:solo|soltanto|esclusivamente|unicamente) (?:{pattern})\b", re.I)
    for pattern in availability_language.WINDOWS
)


def restricted(t: Intake) -> bool:
    """An incomplete structured request must not fall through to a raw dialogue.

    These are negative routing hints only. They neither select an operation nor
    authorize the partial reading of a condition.
    """
    if preference_parts.list_reference(t.text.strip()):
        return False
    direct = [compact_spacing(s.text.strip()) for s in t.segments if s.mode is Mode.DIRECT]
    if any(_MOVE_HINT.search(text) or preference_parts.restricted(text) for text in direct):
        return True
    if preference_parts.fragmented(direct):
        return True
    if any(_RESCHEDULE.search(text) for text in direct) and any(
        _PLACEMENT.search(text) for text in direct
    ):
        return True
    if availability_language.indirect_request(direct):
        return True
    # Only an actual request can combine a lone clock with another clause.
    # A supplied time constraint in a comparison is not itself a lookup.
    # Every other potential request, even on a separate segment, still counts.
    request = False
    auxiliary = False
    constraints: list[str] = []
    supplied = False
    for text in direct:
        body = text.rstrip(".?!;")
        if _QUERY[0].search(body) or native._QUERY_HINT.search(body):
            request = True
            break
        start = 0
        for match in _INTERROGATIVE.finditer(body):
            if text.endswith("?") or availability_language.INVERTED_HINT.match(body, match.start()):
                request = True
                break
            for pattern in _GIVEN_WINDOWS:
                window = pattern.match(body, match.start())
                if window:
                    supplied = True
                    constraints.append(body[start : match.start()])
                    start = window.end()
                    break
            else:
                auxiliary = True
        if request:
            break
        constraints.append(body[start:])
    if not (request or auxiliary or supplied):
        return False
    if supplied and not (request or auxiliary) and any(_COMPARE.match(t) for t in direct):
        return any(
            availability_language.availability_hint(text, assertion=True) for text in direct
        ) or any(availability_language.possible_window(part) for part in constraints)
    return any(
        availability_language.availability_hint(text, assertion=not request)
        or availability_language.has_window(text)
        for text in direct
    )


def _calendar(t: Intake) -> tuple[Profile, list[Piece], str] | None:
    """Consume one request and independently delimited guards, without moving evidence."""
    pieces: list[Piece] = []
    profile = None
    required = None
    suffix = []
    condition = ""
    watch_seen = False
    canonical = ""
    surface = native.calendar_surface(t)
    questions = {s.ref for s in t.segments if s.text.rstrip().endswith("?")}
    for ref, start, core, guard in native.calendar_clauses(surface, _GUARD_PATTERNS):
        if guard:
            pattern = guard.re
            kind, scope = _GUARD_ROLES[pattern]
            if (required or profile or kind) != kind:
                return None
            if scope in {"watch", "followup"} and not profile:
                return None
            required = kind
            if scope == "watch":
                if (pattern is native._CANCEL) != watch_seen:
                    return None
                watch_seen = True
            if pattern is native._CANCEL:
                pieces.append(Piece("other", scope, start, core, "[withdraw monitoring]"))
            elif pattern in (native._OTHER_CONDITION, native._UNRESOLVED_WATCH):
                pieces.append(Piece("unresolved", scope, start, core, _MASK["unresolved"]))
            else:
                pieces.extend(_pieces(guard, start - guard.start(), scope))
            if pattern is _FREE:
                condition = " " + core
            else:
                suffix.append(core)
            continue
        if profile:
            return None
        if query := _question(core, start, interrogative=ref in questions, it=t.locale == "it"):
            profile = Profile.AVAILABILITY
            fields, canonical = query
            pieces.extend(fields)
        elif move := _move_request(core):
            if native.instance_request(t):
                return None
            profile = Profile.MOVE
            pieces.extend(_pieces(move, start, "change"))
            canonical = (
                ("Sposta solo " if t.locale == "it" else "Move only ")
                + move["target"]
                + " "
                + move["new_start"]
            )
            if move["only_if_free"]:
                condition = " " + move["only_if_free"]
        else:
            return None
        if required and required != profile:
            return None
    if not profile:
        return None
    if surface is not t:
        raw = t.text
        edges = source_edges(raw, 0)
        pieces = [
            replace(
                piece,
                start=edges[piece.start],
                literal=raw[edges[piece.start] : edges[piece.start + len(piece.literal)]],
            )
            for piece in pieces
        ]
    pieces.sort(key=lambda item: item.start)
    return profile, pieces, ". ".join([canonical + condition, *suffix])


def build(t: Intake) -> Projection | None:
    if not direct_source(t):
        return None
    first, *tail = t.segments
    text = first.text.strip(" \t\r\n.?!;")
    start = first.start + first.text.find(text)
    it = t.locale == "it"
    if calendar := _calendar(t):
        profile, pieces, canonical = calendar
    elif "?" not in t.text and (pref := _preference(text, start, tail, it)):
        profile = Profile.MEMORY
        pieces, canonical = pref
    else:
        return None
    if any(t.text[x.start : x.start + len(x.literal)] != x.literal for x in pieces):
        return None
    # C07-03 permits repeated prohibitions. Each occurrence still needs
    # its own segment and quote. No other duplicate can be silently merged.
    unique = [(x.scope, x.role) for x in pieces if x.role != "forbid_move"]
    if len(set(unique)) != len(unique) or len(pieces) > _LIMITS.parts:
        return None
    if profile is Profile.MOVE and not native.instance_request(_rebuild(t, canonical, t.revision)):
        return None
    return Projection(t, profile, tuple(pieces), canonical)


@dataclass(frozen=True, slots=True)
class HomeRoute:
    """Disposition only. The gateway still verifies the exact authorized profile."""

    route: str
    projection: Projection | None = None
    local_schedule_gap: bool = False
    allow_title: bool = False


def home_route(
    plan: native.NativePlan[object],
    route: str,
    *,
    current: bool,
    contextual: bool,
    writing: bool,
    agenda_only: bool,
    memory_excluded: bool,
    personal_hint: Callable[[Intake], bool],
    native_personal: Callable[[], bool],
) -> HomeRoute:
    """One eligibility check for masked interpretations and title extraction."""
    if route not in {"dialogue", "move", "availability", "clarify", "propose"}:
        return HomeRoute(route)
    t = plan.graph.intake
    eligible = current and not contextual and not agenda_only and not writing
    open_scope = plan.permits_interpretation(route)
    # Native occurrences already took precedence in _calendar. A generic
    # proposal must not swallow a single-occurrence qualifier as a title.
    if (
        eligible
        and open_scope
        and (candidate := build(t))
        and (route != "propose" or candidate.profile is Profile.MOVE)
    ):
        if memory_excluded and candidate.profile is Profile.MEMORY:
            return HomeRoute("silent")
        return HomeRoute("interpret", candidate)
    if route != "dialogue":
        return HomeRoute(route)
    if not open_scope:
        return HomeRoute("clarify")
    if restricted(t) or personal_hint(t):
        # A reply, edit or presentation can restrict disclosure. It can never
        # supply a missing subject or grant permission to disclose a new turn.
        if contextual or not current or not native_personal():
            gap = (
                eligible
                and timeline_intent.incomplete(t.text, clock_hint=True)
                and direct_source(t)
            )
            return HomeRoute("clarify", local_schedule_gap=gap)
        return HomeRoute(route)
    return HomeRoute(route, allow_title=eligible and direct_source(t))
