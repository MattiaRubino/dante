"""Bounded read-only course profile. Local source snapshots carry no contact rights."""

import asyncio
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import StrEnum
from functools import cached_property
from time import monotonic
from uuid import UUID, uuid5

from dante.modules.chat.plan_method import MethodEvidence
from dante.modules.intelligence.application.attention import (
    DiscoveryBasis,
    Opportunity,
    Origin,
    digest,
)
from dante.modules.intelligence.application.automation import Cause
from dante.modules.temporal.course_plan import Problem, Witness, solve, verified_return

from .authority import Fence, Owner

COURSES = UUID("d712fa6a-b456-4133-9bc5-31261392e36a")


INTERESTS = UUID("c611e25a-f1d7-434f-8ae6-cbf614ae188e")


class Signal(StrEnum):
    DUPLICATE = "duplicate"
    ISOLATED = "isolated"
    BLOCKED = "blocked"
    ELIGIBLE = "eligible"
    PUBLISHED = "published"
    DISMISSED = "dismissed"
    SNOOZED = "snoozed"
    DISABLED = "disabled"
    RECHECK = "recheck"
    EXPIRED = "expired"


@dataclass(frozen=True)
class Course:
    """Source certifies membership, daytime slots, period and method; no chat inference."""

    target: UUID
    period: UUID
    problem: Problem
    until: datetime
    origin: Origin
    cause: Cause
    cause_ref: UUID
    method_evidence: MethodEvidence | None = field(default=None, repr=False)
    discovery: DiscoveryBasis | None = field(default=None, repr=False)

    @cached_property
    def opportunity(self) -> Opportunity:
        p = self.problem
        # A re-index, title change or new provider does not change the choice.
        material = uuid5(
            p.method,
            json.dumps(
                (
                    p.zone,
                    [(slot.start.isoformat(), slot.end.isoformat()) for slot in p.slots],
                    sorted(p.prohibited),
                    p.total,
                    p.minimum,
                    p.maximum,
                    p.preparation,
                    p.exact_count,
                )
            ),
        )
        return Opportunity(
            p.owner,
            p.owner,
            COURSES,
            self.target,
            self.period,
            material,
            self.origin,
            self.cause,
            self.cause_ref,
            min(self.until, min(s.start for s in p.slots)),
            p.total,
        )


@dataclass(frozen=True, slots=True)
class Catalog:
    revision: UUID
    until: datetime
    sources: frozenset[UUID]
    origins: frozenset[Origin]
    per_source: int
    batch: int
    seconds: float
    # The source supplies a generation only when personal evidence contributed.
    memory_generation: int | None = None

    def __post_init__(self) -> None:
        if (
            self.until.utcoffset() is None
            or (self.memory_generation is not None and self.memory_generation < 1)
            or type(self.seconds) is bool
            or not 0 < self.seconds <= 3
            or not 1 <= self.per_source <= self.batch <= 32
            or len(self.sources) > 32
        ):
            raise ValueError("unbounded catalog")


@dataclass(frozen=True, slots=True)
class Interest:
    """Plain informational discovery certified relevant by the local owner source."""

    opportunity: Opportunity
    title: str
    detail: str
    discovery: DiscoveryBasis | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.opportunity.topic != INTERESTS or any(
            not text.strip() or len(text) > maximum or not text.isprintable()
            for text, maximum in ((self.title, 100), (self.detail, 280))
        ):
            raise ValueError("invalid interest")

    @property
    def origin(self) -> Origin:
        return self.opportunity.origin

    @property
    def until(self) -> datetime:
        return self.opportunity.deadline


type Candidate = Course | Interest
type Proof = Witness | Interest


@dataclass(frozen=True, slots=True)
class Snapshot:
    source: UUID
    records: tuple[Candidate, ...]


def _renderable(record: Candidate) -> bool:
    if isinstance(record, Interest):
        return True
    p = record.problem
    return (
        record.method_evidence is None
        and p.complete is True
        # The panel can re-read the proposed intervals, not a site itinerary.
        and (p.supply is None or p.supply.route is None)
        and (p.total, p.maximum, p.preparation, p.exact_count) == (120, 60, 10, 2)
        and len(p.slots) == 2
        and p.slots[0].end <= p.slots[1].start
        and not p.prohibited
    )


def prepare(record: Candidate, seconds: float) -> Proof | None:
    if isinstance(record, Interest):
        return record
    if record.method_evidence is not None:
        return None
    result = solve(record.problem, seconds=seconds)
    return result.witness if verified_return(record.problem, result, None) else None


def _prepare_before(row: Candidate, budget: float, deadline: float) -> Proof | None:
    # Executor queue time is charged to the same decision. Do not start a
    # search after expiry and do not deliver a late verification.
    remaining = min(budget, deadline - monotonic())
    if remaining <= 0:
        return None
    proof = prepare(row, remaining)
    return proof if monotonic() < deadline else None


