"""C22 post-timeout reconciliation in the existing Home budget transaction.

Only the accounting owner can submit a verified billing fact. No HTTP entry
point, publication, fresh claim or dispatch authority is attached to a proof.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import Enum
from hashlib import sha256
from json import dumps
from typing import Protocol
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.modules.intelligence.application.attempts import valid_nano_usd
from dante.modules.intelligence.application.exposure import Kind, Proof
from dante.modules.intelligence.home_gateway import recovery_reference
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Context,
)
from dante.platform.database.mappings.billing import ChatBudgetControlRow as Control
from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from .diagnostics import Signal, record
from .ledger import aggregate, attempts, lock_budget, unmetered_refusal


class Channel(Enum):
    CALLBACK = "callback"
    POLL = "poll"


@dataclass(frozen=True, slots=True, repr=False)
class DeliveryWindow:
    """Receiver cut, independent of the generation that incurred the expense."""

    valid_from: datetime
    generation: int
    recovery: UUID | None
    current: Callable[[], bool]
    quarantine_only: bool

    def permits(self, at: datetime) -> bool:
        return self.valid_from <= at and self.current() is True


@dataclass(frozen=True, slots=True)
class VerifiedCharge:
    """Authenticated accounting fact. Never a dispatch or publication grant."""

    account: UUID
    invocation: UUID
    profile: str
    proof: Proof
    valid_until: datetime
    window: DeliveryWindow | None = None


@dataclass(frozen=True, slots=True)
class ExceptionDecision:
    """The issuer retains the signed decision and its referenced evidence."""

    charge: VerifiedCharge
    responsible: UUID
    reason: UUID
    evidence: UUID
    deadline: datetime
    head: str | None

    @property
    def reference(self) -> str:
        # Bind the exception to the exact historical assessment. A renewal
        # of delivery authority is not a second accounting fact.
        fact = self.charge
        proof = fact.proof
        fields = (
            "home-exception-v1",
            str(fact.account),
            str(fact.invocation),
            fact.profile,
            str(proof.attempt),
            proof.source,
            proof.ref,
            proof.nano,
            str(self.responsible),
            str(self.reason),
            str(self.evidence),
            self.deadline.astimezone(UTC).isoformat(),
            self.head,
        )
        return "decision:" + sha256(dumps(fields, separators=(",", ":")).encode()).hexdigest()


class ExceptionAuthority(Protocol):
    """Authenticate the accountable operator, deadline, reason and evidence off lock."""

    def verify_exception(self, payload: bytes) -> ExceptionDecision | None: ...


async def decide_charge(
    factory: async_sessionmaker[AsyncSession], authority: ExceptionAuthority, payload: bytes
) -> int:
    if type(payload) is not bytes or not payload:
        raise ValueError("invalid_delivery")
    decision = authority.verify_exception(payload)
    if (
        type(decision) is not ExceptionDecision
        or type(decision.charge) is not VerifiedCharge
        or type(decision.charge.proof) is not Proof
        or decision.charge.proof.kind is not Kind.FINAL
        or type(decision.deadline) is not datetime
        or decision.deadline.utcoffset() is None
        or any(
            type(key) is not UUID or not key.int
            for key in (decision.responsible, decision.reason, decision.evidence)
        )
        or (
            decision.head is not None
            and (type(decision.head) is not str or len(decision.head) != 64)
        )
    ):
        raise ValueError("unverified_exception")
    return await _commit_charge(factory, decision.charge, decision)


class ReceiptAuthority(Protocol):
    """The trusted issuer authenticates and normalizes outside all database locks."""

    def verify(self, channel: Channel, payload: bytes) -> VerifiedCharge | None: ...


async def receive_charge(
    factory: async_sessionmaker[AsyncSession],
    authority: ReceiptAuthority,
    channel: Channel,
    payload: bytes,
) -> int:
    """Commit through a dedicated session. The channel is not a deduplication key."""
    if type(channel) is not Channel or type(payload) is not bytes or not payload:
        raise ValueError("invalid_delivery")
    return await _commit_charge(factory, authority.verify(channel, payload), None)


async def _commit_charge(
    factory: async_sessionmaker[AsyncSession],
    fact: VerifiedCharge | None,
    decision: ExceptionDecision | None,
) -> int:
    if (
        type(fact) is not VerifiedCharge
        or type(fact.proof) is not Proof
        or type(fact.account) is not UUID
        or type(fact.invocation) is not UUID
        or type(fact.profile) is not str
        or not fact.profile
        or type(fact.valid_until) is not datetime
        or fact.valid_until.utcoffset() is None
    ):
        raise ValueError("unverified_delivery")
    proof = fact.proof
    if decision:
        proof = replace(proof, ref=decision.reference)
    async with factory.begin() as db:
        started = await db.scalar(select(func.clock_timestamp()))
        if started is None or started >= fact.valid_until:
            raise ValueError("expired_delivery")
        if fact.window is not None and not fact.window.permits(started):
            raise ValueError("unverified_delivery")
        if decision and started < decision.deadline:
            raise ValueError("premature_exception")
        held, changed = await _apply(
            db,
            fact.account,
            fact.invocation,
            proof,
            expected_profile=fact.profile,
            decision=decision,
            window=fact.window,
        )
        finished = await db.scalar(select(func.clock_timestamp()))
        if finished is None or not started <= finished < fact.valid_until:
            raise ValueError("expired_delivery")
        if fact.window is not None and not fact.window.permits(finished):
            raise ValueError("unverified_delivery")
    record(Signal.CHARGE_RECEIPT if changed else Signal.CHARGE_REPLAY)
    return held


def identity(source: str, ref: str) -> str:
    if not ref or "\0" in ref or "\0" in source:
        raise ValueError("invalid_reference")
    return sha256((source + "\0" + ref).encode()).hexdigest()


async def reconcile(
    db: AsyncSession,
    account: UUID,
    invocation: UUID,
    proof: Proof,
) -> int:
    """Apply one authenticated cumulative fact or explicit successor. Return held nanodollars."""
    held, _ = await _apply(db, account, invocation, proof, expected_profile=None)
    return held


async def _apply(
    db: AsyncSession,
    account: UUID,
    invocation: UUID,
    proof: Proof,
    *,
    expected_profile: str | None,
    decision: ExceptionDecision | None = None,
    window: DeliveryWindow | None = None,
) -> tuple[int, bool]:
    if (
        proof.scope != str(account)
        or proof.nano is None
        or proof.tokens is not None
        or not valid_nano_usd(proof.nano)
    ):
        raise ValueError("invalid_monetary_proof")
    key = identity(proof.source, proof.ref)
    predecessor = identity(proof.source, proof.previous) if proof.previous else None
    await lock_budget(db)
    if window is not None:
        control = await db.get(Control, "HOME", populate_existing=True)
        if (
            control is None
            or (window.quarantine_only and not control.isolated)
            or (control.generation, control.recovery_ref)
            != (
                window.generation,
                window.recovery,
            )
        ):
            raise ValueError("stale_delivery")
    pair = (
        await db.execute(
            select(Turn, Context.self_person_ref)
            .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
            .join(Context, Context.account_ref == Conversation.account_ref)
            .join(Attempt, Attempt.turn_ref == Turn.turn_ref)
            .where(
                Context.account_ref == account,
                Attempt.attempt_ref == proof.attempt,
                Attempt.invocation_ref == invocation,
                Turn.status != "running",
                # The unique first position owns the entire chain. Each
                # successor has a composite FK to its same-owner predecessor.
                ~select(Movement.ordinal)
                .where(
                    Movement.attempt_ref == Attempt.attempt_ref,
                    Movement.ordinal == 1,
                    (Movement.account_ref != account)
                    | (Movement.self_person_ref != Context.self_person_ref),
                )
                .exists(),
            )
            .with_for_update(of=(Conversation, Turn))
            .execution_options(populate_existing=True)
        )
    ).one_or_none()
    if not pair:
        raise ValueError("unmatched_attempt")
    turn, person = pair
    entries = await attempts(db, turn)
    entry = next(a for a in entries if a.attempt_ref == proof.attempt)
    if expected_profile is not None and expected_profile != recovery_reference(
        entry.policy, entry.route, entry.model, entry.tariff
    ):
        raise ValueError("unmatched_attempt")
    prior = await db.scalar(
        select(Movement).where(
            Movement.account_ref == account,
            Movement.self_person_ref == person,
            Movement.identity == key,
        )
    )
    if prior:
        parent = (
            await db.get(Movement, (account, person, proof.attempt, prior.previous))
            if prior.previous and prior.kind in (Kind.INCREMENT, Kind.SUBSTITUTE)
            else None
        )
        if (prior.attempt_ref, prior.kind, prior.amount, parent.identity if parent else None) != (
            proof.attempt,
            proof.kind.value,
            proof.nano,
            predecessor,
        ):
            raise ValueError("receipt_conflict")
        return entry.charge, False
    last = await db.scalar(
        select(Movement)
        .where(
            Movement.account_ref == account,
            Movement.self_person_ref == person,
            Movement.attempt_ref == proof.attempt,
        )
        .order_by(Movement.ordinal.desc())
        .limit(1)
    )
    if decision and (
        entry.finished_at is None
        or entry.finished_at > decision.deadline
        or (last.identity if last else None) != decision.head
        or (last is not None and last.kind != Kind.PARTIAL)
    ):
        raise ValueError("unmatched_exception")
    refused = unmetered_refusal(entry)
    if last:
        if last.held != entry.charge or (
            not refused and entry.outcome not in {"unknown", "settled", "conflict"}
        ):
            raise ValueError("unbalanced_attempt")
        if last.kind == "partial":
            if predecessor or proof.nano < last.confirmed:
                raise ValueError("receipt_conflict")
        elif predecessor != last.identity:
            raise ValueError("missing_predecessor")
    elif (
        predecessor
        or (entry.outcome != "unknown" and not refused)
        or entry.charge != entry.reserved
    ):
        raise ValueError("unproven_opening")
    confirmed = proof.nano
    if proof.kind is Kind.INCREMENT and last:
        confirmed += last.confirmed
    partial = proof.kind is Kind.PARTIAL
    held = max(confirmed, entry.reserved) if partial else confirmed
    if not valid_nano_usd(held + sum(a.charge for a in entries if a is not entry)):
        raise ValueError("amount_overflow")
    db.add(
        Movement(
            account_ref=account,
            self_person_ref=person,
            attempt_ref=proof.attempt,
            ordinal=last.ordinal + 1 if last else 1,
            previous=last.ordinal if last else None,
            identity=key,
            kind=proof.kind.value,
            amount=proof.nano,
            confirmed=confirmed,
            held=held,
            recorded_at=datetime.now(UTC),
        )
    )
    entry.charge = held
    if held > entry.reserved:
        entry.outcome = "conflict"
    elif not refused:
        entry.outcome = "unknown" if partial else "settled"
    aggregate(turn, entries)
    await db.flush()
    return held, True
