"""Immutable turn-local plan. Readiness is semantic, never authority to mutate."""

import re
from contextlib import suppress
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from enum import StrEnum
from graphlib import TopologicalSorter
from itertools import pairwise
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

_GAP = re.compile(r"[^\S\r\n]+")


def compact_spacing(text: str) -> str:
    return _GAP.sub(" ", text)


def source_edges(raw: str, offset: int) -> list[int]:
    """Original character boundary for each compacted character, plus the end."""
    return [offset + m.start() for m in re.finditer(r"[^\S\r\n]+|[\s\S]", raw)] + [
        offset + len(raw)
    ]


class Mode(StrEnum):
    DIRECT = "direct"
    QUOTED = "quoted"
    REPORTED = "reported"
    EXAMPLE = "example"
    EXTERNAL = "external"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True, slots=True)
class Segment:
    ref: str
    start: int
    text: str = field(repr=False)
    mode: Mode
    revision: int


@dataclass(frozen=True, slots=True)
class Intake:
    request: UUID
    owner: UUID
    branch: UUID
    revision: int
    accepted: datetime
    zone: str
    locale: str
    segments: tuple[Segment, ...] = field(repr=False)

    def bind_new_turn(self, branch: UUID, revision: int) -> Intake:
        """Bind the uncommitted input once the owner has locked the conversation."""
        if (
            type(revision) is not int
            or revision < 1
            or type(self.revision) is not int
            or self.revision != 1
            or any(type(s.revision) is not int or s.revision != 1 for s in self.segments)
        ):
            raise ValueError("not_fresh_intake")
        return replace(
            self,
            branch=branch,
            revision=revision,
            segments=tuple(replace(s, revision=revision) for s in self.segments),
        )

    def key(self, source: str, goal: str) -> UUID:
        # A browser request is only unique within its authorized chat.
        return uuid5(self.branch, f"{self.owner}:{self.request}:{source}:{goal}")

    @property
    def text(self) -> str:
        return "".join(s.text for s in self.segments)


_DISCUSS = re.compile(
    r"^(?:spiegami\b|explain\b|traduci\b|translate\b|come (?:si |posso |faccio )|how (?:to |do i |can i )|(?:mostrami|fammi|show me|give me) (?:un esempio|an example|come |how )|ipotizziamo\b|suppose\b|what if\b)",
    re.I,
)
_REPORTED = re.compile(
    r"^(?:(?:\w+ )?(?:ha detto|dice|said|says)|il documento (?:dice|riporta)|the document says)\b",
    re.I,
)


_CITATION = r'(?:«[^»]+»|“[^”]+”|"[^"]+")'
_MEANING = re.compile(
    rf"(?:(?:che )?cosa significa (?:la frase )?{_CITATION}|what does (?:the phrase )?{_CITATION} mean)[?.!]?",
    re.I,
)


def _example(clean: str) -> bool:
    return bool(_DISCUSS.search(clean) or _MEANING.fullmatch(clean))


_NO_LOOKUP_EXAMPLE = re.compile(
    r"^(?:non controllare (?:il calendario|l.agenda)|do not check (?:my |the )?calendar)[.!]\s*(?=mostrami come|show me how)",
    re.I,
)


def discussion(text: str) -> bool:
    """Only explicit discussion can bypass the operational recognizers."""
    clean = compact_spacing(text.strip())
    return bool(
        _example(clean)
        or _REPORTED.search(clean)
        or _NO_LOOKUP_EXAMPLE.match(clean)
        or (len(clean) > 1 and (clean[0], clean[-1]) in {("«", "»"), ("“", "”"), ('"', '"')})
    )


_QUOTES = {"«": "»", "“": "”", '"': '"', "\u2018": "\u2019", "\x60": "\x60"}


def _delimiter(text: str, i: int, end_quote: str) -> str:
    ch = text[i]
    if end_quote:
        return "" if ch == end_quote else end_quote
    if ch == "'" and (not i or text[i - 1].isspace()):
        return "'"
    return _QUOTES.get(ch, "")


