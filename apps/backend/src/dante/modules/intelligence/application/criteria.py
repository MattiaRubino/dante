"""H12. Owner-defined measures and preferences, no implicit utility weights."""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from fractions import Fraction
from itertools import pairwise
from typing import Literal
from uuid import UUID

from .estimates import Cohort, Estimate, Guidance, Observation, Span, State, estimate, minutes, utc


class Verdict(StrEnum):
    YES = "satisfied"
    NO = "not_satisfied"
    UNKNOWN = "undetermined"


@dataclass(frozen=True, slots=True)
class Bounds:
    low: Fraction
    high: Fraction | None
    possible: frozenset[Fraction] | None = None

    def __post_init__(self) -> None:
        if self.high is not None and self.high < self.low:
            raise ValueError("inverted bounds")
        if self.possible is not None and (
            not self.possible or min(self.possible) != self.low or max(self.possible) != self.high
        ):
            raise ValueError("inconsistent discrete values")

    def within(self, minimum: Fraction | None, maximum: Fraction | None) -> Verdict:
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValueError("inverted criterion")
        if (minimum is None or self.low >= minimum) and (
            maximum is None or (self.high is not None and self.high <= maximum)
        ):
            return Verdict.YES
        if (
            (maximum is not None and self.low > maximum)
            or (minimum is not None and self.high is not None and self.high < minimum)
            or (
                self.possible is not None
                and not any(
                    (minimum is None or n >= minimum) and (maximum is None or n <= maximum)
                    for n in self.possible
                )
            )
        ):
            return Verdict.NO
        return Verdict.UNKNOWN

    def remaining(self, target: Fraction, *, additional: bool) -> Bounds:
        if self.low < 0 or target < 0:
            raise ValueError("nonnegative progress required")
        if additional:
            return Bounds(target, target)
        return Bounds(
            max(Fraction(), target - self.high) if self.high is not None else Fraction(),
            max(Fraction(), target - self.low),
        )


@dataclass(frozen=True, slots=True)
class Evaluation:
    population: UUID
    measure: Bounds
    verdict: Verdict
    closed: bool
    accepted: bool | None = None


def frequency(sample: Estimate, minimum: int, *, closed: bool) -> Evaluation:
    if type(minimum) is not int or minimum < 0:
        raise ValueError("invalid threshold")
    low, high = sample.completions
    limits = Bounds(Fraction(low), Fraction(high) if closed and high is not None else None)
    return Evaluation(
        sample.cohort.revision, limits, limits.within(Fraction(minimum), None), closed
    )


@dataclass(frozen=True, slots=True)
class WindowReport:
    windows: tuple[Evaluation, ...]
    verdict: Verdict

    @property
    def satisfied(self) -> int:
        return sum(item.verdict == Verdict.YES for item in self.windows)


def frequency_by_window(
    windows: tuple[Cohort, ...], samples: tuple[Estimate, ...], minimum: int
) -> WindowReport:
    """The owner supplies the required disjoint windows, including missing ones."""
    if not windows or type(minimum) is not int or minimum < 0:
        raise ValueError("invalid frequency windows")
    ordered = sorted(windows, key=lambda c: c.window.start)
    first = ordered[0]
    for i, window in enumerate(ordered):
        if replace(window, window=first.window, revision=first.revision) != first or (
            i and ordered[i - 1].window.end > window.window.start
        ):
            raise ValueError("incompatible frequency windows")
    by_window = {s.cohort: s for s in samples}
    if (
        len(by_window) != len(samples)
        or by_window.keys() - set(ordered)
        or len({utc(s.as_of) for s in samples}) > 1
    ):
        raise ValueError("inconsistent window cut")
    seen: set[UUID] = set()
    evaluations = []
    for group in ordered:
        sample = by_window.get(group)
        if sample is None:
            limits = Bounds(Fraction(), None)
            evaluations.append(
                Evaluation(group.revision, limits, limits.within(Fraction(minimum), None), False)
            )
            continue
        for ref, _, _ in sample.invalidators:
            if ref in seen:
                raise ValueError("duplicate unit across windows")
            seen.add(ref)
        evaluations.append(frequency(sample, minimum, closed=utc(sample.as_of) >= group.window.end))
    states = {item.verdict for item in evaluations}
    verdict = (
        Verdict.NO
        if Verdict.NO in states
        else (Verdict.YES if states == {Verdict.YES} else Verdict.UNKNOWN)
    )
    return WindowReport(tuple(evaluations), verdict)


