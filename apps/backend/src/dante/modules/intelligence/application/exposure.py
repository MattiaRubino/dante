"""C22 reconciliation model. Exact units, immutable facts and no dispatch authority.

The local book exercises the same movement arithmetic as the Home reader.
It cannot issue a durable claim. Only the PostgreSQL owner can do that.
"""

from bisect import bisect_right
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, time, timedelta
from enum import StrEnum
from fractions import Fraction
from threading import RLock
from uuid import UUID
from zoneinfo import ZoneInfo


def count(value: int) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("invalid_units")
    return value


@dataclass(frozen=True, slots=True)
class Balance:
    opening: int = 0
    reserved: int = 0
    exposed: int = 0
    confirmed: int = 0

    def __post_init__(self) -> None:
        for n in (self.opening, self.reserved, self.exposed, self.confirmed):
            count(n)

    @property
    def total(self) -> int:
        return self.opening + self.reserved + self.exposed + self.confirmed

    def __add__(self, other: Balance) -> Balance:
        return Balance(
            self.opening + other.opening,
            self.reserved + other.reserved,
            self.exposed + other.exposed,
            self.confirmed + other.confirmed,
        )

    def __sub__(self, other: Balance) -> Balance:
        return Balance(
            self.opening - other.opening,
            self.reserved - other.reserved,
            self.exposed - other.exposed,
            self.confirmed - other.confirmed,
        )


class Unit(StrEnum):
    USD_NANO = "usd_nano"
    TOKENS = "tokens"
    INVOCATIONS = "invocations"
    NODES = "nodes"
    ATTEMPTS = "attempts"


@dataclass(frozen=True, slots=True)
class Window:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("naive_window")
        object.__setattr__(self, "start", self.start.astimezone(UTC))
        object.__setattr__(self, "end", self.end.astimezone(UTC))
        if self.end <= self.start:
            raise ValueError("empty_window")

    @classmethod
    def civil_day(cls, now: datetime, zone: str) -> Window:
        if now.utcoffset() is None:
            raise ValueError("naive_window")
        tz = ZoneInfo(zone)
        start = datetime.combine(now.astimezone(tz).date(), time(), tz)
        return cls(start, start + timedelta(days=1))


@dataclass(frozen=True, slots=True)
class Pace:
    """Burst and sustained rate in exact units per interval, without overdraft."""

    burst: int
    refill: int
    interval: timedelta
    initial: int

    def __post_init__(self) -> None:
        if (
            not count(self.burst)
            or not count(self.refill)
            or not isinstance(self.interval, timedelta)
            or self.interval <= timedelta(0)
            or count(self.initial) > self.burst
        ):
            raise ValueError("invalid_pace")


_MICROSECOND = timedelta(microseconds=1)


class _Bucket:
    """Debt in units times interval microseconds. Only transfer starts refill.

    A pending hold occupies room but cannot refill before transfer. Keep the
    current busy period to undo a late non-dispatch at its original instant.
    """

    def __init__(self, pace: Pace, start: datetime) -> None:
        self.pace = pace
        self.scale = pace.interval // _MICROSECOND
        self.start = start
        self.at = start
        self.opening = (pace.burst - pace.initial) * self.scale
        self.debt = self.opening
        self.events: dict[UUID, tuple[datetime, int]] = {}

    def outstanding(self, now: datetime) -> int:
        if now < self.at:
            raise ValueError("clock_regression")
        elapsed = (now - self.at) // _MICROSECOND
        return max(0, self.debt - elapsed * self.pace.refill)

    def permits(self, now: datetime, required: int) -> bool:
        return self.outstanding(now) <= (self.pace.burst - required) * self.scale

    def consume(self, attempt: UUID, now: datetime, quantity: int) -> None:
        left = self.outstanding(now)
        if not left:
            self.opening = 0
            self.events.clear()
        if quantity:
            self.events[attempt] = now, quantity
        self.at = now
        self.debt = left + quantity * self.scale

    def cancel(self, attempt: UUID) -> None:
        if self.events.pop(attempt, None) is None:
            return
        last = self.at
        self.at, self.debt = self.start, self.opening
        for instant, quantity in self.events.values():
            self.debt = self.outstanding(instant) + quantity * self.scale
            self.at = instant
        self.debt = self.outstanding(last)
        self.at = last


