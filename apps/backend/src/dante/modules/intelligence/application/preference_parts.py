"""Whole-turn preference inventory before masked interpretation.

Scan the original string once by constituent. Reordering cannot detach a
condition, turn a revision into an exception, or lend a verb to a third party.
The caller still checks native authority, masking, and the proposed graph.
"""

import re
from dataclasses import dataclass

from . import duration_language
from . import preference_language as forms
from .conversation import CHOICE
from .timeline_intent import qualified

_ORDER = r"ricorda(?:ti)?(?: che)?|correggi|aggiorna|remember(?: that)?|update"
_ATTITUDE = forms.ATTITUDE
_AMOUNT = forms.BLOCK + forms.AMOUNT
_PERIOD = forms.PERIOD
_REVISION = r"anzi|mi correggo|rettifica|actually|correction|i mean"
_NATIVE = re.compile(
    rf"^(?:(?:{_ORDER})[: ,]+)?(?:{forms.VALIDITY}[, ]+)?(?:per(?! quanto riguarda )|for) ", re.I
)
_TITLE = r"[\w][\w '\u2019+&/()-]{0,159}?"
# Predicate and complement must agree. Neither a bare amount nor a
# preposition in an arbitrary title can open a personal claim.
_ALLOCATION = tuple(
    re.compile(
        rf"(?P<attitude>{predicate}) (?P<duration>{_AMOUNT}) {link} "
        rf"(?P<target>{_TITLE})(?=,|$| (?:{_PERIOD})(?:,| |$))",
        re.I,
    )
    for predicate, link in (
        (rf"{forms.PREFER_IT} (?:dedicare|riservare|destinare)", "a"),
        (rf"{forms.PREFER_EN} (?:to spend|spending)", "on"),
        (rf"{forms.PREFER_EN} (?:to (?:devote|allocate)|devoting|allocating)", "to"),
    )
)
_VALUE = re.compile(rf"\b(?:{_AMOUNT}|{_PERIOD}|[0-9]+)\b", re.I)
_RESIDUE = re.compile(
    rf"\b(?:{_ORDER}|{_REVISION}|"
    r"ogni|every)\b",
    re.I,
)
_TOKEN = re.compile(
    rf"(?:(?P<directive>{_ORDER})|(?P<attitude>{_ATTITUDE})|"
    rf"(?:as for|as regards|with regard to|regarding|per quanto riguarda|riguardo a|in merito a|quanto a|per|for) (?P<target>{_TITLE})"
    rf"(?=,|$| (?:{_ATTITUDE})\b)|"
    rf"(?P<duration>{_AMOUNT})|(?P<period>{_PERIOD})|(?P<validity>{forms.VALIDITY}))"
    r"(?=$|[, :])",
    re.I,
)
# Contracted Italian prepositions are allowed only before a proved
# pointer. They cannot silently remove part of a literal activity name.
_CONTRACTED_POINTER = re.compile(
    rf"(?:riguardo|in merito|quanto) (?:alla|allo|al) (?P<target>{_TITLE})(?=,|$| (?:{_ATTITUDE})\b)",
    re.I,
)
_DELIMITER = re.compile(r"(?:, *| +)")
_CONNECTOR = re.compile(r"(?:e|and|per|for) ", re.I)
_CORRECTION = re.compile(rf"(?P<directive>{_REVISION})(?:[,:]? +)", re.I)
_WEEKLY = forms.weekly_exceptions(rf"(?P<duration>{_AMOUNT})", rf"(?P<period>{_PERIOD})")
_COORDINATION = re.compile(
    rf", *(?=(?:{forms.WEEK}|{_ATTITUDE}|{forms.CONTRAST})\b)| +(?={forms.CONTRAST}\b)",
    re.I,
)
_DIMENSIONS = {"duration", "period"}
# A single base provides at most one independent antecedent per dimension.
_REVISION_SCOPES = tuple("revision" if i == 0 else f"revision_{i}" for i in range(len(_DIMENSIONS)))
_REVISION_GAP = re.compile(rf"(?:[,.;] +|[\r\n]+ *)(?=(?:{_REVISION})\b)", re.I)


