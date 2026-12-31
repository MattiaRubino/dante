"""One private PostgreSQL cut. No per-user labels or source text leave this reader."""

from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import and_, func, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.service_inventory import (
    Acceptance,
    Completion,
    Destination,
    Family,
    Inventory,
    Outstanding,
)
from dante.modules.temporal.placement_read import HistoricalPlacementSession
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
from dante.platform.database.mappings.chat import (
    ChatAttemptRow as Attempt,
)
from dante.platform.database.mappings.chat import (
    ChatConversationRow as Conversation,
)
from dante.platform.database.mappings.chat import (
    ChatTurnRow as Turn,
)
from dante.platform.database.mappings.chat import (
    MemoryCopyRow as Copy,
)
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Notice
from dante.platform.database.mappings.watches import WatchCheckRow as Check

from .access import require_interactive
from .balance import latest_ordinal


@dataclass(frozen=True, slots=True)
class OwnerStock:
    inventory: Inventory
    pending_copies: int
    unknown_withdrawal_age: int
    unfinished_attempts: int


async def snapshot(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    *,
    window: timedelta,
    age_limit: timedelta,
    complete: bool,
    heartbeat: bool,
) -> OwnerStock | None:
    """Terminal observations in [now-window,now), outstanding work of any age.

    The caller attests source coverage separately. Retired content, legacy evidence
    and undated withdrawals cannot be reconstructed by inspecting current rows.
    """
    if isinstance(db, HistoricalPlacementSession):
        return None
    if min(window, age_limit) <= timedelta():
        raise ValueError("invalid_inventory_window")
    await require_interactive(db, ctx, idle)
    account, person = ctx.principal.account_ref, ctx.self_person_ref
    now = func.statement_timestamp()
    start = now - window
    old = now - age_limit
    n = func.count()
    finished = and_(Turn.finished_at >= start, Turn.finished_at < now)
    # A reservation before the first physical attempt belongs to the turn.
    unclaimed = and_(
        Turn.charge > 0,
        Turn.status.in_(("running", "stopped", "deleted")),
        Turn.request_language.is_not(None),
        ~select(Attempt.attempt_ref).where(Attempt.turn_ref == Turn.turn_ref).exists(),
    )
    turns = (
        select(
            n.filter(finished, Turn.status == "completed").label("completed"),
            n.filter(finished, Turn.status == "failed").label("failed"),
            n.filter(finished, Turn.status == "refused").label("refused"),
            n.filter(finished, Turn.status == "stopped").label("stopped"),
            n.filter(finished, Turn.status.in_(("unknown", "deleted"))).label("uncertain"),
            n.filter(unclaimed, Turn.created_at <= old).label("reserved_old"),
            n.filter(unclaimed, Turn.created_at > old).label("reserved_new"),
        )
        .select_from(Turn)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .where(Conversation.account_ref == account, or_(finished, unclaimed))
        .subquery()
    )

    # A later monetary confirmation does not turn an indeterminate call into a new acceptance.
    terminal = and_(Attempt.finished_at >= start, Attempt.finished_at < now)
    held = or_(
        and_(
            Movement.ordinal.is_not(None),
            or_(Movement.held > Movement.confirmed, Movement.held != Attempt.charge),
        ),
        and_(
            Movement.ordinal.is_(None),
            or_(
                Attempt.outcome.in_(("unknown", "conflict", "dispatching")),
                and_(
                    Attempt.outcome == "refused",
                    Attempt.input_tokens.is_(None),
                    Attempt.output_tokens.is_(None),
                    Attempt.cached_tokens.is_(None),
                    Attempt.write_tokens.is_(None),
                    Attempt.reasoning_tokens.is_(None),
                ),
            ),
        ),
    )
    attempts = (
        select(
            n.filter(terminal, Attempt.outcome.in_(("completed", "incomplete", "refused"))).label(
                "accepted"
            ),
            n.filter(terminal, Attempt.outcome == "rejected").label("rejected"),
            n.filter(
                terminal, Attempt.outcome.in_(("unknown", "invalid", "settled", "conflict"))
            ).label("uncertain_calls"),
            n.filter(Attempt.outcome == "dispatching").label("open_calls"),
            n.filter(held, Attempt.created_at <= old).label("held_old"),
            n.filter(held, Attempt.created_at > old).label("held_new"),
        )
        .select_from(Attempt)
        .join(Turn, Turn.turn_ref == Attempt.turn_ref)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .outerjoin(
            Movement,
            and_(
                Movement.attempt_ref == Attempt.attempt_ref,
                Movement.account_ref == account,
                Movement.self_person_ref == person,
                Movement.ordinal == latest_ordinal(),
            ),
        )
        .where(
            Conversation.account_ref == account,
            or_(terminal, Attempt.outcome.in_(("unknown", "conflict", "dispatching", "refused"))),
        )
        .subquery()
    )

    # A still-open notice is not a second move or an acknowledged delivery.
    notices = (
        select(
            n.filter(Notice.committed_at <= old).label("old"),
            n.filter(Notice.committed_at > old).label("recent"),
        )
        .where(
            Notice.account_ref == account,
            Notice.self_person_ref == person,
            Notice.notice_state == "PENDING",
        )
        .subquery()
    )
    checks = (
        select(
            n.filter(Check.state.in_(("WINDOW", "NO_WINDOW"))).label("observed"),
            n.filter(Check.state == "UNKNOWN").label("unknown"),
        )
        .where(
            Check.account_ref == account,
            Check.self_person_ref == person,
            Check.observed_at >= start,
            Check.observed_at < now,
        )
        .subquery()
    )
    withdrawn = or_(Copy.generation != Owner.memory_generation, Owner.memory_paused.is_(True))
    copies = (
        select(
            n.label("pending"),
            n.filter(withdrawn).label("undated"),
            func.min(Copy.expires_at).filter(Copy.expires_at <= now).label("expired"),
        )
        .select_from(Copy)
        .join(
            Owner,
            and_(
                Owner.account_ref == Copy.account_ref, Owner.self_person_ref == Copy.self_person_ref
            ),
        )
        .where(
            Copy.account_ref == account,
            Copy.self_person_ref == person,
            or_(withdrawn, Copy.expires_at <= now),
        )
        .subquery()
    )

    # Every subquery returns one aggregate row. No fan-out between attempts, notices or copies.
    result = (
        await db.execute(
            select(now.label("observed_at"), turns, attempts, notices, checks, copies)
            .select_from(turns)
            .join(attempts, true())
            .join(notices, true())
            .join(checks, true())
            .join(copies, true())
        )
    ).one()
    await require_interactive(db, ctx, idle, lock=True)
    observed_at: datetime = result.observed_at
    work = (
        (Family.TURN, Completion.COMPLETED, result.completed),
        (Family.TURN, Completion.FAILED, result.failed),
        (Family.TURN, Completion.REFUSED, result.refused),
        (Family.TURN, Completion.STOPPED, result.stopped),
        (Family.OCCASION, Completion.COMPLETED, result.observed),
        (Family.OCCASION, Completion.UNKNOWN, result.unknown),
    )
    dispatch = (
        (Destination.MODEL, Acceptance.ACCEPTED, result.accepted),
        (Destination.MODEL, Acceptance.REJECTED, result.rejected),
        (Destination.MODEL, Acceptance.UNCERTAIN, result.uncertain_calls),
    )
    stock = (
        (Family.TURN, Outstanding.RESERVED, True, result.reserved_old),
        (Family.TURN, Outstanding.RESERVED, False, result.reserved_new),
        (Family.TURN, Outstanding.UNSETTLED, True, result.held_old),
        (Family.TURN, Outstanding.UNSETTLED, False, result.held_new),
        (Family.NOTICE, Outstanding.EFFECT, True, result.old),
        (Family.NOTICE, Outstanding.EFFECT, False, result.recent),
    )
    inventory = Inventory(
        observed_at - window,
        observed_at,
        observed_at,
        complete is True and not result.uncertain and not result.undated,
        heartbeat is not True,
        age_limit,
        tuple(sorted(row for row in work if row[-1])),
        tuple(sorted(row for row in dispatch if row[-1])),
        tuple(sorted(row for row in stock if row[-1])),
        ((Family.MEMORY, observed_at - result.expired),) if result.expired else (),
    )
    return OwnerStock(inventory, result.pending, result.undated, result.open_calls)