@dataclass(frozen=True, slots=True)
class ServicePolicy:
    """The owner binds all applicable service counters to a route and tariff."""

    route: str
    tariff: str
    revision: int
    window: Window
    dimensions: frozenset[tuple[str, Unit]]

    def __post_init__(self) -> None:
        if (
            not self.route.strip()
            or not self.tariff.strip()
            or not count(self.revision)
            or not isinstance(self.window, Window)
            or not isinstance(self.dimensions, frozenset)
            or not self.dimensions
            or any(not name.strip() or not isinstance(unit, Unit) for name, unit in self.dimensions)
        ):
            raise ValueError("invalid_service_policy")


@dataclass(frozen=True, slots=True)
class Limit:
    scope: str
    unit: Unit
    window: Window
    revision: int
    maximum: int
    opening: Balance = Balance()
    pace: Pace | None = None

    def __post_init__(self) -> None:
        if not self.scope.strip() or not isinstance(self.unit, Unit) or not count(self.revision):
            raise ValueError("invalid_limit")
        count(self.maximum)
        if self.pace is not None and (
            not isinstance(self.pace, Pace) or self.unit not in (Unit.ATTEMPTS, Unit.TOKENS)
        ):
            raise ValueError("invalid_pace_dimension")


@dataclass(frozen=True, slots=True)
class Cost:
    nano: int
    tokens: int
    nodes: int = 0

    def __post_init__(self) -> None:
        count(self.nano)
        count(self.tokens)
        count(self.nodes)

    def quantity(self, unit: Unit) -> int:
        return {
            Unit.USD_NANO: self.nano,
            Unit.TOKENS: self.tokens,
            Unit.NODES: self.nodes,
            Unit.INVOCATIONS: 1,
            Unit.ATTEMPTS: 1,
        }[unit]


@dataclass(frozen=True, slots=True)
class Reservation:
    work: UUID
    revision: int
    step: UUID
    ordinal: int
    route: str
    tariff: str
    scopes: frozenset[str]
    cost: Cost
    deadline: datetime

    def __post_init__(self) -> None:
        if (
            not count(self.revision)
            or count(self.ordinal) not in (1, 2)
            or not isinstance(self.work, UUID)
            or not isinstance(self.step, UUID)
            or not isinstance(self.scopes, frozenset)
            or not self.scopes
            or any(not isinstance(s, str) or not s.strip() for s in self.scopes)
            or not self.route.strip()
            or not self.tariff.strip()
            or self.deadline.utcoffset() is None
        ):
            raise ValueError("invalid_reservation")
        object.__setattr__(self, "deadline", self.deadline.astimezone(UTC))

    @property
    def key(self) -> tuple[UUID, int, UUID, int]:
        return self.work, self.revision, self.step, self.ordinal


class Kind(StrEnum):
    UNKNOWN = "unknown"
    NOT_SENT = "not_sent"
    PARTIAL = "partial"
    FINAL = "final"
    SUBSTITUTE = "substitute"
    INCREMENT = "increment"


@dataclass(frozen=True, slots=True)
class Proof:
    source: str
    scope: str
    ref: str
    attempt: UUID
    kind: Kind
    nano: int | None = None
    previous: str | None = None
    tokens: int | None = None

    def __post_init__(self) -> None:
        if (
            not self.source
            or not self.scope
            or not self.ref
            or not isinstance(self.kind, Kind)
            or (self.nano is None) != (self.kind in {Kind.UNKNOWN, Kind.NOT_SENT})
            or bool(self.previous) != (self.kind in {Kind.SUBSTITUTE, Kind.INCREMENT})
            or (self.tokens is not None and self.kind not in {Kind.FINAL, Kind.SUBSTITUTE})
        ):
            raise ValueError("invalid_proof")
        if self.nano is not None:
            count(self.nano)
        if self.tokens is not None:
            count(self.tokens)

    @property
    def identity(self) -> tuple[str, str, str]:
        return self.source, self.scope, self.ref


