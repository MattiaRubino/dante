"""Bounded partitions of independent calendar and personal directives (G06).

Only propose source spans here. Each domain must still accept every part and
the assembled batch before the chat may use either projection.
"""

import re
from dataclasses import dataclass
from datetime import date

from . import change_intent, timeline_intent
from .preference_language import ADDITIVE, PREFERENCE_HINT, indirect_subject
from .turn_graph import ClauseGraph, Intake, Link, Part, Relation, State, direct_source

REMEMBER = re.compile(r"\b(?:ricorda(?:ti)?|remember)\b", re.I)
SEPARATOR = re.compile(rf"(?:[.;,]|\r?\n)\s*(?:{ADDITIVE})?|(?<!\S){ADDITIVE}", re.I)


@dataclass(frozen=True, slots=True)
class Directive:
    start: int
    end: int
    personal: bool


def _personal(text: str) -> bool | None:
    if REMEMBER.match(text):
        return True
    if timeline_intent.incomplete(text) or change_intent.incomplete_change(text):
        return False
    return None


def partition(text: str, max_claims: int) -> tuple[Directive, ...]:
    """A marker may start a directive. Never split inside a name on 'and' alone."""
    if not REMEMBER.search(text):
        return ()
    if not PREFERENCE_HINT.search(text):
        return ()
    start = len(text) - len(text.lstrip())
    end = len(text.rstrip().removesuffix(".").rstrip())
    # Bound lookahead by the longest owner command, even for conjunction-heavy input.
    limit = change_intent.COMMAND_LIMIT
    personal = _personal(text[start : start + limit])
    if personal is None:
        return ()
    parts: list[Directive] = []
    for gap in SEPARATOR.finditer(text, start, end):
        if gap.start() - start > limit:
            return ()
        if not gap[0].strip():
            continue
        next_kind = _personal(text[gap.end() : gap.end() + limit])
        if next_kind is None:
            continue
        stop = gap.start()
        while stop > start and text[stop - 1].isspace():
            stop -= 1
        if (
            not personal
            and gap[0].strip() == ","
            and timeline_intent.coordinate_prefix(text[start:stop])
        ):
            continue
        if stop <= start:
            return ()
        parts.append(Directive(start, stop, personal))
        if len(parts) >= change_intent.GROUP_LIMIT + max_claims:
            return ()
        personal = next_kind
        start = gap.end()
    if len(parts) < 2 or start >= end:
        return ()
    parts.append(Directive(start, end, personal))
    count = sum(part.personal for part in parts)
    if not 0 < count <= max_claims or not 0 < len(parts) - count <= change_intent.GROUP_LIMIT:
        return ()
    return tuple(parts)


@dataclass(frozen=True, slots=True, repr=False)
class Calendar:
    text: str
    request: timeline_intent.Request | None


def calendar_projection(agenda: list[str], day: date) -> Calendar | None:
    """A single request and an atomic batch use different native ticket types."""
    if not agenda:
        return None
    calendar = "; ".join(agenda)
    request = None
    if len(agenda) == 1:
        request = timeline_intent.parse(calendar, day)
        if not request or request.simulate or indirect_subject(request.title):
            return None
    else:
        batch = change_intent.changes(calendar, day)
        if not batch or batch[0] or len(batch[1]) != len(agenda):
            return None
        # The existing all-or-none calendar preview owns the entire batch.
        # Never pass a session, series, deletion or control to that path here.
        seen: set[change_intent.Change] = set()
        for item in batch[1]:
            if item.kind not in {"create", "move", "schedule", "resize"} or item in seen:
                return None
            seen.add(item)
    return Calendar(calendar, request)


def graph(
    turn: Intake, directives: tuple[Directive, ...], *, shared_activity: bool = False
) -> ClauseGraph | None:
    """Bind every source segment to the admitted directives, including separators."""
    if not directives or not direct_source(turn):
        return None
    parts: list[Part] = []
    links: list[Link] = []
    groups: dict[str, list[Part]] = {}
    for i, directive in enumerate(directives):
        # A segment may contain several distinct clauses. Positions disambiguate
        # their identities, while source references retain the original revision.
        start = directive.start if i else 0
        stop = directives[i + 1].start if i + 1 < len(directives) else len(turn.text)
        if not start <= directive.start < directive.end <= stop:
            return None
        sources = tuple(
            s.ref for s in turn.segments if s.start < stop and s.start + len(s.text) > start
        )
        goal = "preference" if directive.personal else "propose"
        part = Part(
            turn.key(f"{directive.start}-{directive.end}", goal),
            sources,
            goal,
            State.READY,
            "native",
            turn.revision,
        )
        parts.append(part)
        group = groups.setdefault(goal, [])
        if group:
            links.append(Link(group[-1].ref, part.ref, Relation.TOGETHER))
        group.append(part)
    if shared_activity:
        if len(parts) != 2 or [p.goal for p in parts] != ["propose", "preference"]:
            return None
        # The dependency is on identifying the subject, never on adopting the move.
        links.append(Link(parts[0].ref, parts[1].ref, Relation.REQUIRES))
    plan = ClauseGraph(turn, tuple(parts), tuple(links))
    atomic = frozenset(frozenset(p.ref for p in group) for group in groups.values())
    if len(atomic) != 2 or frozenset(map(frozenset, plan.ordered(atomic=atomic))) != atomic:
        return None
    return plan
