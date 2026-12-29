"""Request-local proof groups. Discovery, completeness and presentation are separate."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from graphlib import CycleError, TopologicalSorter
from typing import override
from uuid import UUID, uuid7

from dante.modules.intelligence.contracts.context import ContextPlan, InformationGuarantee
from dante.modules.intelligence.contracts.references import ReferenceBindingRequirement
from dante.modules.intelligence.contracts.retrieval import RetrievalPlan


class Gap(StrEnum):
    UNAVAILABLE = "unavailable"
    INCOMPLETE = "incomplete"
    STALE = "stale"
    CYCLE = "cycle"
    BUDGET = "budget"
    CHALLENGE = "challenge"
    CONFLICT = "conflict"


@dataclass(frozen=True, slots=True)
class SourceSlice:
    source: UUID
    revision: bytes = field(repr=False)
    advertised: InformationGuarantee
    achieved: InformationGuarantee
    exhausted: bool
    gaps: frozenset[Gap] = frozenset()
    allow_count: bool = False
    edition: UUID | None = None

    @property
    def valid(self) -> bool:
        # Validate before comparing duplicate slices. Ints and strings can
        # otherwise compare equal to an authorization flag or enum.
        return (
            isinstance(self.source, UUID)
            and (self.edition is None or isinstance(self.edition, UUID))
            and isinstance(self.revision, bytes)
            and bool(self.revision)
            and isinstance(self.achieved, InformationGuarantee)
            and isinstance(self.advertised, InformationGuarantee)
            and type(self.exhausted) is bool
            and type(self.allow_count) is bool
            and isinstance(self.gaps, frozenset)
            and all(isinstance(g, Gap) for g in self.gaps)
            and (
                self.achieved is not InformationGuarantee.EXACT
                or self.advertised is InformationGuarantee.EXACT
            )
            and (
                self.achieved is not InformationGuarantee.BOUNDED_COMPLETE
                or self.advertised
                in (InformationGuarantee.EXACT, InformationGuarantee.BOUNDED_COMPLETE)
            )
        )

    @property
    def closed(self) -> bool:
        strong = {InformationGuarantee.EXACT, InformationGuarantee.BOUNDED_COMPLETE}
        return (
            self.valid
            and self.exhausted
            and not self.gaps
            and self.advertised in strong
            and self.achieved in strong
        )


@dataclass(frozen=True, slots=True)
class EvidenceBundle:
    need: UUID
    sources: tuple[SourceSlice, ...]
    support: frozenset[UUID]
    counter: frozenset[UUID]
    required: frozenset[UUID]
    unresolved: frozenset[Gap]

    @property
    def valid(self) -> bool:
        """Check representation before comparing two authority snapshots.

        A typed but partial inventory can still support individual examples.
        """
        return (
            isinstance(self.need, UUID)
            and isinstance(self.sources, tuple)
            and all(isinstance(s, SourceSlice) and s.valid for s in self.sources)
            and all(
                isinstance(group, frozenset) and all(isinstance(ref, UUID) for ref in group)
                for group in (self.support, self.counter, self.required)
            )
            and isinstance(self.unresolved, frozenset)
            and all(isinstance(gap, Gap) for gap in self.unresolved)
        )

    def covers(self, refs: frozenset[UUID]) -> bool:
        return (
            not self.unresolved
            and self.required | self.counter <= refs
            and self.support | self.counter == refs
        )

    @property
    def complete(self) -> bool:
        if not self.sources or self.unresolved or not self.valid:
            return False
        # A repeated identical slice is harmless. Distinct cuts or grants
        # for one source cannot form a single authoritative inventory.
        seen: dict[UUID, SourceSlice] = {}
        for source in self.sources:
            if not source.closed or seen.setdefault(source.source, source) != source:
                return False
        return True

    def count(self) -> int | None:
        if not self.complete or not all(source.allow_count is True for source in self.sources):
            return None
        return len(self.support)


def dialogue_objective(purpose: str) -> str:
    return "authorized dialogue" if purpose == "dialogue" else "interpret masked current turn"


def plan_for_dialogue(
    context: ContextPlan, *, identity: RetrievalPlan | None = None
) -> RetrievalPlan:
    """Derive the policy from the work. On recheck reuse only opaque identities."""
    limits = context.resource_constraints
    return RetrievalPlan(
        plan_id=identity.plan_id if identity else uuid7(),
        work_id=context.work_id,
        work_revision=context.work_revision,
        context_plan_id=context.plan_id,
        context_plan_revision=context.revision,
        information_need_ids=context.information_need_ids,
        strategy_ids=identity.strategy_ids
        if identity
        else tuple(uuid7() for _ in context.information_need_ids),
        purpose=context.purpose,
        reality_scope=context.reality_scope,
        reference_requirement=ReferenceBindingRequirement.UNIQUE_IN_SCOPE,
        eligible_source_classes=("dialogue.branch",),
        excluded_source_classes=("timeline", "memory", "attachment", "external"),
        required_guarantee=InformationGuarantee.BEST_EFFORT,
        freshness_requirement="before_dispatch_and_delivery",
        coherence_requirement="same_owner_branch_cut",
        fidelity_requirement="verbatim_protected_group",
        permitted_transformations=("complete_assistant_sentences",),
        max_candidates=limits.max_fragments,
        max_refinements=limits.max_refinements,
        budget_units=limits.max_bytes,
    )


class Predicate(StrEnum):
    REPORTED_DEADLINE = "reported_deadline"
    METHOD = "method"
    PURCHASE = "purchase"
    POSSESSION = "possession"
    OCCUPIED = "occupied"


class Effect(StrEnum):
    REPORTED_DEADLINE = "reported_deadline"
    METHOD = "method"
    PURCHASE = "purchase"
    HOLDS = "holds"
    TRANSFER = "transfer"
    OCCUPIED = "occupied"
    CORRECTION = "correction"


@dataclass(frozen=True, slots=True)
class Adoption:
    """One owner-selected edition. The decision and technical snapshot may change independently."""

    source: UUID
    edition: UUID
    decision: UUID
    starts: datetime
    until: datetime | None
    recorded: datetime
    required: frozenset[UUID] = frozenset()

    def __post_init__(self) -> None:
        if (
            not all(isinstance(v, UUID) for v in (self.source, self.edition, self.decision))
            or not isinstance(self.required, frozenset)
            or not all(isinstance(ref, UUID) for ref in self.required)
        ):
            raise ValueError("invalid_adoption")
        for name in ("starts", "recorded", "until"):
            instant = getattr(self, name)
            if instant is None and name == "until":
                continue
            if not isinstance(instant, datetime) or instant.utcoffset() is None:
                raise ValueError("invalid_adoption")
            object.__setattr__(self, name, instant.astimezone(UTC))
        if self.until is not None and self.until <= self.starts:
            raise ValueError("invalid_adoption")

    def applies(self, edition: UUID | None, at: datetime, known: datetime) -> bool:
        return (
            isinstance(edition, UUID)
            and self.edition == edition
            and self.recorded <= known
            and self.starts <= at
            and (self.until is None or at < self.until)
        )


@dataclass(frozen=True, slots=True)
class Need:
    ref: UUID
    owner: UUID
    subject: UUID
    purpose: str
    sources: frozenset[UUID]
    at: datetime
    known: datetime
    predicate: Predicate
    adoptions: tuple[Adoption, ...] = ()

    def __post_init__(self) -> None:
        if (
            not all(isinstance(v, UUID) for v in (self.ref, self.owner, self.subject))
            or not isinstance(self.sources, frozenset)
            or not self.sources
            or not all(isinstance(v, UUID) for v in self.sources)
            or not isinstance(self.predicate, Predicate)
            or not isinstance(self.purpose, str)
            or not self.purpose.strip()
            or self.at.utcoffset() is None
            or self.known.utcoffset() is None
        ):
            raise ValueError("unscoped need")
        if (
            not isinstance(self.adoptions, tuple)
            or any(
                not isinstance(a, Adoption) or a.source not in self.sources for a in self.adoptions
            )
            or len({a.source for a in self.adoptions}) != len(self.adoptions)
        ):
            raise ValueError("ambiguous_adoption")
        # A civil clock may repeat. Equality, ordering and hashing must agree on instants.
        object.__setattr__(self, "at", self.at.astimezone(UTC))
        object.__setattr__(self, "known", self.known.astimezone(UTC))

    def adoption(self, source: UUID) -> Adoption | None:
        return next((a for a in self.adoptions if a.source == source), None)

    def accepts(self, source: UUID, edition: UUID | None) -> bool:
        binding = self.adoption(source)
        return binding.applies(edition, self.at, self.known) if binding else edition is None


@dataclass(frozen=True, slots=True)
class Fact:
    ref: UUID
    root: UUID
    effect: Effect
    effective: datetime
    recorded: datetime
    # Owner-provided succession and mandatory dependencies, never inferred from rank.
    replaces: frozenset[UUID] = frozenset()
    requires: frozenset[UUID] = frozenset()

    def __post_init__(self) -> None:
        if (
            not isinstance(self.ref, UUID)
            or not isinstance(self.root, UUID)
            or not isinstance(self.requires, frozenset)
            or not isinstance(self.replaces, frozenset)
            or not all(isinstance(v, UUID) for v in self.requires | self.replaces)
            or not isinstance(self.effect, Effect)
            or self.effective.utcoffset() is None
            or self.recorded.utcoffset() is None
        ):
            raise ValueError("unversioned fact")
        object.__setattr__(self, "effective", self.effective.astimezone(UTC))
        object.__setattr__(self, "recorded", self.recorded.astimezone(UTC))


@dataclass(frozen=True, slots=True, kw_only=True, repr=False)
class Deadline(Fact):
    """What one source reports, never a resolved deadline or a command."""

    due: date

    @override
    def __post_init__(self) -> None:
        Fact.__post_init__(self)
        if self.effect is not Effect.REPORTED_DEADLINE:
            raise ValueError("invalid_deadline")
        if isinstance(self.due, datetime):
            if self.due.utcoffset() is None:
                raise ValueError("unscoped_deadline")
            object.__setattr__(self, "due", self.due.astimezone(UTC))
        elif type(self.due) is not date:
            raise ValueError("invalid_deadline")


@dataclass(frozen=True, slots=True, kw_only=True, repr=False)
class MethodClause(Fact):
    """Complete effective terms of one clause, including a replacement when applicable."""

    minimum: int
    maximum: int
    preparation: int
    exact_count: int | None = None

    @property
    def limits(self) -> tuple[int, int, int, int | None]:
        return self.minimum, self.maximum, self.preparation, self.exact_count

    @override
    def __post_init__(self) -> None:
        Fact.__post_init__(self)
        if (
            self.effect is not Effect.METHOD
            or any(type(n) is not int for n in (self.minimum, self.maximum, self.preparation))
            or not 1 <= self.minimum <= self.maximum <= 1440
            or not 0 <= self.preparation <= 1440
            or (
                self.exact_count is not None
                and (type(self.exact_count) is not int or not 1 <= self.exact_count <= 100)
            )
        ):
            raise ValueError("invalid_method_clause")


@dataclass(frozen=True, slots=True)
class Reading:
    need: Need
    source: SourceSlice
    facts: tuple[Fact, ...] = field(repr=False)

    def covers_adoption(self, binding: Adoption) -> bool:
        """A missing exception cannot be supplied by another source or a later edition."""
        if (
            binding.source != self.source.source
            or not binding.applies(self.source.edition, self.need.at, self.need.known)
            or not self.source.closed
        ):
            return False
        missing = set(binding.required)
        for fact in self.facts:
            if fact.recorded <= self.need.known and fact.effective <= self.need.at:
                if not binding.required.isdisjoint(fact.replaces):
                    return False
                missing.discard(fact.ref)
        return not missing


def evaluate(
    need: Need, readings: tuple[Reading, ...], *, coherent: bool = False
) -> EvidenceBundle:
    return resolve_facts(need, readings, coherent=coherent)[0]


def resolve_facts(
    need: Need,
    readings: tuple[Reading, ...],
    *,
    coherent: bool = False,
    through: datetime | None = None,
) -> tuple[EvidenceBundle, tuple[Fact, ...]]:
    """Evaluate native, pre-authorized facts for one predicate at two clocks.

    A sale challenges possession, not the historical purchase. The owner must
    attest a common cut before combining distinct sources into a closed claim.
    """
    return _resolve(need, readings, coherent=coherent, through=through, compare_reports=False)


def _resolve(
    need: Need,
    readings: tuple[Reading, ...],
    *,
    coherent: bool,
    through: datetime | None,
    compare_reports: bool,
) -> tuple[EvidenceBundle, tuple[Fact, ...]]:
    admitted: dict[UUID, Reading] = {}
    local_refs: dict[UUID, set[UUID]] = {}
    gaps = set()
    facts: dict[UUID, Fact] = {}
    bindings = {a.source: a for a in need.adoptions}
    for reading in readings:
        scope = reading.source
        if reading.need != need or scope.source not in need.sources:
            continue
        binding = bindings.get(scope.source)
        if binding is None:
            if scope.edition is not None:
                continue
        elif not binding.applies(scope.edition, need.at, need.known):
            # Other editions may be discoverable but cannot supply plan evidence.
            continue
        if not scope.valid:
            gaps.add(Gap.CONFLICT)
            continue
        if scope.source in admitted:
            if reading != admitted[scope.source]:
                gaps.add(Gap.CONFLICT)
            continue
        admitted[scope.source] = reading
        gaps.update(scope.gaps)
        if not scope.revision or scope.gaps & {Gap.STALE, Gap.UNAVAILABLE}:
            gaps.add(Gap.STALE)
            continue
        if binding and not reading.covers_adoption(binding):
            gaps.add(Gap.CHALLENGE)
            continue
        if not isinstance(reading.facts, tuple) or not all(
            isinstance(f, Fact) for f in reading.facts
        ):
            gaps.add(Gap.CHALLENGE)
            continue
        local = local_refs[scope.source] = set()
        for fact in reading.facts:
            if fact.recorded > need.known:
                continue
            if fact.effective > need.at:
                if through is not None and fact.effective < through:
                    # A single valuation cannot govern both sides of a change.
                    gaps.add(Gap.CHALLENGE)
                continue
            local.add(fact.ref)
            if facts.setdefault(fact.ref, fact) != fact:
                gaps.add(Gap.CONFLICT)
    if not admitted or admitted.keys() != need.sources:
        gaps.add(Gap.INCOMPLETE)
    if not bindings.keys() <= admitted.keys():
        gaps.add(Gap.CHALLENGE)
    if len(admitted) > 1 and coherent is not True:
        gaps.add(Gap.STALE)
    superseded: set[UUID] = set()
    for fact in facts.values():
        if not fact.requires | fact.replaces <= facts.keys():
            gaps.add(Gap.CHALLENGE)
        superseded.update(fact.replaces)
    if need.predicate in {Predicate.METHOD, Predicate.REPORTED_DEADLINE}:
        # A complete owner report carries its own amendments. Another
        # publisher cannot fill in a missing term or retract a peer's terms.
        expected = MethodClause if need.predicate is Predicate.METHOD else Deadline
        for refs in local_refs.values():
            if not any(isinstance(facts[ref], expected) for ref in refs - superseded):
                gaps.add(Gap.CHALLENGE)
            for ref in refs:
                item = facts[ref]
                if not (item.requires | item.replaces) <= refs:
                    gaps.add(Gap.CHALLENGE)
    if any(not a.required.isdisjoint(superseded) for a in need.adoptions):
        gaps.add(Gap.CHALLENGE)
    # Reject cycles and partial dependency chains before reducing by origin.
    try:
        TopologicalSorter({k: f.requires | f.replaces for k, f in facts.items()}).prepare()
    except CycleError:
        gaps.add(Gap.CYCLE)
    positive = set()
    negative = set()
    confirms = {
        Predicate.METHOD: Effect.METHOD,
        Predicate.REPORTED_DEADLINE: Effect.REPORTED_DEADLINE,
        Predicate.PURCHASE: Effect.PURCHASE,
        Predicate.POSSESSION: Effect.HOLDS,
        Predicate.OCCUPIED: Effect.OCCUPIED,
    }
    terms: MethodClause | None = None
    due: date | None = None
    if need.predicate is Predicate.METHOD and (
        not need.adoptions or bindings.keys() != need.sources
    ):
        gaps.add(Gap.CHALLENGE)
    for ref, fact in facts.items():
        if ref in superseded:
            continue
        if need.predicate is Predicate.METHOD and fact.effect is not Effect.CORRECTION:
            if not isinstance(fact, MethodClause):
                gaps.add(Gap.CHALLENGE)
            elif terms is None:
                terms = fact
            elif terms.limits != fact.limits:
                gaps.add(Gap.CONFLICT)
        if need.predicate is Predicate.REPORTED_DEADLINE and fact.effect is not Effect.CORRECTION:
            if not isinstance(fact, Deadline):
                gaps.add(Gap.CHALLENGE)
            elif due is None:
                due = fact.due
            elif not compare_reports and fact.due != due:
                gaps.add(Gap.CONFLICT)
        if fact.requires & superseded:
            gaps.add(Gap.CHALLENGE)
        if fact.effect == confirms[need.predicate]:
            positive.add(fact.root)
        if fact.effect == Effect.CORRECTION or (
            fact.effect == Effect.TRANSFER and need.predicate == Predicate.POSSESSION
        ):
            negative.add(fact.root)
    if positive and negative:
        gaps.add(Gap.CONFLICT)
    if gaps & {Gap.CHALLENGE, Gap.CYCLE, Gap.CONFLICT, Gap.STALE}:
        positive.clear()
    bundle = EvidenceBundle(
        need.ref,
        tuple(r.source for r in admitted.values()),
        frozenset(positive),
        frozenset(negative),
        frozenset(facts),
        frozenset(gaps),
    )
    if not positive or negative or not bundle.complete:
        return bundle, ()
    return bundle, tuple(
        f
        for ref, f in facts.items()
        if ref not in superseded and f.effect is confirms[need.predicate]
    )


def deadline_conflict(
    need: Need, readings: tuple[Reading, ...], *, coherent: bool
) -> tuple[date, ...] | None:
    """Compare reports in a single owner-authorized peer group, not their ranks."""
    if need.predicate is not Predicate.REPORTED_DEADLINE or len(need.sources) < 2:
        return None
    bundle, live = _resolve(need, readings, coherent=coherent, through=None, compare_reports=True)
    if not live:
        return None
    # Each source must still attest a live value. A retraction from one
    # authority cannot rewrite a different authority's report.
    refs = {f.ref for f in live}
    slices = {s.source: s for s in bundle.sources}
    by_source: dict[UUID, dict[UUID, date]] = {}
    origins: dict[UUID, date] = {}
    for r in readings:
        key = r.source.source
        if key in by_source or r.need != need or slices.get(key) != r.source:
            continue
        reports: dict[UUID, date] = {}
        by_source[key] = reports
        for f in r.facts:
            if f.recorded > need.known or f.effective > need.at:
                continue
            if f.ref not in refs:
                continue
            if not isinstance(f, Deadline) or origins.setdefault(f.root, f.due) != f.due:
                return None
            reports[f.root] = f.due
        if len(set(reports.values())) != 1:
            return None
    values = set(origins.values())
    if by_source.keys() != need.sources or len(values) < 2 or len({type(d) for d in values}) != 1:
        return None
    return tuple(sorted(values))
