"""H12. Assess an owner-qualified population without accepting or applying an outcome.

Inputs are internal, already authorized snapshots. No names, natural-language
claims, inferred equivalences or permissions are resolved in this module.
"""

from dataclasses import dataclass, replace
from datetime import datetime
from fractions import Fraction
from graphlib import CycleError, TopologicalSorter
from typing import Literal
from uuid import UUID

from .criteria import Bounds, Unit, Verdict
from .estimates import Cohort, Span, minutes, utc


@dataclass(frozen=True, slots=True)
class Range:
    low: Fraction | None
    high: Fraction | None
    include_low: bool = True
    include_high: bool = True

    def __post_init__(self) -> None:
        if (
            (self.low is None and self.high is None)
            or any(type(v) not in (int, Fraction) for v in (self.low, self.high) if v is not None)
            or type(self.include_low) is not bool
            or type(self.include_high) is not bool
            or (
                self.low is not None
                and self.high is not None
                and (
                    self.low > self.high
                    or (self.low == self.high and not (self.include_low and self.include_high))
                )
            )
        ):
            raise ValueError("invalid range")

    def any_count(self, low: int, high: int) -> bool:
        """Check feasibility on the integer lattice without enumerating the range."""
        from math import ceil

        least = low if self.low is None else max(low, ceil(self.low))
        if least == self.low and not self.include_low:
            least += 1
        return least <= high and (
            self.high is None or least < self.high or (least == self.high and self.include_high)
        )

    def decide(self, values: Bounds) -> Verdict:
        if self.include_low and self.include_high:
            return values.within(self.low, self.high)

        def below(n: Fraction) -> bool:
            return self.low is not None and (
                n < self.low or (n == self.low and not self.include_low)
            )

        def above(n: Fraction) -> bool:
            return self.high is not None and (
                n > self.high or (n == self.high and not self.include_high)
            )

        if not below(values.low) and (
            self.high is None or (values.high is not None and not above(values.high))
        ):
            return Verdict.YES
        if (
            above(values.low)
            or (values.high is not None and below(values.high))
            or (values.possible is not None and all(below(n) or above(n) for n in values.possible))
        ):
            return Verdict.NO
        return Verdict.UNKNOWN


@dataclass(frozen=True, slots=True)
class Criterion:
    goal: UUID
    subject: UUID
    revision: UUID
    effective: datetime
    received: datetime
    family: UUID
    unit: str
    authority: UUID
    acceptor: UUID
    target: Range
    # When populated, the entire conversion table belongs to this rule
    # revision. A measurement may name a version but never supply a rate.
    units: tuple[Unit, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "effective", utc(self.effective))
        object.__setattr__(self, "received", utc(self.received))
        if not self.unit.strip() or not all(
            isinstance(v, UUID) and v.int
            for v in (
                self.revision,
                self.goal,
                self.subject,
                self.family,
                self.authority,
                self.acceptor,
            )
        ):
            raise ValueError("invalid criterion")
        if not isinstance(self.units, tuple) or (
            self.units
            and (
                sum(item.code == self.unit for item in self.units) != 1
                or len({item.version for item in self.units}) != len(self.units)
                or len({item.dimension for item in self.units}) != 1
            )
        ):
            raise ValueError("invalid criterion units")


@dataclass(frozen=True, slots=True)
class Basis:
    rule: Criterion
    population: Cohort
    known: datetime
    simulation: bool

    def __post_init__(self) -> None:
        object.__setattr__(self, "known", utc(self.known))
        if (
            self.rule.subject != self.population.subject
            or self.rule.family != self.population.family
            or self.rule.received > self.known
            or type(self.simulation) is not bool
            or (not self.simulation and self.rule.effective > self.population.window.start)
        ):
            raise ValueError("inapplicable criterion")