def is_revision(scope: str) -> bool:
    return scope in _REVISION_SCOPES


@dataclass(frozen=True, slots=True, repr=False)
class Field:
    role: str
    scope: str
    start: int
    literal: str


def list_reference(text: str) -> bool:
    """Only exempt a whole, explicitly labelled choice. No trailing claims."""
    attitude = forms.PREDICATE.match(text)
    if not attitude:
        return False
    tail = text[attitude.end() :].strip().rstrip(".!?").rstrip()
    match = CHOICE.fullmatch(tail)
    # Bare numbers can be times. A label is required even for positions 1-4.
    return bool(
        match
        and match[1].isdecimal()
        and tail[: match.start(1)].casefold().endswith(("option ", "opzione ", "proposta "))
    )


_GAP = re.compile(r"[^\S\r\n]+")


def _compact(text: str) -> str:
    return _GAP.sub(" ", text)


# Broad personal scheduling signals only. Do not treat colloquial
# suitability as an instruction to save, or infer the missing subject.
_SUITABILITY = re.compile(
    r"\b(?:mi (?:trovo|organizzo) meglio|(?:mi|per me) (?:va|vanno) meglio|"
    r"(?:works?|suits?) (?:better for me|best for me|me better|me best)|"
    r"i (?:work|do|feel) (?:better|best))\b",
    re.I,
)


def _personal_signal(value: str) -> bool:
    return bool(forms.PREFERENCE_HINT.search(value) or _SUITABILITY.search(value))


def restricted(text: str) -> bool:
    # Negative signal only. Home verifies native ownership before using this fence.
    text = _compact(text)
    return forms.memory_directive(text) or bool(_personal_signal(text) and _VALUE.search(text))


_DIMENSION_VALUE = re.compile(rf"\b(?:{_AMOUNT}|{_PERIOD})\b", re.I)


def fragmented(direct: list[str]) -> bool:
    """A cross-sentence hint with a typed value never joins two claims."""
    direct = [_compact(s) for s in direct]
    return any(_personal_signal(s) for s in direct) and any(
        _DIMENSION_VALUE.search(s) for s in direct
    )


def _valid_duration(literal: str) -> bool:
    return forms.duration(literal) is not None


def _unsafe_target(literal: str) -> bool:
    return bool(qualified(literal) or forms.unresolved_subject(literal) or _RESIDUE.search(literal))


# Unpunctuated values immediately before the predicate are separate
# constituents. Never cut a final target or a compound/invalid quantity.
_FRONTED = re.compile(rf" (?:(?P<period>{_PERIOD})|(?P<duration>{_AMOUNT}))$", re.I)
_CARDINAL = re.compile(duration_language.CARDINAL, re.I)


def _fronted(literal: str) -> re.Match[str] | None:
    """Never split an invalid compound length to recover a plausible tail."""
    match = _FRONTED.search(literal)
    if match and match.lastgroup == "duration" and not _valid_duration(match["duration"]):
        # The coarse two-word cardinal can include the last word of the
        # title or modifier ("Dawn one hour", "week one hour"). Only
        # retry within that cardinal, never inside the remainder.
        number = _CARDINAL.match(literal, match.start("duration"))
        if number and " " in number[0]:
            return _FRONTED.match(literal, literal.index(" ", number.start()))
    return match


