"""Private delegated work under the same owner fence as connector admission.

An issuer is a trusted host port, never the chat, the model or the database.
Only a protected owner transaction can consume a local action. A connector
reservation is settled by its authenticated effect journal, not by elapsed time.
"""

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Literal, Protocol, runtime_checkable
from uuid import UUID, uuid7

from pydantic import NonNegativeInt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.intelligence.application.delegation import (
    Charge,
    DelegationDeniedError,
    Instruction,
    Leaf,
    Target,
    Terms,
    allocate,
)
from dante.modules.intelligence.contracts.connector import Command, Creation, Record
from dante.modules.watches import authority, recovery
from dante.modules.watches.authority import Authority, Fence, Owner, WorkError
from dante.platform.database.mappings.delegation import DelegationRecordRow as Row

from .journal import Hub, Transaction

type Kind = Literal["GRANT", "USE", "MEMBER", "BALANCE"]


@runtime_checkable
class Issuer(Authority, Protocol):
    def terms(self, fence: Fence, mandate: UUID) -> Terms | None: ...
    def permits(self, fence: Fence, action: Instruction) -> bool:
        """Live protected basis, authenticated service, signal and activation predicate."""
        ...

    def visible(self, fence: Fence, mandate: UUID) -> bool: ...


class LocalOwner(Protocol):
    async def apply(self, db: AsyncSession, fence: Fence, action: Instruction) -> tuple[Leaf, ...]:
        """Recheck domain guards and apply all leaves using this transaction only."""
        ...


class Balance(Record):
    format: Literal[1] = 1
    limit: str
    period: str
    pending: NonNegativeInt
    spent: NonNegativeInt


class Member(Record):
    format: Literal[1] = 1
    command: UUID


class Receipt(Record):
    format: Literal[1] = 1
    action: Instruction
    charges: tuple[Charge, ...]
    state: Literal["pending", "spent", "released"]
    correlation: UUID | None