@dataclass(frozen=True, slots=True)
class Exposure:
    maximum: int
    confirmed: int = 0
    final: bool = False
    conflict: bool = False

    def __post_init__(self) -> None:
        count(self.maximum)
        count(self.confirmed)

    @property
    def balance(self) -> Balance:
        residual = 0 if self.final and not self.conflict else max(0, self.maximum - self.confirmed)
        return Balance(confirmed=self.confirmed, exposed=residual)

    @property
    def overrun(self) -> int:
        return max(0, self.confirmed - self.maximum)


@dataclass(frozen=True, slots=True)
class Position:
    reservation: Reservation
    limits: tuple[Limit, ...]
    invocation: UUID | None = None
    attempt: UUID | None = None
    last: Proof | None = None
    amount: Exposure | None = None
    tokens: int | None = None
    released: bool = False
    policy_revisions: tuple[int, ...] = ()
    reserved_at: datetime | None = None

    def balance(self, unit: Unit) -> Balance:
        if self.released:
            return Balance()
        requested = self.reservation.cost.quantity(unit)
        if not self.amount:
            return Balance(reserved=requested)
        if unit is Unit.USD_NANO:
            return self.amount.balance
        if unit is Unit.TOKENS:
            if self.tokens is None:
                return Balance(exposed=requested)
            pending = max(0, requested - self.tokens) if self.amount.conflict else 0
            return Balance(confirmed=self.tokens, exposed=pending)
        return Balance(confirmed=requested)


