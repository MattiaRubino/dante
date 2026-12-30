"""Finite, non-executing cross-rule admission. No installed automation edges."""

from dataclasses import dataclass, fields
from datetime import datetime
from enum import StrEnum
from graphlib import CycleError, TopologicalSorter
from threading import Lock
from uuid import UUID


class Cause(StrEnum):
    USER_COMMAND = "user_command"
    SCHEDULE_OCCURRENCE = "schedule_occurrence"
    EXTERNAL_CHANGE = "external_change"
    DERIVED = "derived"
    CONTINUATION = "continuation"
    CONTROL = "control"
    UNKNOWN = "unknown"


ROOTS = frozenset({Cause.USER_COMMAND, Cause.SCHEDULE_OCCURRENCE, Cause.EXTERNAL_CHANGE})


@dataclass(frozen=True, slots=True)
class Budget:
    depth: int
    children: int
    nodes: int
    candidates: int
    effects: int
    inferences: int
    attempts: int
    cost: int
    tokens: int

    def values(self) -> tuple[int, ...]:
        return tuple(getattr(self, f.name) for f in fields(self))

    def __post_init__(self) -> None:
        if any(type(n) is not int or n < 0 for n in self.values()):
            raise ValueError("invalid_limits")


@dataclass(frozen=True, slots=True)
class Rules:
    revision: int
    rules: frozenset[str]
    aliases: tuple[tuple[str, str], ...]
    ingress: frozenset[tuple[Cause, str]]
    edges: frozenset[tuple[str, str, str]]
    maximum: Budget

    def canonical(self, name: str) -> str:
        return dict(self.aliases).get(name, name)

    def __post_init__(self) -> None:
        if (
            not isinstance(self.maximum, Budget)
            or not isinstance(self.rules, frozenset)
            or not isinstance(self.edges, frozenset)
            or not isinstance(self.ingress, frozenset)
            or not isinstance(self.aliases, tuple)
            or any(not isinstance(pair, tuple) or len(pair) != 2 for pair in self.aliases)
        ):
            raise ValueError("invalid_profile")
        names = dict(self.aliases)
        if (
            type(self.revision) is not int
            or self.revision < 1
            or len(names) != len(self.aliases)
            or self.rules.intersection(names)
            or any(not isinstance(k, str) or not k.strip() for k in self.rules.union(names))
            or not set(names.values()) <= self.rules
        ):
            raise ValueError("ambiguous_rule")
        if any(
            not isinstance(c, Cause) or c not in ROOTS or r not in self.rules
            for c, r in self.ingress
        ):
            raise ValueError("invalid_entry")
        graph: TopologicalSorter[str] = TopologicalSorter()
        for source, fact, target in self.edges:
            if source not in self.rules or target not in self.rules or not fact.strip():
                raise ValueError("invalid_edge")
            graph.add(target, source)
        try:
            graph.prepare()
        except CycleError:
            raise ValueError("rule_cycle") from None


CLOSED = Rules(1, frozenset(), (), frozenset(), frozenset(), Budget(0, 0, 0, 0, 0, 0, 0, 0, 0))


class RuleBook:
    """Atomic local composition. A policy snapshot contains no live authority."""

    def __init__(self) -> None:
        self._active = CLOSED
        self._lock = Lock()

    @property
    def active(self) -> Rules:
        with self._lock:
            return self._active

    def publish(
        self,
        *,
        revision: int,
        rules: frozenset[str],
        aliases: tuple[tuple[str, str], ...],
        ingress: frozenset[tuple[Cause, str]],
        edges: frozenset[tuple[str, str, str]],
        maximum: Budget,
    ) -> Rules:
        # Validate the combined graph before swapping. Resolve *both* endpoints
        # so a module cannot hide a cycle behind a historical name.
        names = dict(aliases)
        candidate = Rules(
            revision,
            rules,
            aliases,
            frozenset((cause, names.get(rule, rule)) for cause, rule in ingress),
            frozenset(
                (names.get(source, source), fact, names.get(target, target))
                for source, fact, target in edges
            ),
            maximum,
        )
        with self._lock:
            if candidate.revision <= self._active.revision:
                raise ValueError("stale_revision")
            self._active = candidate
        return candidate


