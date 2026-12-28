"""Lossless role inventory for live habitual time declarations and questions.

No inferred context and no raw text outside the local interpreter. A match
must cover a complete clause. Partial evidence only fences dialogue.
"""

import re
from dataclasses import dataclass

from .admission import normalized


@dataclass(frozen=True, slots=True)
class Part:
    role: str
    start: int
    end: int


@dataclass(frozen=True, slots=True, repr=False)
class Reading:
    parts: tuple[Part, ...]
    tokens: dict[str, str]

    @property
    def habitual(self) -> bool:
        return bool(self.tokens.keys() & {"frequency", "daily", "inside"})


def _forms(values: tuple[str, ...]) -> str:
    return "|".join(
        re.escape(word).replace(r"\ ", r"[ \t]+").replace("'", "['\u2019]")
        for word in sorted(values, key=len, reverse=True)
    )


_FREQUENCY = (
    r"di[ \t]+solito|abitualmente|normalmente|solitamente|sempre|usually|normally|always|typically"
)
_DAILY = r"ogni[ \t]+(?:giorno|mattina|sera)|every[ \t]+(?:day|morning|evening)|daily"
_CHANGE = _forms(
    (
        "da questo mese",
        "da oggi",
        "da ora in poi",
        "d'ora in poi",
        "from now on",
        "starting this month",
    )
)
_ORDER = _forms(
    ("ricorda", "ricordati", "ricorda che", "ricordati che", "remember", "remember that")
)
_READ = _forms(
    (
        "a che ora",
        "quando",
        "mi ricordi a che ora",
        "mi ricordi quando",
        "sai dirmi a che ora",
        "puoi dirmi a che ora",
        "a che ora di norma",
        "when do i",
        "what time do i",
        "can you tell me what time i",
        "can you tell me when i",
        "remind me what time i",
    )
)
_WORD_CLOCK = {"a mezzogiorno": 720, "a mezzanotte": 0, "at noon": 720, "at midnight": 0}
_NUMERIC = r"(?:alle[ \t]*|all['\u2019][ \t]*|at[ \t]*)[0-9]{1,2}(?:[:.][0-9]{2})?(?:[ \t]*[ap]m)?"
_CLOCK = re.compile(r"(alle|all'|at) *([0-9]{1,2})(?:[:.]([0-9]{2}))? *([ap]m)?")
_GAP = re.compile(r"(?:[ \t]*,[ \t]*|[ \t]+)")


def civil_time(clock: str, *, english: bool, allow_bare: bool) -> int | None:
    if english != clock.startswith("at"):
        return None
    if clock in _WORD_CLOCK:
        return _WORD_CLOCK[clock]
    m = _CLOCK.fullmatch(clock)
    if not m:
        return None
    hour, minute = int(m[2]), int(m[3] or 0)
    if minute > 59 or hour > 23:
        return None
    if m[4]:
        if not english or not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if m[4] == "pm" else 0)
    elif english and 1 <= hour <= 12 and not m[3] and not allow_bare:
        return None
    return hour * 60 + minute


class Language:
    def __init__(
        self,
        actions: tuple[str, ...],
        locations: tuple[str, ...],
        recurring: tuple[str, ...],
        days: tuple[str, ...],
    ) -> None:
        action = _forms(actions)
        self._token = re.compile(
            rf"(?P<directive>{_ORDER})|(?P<change>{_CHANGE})|"
            r"(?P<variable>a casa dipende|at home it depends)|"
            rf"(?P<location>{_forms(locations)})|(?P<request>{_READ})|(?P<weekday>{_forms(recurring)})|"
            rf"(?P<day>{_forms(days)})|(?P<frequency>{_FREQUENCY})|(?P<daily>{_DAILY})|"
            rf"(?P<clock>{_NUMERIC}|{_forms(tuple(_WORD_CLOCK))})|"
            rf"(?P<action>(?:(?P<subject>io|i)[ \t]+(?:(?P<inside>{_FREQUENCY})[ \t]+)?)?(?P<verb>{action}))",
            re.I,
        )
        self._signal = re.compile(rf"(?<!\w)(?:{action})(?!\w)", re.I)
        self._time = re.compile(rf"(?<!\w)(?:{_NUMERIC}|{_forms(tuple(_WORD_CLOCK))})", re.I)

    def private_fragment(self, text: str) -> bool:
        return bool(self._signal.search(text) and self._time.search(text))

    def clock_only(self, text: str, start: int, end: int) -> str | None:
        match = self._token.fullmatch(text, start, end)
        return normalized(match[0]) if match and match.lastgroup == "clock" else None

    def read(self, text: str, start: int, end: int) -> Reading | None:
        pos = start
        fields: dict[str, str] = {}
        parts: list[Part] = []
        while pos < end:
            m = self._token.match(text, pos, end)
            if not m or not m.lastgroup or m.lastgroup in fields:
                return None
            role = m.lastgroup
            if (role == "directive" and parts) or (role == "variable" and m.end() != end):
                return None
            if role == "change" and fields.keys() - {"directive"}:
                return None
            parts.append(Part(role, pos, m.end()))
            fields[role] = normalized(m[0])
            if role == "action":
                for key in ("subject", "inside", "verb"):
                    if m[key]:
                        fields[key] = normalized(m[key])
            if m.end() == end:
                break
            gap = _GAP.match(text, m.end(), end)
            if not gap or gap.end() == end:
                return None
            pos = gap.end()
        if "action" not in fields:
            return None
        return Reading(tuple(parts), fields)