@dataclass(frozen=True, slots=True)
class _Ledger:
    db: AsyncSession
    fence: Fence
    at: datetime
    mandate: UUID

    async def read(self, kind: Kind, keys: tuple[UUID, ...]) -> dict[UUID, Row]:
        if not keys:
            return {}
        rows = (
            await self.db.scalars(
                select(Row)
                .where(
                    Row.account_ref == self.fence.owner.account,
                    Row.self_person_ref == self.fence.owner.person,
                    Row.kind == kind,
                    Row.entry_ref.in_(keys),
                )
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        ).all()
        if any(
            row.mandate_ref != self.mandate
            or row.history_ref != self.fence.history
            or row.changed_at > self.at
            for row in rows
        ):
            raise DelegationDeniedError("incompatible_history")
        return {r.entry_ref: r for r in rows}

    async def one(self, kind: Kind, key: UUID) -> Row | None:
        return (await self.read(kind, (key,))).get(key)

    def write(self, kind: Kind, key: UUID, value: Record, row: Row | None = None) -> None:
        if row is None:
            row = Row(
                account_ref=self.fence.owner.account,
                self_person_ref=self.fence.owner.person,
                history_ref=self.fence.history,
                kind=kind,
                entry_ref=key,
                mandate_ref=self.mandate,
                recorded_at=self.at,
            )
            self.db.add(row)
        row.payload = value.model_dump(mode="json")
        row.changed_at = self.at
        row.version_ref = uuid7()

    async def grant(self) -> Terms:
        row = await self.one("GRANT", self.mandate)
        if not row:
            raise DelegationDeniedError("unknown_grant")
        grant = Terms.model_validate_json(json.dumps(row.payload))
        if grant.ref != self.mandate or grant.owner != self.fence.owner.key:
            raise DelegationDeniedError("wrong_owner")
        return grant

    async def balances(
        self,
        charges: tuple[Charge, ...],
        *,
        limits: dict[str, int] | None = None,
        outcome: Literal["pending", "spent", "released"],
    ) -> None:
        keys = tuple(c.key(self.mandate) for c in charges)
        if not keys or len(set(keys)) != len(keys):
            raise DelegationDeniedError("invalid_budget")
        rows = await self.read("BALANCE", keys)
        for key, c in zip(keys, charges, strict=True):
            row = rows.get(key)
            b = (
                Balance.model_validate_json(json.dumps(row.payload))
                if row
                else Balance(limit=c.limit, period=c.period, spent=0, pending=0)
            )
            if (b.limit, b.period) != (c.limit, c.period):
                raise DelegationDeniedError("wrong_period")
            pending, spent = b.pending, b.spent
            if limits is not None:
                if spent + pending + c.amount > limits[c.limit]:
                    raise DelegationDeniedError("quota_exhausted")
                if outcome == "pending":
                    pending += c.amount
            else:
                if pending < c.amount or outcome == "pending":
                    raise DelegationDeniedError("missing_reservation")
                pending -= c.amount
            if outcome == "spent":
                spent += c.amount
            self.write(
                "BALANCE",
                key,
                Balance(limit=c.limit, period=c.period, spent=spent, pending=pending),
                row,
            )

    async def admit(
        self, issuer: Issuer, action: Instruction, correlation: UUID | None
    ) -> tuple[Receipt, Terms]:
        terms = await self.grant()
        charges = allocate(terms, action, self.at)
        receipt = Receipt(
            action=action,
            charges=charges,
            correlation=correlation,
            state="pending" if correlation else "spent",
        )
        _check(issuer, self.fence, terms, receipt, self.at)
        if await self.read("MEMBER", tuple(leaf.ref for leaf in action.leaves)):
            raise DelegationDeniedError("member_reuse")
        await self.balances(
            charges, limits={item.key: item.maximum for item in terms.limits}, outcome=receipt.state
        )
        for leaf in action.leaves:
            self.write("MEMBER", leaf.ref, Member(command=action.command))
        self.write("USE", action.command, receipt)
        await self.db.flush()
        return receipt, terms


def _check(issuer: Issuer, f: Fence, terms: Terms, receipt: Receipt, at: datetime) -> None:
    if (
        issuer.terms(f, terms.ref) != terms
        or issuer.permits(f, receipt.action) is not True
        or allocate(terms, receipt.action, at) != receipt.charges
    ):
        raise DelegationDeniedError("stale_authority")


async def _enter(db: AsyncSession, issuer: Issuer, f: Fence, ref: UUID) -> _Ledger:
    epoch = await authority.guard(db, f)
    await authority.lock_owner(db, f.owner)
    return _Ledger(db, f, await authority.authorized(db, issuer, f, epoch), ref)


async def _end(db: AsyncSession, issuer: Issuer, f: Fence) -> datetime:
    await db.flush()
    return await authority.authorized(db, issuer, f, await authority.guard(db, f))


async def install(
    factory: async_sessionmaker[AsyncSession], issuer: Issuer, f: Fence, terms: Terms
) -> None:
    """Apply one independently issued revision, including suspension or permanent revocation."""
    terms = Terms.model_validate(terms)
    async with factory.begin() as db:
        ledger = await _enter(db, issuer, f, terms.ref)
        if terms.owner != f.owner.key or issuer.terms(f, terms.ref) != terms:
            raise DelegationDeniedError("not_issued")
        row = await ledger.one("GRANT", terms.ref)
        if row:
            previous = Terms.model_validate_json(json.dumps(row.payload))
            if previous != terms and not previous.successor(terms):
                raise DelegationDeniedError("revision_conflict")
            if previous != terms:
                ledger.write("GRANT", terms.ref, terms, row)
        elif terms.revision != 1:
            raise DelegationDeniedError("missing_previous")
        else:
            ledger.write("GRANT", terms.ref, terms)
        await _end(db, issuer, f)
        if issuer.terms(f, terms.ref) != terms:
            raise DelegationDeniedError("not_issued")


async def execute_local(
    factory: async_sessionmaker[AsyncSession],
    issuer: Issuer,
    f: Fence,
    action: Instruction,
    owner: LocalOwner,
) -> Receipt:
    action = Instruction.model_validate(action)
    async with factory.begin() as db:
        ledger = await _enter(db, issuer, f, action.mandate)
        if issuer.visible(f, action.mandate) is not True:
            raise DelegationDeniedError("not_visible")
        row = await ledger.one("USE", action.command)
        if row:
            receipt = Receipt.model_validate_json(json.dumps(row.payload))
            if (
                receipt.action != action
                or receipt.correlation is not None
                or receipt.state != "spent"
            ):
                raise DelegationDeniedError("intent_conflict")
            await _end(db, issuer, f)
        else:
            receipt, terms = await ledger.admit(issuer, action, None)
            _check(issuer, f, terms, receipt, await authority.now(db))
            if await owner.apply(db, f, action) != action.leaves:
                raise DelegationDeniedError("partial_result")
            _check(issuer, f, terms, receipt, await _end(db, issuer, f))
        if issuer.visible(f, action.mandate) is not True:
            raise DelegationDeniedError("not_visible")
        return receipt


@runtime_checkable
class CalendarIssuer(Issuer, Protocol):
    def instruction(self, fence: Fence, command: Command | Creation) -> Instruction | None: ...


def _instruction(
    hub: Hub, command: Command | Creation, ref: UUID
) -> tuple[CalendarIssuer, Instruction]:
    policy = hub.policy
    if not isinstance(policy, CalendarIssuer):
        raise DelegationDeniedError("missing_issuer")
    issued = policy.instruction(hub.fence, command)
    if issued is None:
        raise DelegationDeniedError("not_issued")
    action = Instruction.model_validate(issued)
    family = "calendar.patch" if isinstance(command, Command) else "calendar.create"
    target = Target(
        family=family,
        subject=command.target.object_id,
        channel=hub.scope.link.connection,
        recipient=hub.grant.recipient,
        indirect=False,
    )
    if (
        action.mandate != ref
        or action.command != command.ref
        or action.purpose != hub.grant.purpose
        or action.leaves
        != (Leaf(ref=command.ref, target=target, placement=command.desired, units=1),)
    ):
        raise DelegationDeniedError("consequence_mismatch")
    return policy, action


async def reserve(
    hub: Hub, tx: Transaction, command: Command | Creation, correlation: UUID, *, initial: bool
) -> None:
    ref = hub.grant.mandate
    if ref is None:
        return
    ledger = _Ledger(tx.db, tx.fence, tx.at, ref)
    issuer, action = _instruction(hub, command, ref)
    row = await ledger.one("USE", command.ref)
    if initial:
        if row:
            raise DelegationDeniedError("command_reuse")
        receipt, terms = await ledger.admit(issuer, action, correlation)
    else:
        if not row:
            raise DelegationDeniedError("missing_reservation")
        receipt = Receipt.model_validate_json(json.dumps(row.payload))
        if (
            receipt.action != action
            or receipt.correlation != correlation
            or receipt.state != "pending"
        ):
            raise DelegationDeniedError("stale_reservation")
        terms = await ledger.grant()

    def verify(at: datetime) -> None:
        if issuer.instruction(tx.fence, command) != action:
            raise DelegationDeniedError("stale_instruction")
        _check(issuer, tx.fence, terms, receipt, at)

    tx.protect(verify)


async def reconcile(
    tx: Transaction, ref: UUID, command: UUID, correlation: UUID, *, applied: bool
) -> None:
    """Called only on the first authenticated terminal transition, including after revocation."""
    ledger = _Ledger(tx.db, tx.fence, tx.at, ref)
    row = await ledger.one("USE", command)
    if not row:
        raise DelegationDeniedError("missing_reservation")
    receipt = Receipt.model_validate_json(json.dumps(row.payload))
    if (
        receipt.correlation != correlation
        or receipt.action.command != command
        or receipt.action.mandate != ref
        or receipt.state != "pending"
    ):
        raise DelegationDeniedError("stale_reservation")
    state: Literal["spent", "released"] = "spent" if applied else "released"
    await ledger.balances(receipt.charges, outcome=state)
    ledger.write("USE", command, receipt.model_copy(update={"state": state}), row)


@dataclass(frozen=True, slots=True)
class Inventory:
    actions: int
    pending: int
    oldest_pending: timedelta | None


async def inspect_ledger(
    factory: async_sessionmaker[AsyncSession], issuer: Issuer, f: Fence, mandate: UUID
) -> Inventory:
    """Read-only operator check after restart. Never an attestation of completeness.

    Scan only for diagnostics, outside the admission path. A coherent but
    stale restored copy still needs independent continuity before reopening.
    """
    async with factory.begin() as db:
        ledger = await _enter(db, issuer, f, mandate)
        if issuer.visible(f, mandate) is not True:
            raise DelegationDeniedError("not_visible")
        terms = await ledger.grant()
        if issuer.terms(f, mandate) != terms:
            raise DelegationDeniedError("stale_authority")
        query = (
            select(Row)
            .where(
                Row.account_ref == f.owner.account,
                Row.self_person_ref == f.owner.person,
                Row.mandate_ref == mandate,
                Row.kind != "GRANT",
            )
            .execution_options(yield_per=128)
        )
        expected: dict[UUID, Balance] = {}
        balances: dict[UUID, Balance] = {}
        leaves: dict[UUID, UUID] = {}
        members: dict[UUID, UUID] = {}
        actions = pending = 0
        oldest: datetime | None = None
        rows = await db.stream_scalars(query)
        try:
            async for row in rows:
                if row.history_ref != f.history or row.changed_at > ledger.at:
                    raise DelegationDeniedError("incompatible_history")
                payload = json.dumps(row.payload)
                if row.kind == "BALANCE":
                    balances[row.entry_ref] = Balance.model_validate_json(payload)
                elif row.kind == "MEMBER":
                    members[row.entry_ref] = Member.model_validate_json(payload).command
                elif row.kind == "USE":
                    receipt = Receipt.model_validate_json(payload)
                    action = receipt.action
                    if (
                        action.mandate != mandate
                        or action.command != row.entry_ref
                        or action.revision > terms.revision
                        or not receipt.charges
                        or not action.leaves
                        or (receipt.correlation is None and receipt.state != "spent")
                    ):
                        raise DelegationDeniedError("invalid_receipt")
                    actions += 1
                    if receipt.state == "pending":
                        pending += 1
                        oldest = row.recorded_at if oldest is None else min(oldest, row.recorded_at)
                    for leaf in action.leaves:
                        if leaf.ref in leaves:
                            raise DelegationDeniedError("member_reuse")
                        leaves[leaf.ref] = row.entry_ref
                    for c in receipt.charges:
                        key = c.key(mandate)
                        existing = expected.get(key)
                        expected[key] = Balance(
                            limit=c.limit,
                            period=c.period,
                            pending=(existing.pending if existing else 0)
                            + (c.amount if receipt.state == "pending" else 0),
                            spent=(existing.spent if existing else 0)
                            + (c.amount if receipt.state == "spent" else 0),
                        )
                else:
                    raise DelegationDeniedError("unknown_format")
        finally:
            await rows.close()
        if expected != balances or leaves != members:
            raise DelegationDeniedError("unbalanced_reservations")
        end = await _end(db, issuer, f)
        if issuer.visible(f, mandate) is not True or issuer.terms(f, mandate) != terms:
            raise DelegationDeniedError("stale_authority")
        return Inventory(actions, pending, end - oldest if oldest else None)


@dataclass(frozen=True, slots=True)
class LedgerCut:
    digest: str
    history: UUID
    generation: int
    records: int


async def isolated_head(db: AsyncSession, owner: Owner, epoch: int) -> LedgerCut:
    """Bind the entire private ledger, including missing grants, to the sealed epoch.

    A digest alone neither proves completeness nor replaces per-mandate
    accounting or reconciliation of the connector and its external effects.
    """
    root = await recovery.isolated_root(db, owner, epoch)
    digest = sha256()

    def include(*parts: object) -> None:
        digest.update(
            json.dumps(
                parts, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False
            ).encode()
        )
        digest.update(b"\n")

    include("delegation-cut-v1", *owner.key, epoch, root.history_ref, root.generation)
    query = (
        select(Row)
        .where(Row.account_ref == owner.account, Row.self_person_ref == owner.person)
        .order_by(Row.kind, Row.entry_ref)
        .execution_options(yield_per=128, populate_existing=True)
    )
    records = 0
    rows = await db.stream_scalars(query)
    try:
        async for row in rows:
            if (
                row.history_ref != root.history_ref
                or type(row.payload.get("format")) is not int
                or row.payload["format"] != 1
            ):
                raise WorkError("incompatible_history")
            include(
                row.kind,
                row.entry_ref,
                row.mandate_ref,
                row.version_ref,
                row.recorded_at.astimezone(UTC),
                row.changed_at.astimezone(UTC),
                row.payload,
            )
            records += 1
    finally:
        await rows.close()
    return LedgerCut(digest.hexdigest(), root.history_ref, root.generation, records)


async def compare_isolated(
    db: AsyncSession, owner: Owner, epoch: int, witness: recovery.Attestation | None
) -> LedgerCut:
    """Require exact continuity. No suffix repair, quota release or activation."""
    if witness is None:
        raise WorkError("unproven_history")
    head = await isolated_head(db, owner, epoch)
    grant = recovery.require_attestation(
        owner, epoch, head.history, head.generation, head.digest, witness
    )
    if grant.valid_until <= await authority.now(db):
        raise WorkError("unproven_history")
    return head