def discussion_surface(text: str) -> tuple[str, str]:
    """Hide balanced literals only for detecting independent clause boundaries."""
    text = _NO_LOOKUP_EXAMPLE.sub("", text.strip(), count=1)
    if not any(c in text for c in (*_QUOTES, "'")):
        return text, text
    chunks = []
    end_quote = ""
    start = cursor = 0
    for i in range(len(text)):
        closing = bool(end_quote)
        end_quote = _delimiter(text, i, end_quote)
        if not closing and end_quote:
            start = i
        elif closing and not end_quote:
            chunks.append(text[cursor:start])
            chunks.append(" " * (i + 1 - start))
            cursor = i + 1
    chunks.append(text[cursor:])
    return text, "".join(chunks)


def prepare(
    text: str,
    *,
    request: UUID,
    owner: UUID,
    branch: UUID,
    revision: int,
    accepted: datetime,
    zone: str,
    locale: str,
    external: bool = False,
) -> Intake:
    if (
        type(revision) is not int
        or revision < 1
        or accepted.utcoffset() is None
        or locale not in {"it", "en"}
        or not text.strip()
    ):
        raise ValueError("invalid_turn")
    ZoneInfo(zone)
    # Retain exact Unicode, separators and offsets. A quoted sentence cannot
    # become a new instruction just because it contains a full stop.
    segments: list[Segment] = []
    end_quote = ""
    start = 0
    for i, ch in enumerate(text):
        end_quote = _delimiter(text, i, end_quote)
        last = i + 1 == len(text)
        if not last and (
            end_quote or ch not in ".?!;\n" or (ch == "." and not text[i + 1].isspace())
        ):
            continue
        fragment = text[start : i + 1]
        clean = compact_spacing(fragment.strip())
        mode = Mode.DIRECT
        if external:
            mode = Mode.EXTERNAL
        elif end_quote:
            mode = Mode.UNCERTAIN
        elif _example(clean):
            mode = Mode.EXAMPLE
        elif _REPORTED.search(clean):
            mode = Mode.REPORTED
        elif clean.startswith((*_QUOTES, "'")):
            mode = Mode.QUOTED
        index = len(segments)
        ref = chr(97 + index) if index < 26 else f"s{index + 1}"
        segments.append(Segment(ref, start, fragment, mode, revision))
        start = i + 1
    return Intake(request, owner, branch, revision, accepted, zone, locale, tuple(segments))


def accepted_at(turn: Intake, now: datetime) -> bool:
    """Compare instants, including both occurrences of an ambiguous local hour."""
    return (
        turn.accepted.utcoffset() is not None
        and now.utcoffset() is not None
        and turn.accepted.astimezone(UTC) == now.astimezone(UTC)
    )


def direct_metadata(turn: Intake) -> bool:
    """Check original or masked coordinates before comparing dataclasses.

    Python equality alone accepts strings for string enums and booleans for offsets.
    """
    return (
        all(isinstance(v, UUID) for v in (turn.request, turn.owner, turn.branch))
        and type(turn.revision) is int
        and turn.revision > 0
        and turn.accepted.utcoffset() is not None
        and bool(turn.segments)
        and all(
            s.mode is Mode.DIRECT
            and type(s.start) is int
            and type(s.revision) is int
            and s.revision == turn.revision
            for s in turn.segments
        )
    )


def matches_direct(actual: Intake, expected: Intake) -> bool:
    """Compare with a freshly reconstructed source, allowing UTC storage."""
    if not direct_metadata(actual) or not accepted_at(actual, expected.accepted):
        return False
    if actual.accepted is not expected.accepted:
        actual = replace(actual, accepted=expected.accepted)
    return actual == expected


def direct_source(turn: Intake) -> bool:
    """Rebuild the original split before trusting positions, modes or identities."""
    if not direct_metadata(turn):
        return False
    try:
        return (
            prepare(
                turn.text,
                request=turn.request,
                owner=turn.owner,
                branch=turn.branch,
                revision=turn.revision,
                accepted=turn.accepted,
                zone=turn.zone,
                locale=turn.locale,
            )
            == turn
        )
    except ValueError, KeyError:
        return False


