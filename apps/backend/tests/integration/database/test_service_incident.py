"""Production routing semantics on disposable PostgreSQL and an isolated idempotent recipient."""

import asyncio
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from fractions import Fraction
from typing import Any
from uuid import UUID, uuid7

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.exc import DBAPIError

from dante.modules.intelligence.application.service_health import (
    Condition,
    Environment,
    Fault,
    Group,
    Objective,
    Reading,
    Route,
    Timing,
    assess,
)
from dante.modules.intelligence.application.service_report import Finding, Obligation, Stage
from dante.modules.intelligence.service_incident import (
    Binding,
    Delivery,
    Factory,
    Signal,
    acknowledge,
    claim,
    forward,
    record,
)
from dante.platform.database.mappings.service_incident import (
    ServiceAlertRow as Alert,
)
from dante.platform.database.mappings.service_incident import (
    ServiceIncidentRow as State,
)
from dante.platform.database.runtime import create_database_runtime

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]

MIN = timedelta(minutes=1)


@dataclass
class Receiver:
    group: Group
    lost: bool = False
    accepted: dict[UUID, Signal] = field(default_factory=dict)
    calls: list[UUID] = field(default_factory=list)

    async def accept(self, signal: Signal, *, until: datetime) -> UUID:
        assert signal.group == self.group
        assert until > signal.observed
        assert self.accepted.setdefault(signal.delivery, signal) == signal
        self.calls.append(signal.delivery)
        if self.lost:
            raise TimeoutError
        return signal.delivery


async def _start(factory: Factory) -> tuple[Binding, Reading]:
    group = Group(Environment.PROD, uuid7(), uuid7(), Fault.SERVICE, False)
    binding = Binding(group, frozenset({uuid7()}), Timing(10 * MIN, MIN, 60 * MIN), MIN)
    async with factory.begin() as db:
        now: datetime = (await db.execute(select(func.clock_timestamp()))).scalar_one()
    return binding, Reading(group, now - 30 * MIN, Condition.BREACH, 1, frozenset(), False)


async def _record(factory: Factory, binding: Binding, reading: Reading) -> Route:
    async with factory.begin() as db:
        return await record(db, binding, reading)


async def test_concurrent_first_reading_and_recovery_survive_restart_without_bypassing_delivery(
    migrated_database: Any,
) -> None:
    a = create_database_runtime(migrated_database.runtime_settings())
    b = create_database_runtime(migrated_database.runtime_settings())
    try:
        binding, initial = await _start(a.session_factory)
        async with a.session_factory.begin() as db:
            assert await record(db, binding, initial) is Route.OPEN
            await db.rollback()
        assert await claim(b.session_factory, binding) is None
        barrier = asyncio.Barrier(2)

        async def open_once(factory: Factory) -> Route:
            await barrier.wait()
            return await _record(factory, binding, initial)

        decisions = await asyncio.gather(open_once(a.session_factory), open_once(b.session_factory))
        assert set(decisions) == {Route.OPEN, Route.QUIET}
        worse = replace(initial, at=initial.at + MIN, severity=2)
        assert await _record(b.session_factory, binding, worse) is Route.UPDATE
        assert await _record(a.session_factory, binding, initial) is Route.QUIET
        with pytest.raises(ValueError, match="conflicting_reading"):
            await _record(b.session_factory, binding, replace(worse, severity=3))
        clear = replace(worse, at=worse.at + MIN, condition=Condition.CLEAR)
        assert await _record(a.session_factory, binding, clear) is Route.QUIET
        recovering = replace(clear, at=clear.at + MIN, reconciled=True)
        assert await _record(b.session_factory, binding, recovering) is Route.QUIET
    finally:
        await a.dispose()
        await b.dispose()
    runtime = create_database_runtime(migrated_database.runtime_settings())
    try:
        factory = runtime.session_factory
        last = replace(recovering, at=recovering.at + MIN)
        assert await _record(factory, binding, last) is Route.RESOLVED
        target = Receiver(binding.group)
        for expected in (Route.OPEN, Route.UPDATE, Route.RESOLVED):
            assert await forward(factory, binding, target) is Delivery.ACKNOWLEDGED
            assert list(target.accepted.values())[-1].action is expected
        assert await _record(factory, binding, last) is Route.QUIET
        assert await forward(factory, binding, target) is Delivery.IDLE
        assert len(target.accepted) == 3
    finally:
        await runtime.dispose()


