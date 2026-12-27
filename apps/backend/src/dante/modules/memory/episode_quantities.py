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
from dante.modules.intelligence.application.turn_graph import Intake, Mode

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


def reported(cut: Cut, turn: Intake, candidate: Candidate, unit: Unit) -> Reading | None:
    """Recheck a single anchored literal. No inferred subject, episode or recording."""
    if (
        turn.owner != cut.scope.account
        or candidate.intake != turn
        or candidate.profile != Profile.MEMORY
        or not cut.complete
        or candidate.relations
        or len(candidate.claims) != 1
    ):
        return None
    local, kind, act = candidate.claims[0]
    if kind not in {"episode", "observation"} or act not in {"declare", "report"}:
        return None
    values = [a for a in candidate.anchors if a.role == "value"]
    if len(values) != 1 or any(
        a.scope != local or a.role not in {"value", "target", "subject"} for a in candidate.anchors
    ):
        return None
    anchor = values[0]
    source = next((s for s in turn.segments if s.ref == anchor.segment), None)
    if (
        not source
        or source.revision != turn.revision
        or source.mode is not Mode.DIRECT
        or any(a.segment != source.ref for a in candidate.anchors)
        or source.text.count(anchor.quote) != 1
        or source.start + source.text.find(anchor.quote) != anchor.start
    ):
        return None
    start = anchor.start - source.start
    end = start + len(anchor.quote)
    if (start and source.text[start - 1] in "0123456789.,-+") or (
        end < len(source.text) and source.text[end].isalnum()
    ):
        return None
    literal = anchor.quote.strip()
    if not literal.endswith(unit.code):
        return None
    number = literal[: -len(unit.code)].strip()
    if not re.fullmatch(r"[0-9]{1,30}(?:[.,][0-9]{1,18})?", number):
        return None
    if ("," in number and turn.locale != "it") or ("." in number and turn.locale != "en"):
        return None
    return Reading(
        cut,
        Ref(turn.key(source.ref, "quantity"), turn.key(source.ref, f"quantity:{turn.revision}")),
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
        or observation.episode is None
        or observation.corroborates is not None
        or claim.cut != observation.cut
        or claim.origin.record == observation.origin.record
        or not claim.cut.complete
        or not authorized(claim.cut, claim.origin, observation.origin)
    ):
        raise PermissionError("missing episode confirmation")
    if (
        claim.unit.dimension != observation.unit.dimension
        or claim.amount * claim.unit.scale != observation.amount * observation.unit.scale
    ):
        raise ValueError("conflicting episode")
    return replace(
        claim, episode=observation.episode, part=observation.part, corroborates=observation.origin
    )