class State(StrEnum):
    READY = "READY"
    NEEDS_INPUT = "NEEDS_INPUT"
    BLOCKED = "BLOCKED"
    UNSUPPORTED = "UNSUPPORTED"
    SUPERSEDED = "SUPERSEDED"
    INFORMATION_ONLY = "INFORMATION_ONLY"


class Relation(StrEnum):
    REQUIRES = "requires"
    WHEN = "when"
    EXCLUDES = "excludes"
    TOGETHER = "together"
    LIMITS = "limits"
    REVISES = "revises"


@dataclass(frozen=True, slots=True)
class Part:
    ref: UUID
    sources: tuple[str, ...]
    goal: str
    state: State
    reason: str
    revision: int
    constraints: frozenset[str] = frozenset()


@dataclass(frozen=True, slots=True)
class Link:
    source: UUID
    target: UUID
    kind: Relation
    predicate: str | None = None


@dataclass(frozen=True, slots=True)
class ClauseGraph:
    intake: Intake
    parts: tuple[Part, ...]
    links: tuple[Link, ...] = ()

    def __post_init__(self) -> None:
        ids = {p.ref for p in self.parts}
        refs = {s.ref: s.revision for s in self.intake.segments}
        if (
            type(self.intake.revision) is not int
            or len(refs) != len(self.intake.segments)
            or any(
                not s.ref
                or type(s.revision) is not int
                or s.revision < 1
                or not isinstance(s.mode, Mode)
                for s in self.intake.segments
            )
            or len(ids) != len(self.parts)
            or not ids
            or any(
                not p.sources
                or len(set(p.sources)) != len(p.sources)
                or type(p.revision) is not int
                or not set(p.sources) <= refs.keys()
                # A stale reply can still be accounted for as unresolved.
                # It cannot establish the basis for earlier executable work.
                or (
                    p.state is not State.NEEDS_INPUT
                    and any(refs[s] > p.revision for s in p.sources)
                )
                or not 1 <= p.revision <= self.intake.revision
                or not isinstance(p.state, State)
                for p in self.parts
            )
            or {s for p in self.parts for s in p.sources} != refs.keys()
        ):
            raise ValueError("invalid_coverage")
        if len(set(self.links)) != len(self.links) or any(
            link.source not in ids
            or link.target not in ids
            or link.source == link.target
            or not isinstance(link.kind, Relation)
            or (
                (not isinstance(link.predicate, str) or not link.predicate.strip())
                if link.kind is Relation.WHEN
                else link.predicate is not None
            )
            for link in self.links
        ):
            raise ValueError("invalid_link")

    def affected(self, changed: frozenset[UUID]) -> frozenset[UUID]:
        if not changed or not changed <= {p.ref for p in self.parts}:
            raise ValueError("invalid_delta")
        # Historical links never make old work depend on a new revision.
        adjacent: dict[UUID, list[UUID]] = {}
        for edge in self.links:
            if edge.kind is Relation.REVISES:
                continue
            adjacent.setdefault(edge.source, []).append(edge.target)
            if edge.kind in (Relation.TOGETHER, Relation.EXCLUDES):
                adjacent.setdefault(edge.target, []).append(edge.source)
        affected = set(changed)
        pending = list(changed)
        while pending:
            for target in adjacent.get(pending.pop(), ()):
                if target not in affected:
                    affected.add(target)
                    pending.append(target)
        return frozenset(affected)

    def _groups(self) -> tuple[dict[UUID, UUID], dict[UUID, set[UUID]]]:
        # Merge smaller sets into larger ones. The first member in the
        # original plan still determines each group's scheduling order.
        group = {p.ref: p.ref for p in self.parts}
        members = {k: {k} for k in group}
        for link in self.links:
            if link.kind is not Relation.TOGETHER:
                continue
            a, b = group[link.source], group[link.target]
            if a == b:
                continue
            if len(members[a]) < len(members[b]):
                a, b = b, a
            moved = members.pop(b)
            members[a].update(moved)
            for ref in moved:
                group[ref] = a
        return group, members

    def ordered(
        self, *, atomic: frozenset[frozenset[UUID]] = frozenset()
    ) -> tuple[tuple[UUID, ...], ...]:
        """Contract atomic groups, checking dependencies inside as well as across groups.
        Only independently schedulable components survive a cycle.
        """
        group, members = self._groups()
        inner: TopologicalSorter[UUID] = TopologicalSorter()
        outer: TopologicalSorter[UUID] = TopologicalSorter()
        blocked = {
            k for k, refs in members.items() if len(refs) > 1 and frozenset(refs) not in atomic
        }
        for part in self.parts:
            inner.add(part.ref)
            outer.add(group[part.ref])
            if part.state not in (State.READY, State.INFORMATION_ONLY):
                blocked.add(group[part.ref])
        dependents: dict[UUID, set[UUID]] = {}
        for edge in self.links:
            a, b = group[edge.source], group[edge.target]
            if edge.kind is Relation.EXCLUDES:
                blocked.update((a, b))
            if edge.kind in (Relation.REQUIRES, Relation.WHEN):
                inner.add(edge.target, edge.source)
                if a != b:
                    outer.add(b, a)
            if a != b and edge.kind in (Relation.REQUIRES, Relation.WHEN, Relation.LIMITS):
                dependents.setdefault(a, set()).add(b)
        # A cycle inside a group is invisible after contraction. Conversely,
        # contracting distant nodes can create a new outer cycle.
        ordered: dict[UUID, list[UUID]] = {}
        for ref in _acyclic(inner):
            ordered.setdefault(group[ref], []).append(ref)
        sequence = _acyclic(outer)
        blocked.update(members.keys() - set(sequence))
        blocked.update(k for k in sequence if len(ordered.get(k, ())) != len(members[k]))
        # A constraint is not an executable prerequisite. Its loss can still
        # disable an earlier group, so propagate after detecting both cycles.
        pending = list(blocked)
        while pending:
            for target in dependents.get(pending.pop(), ()):
                if target not in blocked:
                    blocked.add(target)
                    pending.append(target)
        return tuple(tuple(ordered[key]) for key in sequence if key not in blocked)


