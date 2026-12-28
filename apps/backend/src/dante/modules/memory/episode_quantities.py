"""K16/K19: reconcile one additive dimension in an authorized window.

A language candidate can raise an unresolved overlap but never write an
observation. Episode bindings and native revisions come only from the owner.
"""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from fractions import Fraction
from uuid import UUID

from dante.modules.intelligence.application.interpretation import Candidate
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.turn_graph import (
    Intake,
    Mode,
    direct_source,
    matches_direct,
)

from .measurements import ObjectiveQuantity, Unit
from .source_derivations import Observation, Ref
from .source_identity import Cut


@dataclass(frozen=True, slots=True, repr=False)
class Reading:
    cut: Cut
    origin: Ref
    amount: Fraction
    unit: Unit
    episode: UUID | None
    corroborates: Ref | None = None
    part: UUID | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Fraction) or (
            self.episode is not None and not isinstance(self.episode, UUID)
        ):
            raise ValueError("invalid quantity")
        if self.part is not None and (not isinstance(self.part, UUID) or self.episode is None):
            raise ValueError("unbound part")


def native(cut: Cut, result: ObjectiveQuantity) -> Reading:
    if result.scope != cut.scope or not cut.complete:
        raise PermissionError("unrelated observation")
    if not result.complete:
        raise ValueError("incomplete observation")
    return Reading(
        cut, Ref(result.objective, result.evaluation), result.amount, result.unit, result.subject
    )


_NOT_ASSERTED = re.compile(
    r"\b(?:non|mai|forse|circa|quasi|almeno|massimo|oltre|se|oppure|o|domani|vorrei|dovrei|"
    r"avrei|fosse|potrei|voglio|intenzione|detto|letto|esempio|disse|dice|secondo|prima di|not|never|\w+n['\u2019]t|"
    r"maybe|perhaps|about|around|almost|at least|at most|over|under|if|unless|or|tomorrow|"
    r"would|could|might|should|will|intend|want|plan|expect|example|says|said|suppose|per hour|per second)\b",
    re.I,
)
_DAY = r"(?:ieri|oggi|yesterday|today)"
_TRAILING = re.compile(rf"(?:[ \t]+{_DAY})?[ \t]*[.!;]?[ \t\n]*", re.I)
_LEADING = re.compile(rf"^{_DAY},?[ \t]+", re.I)
# A single-measure claim has no relations that could resolve another
# quantity, a correction, a change of speaker or a restriction elsewhere.
_UNRESOLVED = re.compile(
    r"\d|[?]|\b(?:anzi|rettific\w*|correzion\w*|mi correggo|invece|era(?:no)?|intendevo|"
    r"ma|no|annull\w*|ignora\w*|dimentica\w*|actually|instead|correction|i meant|i mean|"
    r"was|were|but|rather|cancel|ignore|forget|disregard|scratch|wrong|mistake|errore)\b",
    re.I,
)
# Bind optional subject and target spans to the actual subject and
# predicate. A first-person introduction alone can report another actor.
_PREDICATE = r"(?P<target>[^\W\d_]+)"
_SELF = re.compile(
    rf"(?:(?:(?:(?P<it>io)\s+)?(?:ho|sono)|(?P<en>i)(?:['\u2019]ve| have)?)\s+"
    rf"{_PREDICATE}(?:\s+(?:altr[aeio]|ancora|another|more))?|altr[aeio]|another)",
    re.I,
)


