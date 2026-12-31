"""C22-08. Read one consistent snapshot without questions, answers or new claims."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased
from sqlalchemy.sql.selectable import ScalarSelect

from dante.modules.intelligence import home_gateway
from dante.modules.intelligence.application.attempts import nano_usd
from dante.modules.intelligence.application.exposure import Balance, Exposure
from dante.modules.intelligence.contracts.model_access import (
    ProviderUsageEvidence,
    ProviderUsageState,
)
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Context,
)
from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from .ledger import unmetered_refusal


@dataclass(frozen=True, slots=True)
class Line:
    chat: UUID
    turn: UUID
    charge: int
    balance: Balance
    attempts: tuple[UUID, ...]
    unresolved: bool

    @property
    def difference(self) -> int:
        return self.balance.total - self.charge


def _detail(a: Attempt) -> Balance | None:
    profile = home_gateway.historical_profile(a.policy, a.route, a.model, a.tariff)
    if not profile or a.reserved != profile.maximum:
        return None
    if a.outcome in ("dispatching", "unknown", "conflict") or unmetered_refusal(a):
        return Balance(exposed=max(a.charge, a.reserved))
    if a.outcome in {"rejected", "not_sent"}:
        return Balance() if a.charge == 0 else None
    if (
        a.input_tokens is None
        or a.output_tokens is None
        or a.cached_tokens is None
        or a.write_tokens is None
        or a.reasoning_tokens is None
    ):
        return None
    usage = ProviderUsageEvidence(
        ProviderUsageState.KNOWN,
        a.input_tokens,
        a.output_tokens,
        a.input_tokens + a.output_tokens,
        a.reasoning_tokens,
        a.cached_tokens,
        cache_write_tokens=a.write_tokens,
    )
    amount = profile.tariff.cost(usage)
    if amount is None:
        return None
    try:
        measured = nano_usd(amount)
    except ValueError:
        # Unrepresentable evidence cannot settle a historical reservation.
        return None
    if measured != a.charge:
        return None
    return Exposure(a.reserved, a.charge, final=True).balance


def billing_line(
    chat: UUID,
    turn: UUID,
    status: str,
    legacy: bool,
    charge: int,
    entries: list[Attempt],
    proofs: dict[UUID, Movement],
) -> Line:
    if not entries:
        if legacy:
            balance = (
                Balance(exposed=charge)
                if status in ("unknown", "running")
                else Balance(opening=charge)
            )
        elif status in ("running", "stopped", "deleted"):
            balance = Balance(reserved=charge)
        else:
            balance = Balance(opening=charge)
        return Line(chat, turn, charge, balance, (), bool(balance.exposed))
    total = Balance()
    unresolved = False
    for ordinal, a in enumerate(entries, 1):
        move = proofs.get(a.attempt_ref)
        if move is None:
            detail = _detail(a)
        elif move.held != a.charge:
            detail = None
        else:
            detail = Balance(confirmed=move.confirmed, exposed=move.held - move.confirmed)
        if detail is None or a.ordinal != ordinal:
            # Unknown formats are never converted into invented attempts.
            # Keep one opening, flag the gap and preserve the higher risk.
            held = max(charge, sum(entry.charge for entry in entries))
            uncertain = any(
                entry.outcome in ("unknown", "dispatching", "conflict") or unmetered_refusal(entry)
                for entry in entries
            )
            return Line(
                chat,
                turn,
                charge,
                Balance(exposed=held) if uncertain else Balance(opening=held),
                (),
                True,
            )
        total += detail
        unresolved |= (
            a.outcome in ("dispatching", "unknown", "conflict")
            or a.charge > a.reserved
            or (unmetered_refusal(a) and (move is None or move.kind == "partial"))
        )
    return Line(
        chat,
        turn,
        charge,
        total,
        tuple(a.attempt_ref for a in entries),
        unresolved or total.total != charge,
    )


def latest_ordinal() -> ScalarSelect[int]:
    """Correlate the current billing head to each attempt in one snapshot."""
    history = aliased(Movement)
    return (
        select(func.max(history.ordinal))
        .where(history.attempt_ref == Attempt.attempt_ref)
        .correlate(Attempt)
        .scalar_subquery()
    )


async def compare(db: AsyncSession) -> AsyncIterator[Line]:
    """Internal migration reader only. A single ordered statement, bounded buffering."""
    latest = latest_ordinal()
    stmt = (
        select(
            Turn.chat_ref,
            Turn.turn_ref,
            Turn.status,
            Turn.request_language.is_(None),
            Turn.charge,
            Attempt,
            Movement,
        )
        .select_from(Turn)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .outerjoin(Context, Context.account_ref == Conversation.account_ref)
        .outerjoin(Attempt, Attempt.turn_ref == Turn.turn_ref)
        .outerjoin(
            Movement,
            (Movement.account_ref == Conversation.account_ref)
            & (Movement.self_person_ref == Context.self_person_ref)
            & (Movement.attempt_ref == Attempt.attempt_ref)
            & (Movement.ordinal == latest),
        )
        .order_by(Turn.turn_ref, Attempt.ordinal)
        .execution_options(yield_per=128, populate_existing=True)
    )
    stream = await db.stream(stmt)
    group: tuple[UUID, UUID, str, bool, int] | None = None
    entries: list[Attempt] = []
    proofs: dict[UUID, Movement] = {}
    try:
        async for chat, turn, status, legacy, charge, entry, movement in stream:
            if group and group[1] != turn:
                yield billing_line(*group, entries, proofs)
                entries = []
                proofs = {}
            group = (chat, turn, status, legacy, charge)
            if entry is not None:
                entries.append(entry)
                if movement is not None:
                    proofs[entry.attempt_ref] = movement
        if group:
            yield billing_line(*group, entries, proofs)
    finally:
        await stream.close()
