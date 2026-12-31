"""Private mirror and recovery state shared by synchronization and effect admission."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field

from dante.modules.intelligence.contracts.connector import (
    Change,
    Channel,
    External,
    Profile,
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


class MirrorIdentity(Record):
    format: Literal[1] = 1
    scope: Scope
    grant: UUID
    recipient: UUID
    purpose: UUID
    retired: bool = False


class Mirror(MirrorIdentity):
    source_profile: Profile | None = Field(default=None, exclude_if=lambda value: value is None)
    view: View | None = None
    loading: Load | None = None
    channels: tuple[Channel, ...] = ()
    pending: tuple[Channel, ...] = ()
    signals: tuple[UUID, ...] = ()
    signal: int = 0
    covered: int = 0
    refresh: AwareDatetime | None = None
    gap_since: AwareDatetime | None = None
    seen: tuple[tuple[External, UUID], ...] = ()
    stamp: str | None = Field(default=None, exclude_if=lambda value: value is None)

    def require_fresh(self, at: datetime) -> None:
        if self.due(at):
            raise WorkError("reread_required")

    def due(self, at: AwareDatetime) -> bool:
        return (
            self.loading is not None
            or self.view is None
            or at < self.view.observed
            or self.signal != self.covered
            or self.refresh is None
            or at >= self.refresh
            or any(c.expires <= at for c in self.channels)
        )


async def load_mirror(hub: Hub, tx: Transaction) -> Mirror:
    row = await tx.get("MIRROR", tx.connection)
    if row:
        # Keep the retirement barrier independent of the rebuildable body.
        # Never try to repair an unknown envelope by interpreting it as an empty view.
        hub.check_generation(row.payload)
        if row.payload.get("format") != 1 or row.recorded_at > tx.at:
            raise WorkError("stale_generation")
        stamp = row.payload.get("stamp")
        if (
            row.changed_at <= tx.at
            and isinstance(stamp, str)
            and stamp == tx.mirror_stamp(row.version_ref, row.payload)
        ):
            m = decode(row, Mirror)
            if (m.scope, m.grant, m.recipient, m.purpose) == (
                hub.scope,
                hub.grant.ref,
                hub.grant.recipient,
                hub.grant.purpose,
            ) and (m.view is None or m.view.observed <= tx.at):
                return m
    return Mirror(
        scope=hub.scope,
        grant=hub.grant.ref,
        recipient=hub.grant.recipient,
        purpose=hub.grant.purpose,
        gap_since=tx.at if row else None,
    )


async def source_mirror(hub: Hub, tx: Transaction) -> Mirror:
    """Bind all readers, including patch review, to the exact sync contract."""
    profile = hub.resolve("sync", tx.at, "checkpoint", "predecessor")
    m = await load_mirror(hub, tx)

    def verify(at: datetime) -> None:
        if hub.resolve("sync", at, "checkpoint", "predecessor") != profile:
            raise WorkError("stale_source_profile")

    tx.protect(verify)
    if m.source_profile == profile:
        return m
    # A previous reader did not attest these rules. Do not retain its
    # continuation, published base, subscription or attribution evidence.
    fresh = Mirror(
        scope=m.scope,
        grant=m.grant,
        recipient=m.recipient,
        purpose=m.purpose,
        source_profile=profile,
        gap_since=m.gap_since
        or (tx.at if m.source_profile or m.view or m.loading or m.channels else None),
    )
    if fresh.gap_since is not None:
        # Persist an observed invalidation even on a read, so restoring the
        # former policy cannot bring the discarded checkpoint back to life.
        await save_mirror(tx, fresh)
    return fresh


async def save_mirror(tx: Transaction, m: Mirror) -> None:
    tx.save(await tx.get("MIRROR", tx.connection), "MIRROR", tx.connection, m)


async def clear_connection(hub: Hub, tx: Transaction) -> None:
    """Replace all derivative state by a barrier, preserving independent effects."""
    await save_mirror(
        tx,
        Mirror(
            scope=hub.scope,
            grant=hub.grant.ref,
            recipient=hub.grant.recipient,
            purpose=hub.grant.purpose,
            retired=True,
        ),
    )
