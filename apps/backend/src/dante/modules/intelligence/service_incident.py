"""Production-only incident journal. No public API or implicit contact destination."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Protocol
from uuid import UUID, uuid7

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.intelligence.application.service_health import (
    Condition,
    Environment,
    Group,
    Incident,
    Reading,
    Route,
    Timing,
    route,
)
from dante.platform.database.mappings.service_incident import (
    ServiceAlertRow as Alert,
)
from dante.platform.database.mappings.service_incident import (
    ServiceIncidentRow as State,
)

type Factory = async_sessionmaker[AsyncSession]


@dataclass(frozen=True, slots=True, repr=False)
class Binding:
    """Trusted service configuration. Impact codes are catalog items, never person IDs."""

    group: Group
    impacts: frozenset[UUID]
    timing: Timing
    lease: timedelta

    def __post_init__(self) -> None:
        if (
            not isinstance(self.group, Group)
            or self.group.environment is not Environment.PROD
            or self.group.synthetic
            or not isinstance(self.timing, Timing)
            or not isinstance(self.impacts, frozenset)
            or not all(isinstance(code, UUID) for code in self.impacts)
            or self.lease <= timedelta()
        ):
            raise ValueError("invalid_operator_binding")


@dataclass(frozen=True, slots=True, repr=False)
class Signal:
    group: Group
    delivery: UUID
    observed: datetime
    action: Route
    severity: int


@dataclass(frozen=True, slots=True, repr=False)
class Claim:
    signal: Signal
    generation: UUID
    until: datetime


class Channel(Protocol):
    """The recipient must deduplicate by delivery, even after an uncertain response."""

    @property
    def group(self) -> Group: ...
    async def accept(self, signal: Signal, *, until: datetime) -> UUID | None: ...


class Delivery(StrEnum):
    IDLE = "idle"
    ACKNOWLEDGED = "acknowledged"
    UNCONFIRMED = "unconfirmed"


def _key(group: Group) -> tuple[str, UUID, UUID, str]:
    return group.environment.value, group.service, group.owner, group.fault.value


def _restore(row: State, group: Group) -> Incident:
    latest = Reading(
        group,
        row.observed_at,
        Condition(row.condition),
        row.severity,
        frozenset(row.impact),
        row.reconciled,
        row.inhibited,
    )
    sent = None
    if row.announced_at is not None:
        if row.announced_impact is None or row.announced_severity is None:
            raise ValueError("missing_announcement")
        # Only the previous impact, severity and timestamp affect escalation.
        sent = Reading(
            group,
            row.announced_at,
            Condition.BREACH,
            row.announced_severity,
            frozenset(row.announced_impact),
            False,
        )
    return Incident(latest, sent, row.stable_since)


async def _now(db: AsyncSession) -> datetime:
    now: datetime = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    return now


async def record(db: AsyncSession, binding: Binding, reading: Reading) -> Route:
    """Caller owns the transaction. Only the durable outbox authorizes a send."""
    group = binding.group
    if reading.group != group or not reading.impact <= binding.impacts:
        raise ValueError("outside_operator_binding")
    # Serialize the first observation too. Hash collisions only serialize distinct groups.
    lock = "dante.service_incident:" + ":".join(map(str, _key(group)))
    await db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(lock, 0))))
    row = await db.get(State, _key(group), populate_existing=True, with_for_update=True)
    prior = _restore(row, group) if row else None
    current, action = route(prior, reading, now=await _now(db), timing=binding.timing)
    if current is None or current is prior:
        return Route.QUIET
    if row is None:
        row = State(
            environment=group.environment.value,
            service_ref=group.service,
            owner_ref=group.owner,
            fault=group.fault.value,
        )
        db.add(row)
    sent = current.announced
    row.observed_at = reading.at
    row.condition = reading.condition.value
    row.severity = reading.severity
    row.impact = sorted(reading.impact)
    row.inhibited = reading.inhibited
    row.reconciled = reading.reconciled
    row.stable_since = current.stable_since
    row.announced_at = sent.at if sent else None
    row.announced_severity = sent.severity if sent else None
    row.announced_impact = sorted(sent.impact) if sent else None
    await db.flush()
    if action is not Route.QUIET:
        db.add(
            Alert(
                environment=row.environment,
                service_ref=row.service_ref,
                owner_ref=row.owner_ref,
                fault=row.fault,
                observed_at=row.observed_at,
                delivery_ref=uuid7(),
                action=action.value,
                severity=row.severity,
            )
        )
        await db.flush()
    return action


async def claim(factory: Factory, binding: Binding) -> Claim | None:
    """Never skip an older pending delivery. Release the database before network I/O."""
    group = binding.group
    async with factory.begin() as db:
        head = await db.scalar(
            select(Alert)
            .where(
                Alert.environment == group.environment.value,
                Alert.service_ref == group.service,
                Alert.owner_ref == group.owner,
                Alert.fault == group.fault.value,
            )
            .order_by(Alert.observed_at)
            .limit(1)
            .with_for_update()
        )
        if head is None:
            return None
        now = await _now(db)
        if head.lease_until is not None and head.lease_until > now:
            return None
        signal = Signal(
            group, head.delivery_ref, head.observed_at, Route(head.action), head.severity
        )
        head.lease_ref = uuid7()
        head.lease_until = now + binding.lease
        return Claim(signal, head.lease_ref, head.lease_until)


async def acknowledge(factory: Factory, binding: Binding, held: Claim, receipt: UUID) -> bool:
    group = binding.group
    signal = held.signal
    if signal.group != group or receipt != signal.delivery:
        return False
    async with factory.begin() as db:
        deleted = await db.scalar(
            delete(Alert)
            .where(
                Alert.environment == group.environment.value,
                Alert.service_ref == group.service,
                Alert.owner_ref == group.owner,
                Alert.fault == group.fault.value,
                Alert.observed_at == signal.observed,
                Alert.delivery_ref == receipt,
                Alert.action == signal.action.value,
                Alert.severity == signal.severity,
                Alert.lease_ref == held.generation,
                Alert.lease_until == held.until,
                Alert.lease_until > func.clock_timestamp(),
            )
            .returning(Alert.delivery_ref)
            .execution_options(synchronize_session=False)
        )
        return deleted == receipt


async def forward(factory: Factory, binding: Binding, channel: Channel) -> Delivery:
    """Single bounded handoff. Lost acknowledgments keep the same identity pending."""
    if channel.group != binding.group:
        raise ValueError("wrong_operator_channel")
    timeout = asyncio.get_running_loop().time() + binding.lease.total_seconds()
    held = await claim(factory, binding)
    if held is None:
        return Delivery.IDLE
    try:
        if channel.group != binding.group or asyncio.get_running_loop().time() >= timeout:
            return Delivery.UNCONFIRMED
        async with asyncio.timeout_at(timeout):
            receipt = await channel.accept(held.signal, until=held.until)
    except TimeoutError, ConnectionError:
        return Delivery.UNCONFIRMED
    if receipt is None or not await acknowledge(factory, binding, held, receipt):
        return Delivery.UNCONFIRMED
    return Delivery.ACKNOWLEDGED
