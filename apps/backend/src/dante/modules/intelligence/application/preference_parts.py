"""Whole-turn preference inventory before masked interpretation.

Scan the original string once by constituent. Reordering cannot detach a
condition, turn a revision into an exception, or lend a verb to a third party.
The caller still checks native authority, masking, and the proposed graph.
"""

import re
from dataclasses import dataclass

from . import preference_language as forms
from .conversation import CHOICE
from .timeline_intent import qualified

_ORDER = r"ricorda(?:ti)?(?: che)?|correggi|aggiorna|remember(?: that)?|update"
_ATTITUDE = forms.ATTITUDE
_AMOUNT = forms.BLOCK + forms.AMOUNT
_PERIOD = r"al mattino|la mattina|di mattina|nel pomeriggio|il pomeriggio|al pomeriggio|la sera|di sera|in the (?:morning|afternoon|evening)|mornings|afternoons|evenings"
_REVISION = r"anzi|mi correggo|rettifica|actually|correction|i mean"
_NATIVE = re.compile(
    rf"^(?:(?:{_ORDER})[: ,]+)?(?:{forms.VALIDITY}[, ]+)?(?:per(?! quanto riguarda )|for) ", re.I
)
_PREFERENCE = re.compile(rf"\b(?:{_ATTITUDE}|i would prefer|i['\u2019]d prefer)\b", re.I)
_VALUE = re.compile(rf"\b(?:{_AMOUNT}|{_PERIOD}|[0-9]+)\b", re.I)
_RESIDUE = re.compile(
    rf"\b(?:{forms.VALIDITY}|{_AMOUNT}|{_PERIOD}|{_ATTITUDE}|{_ORDER}|{_REVISION}|"
    r"ogni|every)\b",
    re.I,
)
_TOKEN = re.compile(
    rf"(?:(?P<directive>{_ORDER})|(?P<attitude>{_ATTITUDE})|"
    rf"(?P<duration>{_AMOUNT})|(?P<period>{_PERIOD})|(?P<validity>{forms.VALIDITY})|"
    r"(?:as for|as regards|with regard to|regarding|per quanto riguarda|riguardo a|in merito a|quanto a|per|for) (?P<target>[\w][\w '\u2019-]{0,159}?)"
    rf"(?=,|$| (?:{_ATTITUDE})\b))"
    r"(?=$|[, :])",
    re.I,
)
_DELIMITER = re.compile(r"(?:, *| +)")
_CONNECTOR = re.compile(r"(?:e|and|per|for) ", re.I)
_CORRECTION = re.compile(rf"(?P<directive>{_REVISION})(?:[,:]? +)", re.I)
_WEEKLY = forms.weekly_exceptions(rf"(?P<duration>{_AMOUNT})", rf"(?P<period>{_PERIOD})")
_INLINE = re.compile(rf", +(?=(?:{_REVISION})\b)", re.I)
_DIMENSIONS = {"duration", "period"}


@dataclass(frozen=True, slots=True, repr=False)
class Field:
    role: str
    scope: str
    start: int
    literal: str


def list_reference(text: str) -> bool:
    """Only exempt a whole, explicitly labelled choice. No trailing claims."""
    attitude = _PREFERENCE.match(text)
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


def restricted(text: str) -> bool:
    # Negative signal only. Home verifies native ownership before using this fence.
    return bool(_PREFERENCE.search(text) and _VALUE.search(text))


_DIMENSION_VALUE = re.compile(rf"\b(?:{_AMOUNT}|{_PERIOD})\b", re.I)


def fragmented(direct: list[str]) -> bool:
    """A cross-sentence hint with a typed value never joins two claims."""
    return any(_PREFERENCE.search(s) for s in direct) and any(
        _DIMENSION_VALUE.search(s) for s in direct
    )


def _valid_duration(literal: str) -> bool:
    digits = re.search(r"\d+", literal)
    return digits is None or 1 <= int(digits[0]) <= 1440


def _scan(text: str, offset: int, scope: str) -> dict[str, Field] | None:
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
    if scope == "revision":
        intro = _CORRECTION.match(text)
        if not intro or not intro.lastgroup:
            return None
        role = intro.lastgroup
        fields[role] = Field(role, scope, offset, intro[role])
        pos = intro.end()
    previous = ""
    while pos < len(text):
        connector = _CONNECTOR.match(text, pos) if previous in _DIMENSIONS else None
        m = _TOKEN.match(text, connector.end()) if connector else None
        if connector and m and m.lastgroup in _DIMENSIONS:
            if connector[0].strip().lower() in {"per", "for"} and m.lastgroup != "duration":
                return None
        else:
            m = _TOKEN.match(text, pos)
        if not m or not m.lastgroup:
            return None
        role = m.lastgroup
        if role in fields or (role == "directive" and fields):
            return None
        if scope != "base" and role not in _DIMENSIONS | {"attitude"}:
            return None
        if role == "duration" and not _valid_duration(m[role]):
            return None
        if role == "target" and (qualified(m[role]) or _RESIDUE.search(m[role])):
            return None
        fields[role] = Field(role, scope, offset + m.start(role), m[role])
        previous = role
        pos = m.end()
        if pos == len(text):
            break
        if role == "directive" and text[pos] == ":":
            pos += 1
        gap = _DELIMITER.match(text, pos)
        if not gap or gap.end() == len(text):
            return None
        pos = gap.end()
    if not _DIMENSIONS.intersection(fields) or ("attitude" not in fields and scope != "revision"):
        return None
    return fields


def preference(
    text: str, start: int, tail: tuple[str, int] | None, it: bool
) -> tuple[list[Field], str] | None:
    if len(text) > 350:
        return None
    if inline := _INLINE.search(text):
        if tail:
            return None
        tail = text[inline.end() :], start + inline.end()
        text = text[: inline.start()]
    if _NATIVE.match(text) and not (tail and _CORRECTION.match(tail[0])):
        return None
    base = _scan(text, start, "base")
    if not base or "target" not in base:
        return None
    fields = list(base.values())
    weekly = ""
    if tail:
        clause, position = tail
        scope = "revision" if _CORRECTION.match(clause) else "weekly"
        extra = _scan(clause, position, scope)
        if not extra or not _DIMENSIONS.intersection(extra).issubset(base):
            return None
        fields.extend(extra.values())
        if scope == "weekly":
            if "validity" in base:
                return None
            weekly = ". " + clause
        else:
            for role in _DIMENSIONS.intersection(extra):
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
