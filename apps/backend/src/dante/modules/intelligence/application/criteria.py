"""H12. Owner-defined measures and preferences, no implicit utility weights."""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from fractions import Fraction
from heapq import heappop, heappush
from itertools import pairwise
from typing import Literal
from uuid import UUID

from .estimates import Cohort, Estimate, Guidance, Observation, Span, State, estimate, minutes, utc


@dataclass(frozen=True, slots=True)
class Unit:
    """Conversion to the owner's canonical scale, never inferred from a label."""

    code: str
    dimension: UUID
    version: UUID
    scale: Fraction = Fraction(1)

    def __post_init__(self) -> None:
        if (
            not self.code.strip()
            or not isinstance(self.scale, Fraction)
            or self.scale <= 0
            or not isinstance(self.dimension, UUID)
            or not isinstance(self.version, UUID)
        ):
            raise ValueError("invalid unit")

    def convert(self, value: Fraction, target: Unit) -> Fraction:
        """Only after the owner has established semantic comparability."""
        if (
            type(value) not in (int, Fraction)
            or self.dimension != target.dimension
            or (self.version == target.version and self != target)
        ):
            raise ValueError("incompatible measurement")
        return value * self.scale / target.scale


class Verdict(StrEnum):
    YES = "satisfied"
    NO = "not_satisfied"
    UNKNOWN = "undetermined"


class DoseLimit(StrEnum):
    MEANING = "total_or_additional"
    PROGRESS = "indeterminate_progress"
    EXCEEDED = "exact_target_exceeded"