def _target(
    match: re.Match[str], offset: int, fields: dict[str, Field], *, allow_reference: bool
) -> Field | None:
    """Bind preceding modifiers only on a target that introduces a declaration."""
    text, literal = match.string, match["target"]
    location = offset + match.start("target")
    # Only a leading target followed by the predicate permits unpunctuated
    # values. Bind a maximal suffix of distinct roles, from right to left.
    boundary = _DELIMITER.match(text, match.end())
    leading = "attitude" not in fields and boundary and forms.PREDICATE.match(text, boundary.end())
    while True:
        if leading and (fronted := _fronted(literal)):
            part = fronted.lastgroup
            if (
                not part
                or part in fields
                or (part == "duration" and not _valid_duration(fronted[part]))
            ):
                return None
            fields[part] = Field(part, "base", location + fronted.start(part), fronted[part])
            literal = literal[: fronted.start()]
        elif when := forms.scope_in_name(literal):
            if (
                "attitude" in fields
                or "validity" in fields
                or qualified(literal)
                or when.end() != len(literal)
                or not literal[: when.start()].endswith(" ")
            ):
                return None
            fields["validity"] = Field("validity", "base", location + when.start(), when[0])
            literal = literal[: when.start()].rstrip()
        else:
            break
    if allow_reference and forms.indirect_subject(literal):
        return Field("target", "base", location, literal)
    if match.re is _CONTRACTED_POINTER or _unsafe_target(literal):
        return None
    return Field("target", "base", location, literal)


def _constituent(text: str, pos: int, previous: str) -> re.Match[str] | None:
    if allocation := next((m for rule in _ALLOCATION if (m := rule.match(text, pos))), None):
        return allocation
    connector = _CONNECTOR.match(text, pos) if previous in _DIMENSIONS else None
    m = _TOKEN.match(text, connector.end()) if connector else None
    if connector and m and m.lastgroup == "duration" and not _valid_duration(m[0]):
        # A connector can introduce a real title with the lexical shape of a length.
        m = None
    if connector and m and m.lastgroup in _DIMENSIONS:
        if connector[0].strip().lower() in {"per", "for"} and m.lastgroup != "duration":
            return None
    else:
        m = _TOKEN.match(text, pos)
    return m


def _scan(
    text: str, offset: int, scope: str, *, allow_reference: bool = False
) -> dict[str, Field] | None:
    pos = 0
    fields: dict[str, Field] = {}
    if scope == "weekly":
        match = next((m for pattern in _WEEKLY if (m := pattern.fullmatch(text))), None)
        if not match:
            return None
        # The provider must see the actual order. A trailing validity is not
        # the boundary between the base and the exception.
        for role, value in match.groupdict().items():
            if value is not None:
                if role == "duration" and not _valid_duration(value):
                    return None
                fields[role] = Field(role, scope, offset + match.start(role), value)
        return fields
    if is_revision(scope):
        intro = _CORRECTION.match(text)
        if not intro or not intro.lastgroup:
            return None
        role = intro.lastgroup
        fields[role] = Field(role, scope, offset, intro[role])
        pos = intro.end()
    previous = ""
    while pos < len(text):
        m = _CONTRACTED_POINTER.match(text, pos) if allow_reference else None
        if not m:
            m = _constituent(text, pos, previous)
        if not m or not m.lastgroup:
            return None
        # A construction may have several roles. Apply the same cardinality
        # and scope rules as for separate tokens, in source order.
        for role, value in m.groupdict().items():
            if value is None:
                continue
            if role in fields or (role == "directive" and fields):
                return None
            if scope != "base" and role not in _DIMENSIONS | {"attitude"}:
                return None
            if role == "duration" and not _valid_duration(value):
                return None
            if role == "target":
                target = _target(m, offset, fields, allow_reference=allow_reference)
                if not target:
                    return None
                fields[role] = target
            else:
                fields[role] = Field(role, scope, offset + m.start(role), value)
        previous = m.lastgroup
        pos = m.end()
        if pos == len(text):
            break
        if previous == "directive" and text[pos] == ":":
            pos += 1
        gap = _DELIMITER.match(text, pos)
        if not gap or gap.end() == len(text):
            return None
        pos = gap.end()
    if not _DIMENSIONS.intersection(fields) or (
        "attitude" not in fields and not is_revision(scope)
    ):
        return None
    return fields