@dataclass(frozen=True, slots=True)
class Credit:
    """Owner-provided eligibility for one goal on an exact observation revision."""

    goal: UUID
    cohort: Cohort
    ref: UUID
    revision: int
    basis: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class Attribution:
    goals: tuple[tuple[UUID, Fraction], ...]
    personal: Fraction


def attribute(
    cohort: Cohort,
    known: datetime,
    rows: tuple[Observation, ...],
    allocations: tuple[Credit, ...],
    *,
    withdrawn: frozenset[UUID] = frozenset(),
) -> Attribution:
    """Credit proven practice per goal and merge intervals once for the person."""
    sample = estimate(cohort, known, rows, withdrawn=withdrawn)
    current = set(sample.invalidators)
    eligible = {
        (r.ref, r.revision, r.basis): r.active
        for r in rows
        if r.cohort == cohort
        and utc(r.received) <= utc(known)
        and r.state in (State.COMPLETE, State.INTERRUPTED)
        and r.active
    }
    groups: dict[UUID, list[Span]] = {}
    personal: dict[UUID, tuple[Span, ...]] = {}
    for credit in set(allocations):
        identity = (credit.ref, credit.revision, credit.basis)
        if (
            credit.cohort != cohort
            or identity not in current
            or identity not in eligible
            or not isinstance(credit.goal, UUID)
            or type(credit.revision) is not int
        ):
            raise ValueError("unverified goal credit")
        personal[credit.ref] = eligible[identity]
        groups.setdefault(credit.goal, []).extend(eligible[identity])
    return Attribution(
        tuple((goal, minutes(tuple(spans))) for goal, spans in sorted(groups.items())),
        minutes(tuple(s for spans in personal.values() for s in spans)),
    )


@dataclass(frozen=True, slots=True)
class Reading:
    """An owner-qualified cumulative counter. Restart is its attested new base."""

    counter: UUID
    unit: str
    ref: UUID
    revision: int
    at: datetime
    received: datetime
    value: Fraction
    restart: Fraction | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "at", utc(self.at))
        object.__setattr__(self, "received", utc(self.received))
        if (
            not self.unit.strip()
            or type(self.revision) is not int
            or self.revision < 1
            or not isinstance(self.counter, UUID)
            or not isinstance(self.ref, UUID)
            or self.at > self.received
            or type(self.value) not in (int, Fraction)
            or self.value < 0
            or (
                self.restart is not None
                and (
                    type(self.restart) not in (int, Fraction) or not 0 <= self.restart <= self.value
                )
            )
        ):
            raise ValueError("invalid counter reading")


@dataclass(frozen=True, slots=True)
class Increments:
    basis: tuple[tuple[UUID, int], ...]
    increments: tuple[Fraction, ...]

    @property
    def total(self) -> Fraction:
        return sum(self.increments, Fraction())


def cumulative(baseline: Reading, readings: tuple[Reading, ...], known: datetime) -> Increments:
    """Differences within one counter, with an explicit initial observation."""
    cutoff = utc(known)
    if baseline.received > cutoff:
        raise ValueError("unknown counter baseline")
    latest = {baseline.ref: baseline}
    conflict: set[UUID] = set()
    for r in readings:
        if r.received > cutoff:
            continue
        if r.counter != baseline.counter or r.unit != baseline.unit:
            raise ValueError("incompatible counter")
        old = latest.get(r.ref)
        if old is None or old.revision < r.revision:
            latest[r.ref] = r
            conflict.discard(r.ref)
        elif old.revision == r.revision and old != r:
            conflict.add(r.ref)
    ordered = sorted(latest.values(), key=lambda r: r.at)
    if conflict or ordered[0].ref != baseline.ref:
        raise ValueError("ambiguous counter history")
    increments = []
    for previous, item in pairwise(ordered):
        if item.at == previous.at:
            raise ValueError("ambiguous counter time")
        origin = item.restart if item.restart is not None else previous.value
        if item.value < origin:
            raise ValueError("unproven counter reset")
        increments.append(item.value - origin)
    return Increments(tuple((item.ref, item.revision) for item in ordered), tuple(increments))


@dataclass(frozen=True, slots=True)
class Equivalence:
    """Owner-certified equivalence classes, not similarity scores."""

    goal: UUID
    method: UUID
    dose: Fraction
    unit: str
    recovery: UUID
    calendar: UUID
    protected: UUID
    consequences: UUID

    def __post_init__(self) -> None:
        if not self.unit.strip() or self.dose < 0:
            raise ValueError("missing dose")