@dataclass(frozen=True, slots=True)
class Bounds:
    low: Fraction
    high: Fraction | None
    possible: frozenset[Fraction] | None = None

    def __post_init__(self) -> None:
        if type(self.low) not in (int, Fraction) or (
            self.high is not None and type(self.high) not in (int, Fraction)
        ):
            raise ValueError("inexact bounds")
        if self.high is not None and self.high < self.low:
            raise ValueError("inverted bounds")
        if self.possible is not None and (
            not isinstance(self.possible, frozenset)
            or not self.possible
            or any(type(v) not in (int, Fraction) for v in self.possible)
            or min(self.possible) != self.low
            or max(self.possible) != self.high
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
        if type(additional) is not bool or type(target) not in (int, Fraction):
            raise ValueError("invalid dose")
        if self.low < 0 or target < 0:
            raise ValueError("nonnegative progress required")
        if additional:
            return Bounds(target, target)
        return Bounds(
            max(Fraction(), target - self.high) if self.high is not None else Fraction(),
            max(Fraction(), target - self.low),
            None
            if self.possible is None
            else frozenset(max(Fraction(), target - v) for v in self.possible),
        )

    def planning_dose(
        self,
        target: Fraction,
        *,
        mode: Literal["total", "minimum", "additional", "unspecified"],
        margin_requested: bool = False,
        certified_margin_dose: Fraction | None = None,
    ) -> Fraction | DoseLimit:
        """Resolve the quantity only. A margin needs a separate owner safety bound.

        The certificate covers the full proposed dose for every possible progress
        value under the same constraints. It never authorizes scheduling.
        """
        if (
            mode not in ("total", "minimum", "additional", "unspecified")
            or type(margin_requested) is not bool
            or (
                certified_margin_dose is not None
                and (
                    type(certified_margin_dose) not in (int, Fraction) or certified_margin_dose < 0
                )
            )
        ):
            raise ValueError("invalid dose decision")
        residual = self.remaining(target, additional=mode == "additional")
        if mode == "unspecified" and self.high != 0:
            return DoseLimit.MEANING
        if mode == "total":
            if self.low > target:
                return DoseLimit.EXCEEDED
            if self.low != self.high:
                return DoseLimit.PROGRESS
        if residual.low == residual.high:
            return residual.low
        if (
            mode == "minimum"
            and margin_requested
            and certified_margin_dose is not None
            and residual.high is not None
            and residual.high <= certified_margin_dose
        ):
            return residual.high
        return DoseLimit.PROGRESS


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


def _priority(a: Alternative, b: Alternative) -> bool:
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


def _exact_frontier(
    full: list[Alternative], group: list[int], inferior: set[UUID]
) -> list[int] | None:
    """Linear Pareto scan after a stable sort for one or two exact costs.

    For a distinct vector, every preceding vector has a smaller or equal
    first cost. A previous last cost no greater therefore proves dominance.
    Equal vectors share the same verdict, including ties on a dominated point.
    """
    if len(full[group[0]].costs) not in (1, 2):
        return None
    vectors: dict[int, tuple[Fraction, ...]] = {}
    for i in group:
        values = []
        for cost in full[i].costs:
            if cost is None or cost.low != cost.high:
                return None
            values.append(cost.low)
        vectors[i] = tuple(values)
    ranked = sorted(group, key=vectors.__getitem__)
    best: Fraction | None = None
    previous: tuple[Fraction, ...] | None = None
    beaten = False
    for i in ranked:
        vector = vectors[i]
        if vector != previous:
            beaten = best is not None and best <= vector[-1]
            if not beaten:
                best = vector[-1]
            previous = vector
        if beaten:
            inferior.add(full[i].ref)
    return ranked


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
    groups: dict[Equivalence, list[int]] = {}
    for i, item in enumerate(full):
        if item.signature is not None:
            groups.setdefault(item.signature, []).append(i)
    # Index the outgoing edges once. The stable rank in the original
    # list resolves ties among currently available candidates.
    incoming = [0] * len(full)
    after: dict[int, list[int]] = {}
    inferior: set[UUID] = set()
    for group in groups.values():
        if len(group) < 2 or all(full[i].costs == full[group[0]].costs for i in group):
            continue
        exact_order = _exact_frontier(full, group, inferior)
        if exact_order is not None:
            # Within a tie the stable order already settles presentation.
            # Only adjacent dependencies are needed for merging classes.
            for i, j in pairwise(exact_order):
                after[i] = [j]
                incoming[j] = 1
            continue
        for i in group:
            for j in group:
                if i == j:
                    continue
                stronger = dominates(full[i], full[j])
                if stronger:
                    inferior.add(full[j].ref)
                if stronger or _priority(full[i], full[j]):
                    after.setdefault(i, []).append(j)
                    incoming[j] += 1
    dominated = frozenset(inferior)
    ready = [i for i, n in enumerate(incoming) if not n]
    ranked = []
    while ready:
        i = heappop(ready)
        ranked.append(full[i])
        for j in after.get(i, []):
            incoming[j] -= 1
            if not incoming[j]:
                heappush(ready, j)
    if len(ranked) != len(full):
        raise ValueError("inconsistent priority order")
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


@dataclass(frozen=True, slots=True)
class CostAxis:
    """Owner-approved conversion for one distinct compensable cost."""

    dimension: UUID
    anchor: Fraction
    scale: Fraction
    weight: Fraction

    def __post_init__(self) -> None:
        if (
            not isinstance(self.dimension, UUID)
            or not self.dimension.int
            or any(type(v) not in (int, Fraction) for v in (self.anchor, self.scale, self.weight))
            or self.scale <= 0
            or self.weight <= 0
        ):
            raise ValueError("invalid cost axis")


def weighted(options: tuple[Alternative, ...], axes: tuple[CostAxis, ...]) -> Menu:
    """One explicit trade-off class. Keep the original cost vectors in the returned view."""
    if not axes or len({a.dimension for a in axes}) != len(axes):
        raise ValueError("missing or repeated cost axis")

    def score(item: Alternative) -> Bounds | None:
        if len(axes) != len(item.costs):
            raise ValueError("unbound cost dimension")
        low = Fraction()
        high: Fraction | None = Fraction()
        for axis, cost in zip(axes, item.costs, strict=True):
            if cost is None:
                return None
            factor = Fraction(axis.weight, axis.scale)
            low += factor * (cost.low - axis.anchor)
            high = (
                None
                if high is None or cost.high is None
                else high + factor * (cost.high - axis.anchor)
            )
        return Bounds(low, high)

    ranked = order(tuple(replace(o, costs=(score(o),)) for o in options))
    original = {o.ref: o for o in options}
    # A preference trade-off does not imply Pareto dominance.
    return replace(
        ranked,
        verified=tuple(original[o.ref] for o in ranked.verified),
        dominated=order(options).dominated,
        conditional=tuple(original[o.ref] for o in ranked.conditional),
        partial=tuple(original[o.ref] for o in ranked.partial),
    )


def break_even(
    a: Alternative, b: Alternative, axes: tuple[CostAxis, ...], vary: UUID
) -> Fraction | None:
    """Threshold for a single hypothetical weight, never a learned preference."""
    if (
        a.signature is None
        or a.signature != b.signature
        or a.ref == b.ref
        or any(o.status != "verified" or o.residual or len(o.costs) != len(axes) for o in (a, b))
        or len({axis.dimension for axis in axes}) != len(axes)
    ):
        raise ValueError("incomparable alternatives")
    slope = offset = Fraction()
    for axis, x, y in zip(axes, a.costs, b.costs, strict=True):
        if x is None or y is None or x.high != x.low or y.high != y.low:
            return None
        delta = Fraction(x.low - y.low, axis.scale)
        if axis.dimension == vary:
            slope = delta
        else:
            offset += axis.weight * delta
    if not slope or -offset / slope < 0:
        return None
    return -offset / slope


@dataclass(frozen=True, slots=True)
class DecisionView:
    """Authorized internal projection. An adopted plan has its own identity."""

    problem: UUID
    revision: UUID
    authority: UUID
    known: datetime
    until: datetime
    alternatives: tuple[Alternative, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "known", utc(self.known))
        object.__setattr__(self, "until", utc(self.until))
        if self.known >= self.until or not all(
            isinstance(v, UUID) and v.int for v in (self.problem, self.revision, self.authority)
        ):
            raise ValueError("invalid decision basis")


@dataclass(frozen=True, slots=True)
class EvaluationUpdate:
    expired: UUID
    revision: UUID
    adopted: UUID
    standing: Literal["superseded", "unchanged", "unverified"]
    menu: Menu


def reassess(
    previous: DecisionView, current: DecisionView, adopted: UUID, chosen: UUID, now: datetime
) -> EvaluationUpdate:
    """Read-only re-evaluation of a stable option identity after the owner rechecks a plan."""
    at = utc(now)
    if (
        previous.problem != current.problem
        or previous.authority != current.authority
        or previous.revision == current.revision
        or not previous.known <= current.known <= at
        or at >= min(previous.until, current.until)
        or not isinstance(adopted, UUID)
        or not adopted.int
    ):
        raise ValueError("stale decision basis")
    old = order(previous.alternatives)
    adopted_option = next((item for item in old.verified if item.ref == chosen), None)
    if adopted_option is None:
        raise ValueError("unverified adoption")
    menu = order(current.alternatives)
    candidate = next((x for x in menu.verified if x.ref == chosen), None)
    standing: Literal["superseded", "unchanged", "unverified"] = "unverified"
    if (
        candidate is not None
        and candidate.signature is not None
        and candidate.signature == adopted_option.signature
        and len(candidate.costs) == len(adopted_option.costs)
    ):
        rivals = [
            x for x in menu.verified if x.ref != chosen and x.signature == candidate.signature
        ]
        if any(dominates(x, candidate) or _priority(x, candidate) for x in rivals):
            standing = "superseded"
        elif all(
            dominates(candidate, x)
            or _priority(candidate, x)
            or (
                x.costs == candidate.costs
                and all(c is not None and c.low == c.high for c in x.costs)
            )
            for x in rivals
        ):
            standing = "unchanged"
    return EvaluationUpdate(previous.revision, current.revision, adopted, standing, menu)
