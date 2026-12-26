"""K23-26. Scalar producer boundary, not a registry or an expression evaluator."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from types import MappingProxyType
from uuid import UUID

from dante.modules.intelligence.contracts.bounded_json import Bounds, decode_decimal

from .contributions import Field, Scope, ToolGrant
from .dependencies import dependencies
from .measurements import Definition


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


type Value = str | UUID | Fraction | Missing


@dataclass(frozen=True, slots=True, repr=False)
class Column:
    field: Field
    shape: Shape
    options: frozenset[UUID] = frozenset()
    retired: frozenset[UUID] = frozenset()
    quantity: Definition | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.shape, Shape)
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
class Record:
    scope: Scope
    tool: UUID
    row: UUID
    revision: UUID
    cells: Mapping[Column, Value]

    def __post_init__(self) -> None:
        cells = dict(self.cells)
        if (
            not all(isinstance(v, UUID) for v in (self.tool, self.row, self.revision))
            or len({c.field.field for c in cells}) != len(cells)
            or any(c.field.tool != self.tool for c in cells)
        ):
            raise ValueError("invalid record")
        for c, value in cells.items():
            if isinstance(value, Missing):
                continue
            if (
                (c.shape is Shape.TEXT and type(value) is str)
                or (c.shape is Shape.OPTION and value in c.options)
                or (c.shape is Shape.QUANTITY and isinstance(value, Fraction))
            ):
                continue
            raise ValueError("invalid record value")
        object.__setattr__(self, "cells", MappingProxyType(cells))


def _value(c: Column, raw: object) -> Value:
    if isinstance(raw, dict) and raw.keys() == {"missing"} and isinstance(raw["missing"], str):
        return Missing(raw["missing"])
    if c.shape is Shape.TEXT and isinstance(raw, str):
        raw.encode("utf-8", "strict")
        return raw
    if c.shape is Shape.OPTION and isinstance(raw, str):
        option = UUID(raw)
        if str(option) == raw and option in c.options and option not in c.retired:
            return option
    if c.shape is Shape.QUANTITY and isinstance(raw, Fraction):
        return raw
    raise ValueError("invalid field value")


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
) -> Record:
    """Return one candidate for native CAS. Omission differs from explicit removal."""
    if (
        expected != record.revision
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
        # Only object -> scalar or object -> {missing: tag} is admitted.
        command = decode_decimal(body, Bounds(byte_limit, 2, 1 + field_limit * 4, 64))
        if not isinstance(command, dict) or not command.keys() <= allowed.keys():
            raise ValueError
        cells = dict(record.cells)
        for key, raw in command.items():
            col = allowed[key]
            cells[col] = _value(col, raw)
    except ValueError, RecursionError:
        raise ValueError("invalid field command") from None
    candidate = Record(record.scope, record.tool, record.row, revision, cells)
    if len(cells) > field_limit or not valid(candidate):
        raise ValueError("incompatible record")
    return candidate


@dataclass(frozen=True, slots=True, repr=False)
class Qualification:
    grant: ToolGrant
    column: Column
    purpose: UUID
    mapping: UUID
    # Positive admission by exact record revision, never a backfill by field alone.
    admitted: frozenset[tuple[UUID, UUID]]


def project(
    record: Record,
    column: Column,
    purpose: UUID,
    *,
    qualified: Qualification | None,
    current: Callable[[Qualification], bool],
) -> Value | None:
    q = qualified
    if (
        q is None
        or q.grant.scope != record.scope
        or q.column != column
        or not isinstance(q.mapping, UUID)
        or not isinstance(purpose, UUID)
        or q.purpose != purpose
        or column.field not in q.grant.fields
        or (record.row, record.revision) not in q.admitted
        or not current(q)
    ):
        return None
    value = record.cells.get(column)
    if isinstance(value, Missing) or not current(q):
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
