"""One unchanged Home page. A technical display event never grants consent."""

from dataclasses import replace
from datetime import UTC, date, datetime
from time import perf_counter
from typing import Literal
from uuid import UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.intelligence.application.turn_graph import (
    DisplayAck,
    PresentedView,
    resolve_reference,
)
from dante.modules.intelligence.application.week_intent import option_ref
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.modules.temporal.placement_read import HistoricalPlacementSession
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.observability.metrics import (
    EXPLANATION_TELEMETRY,
    ExplanationFamily,
    ExplanationTelemetry,
)

from . import week
from .access import private_read, require_interactive
from .activity_time import Scope as ActivityTimeScope
from .change_basis import Run
from .contracts import PresentationV1, problem
from .course_types import CoursePage
from .monthly_goal import Goal as MonthlyGoal
from .preference_reason import Proof as PreferenceProof
from .series_reason import Proof as SlotProof
from .timeline_checks import RefusalError
from .weekly_goal import Goal as WeeklyGoal


class PeriodWitness(BaseModel):
    """Independent T2 evidence. No surface or interactive presentation authority."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    id: UUID
    turn: UUID
    view: UUID
    revision: int = Field(strict=True, gt=0)
    page_ref: UUID
    ordered_options: tuple[UUID, UUID]
    event_ref: UUID


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    version: Literal[1] = 1
    # When this turn replies to an earlier view, preserve its request identity.
    reply_to: UUID | None = None
    summary_key: str | None = None
    summary_excluded: bool = False
    # A boundary is a technical restriction, never a source of authority.
    memory_boundary: Literal["next", "excluded"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    deferred_agenda: bool = False
    series_question: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    series_detail: str | None = Field(default=None, exclude_if=lambda value: value is None)
    series_preference: str | None = Field(default=None, exclude_if=lambda value: value is None)
    preference_proof: PreferenceProof | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    slot_proof: SlotProof | None = Field(default=None, exclude_if=lambda value: value is None)
    reason_for: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    # Private comparison tokens only. Neither amount nor unit is cached.
    quantity_basis: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    quantity_reply: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    period_review: UUID | None = None
    inference: UUID | None = None
    habit_basis: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    declaration_revision: UUID | None = None
    activity_time: ActivityTimeScope | None = None
    # Only for a monthly read across the owner's sessions. Never the total.
    recorded_month: date | None = Field(default=None, exclude_if=lambda value: value is None)
    monthly_goal: MonthlyGoal | None = Field(default=None, exclude_if=lambda value: value is None)
    weekly_goal: WeeklyGoal | None = Field(default=None, exclude_if=lambda value: value is None)
    daily_generation: int | None = None
    # Branch-local evidence only, never raw text or instructions.
    lists: tuple[UUID, ...] | None = None
    events: tuple[PresentationV1, ...] = ()
    period_witness: PeriodWitness | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


def stored(value: str | None) -> Record:
    return Record.model_validate_json(value) if value is not None else Record()


def course_view(
    chat: UUID, turn: UUID, surface: UUID, session: UUID, page: str, answer: str | None
) -> UUID:
    return uuid5(chat, repr(("course/v1", turn, surface, session, page, answer)))


def course_manifest(
    conversation: Conversation, turn: Turn, ctx: DanteContext, surface: UUID, page: CoursePage
) -> PresentationV1:
    options = [uuid5(turn.turn_ref, str(option.subject)) for option in page.options]
    view = course_view(
        conversation.chat_ref,
        turn.turn_ref,
        surface,
        ctx.principal.auth_session_ref,
        page.model_dump_json(),
        turn.answer,
    )
    ref = uuid5(view, "whole-page/v1")
    return PresentationV1(
        id=conversation.client_ref,
        turn=turn.turn_ref,
        view=view,
        revision=page.revision,
        surface_ref=surface,
        page_ref=ref,
        ordered_options=options,
        event_ref=uuid5(ref, "rendered/v1"),
    )


def manifest(
    conversation: Conversation,
    turn: Turn,
    ctx: DanteContext,
    surface: UUID,
) -> PresentationV1 | None:
    """Reconstruct the original view. Only resolve() binds a new reply."""
    # Window and acknowledgement carry the device zone, not the Timeline
    # override that was used to generate the displayed answer.
    zone = turn.view_zone_id or ctx.effective_zone_id
    if (
        conversation.account_ref != ctx.principal.account_ref
        or conversation.deleted
        or conversation.archived
        or turn.chat_ref != conversation.chat_ref
        or conversation.head_ref != turn.turn_ref
        or turn.status != "completed"
        or not turn.answer
        or (turn.read_zone is not None and turn.read_zone != zone)
        or not turn.timeline_action
    ):
        return None
    try:
        page_data = CoursePage.model_validate_json(turn.timeline_action)
    except ValueError:
        pass
    else:
        if page_data.revision != conversation.revision or page_data.zone != zone:
            return None
        return course_manifest(conversation, turn, ctx, surface, page_data)
    try:
        proposal = week.Proposal.model_validate_json(turn.timeline_action)
    except ValueError:
        return None
    if not proposal.matches(turn) or not 1 <= len(proposal.choices) <= 2:
        return None
    session = ctx.principal.auth_session_ref
    for choice in proposal.choices:
        bundle = choice.bundle
        if (
            bundle.owner != conversation.account_ref
            or bundle.actor != ctx.self_person_ref
            or bundle.session != session
            or bundle.zone != zone
            or bundle.revision != conversation.revision
            or bundle.state != "pending"
        ):
            return None
    options = [
        option_ref(session, proposal.stamp, conversation.revision, choice.starts)
        for choice in proposal.choices
    ]
    if len(set(options)) != len(options):
        return None
    # UUIDs identify immutable versions, never authorize access. No private
    # answer, schedule, authentication session or internal chat id is exposed.
    view = uuid5(
        conversation.chat_ref,
        repr(("home-week/v1", turn.turn_ref, surface, proposal.stamp, options, turn.answer)),
    )
    page = uuid5(view, "whole-page/v1")
    return PresentationV1(
        id=conversation.client_ref,
        turn=turn.turn_ref,
        view=view,
        revision=conversation.revision,
        surface_ref=surface,
        page_ref=page,
        ordered_options=options,
        event_ref=uuid5(page, "rendered/v1"),
    )


async def _locked_page(
    db: AsyncSession, ctx: DanteContext, idle: int, event: PresentationV1, *, reading: bool
) -> Turn:
    # Same lock order as Home changes. A reread never fabricates this event.
    await require_interactive(db, ctx, idle)
    conversation = await db.scalar(
        select(Conversation)
        .options(
            load_only(
                Conversation.chat_ref,
                Conversation.account_ref,
                Conversation.client_ref,
                Conversation.head_ref,
                Conversation.revision,
                Conversation.archived,
                Conversation.deleted,
                raiseload=True,
            )
        )
        .where(
            Conversation.account_ref == ctx.principal.account_ref,
            Conversation.client_ref == event.id,
            Conversation.deleted.is_(False),
        )
        # A previous lookup on this session can predate an archive or a
        # revision change. Use the actual row acquired under the lock.
        .execution_options(populate_existing=True)
        .with_for_update(read=reading)
    )
    if not conversation:
        raise problem("missing", 404)
    turn = await db.scalar(
        select(Turn)
        .where(Turn.chat_ref == conversation.chat_ref, Turn.turn_ref == event.turn)
        # Include the complete TurnAction basis for a weekly plan. Other
        # operation receipts, model usage and costs have no role in display.
        .options(
            load_only(
                Turn.chat_ref,
                Turn.turn_ref,
                Turn.request_ref,
                Turn.parent_ref,
                Turn.expected_head,
                Turn.source_ref,
                Turn.quote_ref,
                Turn.quotation,
                Turn.created_at,
                Turn.request_language,
                Turn.view_zone_id,
                Turn.read_zone,
                Turn.question,
                Turn.answer,
                Turn.status,
                Turn.timeline_action,
                Turn.presentation_state,
                raiseload=True,
            )
        )
        .execution_options(populate_existing=True)
        .with_for_update(read=reading)
    )
    if not turn:
        raise problem("missing", 404)
    await require_interactive(db, ctx, idle, lock=True)
    if manifest(conversation, turn, ctx, event.surface_ref) != event:
        raise problem("conflict")
    return turn


async def acknowledge(
    db: AsyncSession, ctx: DanteContext, idle: int, event: PresentationV1
) -> None:
    turn = await _locked_page(db, ctx, idle, event, reading=False)
    record = stored(turn.presentation_state)
    for previous in record.events:
        if previous.event_ref == event.event_ref:
            if previous != event:
                raise problem("conflict")
            return
    # Bound distinct surface receipts per proposal. Repeated renders on
    # the same surface reuse the event even after the bound is reached.
    if len(record.events) >= 64:
        raise problem("busy", 429)
    turn.presentation_state = record.model_copy(
        update={"events": (*record.events, event)}
    ).model_dump_json()
    await db.flush()
    await require_interactive(db, ctx, idle, lock=True)


async def explain_week(
    db: AsyncSession, ctx: DanteContext, idle: int, event: PresentationV1
) -> week.PlanEvidence | None:
    """Only a currently authorized, acknowledged preview. No implicit display or adoption."""
    if isinstance(db, HistoricalPlacementSession):
        return None
    async with db.begin_nested():
        turn = await _locked_page(db, ctx, idle, event, reading=True)
        if (turn.read_zone or turn.view_zone_id or ctx.effective_zone_id) != ctx.effective_zone_id:
            return None
        try:
            if event not in stored(turn.presentation_state).events:
                return None
        except ValueError:
            return None
        started = perf_counter()
        async with private_read(
            db,
            ctx,
            idle,
            event.turn,
            ReadOperation.HISTORY,
            also=(ReadOperation.DAY, ReadOperation.AVAILABILITY, ReadOperation.SESSIONS),
        ):
            try:
                run = await Run.bind(db, ctx, datetime.now(UTC), turn.request_language == "it")
                evidence = await week.explain_choices(run, turn, event.revision)
            except ProtectedPlanError, RefusalError, ValueError:
                evidence = None
    telemetry = db.info.get(EXPLANATION_TELEMETRY)
    if isinstance(telemetry, ExplanationTelemetry):
        telemetry.record(
            ExplanationFamily.WEEK_PLAN, evidence is not None, perf_counter() - started
        )
    return evidence


async def resolve(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    conversation: Conversation,
    parent: Turn,
    surface: UUID,
    event_ref: UUID | None,
    position: int,
) -> week.DisplayedOption | None:
    """Page-relative ordinals only. The command owner must still verify the plan."""
    if event_ref is not None and parent.timeline_action:
        try:
            week.Proposal.model_validate_json(parent.timeline_action)
        except ValueError as exc:
            raise problem("conflict") from exc
    # For an explicit receipt only, recover the original time basis so a
    # changed zone can be explained. Use today's context for access checks.
    # The command owner checks both the receipt zone and the bundle zone.
    zone = parent.read_zone if event_ref and parent.read_zone else ctx.effective_zone_id
    expected = (
        manifest(conversation, parent, replace(ctx, effective_zone_id=zone), surface)
        if parent.view_zone_id in (None, zone)
        else None
    )
    selected = await resolve_display(
        db, ctx, idle, conversation, parent, surface, event_ref, position, expected
    )
    if expected is None or selected is None:
        return None
    return week.DisplayedOption(
        expected.turn,
        expected.revision,
        expected.event_ref,
        zone,
        selected,
        expected.ordered_options[selected],
    )


async def resolve_display(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    conversation: Conversation,
    parent: Turn,
    surface: UUID,
    event_ref: UUID | None,
    position: int,
    expected: PresentationV1 | None,
) -> int | None:
    # Only a non-operative reference may look up the event of the current
    # surface. A confirmation always supplies an explicit event reference.
    if not expected or (event_ref is not None and expected.event_ref != event_ref):
        if event_ref is None:
            return None
        raise problem("conflict")
    await db.refresh(parent, ["presentation_state"])
    matches = [
        e for e in stored(parent.presentation_state).events if e.event_ref == expected.event_ref
    ]
    if matches != [expected]:
        if event_ref is None:
            return None
        raise problem("conflict")
    access = await require_interactive(db, ctx, idle, lock=True)
    view = PresentedView(
        session=ctx.principal.auth_session_ref,
        branch=parent.chat_ref,
        audience=conversation.account_ref,
        surface=surface,
        work=parent.request_ref,
        page=expected.page_ref,
        revision=expected.revision,
        basis=expected.view,
        expires=access.valid_until,
        options=tuple(expected.ordered_options),
    )
    selected = resolve_reference(
        view,
        (DisplayAck(view, tuple(matches[0].ordered_options)),),
        position,
        datetime.now(UTC),
        permitted=frozenset(view.options),
        explicit=(view,),
    ).option
    if selected is None:
        if event_ref is None:
            return None
        raise problem("conflict")
    return view.options.index(selected)
