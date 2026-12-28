"""Short owner-serialized transactions. No adapter I/O while holding PostgreSQL locks."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID, uuid7

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.intelligence.application.connector_boundary import Inventory, NotPermittedError
from dante.modules.intelligence.contracts.connector import (
    Command,
    Grant,
    Profile,
    Record,
    Scope,
    Verb,
)
from dante.modules.intelligence.ports.connector import CalendarAdapter
from dante.modules.watches import authority
from dante.modules.watches.authority import Authority, Fence, WorkError
from dante.platform.database.mappings.connector import ConnectorRecordRow as Row

Kind = Literal["MIRROR", "EFFECT"]


class Policy(Authority, Protocol):
    def current_grant(self, fence: Fence, connection: UUID) -> Grant | None: ...
    def approved(self, fence: Fence, grant: Grant, command: Command) -> UUID | None:
        """Live exact command decision, including resource reservation and stop."""
        ...


@dataclass(frozen=True)
class Transaction:
    db: AsyncSession
    fence: Fence
    at: datetime
    connection: UUID

    async def get(self, kind: Kind, key: UUID) -> Row | None:
        row = await self.db.get(Row, (*self.fence.owner.key, kind, key), with_for_update=True)
        if row and (row.connection_ref != self.connection or row.history_ref != self.fence.history):
            raise WorkError("foreign_record")
        return row

    def save(self, row: Row | None, kind: Kind, key: UUID, data: Record) -> None:
        if row is None:
            row = Row(
                account_ref=self.fence.owner.account,
                self_person_ref=self.fence.owner.person,
                history_ref=self.fence.history,
                connection_ref=self.connection,
                kind=kind,
                entry_ref=key,
                recorded_at=self.at,
            )
            self.db.add(row)
        row.payload = data.model_dump(mode="json")
        row.changed_at = self.at
        row.version_ref = uuid7()


def decode[T: Record](row: Row, schema: type[T]) -> T:
    return schema.model_validate_json(json.dumps(row.payload))


@dataclass(frozen=True)
class Hub:
    factory: async_sessionmaker[AsyncSession]
    policy: Policy
    fence: Fence
    grant: Grant
    adapter: CalendarAdapter
    inventory: Inventory = field(default_factory=Inventory)

    @property
    def scope(self) -> Scope:
        return self.grant.scope

    def resolve(self, verb: Verb, at: datetime, *claims: str) -> Profile:
        g = self.grant
        if (
            self.adapter.binding != (self.scope.link, g.recipient)
            or self.fence.owner.key != g.owner
            or self.policy.current_grant(self.fence, self.scope.link.connection) != g
        ):
            raise NotPermittedError("withdrawn")
        return self.inventory.resolve(
            g, self.scope, verb, g.recipient, g.purpose, at, frozenset(claims)
        )

    async def ensure_open(self, tx: Transaction) -> None:
        """Check the persisted retirement barrier while holding the owner lock."""
        if tx.fence != self.fence or tx.connection != self.scope.link.connection:
            raise WorkError("foreign_record")
        row = await tx.get("MIRROR", tx.connection)
        if row:
            previous = Scope.model_validate_json(json.dumps(row.payload["scope"]))
            if previous.link.generation > self.scope.link.generation or (
                previous.link.generation == self.scope.link.generation
                and (previous.link != self.scope.link or row.payload["retired"])
            ):
                raise WorkError("retired_connection")

    @asynccontextmanager
    async def transaction(self, verb: Verb | None) -> AsyncIterator[Transaction]:
        """None only allows local retirement. It never allows an adapter call."""
        async with self.factory.begin() as db:
            root = await authority.guard(db, self.fence)
            await authority.lock_owner(db, self.fence.owner)
            at = await authority.authorized(db, self.policy, self.fence, root)
            if verb:
                self.resolve(verb, at)
            tx = Transaction(db, self.fence, at, self.scope.link.connection)
            if verb:
                await self.ensure_open(tx)
            yield tx
            await db.flush()
            end = await authority.authorized(db, self.policy, self.fence, root)
            if verb:
                self.resolve(verb, end)