@dataclass(slots=True)
class Coordinator:
    """Host port. Both callbacks read immutable local snapshots without network I/O."""

    policy: Callable[[Fence], Catalog | None]
    read: Callable[[Fence, UUID, frozenset[Origin]], Snapshot | None]
    topic: UUID = COURSES
    counts: Counter[Signal] = field(default_factory=Counter, init=False)
    _running: set[Owner] = field(default_factory=set, init=False)

    def snapshots(self, f: Fence, policy: Catalog, isolated: set[UUID]) -> tuple[Snapshot, ...]:
        pages = []
        for source in sorted(policy.sources):
            try:
                page = self.read(f, source, policy.origins)
            except TimeoutError, ConnectionError:
                isolated.add(source)
                self.counts[Signal.ISOLATED] += 1
                continue
            if page is None or page.source != source or len(page.records) > 512:
                isolated.add(source)
                self.counts[Signal.ISOLATED] += 1
                continue
            pages.append(page)
        return tuple(pages)

    def candidates(
        self,
        f: Fence,
        policy: Catalog,
        now: datetime,
        isolated: set[UUID],
        pages: tuple[Snapshot, ...],
        outputs: frozenset[UUID],
    ) -> tuple[Candidate, ...]:
        by_key: dict[tuple[UUID, UUID], Candidate] = {}
        if now >= policy.until:
            return ()
        batch = []
        # A method is resolved only within this snapshot. Never let a bare alias,
        # missing note or different adoption win by discovery order.
        # Aliases must attest the same effective problem. Presentation identity
        # deliberately omits technical revisions and cannot authorize planning.
        bindings: dict[UUID, tuple[Problem, bool]] = {}
        disputed: set[UUID] = set()
        resolved: dict[int, Course | None] = {}
        for page in pages:
            source = page.source
            unique: dict[tuple[UUID, UUID], Candidate] = {}
            local: dict[UUID, tuple[Problem, bool]] = {}
            blocked: set[UUID] = set()
            for record in page.records:
                if (
                    not isinstance(record.opportunity.cause_ref, UUID)
                    or record.opportunity.cause_ref in outputs
                    or (
                        record.discovery is not None
                        and not record.discovery.direct(
                            record.opportunity,
                            policy.revision,
                            policy.memory_generation,
                            now,
                            outputs,
                        )
                    )
                    or record.opportunity.topic != self.topic
                    or record.origin not in policy.origins
                    or not record.opportunity.eligible(f.owner.person, now)
                ):
                    self.counts[Signal.BLOCKED] += 1
                    continue
                if isinstance(record, Course):
                    target = record.opportunity.key
                    adopted = record.method_evidence is not None
                    if record.method_evidence is not None:
                        identity = id(record)
                        if identity not in resolved:
                            problem = record.method_evidence.bind(
                                record.problem, "private_panel", now
                            )
                            resolved[identity] = (
                                replace(record, problem=problem, method_evidence=None)
                                if problem is not None
                                else None
                            )
                        bound = resolved[identity]
                        if bound is None:
                            blocked.add(target)
                            self.counts[Signal.BLOCKED] += 1
                            continue
                        record = bound
                    binding = record.problem, adopted
                    if local.setdefault(target, binding) != binding:
                        blocked.add(target)
                if not _renderable(record):
                    self.counts[Signal.BLOCKED] += 1
                    continue
                item = record.opportunity
                key = item.key, item.material
                if key in unique or key in by_key:
                    self.counts[Signal.DUPLICATE] += 1
                previous = unique.get(key)
                if previous is not None and previous.until != record.until:
                    # An alias with a different limit cannot extend usefulness.
                    unique[key] = min(previous, record, key=lambda r: r.until)
                else:
                    unique.setdefault(key, record)
                if len(unique) > policy.per_source:
                    isolated.add(source)
                    self.counts[Signal.ISOLATED] += 1
                    break
            else:
                disputed.update(blocked)
                for target, binding in local.items():
                    if bindings.setdefault(target, binding) != binding:
                        disputed.add(target)
                for key, record in unique.items():
                    by_key.setdefault(key, record)
                    batch.append(record.opportunity)
        return tuple(
            by_key[o.key, o.material]
            for o in digest(
                (item for item in batch if item.key not in disputed), f.owner.person, now
            )[: policy.batch]
        )

    async def compute(
        self, owner: Owner, rows: tuple[Candidate, ...], policy: Catalog
    ) -> tuple[tuple[Candidate, Proof], ...]:
        # Never hold account/Temporal locks or a DB connection while solving.
        if not rows:
            return ()
        if owner in self._running:
            self.counts[Signal.ISOLATED] += 1
            return ()
        self._running.add(owner)
        try:
            results = []
            deadline = monotonic() + policy.seconds
            for row in rows:
                if monotonic() >= deadline:
                    return ()
                proof = await asyncio.to_thread(
                    _prepare_before, row, policy.seconds / len(rows), deadline
                )
                if monotonic() >= deadline:
                    return ()
                if proof:
                    results.append((row, proof))
            return tuple(results)
        finally:
            self._running.remove(owner)
