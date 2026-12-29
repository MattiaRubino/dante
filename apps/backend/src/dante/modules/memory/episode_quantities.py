"""K16/K19: reconcile one additive dimension in an authorized window.

A language candidate can raise an unresolved overlap but never write an
observation. Episode bindings and native revisions come only from the owner.
"""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from fractions import Fraction
from hashlib import sha256
from uuid import UUID

from dante.modules.intelligence.application.interpretation import Anchor, Candidate
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.quantity_language import (
    CORRECTION,
    NON_OBSERVATION,
    Role,
    scalar_role,
)
from dante.modules.intelligence.application.turn_graph import (
    Intake,
    Mode,
    Segment,
    direct_source,
    matches_direct,
    prepare,
)

from .measurements import Mode as Measure
from .measurements import ObjectiveQuantity, Unit
from .source_derivations import Observation, Ref
from .source_identity import Cut


@dataclass(frozen=True, slots=True, repr=False)
class Statement:
    """Original, non-textual coordinates of a report within a single request."""

    branch: UUID
    request: UUID
    revision: int
    accepted: datetime
    zone: str
    locale: str
    kind: str
    act: str
    source_digest: bytes
    anchors: tuple[tuple[str, str, int, int], ...]


@dataclass(frozen=True, slots=True, repr=False)
class Reading:
    cut: Cut
    origin: Ref
    amount: Fraction
    unit: Unit
    episode: UUID | None
    corroborates: Ref | None = None
    part: UUID | None = None
    observation: UUID | None = None
    statement: Statement | None = None
    confirmation: Confirmation | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.cut, Cut)
            or not isinstance(self.origin, Ref)
            or not isinstance(self.unit, Unit)
            or (self.corroborates is not None and not isinstance(self.corroborates, Ref))
            or (
                self.observation is not None
                and (
                    not isinstance(self.observation, UUID)
                    or self.episode is None
                    or self.statement is not None
                )
            )
            or (self.statement is not None and not isinstance(self.statement, Statement))
            or (self.confirmation is not None and not isinstance(self.confirmation, Confirmation))
        ):
            raise ValueError("invalid origin")
        if not isinstance(self.amount, Fraction) or (
            self.episode is not None and not isinstance(self.episode, UUID)
        ):
            raise ValueError("invalid quantity")
        if self.part is not None and (not isinstance(self.part, UUID) or self.episode is None):
            raise ValueError("unbound part")


@dataclass(frozen=True, slots=True, repr=False)
class Confirmation:
    """Private, task-local link. Never persist the owner callback or the projection."""

    claim: Reading
    witness: Reading
    authorized: Callable[[Cut, Ref, Ref], bool]

    def current(self) -> bool:
        return self.authorized(self.claim.cut, self.claim.origin, self.witness.origin) is True

    def binds(self, row: Reading, owner: Reading) -> bool:
        return self.witness == owner and self.claim == replace(
            row, episode=None, part=None, corroborates=None, confirmation=None
        )


def native(cut: Cut, result: ObjectiveQuantity) -> Reading:
    if result.scope != cut.scope or not cut.complete:
        raise PermissionError("unrelated observation")
    if not result.complete:
        raise ValueError("incomplete observation")
    return Reading(
        cut,
        Ref(result.objective, result.evaluation),
        result.amount,
        result.unit,
        result.subject,
        observation=result.observation,
    )