def _literal_source(turn: Intake, candidate: Candidate, label: str) -> tuple[str, str] | None:
    """Check all spans against a fresh partition, including non-numeric roles."""
    if not label.strip():
        return None
    roles = {a.role: a for a in candidate.anchors}
    if len(roles) != len(candidate.anchors) or not roles.keys() <= {"value", "target", "subject"}:
        return None
    value = roles.get("value")
    if not value:
        return None
    source = next((s for s in turn.segments if s.ref == value.segment), None)
    if not source or source.mode is not Mode.DIRECT:
        return None
    if any(
        _NOT_ASSERTED.search(other.text) or _UNRESOLVED.search(other.text)
        for other in turn.segments
        if other is not source
    ):
        return None
    spans: list[tuple[int, int]] = []
    for a in candidate.anchors:
        if (
            type(a.start) is not int
            or a.scope != label
            or a.segment != source.ref
            or not a.quote.strip()
            or (a.role == "subject" and a.quote.casefold() not in {"io", "i"})
        ):
            return None
        pos = source.text.find(a.quote)
        end = pos + len(a.quote)
        if pos < 0 or source.text.rfind(a.quote) != pos or source.start + pos != a.start:
            return None
        if any(pos < right and left < end for left, right in spans):
            return None
        spans.append((pos, end))
    start = value.start - source.start
    before = source.text[:start]
    after = source.text[start + len(value.quote) :]
    if value.quote != value.quote.strip() or (before and not before[-1].isspace()):
        return None
    # Reject numeric suffixes, other measurements and compound units before
    # conversion. The code itself is opaque and can contain digits or '/'.
    prefix = before.strip()
    predicate = _SELF.fullmatch(prefix, pos=day.end() if (day := _LEADING.match(prefix)) else 0)
    if (
        not re.fullmatch(r"[\w \t'\u2019,-]+", before)
        or not before.rstrip()[-1:].isalpha()
        or not _TRAILING.fullmatch(after)
        or re.search(r"\d", before)
        or not predicate
        or len(re.findall(rf"\b{_DAY}\b", before + " " + after, re.I)) > 1
        or _NOT_ASSERTED.search(before)
    ):
        return None
    offset = source.start + len(before) - len(before.lstrip())
    for name, group in (("subject", "it" if predicate["it"] else "en"), ("target", "target")):
        anchor = roles.get(name)
        if anchor and (
            anchor.quote != predicate[group] or anchor.start != offset + predicate.start(group)
        ):
            return None
    return value.quote, source.ref


def reported(cut: Cut, turn: Intake, candidate: Candidate, unit: Unit) -> Reading | None:
    """Recheck a single anchored literal. No inferred subject, episode or recording."""
    if (
        turn.owner != cut.scope.account
        or not direct_source(turn)
        or (candidate.intake is not turn and not matches_direct(candidate.intake, turn))
        or candidate.profile is not Profile.MEMORY
        or not cut.complete
        or candidate.relations
        or len(candidate.claims) != 1
    ):
        return None
    local, kind, act = candidate.claims[0]
    if kind not in {"episode", "observation"} or act not in {"declare", "report"}:
        return None
    bound = _literal_source(turn, candidate, local)
    if not bound:
        return None
    literal, segment = bound
    if not literal.endswith(unit.code):
        return None
    number = literal[: -len(unit.code)].strip()
    if not re.fullmatch(r"[0-9]{1,30}(?:[.,][0-9]{1,18})?", number):
        return None
    if ("," in number and turn.locale != "it") or ("." in number and turn.locale != "en"):
        return None
    return Reading(
        cut,
        Ref(turn.key(segment, "quantity"), turn.key(segment, f"quantity:{turn.revision}")),
        Fraction(number.replace(",", ".")),
        unit,
        None,
    )


@dataclass(frozen=True, slots=True, repr=False)
class Summary:
    unit: Unit
    confirmed: Fraction | None
    evidence: frozenset[tuple[UUID, Ref]]
    pending: frozenset[Ref]
    uncovered: frozenset[UUID]

    @property
    def complete(self) -> bool:
        return self.confirmed is not None and not self.pending and not self.uncovered


