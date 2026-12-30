"""C22 post-timeout reconciliation in the existing Home budget transaction.

Only the accounting owner can submit a verified billing fact. No HTTP entry
point, publication, fresh claim or dispatch authority is attached to a proof.
"""

from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.exposure import Kind, Proof
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Context,
)
from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from .ledger import aggregate, attempts, lock_budget, unmetered_refusal


def identity(source: str, ref: str) -> str:
    if not ref or "\0" in ref or "\0" in source:
        raise ValueError("invalid_reference")
    return sha256((source + "\0" + ref).encode()).hexdigest()


async def reconcile(db: AsyncSession, account: UUID, invocation: UUID, proof: Proof) -> int:
    """Apply one authenticated cumulative fact or explicit successor. Return held nanodollars."""
    if (
        proof.scope != str(account)
        or proof.nano is None
        or proof.tokens is not None
        or proof.nano >= 2**63
    ):
        raise ValueError("invalid_monetary_proof")
    key = identity(proof.source, proof.ref)
    predecessor = identity(proof.source, proof.previous) if proof.previous else None
    await lock_budget(db)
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
        return entry.charge
    last = await db.scalar(
        select(Movement)
        .where(Movement.attempt_ref == proof.attempt)
        .order_by(Movement.ordinal.desc())
        .limit(1)
    )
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
    if held + sum(a.charge for a in entries if a is not entry) >= 2**63:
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
    return held