async def test_lost_receipt_preserves_order_identity_and_excludes_stale_consumer(
    migrated_database: Any,
) -> None:
    runtime = create_database_runtime(migrated_database.runtime_settings())
    factory = runtime.session_factory
    try:
        binding, initial = await _start(factory)
        target = Receiver(binding.group, lost=True)
        assert await _record(factory, binding, initial) is Route.OPEN
        next_read = replace(initial, at=initial.at + MIN, impact=binding.impacts)
        assert await _record(factory, binding, next_read) is Route.UPDATE
        results = await asyncio.gather(
            forward(factory, binding, target), forward(factory, binding, target)
        )
        assert set(results) == {Delivery.IDLE, Delivery.UNCONFIRMED}
        assert len(target.calls) == 1

        async def expire() -> None:
            async with factory.begin() as db:
                await db.execute(
                    update(Alert)
                    .where(Alert.delivery_ref == target.calls[0])
                    .values(lease_until=func.clock_timestamp() - MIN)
                )

        await expire()
        first = await claim(factory, binding)
        assert first
        assert first.signal.delivery == target.calls[0]
        assert not await acknowledge(factory, binding, first, uuid7())
        await expire()
        second = await claim(factory, binding)
        assert second
        assert second.signal == first.signal
        assert first.generation != second.generation
        assert not await acknowledge(factory, binding, first, first.signal.delivery)
        assert await claim(factory, binding) is None
        await expire()
        target.lost = False
        assert await forward(factory, binding, target) is Delivery.ACKNOWLEDGED
        assert len(target.accepted) == 1
        assert target.calls == [first.signal.delivery] * 2
        assert await forward(factory, binding, target) is Delivery.ACKNOWLEDGED
        assert len(target.accepted) == 2
        assert not await acknowledge(factory, binding, second, second.signal.delivery)
    finally:
        await runtime.dispose()


async def test_binding_fences_false_production_groups_and_rejects_unregistered_impact(
    migrated_database: Any,
) -> None:
    runtime = create_database_runtime(migrated_database.runtime_settings())
    factory = runtime.session_factory
    try:
        binding, initial = await _start(factory)
        for env in Environment:
            if env is not Environment.PROD:
                with pytest.raises(ValueError, match="invalid_operator_binding"):
                    replace(binding, group=replace(binding.group, environment=env))
        with pytest.raises(ValueError, match="invalid_operator_binding"):
            replace(binding, group=replace(binding.group, synthetic=True))
        with pytest.raises(ValueError, match="outside_operator_binding"):
            await _record(factory, binding, replace(initial, impact=frozenset({uuid7()})))
        assert await _record(factory, binding, initial) is Route.OPEN
        for other in (
            replace(binding.group, owner=uuid7()),
            replace(binding.group, service=uuid7()),
            replace(binding.group, fault=Fault.ACCESS),
        ):
            with pytest.raises(ValueError, match="outside_operator_binding"):
                await _record(factory, binding, replace(initial, group=other))
            assert await claim(factory, replace(binding, group=other)) is None
            with pytest.raises(ValueError, match="wrong_operator_channel"):
                await forward(factory, binding, Receiver(other))
        with pytest.raises(DBAPIError) as forbidden:
            async with factory.begin() as db:
                await db.execute(update(State).values(owner_ref=uuid7()))
        assert getattr(forbidden.value.orig, "sqlstate", None) == "42501"
        with pytest.raises(DBAPIError) as forbidden:
            async with factory.begin() as db:
                await db.execute(update(Alert).values(action="resolved"))
        assert getattr(forbidden.value.orig, "sqlstate", None) == "42501"
        assert await forward(factory, binding, Receiver(binding.group)) is Delivery.ACKNOWLEDGED
    finally:
        await runtime.dispose()


async def test_service_breach_and_failed_channel_probe_reach_only_their_own_bound_group(
    migrated_database: Any,
) -> None:
    runtime = create_database_runtime(migrated_database.runtime_settings())
    factory = runtime.session_factory
    try:
        binding, initial = await _start(factory)
        deadline = initial.at - MIN
        due = Obligation(uuid7(), uuid7(), Stage.CHECK, deadline)
        policy = Objective(
            Stage.CHECK, Fraction(99, 100), Fraction(3), 10 * MIN, 2 * MIN, 2, 1, MIN
        )
        health = assess(
            [due, due],
            [Finding(due, 1, deadline, None, missed=True)],
            policy=policy,
            end=initial.at,
            as_of=initial.at,
            complete=True,
            heartbeat=True,
            notification_probe=False,
        )
        for fault in (Fault.SERVICE, Fault.SOURCE, Fault.NOTIFICATION):
            group = replace(binding.group, fault=fault)
            port = replace(binding, group=group)
            observation = Reading.from_health(
                group, health, severity=1, impact=binding.impacts, reconciled=False
            )
            action = await _record(factory, port, observation)
            assert action is (Route.QUIET if fault is Fault.SOURCE else Route.OPEN)
            target = Receiver(group)
            status = await forward(factory, port, target)
            assert status is (Delivery.IDLE if fault is Fault.SOURCE else Delivery.ACKNOWLEDGED)
            assert all(item.group == group for item in target.accepted.values())
    finally:
        await runtime.dispose()