def reconcile(
    cut: Cut,
    rows: Iterable[Reading],
    target: Unit,
    *,
    expected: frozenset[Ref],
    current: Callable[[Cut], bool],
    limit: int,
    partitions: frozenset[Observation] = frozenset(),
) -> Summary:
    """Rebuild from one current inventory, including owner-certified disjoint slots.

    An empty partition is never evidence of a zero. Without an attested
    partition, even a plausible subtotal cannot become a final measurement.
    """
    if not cut.complete or not current(cut):
        raise PermissionError("quantity unavailable")
    if (
        type(limit) is not int
        or len(expected) > limit
        or not isinstance(partitions, frozenset)
        or len(partitions) > limit
        or len({r.record for r in expected}) != len(expected)
    ):
        raise ValueError("invalid inventory")
    missing: dict[UUID, int] = {}
    for entry in partitions:
        missing[entry.episode] = missing.get(entry.episode, 0) + 1
    conversions = {(target.code, target.version): target.scale}
    details: dict[Observation, Fraction] = {}
    by_origin: dict[Ref, Reading] = {}
    amounts: dict[UUID, Fraction] = {}
    sources: set[tuple[UUID, Ref]] = set()
    pending: set[Ref] = set()
    for row in rows:
        limit -= 1
        if limit < 0:
            raise ValueError("quantity budget")
        if row.cut != cut:
            raise PermissionError("unrelated quantity")
        if row.origin not in expected:
            continue
        if row.origin in by_origin:
            if by_origin[row.origin] != row:
                raise ValueError("conflicting revision")
            continue
        by_origin[row.origin] = row
        if row.unit.dimension != target.dimension:
            raise ValueError("incompatible measurement")
        unit = row.unit
        if conversions.setdefault((unit.code, unit.version), unit.scale) != unit.scale:
            raise ValueError("conflicting conversion")
    if by_origin.keys() != expected:
        raise ValueError("incomplete inventory")
    for row in by_origin.values():
        if row.corroborates is not None:
            owner = by_origin.get(row.corroborates)
            if (
                owner is None
                or owner.episode != row.episode
                or owner.part != row.part
                or owner.corroborates is not None
            ):
                pending.add(row.origin)
                continue
        if row.episode is None:
            pending.add(row.origin)
            continue
        value = row.amount * row.unit.scale / target.scale
        if row.part is not None:
            slot = Observation(row.episode, row.part)
            if slot not in partitions:
                pending.add(row.origin)
                continue
            if slot not in details:
                details[slot] = value
                missing[row.episode] -= 1
            elif details[slot] != value:
                raise ValueError("conflicting episode")
        elif amounts.setdefault(row.episode, value) != value:
            raise ValueError("conflicting episode")
        sources.add((row.episode, row.origin))
    totals: dict[UUID, Fraction] = {}
    for slot, value in details.items():
        if not missing[slot.episode]:
            totals[slot.episode] = totals.get(slot.episode, Fraction()) + value
    for episode, subtotal in totals.items():
        if amounts.setdefault(episode, subtotal) != subtotal:
            raise ValueError("conflicting episode")
    result = Summary(
        target,
        sum(amounts.values(), Fraction()) if amounts else None,
        frozenset(sources),
        frozenset(pending),
        frozenset(k for k, n in missing.items() if n),
    )
    if not current(cut):
        raise PermissionError("quantity unavailable")
    return result


def corroborate(
    claim: Reading, observation: Reading, *, authorized: Callable[[Cut, Ref, Ref], bool]
) -> Reading:
    """Apply a separate owner-confirmed link for this exact pair, never a fuzzy match."""
    if (
        claim.episode is not None
        or claim.corroborates is not None
        or observation.episode is None
        or observation.corroborates is not None
        or claim.cut != observation.cut
        or claim.origin.record == observation.origin.record
        or not claim.cut.complete
        or not authorized(claim.cut, claim.origin, observation.origin)
    ):
        raise PermissionError("missing episode confirmation")
    if (claim.unit.code, claim.unit.version) == (
        observation.unit.code,
        observation.unit.version,
    ) and claim.unit.scale != observation.unit.scale:
        raise ValueError("conflicting conversion")
    if (
        claim.unit.dimension != observation.unit.dimension
        or claim.amount * claim.unit.scale != observation.amount * observation.unit.scale
    ):
        raise ValueError("conflicting episode")
    return replace(
        claim, episode=observation.episode, part=observation.part, corroborates=observation.origin
    )
