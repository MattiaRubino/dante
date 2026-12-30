"""Private operational reporting. Logical identities stay out of aggregate outputs."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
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
    members: dict[tuple[UUID, UUID], Obligation] = {}
    for item in obligations:
        if item.stage != stage:
            continue
        key = (item.work, item.occasion)
        if members.setdefault(key, item) != item:
            raise ValueError("conflicting_obligation")
    selected = {item for item in members.values() if start <= item.deadline < end}
    excluded = Counter(item.excluded for item in selected if item.excluded is not None)
    latest: dict[Obligation, Finding] = {}
    seen: dict[tuple[Obligation, int], Finding] = {}
    for fact in facts:
        item = fact.obligation
        if fact.known > as_of or item.stage != stage:
            continue
        if members.get((item.work, item.occasion)) != item:
            if start <= item.deadline < end or members.get((item.work, item.occasion)) in selected:
                raise ValueError("unmatched_obligation")
            continue
        if item not in selected:
            continue
        if seen.setdefault((item, fact.revision), fact) != fact:
            raise ValueError("conflicting_revision")
        if item not in latest or latest[item].revision < fact.revision:
            latest[item] = fact
    counts = Counter(
        latest[item].outcome if item in latest else Evidence.UNKNOWN
        for item in selected
        if item.excluded is None
    )
    return from_counts(
        counts,
        excluded,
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