def _acyclic[T](graph: TopologicalSorter[T]) -> list[T]:
    from graphlib import CycleError

    # graphlib still exposes exactly the independent acyclic frontiers.
    with suppress(CycleError):
        graph.prepare()
    ordered: list[T] = []
    while graph.is_active():
        batch = graph.get_ready()
        ordered.extend(batch)
        graph.done(*batch)
    return ordered


class RevisionState(StrEnum):
    UPDATED = "updated"
    CONFLICT = "conflict"
    RECONCILE = "reconcile"
    TERMINAL = "terminal"
    NEEDS_INPUT = "needs_input"


@dataclass(frozen=True, slots=True)
class Revision:
    state: RevisionState
    graph: ClauseGraph
    invalidated: frozenset[UUID] = frozenset()
    repeat: tuple[UUID, ...] = ()


def revise(
    previous: ClauseGraph,
    changed: frozenset[UUID],
    expected_revision: int,
    *,
    uncertain: frozenset[UUID] = frozenset(),
    terminal: frozenset[UUID] = frozenset(),
) -> Revision:
    if type(expected_revision) is not int or expected_revision != previous.intake.revision:
        return Revision(RevisionState.CONFLICT, previous)
    if not changed:
        return Revision(RevisionState.NEEDS_INPUT, previous)
    affected = previous.affected(changed)
    if affected & uncertain:
        return Revision(RevisionState.RECONCILE, previous, affected)
    # Invalidating a prerequisite is not authority to reopen a withdrawn,
    # denied or unsupported dependent. Keep its original revision and reason.
    closed = {
        p.ref
        for p in previous.parts
        if p.state in (State.SUPERSEDED, State.BLOCKED, State.UNSUPPORTED)
    }
    if affected & terminal or changed & closed:
        return Revision(RevisionState.TERMINAL, previous, affected)
    revision = expected_revision + 1
    parts = tuple(
        replace(p, revision=revision, state=State.NEEDS_INPUT, reason="basis_changed")
        if p.ref in affected and p.ref not in closed
        else p
        for p in previous.parts
    )
    return Revision(
        RevisionState.UPDATED,
        replace(previous, parts=parts, intake=replace(previous.intake, revision=revision)),
        affected,
    )