def resolve(
    goal: UUID,
    population: Cohort,
    known: datetime,
    history: tuple[Criterion, ...],
    *,
    simulate: UUID | None = None,
) -> Basis:
    """One owner's schedule of effective dates. Never splice populations across revisions."""
    cutoff = utc(known)
    by_id: dict[UUID, Criterion] = {}
    for rule in history:
        if rule.received > cutoff:
            continue
        if (
            rule.goal != goal
            or rule.subject != population.subject
            or by_id.setdefault(rule.revision, rule) != rule
        ):
            raise ValueError("conflicting criterion history")
    if simulate is not None:
        if simulate not in by_id:
            raise ValueError("unknown simulation")
        return Basis(by_id[simulate], population, cutoff, True)
    window = population.window
    if any(window.start < r.effective < window.end for r in by_id.values()):
        raise ValueError("separate criterion windows required")
    applicable = [r for r in by_id.values() if r.effective <= window.start]
    if not applicable:
        raise ValueError("no applicable revision")
    latest = max(r.effective for r in applicable)
    candidates = [r for r in applicable if r.effective == latest]
    if len(candidates) != 1:
        raise ValueError("ambiguous revision")
    return Basis(candidates[0], population, cutoff, False)


@dataclass(frozen=True, slots=True)
class Proof:
    """An owner attestation for a specific opportunity. None withdraws a prior outcome."""

    cohort: Cohort
    authority: UUID
    ref: UUID
    revision: int
    received: datetime
    at: datetime
    outcome: bool | None
    goal: UUID
    unit: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "at", utc(self.at))
        object.__setattr__(self, "received", utc(self.received))
        if (
            type(self.revision) is not int
            or self.revision < 1
            or self.received < self.at
            or not self.cohort.window.start <= self.at < self.cohort.window.end
            or not isinstance(self.ref, UUID)
            or not self.ref.int
            or (self.outcome is not None and type(self.outcome) is not bool)
        ):
            raise ValueError("invalid attestation")


@dataclass(frozen=True, slots=True)
class Correspondence:
    """Current owner snapshot, not an equivalence inferred from matching titles.

    Each listed successor takes evidence exclusively from its predecessor.
    Unmapped current units still require their own proofs. Historical proofs
    retain their original population and revision in the assessment.
    """

    basis: Basis
    source: Cohort
    revision: UUID
    received: datetime
    links: tuple[tuple[UUID, UUID], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "received", utc(self.received))
        target = self.basis.population
        if (
            not isinstance(self.revision, UUID)
            or not self.revision.int
            or self.source.revision == target.revision
            or self.source.subject != target.subject
            or self.source.family != target.family
            or self.received > self.basis.known
            or not isinstance(self.links, tuple)
            or not self.links
            or any(
                not isinstance(pair, tuple)
                or len(pair) != 2
                or any(not isinstance(ref, UUID) or not ref.int for ref in pair)
                for pair in self.links
            )
            or len(dict(self.links)) != len(self.links)
            or len({new for _, new in self.links}) != len(self.links)
        ):
            raise ValueError("invalid population correspondence")
        object.__setattr__(self, "links", tuple(sorted(self.links)))


@dataclass(frozen=True, slots=True)
class Assessment:
    basis: Basis
    measure: Bounds
    verdict: Verdict
    evidence: tuple[Proof, ...]
    missing: frozenset[UUID]
    accepted: bool | None = None
    correspondence: Correspondence | None = None

    @property
    def closed(self) -> bool:
        return self.basis.known >= self.basis.population.window.end

    @property
    def request(self) -> tuple[UUID, frozenset[UUID]] | None:
        """Only unresolved units capable of changing the decision need attestation."""
        if (
            self.verdict != Verdict.UNKNOWN
            or not self.missing
            or self.basis.simulation
            or self.measure.high is None
            or not self.basis.rule.target.any_count(int(self.measure.low), int(self.measure.high))
        ):
            return None
        return self.basis.rule.authority, self.missing


