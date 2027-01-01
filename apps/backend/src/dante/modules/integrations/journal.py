"""Short owner-serialized transactions. No adapter I/O while holding PostgreSQL locks."""

import json
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from hashlib import sha256
from time import monotonic
from typing import Literal, Protocol
from uuid import UUID, uuid7

from sqlalchemy import Uuid, any_, bindparam, case, func, select
from sqlalchemy.dialects.postgresql import ARRAY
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

from .credentials import ManagedAdapter, Rotation, binding, check_live, manager

Kind = Literal["MIRROR", "EFFECT", "ACCESS"]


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
    sampled: float
    epoch_end: datetime
    grant: Grant = field(repr=False)
    _checks: list[Callable[[datetime], None]] = field(
        default_factory=list, repr=False, compare=False
    )

    # Owner serialization protects negative connection lookups as well as row locks.
    _loaded: set[UUID] = field(default_factory=set, repr=False, compare=False)
    _locked: dict[tuple[Kind, UUID], Row] = field(default_factory=dict, repr=False, compare=False)

    def protect(self, check: Callable[[datetime], None]) -> None:
        """Local policy only. Re-evaluate after SQL waits, before releasing the owner."""
        self._checks.append(check)

    def check(self, at: datetime) -> None:
        for guard in self._checks:
            guard(at)

    async def get(self, kind: Kind, key: UUID) -> Row | None:
        if kind != "EFFECT":
            if key != self.connection:
                raise WorkError("foreign_record")
            if key not in self._loaded:
                rows = await self.db.scalars(
                    select(Row)
                    .where(
                        Row.account_ref == self.fence.owner.account,
                        Row.self_person_ref == self.fence.owner.person,
                        Row.kind.in_(("MIRROR", "ACCESS")),
                        Row.entry_ref == key,
                    )
                    .with_for_update()
                )
                for item in rows:
                    if item.connection_ref != key or item.history_ref != self.fence.history:
                        raise WorkError("foreign_record")
                    self._locked["ACCESS" if item.kind == "ACCESS" else "MIRROR", key] = item
                self._loaded.add(key)
            return self._locked.get((kind, key))
        if (kind, key) in self._locked:
            cached = self._locked[kind, key]
            if cached.connection_ref != self.connection:
                raise WorkError("foreign_record")
            return cached
        row = await self.db.get(Row, (*self.fence.owner.key, kind, key), with_for_update=True)
        if row and (row.connection_ref != self.connection or row.history_ref != self.fence.history):
            raise WorkError("foreign_record")
        if row is not None:
            self._locked[kind, key] = row
        return row

    def mirror_stamp(self, version: UUID, payload: dict[str, object]) -> str:
        """Local consistency check only. Authority still comes from the live policy."""
        fence = self.fence
        # Use the actual JSON values, before decoding sets into unordered collections.
        state = {k: v for k, v in payload.items() if k != "stamp"}
        material = (
            "mirror-v1",
            str(fence.history),
            fence.epoch,
            fence.generation,
            fence.version,
            binding(self.grant),
            str(version),
            state,
        )
        return sha256(
            json.dumps(material, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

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
        payload = data.model_dump(mode="json")
        row.changed_at = self.at
        row.version_ref = uuid7()
        if kind == "MIRROR" and not payload["retired"]:
            payload["stamp"] = self.mirror_stamp(row.version_ref, payload)
        row.payload = payload
        self._locked[kind, key] = row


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
        profile = self.inventory.resolve(
            g, self.scope, verb, g.recipient, g.purpose, at, frozenset(claims)
        )
        # Status/cancellation reconcile an existing operation, not a new source.
        if verb in {"sync", "busy", "patch", "create"}:
            sources = self.adapter.sources(self.scope)
            if type(sources) is not frozenset or sources != {self.scope.collection}:
                raise NotPermittedError("unresolved_collection")
        return profile

    def outbound(self, verb: Verb, at: datetime, *claims: str) -> Profile:
        profile = self.resolve(verb, at, *claims)
        if self.inventory.retirements:
            self.inventory.check_send(profile, at)
        return profile

    def protect_callback(self, tx: Transaction, verb: Literal["sync", "status"]) -> None:
        if not self.inventory.retirements:
            return
        profile = self.resolve(verb, tx.at)

        def allowed(at: datetime) -> None:
            self.inventory.check_callback(profile, at)

        allowed(tx.at)
        tx.protect(allowed)

    def dispatch_guard(self, tx: Transaction, profile: Profile) -> Callable[[], None]:
        """Capture the local checks before the transaction releases its locks.

        Invoke synchronously after a successful commit, immediately before adapter I/O.
        The monotonic interval starts before the database clock sample. It can only
        shorten the grant. No SQL, lease renewal or authority from the saved attempt.
        """
        if tx.fence != self.fence or tx.connection != self.scope.link.connection:
            raise WorkError("foreign_record")

        # Covers status polls, page fetches and credential renewal at commit
        # and once more immediately before adapter contact.
        if self.inventory.retirements:

            def allowed(at: datetime) -> None:
                self.inventory.check_send(profile, at)

            allowed(tx.at)
            tx.protect(allowed)
        checks = tuple(tx._checks)

        def verify() -> None:
            at = tx.at + timedelta(seconds=monotonic() - tx.sampled)
            if (
                not tx.at <= at < min(tx.epoch_end, self.fence.valid_until)
                or authority.current_at(self.policy, self.fence.owner, self.fence.epoch, at)
                != self.fence
            ):
                raise WorkError("unproven_history")
            for check in checks:
                check(at)
            if self.resolve(profile.verb, at) != profile:
                raise NotPermittedError("withdrawn")

        return verify

    async def ensure_generation(self, tx: Transaction) -> None:
        """Check the persisted retirement barrier while holding the owner lock."""
        if tx.fence != self.fence or tx.connection != self.scope.link.connection:
            raise WorkError("foreign_record")
        row = await tx.get("MIRROR", tx.connection)
        if row:
            self.check_generation(row.payload)

    def check_generation(self, payload: dict[str, object]) -> None:
        previous = Scope.model_validate_json(json.dumps(payload.get("scope")))
        if previous.link.generation > self.scope.link.generation or (
            previous.link.generation == self.scope.link.generation
            and (previous.link != self.scope.link or payload.get("retired") is not False)
        ):
            raise WorkError("retired_connection")

    async def rotation(self, tx: Transaction) -> Rotation | None:
        row = await tx.get("ACCESS", tx.connection)
        if row is None:
            return None
        return self.match_rotation(decode(row, Rotation))

    def match_rotation(self, rotation: Rotation) -> Rotation | None:
        claim = rotation.access.claim
        if claim.generation < self.scope.link.generation:
            return None
        if (claim.history, claim.epoch, claim.execution_generation) != (
            self.fence.history,
            self.fence.epoch,
            self.fence.generation,
        ):
            raise WorkError("stale_generation")
        if not claim.matches(self.grant):
            raise WorkError("stale_connection")
        return rotation

    async def ensure_open(self, tx: Transaction, verb: Verb) -> None:
        await self.ensure_generation(tx)
        self.guard_access(tx, verb, await self.rotation(tx))

    def guard_access(self, tx: Transaction, verb: Verb, rotation: Rotation | None) -> None:
        if rotation is None:
            if self.grant.credential_ref is not None or isinstance(self.adapter, ManagedAdapter):
                raise WorkError("access_required")
            return
        adapter = manager(self.adapter)

        def live(at: datetime) -> None:
            check_live(adapter, rotation.access, verb, at)

        live(tx.at)
        tx.protect(live)

    @asynccontextmanager
    async def transaction(self, verb: Verb | None) -> AsyncIterator[Transaction]:
        """None allows local control only. It never allows an adapter call."""
        async with self.factory.begin() as db:
            root = await authority.guard(db, self.fence)
            await authority.lock_owner(db, self.fence.owner)
            sampled = monotonic()
            at = await authority.authorized(db, self.policy, self.fence, root)
            if verb and verb != "busy":
                self.resolve(verb, at)
            tx = Transaction(
                db, self.fence, at, self.scope.link.connection, sampled, root.ends_at, self.grant
            )
            if verb == "busy":
                await guard_busy_sources(tx, (self,))
            elif verb:
                await self.ensure_open(tx, verb)
            try:
                yield tx
                await db.flush()
                end = await authority.authorized(db, self.policy, self.fence, root)
                if verb:
                    # Two independently valid samples cannot authorize a
                    # negative transaction interval. Roll back before egress.
                    if end < at:
                        raise WorkError("unproven_history")
                    self.resolve(verb, end)
                tx.check(end)
            finally:
                tx._checks.clear()
                tx._locked.clear()
                tx._loaded.clear()


async def guard_busy_sources(tx: Transaction, hubs: tuple[Hub, ...]) -> None:
    """One bounded projection for the cut. Never hydrate events or cursors here."""
    if not hubs:
        return
    for hub in hubs:
        if hub.fence != tx.fence or hub.factory is not hubs[0].factory:
            raise WorkError("foreign_record")
        if authority.current_at(hub.policy, hub.fence.owner, hub.fence.epoch, tx.at) != hub.fence:
            raise WorkError("unproven_history")
        hub.resolve("busy", tx.at, "observed_busy", "bounded_free_if_complete")
    keys = {hub.scope.link.connection for hub in hubs}
    projection = case(
        (Row.kind == "ACCESS", Row.payload),
        else_=func.jsonb_build_object(
            "scope", Row.payload["scope"], "retired", Row.payload["retired"]
        ),
    )
    rows = await tx.db.execute(
        select(Row.entry_ref, Row.connection_ref, Row.history_ref, Row.kind, projection)
        .where(
            Row.account_ref == tx.fence.owner.account,
            Row.self_person_ref == tx.fence.owner.person,
            Row.kind.in_(("MIRROR", "ACCESS")),
            Row.entry_ref == any_(bindparam("connections", value=list(keys), type_=ARRAY(Uuid()))),
        )
        .with_for_update()
    )
    barriers: dict[UUID, dict[str, object]] = {}
    rotations: dict[UUID, Rotation] = {}
    for key, connection, history, kind, data in rows:
        if key != connection or history != tx.fence.history:
            raise WorkError("foreign_record")
        if kind == "MIRROR":
            barriers[key] = data
        else:
            rotations[key] = Rotation.model_validate_json(json.dumps(data))
    for hub in hubs:
        key = hub.scope.link.connection
        if key in barriers:
            hub.check_generation(barriers[key])
        rotation = hub.match_rotation(rotations[key]) if key in rotations else None
        hub.guard_access(tx, "busy", rotation)