@dataclass(frozen=True, slots=True)
class PresentedView:
    session: UUID
    branch: UUID
    audience: UUID
    surface: UUID
    work: UUID
    page: UUID
    revision: int
    basis: UUID
    expires: datetime
    options: tuple[UUID, ...]

    def __post_init__(self) -> None:
        # Expiry participates in equality and hashing. Two occurrences of
        # one local clock time must never share authority.
        if self.expires.utcoffset() is not None:
            object.__setattr__(self, "expires", self.expires.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class DisplayAck:
    view: PresentedView
    displayed: tuple[UUID, ...]


class PlaybackStage(StrEnum):
    TRANSMITTED = "transmitted"
    PLAYED = "played"
    INTERRUPTED = "interrupted"


@dataclass(frozen=True, slots=True)
class PlaybackPlan:
    """Trusted render of one view. Each replay receives a fresh attempt ID."""

    view: PresentedView
    content: UUID
    attempt: UUID
    option_ends_ms: tuple[int, ...]
    duration_ms: int

    def __post_init__(self) -> None:
        ends = self.option_ends_ms
        if (
            not ends
            or len(ends) != len(self.view.options)
            or type(self.duration_ms) is not int
            or any(type(end) is not int or end < 1 for end in ends)
            or any(a >= b for a, b in pairwise(ends))
            or ends[-1] > self.duration_ms
        ):
            raise ValueError("invalid_playback_timing")


@dataclass(frozen=True, slots=True)
class PlaybackReceipt:
    """One channel event. Only an actually played interval can advance exposure."""

    content: UUID
    attempt: UUID
    stage: PlaybackStage
    start_ms: int
    end_ms: int | None


@dataclass(frozen=True, slots=True)
class SpokenReply:
    """Turn-local evidence, separate from screen receipts and from approval."""

    plan: PlaybackPlan
    receipts: tuple[PlaybackReceipt, ...]
    final_transcript: bool

    def _played_prefix(self) -> int:
        through = 0
        for event in self.receipts:
            if event.content != self.plan.content or event.attempt != self.plan.attempt:
                return 0
            if event.stage is PlaybackStage.TRANSMITTED:
                continue
            if (
                (
                    event.stage is not PlaybackStage.PLAYED
                    and event.stage is not PlaybackStage.INTERRUPTED
                )
                or type(event.start_ms) is not int
                or type(event.end_ms) is not int
                or not 0 <= event.start_ms <= through
                or not event.start_ms <= event.end_ms <= self.plan.duration_ms
            ):
                return 0
            if event.stage is PlaybackStage.INTERRUPTED:
                # The stop is terminal, even if a buffered completion arrives later.
                return event.end_ms
            through = max(through, event.end_ms)
        return through

    def played_options(self) -> tuple[UUID, ...]:
        through = self._played_prefix()
        count = sum(end <= through for end in self.plan.option_ends_ms)
        return self.plan.view.options[:count]


class ReferenceState(StrEnum):
    RESOLVED = "resolved"
    AMBIGUOUS = "ambiguous_target"
    UNPROVEN = "unproven_order"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class Reference:
    state: ReferenceState
    option: UUID | None = None
    repeat: tuple[UUID, ...] = ()


def resolve_reference(
    current: PresentedView,
    acks: tuple[DisplayAck, ...] | SpokenReply,
    position: int,
    now: datetime,
    *,
    permitted: frozenset[UUID],
    explicit: tuple[PresentedView, ...] = (),
) -> Reference:
    """Resolve identity in an authorized original view, never transfer approval.

    Explicit references are server-resolved replies or citations. A different
    ambient page cannot override them, but two conflicting explicit ones fail.
    """
    unknown = Reference(ReferenceState.UNPROVEN)
    if (
        type(position) is not int
        or position < 1
        or type(current.revision) is not int
        or current.revision < 1
        or now.utcoffset() is None
        or current.expires.utcoffset() is None
        or now >= current.expires
        or len(set(current.options)) != len(current.options)
    ):
        return unknown
    if explicit:
        if any(type(view.revision) is not int for view in explicit):
            return unknown
        if len(set(explicit)) != 1:
            return Reference(ReferenceState.AMBIGUOUS)
        if explicit[0] != current:
            return unknown
    if isinstance(acks, SpokenReply):
        if (
            type(acks.plan.view.revision) is not int
            or acks.plan.view != current
            or acks.final_transcript is not True
        ):
            return unknown
        played = acks.played_options()
        if position > len(played):
            return Reference(
                ReferenceState.UNPROVEN,
                repeat=tuple(option for option in current.options if option in permitted),
            )
        acks = (DisplayAck(current, played),)
    context = (current.session, current.branch, current.audience)
    candidates = {
        a
        for a in acks
        if (a.view.session, a.view.branch, a.view.audience) == context
        and type(a.view.revision) is int
        and a.view.expires.utcoffset() is not None
        and now < a.view.expires
    }
    if explicit:
        candidates = {a for a in candidates if a.view == current}
    if len({a.view for a in candidates}) > 1:
        return Reference(ReferenceState.AMBIGUOUS)
    if len(candidates) != 1:
        return unknown
    ack = candidates.pop()
    shown = ack.displayed
    displayed = frozenset(shown)
    if (
        ack.view != current
        or tuple(k for k in current.options if k in displayed) != shown
        or position > len(shown)
    ):
        return unknown
    option = shown[position - 1]
    if option not in permitted:
        return Reference(ReferenceState.UNAVAILABLE)
    return Reference(ReferenceState.RESOLVED, option)


def ordinal(
    current: PresentedView,
    acks: tuple[DisplayAck, ...],
    position: int,
    now: datetime,
    *,
    permitted: frozenset[UUID],
) -> UUID | None:
    """A missing or ambiguous identity never grants authority."""
    return resolve_reference(current, acks, position, now, permitted=permitted).option


@dataclass(frozen=True, slots=True)
class Selection:
    """Instance-local delta to re-evaluate. Never an executable selection."""

    part: UUID
    option: UUID
    basis: UUID
    day: date | None
    minutes: int | None


def revisit(
    previous: ClauseGraph,
    target: UUID,
    expected_revision: int,
    current: PresentedView,
    acks: tuple[DisplayAck, ...] | SpokenReply,
    position: int,
    now: datetime,
    *,
    permitted: frozenset[UUID],
    day: date | None = None,
    minutes: int | None = None,
    explicit: tuple[PresentedView, ...] = (),
    uncertain: frozenset[UUID] = frozenset(),
    terminal: frozenset[UUID] = frozenset(),
) -> tuple[Revision, Selection | None]:
    """Resolve a displayed option on the authorized work, then invalidate its closure."""
    turn = previous.intake
    if type(expected_revision) is not int or expected_revision != turn.revision:
        return Revision(RevisionState.CONFLICT, previous), None
    part = next((p for p in previous.parts if p.ref == target), None)
    if (
        part is None
        or part.state in (State.SUPERSEDED, State.UNSUPPORTED, State.BLOCKED)
        or (current.work, current.branch, current.audience, current.revision)
        != (turn.request, turn.branch, turn.owner, part.revision)
        or (minutes is not None and (type(minutes) is not int or minutes <= 0))
        or (day is not None and type(day) is not date)
    ):
        return Revision(RevisionState.NEEDS_INPUT, previous), None
    reference = resolve_reference(
        current, acks, position, now, permitted=permitted, explicit=explicit
    )
    choice = reference.option
    if choice is None:
        return Revision(RevisionState.NEEDS_INPUT, previous, repeat=reference.repeat), None
    change = revise(
        previous, frozenset({target}), expected_revision, uncertain=uncertain, terminal=terminal
    )
    if change.state is not RevisionState.UPDATED:
        return change, None
    return change, Selection(target, choice, current.basis, day, minutes)