def preference(
    text: str, start: int, tail: tuple[str, int] | None, it: bool, *, allow_reference: bool = False
) -> tuple[list[Field], str] | None:
    if len(text) > 350:
        return None
    compact = _compact(text)
    secondary = (_compact(tail[0]), tail[1]) if tail else None
    parsed = _parse(compact, start, secondary, it, allow_reference=allow_reference)
    if not parsed or (compact == text and secondary == tail):
        return parsed
    # Keep offsets in the original statement, including any correction after a
    # comma. Only the local canonical form may lose repeated spaces.
    fields, canonical = parsed
    first = _boundaries(text, start)
    second = _boundaries(*tail) if tail else []
    restored = []
    for field in fields:
        offset, edges = (tail[1], second) if tail and field.start >= tail[1] else (start, first)
        pos = field.start - offset
        left, right = edges[pos], edges[pos + len(field.literal)]
        raw = tail[0] if tail and edges is second else text
        restored.append(Field(field.role, field.scope, left, raw[left - offset : right - offset]))
    return restored, canonical


def _boundaries(raw: str, offset: int) -> list[int]:
    """Original character boundary for each compacted character, plus the end."""
    return [offset + m.start() for m in re.finditer(r"[^\S\r\n]+|[\s\S]", raw)] + [
        offset + len(raw)
    ]


def _coordinated_week(text: str) -> re.Match[str] | None:
    # A comma may instead separate the target, validity or dimensions.
    # Only split between two complete declarations. Never split inside
    # a title on the strength of a conjunction or time word alone.
    if not forms.WEEK_MARKER.search(text):
        return None
    first = forms.PREDICATE.search(text)
    if not first:
        return None
    for gap in _COORDINATION.finditer(text, first.end()):
        if any(rule.fullmatch(text, gap.end()) for rule in _WEEKLY):
            return gap
    return None


def _parse(
    text: str, start: int, tail: tuple[str, int] | None, it: bool, *, allow_reference: bool = False
) -> tuple[list[Field], str] | None:
    # Preserve the original boundaries of every correction. A weekly exception
    # still requires its own complete declaration and cannot share this path.
    inline = _REVISION_GAP.search(text) or _coordinated_week(text)
    clauses = []
    if inline:
        clauses.append((text[inline.end() :], start + inline.end()))
        text = text[: inline.start()]
    if tail:
        clauses.append(tail)
    revisions = []
    for clause, offset in clauses:
        pos = 0
        for gap in _REVISION_GAP.finditer(clause):
            revisions.append((clause[pos : gap.start()], offset + pos))
            pos = gap.end()
        revisions.append((clause[pos:], offset + pos))
    if len(revisions) > len(_DIMENSIONS):
        return None
    if (
        not inline
        and _NATIVE.match(text)
        and not (tail and _CORRECTION.match(tail[0]))
        and forms.native_match(" ".join(text.casefold().replace("\u2019", "'").split()))
    ):
        return None
    base = _scan(text, start, "base", allow_reference=allow_reference)
    if not base or "target" not in base:
        return None
    fields = sorted(base.values(), key=lambda field: field.start)
    weekly = ""
    remaining = _DIMENSIONS.intersection(base)
    for index, (clause, position) in enumerate(revisions):
        scope = _REVISION_SCOPES[index] if _CORRECTION.match(clause) else "weekly"
        extra = _scan(clause, position, scope)
        if not extra:
            return None
        changed = _DIMENSIONS.intersection(extra)
        if not changed or not changed.issubset(remaining):
            return None
        remaining.difference_update(changed)
        fields.extend(extra.values())
        if scope == "weekly":
            if "validity" in base or len(revisions) != 1:
                return None
            weekly = ". " + clause
        else:
            for role in changed:
                base[role] = extra[role]

    def value(role: str) -> str:
        return base[role].literal if role in base else ""

    canonical = " ".join(
        x
        for x in (
            value("directive"),
            value("validity"),
            "Per" if it else "For",
            value("target"),
            "preferisco" if it else "I prefer",
            value("duration"),
            value("period"),
        )
        if x
    )
    return fields, canonical + weekly