_NOT_ASSERTED = re.compile(
    r"\b(?:non|mai|forse|circa|quasi|almeno|massimo|oltre|se|oppure|o|domani|vorrei|dovrei|"
    r"avrei|fosse|potrei|voglio|intenzione|detto|letto|esempio|disse|dice|secondo|prima di|not|never|\w+n['\u2019]t|"
    r"maybe|perhaps|about|around|almost|at least|at most|over|under|if|unless|or|tomorrow|"
    r"would|could|might|should|will|intend|want|need|require|prefer|wish|plan|expect|example|says|said|suppose|per hour|per second)\b",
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
        or NON_OBSERVATION.fullmatch(predicate["target"] or "")
        or len(re.findall(rf"\b{_DAY}\b", before + " " + after, re.I)) > 1
        # "Ho letto 20 pagine" describes an amount read. Reported
        # speech still fails the full predicate check or the residual scan.
        or (_NOT_ASSERTED.search(before) and (predicate["target"] or "").casefold() != "letto")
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


_NUMBER = re.compile(r"[0-9]{1,30}(?:[.,][0-9]{1,18})?")


def literal_amount(literal: str, code: str, locale: str) -> Fraction | None:
    """Use one decimal and exact unit boundary for reports and references."""
    if not code.strip() or locale not in {"it", "en"}:
        return None
    number = _NUMBER.match(literal)
    if not number or ("," in number[0] and locale != "it") or ("." in number[0] and locale != "en"):
        return None
    suffix = literal[number.end() :]
    if (code[0].isdecimal() and not suffix[:1].isspace()) or suffix.lstrip(" \t") != code:
        return None
    return Fraction(number[0].replace(",", "."))


def _value_span(turn: Intake) -> tuple[Segment, int, int] | None:
    """Locate a single numeric prefix once, independently of the unit inventory."""
    found = None
    for segment in turn.segments:
        if segment.mode is not Mode.DIRECT:
            continue
        start = next((i for i, char in enumerate(segment.text) if char.isdecimal()), None)
        if start is None:
            continue
        value = _NUMBER.match(segment.text, start)
        if found is not None or not value:
            return None
        offset = value.end()
        while offset < len(segment.text) and segment.text[offset] in " \t":
            offset += 1
        found = segment, start, offset
    return found


def _matches_unit(text: str, offset: int, code: str) -> bool:
    return bool(
        code.strip()
        and text.startswith(code, offset)
        and _TRAILING.fullmatch(text, offset + len(code))
    )


def literal_anchor(turn: Intake, code: str) -> Anchor | None:
    """Match the exact unit, including trailing temporal scope, before resolving a target."""
    span = _value_span(turn)
    if not span:
        return None
    segment, start, offset = span
    if not _matches_unit(segment.text, offset, code):
        return None
    literal = segment.text[start : offset + len(code)]
    return Anchor(segment.ref, segment.start + start, literal, "value", "measure")


def _base(turn: Intake, marker: re.Match[str]) -> Intake | None:
    text = turn.text[: marker.start()].rstrip()
    if not text:
        return None
    return prepare(
        text,
        request=turn.request,
        owner=turn.owner,
        branch=turn.branch,
        revision=turn.revision,
        accepted=turn.accepted,
        zone=turn.zone,
        locale=turn.locale,
    )


def report_codes(turn: Intake, codes: set[str]) -> set[str]:
    """The replacement cannot resolve an ambiguous original objective."""
    marker = CORRECTION.search(turn.text)
    base = _base(turn, marker) if marker else turn
    span = _value_span(base) if base else None
    if not span:
        return set()
    segment, _, offset = span
    return {code for code in codes if _matches_unit(segment.text, offset, code)}


def reported_from_turn(cut: Cut, turn: Intake, unit: Unit) -> Reading | None:
    """Locate a single literal for a server-selected unit. Never choose an episode."""
    if not cut.complete or cut.scope.account != turn.owner:
        return None
    found = literal_anchor(turn, unit.code)
    if found is None:
        return None
    candidate = Candidate(turn, Profile.MEMORY, (found,), (("measure", "episode", "report"),))
    return reported(cut, turn, candidate, unit)


@dataclass(frozen=True, slots=True, repr=False)
class ScalarReport:
    amount: Fraction
    mode: Measure | None
    contribution: Reading | None


def interpret_report(cut: Cut, turn: Intake, unit: Unit) -> ScalarReport | None:
    """One direct measurement, never a new definition or a proven episode."""
    if not cut.complete or cut.scope.account != turn.owner or not direct_source(turn):
        return None
    text = turn.text
    marker = CORRECTION.search(text)
    if not marker:
        return _single(cut, turn, unit)
    base = _base(turn, marker)
    if not base or CORRECTION.search(text, marker.end()):
        return None
    original = _single(cut, base, unit)
    if not original:
        return None
    # Consume the entire replacement. No second actor, condition or new unit.
    replacement = text[marker.end() :].rstrip()
    amount = literal_amount(replacement, unit.code, turn.locale)
    if amount is None:
        return None
    contribution = original.contribution
    if contribution:
        statement = contribution.statement
        tail = turn.segments[-1]
        if not statement or marker.end() < tail.start:
            return None
        (first,) = statement.anchors
        segment, _, start, size = first
        statement = replace(
            statement,
            source_digest=sha256(text.encode()).digest(),
            anchors=(
                (segment, "superseded", start, size),
                (tail.ref, "value", marker.end(), len(replacement)),
            ),
        )
        contribution = replace(contribution, amount=amount, statement=statement)
    return ScalarReport(amount, original.mode, contribution)


def _single(cut: Cut, turn: Intake, unit: Unit) -> ScalarReport | None:
    if len(turn.segments) != 1:
        return None
    anchor = literal_anchor(turn, unit.code)
    if not anchor:
        return None
    amount = literal_amount(anchor.quote, unit.code, turn.locale)
    if amount is None:
        return None
    before = turn.text[: anchor.start]
    if not before or not before[-1].isspace():
        return None
    after = turn.text[anchor.start + len(anchor.quote) :]
    if len(re.findall(rf"\b{_DAY}\b", before + " " + after, re.I)) > 1:
        return None
    prefix = _LEADING.sub("", before.strip())
    predicate = _SELF.fullmatch(prefix)
    claim = reported_from_turn(cut, turn, unit) if predicate else None
    role = scalar_role(prefix, action=predicate["target"] if claim and predicate else None)
    if role is None:
        return None
    # Rate notation is a reason to withhold arithmetic, never a conversion
    # factor or an authoritative definition of the objective's dimension.
    if role is Role.LEVEL:
        return ScalarReport(amount, Measure.POSITION, None)
    if role is Role.READING:
        return ScalarReport(amount, Measure.COUNTER, None)
    if re.search(r"[%‰‱/\u2044\u2215]|\b(?:per|percent|percento)\b", unit.code, re.I):
        return ScalarReport(amount, Measure.RATIO, None)
    if role is Role.UNSPECIFIED:
        return ScalarReport(amount, None, None)
    return ScalarReport(amount, Measure.INCREMENT, claim)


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
    amount = literal_amount(literal, unit.code, turn.locale)
    if amount is None:
        return None
    return Reading(
        cut,
        Ref(turn.key(segment, "quantity"), turn.key(segment, f"quantity:{turn.revision}")),
        amount,
        unit,
        None,
        statement=Statement(
            turn.branch,
            turn.request,
            turn.revision,
            turn.accepted.astimezone(UTC),
            turn.zone,
            turn.locale,
            kind,
            act,
            # Same offsets and amount can describe a different day or action.
            # Equality evidence for this task only, never a permission or a log key.
            sha256(turn.text.encode()).digest(),
            tuple(sorted((a.segment, a.role, a.start, len(a.quote)) for a in candidate.anchors)),
        ),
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
    if not cut.complete or current(cut) is not True:
        raise PermissionError("quantity unavailable")
    if (
        type(limit) is not int
        or not isinstance(expected, frozenset)
        or len(expected) > limit
        or not all(isinstance(r, Ref) for r in expected)
        or not isinstance(partitions, frozenset)
        or len(partitions) > limit
        or not all(isinstance(p, Observation) for p in partitions)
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
    if by_origin.keys() != expected:
        raise ValueError("incomplete inventory")
    placements: dict[UUID, tuple[UUID, UUID | None]] = {}
    active_links: list[Confirmation] = []
    for row in by_origin.values():
        if (
            row.corroborates is not None
            or row.confirmation is not None
            or row.statement is not None
        ):
            owner = by_origin.get(row.corroborates) if row.corroborates is not None else None
            if (
                owner is None
                or owner.episode != row.episode
                or owner.part != row.part
                or owner.corroborates is not None
                or owner.confirmation is not None
                or row.confirmation is None
                or not row.confirmation.binds(row, owner)
                or not row.confirmation.current()
            ):
                pending.add(row.origin)
                continue
            active_links.append(row.confirmation)
        # A detached link cannot redefine a producer unit or veto a valid reading.
        if row.unit.dimension != target.dimension:
            raise ValueError("incompatible measurement")
        unit = row.unit
        if conversions.setdefault((unit.code, unit.version), unit.scale) != unit.scale:
            raise ValueError("conflicting conversion")
        if row.confirmation is not None:
            # The witness alone supplies the quantity. A link can add
            # provenance but never fill a missing part or vote twice.
            if row.episode is None or (
                row.part is not None and Observation(row.episode, row.part) not in partitions
            ):
                pending.add(row.origin)
            else:
                sources.add((row.episode, row.origin))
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
        # Different projections may point to the same observation, but it
        # can supply only one admitted position in this inventory.
        if row.observation is not None:
            position = (row.episode, row.part)
            if placements.setdefault(row.observation, position) != position:
                raise ValueError("conflicting observation identity")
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
    if any(not link.current() for link in active_links) or current(cut) is not True:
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
        or claim.confirmation is not None
        or observation.confirmation is not None
        or observation.statement is not None
        or authorized(claim.cut, claim.origin, observation.origin) is not True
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
        claim,
        episode=observation.episode,
        part=observation.part,
        corroborates=observation.origin,
        confirmation=Confirmation(claim, observation, authorized),
    )
