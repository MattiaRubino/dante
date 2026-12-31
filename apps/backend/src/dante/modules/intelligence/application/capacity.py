"""C21 bounds for configuration review and request-local admission.

The process gate and the durable coordinator share one admission rule.
Only the coordinator can account for competing executors on other nodes.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from threading import RLock
from uuid import UUID

from .exposure import count


@dataclass(frozen=True, slots=True)
class Process:
    role: str
    replicas: int
    extra_during_update: int
    # (pool size, overflow) per engine. No unbounded overflow.
    engines: tuple[tuple[int, int], ...]

    def peak(self, *, updating: bool) -> int:
        replicas = count(self.replicas)
        extra = count(self.extra_during_update)
        if (
            type(updating) is not bool
            or not self.role
            or not isinstance(self.engines, tuple)
            or any(
                not isinstance(engine, tuple) or len(engine) != 2 or not count(engine[0])
                for engine in self.engines
            )
        ):
            raise ValueError("unbounded_process")
        return (replicas + (extra if updating else 0)) * sum(
            size + count(overflow) for size, overflow in self.engines
        )


@dataclass(frozen=True, slots=True)
class Connections:
    revision: str
    maximum: int
    privileged: int
    other_clients: int
    emergency: int
    processes: tuple[Process, ...]

    def headroom(self, *, updating: bool) -> int:
        if (
            not self.revision
            or not self.processes
            or len({p.role for p in self.processes}) != len(self.processes)
        ):
            raise ValueError("ambiguous_inventory")
        available = (
            count(self.maximum)
            - count(self.privileged)
            - count(self.other_clients)
            - count(self.emergency)
        )
        return available - sum(p.peak(updating=updating) for p in self.processes)

    def verify(self, *, updating: bool) -> None:
        if self.headroom(updating=updating) < 0:
            raise ValueError("connection_budget")


@dataclass(frozen=True, slots=True)
class Schedule:
    deadline: datetime
    work: timedelta
    closing: timedelta
    margin: timedelta
    inclusive: bool = False

    def __post_init__(self) -> None:
        if (
            type(self.inclusive) is not bool
            or self.deadline.utcoffset() is None
            or min(self.work, self.closing, self.margin) < timedelta()
        ):
            raise ValueError("invalid_timing")
        object.__setattr__(self, "deadline", self.deadline.astimezone(UTC))

    def slack(self, now: datetime, expected_wait: timedelta = timedelta()) -> timedelta:
        if now.utcoffset() is None or expected_wait < timedelta():
            raise ValueError("invalid_clock")
        return (
            self.deadline.astimezone(UTC)
            - now.astimezone(UTC)
            - self.work
            - self.closing
            - self.margin
            - expected_wait
        )

    def useful(
        self, now: datetime, *, wait: timedelta = timedelta(), drift: timedelta = timedelta()
    ) -> bool:
        remaining = self.slack(now, wait)
        return abs(drift) <= self.margin and (
            remaining > timedelta() or (self.inclusive and remaining == timedelta())
        )

    def wait_seconds(self, now: datetime, pool_timeout: timedelta | None = None) -> float:
        left = self.slack(now)
        return max(
            0.0, (min(left, pool_timeout) if pool_timeout is not None else left).total_seconds()
        )


@dataclass(frozen=True, slots=True)
class Capacity:
    connections: int
    controls: int
    occupied_elsewhere: int
    in_flight: int
    per_owner: int
    sequence_tokens: int
    total_tokens: int
    memory: int

    def __post_init__(self) -> None:
        if (
            count(self.controls) + count(self.occupied_elsewhere) > count(self.connections)
            or not self.controls
            or not count(self.in_flight)
            or not count(self.per_owner)
            or not count(self.sequence_tokens)
            or self.sequence_tokens > count(self.total_tokens)
        ):
            raise ValueError("invalid_capacity")
        count(self.memory)

    def parent_limit(self, children: int) -> int:
        return min(
            self.in_flight,
            (self.connections - self.controls - self.occupied_elsewhere) // (1 + count(children)),
        )


@dataclass(frozen=True, slots=True)
class Demand:
    attempt: UUID
    owner: UUID
    schedule: Schedule
    children: int
    tokens: int
    memory: int
    control: bool = False

    def __post_init__(self) -> None:
        count(self.children)
        count(self.memory)
        count(self.tokens)
        if type(self.control) is not bool or (
            self.control and (self.tokens or self.memory or self.children)
        ):
            raise ValueError("not_control_work")


class Admission(StrEnum):
    ACQUIRED = "acquired"
    DUPLICATE = "duplicate"
    EXPIRED = "expired"
    TOO_LARGE = "too_large"
    BUSY = "busy"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True, slots=True)
class Usage:
    controls: int
    ordinary: int
    owned: int
    connections: int
    tokens: int
    memory: int

    def decide(self, c: Capacity, demand: Demand, now: datetime, *, duplicate: bool) -> Admission:
        if duplicate:
            return Admission.DUPLICATE
        if not demand.schedule.useful(now):
            return Admission.EXPIRED
        if demand.control:
            return Admission.BUSY if self.controls >= c.controls else Admission.ACQUIRED
        available = c.connections - c.controls - c.occupied_elsewhere
        required = 1 + demand.children
        if required > available or demand.tokens > c.sequence_tokens or demand.memory > c.memory:
            return Admission.TOO_LARGE
        if (
            self.ordinary >= c.in_flight
            or self.owned >= c.per_owner
            or self.connections + required > available
            or self.tokens + demand.tokens > c.total_tokens
            or self.memory + demand.memory > c.memory
        ):
            return Admission.BUSY
        return Admission.ACQUIRED


class Slots:
    """Atomic process admission. Only confirmed physical release frees a slot."""

    def __init__(self, capacity: Capacity) -> None:
        self.capacity = capacity
        self._active: dict[UUID, Demand] = {}
        self._owners: dict[UUID, int] = {}
        self._controls = self._connections = self._tokens = self._memory = 0
        self._lock = RLock()

    def acquire(self, demand: Demand, now: datetime) -> bool:
        return self.admit(demand, now) is Admission.ACQUIRED

    def admit(self, demand: Demand, now: datetime) -> Admission:
        """Only BUSY is a candidate for another cycle with the same limits."""
        with self._lock:
            usage = Usage(
                self._controls,
                len(self._active) - self._controls,
                self._owners.get(demand.owner, 0),
                self._connections,
                self._tokens,
                self._memory,
            )
            result = usage.decide(
                self.capacity, demand, now, duplicate=demand.attempt in self._active
            )
            if result != Admission.ACQUIRED:
                return result
            if demand.control:
                self._controls += 1
            else:
                self._owners[demand.owner] = usage.owned + 1
                self._connections += 1 + demand.children
                self._tokens += demand.tokens
                self._memory += demand.memory
            self._active[demand.attempt] = demand
            return Admission.ACQUIRED

    def release(self, demand: Demand, *, confirmed: bool) -> bool:
        with self._lock:
            if confirmed is not True or self._active.get(demand.attempt) != demand:
                return False
            del self._active[demand.attempt]
            if demand.control:
                self._controls -= 1
            else:
                self._owners[demand.owner] -= 1
                if not self._owners[demand.owner]:
                    del self._owners[demand.owner]
                self._connections -= 1 + demand.children
                self._tokens -= demand.tokens
                self._memory -= demand.memory
            return True


def periodic_cost(
    span: timedelta, interval: timedelta, per_check: int, final: int, *, include_end: bool = False
) -> int:
    if span <= timedelta() or interval <= timedelta():
        raise ValueError("invalid_period")
    n, remaining = divmod(span, interval)
    return (n + int(bool(remaining) or include_end)) * count(per_check) + count(final)


def drain_minutes(backlog: int, capacity: int, arrivals: int) -> int | None:
    net = count(capacity) - count(arrivals)
    if not count(backlog):
        return 0
    return (backlog + net - 1) // net if net > 0 else None


class Resident:
    """One local runtime incarnation. A fault fences its whole batch.

    A new, independently checked process gets its own incarnation. The pool
    remains shared until all physical releases from the old process arrive.
    """

    def __init__(self, slots: Slots, *, ready: bool) -> None:
        self._slots = slots
        self._ready = ready is True
        self._lock = RLock()
        self._running: dict[UUID, Demand] = {}
        self._cancelled: set[UUID] = set()

    @property
    def ready(self) -> bool:
        with self._lock:
            return self._ready

    def admit(self, demand: Demand, now: datetime) -> Admission:
        with self._lock:
            if demand.control or not self._ready:
                return Admission.UNAVAILABLE
            admission = self._slots.admit(demand, now)
            if admission is Admission.ACQUIRED:
                self._running[demand.attempt] = demand
            return admission

    def cancel(self, demand: Demand) -> bool:
        """Withdraw result authority. Never assert the physical work stopped."""
        with self._lock:
            if self._running.get(demand.attempt) != demand:
                return False
            self._cancelled.add(demand.attempt)
            return True

    def isolate(self) -> None:
        with self._lock:
            self._ready = False

    def permitted(self, demand: Demand, now: datetime) -> bool:
        with self._lock:
            return (
                self._ready
                and self._running.get(demand.attempt) == demand
                and demand.attempt not in self._cancelled
                and demand.schedule.useful(now)
            )

    def release(self, demand: Demand, *, confirmed: bool) -> bool:
        with self._lock:
            if self._running.get(demand.attempt) != demand or not self._slots.release(
                demand, confirmed=confirmed
            ):
                return False
            del self._running[demand.attempt]
            self._cancelled.discard(demand.attempt)
            return True
