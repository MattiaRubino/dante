"""Private operational reporting. Logical identities stay out of aggregate outputs."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from fractions import Fraction
from uuid import UUID

from .attention import Evidence, absolute_time, coverage_bounds


@dataclass(frozen=True, slots=True, repr=False)
class ActivitySample:
    """One owner's durable work identity and observations in their own namespaces."""

    work: UUID
    attempts: tuple[UUID, ...]
    reads: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class Population:
    work: int
    attempts: int
    reads: int


def population(samples: Iterable[ActivitySample]) -> Population:
    """Repeated reads of the same ledger, including overlapping pages, are idempotent."""
    work = set()
    attempts: set[tuple[UUID, UUID]] = set()
    reads: set[tuple[UUID, UUID]] = set()
    for sample in samples:
        work.add(sample.work)
        attempts.update((sample.work, ref) for ref in sample.attempts)
        reads.update((sample.work, ref) for ref in sample.reads)
    return Population(len(work), len(attempts), len(reads))


class Stage(StrEnum):
    CHECK = "check"
    PUBLICATION = "publication"
    VISIBILITY = "visibility"


class Exclusion(StrEnum):
    STOPPED = "stopped"
    NOT_TRIGGERED = "not_triggered"
    SUPERSEDED = "superseded"


@dataclass(frozen=True, slots=True, repr=False)
class Obligation:
    work: UUID
    occasion: UUID
    stage: Stage
    deadline: datetime
    excluded: Exclusion | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.stage, Stage) or (
            self.excluded is not None and not isinstance(self.excluded, Exclusion)
        ):
            raise ValueError("invalid_class")
        object.__setattr__(self, "deadline", absolute_time(self.deadline))


@dataclass(frozen=True, slots=True, repr=False)
class Finding:
    """Owner-confirmed revision. A missing outcome is a proven miss only with explicit proof."""

    obligation: Obligation
    revision: int
    known: datetime
    happened: datetime | None
    missed: bool = False

    def __post_init__(self) -> None:
        known = absolute_time(self.known)
        object.__setattr__(self, "known", known)
        if self.happened is not None:
            object.__setattr__(self, "happened", absolute_time(self.happened))
        if (
            type(self.revision) is not int
            or self.revision < 1
            or type(self.missed) is not bool
            or self.obligation.excluded is not None
            or (self.happened is not None and self.happened > known)
            or (self.missed and (self.happened is not None or known < self.obligation.deadline))
        ):
            raise ValueError("invalid_finding")

    @property
    def outcome(self) -> Evidence:
        if self.happened is not None:
            return Evidence.TIMELY if self.happened < self.obligation.deadline else Evidence.LATE
        return Evidence.MISSED if self.missed else Evidence.UNKNOWN


class Qualification(StrEnum):
    MEASURED = "measured"
    NOT_APPLICABLE = "not_applicable"
    INCOMPLETE = "incomplete"


@dataclass(frozen=True, slots=True)
class Report:
    stage: Stage
    start: datetime
    end: datetime
    as_of: datetime
    status: Qualification
    due: int
    timely: int
    late: int
    missed: int
    unknown: int
    excluded: tuple[tuple[Exclusion, int], ...]
    bounds: tuple[Fraction, Fraction] | None
    check_telemetry: bool


def report(
    obligations: Iterable[Obligation],
    facts: Iterable[Finding],
    *,
    stage: Stage,
    start: datetime,
    end: datetime,
    as_of: datetime,
    complete: bool,
    heartbeat: bool,
) -> Report:
    """Rebuild a closed cohort by deadline, never increment counters during replay."""
    start, end, as_of = map(absolute_time, (start, end, as_of))
    if not isinstance(stage, Stage) or not start < end <= as_of:
        raise ValueError("invalid_window")
    tally = _Tally()
    for entry in _index(obligations, facts, stage, start, end, as_of):
        tally.add(entry.item, entry.current)
    return tally.finish(stage, start, end, as_of, complete, heartbeat)


@dataclass(frozen=True, slots=True)
class Cohorts:
    initial: Report | None
    revised: Report
    recent: Report
    oldest_unresolved: datetime | None


def cohorts(
    obligations: Iterable[Obligation],
    facts: Iterable[Finding],
    *,
    stage: Stage,
    start: datetime,
    recent: datetime,
    end: datetime,
    as_of: datetime,
    complete: bool,
    heartbeat: bool,
) -> Cohorts:
    """One ledger pass for nested windows. Freeze what was known at each deadline."""
    start, recent, end, as_of = map(absolute_time, (start, recent, end, as_of))
    if not isinstance(stage, Stage) or not start < recent < end <= as_of:
        raise ValueError("invalid_window")
    initial, revised, short = _Tally(), _Tally(), _Tally()
    oldest = None
    for entry in _index(obligations, facts, stage, start, end, as_of):
        item = entry.item
        current = entry.current
        initial.add(item, entry.first.outcome if entry.first is not None else Evidence.UNKNOWN)
        revised.add(item, current)
        if item.deadline >= recent:
            short.add(item, current)
        if (
            item.excluded is None
            and current in (Evidence.UNKNOWN, Evidence.MISSED)
            and (oldest is None or item.deadline < oldest)
        ):
            oldest = item.deadline
    return Cohorts(
        initial.finish(stage, start, end, as_of, complete, heartbeat),
        revised.finish(stage, start, end, as_of, complete, heartbeat),
        short.finish(stage, recent, end, as_of, complete, heartbeat),
        oldest,
    )