class Forecast:
    """Atomic in-process comparison only. Never connect this class to a transport."""

    def __init__(
        self, limits: tuple[Limit, ...], *, policies: tuple[ServicePolicy, ...] = ()
    ) -> None:
        self._policies: dict[str, list[ServicePolicy]] = {}
        for policy in sorted(policies, key=lambda p: p.window.start):
            series = self._policies.setdefault(policy.route, [])
            if series and (
                series[-1].window.end > policy.window.start
                or series[-1].revision >= policy.revision
            ):
                raise ValueError("invalid_service_policy")
            series.append(policy)
        self._buckets = {
            lim: _Bucket(lim.pace, lim.window.start) for lim in limits if lim.pace is not None
        }
        self._windows: dict[str, dict[Unit, list[Limit]]] = {}
        for limit in sorted(limits, key=lambda item: item.window.start):
            periods = self._windows.setdefault(limit.scope, {}).setdefault(limit.unit, [])
            if periods and periods[-1].window.end > limit.window.start:
                raise ValueError("overlapping_limit")
            periods.append(limit)
        self._balances = {limit: limit.opening for limit in limits}
        self._attempts: dict[UUID, tuple[UUID, int, UUID, int]] = {}
        self._invocations: set[UUID] = set()
        self._lock = RLock()
        self._positions: dict[tuple[UUID, int, UUID, int], Position] = {}
        self._proofs: dict[tuple[str, str, str], Proof] = {}
        self._blocked: set[str] = set()

    @property
    def blocked(self) -> frozenset[str]:
        with self._lock:
            return frozenset(self._blocked)

    @property
    def movements(self) -> tuple[Proof, ...]:
        with self._lock:
            return tuple(self._proofs.values())

    def _store(self, position: Position) -> Position:
        # Publish one delta under the same lock as admission. Period changes
        # debit the old window only once all checks on the new window passed.
        key = position.reservation.key
        prior = self._positions.get(key)
        balances = {}
        if prior:
            for limit in prior.limits:
                balances[limit] = self._balances[limit] - prior.balance(limit.unit)
        for limit in position.limits:
            balances[limit] = balances.get(limit, self._balances[limit]) + position.balance(
                limit.unit
            )
        self._balances.update(balances)
        self._positions[key] = position
        return position

    def balance(self, limit: Limit) -> Balance:
        with self._lock:
            if limit not in self._balances:
                raise ValueError("unknown_limit")
            return self._balances[limit]

    def discrepancy(self, limit: Limit, billed: int) -> int:
        # Project-level evidence cannot settle an individual attempt.
        b = self.balance(limit)
        return count(billed) - b.confirmed - b.opening

    def _active(self, scope: str, now: datetime) -> dict[Unit, Limit]:
        active = {}
        for unit, periods in self._windows.get(scope, {}).items():
            index = bisect_right(periods, now, key=lambda item: item.window.start) - 1
            if index >= 0 and now < periods[index].window.end:
                active[unit] = periods[index]
        return active

    def _dimensions(
        self, r: Reservation, now: datetime, old: Position | None
    ) -> tuple[tuple[Limit, ...], tuple[int, ...]]:
        required = set(r.scopes)
        revisions: tuple[int, ...] = ()
        dimensions: set[tuple[str, Unit]] = set()
        if self._policies:
            policies = self._policies.get(r.route, [])
            index = bisect_right(policies, now, key=lambda p: p.window.start) - 1
            if index < 0 or now >= policies[index].window.end or policies[index].tariff != r.tariff:
                raise ValueError("service_policy")
            policy = policies[index]
            revisions = (policy.revision,)
            dimensions.update(policy.dimensions)
            if old:
                if policy.revision < old.policy_revisions[-1]:
                    raise ValueError("clock_regression")
                if policy.revision != old.policy_revisions[-1]:
                    revisions = (*old.policy_revisions, policy.revision)
                    dimensions.update((lim.scope, lim.unit) for lim in old.limits)
            required.update(scope for scope, _ in dimensions)
        active: dict[tuple[str, Unit], Limit] = {}
        for scope in sorted(required):
            windows = self._active(scope, now)
            if not windows or len(windows) != len(self._windows[scope]):
                raise ValueError("missing_dimension" if self._policies else "missing_limit")
            active.update(((scope, unit), lim) for unit, lim in windows.items())
        if not dimensions <= active.keys():
            raise ValueError("missing_dimension")
        if not any(limit.unit is Unit.USD_NANO for limit in active.values()):
            raise ValueError("missing_limit")
        return tuple(active.values()), revisions

    def _check(self, r: Reservation, now: datetime) -> tuple[tuple[Limit, ...], tuple[int, ...]]:
        if now.utcoffset() is None or now >= r.deadline or r.route in self._blocked:
            raise ValueError("route_closed")
        if r.ordinal == 2:
            first = self._positions.get((r.work, r.revision, r.step, 1))
            if (
                not first
                or first.released
                or first.reservation.scopes != r.scopes
                or r.deadline > first.reservation.deadline
                or not first.amount
                or not first.amount.final
                or first.amount.conflict
                or first.amount.overrun
                or (first.tokens or 0) > first.reservation.cost.tokens
            ):
                raise ValueError("unresolved_predecessor")
        now = now.astimezone(UTC)
        old = self._positions.get(r.key)
        if old and old.reserved_at and now < old.reserved_at:
            raise ValueError("clock_regression")
        active, revisions = self._dimensions(r, now, old)
        carried = set(old.limits) if old else set()
        for limit in active:
            # At transfer the existing reservation already holds this quantity.
            extra = 0 if limit in carried else r.cost.quantity(limit.unit)
            if self._balances[limit].total + extra > limit.maximum:
                raise ValueError("limit_" + limit.unit.value)
            bucket = self._buckets.get(limit)
            if bucket and not bucket.permits(now, self._balances[limit].reserved + extra):
                raise ValueError("pace_" + limit.unit.value)
        return active, revisions

    def require_dimensions(self, scope: str, now: datetime, expected: frozenset[Unit]) -> None:
        if now.utcoffset() is None or not expected <= self._active(scope, now).keys():
            raise ValueError("missing_dimension")

    def allocate(self, r: Reservation, now: datetime, invocation: UUID, attempt: UUID) -> Position:
        """Same-instant reserve and transfer. Roll back only a newly staged hold."""
        with self._lock:
            if r.key in self._positions:
                raise ValueError("duplicate_step")
            self.reserve(r, now)
            try:
                return self.transfer(r, now, invocation, attempt)
            except ValueError:
                self.release(r)
                del self._positions[r.key]
                raise

    def reserve(self, r: Reservation, now: datetime) -> Position:
        with self._lock:
            old = self._positions.get(r.key)
            if old:
                if old.reservation != r:
                    raise ValueError("intent_conflict")
                return old
            limits, revisions = self._check(r, now)
            return self._store(
                Position(r, limits, policy_revisions=revisions, reserved_at=now.astimezone(UTC))
            )

    def transfer(self, r: Reservation, now: datetime, invocation: UUID, attempt: UUID) -> Position:
        with self._lock:
            old = self._positions.get(r.key)
            if not old or old.reservation != r or old.released:
                raise ValueError("missing_reservation")
            if not isinstance(invocation, UUID) or not isinstance(attempt, UUID):
                raise ValueError("invalid_attempt")
            if old.invocation == invocation and old.attempt == attempt:
                return old
            if old.attempt or invocation in self._invocations or attempt in self._attempts:
                raise ValueError("duplicate_attempt")
            # Move the parent's reservation only after every new period admits it.
            limits, revisions = self._check(r, now)
            pos = replace(
                old,
                limits=limits,
                policy_revisions=revisions,
                invocation=invocation,
                attempt=attempt,
                amount=Exposure(r.cost.nano),
            )
            self._store(pos)
            for limit in limits:
                bucket = self._buckets.get(limit)
                if bucket:
                    bucket.consume(attempt, now.astimezone(UTC), r.cost.quantity(limit.unit))
            self._invocations.add(invocation)
            self._attempts[attempt] = r.key
            return pos

    def release(self, r: Reservation) -> None:
        with self._lock:
            old = self._positions[r.key]
            if old.attempt or old.reservation != r:
                raise ValueError("proof_required")
            self._store(replace(old, released=True))

    def reconcile(self, proof: Proof) -> Position:
        with self._lock:
            key = self._attempts.get(proof.attempt)
            pos = self._positions.get(key) if key else None
            if not pos or not pos.amount or proof.scope not in pos.reservation.scopes:
                raise ValueError("unmatched_receipt")
            current = pos.amount
            prior = self._proofs.get(proof.identity)
            if prior == proof:
                return pos
            kind = proof.kind
            replacement = kind in {Kind.SUBSTITUTE, Kind.INCREMENT}
            if prior or (
                replacement
                and (
                    not pos.last
                    or not current.final
                    or (proof.source, proof.scope, proof.previous) != pos.last.identity
                )
            ):
                self._blocked.add(pos.reservation.route)
                # Retain the exposure without booking an unlinked delta as a payment.
                self._store(
                    replace(
                        pos,
                        released=False,
                        tokens=max(pos.tokens or 0, proof.tokens or 0),
                        amount=replace(
                            current, conflict=True, maximum=max(current.maximum, proof.nano or 0)
                        ),
                    )
                )
                raise ValueError("receipt_conflict")
            if kind is Kind.UNKNOWN or (current.final and kind is Kind.PARTIAL):
                return pos
            value = proof.nano or 0
            if kind is Kind.INCREMENT:
                value += current.confirmed
            final = kind is not Kind.PARTIAL
            conflict = (
                pos.released
                or (kind is Kind.NOT_SENT and pos.last is not None)
                or current.conflict
                or (
                    not replacement
                    and (
                        (
                            current.final
                            and (
                                value != current.confirmed
                                or kind is Kind.NOT_SENT
                                or (
                                    pos.tokens is not None
                                    and proof.tokens is not None
                                    and proof.tokens != pos.tokens
                                )
                            )
                        )
                        or value < current.confirmed
                    )
                )
            )
            if conflict:
                value = max(current.confirmed, value)
            updated = Exposure(current.maximum, value, final, conflict)
            if conflict or updated.overrun or (proof.tokens or 0) > pos.reservation.cost.tokens:
                self._blocked.add(pos.reservation.route)
            updated_pos = replace(
                pos,
                last=proof,
                amount=updated,
                tokens=(
                    max(pos.tokens or 0, proof.tokens or 0)
                    if conflict
                    else proof.tokens
                    if proof.tokens is not None
                    else pos.tokens
                ),
                released=kind is Kind.NOT_SENT and not conflict,
            )
            if updated_pos.released:
                for limit in pos.limits:
                    bucket = self._buckets.get(limit)
                    if bucket:
                        bucket.cancel(proof.attempt)
            self._proofs[proof.identity] = proof
            return self._store(updated_pos)


