"""Bounded read-only course profile. Local source snapshots carry no contact rights."""

import asyncio
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from functools import cached_property
from uuid import UUID, uuid5

from dante.modules.intelligence.application.attention import Opportunity, Origin, digest
from dante.modules.intelligence.application.automation import Cause
from dante.modules.temporal.course_plan import Problem, Witness, solve, verify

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


def permitted(record: Candidate, policy: Catalog, owner: Owner, now: datetime) -> bool:
    if isinstance(record, Interest):
        return (
            now < policy.until
            and record.origin in policy.origins
            and record.opportunity.eligible(owner.person, now)
        )
    p = record.problem
    return (
        now < policy.until
        and record.origin in policy.origins
        and record.opportunity.eligible(owner.person, now)
        and p.complete is True
        and (p.total, p.maximum, p.preparation, p.exact_count) == (120, 60, 10, 2)
        and len(p.slots) == 2
        and p.slots[0].end <= p.slots[1].start
        and not p.prohibited
    )


def prepare(record: Candidate, seconds: float) -> Proof | None:
    if isinstance(record, Interest):
        return record
    result = solve(record.problem, seconds=seconds)
    if result.witness is None:
        return None
    return verify(record.problem, result.witness.sittings)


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
        batch = []
        for page in pages:
            source = page.source
            unique: dict[tuple[UUID, UUID], Candidate] = {}
            for record in page.records:
                if (
                    not isinstance(record.opportunity.cause_ref, UUID)
                    or record.opportunity.cause_ref in outputs
                    or record.opportunity.topic != self.topic
                    or not permitted(record, policy, f.owner, now)
                ):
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
                for key, record in unique.items():
                    by_key.setdefault(key, record)
                    batch.append(record.opportunity)
        return tuple(
            by_key[o.key, o.material] for o in digest(batch, f.owner.person, now)[: policy.batch]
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
            for row in rows:
                proof = await asyncio.to_thread(prepare, row, policy.seconds / len(rows))
                if proof:
                    results.append((row, proof))
            return tuple(results)
        finally:
            self._running.remove(owner)