@dataclass(slots=True, repr=False)
class _Entry:
    item: Obligation
    first: Finding | None = None
    latest: Finding | None = None
    older: dict[int, Finding] | None = None

    @property
    def current(self) -> Evidence:
        return self.latest.outcome if self.latest is not None else Evidence.UNKNOWN

    def observe(self, fact: Finding) -> None:
        # The common single-revision case needs no per-obligation history map.
        if self.latest is None:
            self.latest = fact
        elif fact.revision == self.latest.revision:
            if fact != self.latest:
                raise ValueError("conflicting_revision")
            return
        else:
            if self.older is None:
                self.older = {}
            if fact.revision > self.latest.revision:
                self.older[self.latest.revision] = self.latest
                self.latest = fact
            elif self.older.setdefault(fact.revision, fact) != fact:
                raise ValueError("conflicting_revision")
        if fact.known <= self.item.deadline and (
            self.first is None or fact.revision > self.first.revision
        ):
            self.first = fact


def _index(
    obligations: Iterable[Obligation],
    facts: Iterable[Finding],
    stage: Stage,
    start: datetime,
    end: datetime,
    as_of: datetime,
) -> Iterable[_Entry]:
    members: dict[tuple[UUID, UUID], _Entry] = {}
    for item in obligations:
        if item.stage != stage:
            continue
        key = (item.work, item.occasion)
        existing = members.get(key)
        if existing is None:
            members[key] = _Entry(item)
        elif existing.item != item:
            raise ValueError("conflicting_obligation")
    for fact in facts:
        item = fact.obligation
        if fact.known > as_of or item.stage != stage:
            continue
        entry = members.get((item.work, item.occasion))
        if entry is None or entry.item != item:
            if start <= item.deadline < end or (
                entry is not None and start <= entry.item.deadline < end
            ):
                raise ValueError("unmatched_obligation")
            continue
        if start <= item.deadline < end:
            entry.observe(fact)
    return (entry for entry in members.values() if start <= entry.item.deadline < end)


@dataclass(slots=True)
class _Tally:
    excluded: Counter[Exclusion] = field(default_factory=Counter)
    counts: Counter[Evidence] = field(default_factory=Counter)

    def add(self, item: Obligation, outcome: Evidence) -> None:
        if item.excluded is not None:
            self.excluded[item.excluded] += 1
        else:
            self.counts[outcome] += 1

    def finish(
        self,
        stage: Stage,
        start: datetime,
        end: datetime,
        as_of: datetime,
        complete: bool,
        heartbeat: bool,
    ) -> Report:
        return from_counts(
            self.counts,
            self.excluded,
            stage=stage,
            start=start,
            end=end,
            as_of=as_of,
            complete=complete,
            heartbeat=heartbeat,
        )


def from_counts(
    counts: Counter[Evidence],
    excluded: Counter[Exclusion],
    *,
    stage: Stage,
    start: datetime,
    end: datetime,
    as_of: datetime,
    complete: bool,
    heartbeat: bool,
) -> Report:
    """Combine disjoint owner classifications, preserving zero traffic and coverage loss."""
    start, end, as_of = map(absolute_time, (start, end, as_of))
    if not isinstance(stage, Stage) or not start < end <= as_of:
        raise ValueError("invalid_window")
    if (
        any(not isinstance(key, Evidence) for key in counts)
        or any(not isinstance(reason, Exclusion) for reason in excluded)
        or any(type(n) is not int or n < 0 for n in (*counts.values(), *excluded.values()))
    ):
        raise ValueError("invalid_population")
    due = counts.total()
    limits = (
        coverage_bounds(counts[Evidence.TIMELY], counts[Evidence.UNKNOWN], due)
        if complete is True
        else None
    )
    status = Qualification.INCOMPLETE
    if complete is True:
        status = Qualification.MEASURED if due else Qualification.NOT_APPLICABLE
    return Report(
        stage,
        start,
        end,
        as_of,
        status,
        due,
        counts[Evidence.TIMELY],
        counts[Evidence.LATE],
        counts[Evidence.MISSED],
        counts[Evidence.UNKNOWN],
        tuple(sorted((reason, n) for reason, n in excluded.items() if n)),
        limits[:2] if limits else None,
        heartbeat is not True,
    )
