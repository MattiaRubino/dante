"""Owner-only evidence for a reported duplicate. No publication, opening or repair."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum, StrEnum
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.attention import Evidence, absolute_time
from dante.modules.intelligence.application.service_health import Health, Objective, assess_cohorts
from dante.modules.intelligence.application.service_report import (
    ActivitySample,
    Cohorts,
    Exclusion,
    Population,
    Report,
    Stage,
    from_counts,
    population,
)
from dante.modules.temporal.placement_read import HistoricalPlacementSession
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
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow as Row

from . import balance
from .access import require_interactive
from .move_receipt import CommittedMove
from .move_recovery import Delivery


@dataclass(frozen=True, slots=True, repr=False)
class Display:
    """Verified, scope-limited rendering evidence supplied by the diagnostic host."""

    account: UUID
    person: UUID
    card: UUID
    surface: UUID
    event: UUID


class Rendering(StrEnum):
    UNKNOWN = "unknown"
    OBSERVED = "observed"
    REPEATED_ON_SURFACE = "repeated_on_surface"
    DISTINCT_SURFACES = "distinct_surfaces"


@dataclass(frozen=True, slots=True, repr=False)
class Diagnosis:
    """Protected application record. Only counts may feed aggregate reporting."""

    decision: CommittedMove
    delivery: Delivery
    billing: balance.Line
    rendering: Rendering
    counts: Population


def _current_turn(owner: UUID, person: UUID, turn: UUID) -> Select[tuple[Row]]:
    return (
        select(Row)
        .select_from(Row)
        .join(Conversation, Conversation.account_ref == Row.account_ref)
        .join(Turn, (Turn.chat_ref == Conversation.chat_ref) & (Turn.turn_ref == turn))
        .where(
            Row.account_ref == owner,
            Row.self_person_ref == person,
            Row.operation_id == f"chat:{turn}",
            ~Conversation.deleted,
            Turn.status != "deleted",
        )
        .with_for_update(read=True, of=Conversation)
    )


def _rendering(
    owner: UUID,
    person: UUID,
    card: UUID | None,
    published: bool,
    displays: Iterable[Display],
) -> tuple[Rendering, tuple[UUID, ...]]:
    views: dict[UUID, UUID] = {}
    for display in displays:
        if (
            type(display) is not Display
            or type(display.event) is not UUID
            or type(display.surface) is not UUID
            or not published
            or not card
            or (display.account, display.person, display.card)
            != (
                owner,
                person,
                card,
            )
        ):
            continue
        if views.setdefault(display.event, display.surface) != display.surface:
            raise ValueError("conflicting_display")
    rendering = Rendering.UNKNOWN
    if views:
        if len(set(views.values())) < len(views):
            rendering = Rendering.REPEATED_ON_SURFACE
        elif len(views) > 1:
            rendering = Rendering.DISTINCT_SURFACES
        else:
            rendering = Rendering.OBSERVED
    return rendering, tuple(views)


async def inspect_move(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    displays: Iterable[Display] = (),
) -> Diagnosis | None:
    """One bounded PostgreSQL snapshot for the native effect, notice and latest charges.

    Rendering evidence is optional. Replaying a reading is not another view.
    Never accept a display event, invoice or trace as a lookup capability.
    """
    if isinstance(db, HistoricalPlacementSession):
        return None
    await require_interactive(db, ctx, idle)
    owner = ctx.principal.account_ref
    person = ctx.self_person_ref
    rows = (
        await db.execute(
            _current_turn(owner, person, turn)
            .add_columns(
                Turn.chat_ref,
                Turn.status,
                Turn.request_language.is_(None),
                Turn.charge,
                Attempt,
                Movement,
            )
            .outerjoin(Attempt, Attempt.turn_ref == Turn.turn_ref)
            .outerjoin(
                Movement,
                (Movement.account_ref == Row.account_ref)
                & (Movement.self_person_ref == Row.self_person_ref)
                & (Movement.attempt_ref == Attempt.attempt_ref)
                & (Movement.ordinal == balance.latest_ordinal()),
            )
            .order_by(Attempt.ordinal)
            .execution_options(populate_existing=True)
        )
    ).all()
    if not rows:
        return None
    row, chat, status, legacy, charge, _, _ = rows[0]
    entries = [entry for *_, entry, _movement in rows if entry is not None]
    proofs = {movement.attempt_ref: movement for *_, movement in rows if movement is not None}
    line = balance.billing_line(chat, turn, status, legacy, charge, entries, proofs)
    rendering, views = _rendering(
        owner, person, row.card_ref, row.notice_state == "PUBLISHED", displays
    )
    counts = population((ActivitySample(turn, tuple(a.attempt_ref for a in entries), views),))
    result = Diagnosis(
        CommittedMove.from_receipt(row), Delivery.from_row(row), line, rendering, counts
    )
    await require_interactive(db, ctx, idle, lock=True)
    return result


class NoticeFact(Enum):
    """Closed vocabulary for the private renderer. No free text or provider identifiers."""

    NOT_REQUESTED = "not_requested"
    ACCEPTED = "accepted"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"
    IN_PANEL = "in_panel"
    VISIBILITY_UNKNOWN = "visibility_unknown"
    DISPLAY_OBSERVED = "display_observed"
    OPENED = "opened"
    DELIVERED = "delivered"


def _notice_facts(state: str, opened: bool, rendering: Rendering) -> tuple[NoticeFact, ...]:
    if state == "PUBLISHED":
        if opened:
            visibility = NoticeFact.OPENED
        elif rendering is Rendering.UNKNOWN:
            visibility = NoticeFact.VISIBILITY_UNKNOWN
        else:
            visibility = NoticeFact.DISPLAY_OBSERVED
        return NoticeFact.IN_PANEL, visibility
    return (
        {
            "NONE": NoticeFact.NOT_REQUESTED,
            "PENDING": NoticeFact.ACCEPTED,
            "WITHDRAWN": NoticeFact.WITHDRAWN,
            "EXPIRED": NoticeFact.EXPIRED,
        }[state],
    )


async def explain_move_notice(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    displays: Iterable[Display] = (),
    *,
    proposed: object = None,
) -> tuple[NoticeFact, ...] | None:
    """Re-establish access and facts at release, even for an earlier explanation.

    A renderer may reorder exact clauses only. The local receipt cannot prove
    delivery by an external channel. Never echo a rejected rendering.
    """
    if isinstance(db, HistoricalPlacementSession):
        return None
    await require_interactive(db, ctx, idle)
    owner, person = ctx.principal.account_ref, ctx.self_person_ref
    statement = _current_turn(owner, person, turn).with_only_columns(
        Row.notice_state, Row.card_ref, Row.opened_at.is_not(None)
    )
    receipt = (await db.execute(statement)).one_or_none()
    if receipt is None:
        return None
    state, card, opened = receipt
    rendering, _ = _rendering(owner, person, card, state == "PUBLISHED", displays)
    facts = _notice_facts(state, opened, rendering)
    await require_interactive(db, ctx, idle, lock=True)
    if (
        type(proposed) is tuple
        and len(proposed) == len(facts)
        and all(type(clause) is NoticeFact for clause in proposed)
        and set(proposed) == set(facts)
    ):
        return proposed
    return facts


async def publication_report(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    *,
    start: datetime,
    end: datetime,
    complete: bool,
    heartbeat: bool,
) -> Report | None:
    """Current owner snapshot for a closed deadline window, never a delivery/read rate.

    Receipt identity is unique. The native writer accepts withdrawal and insertion
    only before the exclusive deadline. An overdue pending obligation is unresolved.
    Inventory coverage and telemetry health must be supplied separately by the host.
    """
    windows = await _publication_windows(
        db, ctx, idle, start=start, recent=start, end=end, complete=complete, heartbeat=heartbeat
    )
    return windows.revised if windows else None


async def publication_health(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    *,
    policy: Objective,
    end: datetime,
    complete: bool,
    heartbeat: bool,
    notification_probe: bool,
) -> Health | None:
    """Authorized owner view only. Never aggregate account decisions into a production alarm."""
    if policy.stage is not Stage.PUBLICATION:
        raise ValueError("invalid_publication_objective")
    end = absolute_time(end)
    windows = await _publication_windows(
        db,
        ctx,
        idle,
        start=end - policy.long,
        recent=end - policy.short,
        end=end,
        complete=complete,
        heartbeat=heartbeat,
    )
    if windows is None:
        return None
    return assess_cohorts(windows, policy=policy, notification_probe=notification_probe)


async def _publication_windows(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    *,
    start: datetime,
    recent: datetime,
    end: datetime,
    complete: bool,
    heartbeat: bool,
) -> Cohorts | None:
    if isinstance(db, HistoricalPlacementSession):
        return None
    await require_interactive(db, ctx, idle)
    start, recent, end = map(absolute_time, (start, recent, end))
    if not start <= recent < end:
        raise ValueError("invalid_window")
    # One row and one statement timestamp even when both windows are empty.
    latest = Row.due_before >= recent
    published = func.count().filter(Row.notice_state == "PUBLISHED")
    missed = func.count().filter(Row.notice_state == "EXPIRED")
    stopped = func.count().filter(Row.notice_state == "WITHDRAWN")
    pending = func.count().filter(Row.notice_state == "PENDING")
    oldest = func.min(Row.due_before).filter(Row.notice_state.in_(("PENDING", "EXPIRED")))
    values = (
        await db.execute(
            select(
                func.statement_timestamp().label("observed"),
                oldest.label("oldest"),
                published.label("published"),
                missed.label("missed"),
                stopped.label("stopped"),
                pending.label("pending"),
                published.filter(latest).label("recent_published"),
                missed.filter(latest).label("recent_missed"),
                stopped.filter(latest).label("recent_stopped"),
                pending.filter(latest).label("recent_pending"),
            ).where(
                Row.account_ref == ctx.principal.account_ref,
                Row.self_person_ref == ctx.self_person_ref,
                Row.due_before >= start,
                Row.due_before < end,
            )
        )
    ).one()

    def summary(
        begin: datetime, timely: int, expired: int, withdrawn: int, unresolved: int
    ) -> Report:
        return from_counts(
            Counter(
                {Evidence.TIMELY: timely, Evidence.MISSED: expired, Evidence.UNKNOWN: unresolved}
            ),
            Counter({Exclusion.STOPPED: withdrawn}),
            stage=Stage.PUBLICATION,
            start=begin,
            end=end,
            as_of=values.observed,
            complete=complete,
            heartbeat=heartbeat,
        )

    revised = summary(start, values.published, values.missed, values.stopped, values.pending)
    current = (
        revised
        if start == recent
        else summary(
            recent,
            values.recent_published,
            values.recent_missed,
            values.recent_stopped,
            values.recent_pending,
        )
    )
    result = Cohorts(None, revised, current, values.oldest)
    await require_interactive(db, ctx, idle, lock=True)
    return result
