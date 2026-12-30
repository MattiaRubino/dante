"""Request-local E0/E1. Observation units are owner-identified opportunities."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from fractions import Fraction
from statistics import median
from uuid import UUID
from zoneinfo import ZoneInfo

from dante.platform.time import covered_duration

from .evidence import EvidenceBundle


@dataclass(frozen=True, slots=True)
class Guidance:
    minutes: int | None = None
    period: str | None = None
    forbidden: frozenset[str] = frozenset()

    def overlay(self, stored: Guidance) -> Guidance:
        """Current values override only their field. Never turn a description into a rule."""
        bans = self.forbidden | stored.forbidden
        period = self.period if self.period is not None else stored.period
        return Guidance(
            self.minutes if self.minutes is not None else stored.minutes,
            None if period in bans else period,
            bans,
        )


class State(StrEnum):
    COMPLETE = "complete"
    NOT_PERFORMED = "not_performed"
    INTERRUPTED = "interrupted"  # Attested final outcome, never inferred from a pause.
    UNVERIFIED = "unverified"
    OPEN = "open"
    EXCLUDED = "excluded"
    WITHDRAWN = "withdrawn"


def utc(t: datetime) -> datetime:
    if t.utcoffset() is None:
        raise ValueError("naive clock")
    return t.astimezone(UTC)


@dataclass(frozen=True, slots=True, order=True)
class Span:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "start", utc(self.start))
        object.__setattr__(self, "end", utc(self.end))
        if self.end < self.start:
            raise ValueError("inverted span")


def minutes(intervals: tuple[Span, ...]) -> Fraction:
    """Union on the same personal resource, including overlapping parent and child."""
    elapsed = covered_duration((span.start, span.end) for span in intervals)
    return Fraction(elapsed // timedelta(microseconds=1), 60_000_000)


@dataclass(frozen=True, slots=True)
class Cohort:
    subject: UUID
    family: UUID
    method: UUID
    regime: UUID
    revision: UUID
    zone: str
    window: Span

    def __post_init__(self) -> None:
        ZoneInfo(self.zone)
        if self.window.start == self.window.end:
            raise ValueError("empty cohort")


class Acquisition(StrEnum):
    MANUAL = "manual"
    TIMER = "timer"
    IMPORT = "import"
    RECONSTRUCTION = "reconstruction"
    AUTOMATIC = "automatic"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True, order=True, repr=False)
class Trace:
    """One authorized source record for one owner-identified fact version."""

    root: UUID
    version: UUID
    source: UUID
    kind: Acquisition
    corrected: bool

    def __post_init__(self) -> None:
        if (
            not all(isinstance(v, UUID) and v.int for v in (self.root, self.version, self.source))
            or not isinstance(self.kind, Acquisition)
            or type(self.corrected) is not bool
        ):
            raise ValueError("invalid recording lineage")


@dataclass(frozen=True, slots=True)
class Observation:
    # The ref identifies the same unit across imports, devices and corrections.
    ref: UUID
    revision: int
    cohort: Cohort
    event: datetime
    received: datetime
    state: State
    origin: str
    basis: tuple[UUID, ...] = field(default=(), repr=False)
    active: tuple[Span, ...] = field(default=(), repr=False)
    occupied: tuple[Span, ...] = field(default=(), repr=False)
    lineage: tuple[Trace, ...] = field(default=(), repr=False)

    def __post_init__(self) -> None:
        if (
            type(self.revision) is not int
            or self.revision < 1
            or not isinstance(self.state, State)
            or not self.origin.strip()
        ):
            raise ValueError("missing state, origin or revision")
        if not isinstance(self.lineage, tuple):
            raise ValueError("invalid observation lineage")
        if self.lineage:
            versions = set(self.basis)
            roots: dict[UUID, tuple[UUID, bool]] = {}
            if any(
                not isinstance(item, Trace)
                or item.version not in versions
                or roots.setdefault(item.root, (item.version, item.corrected))
                != (item.version, item.corrected)
                for item in self.lineage
            ):
                raise ValueError("invalid observation lineage")
        # A repeated civil hour may represent two different event or receipt
        # instants. Normalize before comparing deliveries of the same version.
        object.__setattr__(self, "received", utc(self.received))
        object.__setattr__(self, "event", utc(self.event))
        if self.state == State.INTERRUPTED:
            if not self.basis:
                raise ValueError("interruption needs a final outcome")
            if not self.active and not self.occupied:
                return
        if self.state in {State.COMPLETE, State.INTERRUPTED}:
            if not self.active or not self.occupied or not self.basis:
                raise ValueError("incomplete recording evidence")
            if minutes(self.active + self.occupied) != minutes(self.occupied):
                raise ValueError("active outside occupation")
            if any(s.end > utc(self.received) for s in self.occupied + self.active):
                raise ValueError("future observation")
        elif self.active or self.occupied:
            raise ValueError("partial attempt is not complete")


@dataclass(frozen=True, slots=True)
class Estimate:
    cohort: Cohort
    as_of: datetime
    observed: int
    missing: int
    not_performed: int
    excluded: int
    expected: int | None
    typical: Fraction | None
    spread: tuple[Fraction, Fraction] | None
    active: Fraction
    occupied: Fraction
    invalidators: tuple[tuple[UUID, int, tuple[UUID, ...]], ...] = field(repr=False)
    question: str = "active duration per completed opportunity"
    unit: str = "minute"
    use_limit: str = "descriptive_only"
    interrupted: int = 0
    opened: int = 0
    unverified: int = 0
    # Without a closed inventory an unobserved opportunity cannot be counted.
    absent: int | None = None
    lineage: tuple[tuple[UUID, tuple[Trace, ...]], ...] = field(default=(), repr=False)

    @property
    def resolved(self) -> int:
        return self.observed + self.not_performed + self.interrupted

    @property
    def coverage(self) -> Fraction | None:
        return Fraction(self.resolved, self.expected) if self.expected else None

    @property
    def completions(self) -> tuple[int, int | None]:
        upper = (
            None if self.expected is None else self.expected - self.not_performed - self.interrupted
        )
        return self.observed, upper


def _latest(rows: tuple[Observation, ...], now: datetime) -> dict[UUID, Observation]:
    """Resolve revisions before comparing replicas. Never match by time or title."""
    latest: dict[UUID, Observation] = {}
    copies: dict[UUID, list[Observation]] = {}
    for row in rows:
        if row.received > now:
            continue
        prior = latest.get(row.ref)
        if prior is None or row.revision > prior.revision:
            latest[row.ref] = row
            copies.pop(row.ref, None)
        elif row.revision == prior.revision and row != prior:
            copies.setdefault(row.ref, []).append(row)
    for ref, replicas in copies.items():
        first = latest[ref]
        roots = {(t.root, t.version, t.corrected) for t in first.lineage}
        traces = set(first.lineage)
        for other in replicas:
            if (
                not roots
                or roots != {(t.root, t.version, t.corrected) for t in other.lineage}
                or replace(other, lineage=first.lineage) != first
            ):
                raise ValueError("ambiguous revision")
            traces.update(other.lineage)
        latest[ref] = replace(first, lineage=tuple(sorted(traces)))
    return latest


def estimate(
    cohort: Cohort,
    known: datetime,
    rows: tuple[Observation, ...],
    *,
    population: EvidenceBundle | None = None,
    withdrawn: frozenset[UUID] = frozenset(),
) -> Estimate:
    """Resolve corrections before filtering either window. Rights are always current.

    Only a closed, countable owner inventory for this exact cohort can close
    the denominator. The inventory includes expected units without a recording.
    """
    now = utc(known)
    latest = _latest(rows, now)
    # A source record cannot identify two facts or two acquisition modes.
    lineage = []
    owners: dict[UUID, UUID] = {}
    receipts: dict[UUID, Trace] = {}
    sample = []
    excluded = negative = interrupted = opened = unverified = 0
    active: list[Span] = []
    occupied: list[Span] = []
    ids: set[UUID] = set()
    stamps = []
    for ref, r in sorted(latest.items()):
        if r.cohort != cohort:
            continue
        if not cohort.window.start <= utc(r.event) < cohort.window.end or utc(r.event) > now:
            continue
        if r.state == State.WITHDRAWN or ref in withdrawn or withdrawn.intersection(r.basis):
            continue
        if r.lineage:
            # Every root contributing to the aggregate must still have a
            # permitted receipt. A copy cannot revive a withdrawn root.
            roots = {item.root for item in r.lineage}
            live = {item for item in r.lineage if item.source not in withdrawn}
            if roots & withdrawn or {item.root for item in live} != roots:
                continue
            for item in live:
                if owners.setdefault(item.root, ref) != ref:
                    raise ValueError("conflicting observation lineage")
                if receipts.setdefault(item.source, item) != item:
                    raise ValueError("ambiguous source revision")
            lineage.append((ref, tuple(sorted(live))))
        stamps.append((ref, r.revision, r.basis))
        if r.state == State.EXCLUDED:
            excluded += 1
            continue
        ids.add(ref)
        if r.state in {State.COMPLETE, State.INTERRUPTED}:
            if r.state == State.COMPLETE:
                sample.append(minutes(r.active))
            else:
                interrupted += 1
            active.extend(r.active)
            occupied.extend(r.occupied)
        elif r.state == State.NOT_PERFORMED:
            negative += 1
        elif r.state == State.OPEN:
            opened += 1
        elif r.state == State.UNVERIFIED:
            unverified += 1
        else:
            raise ValueError("unsupported observation state")
    total = None
    # In this inventory the required references are opportunity IDs. General
    # fact bundles instead carry dependency IDs distinct from their roots.
    if (
        population
        and population.need == cohort.revision
        and not any(source.source in withdrawn for source in population.sources)
        and not population.counter
        and population.covers(population.support)
    ):
        size = population.count()
        if (
            size is not None
            and ids <= population.support
            # A member we know moved, was retired or fell out of scope is not
            # a missing observation. Its former inventory is stale.
            and not (population.support - ids).intersection(latest)
            and not withdrawn.intersection(population.support)
        ):
            total = size
    absent = None if total is None else total - len(ids)
    return Estimate(
        cohort,
        now,
        len(sample),
        opened + unverified + (absent or 0),
        negative,
        excluded,
        total,
        median(sample) if sample else None,
        (min(sample), max(sample)) if sample else None,
        minutes(tuple(active)),
        minutes(tuple(occupied)),
        tuple(stamps),
        interrupted=interrupted,
        opened=opened,
        unverified=unverified,
        absent=absent,
        lineage=tuple(lineage),
    )
