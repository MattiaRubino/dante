"""C21 bounds for configuration review and request-local admission.

A process gate cannot establish deployment-wide free slots. The durable
coordinator remains a prerequisite for autonomous or distributed execution.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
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
        if not self.role or any(not count(size) for size, _ in self.engines):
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
            self.deadline.utcoffset() is None
            or min(self.work, self.closing, self.margin) < timedelta()
        ):
            raise ValueError("invalid_timing")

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
        if self.control and (self.tokens or self.memory or self.children):
            raise ValueError("not_control_work")


class Slots:
    """Atomic local group admission. Expiry never proves physical release."""

    def __init__(self, capacity: Capacity) -> None:
        self.capacity = capacity
        self._active: dict[UUID, Demand] = {}
        self._lock = RLock()

    def acquire(self, demand: Demand, now: datetime) -> bool:
        with self._lock:
            if demand.attempt in self._active or not demand.schedule.useful(now):
                return False
            c = self.capacity
            if demand.control:
                if sum(d.control for d in self._active.values()) >= c.controls:
                    return False
            else:
                work = [d for d in self._active.values() if not d.control]
                if (
                    len(work) >= c.in_flight
                    or sum(d.owner == demand.owner for d in work) >= c.per_owner
                    or sum(1 + d.children for d in work) + 1 + demand.children
                    > c.connections - c.controls - c.occupied_elsewhere
                    or demand.tokens > c.sequence_tokens
                    or sum(d.tokens for d in work) + demand.tokens > c.total_tokens
                    or sum(d.memory for d in work) + demand.memory > c.memory
                ):
                    return False
            self._active[demand.attempt] = demand
            return True

    def release(self, demand: Demand, *, confirmed: bool) -> bool:
        with self._lock:
            if confirmed is not True or self._active.get(demand.attempt) != demand:
                return False
            del self._active[demand.attempt]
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