@dataclass(frozen=True, slots=True)
class Alternative:
    ref: UUID
    signature: Equivalence | None
    # In explicit priority order, oriented toward minimization before comparison.
    costs: tuple[Bounds | None, ...]
    neutral: int
    feature: str | None = None
    status: Literal["verified", "conditional", "excluded", "unknown"] = "verified"
    residual: Fraction = Fraction()

    def __post_init__(self) -> None:
        if self.residual < 0:
            raise ValueError("negative residual")


def apply_period(options: tuple[Alternative, ...], rule: Guidance) -> tuple[Alternative, ...]:
    """Applicable period constraints belong before any personal tie-break.

    Use only on the owner's time-of-day dimension. Unknown features cannot
    certify a ban. A preference adds a priority, never an authorization.
    """
    result = []
    for item in options:
        status = item.status
        if item.feature in rule.forbidden:
            status = "excluded"
        elif not item.feature and rule.forbidden and status == "verified":
            status = "unknown"
        costs = item.costs
        if rule.period:
            missed = exact(int(item.feature != rule.period)) if item.feature else None
            costs = (missed, *costs)
        result.append(replace(item, costs=costs, status=status))
    return tuple(result)


def exact(n: int) -> Bounds:
    return Bounds(Fraction(n), Fraction(n))


def dominates(a: Alternative, b: Alternative) -> bool:
    if (
        a.signature is None
        or a.signature != b.signature
        or a.status != "verified"
        or b.status != "verified"
        or a.residual != b.residual
    ):
        return False
    better = False
    for x, y in zip(a.costs, b.costs, strict=True):
        if x is None or y is None or x.high is None or x.high > y.low:
            return False
        better |= x.high < y.low
    return better


def _precedes(a: Alternative, b: Alternative) -> bool:
    if dominates(a, b):
        return True
    for x, y in zip(a.costs, b.costs, strict=True):
        if x is None or y is None:
            return False
        if x.high is not None and x.high < y.low:
            return True
        if x != y or x.low != x.high:
            return False
    return False


@dataclass(frozen=True, slots=True)
class Menu:
    verified: tuple[Alternative, ...]
    dominated: frozenset[UUID]
    conditional: tuple[Alternative, ...]
    partial: tuple[Alternative, ...]
    unavailable: tuple[UUID, ...]


def order(options: tuple[Alternative, ...]) -> Menu:
    """Stable linear extension. A presentation position is not a proof of preference."""
    if len({x.ref for x in options}) != len(options) or len({len(x.costs) for x in options}) > 1:
        raise ValueError("inconsistent alternatives")
    stable = sorted(options, key=lambda x: (x.neutral, x.ref))
    # A proven tie contains only complete, verified alternatives with
    # identical exact costs. Its precedence graph has no edges.
    if comparable(options):
        return Menu(tuple(stable), frozenset(), (), (), ())
    full = [x for x in stable if x.status == "verified" and not x.residual]
    # Compare only within the same goal and method. Calls for incomparable
    # decisions retain their owner order. Keep trade-offs for presentation.
    blockers = {
        x.ref: {
            y.ref
            for y in full
            if y != x and x.signature == y.signature and x.signature is not None and _precedes(y, x)
        }
        for x in full
    }
    dominated = frozenset(x.ref for x in full if any(dominates(y, x) for y in full))
    ranked = []
    while full:
        first = next((x for x in full if not blockers[x.ref]), None)
        if first is None:
            raise ValueError("inconsistent priority order")
        ranked.append(first)
        full.remove(first)
        for dependencies in blockers.values():
            dependencies.discard(first.ref)
    return Menu(
        tuple(ranked),
        dominated,
        tuple(x for x in stable if x.status == "conditional"),
        tuple(x for x in stable if x.status == "verified" and x.residual),
        tuple(x.ref for x in stable if x.status not in {"verified", "conditional"}),
    )


def comparable(options: tuple[Alternative, ...]) -> bool:
    """E2 is narrower than a Pareto frontier: all decisive costs must be exact ties."""
    if len(options) < 2 or len({x.ref for x in options}) != len(options):
        return False
    first = options[0]
    return (
        first.signature is not None
        and all(c is not None and c.low == c.high for c in first.costs)
        and all(
            x.status == "verified"
            and x.signature == first.signature
            and not x.residual
            and x.costs == first.costs
            and x.feature
            for x in options
        )
        and len({x.feature for x in options}) == 2
    )
