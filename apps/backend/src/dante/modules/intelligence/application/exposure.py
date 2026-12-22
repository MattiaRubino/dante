"""C22 reconciliation model. Exact units, immutable facts and no dispatch authority.

The local book exercises the same movement arithmetic as the Home reader.
It cannot issue a durable claim. Only the PostgreSQL owner can do that.
"""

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
class Limit:
    scope: str
    unit: Unit
    window: Window
    revision: int
    maximum: int
    opening: Balance = Balance()

    def __post_init__(self) -> None:
        if not self.scope.strip() or not isinstance(self.unit, Unit) or not count(self.revision):
            raise ValueError("invalid_limit")
        count(self.maximum)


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
            or not self.scopes
            or not self.route
            or not self.tariff
            or self.deadline.utcoffset() is None
        ):
            raise ValueError("invalid_reservation")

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

    def __init__(self, limits: tuple[Limit, ...]) -> None:
        for i, a in enumerate(limits):
            if any(
                (a.scope, a.unit) == (b.scope, b.unit)
                and max(a.window.start, b.window.start) < min(a.window.end, b.window.end)
                for b in limits[:i]
            ):
                raise ValueError("overlapping_limit")
        self._limits = limits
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

    def _balance(self, limit: Limit, exclude: Reservation | None = None) -> Balance:
        result = limit.opening
        for p in self._positions.values():
            if limit in p.limits and p.reservation != exclude:
                result += p.balance(limit.unit)
        return result

    def balance(self, limit: Limit) -> Balance:
        with self._lock:
            if limit not in self._limits:
                raise ValueError("unknown_limit")
            return self._balance(limit)

    def discrepancy(self, limit: Limit, billed: int) -> int:
        # Project-level evidence cannot settle an individual attempt.
        b = self.balance(limit)
        return count(billed) - b.confirmed - b.opening

    def _check(self, r: Reservation, now: datetime) -> tuple[Limit, ...]:
        if now.utcoffset() is None or now >= r.deadline or r.route in self._blocked:
            raise ValueError("route_closed")
        all_keys = {
            (bucket.scope, bucket.unit) for bucket in self._limits if bucket.scope in r.scopes
        }
        active = tuple(
            bucket
            for bucket in self._limits
            if bucket.scope in r.scopes and bucket.window.start <= now < bucket.window.end
        )
        if (
            {bucket.scope for bucket in active} != r.scopes
            or len(active) != len(all_keys)
            or not any(bucket.unit is Unit.USD_NANO for bucket in active)
        ):
            raise ValueError("missing_limit")
        for limit in active:
            if self._balance(limit, r).total + r.cost.quantity(limit.unit) > limit.maximum:
                raise ValueError("limit_" + limit.unit.value)
        return active

    def require_dimensions(self, scope: str, now: datetime, expected: frozenset[Unit]) -> None:
        granted = {
            limit.unit
            for limit in self._limits
            if limit.scope == scope and limit.window.start <= now < limit.window.end
        }
        if not expected <= granted:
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
                del self._positions[r.key]
                raise

    def reserve(self, r: Reservation, now: datetime) -> Position:
        with self._lock:
            old = self._positions.get(r.key)
            if old:
                if old.reservation != r:
                    raise ValueError("intent_conflict")
                return old
            siblings = [p for p in self._positions.values() if p.reservation.key[:3] == r.key[:3]]
            if r.ordinal != len(siblings) + 1 or any(
                p.reservation.scopes != r.scopes
                or r.deadline > p.reservation.deadline
                or not p.amount
                or not p.amount.final
                or p.amount.conflict
                or p.amount.overrun
                or p.released
                for p in siblings
            ):
                raise ValueError("unresolved_predecessor")
            pos = Position(r, self._check(r, now))
            self._positions[r.key] = pos
            return pos

    def transfer(self, r: Reservation, now: datetime, invocation: UUID, attempt: UUID) -> Position:
        with self._lock:
            old = self._positions.get(r.key)
            if not old or old.reservation != r or old.released:
                raise ValueError("missing_reservation")
            if old.invocation == invocation and old.attempt == attempt:
                return old
            if old.attempt or any(
                p.invocation == invocation or p.attempt == attempt for p in self._positions.values()
            ):
                raise ValueError("duplicate_attempt")
            # Move the parent's reservation only after every new period admits it.
            pos = replace(
                old,
                limits=self._check(r, now),
                invocation=invocation,
                attempt=attempt,
                amount=Exposure(r.cost.nano),
            )
            self._positions[r.key] = pos
            return pos

    def release(self, r: Reservation) -> None:
        with self._lock:
            old = self._positions[r.key]
            if old.attempt or old.reservation != r:
                raise ValueError("proof_required")
            self._positions[r.key] = replace(old, released=True)

    def reconcile(self, proof: Proof) -> Position:
        with self._lock:
            pos = next((p for p in self._positions.values() if p.attempt == proof.attempt), None)
            if not pos or not pos.amount or proof.scope not in pos.reservation.scopes:
                raise ValueError("unmatched_receipt")
            current = pos.amount
            prior = self._proofs.get(proof.identity)
            if prior == proof:
                return pos
            kind = proof.kind
            replacement = kind in {Kind.SUBSTITUTE, Kind.INCREMENT}
            if prior:
                self._blocked.add(pos.reservation.route)
                self._positions[pos.reservation.key] = replace(
                    pos,
                    released=False,
                    tokens=max(pos.tokens or 0, proof.tokens or 0),
                    amount=replace(
                        current, conflict=True, confirmed=max(current.confirmed, proof.nano or 0)
                    ),
                )
                raise ValueError("receipt_conflict")
            if replacement and (
                not pos.last
                or not current.final
                or (proof.source, proof.scope, proof.previous) != pos.last.identity
            ):
                self._blocked.add(pos.reservation.route)
                raise ValueError("receipt_conflict")
            if kind is Kind.UNKNOWN or (current.final and kind is Kind.PARTIAL):
                return pos
            value = proof.nano or 0
            if kind is Kind.INCREMENT:
                value += current.confirmed
            final = kind is not Kind.PARTIAL
            conflict = (
                pos.released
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
                    if kind is Kind.SUBSTITUTE or proof.tokens is not None
                    else pos.tokens
                ),
                released=kind is Kind.NOT_SENT and not conflict,
            )
            self._proofs[proof.identity] = proof
            self._positions[pos.reservation.key] = updated_pos
            return updated_pos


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