class Result(StrEnum):
    DENIED = "denied"
    ERROR = "error"
    CANCELLED = "cancelled"
    REFUSED = "refused"
    QUALIFIED = "qualified"


@dataclass(frozen=True, slots=True)
class Observation:
    """One evaluated request, including every attempt and verification cost."""

    family: str
    configuration: str
    result: Result
    attempts: int
    corrections: int
    provider: Balance
    local_nano: int
    elapsed_ms: int
    on_time: bool
    denial: str | None = None

    def __post_init__(self) -> None:
        count(self.elapsed_ms)
        count(self.local_nano)
        if (
            not self.family
            or not self.configuration
            or type(self.on_time) is not bool
            or not isinstance(self.result, Result)
            or count(self.corrections) > count(self.attempts)
            or (self.result is Result.DENIED) != bool(self.denial)
            or (self.result is Result.DENIED and (self.attempts or self.provider.total))
            or self.provider.opening
        ):
            raise ValueError("invalid_observation")


@dataclass(frozen=True, slots=True)
class Cohort:
    received: int
    admitted: int
    denials: tuple[tuple[str, int], ...]
    errors: int
    cancelled: int
    refusals: int
    attempts: int
    corrections: int
    qualified: int
    timely_qualified: int
    provider: Balance
    local_nano: int
    completion_ms: tuple[int, ...]

    def cost_per_result(self) -> tuple[Fraction, Fraction] | None:
        if not self.qualified:
            return None
        return (
            Fraction(self.local_nano + self.provider.confirmed, self.qualified),
            Fraction(self.local_nano + self.provider.total, self.qualified),
        )

    def percentile_ms(self, percentile: int) -> int | None:
        """Nearest rank on all qualified times within this cohort."""
        if not 1 <= count(percentile) <= 100:
            raise ValueError("invalid_percentile")
        if not self.completion_ms:
            return None
        return self.completion_ms[(percentile * self.qualified - 1) // 100]


def summarize(samples: Iterable[Observation]) -> dict[tuple[str, str], Cohort]:
    """Offline C21/C22 comparison. No promotion or runtime policy decisions."""
    groups: dict[tuple[str, str], list[Observation]] = defaultdict(list)
    for row in samples:
        groups[row.family, row.configuration].append(row)
    report = {}
    for key, group in groups.items():
        results = Counter(row.result for row in group)
        denials = Counter(row.denial for row in group if row.denial)
        useful = [row for row in group if row.result is Result.QUALIFIED]
        report[key] = Cohort(
            len(group),
            len(group) - denials.total(),
            tuple(sorted(denials.items())),
            results[Result.ERROR],
            results[Result.CANCELLED],
            results[Result.REFUSED],
            sum(r.attempts for r in group),
            sum(r.corrections for r in group),
            len(useful),
            sum(r.on_time for r in useful),
            sum((r.provider for r in group), Balance()),
            sum(r.local_nano for r in group),
            tuple(sorted(r.elapsed_ms for r in useful)),
        )
    return report
