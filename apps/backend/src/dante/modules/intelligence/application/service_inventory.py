"""Private C23 owner projections. Replay returns values, never counter increments."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID

from .attention import absolute_time


class Family(StrEnum):
    TURN = "turn"
    PLAN = "plan"
    OCCASION = "occasion"
    CHANGE = "change"
    NOTICE = "notice"
    MEMORY = "memory"


class Completion(StrEnum):
    COMPLETED = "completed"
    STOPPED = "stopped"
    FAILED = "failed"
    REFUSED = "refused"
    UNKNOWN = "unknown"
    SUPERSEDED = "superseded"


class Destination(StrEnum):
    MODEL = "model"
    CONNECTOR = "connector"
    PANEL = "panel"


class Acceptance(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    UNCERTAIN = "uncertain"


class Outstanding(StrEnum):
    EFFECT = "effect"
    RESERVED = "reserved"
    UNSETTLED = "unsettled"
    PROJECTION = "projection"


@dataclass(frozen=True, slots=True, repr=False)
class Terminal:
    """Immutable original observation of a logical completion or material dispatch."""

    identity: UUID
    family: Family | Destination
    outcome: Completion | Acceptance
    at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.identity, UUID) or not (
            (isinstance(self.family, Family) and isinstance(self.outcome, Completion))
            or (isinstance(self.family, Destination) and isinstance(self.outcome, Acceptance))
        ):
            raise ValueError("invalid_terminal")
        object.__setattr__(self, "at", absolute_time(self.at))


@dataclass(frozen=True, slots=True, repr=False)
class Stock:
    """Owner revisions, with tombstones for closed entries. Holds keep their original age."""

    identity: UUID
    family: Family
    kind: Outstanding
    since: datetime
    revision: int
    observed: datetime
    active: bool

    def __post_init__(self) -> None:
        if (
            not isinstance(self.identity, UUID)
            or not isinstance(self.family, Family)
            or not isinstance(self.kind, Outstanding)
            or type(self.revision) is not int
            or self.revision < 1
            or type(self.active) is not bool
        ):
            raise ValueError("invalid_stock")
        object.__setattr__(self, "since", absolute_time(self.since))
        object.__setattr__(self, "observed", absolute_time(self.observed))
        if self.since > self.observed:
            raise ValueError("invalid_stock_time")

    @property
    def key(self) -> tuple[Family, Outstanding, UUID]:
        kind = Outstanding.RESERVED if self.kind is Outstanding.UNSETTLED else self.kind
        return self.family, kind, self.identity


@dataclass(frozen=True, slots=True)
class Inventory:
    start: datetime
    end: datetime
    as_of: datetime
    complete: bool
    check_observer: bool
    age_limit: timedelta
    completed: tuple[tuple[Family, Completion, int], ...]
    attempts: tuple[tuple[Destination, Acceptance, int], ...]
    outstanding: tuple[tuple[Family, Outstanding, bool, int], ...]
    projection_lag: tuple[tuple[Family, timedelta], ...]


def inventory(
    terminals: Iterable[Terminal],
    revisions: Iterable[Stock],
    *,
    start: datetime,
    end: datetime,
    as_of: datetime,
    age_limit: timedelta,
    complete: bool,
    heartbeat: bool,
) -> Inventory:
    """Consume overlapping pages once. Counts in an incomplete inventory are observations only."""
    start, end, as_of = map(absolute_time, (start, end, as_of))
    if not start < end <= as_of or age_limit <= timedelta():
        raise ValueError("invalid_inventory_window")
    completed: Counter[tuple[Family, Completion]] = Counter()
    attempts: Counter[tuple[Destination, Acceptance]] = Counter()
    seen: dict[tuple[Family | Destination, UUID], Terminal] = {}
    for terminal in terminals:
        if terminal.at > as_of:
            continue
        key = (terminal.family, terminal.identity)
        if key in seen:
            if seen[key] != terminal:
                raise ValueError("conflicting_terminal")
            continue
        seen[key] = terminal
        if start <= terminal.at < end:
            if isinstance(terminal.family, Family) and isinstance(terminal.outcome, Completion):
                completed[terminal.family, terminal.outcome] += 1
            elif isinstance(terminal.family, Destination) and isinstance(
                terminal.outcome, Acceptance
            ):
                attempts[terminal.family, terminal.outcome] += 1

    latest: dict[tuple[Family, Outstanding, UUID], Stock] = {}
    history: dict[tuple[tuple[Family, Outstanding, UUID], int], Stock] = {}
    for row in revisions:
        if row.observed > as_of:
            continue
        stock_key = row.key
        if history.setdefault((stock_key, row.revision), row) != row:
            raise ValueError("conflicting_stock")
        if stock_key not in latest or row.revision > latest[stock_key].revision:
            latest[stock_key] = row
    stock: Counter[tuple[Family, Outstanding, bool]] = Counter()
    lag: dict[Family, timedelta] = {}
    for entry in latest.values():
        if not entry.active:
            continue
        age = as_of - entry.since
        if entry.kind is Outstanding.PROJECTION:
            lag[entry.family] = max(age, lag.get(entry.family, timedelta()))
        else:
            stock[entry.family, entry.kind, age >= age_limit] += 1
    return Inventory(
        start,
        end,
        as_of,
        complete is True,
        heartbeat is not True,
        age_limit,
        tuple((*k, completed[k]) for k in sorted(completed)),
        tuple((*k, attempts[k]) for k in sorted(attempts)),
        tuple((*k, stock[k]) for k in sorted(stock)),
        tuple(sorted(lag.items())),
    )