def count(
    basis: Basis,
    eligible: frozenset[UUID],
    proofs: tuple[Proof, ...],
    *,
    correspondence: Correspondence | None = None,
) -> Assessment:
    """Resolve the current inventory, including explicitly replaced units.

    A predecessor cannot still count as a separate live opportunity.
    Resolve revisions by the mapped target, keeping the original proof.
    """
    if not isinstance(eligible, frozenset) or any(
        not isinstance(ref, UUID) or not ref.int for ref in eligible
    ):
        raise ValueError("invalid inventory")
    links = dict(correspondence.links) if correspondence else {}
    successors = frozenset(links.values())
    if correspondence and (
        correspondence.basis != basis
        or not successors <= eligible
        or any(old != new and old in eligible for old, new in links.items())
    ):
        raise ValueError("invalid population correspondence")
    current: dict[UUID, Proof] = {}
    conflicts: set[UUID] = set()
    for item in proofs:
        if item.received > basis.known or item.authority != basis.rule.authority:
            continue
        if item.goal != basis.rule.goal or item.unit != basis.rule.unit:
            raise ValueError("unrelated opportunity")
        if item.cohort == basis.population and item.ref in eligible and item.ref not in successors:
            ref = item.ref
        elif (
            correspondence
            and item.cohort == correspondence.source
            and item.ref in links
            and basis.population.window.start <= item.at < basis.population.window.end
        ):
            ref = links[item.ref]
        else:
            raise ValueError("unrelated opportunity")
        old = current.get(ref)
        if old is None or item.revision > old.revision:
            current[ref] = item
            conflicts.discard(ref)
        elif item.revision == old.revision and item != old:
            conflicts.add(ref)
    if conflicts:
        raise ValueError("conflicting attestation")
    missing = eligible.difference(k for k, v in current.items() if v.outcome is not None)
    low = sum(item.outcome is True for item in current.values())
    limits = Bounds(Fraction(low), Fraction(low + len(missing)))
    verdict = basis.rule.target.decide(limits)
    if verdict == Verdict.UNKNOWN and not basis.rule.target.any_count(low, low + len(missing)):
        verdict = Verdict.NO
    if verdict == Verdict.NO and basis.known < basis.population.window.end:
        verdict = Verdict.UNKNOWN
    return Assessment(
        basis,
        limits,
        verdict,
        tuple(current[k] for k in sorted(current)),
        missing,
        correspondence=correspondence,
    )


def acceptance(
    result: Assessment, attested: Assessment, authority: UUID, decision: bool
) -> Assessment:
    """A distinct owner decision bound to the exact evaluation, never a simulation."""
    if (
        result.basis.simulation
        or result.accepted is not None
        or authority != result.basis.rule.acceptor
        or result != attested
        or type(decision) is not bool
        or result.verdict == Verdict.UNKNOWN
    ):
        raise ValueError("unproven acceptance")
    return replace(result, accepted=decision)


@dataclass(frozen=True, slots=True)
class IntervalProof:
    cohort: Cohort
    authority: UUID
    received: datetime
    span: Span
    value: Fraction
    goal: UUID
    unit: str
    unit_version: UUID | None = None


@dataclass(frozen=True, slots=True)
class Maintenance:
    covered: Fraction
    required: Fraction
    verdict: Verdict
    request: tuple[UUID, tuple[Span, ...]] | None = None


def maintenance(basis: Basis, readings: tuple[IntervalProof, ...]) -> Maintenance:
    """Current owner projection. No interpolation between instants, including DST folds."""
    window = basis.population.window
    units = {unit.version: unit for unit in basis.rule.units}
    canonical = next((unit for unit in basis.rule.units if unit.code == basis.rule.unit), None)
    valid: list[Span] = []
    violation = False
    for r in readings:
        if utc(r.received) > basis.known or r.authority != basis.rule.authority:
            continue
        if (
            r.cohort != basis.population
            or r.goal != basis.rule.goal
            or utc(r.received) < r.span.end
            or type(r.value) not in (int, Fraction)
        ):
            raise ValueError("incompatible measurement")
        value = r.value
        if canonical is not None:
            source = units.get(r.unit_version) if r.unit_version else None
            if source is None or r.unit != source.code:
                raise ValueError("incompatible measurement")
            value = source.convert(value, canonical)
        elif r.unit != basis.rule.unit or r.unit_version is not None:
            raise ValueError("incompatible measurement")
        start = max(r.span.start, window.start)
        end = min(r.span.end, window.end)
        if start > end or start >= window.end or (start == end and r.span.start != r.span.end):
            continue
        if basis.rule.target.decide(Bounds(value, value)) == Verdict.NO:
            violation = True
        elif start < end:
            valid.append(Span(start, end))
    total = minutes((window,))
    # Complement the union once. The future remains unknown but can never
    # trigger an evidence request. A decisive violation suppresses all requests.
    elapsed = min(basis.known, window.end)
    cursor = window.start
    gaps: list[Span] = []
    for span in sorted(valid):
        if cursor < span.start:
            gaps.append(Span(cursor, span.start))
        cursor = max(cursor, span.end)
    if cursor < elapsed:
        gaps.append(Span(cursor, elapsed))
    covered = minutes((Span(window.start, max(window.start, elapsed)),)) - minutes(tuple(gaps))
    verdict = Verdict.NO if violation else Verdict.YES if covered == total else Verdict.UNKNOWN
    request = None
    if gaps and not violation and not basis.simulation:
        request = (basis.rule.authority, tuple(gaps))
    return Maintenance(covered, total, verdict, request)