@dataclass(frozen=True, slots=True)
class Node:
    root: UUID
    ref: UUID
    parent: UUID | None
    rule: str
    fact: str


@dataclass(frozen=True, slots=True)
class History:
    """Owner snapshot. Depth is path-local, children count the current parent only.

    Other counters are cumulative across the root. Deadline is the earliest
    applicable expiry, including live policy. Never sourced from model fields.
    """

    root: UUID
    cause: Cause
    chain: tuple[Node, ...]
    consumed: Budget
    deadline: datetime
    proven: bool
    authorized: bool
    paused: bool = False


def assess(
    pinned: Rules,
    current: Rules,
    history: History,
    target: str,
    fact: str,
    estimate: Budget,
    now: datetime,
) -> str:
    if (
        history.proven is not True
        or not isinstance(history.cause, Cause)
        or history.cause is Cause.UNKNOWN
    ):
        return "CAUSE_UNPROVEN"
    if history.authorized is not True:
        return "AUTHORITY_CHANGED"
    if history.cause in (Cause.CONTINUATION, Cause.CONTROL):
        return "OWNER_ONLY"
    revisions = (pinned, current)
    if current.revision < pinned.revision or (
        current.revision == pinned.revision and current != pinned
    ):
        return "HISTORY_UNSAFE"
    rule = pinned.canonical(target)
    if current.canonical(target) != rule:
        return "HISTORY_UNSAFE"
    if history.cause not in ROOTS or len(history.chain) != history.consumed.depth:
        return "HISTORY_UNSAFE"
    if (
        history.consumed.nodes < len(history.chain)
        or history.consumed.candidates < history.consumed.nodes
        or history.consumed.children > history.consumed.nodes - len(history.chain)
        or (not history.chain and history.consumed.nodes and not history.consumed.children)
        or not isinstance(history.deadline, datetime)
        or not fact.strip()
        or history.deadline.utcoffset() is None
        or now.utcoffset() is None
    ):
        return "HISTORY_UNSAFE"
    ancestors: set[str] = set()
    ids: set[UUID] = set()
    parent = None
    for index, node in enumerate(history.chain):
        if (
            node.root != history.root
            or node.parent != parent
            or node.ref in ids
            or node.rule in ancestors
            or node.ref == node.root
            or not node.fact.strip()
        ):
            return "HISTORY_UNSAFE"
        if parent is None:
            if (history.cause, node.rule) not in pinned.ingress:
                return "HISTORY_UNSAFE"
        elif (history.chain[index - 1].rule, node.fact, node.rule) not in pinned.edges:
            return "HISTORY_UNSAFE"
        ancestors.add(node.rule)
        ids.add(node.ref)
        parent = node.ref
    if rule in ancestors:
        return "RULE_REENTRY"
    for policy in revisions:
        if history.chain:
            if (history.chain[-1].rule, fact, rule) not in policy.edges:
                return "EDGE_DENIED"
        elif (history.cause, rule) not in policy.ingress:
            return "EDGE_DENIED"
    if now >= history.deadline:
        return "DEADLINE"
    if history.paused is not False:
        return "SOURCE_PAUSED"
    if (
        estimate.depth != 1
        or estimate.nodes != 1
        or estimate.candidates != 1
        # The root event is the synthetic parent of every first-level rule.
        or estimate.children != 1
    ):
        return "INVALID_ESTIMATE"
    for dimension, used, extra, initial, live in zip(
        fields(Budget),
        history.consumed.values(),
        estimate.values(),
        pinned.maximum.values(),
        current.maximum.values(),
        strict=True,
    ):
        if used + extra > min(initial, live):
            return f"LIMIT_{dimension.name.upper()}"
    return "ELIGIBLE"


@dataclass(frozen=True, slots=True)
class Progress:
    part: UUID
    revision: int
    missing: str
    basis: UUID
    result: str


def may_revisit(
    step: Progress,
    seen: tuple[Progress, ...],
    *,
    maximum: int,
    remaining_ms: int,
    remaining_cost: int,
) -> bool:
    """A later clock or a fresh attempt ID alone is not progress."""
    return (
        len(seen) < maximum
        and remaining_ms > 0
        and remaining_cost >= 0
        and step not in seen
        and step.revision > 0
        and bool(step.missing.strip())
        and bool(step.result.strip())
    )
