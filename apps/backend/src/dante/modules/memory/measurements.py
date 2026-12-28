"""Request-local measurements from a versioned producer. No storage or inference."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from fractions import Fraction
from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.criteria import Reading, cumulative
from dante.modules.intelligence.application.estimates import utc
from dante.modules.temporal.home_read_plan import prepare_home_read

from .contributions import Field, Purpose, Scope, Stage, ToolGrant, authorized_scope


class Mode(StrEnum):
    POSITION = "position"
    INCREMENT = "increment"
    COUNTER = "counter"
    RATIO = "ratio"
    CHECKLIST = "checklist"
    REGISTER = "register"
    COMPONENTS = "components"
    COLLECTION = "collection"
    STOCK = "stock"


class Movement(StrEnum):
    INVENTORY = "inventory"
    TRANSFER = "transfer"
    CONSUMPTION = "consumption"
    ADJUSTMENT = "adjustment"
    RECEIPT = "receipt"


@dataclass(frozen=True, slots=True, repr=False)
class Leg:
    location: UUID
    kind: Movement


@dataclass(frozen=True, slots=True, repr=False)
class Membership:
    item: UUID
    member: UUID
    # Only an owner-attested transition counts. A copied status is not a transition.
    completion: bool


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


@dataclass(frozen=True, slots=True)
class Definition:
    field: Field
    mode: Mode
    unit: Unit
    semantic: UUID

    def __post_init__(self) -> None:
        if (
            self.field.unit != self.unit.code
            or not isinstance(self.mode, Mode)
            or not all(
                isinstance(v, UUID)
                for v in (self.semantic, self.field.version, self.field.tool, self.field.field)
            )
        ):
            raise ValueError("invalid definition")


@dataclass(frozen=True, slots=True, repr=False)
class Snapshot:
    scope: Scope
    definition: Definition
    execution: UUID
    revision: UUID
    # Native identities, not presentation positions. Withdrawn records may
    # still be delivered but are never members of this live population.
    expected: frozenset[tuple[UUID, int]]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.execution, UUID)
            or not isinstance(self.revision, UUID)
            or not isinstance(self.expected, frozenset)
            or any(
                not isinstance(ref, UUID) or type(rev) is not int or rev < 1
                for ref, rev in self.expected
            )
            or len(dict(self.expected)) != len(self.expected)
        ):
            raise ValueError("invalid source inventory")


@dataclass(frozen=True, slots=True, repr=False)
class Reset:
    previous: UUID
    revision: int
    baseline: Fraction

    def __post_init__(self) -> None:
        if (
            not isinstance(self.previous, UUID)
            or type(self.revision) is not int
            or self.revision < 1
            or not isinstance(self.baseline, Fraction)
        ):
            raise ValueError("invalid reset")


@dataclass(frozen=True, slots=True, repr=False)
class Sample:
    definition: Definition
    person: UUID
    execution: UUID
    ref: UUID
    revision: int
    episode: UUID
    at: datetime
    value: Fraction | None
    denominator: Fraction | None = None
    part: UUID | None = None
    reset: Reset | None = None
    excluded: bool = False
    withdrawn: bool = False
    membership: Membership | None = None
    leg: Leg | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "at", utc(self.at))
        mode = self.definition.mode
        if (
            not all(
                isinstance(v, UUID) for v in (self.person, self.execution, self.ref, self.episode)
            )
            or (self.part is not None and not isinstance(self.part, UUID))
            or type(self.excluded) is not bool
            or type(self.withdrawn) is not bool
        ):
            raise ValueError("invalid source identity")
        if type(self.revision) is not int or self.revision < 1:
            raise ValueError("invalid revision")
        if any(
            v is not None and not isinstance(v, Fraction) for v in (self.value, self.denominator)
        ):
            raise ValueError("inexact sample")
        if self.withdrawn:
            if (
                any(
                    x is not None
                    for x in (self.value, self.denominator, self.reset, self.leg, self.membership)
                )
                or self.excluded
            ):
                raise ValueError("retained value")
            return
        if mode is Mode.COLLECTION:
            link = self.membership
            if (
                not link
                or not isinstance(link.item, UUID)
                or not isinstance(link.member, UUID)
                or type(link.completion) is not bool
                or any(
                    v is not None
                    for v in (self.value, self.part, self.denominator, self.reset, self.leg)
                )
                or self.excluded
            ):
                raise ValueError("invalid collection record")
            return
        if self.membership or (mode is Mode.STOCK) != (self.leg is not None):
            raise ValueError("unrelated detail")
        if self.leg and (
            not isinstance(self.leg.location, UUID) or not isinstance(self.leg.kind, Movement)
        ):
            raise ValueError("invalid movement")
        if self.value is None or (self.part is not None and mode is not Mode.COMPONENTS):
            raise ValueError("invalid sample")
        if self.denominator is not None and (mode is not Mode.RATIO or self.denominator <= 0):
            raise ValueError("invalid denominator")
        if self.reset is not None and (
            mode is not Mode.COUNTER or not isinstance(self.reset.baseline, Fraction)
        ):
            raise ValueError("invalid reset")
        if self.excluded and mode is not Mode.CHECKLIST:
            raise ValueError("invalid exclusion")
        if mode is Mode.CHECKLIST and self.value not in (0, 1):
            raise ValueError("invalid check")


@dataclass(frozen=True, slots=True, repr=False)
class Result:
    grant: ToolGrant
    snapshot: Snapshot
    basis: tuple[tuple[UUID, int], ...]
    amount: Fraction | None
    missing: frozenset[UUID] = frozenset()
    ratio: tuple[Fraction, Fraction] | None = None
    episodes: frozenset[UUID] = frozenset()
    details: tuple[Sample, ...] = ()

    @property
    def complete(self) -> bool:
        return self.amount is not None and not self.missing

    def convert(self, target: Unit) -> Fraction:
        if not self.grant.active(Purpose.MEASUREMENT):
            raise PermissionError("expired measurement")
        original = self.snapshot.definition.unit
        if (
            self.amount is None
            or target.dimension != original.dimension
            or self.snapshot.definition.mode in (Mode.CHECKLIST, Mode.REGISTER, Mode.RATIO)
        ):
            raise ValueError("incompatible measurement")
        return self.amount * original.scale / target.scale


@dataclass(frozen=True, slots=True)
class Criterion:
    version: UUID
    unit: Unit
    minimum: Fraction


@dataclass(frozen=True, slots=True, repr=False)
class ObjectiveQuantity:
    """A read-only quantity with the original native assessment, never its target."""

    objective: UUID
    observation: UUID
    evaluation: UUID
    assessment: str | None
    unit: Unit
    amount: Fraction
    components: Result | None
    scope: Scope
    subject: UUID

    @property
    def complete(self) -> bool:
        return self.components is None or (
            self.components.complete and self.components.convert(self.unit) == self.amount
        )

    def convert(self, target: Unit) -> Fraction:
        if not self.complete or self.unit.dimension != target.dimension:
            raise ValueError("incompatible measurement")
        return self.amount * self.unit.scale / target.scale


async def _native_quantity(
    db: AsyncSession,
    scope: Scope,
    kind: Literal["activity", "event", "occurrence"],
    subject: UUID,
    objective: UUID,
    unit: Unit,
) -> ObjectiveQuantity | None:
    row = (
        await db.execute(
            text("""
        SELECT observation_ref,evaluation_state_ref,observed_numeric,unit_code,assessment_code
        FROM dante.list_self_temporal_objectives(:actor,:kind,:subject)
        WHERE objective_ref=:objective AND result_kind='quantity'
    """),
            {
                "actor": scope.person,
                "kind": kind,
                "subject": subject,
                "objective": objective,
            },
        )
    ).one_or_none()
    if (
        not row
        or row.observed_numeric is None
        or not row.observation_ref
        or not row.evaluation_state_ref
    ):
        return None
    if row.unit_code != unit.code:
        raise ValueError("incompatible measurement")
    return ObjectiveQuantity(
        objective,
        row.observation_ref,
        row.evaluation_state_ref,
        row.assessment_code,
        unit,
        Fraction(row.observed_numeric),
        None,
        scope,
        subject,
    )


async def verify_activity_quantity(
    db: AsyncSession,
    scope: Scope,
    subject: UUID,
    objective: UUID,
    unit: Unit,
    expected: ObjectiveQuantity | None,
) -> None:
    """An absent observation is part of the read basis, too."""
    current = await _native_quantity(db, scope, "activity", subject, objective, unit)
    if current != (replace(expected, components=None) if expected is not None else None):
        raise PermissionError("objective changed during read")


async def objective_quantity(
    db: AsyncSession,
    ctx: DanteContext,
    scope: Scope,
    kind: Literal["activity", "event", "occurrence"],
    subject: UUID,
    objective: UUID,
    unit: Unit,
    *,
    idle: int,
    parts: Reader | None = None,
) -> ObjectiveQuantity | None:
    """Resolve the actual native observation before comparing owner-certified parts.

    Only server-owned unit mappings may be supplied. A different threshold
    is a separate calculation and cannot edit an accepted objective.
    """
    try:
        async with authorized_scope(db, ctx, scope, idle=idle):
            await prepare_home_read(db)
            native = await _native_quantity(db, scope, kind, subject, objective, unit)
            if native is None:
                return None
            result = parts.finish() if parts else None
            if result and (
                result.snapshot.scope != scope
                or result.snapshot.definition.mode is not Mode.COMPONENTS
                or result.episodes != frozenset({subject})
                or result.snapshot.definition.semantic != objective
                or result.snapshot.execution != native.observation
                or result.snapshot.definition.unit.dimension != unit.dimension
            ):
                raise PermissionError("unrelated objective")
            return replace(native, components=result)
    finally:
        if parts is not None:
            parts.close()


@dataclass(frozen=True, slots=True, repr=False)
class Evaluation:
    measurement: Result | ObjectiveQuantity
    criterion: Criterion
    satisfied: bool | None


def evaluate(result: Result | ObjectiveQuantity, rule: Criterion) -> Evaluation:
    if not isinstance(rule.minimum, Fraction):
        raise ValueError("inexact criterion")
    return Evaluation(
        result, rule, result.convert(rule.unit) >= rule.minimum if result.complete else None
    )


@dataclass(frozen=True, slots=True, repr=False)
class Collection:
    grant: ToolGrant
    snapshot: Snapshot
    basis: tuple[tuple[UUID, int], ...]
    items: int
    memberships: int
    completions: int


@dataclass(frozen=True, slots=True, repr=False)
class Stock:
    grant: ToolGrant
    snapshot: Snapshot
    basis: tuple[tuple[UUID, int], ...]
    balances: tuple[tuple[UUID, Fraction], ...]
    consumed: Fraction
    discrepancies: tuple[tuple[UUID, Fraction], ...]

    @property
    def total(self) -> Fraction:
        return sum((n for _, n in self.balances), Fraction())


def _stock(
    grant: ToolGrant, cut: Snapshot, basis: tuple[tuple[UUID, int], ...], rows: list[Sample]
) -> Stock:
    """One resource and coverage window certified by the owner. Never guess a missing balance."""
    operations: dict[UUID, list[Sample]] = {}
    for row in rows:
        operations.setdefault(row.episode, []).append(row)
    if not operations:
        raise ValueError("missing inventory")
    balances: dict[UUID, Fraction] = {}
    last: dict[UUID, tuple[datetime, Movement]] = {}
    discrepancies: list[tuple[UUID, Fraction]] = []
    consumed = Fraction()
    for entries in operations.values():
        first = entries[0]
        if first.leg is None:
            raise ValueError("missing leg")
        kind = first.leg.kind
        if kind is Movement.TRANSFER:
            if len(entries) < 2 or sum(_amount(row) for row in entries) != 0:
                raise ValueError("unbalanced transfer")
        elif len(entries) != 1:
            raise ValueError("conflicting operation")
        locations: set[UUID] = set()
        for row in entries:
            leg = row.leg
            if not leg or row.at != first.at or leg.kind is not kind or leg.location in locations:
                raise ValueError("conflicting leg")
            location = leg.location
            locations.add(location)
            value = _amount(row)
            prior = last.get(location)
            if prior and prior[0] == row.at and Movement.INVENTORY in (kind, prior[1]):
                raise ValueError("ambiguous inventory order")
            last[location] = row.at, kind
            if kind is Movement.INVENTORY:
                if location in balances and value != balances[location]:
                    discrepancies.append((row.ref, value - balances[location]))
                balances[location] = value
                continue
            if location not in balances:
                raise ValueError("missing inventory")
            if not value or (kind is Movement.RECEIPT and value < 0):
                raise ValueError("invalid movement")
            if kind is Movement.CONSUMPTION:
                if value > 0:
                    raise ValueError("invalid consumption")
                consumed -= value
            balances[location] += value
    return Stock(grant, cut, basis, tuple(sorted(balances.items())), consumed, tuple(discrepancies))


class Reader:
    """One bounded read. A conflict poisons this entire attempt, including prior pages."""

    def __init__(
        self,
        grant: ToolGrant,
        cut: Snapshot,
        *,
        current: Callable[[ToolGrant, Snapshot], bool],
        limit: int,
        _formula_fields: frozenset[Field] | None = None,
    ) -> None:
        self._grant = grant
        self._cut = cut
        self._current = current
        self._remaining = limit
        self._seen: dict[tuple[UUID, int], Sample] = {}
        self._latest: dict[UUID, Sample] = {}
        self._failed = False
        if (
            not grant.active(Purpose.MEASUREMENT)
            or cut.scope != grant.scope
            or cut.definition.field not in grant.fields
            or (
                len(grant.fields) != 1
                if _formula_fields is None
                else _formula_fields != grant.fields
            )
            or cut.definition.field.stage is not Stage.PERFORMED
            or current(grant, cut) is not True
            or not grant.active(Purpose.MEASUREMENT)
        ):
            raise PermissionError("unauthorized measurement")
        if type(limit) is not int or limit < 1 or len(cut.expected) > limit:
            raise ValueError("measurement budget")

    def close(self) -> None:
        """Drop all buffered references on cancellation, completion or a failed page."""
        self._failed = True
        self._seen.clear()
        self._latest.clear()

    def add(self, rows: Iterable[Sample]) -> None:
        try:
            self._add(rows)
        finally:
            if self._failed:
                self.close()

    def _add(self, rows: Iterable[Sample]) -> None:
        if self._failed:
            raise ValueError("invalidated measurement")
        self._failed = True
        cut = self._cut
        self._check_delivery()
        for row in rows:
            self._remaining -= 1
            if self._remaining < 0:
                raise ValueError("measurement budget")
            if (
                row.definition != cut.definition
                or row.person != cut.scope.person
                or row.execution != cut.execution
            ):
                raise PermissionError("unrelated measurement")
            if self._seen.setdefault((row.ref, row.revision), row) != row:
                raise ValueError("conflicting source revision")
            prior = self._latest.get(row.ref)
            if not prior or row.revision > prior.revision:
                self._latest[row.ref] = row
        self._failed = False

    def _select(self) -> tuple[tuple[tuple[UUID, int], ...], list[Sample]]:
        if self._failed:
            raise ValueError("invalidated measurement")
        try:
            self._check_delivery()
            selected = {key: r for key, r in self._latest.items() if not r.withdrawn}
        finally:
            self.close()
        cut = self._cut
        if {(r.ref, r.revision) for r in selected.values()} != cut.expected:
            raise ValueError("incomplete population")
        rows = sorted(selected.values(), key=lambda r: (r.at, r.ref))
        basis = tuple((r.ref, r.revision) for r in rows)
        return basis, rows

    def verify_source(self, grant: ToolGrant, snapshot: Snapshot) -> None:
        """Recheck the exact authority without retaining or reopening buffered samples."""
        if self._grant != grant or self._cut != snapshot:
            raise PermissionError("different component basis")
        self._check_delivery()

    def _check_delivery(self) -> None:
        if (
            not self._grant.active(Purpose.MEASUREMENT)
            or self._current(self._grant, self._cut) is not True
            or not self._grant.active(Purpose.MEASUREMENT)
        ):
            raise PermissionError("withdrawn measurement")

    def finish(self, *, details: bool = False) -> Result:
        basis, rows = self._select()
        if self._cut.definition.mode in (Mode.COLLECTION, Mode.STOCK):
            raise ValueError("specific measurement required")
        result = _resolve(self._cut, basis, rows, details=details, grant=self._grant)
        self._check_delivery()
        return result

    def collection(self) -> Collection:
        basis, rows = self._select()
        if self._cut.definition.mode is not Mode.COLLECTION:
            raise ValueError("unrelated collection")
        members: dict[UUID, UUID] = {}
        transitions: dict[UUID, UUID] = {}
        for row in rows:
            link = row.membership
            if not link or members.setdefault(link.member, link.item) != link.item:
                raise ValueError("conflicting membership")
            if link.completion and transitions.setdefault(row.episode, link.item) != link.item:
                raise ValueError("conflicting completion")
        self._check_delivery()
        return Collection(
            self._grant,
            self._cut,
            basis,
            len(set(members.values())),
            len(members),
            len(transitions),
        )

    def stock(self) -> Stock:
        basis, rows = self._select()
        if self._cut.definition.mode is not Mode.STOCK:
            raise ValueError("unrelated stock")
        result = _stock(self._grant, self._cut, basis, rows)
        self._check_delivery()
        return result


def _amount(row: Sample) -> Fraction:
    if row.value is None:
        raise ValueError("missing amount")
    return row.value


def _resolve(
    cut: Snapshot,
    basis: tuple[tuple[UUID, int], ...],
    rows: list[Sample],
    *,
    details: bool,
    grant: ToolGrant,
) -> Result:
    mode = cut.definition.mode
    if mode is Mode.REGISTER:
        return Result(grant, cut, basis, Fraction(len(rows)))
    if not rows:
        return Result(grant, cut, basis, None)
    if mode is Mode.POSITION:
        last = rows[-1]
        if any(r.at == last.at and r.value != last.value for r in rows):
            raise ValueError("ambiguous position")
        return Result(grant, cut, basis, last.value)
    if mode is Mode.COUNTER:
        history = []
        previous = None
        for row in rows:
            if row.reset and (
                not previous
                or (row.reset.previous, row.reset.revision) != (previous.ref, previous.revision)
            ):
                raise ValueError("unverified reset")
            history.append(
                Reading(
                    cut.execution,
                    cut.definition.unit.code,
                    row.ref,
                    row.revision,
                    row.at,
                    row.at,
                    _amount(row),
                    row.reset.baseline if row.reset else None,
                )
            )
            previous = row
        if len(history) < 2:
            return Result(grant, cut, basis, None)
        return Result(
            grant, cut, basis, cumulative(history[0], tuple(history[1:]), history[-1].at).total
        )
    if mode is Mode.COMPONENTS:
        return Result(
            grant, cut, basis, _components(rows), episodes=frozenset(r.episode for r in rows)
        )
    if mode is Mode.CHECKLIST:
        eligible = [r for r in rows if not r.excluded]
        ratio = (sum((_amount(r) for r in eligible), Fraction()), Fraction(len(eligible)))
        return Result(grant, cut, basis, ratio[0] / ratio[1] if ratio[1] else None, ratio=ratio)
    if len({r.episode for r in rows}) != len(rows):
        raise ValueError("overlapping evidence")
    if mode is Mode.RATIO:
        missing = frozenset(r.ref for r in rows if r.denominator is None)
        numerator = sum((_amount(r) for r in rows if r.denominator is not None), Fraction())
        denominator = sum((r.denominator for r in rows if r.denominator is not None), Fraction())
        return Result(
            grant,
            cut,
            basis,
            numerator / denominator if denominator else None,
            missing,
            (numerator, denominator),
        )
    if mode is Mode.INCREMENT:
        return Result(
            grant,
            cut,
            basis,
            sum((_amount(r) for r in rows), Fraction()),
            episodes=frozenset(r.episode for r in rows),
            details=tuple(rows) if details else (),
        )
    raise ValueError("unsupported measurement")


def _components(rows: list[Sample]) -> Fraction:
    """The owner certifies disjoint part identities and their complete inventory."""
    episodes: dict[UUID, dict[UUID | None, Fraction]] = {}
    for row in rows:
        values = episodes.setdefault(row.episode, {})
        value = _amount(row)
        if values.setdefault(row.part, value) != value:
            raise ValueError("conflicting slot")
    result = Fraction()
    for slots in episodes.values():
        whole = slots.pop(None, None)
        parts = sum(slots.values(), Fraction())
        if whole is not None and slots and whole != parts:
            raise ValueError("conflicting coverage")
        result += whole if whole is not None else parts
    return result


@dataclass(frozen=True, slots=True, repr=False)
class Combined:
    grant: ToolGrant
    unit: Unit
    amount: Fraction
    sources: tuple[Result, ...]


def combine(
    scope: Scope,
    sources: tuple[Result, ...],
    target: Unit,
    *,
    allowed: Callable[[ToolGrant, tuple[Result, ...], Unit], bool],
    limit: int,
    joint: ToolGrant | None = None,
) -> Combined:
    """Combine producer-attested increments for the same authorized question.

    Whole totals suffice only for disjoint sources. A shared episode requires
    every contributing detail, including original precision and revision.
    """
    if (
        not sources
        or type(limit) is not int
        or len(sources) > limit
        or sum(len(s.basis) for s in sources) > limit
    ):
        raise ValueError("measurement budget")
    fields = frozenset(s.snapshot.definition.field for s in sources)

    # Multiple snapshots of a single field may share their exact decision.
    # Joining different fields or separately authorized reads requires a
    # fresh joint decision, verifiable by the owner at both boundaries.
    decision = joint if joint is not None else sources[0].grant
    if (
        decision.scope != scope
        or decision.fields != fields
        or (joint is None and (len(fields) != 1 or any(s.grant != decision for s in sources)))
        or any(
            s.snapshot.scope != scope
            or s.grant.scope != scope
            or s.snapshot.definition.field not in s.grant.fields
            for s in sources
        )
    ):
        raise PermissionError("combined measurement denied")

    def live() -> bool:
        return decision.active(Purpose.MEASUREMENT) and all(
            s.grant.active(Purpose.MEASUREMENT) for s in sources
        )

    if not live() or allowed(decision, sources, target) is not True or not live():
        raise PermissionError("combined measurement denied")
    semantic = sources[0].snapshot.definition.semantic
    shared = False
    roots: set[UUID] = set()
    episodes: set[UUID] = set()
    amount = Fraction()
    definitions: dict[Field, Definition] = {}
    units = {target.version: target}
    for s in sources:
        definition = s.snapshot.definition
        if (
            definitions.setdefault(definition.field, definition) != definition
            or units.setdefault(definition.unit.version, definition.unit) != definition.unit
            or definition.mode is not Mode.INCREMENT
            or definition.semantic != semantic
            or definition.field.stage is not Stage.PERFORMED
            or not s.complete
            or not s.episodes
            or len(s.episodes) != len(s.basis)
            or len(s.snapshot.expected) != len(s.basis)
            or s.snapshot.expected != frozenset(s.basis)
        ):
            raise ValueError("incompatible measurement")
        refs = {ref for ref, _ in s.basis}
        if not roots.isdisjoint(refs) or not episodes.isdisjoint(s.episodes):
            shared = True
        roots.update(refs)
        episodes.update(s.episodes)
        amount += s.convert(target)
    if shared:
        by_root: dict[UUID, Sample] = {}
        by_episode: dict[UUID, Fraction] = {}
        for s in sources:
            if not s.details:
                raise ValueError("missing details for overlapping evidence")
            if (
                tuple((r.ref, r.revision) for r in s.details) != s.basis
                or _resolve(s.snapshot, s.basis, list(s.details), details=True, grant=s.grant) != s
            ):
                raise ValueError("inconsistent evidence")
            for row in s.details:
                if (
                    row.person != scope.person
                    or row.execution != s.snapshot.execution
                    or row.definition != s.snapshot.definition
                    or by_root.setdefault(row.ref, row) != row
                ):
                    raise ValueError("conflicting root")
                converted = _amount(row) * row.definition.unit.scale / target.scale
                if by_episode.setdefault(row.episode, converted) != converted:
                    raise ValueError("conflicting episode")
        amount = sum(by_episode.values(), Fraction())
    if not live() or allowed(decision, sources, target) is not True or not live():
        raise PermissionError("combined measurement withdrawn")
    return Combined(decision, target, amount, sources)
