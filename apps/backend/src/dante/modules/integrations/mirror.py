"""Private mirror and recovery state shared by synchronization and effect admission."""

from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime

from dante.modules.intelligence.contracts.connector import (
    Change,
    Channel,
    External,
    Record,
    Scope,
    Window,
)
from dante.modules.watches.authority import WorkError

from .journal import Hub, Transaction, decode


class View(Record):
    checkpoint: UUID
    items: tuple[Change, ...]
    invalidated: tuple[Window, ...]
    observed: AwareDatetime
    # Always a bounded observation. No evidence of intermediate transitions.


class Load(Record):
    ref: UUID
    signal: int
    continuation: UUID | None = None
    visited: tuple[UUID, ...] = ()
    staged: tuple[Change, ...] = ()
    claim: UUID | None = None
    until: AwareDatetime | None = None
    attempts: int = 0


class Mirror(Record):
    format: Literal[1] = 1
    scope: Scope
    grant: UUID
    recipient: UUID
    purpose: UUID
    view: View | None = None
    loading: Load | None = None
    channels: tuple[Channel, ...] = ()
    pending: tuple[Channel, ...] = ()
    signals: tuple[UUID, ...] = ()
    signal: int = 0
    covered: int = 0
    refresh: AwareDatetime | None = None
    gap_since: AwareDatetime | None = None
    retired: bool = False
    seen: tuple[tuple[External, UUID], ...] = ()

    def due(self, at: AwareDatetime) -> bool:
        return (
            self.loading is not None
            or self.view is None
            or self.signal != self.covered
            or self.refresh is None
            or at >= self.refresh
            or any(c.expires <= at for c in self.channels)
        )


async def load_mirror(hub: Hub, tx: Transaction) -> Mirror:
    row = await tx.get("MIRROR", tx.connection)
    if row:
        m = decode(row, Mirror)
        if (m.scope, m.grant, m.recipient, m.purpose) == (
            hub.scope,
            hub.grant.ref,
            hub.grant.recipient,
            hub.grant.purpose,
        ):
            if m.retired:
                raise WorkError("retired_connection")
            return m
        if m.scope.link.generation > hub.scope.link.generation or (
            m.scope.link.generation == hub.scope.link.generation
            and (m.retired or m.scope.link != hub.scope.link)
        ):
            raise WorkError("stale_connection")
    return Mirror(
        scope=hub.scope,
        grant=hub.grant.ref,
        recipient=hub.grant.recipient,
        purpose=hub.grant.purpose,
    )


async def save_mirror(tx: Transaction, m: Mirror) -> None:
    tx.save(await tx.get("MIRROR", tx.connection), "MIRROR", tx.connection, m)
