"""Versioned native fields. Presentation, validation and use are distinct."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from enum import Enum
from fractions import Fraction
from types import MappingProxyType
from uuid import UUID

from dante.modules.intelligence.application.estimates import Span
from dante.modules.intelligence.contracts.bounded_json import Bounds, decode_decimal

from .contributions import Field, Purpose, Scope, ToolGrant
from .dependencies import dependencies
from .measurements import (
    Criterion,
    Definition,
    Mode,
    Reader,
    Result,
    Sample,
    Snapshot,
    Unit,
    combine,
)


class Shape(Enum):
    TEXT = "text"
    OPTION = "option"
    QUANTITY = "quantity"


class Missing(Enum):
    UNKNOWN = "unknown"
    UNOBSERVED = "unobserved"
    INAPPLICABLE = "inapplicable"
    SUSPENDED = "suspended"
    ERASED = "erased"


type Scalar = str | UUID | Fraction
type Value = Scalar | tuple[Scalar, ...] | Missing


@dataclass(frozen=True, slots=True)
class Cardinality:
    minimum: int
    maximum: int
    unique: bool

    def __post_init__(self) -> None:
        if (
            type(self.minimum) is not int
            or type(self.maximum) is not int
            or not 0 <= self.minimum <= self.maximum
            or self.maximum < 1
            or type(self.unique) is not bool
        ):
            raise ValueError("invalid cardinality")


@dataclass(frozen=True, slots=True, repr=False)
class Column:
    field: Field
    shape: Shape
    options: frozenset[UUID] = frozenset()
    retired: frozenset[UUID] = frozenset()
    quantity: Definition | None = None
    cardinality: Cardinality | None = None
    required_on_create: bool = False
    missing: frozenset[Missing] = frozenset(Missing)
    decimals: int | None = None
    # Stable IDs in semantic order. Layout.choices is presentation order only.
    scale: tuple[UUID, ...] = ()

    def __post_init__(self) -> None:
        if (
            not isinstance(self.shape, Shape)
            or (self.cardinality is not None and not isinstance(self.cardinality, Cardinality))
            or type(self.required_on_create) is not bool
            or not isinstance(self.missing, frozenset)
            or not self.missing <= frozenset(Missing)
            or (
                self.decimals is not None
                and (
                    self.shape is not Shape.QUANTITY
                    or type(self.decimals) is not int
                    or not 0 <= self.decimals <= 64
                )
            )
            or not isinstance(self.scale, tuple)
            or (
                self.scale
                and (
                    self.shape is not Shape.OPTION
                    or self.cardinality is not None
                    or len(self.scale) != len(self.options)
                    or frozenset(self.scale) != self.options
                )
            )
            or not all(
                isinstance(v, UUID) for v in (self.field.field, self.field.version, self.field.tool)
            )
            or not isinstance(self.options, frozenset)
            or not isinstance(self.retired, frozenset)
            or any(not isinstance(option, UUID) for option in self.options)
            or not self.retired <= self.options
            or bool(self.options) != (self.shape is Shape.OPTION)
            or (self.quantity is not None) != (self.shape is Shape.QUANTITY)
            or (self.quantity and self.quantity.field != self.field)
        ):
            raise ValueError("invalid column")


@dataclass(frozen=True, slots=True, repr=False)
class Layout:
    column: Column
    revision: UUID
    label: str
    choices: tuple[tuple[UUID, str], ...] = ()

    def __post_init__(self) -> None:
        if (
            len(self.choices) != len(self.column.options)
            or frozenset(key for key, _ in self.choices) != self.column.options
        ):
            raise ValueError("incomplete presentation")


@dataclass(frozen=True, slots=True, repr=False)
class Attempt:
    execution: UUID
    template_row: UUID
    repetition: UUID
    # The producer binds copies to their original root, irrespective of the view.
    root: UUID

    def __post_init__(self) -> None:
        if not all(
            isinstance(v, UUID)
            for v in (self.execution, self.template_row, self.repetition, self.root)
        ):
            raise ValueError("invalid attempt")


@dataclass(frozen=True, slots=True, repr=False)
class Record:
    scope: Scope
    tool: UUID
    row: UUID
    revision: UUID
    cells: Mapping[Column, Value]
    attempt: Attempt | None = None

    def __post_init__(self) -> None:
        cells = dict(self.cells)
        if (
            (self.attempt is not None and not isinstance(self.attempt, Attempt))
            or not all(isinstance(v, UUID) for v in (self.tool, self.row, self.revision))
            or len({c.field.field for c in cells}) != len(cells)
            or any(c.field.tool != self.tool for c in cells)
        ):
            raise ValueError("invalid record")
        for c, value in cells.items():
            _validate(c, value, writing=False)
        object.__setattr__(self, "cells", MappingProxyType(cells))


def _validate(c: Column, value: Value, *, writing: bool) -> None:
    if isinstance(value, Missing):
        if value not in c.missing:
            raise ValueError("missing state forbidden")
        return
    if isinstance(value, tuple):
        bounds = c.cardinality
        if not bounds or not bounds.minimum <= len(value) <= bounds.maximum:
            raise ValueError("invalid cardinality")
        if bounds.unique and len(set(value)) != len(value):
            raise ValueError("duplicate choice")
        items = value
    elif c.cardinality:
        raise ValueError("expected list")
    else:
        items = (value,)
    for item in items:
        if c.shape is Shape.TEXT and type(item) is str:
            item.encode("utf-8", "strict")
        elif c.shape is Shape.OPTION and isinstance(item, UUID) and item in c.options:
            if writing and item in c.retired:
                raise ValueError("retired option")
        elif c.shape is Shape.QUANTITY and isinstance(item, Fraction):
            if c.decimals is not None and 10**c.decimals % item.denominator:
                raise ValueError("inexact quantity")
        else:
            raise ValueError("invalid record value")


def _scalar(c: Column, raw: object) -> Scalar:
    if c.shape is Shape.OPTION and isinstance(raw, str):
        option = UUID(raw)
        if str(option) == raw:
            return option
    elif isinstance(raw, (str, Fraction)):
        return raw
    raise ValueError("invalid scalar")


def _value(c: Column, raw: object) -> Value:
    value: Value
    if isinstance(raw, dict) and raw.keys() == {"missing"} and isinstance(raw["missing"], str):
        value = Missing(raw["missing"])
    elif isinstance(raw, list):
        if not c.cardinality or len(raw) > c.cardinality.maximum:
            raise ValueError("invalid cardinality")
        value = tuple(_scalar(c, x) for x in raw)
    else:
        value = _scalar(c, raw)
    _validate(c, value, writing=True)
    return value


def patch(
    record: Record,
    columns: tuple[Column, ...],
    body: bytes,
    *,
    expected: UUID,
    revision: UUID,
    byte_limit: int,
    field_limit: int,
    valid: Callable[[Record], bool],
    creating: bool = False,
) -> Record:
    """Return one candidate for native CAS. Omission differs from explicit removal."""
    if (
        expected != record.revision
        or type(creating) is not bool
        or (creating and bool(record.cells))
        or revision == expected
        or type(body) is not bytes
        or type(byte_limit) is not int
        or type(field_limit) is not int
        or not 0 < len(body) <= byte_limit
        or not 0 < len(columns) <= field_limit
    ):
        raise ValueError("invalid update boundary")
    allowed = {str(c.field.field): c for c in columns}
    if len(allowed) != len(columns) or any(c.field.tool != record.tool for c in columns):
        raise ValueError("conflicting field definitions")
    try:
        # No nested records or arbitrary expression trees. Bound arrays before allocating.
        extra = sum(c.cardinality.maximum for c in columns if c.cardinality)
        command = decode_decimal(body, Bounds(byte_limit, 2, 1 + len(columns) * 4 + extra, 64))
        if not isinstance(command, dict) or not command.keys() <= allowed.keys():
            raise ValueError
        if creating and any(
            c.required_on_create and key not in command for key, c in allowed.items()
        ):
            raise ValueError
        cells = dict(record.cells)
        for key, raw in command.items():
            col = allowed[key]
            cells[col] = _value(col, raw)
    except ValueError, RecursionError:
        raise ValueError("invalid field command") from None
    candidate = replace(record, revision=revision, cells=cells)
    if len(cells) > field_limit or valid(candidate) is not True:
        raise ValueError("incompatible record")
    return candidate


class Status(Enum):
    DRAFT = "draft"
    LOCAL = "local"
    MAPPED = "mapped"
    QUALIFIED = "qualified"
    SUSPENDED = "suspended"
    INCOMPATIBLE = "incompatible"
    RETIRED = "retired"


class Relation(Enum):
    EXACT = "exact"
    NARROWER = "narrower"
    BROADER = "broader"
    APPROXIMATE = "approximate"


class Use(Enum):
    SEARCH = "search"
    SUGGEST = "suggest"
    SUMMARY = "summary"
    LEARN = "learn"


@dataclass(frozen=True, slots=True, repr=False)
class Meaning:
    """Immutable semantic keys resolved by the owner, never labels from the client."""

    concept: UUID
    subject: UUID
    role: UUID
    grain: UUID
    time_basis: UUID
    correction: UUID
    treatment: UUID
    converter: UUID
    uses: frozenset[Use]
    losses: frozenset[UUID] = frozenset()
    dependencies: frozenset[Field] = frozenset()
    formula: UUID | None = None

    def __post_init__(self) -> None:
        if (
            not all(
                isinstance(v, UUID)
                for v in (
                    self.concept,
                    self.subject,
                    self.role,
                    self.grain,
                    self.time_basis,
                    self.correction,
                    self.treatment,
                    self.converter,
                )
            )
            or not isinstance(self.uses, frozenset)
            or not self.uses <= frozenset(Use)
            or not isinstance(self.losses, frozenset)
            or any(not isinstance(v, UUID) for v in self.losses)
            or not isinstance(self.dependencies, frozenset)
            or any(not isinstance(d, Field) for d in self.dependencies)
            or bool(self.dependencies) != (self.formula is not None)
            or (self.formula is not None and not isinstance(self.formula, UUID))
        ):
            raise ValueError("invalid semantic definition")


@dataclass(frozen=True, slots=True, repr=False)
class Qualification:
    grant: ToolGrant
    column: Column
    purpose: UUID
    mapping: Meaning
    # Positive admission by exact record revision, never a backfill by field alone.
    admitted: frozenset[tuple[UUID, UUID]]
    status: Status = Status.QUALIFIED
    relation: Relation = Relation.EXACT
    use: Use = Use.SUMMARY

    attempts: frozenset[tuple[UUID, UUID, Attempt]] = frozenset()

    def __post_init__(self) -> None:
        # Validate once at the owner boundary. Each later lookup stays constant time.
        if (
            not isinstance(self.admitted, frozenset)
            or any(
                not isinstance(row, UUID) or not isinstance(version, UUID)
                for row, version in self.admitted
            )
            or len(dict(self.admitted)) != len(self.admitted)
            or not isinstance(self.attempts, frozenset)
            or (
                self.attempts
                and (
                    len(self.attempts) != len(self.admitted)
                    or any(not isinstance(attempt, Attempt) for _, _, attempt in self.attempts)
                    or frozenset((row, version) for row, version, _ in self.attempts)
                    != self.admitted
                )
            )
        ):
            raise ValueError("ambiguous admission")

    def admits(self, row: Record) -> bool:
        return (
            row.scope == self.grant.scope
            and row.tool == self.column.field.tool
            and (row.row, row.revision) in self.admitted
            and (
                (not self.attempts and row.attempt is None)
                or (
                    row.attempt is not None
                    and (row.row, row.revision, row.attempt) in self.attempts
                )
            )
        )

    def permits(self, column: Column, purpose: UUID, use: Use) -> bool:
        definition = self.grant.policy.definition
        return (
            self.grant.active(Purpose.PROJECTION)
            and (
                definition is None
                or (
                    definition.column == self.column
                    and definition.mapping == self.mapping
                    and definition.status == self.status
                    and definition.purpose == self.purpose
                    and definition.use == self.use
                    and definition.relation == self.relation
                    and definition.revision == self.grant.policy.version
                )
            )
            and self.status is Status.QUALIFIED
            and isinstance(use, Use)
            and self.use is use
            and isinstance(self.relation, Relation)
            and (self.relation is Relation.EXACT or use in {Use.SEARCH, Use.SUGGEST})
            and self.column == column
            and isinstance(self.mapping, Meaning)
            and use in self.mapping.uses
            and (not self.mapping.losses or use in {Use.SEARCH, Use.SUGGEST})
            and self.mapping.dependencies | {column.field} == self.grant.fields
            and column.field not in self.mapping.dependencies
            and isinstance(purpose, UUID)
            and self.purpose == purpose
        )


def _current(q: Qualification, current: Callable[[Qualification], bool]) -> bool:
    return (
        q.grant.active(Purpose.PROJECTION)
        and current(q) is True
        and q.grant.active(Purpose.PROJECTION)
    )


def _pair(
    left: Qualification,
    right: Qualification,
    current: Callable[[Qualification, Qualification], bool],
) -> bool:
    return (
        left.grant.active(Purpose.PROJECTION)
        and right.grant.active(Purpose.PROJECTION)
        and current(left, right) is True
        and left.grant.active(Purpose.PROJECTION)
        and right.grant.active(Purpose.PROJECTION)
    )


def project(
    record: Record,
    column: Column,
    purpose: UUID,
    *,
    qualified: Qualification | None,
    current: Callable[[Qualification], bool],
    use: Use = Use.SUMMARY,
) -> Value | None:
    q = qualified
    if (
        q is None
        or not q.permits(column, purpose, use)
        or not q.admits(record)
        or not _current(q, current)
    ):
        return None
    value = record.cells.get(column)
    if isinstance(value, Missing) or not _current(q, current):
        return None
    return value


def order(
    inputs: frozenset[UUID],
    formulas: Mapping[UUID, tuple[UUID, ...]],
    aliases: Mapping[UUID, UUID],
    *,
    nodes: int,
    edges: int,
    depth: int,
) -> tuple[UUID, ...]:
    """Compile the closed dependency graph only. Alias nodes count against both limits."""
    if any(type(n) is not int or n < 1 for n in (nodes, edges, depth)) or (
        len(inputs) + len(formulas) + len(aliases) > nodes
        or len(aliases) + sum(len(deps) for deps in formulas.values()) > edges
    ):
        raise ValueError("graph budget")
    graph: dict[UUID, tuple[UUID, ...]] = dict.fromkeys(inputs, ())
    graph.update(formulas)
    graph.update({key: (target,) for key, target in aliases.items()})
    if (
        len(graph) != len(inputs) + len(formulas) + len(aliases)
        or any(not isinstance(node, UUID) for node in graph)
        or any(
            not deps or any(ref not in graph for ref in deps)
            for node, deps in graph.items()
            if node not in inputs
        )
    ):
        raise ValueError("unresolved dependency")
    heights: dict[UUID, int] = {}
    for node in dependencies(graph):
        heights[node] = 1 + max((heights[d] for d in graph[node]), default=0)
        if heights[node] > depth:
            raise ValueError("graph depth")
    return tuple(node for node in heights if node in formulas)


@dataclass(frozen=True, slots=True, repr=False)
class Distribution:
    grant: ToolGrant
    column: Column
    # In declared order, including options with zero observations.
    counts: tuple[tuple[UUID, int], ...]
    missing: int
    # Two distinct middle ranks have no interpolated value.
    median: UUID | None


def distribution(
    rows: tuple[Record, ...],
    column: Column,
    purpose: UUID,
    *,
    qualified: Qualification,
    current: Callable[[Qualification], bool],
    limit: int,
) -> Distribution | None:
    """One exact scale and authorized population. Repeated deliveries are one vote."""
    if (
        not column.scale
        or type(limit) is not int
        or limit < 1
        or len(rows) > limit
        or len(qualified.admitted) > limit
        or not qualified.permits(column, purpose, Use.SUMMARY)
        or not _current(qualified, current)
    ):
        return None
    counts = dict.fromkeys(column.scale, 0)
    missing = 0
    seen: dict[UUID, Record] = {}
    roots: dict[UUID, Value | None] = {}
    slots: dict[tuple[UUID, UUID, UUID], UUID] = {}
    for row in rows:
        if not qualified.admits(row):
            return None
        if row.row in seen:
            if row != seen[row.row]:
                return None
            continue
        seen[row.row] = row
        value = row.cells.get(column)
        if value is None and any(c.field.field == column.field.field for c in row.cells):
            return None
        if row.attempt:
            a = row.attempt
            slot = (a.execution, a.template_row, a.repetition)
            if slots.setdefault(slot, a.root) != a.root:
                return None
            if a.root in roots:
                if roots[a.root] != value:
                    return None
                continue
            roots[a.root] = value
        if value is None or isinstance(value, Missing):
            missing += 1
        elif isinstance(value, UUID):
            counts[value] += 1
        else:
            return None
    if len(seen) != len(qualified.admitted):
        return None
    n = sum(counts.values())
    median = None
    if n and not missing:
        start = 0
        for key, amount in counts.items():
            if start <= (n - 1) // 2 and n // 2 < start + amount:
                median = key
                break
            start += amount
    result = Distribution(qualified.grant, column, tuple(counts.items()), missing, median)
    return result if _current(qualified, current) else None


@dataclass(frozen=True, slots=True, repr=False)
class Preview:
    """One exact historical comparison, not a new receipt or an admitted observation."""

    row: UUID
    revision: UUID
    source_grant: ToolGrant
    target_grant: ToolGrant
    source: Column
    target: Column
    converter: UUID
    original: Value
    converted: Value


def preview_revision(
    row: Record,
    before: Qualification,
    after: Qualification,
    *,
    current: Callable[[Qualification, Qualification], bool],
) -> Preview | None:
    """Both uses must be authorized together for this row, including at release."""
    a, b = before.column, after.column
    if (
        row.scope != before.grant.scope
        or row.scope != after.grant.scope
        or not before.permits(a, before.purpose, before.use)
        or not after.permits(b, before.purpose, before.use)
        or before.relation is not Relation.EXACT
        or after.relation is not Relation.EXACT
        or before.mapping.losses
        or after.mapping.losses
        or not before.admits(row)
        or not after.admits(row)
        or not _pair(before, after, current)
    ):
        return None
    if (
        replace(before.mapping, converter=after.mapping.converter, uses=after.mapping.uses)
        != after.mapping
        or (a.field.version == b.field.version and (a != b or before.mapping != after.mapping))
        or a.field.tool != b.field.tool
        or a.field.field != b.field.field
        or a.field.stage != b.field.stage
        or a.shape != b.shape
        or a.cardinality != b.cardinality
        or a.scale != b.scale
        or (not a.quantity and a.field.unit != b.field.unit)
    ):
        return None
    original = row.cells.get(a)
    if original is None:
        return None
    factor = Fraction(1)
    if a.quantity and b.quantity:
        old, new = a.quantity, b.quantity
        if (
            old.semantic != new.semantic
            or old.mode != new.mode
            or old.unit.dimension != new.unit.dimension
            or (
                old.unit != new.unit
                and (
                    old.unit.version == new.unit.version
                    or before.mapping.converter == after.mapping.converter
                )
            )
        ):
            return None
        factor = old.unit.scale / new.unit.scale

    def convert(item: Scalar) -> Scalar:
        return item * factor if isinstance(item, Fraction) else item

    converted: Value
    if isinstance(original, Missing):
        converted = original
    elif isinstance(original, tuple):
        converted = tuple(convert(v) for v in original)
    else:
        converted = convert(original)
    try:
        # A retired or split category stays historical. Never guess its successor.
        _validate(b, converted, writing=True)
    except ValueError:
        return None
    if not _pair(before, after, current):
        return None
    return Preview(
        row.row,
        row.revision,
        before.grant,
        after.grant,
        a,
        b,
        after.mapping.converter,
        original,
        converted,
    )


@dataclass(frozen=True, slots=True, repr=False)
class Binding:
    # IDs resolved by the producer. Aliases run from the field towards the consuming view.
    field: Field
    node: UUID
    aliases: tuple[UUID, ...] = ()


@dataclass(frozen=True, slots=True, repr=False)
class Program:
    meaning: Meaning
    bindings: tuple[Binding, ...]
    criterion: Criterion | None
    steps: tuple[UUID, ...]


def configure(
    meaning: Meaning,
    bindings: tuple[Binding, ...],
    criterion: Criterion | None,
    *,
    nodes: int,
    edges: int,
    depth: int,
) -> Program:
    """Only direct native aggregates followed by a sum or an exact criterion are executable."""
    formula = meaning.formula
    if (
        not formula
        or not isinstance(bindings, tuple)
        or any(type(n) is not int or n < 1 for n in (nodes, edges, depth))
        or not 0 < len(bindings) <= nodes
        or len(bindings) != len(meaning.dependencies)
        or frozenset(b.field for b in bindings) != meaning.dependencies
        or any(not isinstance(b.aliases, tuple) for b in bindings)
        or sum(len(b.aliases) for b in bindings) > edges
    ):
        raise ValueError("invalid calculation graph budget or inputs")
    leaves = frozenset(b.node for b in bindings)
    if len(leaves) != len(bindings):
        raise ValueError("conflicting field bindings")
    refs: list[UUID] = []
    links: dict[UUID, UUID] = {}
    for path in bindings:
        node = path.node
        for alias in path.aliases:
            if alias in links:
                raise ValueError("conflicting alias")
            links[alias] = node
            node = alias
        refs.append(node)
    graph = {formula: tuple(refs)}
    if criterion is not None:
        if criterion.version == formula:
            raise ValueError("conflicting criterion")
        graph[criterion.version] = (formula,)
    steps = order(leaves, graph, links, nodes=nodes, edges=edges, depth=depth)
    return Program(meaning, bindings, criterion, steps)


@dataclass(frozen=True, slots=True, repr=False)
class Calculation:
    """Closed owner formula. Native aggregate, optional exact sum, optional criterion."""

    purpose: UUID
    meaning: Meaning
    inputs: tuple[Snapshot, ...]
    window: Span
    output: Unit
    program: Program
    criterion: Criterion | None = None


@dataclass(frozen=True, slots=True, repr=False)
class Derived:
    grant: ToolGrant
    formula: Calculation
    amount: Fraction
    meets: bool | None
    basis: tuple[tuple[tuple[UUID, int], ...], ...]


def calculate(
    calculation: Calculation,
    grant: ToolGrant,
    pages: tuple[tuple[Sample, ...], ...],
    *,
    current: Callable[[ToolGrant, Calculation], bool],
    contributions: int,
    nodes: int,
    edges: int,
    depth: int,
    deadline_ns: int,
    clock: Callable[[], int],
) -> Derived:
    """Bound even repeated deliveries. Never persist an incomplete or late total."""
    f = calculation
    m = f.meaning
    if (
        any(type(n) is not int or n < 1 for n in (contributions, nodes, edges, depth, deadline_ns))
        or not 0 < len(f.inputs) == len(pages) <= contributions
        or sum(len(page) for page in pages) > contributions
        or sum(len(c.expected) for c in f.inputs) > contributions
        or 2 + int(len(pages) > 1) + int(f.criterion is not None) > depth
    ):
        raise ValueError("calculation budget")

    def check() -> bool:
        if clock() >= deadline_ns:
            raise TimeoutError("calculation deadline")
        if (
            not grant.active(Purpose.MEASUREMENT)
            or current(grant, f) is not True
            or not grant.active(Purpose.MEASUREMENT)
        ):
            raise PermissionError("calculation withdrawn")
        if clock() >= deadline_ns:
            raise TimeoutError("calculation deadline")
        return True

    if (
        not grant.active(Purpose.MEASUREMENT)
        or not isinstance(f.purpose, UUID)
        or not m.formula
        or m.losses
        or Use.SUMMARY not in m.uses
        or f.window.start >= f.window.end
        or not isinstance(f.inputs, tuple)
        or m.dependencies != frozenset(c.definition.field for c in f.inputs)
        or m.dependencies != grant.fields
        or any(c.scope != grant.scope or c.definition.semantic != m.concept for c in f.inputs)
        or any(
            c.definition.unit.version == f.output.version and c.definition.unit != f.output
            for c in f.inputs
        )
        or (
            f.criterion
            and (
                not isinstance(f.criterion.version, UUID)
                or f.criterion.unit != f.output
                or not isinstance(f.criterion.minimum, Fraction)
            )
        )
    ):
        raise ValueError("invalid calculation")
    # Recompile from the signed-off field paths under the current limits.
    # Multiple native executions need one additional aggregation stage.
    combine_stage = int(len(pages) > 1)
    if f.program != configure(
        m,
        f.program.bindings,
        f.criterion,
        nodes=nodes - combine_stage,
        edges=edges - combine_stage,
        depth=depth - combine_stage,
    ):
        raise ValueError("invalid calculation plan")
    # A formula must not combine conflicting definitions of the same version
    # or two cuts of one producer execution, even if the material IDs differ.
    definitions: dict[tuple[UUID, UUID, UUID], Definition] = {}
    executions: dict[tuple[Field, UUID], Snapshot] = {}
    for cut in f.inputs:
        field = cut.definition.field
        if (
            definitions.setdefault((field.tool, field.field, field.version), cut.definition)
            != cut.definition
            or executions.setdefault((field, cut.execution), cut) != cut
        ):
            raise ValueError("conflicting calculation inputs")
    check()
    results: list[Result] = []
    for cut, page in zip(f.inputs, pages, strict=True):
        reader = Reader(
            grant,
            cut,
            current=lambda *_: check(),
            limit=contributions,
            _formula_fields=m.dependencies,
        )
        for sample in page:
            if not f.window.start <= sample.at < f.window.end:
                raise ValueError("outside calculation window")
        reader.add(page)
        value = reader.finish(details=True)
        if not value.complete:
            raise ValueError("incomplete calculation")
        results.append(value)
    first = results[0]
    definition = first.snapshot.definition
    if len(results) > 1:
        amount = combine(
            grant.scope,
            tuple(results),
            f.output,
            allowed=lambda *_: check(),
            limit=contributions,
            joint=grant,
        ).amount
    elif definition.mode in (Mode.REGISTER, Mode.CHECKLIST, Mode.RATIO):
        if f.output != definition.unit or first.amount is None:
            raise ValueError("incompatible calculation unit")
        amount = first.amount
    else:
        amount = first.convert(f.output)
    derived = Derived(
        grant,
        f,
        amount,
        None if f.criterion is None else amount >= f.criterion.minimum,
        tuple(r.basis for r in results),
    )
    check()
    return derived


@dataclass(frozen=True, slots=True, repr=False)
class Impact:
    """One affected use of a row in an authorized migration rehearsal."""

    episode: UUID
    recipient: UUID
    window: Span
    excluded: bool

    def __post_init__(self) -> None:
        if (
            not isinstance(self.episode, UUID)
            or not isinstance(self.recipient, UUID)
            or type(self.excluded) is not bool
            or self.window.start >= self.window.end
        ):
            raise ValueError("invalid impact")


@dataclass(frozen=True, slots=True, repr=False)
class Comparison:
    # Private to the migration owner. Never include a value or expose to the recipient.
    checked: int
    first_difference: UUID | None


type Population = Mapping[tuple[UUID, UUID], frozenset[Impact]]


def compare_versions(
    rows: tuple[Record, ...],
    before: Qualification,
    after: Qualification,
    old: Population,
    proposed: Population,
    *,
    current: Callable[[Qualification, Qualification], bool],
    limit: int,
) -> Comparison | None:
    """Require the whole authorized inventory, including excluded rows, on both sides."""
    if (
        type(limit) is not int
        or not 0 < len(rows) <= limit
        or len(old) != len(rows)
        or len(proposed) != len(rows)
        or before.grant.scope != after.grant.scope
        or not before.permits(before.column, before.purpose, before.use)
        or not after.permits(after.column, before.purpose, before.use)
        or not _pair(before, after, current)
    ):
        return None
    indexed = {(r.row, r.revision): r for r in rows}
    if (
        len(indexed) != len(rows)
        or indexed.keys() != before.admitted
        or indexed.keys() != after.admitted
        or old.keys() != indexed.keys()
        or proposed.keys() != indexed.keys()
    ):
        return None
    remaining = limit
    for population in (old, proposed):
        for effects in population.values():
            if not isinstance(effects, frozenset) or not effects:
                return None
            remaining -= len(effects)
            if remaining < 0 or any(not isinstance(e, Impact) for e in effects):
                return None
    if any(not before.admits(row) or not after.admits(row) for row in rows):
        return None

    invalidated = False

    def allowed(left: Qualification, right: Qualification) -> bool:
        nonlocal invalidated
        invalidated = invalidated or not _pair(left, right, current)
        return not invalidated

    for i, key in enumerate(sorted(indexed), 1):
        row = indexed[key]
        if (
            old[key] != proposed[key]
            or preview_revision(row, before, after, current=allowed) is None
        ):
            return Comparison(i, row.row) if allowed(before, after) else None
    return Comparison(len(indexed), None) if allowed(before, after) else None