@dataclass(frozen=True, slots=True)
class Requirement:
    ref: UUID
    inputs: frozenset[UUID]
    mode: Literal["all", "any"]


def prerequisites(
    root: UUID, rules: tuple[Requirement, ...], results: dict[UUID, Verdict]
) -> Verdict:
    """Resolve only dependencies of the requested root, never by summing optional work."""
    nodes = {r.ref: r for r in rules}
    if (
        len(nodes) != len(rules)
        or nodes.keys() & results.keys()
        or any(not r.inputs or r.mode not in ("all", "any") for r in rules)
        or any(not isinstance(value, Verdict) for value in results.values())
    ):
        raise ValueError("invalid requirements")
    graph: TopologicalSorter[UUID] = TopologicalSorter()
    todo = [root]
    seen: set[UUID] = set()
    while todo:
        ref = todo.pop()
        if ref in seen:
            continue
        seen.add(ref)
        dependencies = nodes[ref].inputs if ref in nodes else frozenset()
        graph.add(ref, *dependencies)
        todo.extend(dependencies)
    values = results.copy()
    try:
        for ref in graph.static_order():
            if ref not in nodes:
                values.setdefault(ref, Verdict.UNKNOWN)
                continue
            node = nodes[ref]
            states = {values[k] for k in node.inputs}
            decisive = Verdict.NO if node.mode == "all" else Verdict.YES
            if decisive in states:
                values[ref] = decisive
            elif Verdict.UNKNOWN in states:
                values[ref] = Verdict.UNKNOWN
            else:
                values[ref] = Verdict.YES if node.mode == "all" else Verdict.NO
    except CycleError as error:
        raise ValueError("cyclic requirements") from error
    return values[root]


@dataclass(frozen=True, slots=True)
class Rubric:
    scale: UUID
    revision: UUID
    difficulty: UUID
    assessor: UUID
    # The owner supplies a complete ordering, or none for a descriptive scale.
    levels: tuple[UUID, ...] | None

    def __post_init__(self) -> None:
        if self.levels is not None and (
            not self.levels or len(set(self.levels)) != len(self.levels)
        ):
            raise ValueError("invalid rubric")


@dataclass(frozen=True, slots=True)
class Review:
    subject: UUID
    measure: UUID
    rubric: Rubric
    level: UUID
    practice_minutes: Fraction
    window: Span

    def __post_init__(self) -> None:
        if (
            type(self.practice_minutes) not in (int, Fraction)
            or self.practice_minutes < 0
            or self.window.start == self.window.end
            or (self.rubric.levels is not None and self.level not in self.rubric.levels)
        ):
            raise ValueError("invalid review")


@dataclass(frozen=True, slots=True)
class Progress:
    practice_change: Fraction
    level: Literal["lower", "same", "higher"] | None


def progress(before: Review, after: Review) -> Progress:
    """Inputs are comparable practice totals. Skill comparability needs its own proof."""
    if (
        before.subject != after.subject
        or before.measure != after.measure
        or before.window.end > after.window.start
    ):
        raise ValueError("incompatible reviews")
    change = after.practice_minutes - before.practice_minutes
    levels = before.rubric.levels
    if before.rubric != after.rubric or levels is None:
        return Progress(change, None)
    a, b = levels.index(before.level), levels.index(after.level)
    return Progress(change, "lower" if b < a else "higher" if b > a else "same")
