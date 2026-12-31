"""Current private C23 cost evidence. No chat text, commercial credit or new dispatch."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence import home_gateway
from dante.modules.intelligence.application.exposure import Balance
from dante.modules.temporal.placement_read import HistoricalPlacementSession
from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from .access import require_interactive
from .balance import billing_line, latest_ordinal


@dataclass(frozen=True, slots=True, repr=False)
class Pricing:
    """Only policy and tariff versions recognized by the historical registry."""

    policy: str
    tariff: str


@dataclass(frozen=True, slots=True, repr=False)
class TechnicalCost:
    """One ordered pricing position per observed dispatch, including unavailable rates."""

    invocations: int
    pricing: tuple[Pricing | None, ...]
    nano_usd: Balance
    unresolved: bool

    @property
    def attempts(self) -> int:
        return len(self.pricing)


def _pricing(entry: Attempt) -> Pricing | None:
    profile = home_gateway.historical_profile(entry.policy, entry.route, entry.model, entry.tariff)
    if profile is None or entry.reserved != profile.maximum:
        return None
    return Pricing(entry.policy, profile.tariff.version)


async def explain_cost(
    db: AsyncSession, ctx: DanteContext, idle: int, turn: UUID
) -> TechnicalCost | None:
    """Read one turn and the last movement per attempt at a single PostgreSQL cut."""
    if isinstance(db, HistoricalPlacementSession):
        return None
    await require_interactive(db, ctx, idle)
    owner = ctx.principal.account_ref
    rows = (
        await db.execute(
            select(
                Turn.chat_ref,
                Turn.status,
                Turn.request_language.is_(None),
                Turn.charge,
                Attempt,
                Movement,
            )
            .select_from(Turn)
            .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
            .outerjoin(Attempt, Attempt.turn_ref == Turn.turn_ref)
            .outerjoin(
                Movement,
                (Movement.account_ref == owner)
                & (Movement.self_person_ref == ctx.self_person_ref)
                & (Movement.attempt_ref == Attempt.attempt_ref)
                & (Movement.ordinal == latest_ordinal()),
            )
            .where(
                Conversation.account_ref == owner,
                ~Conversation.deleted,
                Turn.turn_ref == turn,
                Turn.status != "deleted",
            )
            .order_by(Attempt.ordinal)
            .with_for_update(read=True, of=Conversation)
            .execution_options(populate_existing=True)
        )
    ).all()
    if not rows:
        return None
    chat, status, legacy, charge, _, _ = rows[0]
    entries = [attempt for *_, attempt, _proof in rows if attempt is not None]
    proofs = {proof.attempt_ref: proof for *_, proof in rows if proof is not None}
    line = billing_line(chat, turn, status, legacy, charge, entries, proofs)
    pricing = tuple(_pricing(entry) for entry in entries)
    result = TechnicalCost(
        len({entry.invocation_ref for entry in entries}),
        pricing,
        line.balance,
        line.unresolved or None in pricing or bool(line.balance.opening),
    )
    await require_interactive(db, ctx, idle, lock=True)
    return result
