"""Admission, external work, and publication have separate transaction lifetimes."""

import asyncio
from contextlib import nullcontext
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import overload
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.availability_language import reply_hint
from dante.modules.intelligence.application.cancellation import ModelCancellationSignal
from dante.modules.intelligence.application.change_intent import incomplete_change
from dante.modules.intelligence.application.dialogue import Answer
from dante.modules.intelligence.application.dispatch import Resolution
from dante.modules.intelligence.application.interpretation import ProposalError
from dante.modules.intelligence.application.interpretation_profiles import CalendarProfile
from dante.modules.intelligence.application.interpretation_routes import home_route
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.intelligence.application.timeline_intent import extraction, incomplete
from dante.modules.intelligence.application.turn_graph import direct_metadata
from dante.modules.intelligence.application.turn_graph import prepare as prepare_intake
from dante.modules.intelligence.application.turn_policy import (
    excludes_next_message,
    exclusion_parts,
    home_plan,
)
from dante.modules.memory import contributions, period_choices, period_work
from dante.modules.memory.admission import (
    Coordinated,
    DirectPreference,
    Pair,
    clarified_declaration,
    detail_answer,
    direct,
    independent_agenda,
    mixed_turn,
    paired,
    series_name,
)
from dante.modules.memory.owner import (
    MemoryConflictError,
    detail_source,
    detail_stamp,
    prepare_chat_transition,
    register_declaration,
    series_source,
    turn_memory_boundary,
)
from dante.modules.memory.owner import (
    apply_chat as apply_memory,
)
from dante.modules.temporal.placement_read import HistoricalPlacementSession
from dante.platform.credential_material import credential_material
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.references import new_native_ref
from dante.platform.http.problem import ProblemError
from dante.platform.observability.phases import Axis
from dante.platform.observability.phases import observe as phase_signal
from dante.platform.time import InvalidTimeZoneError, validate_iana_timezone

from . import (
    actions,
    activity_time,
    availability,
    course_types,
    courses,
    facts,
    interpretation,
    monthly_goal,
    monthly_language,
    origin,
    personal,
    preference_reason,
    preferences,
    presentation,
    presentation_retention,
    protected_content,
    protected_intake,
    quantity_reports,
    quota,
    series_preference,
    series_reason,
    series_scope,
    series_suggestion,
    summaries,
    timeline_titles,
    week,
    weekly_goal,
    weekly_language,
)
from .access import private_read, require_interactive
from .ask import ask_day, parse_ask
from .change_basis import Bundle
from .clarification import ListQuestion
from .context import context, fingerprint, unchanged
from .contracts import ChatReceipt, ChatSend, problem
from .diagnostics import Checkpoint, Signal, checkpoint, record
from .history import owned, path, tip_for
from .ledger import (
    AnswerProof,
    Factory,
    Ledger,
    aggregate,
    attempts,
    authorized,
    lock_budget,
    locked_turn,
    recover,
    session_active,
)
from .ledger import Job as Job
from .origin import Operation
from .planner import Plan, prepare
from .preferences import Reply, preference


async def _prior(db: AsyncSession, conversation: UUID, request: UUID) -> Turn | None:
    prior: Turn | None = await db.scalar(
        select(Turn)
        .options(undefer(Turn.presentation_state))
        .where(Turn.chat_ref == conversation, Turn.request_ref == request)
    )
    return prior


async def replay_committed(
    db: AsyncSession, ctx: DanteContext, q: ChatSend, idle: int
) -> ChatReceipt:
    """Resolve contention from a fresh snapshot. Never admit a new command here."""
    if isinstance(db, HistoricalPlacementSession):
        raise problem("unavailable", 503)
    await require_interactive(db, ctx, idle)
    protected_content.require_chat_input(q.question, q.excerpt)
    account = ctx.principal.account_ref
    await protected_intake.serialize(db, account)
    chat = await owned(db, account, q.id)
    if not chat or chat.deleted:
        raise problem("conflict")
    prior = await _prior(db, chat.chat_ref, q.request)
    if not prior:
        raise problem("conflict")
    replay = origin.resolve(
        chat.chat_ref, chat.revision, prior.turn_ref, Operation.RECEIPT, q, None
    )
    async with private_read(db, ctx, idle, replay.turn, ReadOperation.RECEIPT):
        return _replay(q, prior)


def _replay(q: ChatSend, prior: Turn) -> ChatReceipt:
    if (
        prior.question,
        prior.parent_ref,
        prior.source_ref,
        prior.quote_ref,
        prior.quotation,
        prior.request_language,
        prior.expected_head,
        prior.view_zone_id,
        presentation.stored(prior.presentation_state).reply_to,
    ) != (
        q.question,
        q.parent,
        q.source,
        q.quote,
        q.excerpt,
        q.language,
        q.head,
        q.view_zone_id,
        q.presentation_ref,
    ):
        raise problem("conflict")
    if prior.availability_receipt:
        availability.Historical.load(prior.availability_receipt).check_history(prior)
    record(Signal.REPLAY)
    checkpoint(Checkpoint.REPLAY)
    return ChatReceipt(
        id=q.id,
        turn=prior.turn_ref,
        state=prior.status,
        timeline_changed=actions.changed(actions.verified_action(prior)),
    )


async def _agenda_preview(
    db: AsyncSession,
    view: DanteContext,
    q: ChatSend,
    parent: Turn | None,
    now: datetime,
    c: Conversation,
    turn: UUID,
    pair: Pair | Coordinated,
    idle: int,
) -> actions.Result:
    """Issue a preview only. Never reuse the memory operation's command basis."""
    agenda = q.model_copy(update={"question": pair.agenda})
    basis = origin.resolve(c.chat_ref, c.revision, turn, Operation.PROPOSE, agenda, parent)
    result = await actions.handle(
        db,
        view,
        agenda,
        parent,
        now,
        c.revision + int(c.head_ref is not None),
        turn,
        basis,
        interpreted=pair.request,
        idle=idle,
    )
    if result is None:
        raise problem("conflict")
    if result.ticket:
        ticket = result.ticket
        expected = actions.Ticket if pair.request is not None else Bundle
        if (
            not isinstance(ticket, (actions.Ticket, Bundle))
            or not isinstance(ticket, expected)
            or ticket.state != "pending"
        ):
            raise problem("conflict")
    return result


@overload
async def admit(
    db: AsyncSession,
    principal: Principal,
    q: ChatSend,
    idle: int,
    *,
    identity: DanteContext | None = None,
    watch_cadence: int | None = None,
    notices_available: bool = False,
    surface: UUID | None = None,
    require_display: bool = False,
) -> tuple[ChatReceipt, Job | None]: ...


@overload
async def admit(
    db: AsyncSession,
    principal: Principal,
    q: ChatSend,
    idle: int,
    *,
    identity: DanteContext,
    protected: protected_intake.Channel,
) -> tuple[protected_intake.Result, None]: ...


async def admit(
    db: AsyncSession,
    principal: Principal,
    q: ChatSend,
    idle: int,
    *,
    identity: DanteContext | None = None,
    watch_cadence: int | None = None,
    notices_available: bool = False,
    surface: UUID | None = None,
    require_display: bool = False,
    protected: protected_intake.Channel | None = None,
) -> tuple[ChatReceipt | protected_intake.Result, Job | None]:
    if isinstance(db, HistoricalPlacementSession):
        raise problem("unavailable", 503)
    account = principal.account_ref
    now = datetime.now(UTC)
    view = identity
    if identity:
        if identity.principal != principal:
            raise problem("session", 403)
        if q.view_zone_id:
            try:
                validate_iana_timezone(q.view_zone_id)
            except InvalidTimeZoneError as exc:
                raise problem("zone", 422) from exc
            view = replace(identity, effective_zone_id=q.view_zone_id)
    if protected is not None:
        # Only the internal qualified adapter can supply this channel. Never
        # fall through to native writes, transcripts or a dialogue reservation.
        if view is None:
            raise problem("session", 403)
        return await protected_intake.submit(db, view, idle, q, protected), None
    day = now.astimezone(ZoneInfo(view.effective_zone_id)).date() if view else now.date()
    if bool(q.quote) != bool(q.excerpt) or (q.quote and not q.parent):
        raise problem("quote")
    # Transaction isolation must be selected before any SQL. This lexical
    # hint does not resolve a proposal or classify authority.
    writing = bool(view and actions.may_apply(q.question))
    if writing:
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"))
    if view:
        await require_interactive(db, view, idle)
    elif not await session_active(db, principal, idle):
        raise problem("session", 403)
    # D5 applies to every new input, including native replies which never
    # reach the model planner. Do not construct a title, load context or
    # reserve work from protected text. An unrelated local read remains valid.
    protected_content.require_chat_input(q.question, q.excerpt)
    # Serialize same-owner admissions before deciding if this is a new turn.
    # Preserve the ledger's budget-before-row lock ordering.
    await protected_intake.serialize(db, account)
    existing = (
        await db.execute(
            select(
                Conversation.chat_ref,
                Conversation.revision,
                Conversation.deleted,
                Conversation.head_ref,
                # Read only routing flags from the current head in the same lookup.
                turn_memory_boundary().label("memory_boundary"),
                (
                    (Turn.model == "boundary")
                    & func.jsonb_exists(func.jsonb(Turn.presentation_state), "weekly_goal")
                ).label("weekly_hint"),
                select(Turn.turn_ref)
                .where(Turn.chat_ref == Conversation.chat_ref, Turn.request_ref == q.request)
                .correlate(Conversation)
                .exists()
                .label("replay"),
            )
            .select_from(Conversation)
            .outerjoin(
                Turn,
                (Turn.chat_ref == Conversation.chat_ref)
                & (Turn.turn_ref == Conversation.head_ref)
                & (Turn.status == "completed"),
            )
            .where(Conversation.account_ref == account, Conversation.client_ref == q.id)
        )
    ).one_or_none()
    if existing and existing.deleted:
        raise problem("missing", 404)
    if existing and not existing.replay and existing.head_ref != q.head:
        raise problem("conflict")
    if not existing and (q.head or q.parent or q.source):
        raise problem("missing", 404)
    route = "dialogue"
    local_schedule_gap = False
    summary = None
    save_declaration = False
    personal_request = None
    pair = None
    series = None
    series_stamp = None
    detail = None
    suggestion = None
    reason_for = None
    previous_detail = None
    deferred_agenda = False
    habit_basis = None
    daily_generation = None
    summary_key = None
    course = None
    title_query = None
    fact = None
    month_change = None
    recorded_month = None
    goal = None
    goal_request = None
    goal_choice = None
    prior_goal = None
    prior_week = None
    weekly_request = None
    weekly_state = None
    activity_scope = None
    offered_times = None
    reading = None
    intake = None
    agenda_only = None
    protect_next = exclude_from_memory = False
    if view and not (existing and existing.replay):
        protect_next = (
            not (q.quote or q.source or q.excerpt or q.presentation_ref)
            and q.head == q.parent
            and excludes_next_message(q.question)
        )
        if existing:
            exclude_from_memory = existing.memory_boundary == "next"
            if not exclude_from_memory and (q.source or q.quote):
                # Editing or quoting a protected exchange cannot launder its source.
                exclude_from_memory = bool(
                    await db.scalar(
                        select(Turn.turn_ref)
                        .where(
                            Turn.chat_ref == existing.chat_ref,
                            Turn.turn_ref.in_([ref for ref in (q.source, q.quote) if ref]),
                            turn_memory_boundary().is_not(None),
                        )
                        .limit(1)
                    )
                )
        remaining = () if protect_next else exclusion_parts(q.question)
        if remaining is not None:
            agenda_only = remaining[0] if len(remaining) == 1 else ""
        if (
            (remaining or (remaining is None and exclude_from_memory))
            and not (q.source or q.quote or q.excerpt or q.presentation_ref)
            and q.parent == q.head
        ):
            agenda_only = (
                independent_agenda(q.question, remaining, now, view.effective_zone_id)
                or agenda_only
            )
        intake = prepare_intake(
            agenda_only or q.question,
            request=q.request,
            owner=account,
            branch=existing.chat_ref if existing else q.id,
            revision=1,
            accepted=now,
            zone=view.effective_zone_id,
            locale=q.language,
        )
        native = home_plan(
            intake,
            lambda question, today: parse_ask(question, today, None, prior_kind="follow"),
            quoted=bool(q.quote),
        )
        reading = native.reading
        route = native.route
        if agenda_only is not None:
            # Never convert a veto into consent, a lasting group control,
            # a personal fact or a generic dialogue/extraction request.
            reading = None
            if (
                not agenda_only
                or route not in {"simulate", "propose"}
                or q.parent != q.head
                or q.quote
                or q.source
                or q.excerpt
                or q.presentation_ref
            ):
                route = "clarify"
    if protect_next:
        route = "silent"
    if view and intake and agenda_only is None and route != "series_scope":
        # A fresh dated list can start a variant. A continuation must
        # resolve against its own leaf, verified under the chat lock below.
        course = courses.recognize(q.question, day, linked=False)
        if not course and not q.source and existing and q.parent:
            contextual = courses.recognize(q.question, day, linked=True)
            if contextual:
                raw = await db.scalar(
                    select(Turn.timeline_action).where(
                        Turn.chat_ref == existing.chat_ref,
                        Turn.turn_ref == (q.quote or q.parent),
                        Turn.status == "completed",
                    )
                )
                if raw and isinstance(
                    actions.saved_action(raw), (course_types.CoursePage, course_types.Review)
                ):
                    course = contextual
        if route == "dialogue" and not (course or q.source or q.quote or q.excerpt):
            title_query = timeline_titles.recognize(q.question, day)
        if title_query:
            route = "titles"
        if course:
            route = "courses"
            reading = None
        if not (q.source or q.quote or q.excerpt) and q.parent == q.head and not reading:
            fact = facts.recognize(q.question, day)
            token = q.question.strip().rstrip(".!?")
            if (
                existing
                and q.parent
                and not fact
                and not course
                and len(token) in (4, 10)
                and token.replace("-", "").isdigit()
            ):
                # No topic search: only fill a missing date on the immediately
                # preceding local read with an unchanged branch and time zone.
                previous_question = await db.scalar(
                    select(Turn.question).where(
                        Turn.chat_ref == existing.chat_ref,
                        Turn.turn_ref == q.parent,
                        Turn.model == "boundary",
                        Turn.status == "completed",
                        Turn.read_zone == view.effective_zone_id,
                        Turn.timeline_action.is_(None),
                        Turn.source_ref.is_(None),
                        Turn.quote_ref.is_(None),
                    )
                )
                if previous_question:
                    fact = facts.complete_date(previous_question, token, day)
                    prior_course = courses.recognize(previous_question, day, linked=False)
                    if (
                        prior_course
                        and prior_course.kind in ("list", "compare")
                        and not prior_course.day
                        and len(token) == 10
                    ):
                        course = courses.recognize(
                            previous_question.rstrip(" .!?") + " " + token, day, linked=False
                        )
                        if course:
                            route = "courses"
            if not fact and not course and route == "dialogue":
                month_change = facts.month_change(q.question)
            if fact or month_change:
                route = "fact"
        if (
            existing
            and q.parent
            and q.parent == q.head
            and not (q.source or q.quote or q.excerpt)
            and (token_time := activity_time.choice(q.question))
        ):
            state = await db.scalar(
                select(Turn.presentation_state).where(
                    Turn.chat_ref == existing.chat_ref,
                    Turn.turn_ref == q.parent,
                    Turn.model == "boundary",
                    Turn.status == "completed",
                    Turn.read_zone == view.effective_zone_id,
                )
            )
            offered_times = presentation.stored(state).activity_time
            if offered_times and not offered_times.chosen:
                fact = facts.Question(
                    ReadOperation.SESSIONS, offered_times.month, selection=token_time
                )
                course = reading = None
                route = "fact"
        if not (q.source or q.quote) and q.parent == q.head:
            summary = summaries.recognize(q.question)
            if summary:
                route = "summary"
                reading = None
        if not (q.source or q.quote or q.excerpt) and q.parent == q.head and route != "discussion":
            personal_request = personal.recognize(q.question, has_parent=q.parent is not None)
            if personal_request:
                route = "personal"
                reading = None
            # A joint declaration owns both clauses. A relative preference
            # can only use a verified adoption, never a series clarification.
            if not (personal_request and personal_request.preference):
                series = await series_source(
                    db,
                    existing.chat_ref if existing else q.id,
                    q.question,
                    q.parent,
                    now,
                    view.effective_zone_id,
                    view.principal.auth_session_ref,
                )
                if not series:
                    previous_detail = await detail_source(
                        db, view.self_person_ref, view.principal.auth_session_ref, intake, q.parent
                    )
                    if previous_detail:
                        detail = clarified_declaration(
                            previous_detail[0], q.question, previous_detail[1]
                        )
                    suggestion = (
                        series_suggestion.recognize(intake, *previous_detail)
                        if previous_detail
                        else series_suggestion.recognize(intake)
                    )
                    if detail or suggestion:
                        route = "series_detail" if detail else "series_suggestion"
                        personal_request = summary = course = fact = reading = None
                    elif (
                        previous_detail
                        or series_suggestion.addressed(intake)
                        or (
                            route == "dialogue"
                            and detail_answer(q.question)
                            and series_name(q.question)
                        )
                    ):
                        route = "clarify"
                        personal_request = summary = course = fact = reading = None
                pair = (
                    None
                    if series or q.presentation_ref
                    else mixed_turn(q.question, now, view.effective_zone_id)
                )
                if (
                    isinstance(pair, Coordinated)
                    or (isinstance(pair, Pair) and pair.shared_activity)
                ) and not pair.graph(intake):
                    pair = None
                    route = "clarify"
                    personal_request = summary = course = fact = reading = None
                if pair or series:
                    route = "mixed"
                    personal_request = summary = course = fact = reading = None
    candidate_view = None
    allow_title = False
    if intake:
        disposition = home_route(
            intake,
            route,
            current=q.parent == q.head,
            contextual=bool(q.source or q.quote or q.excerpt or q.presentation_ref),
            writing=writing,
            agenda_only=agenda_only is not None,
            memory_excluded=exclude_from_memory,
            personal_hint=personal.requires_local_handling,
            native_personal=lambda: preferences.requested_operation(q, None) is not None,
        )
        route = disposition.route
        candidate_view = disposition.projection
        local_schedule_gap = disposition.local_schedule_gap
        allow_title = disposition.allow_title
    if (
        view
        and existing
        and not existing.replay
        and q.parent
        and q.parent == q.head
        and not (q.source or q.excerpt or q.quote or q.presentation_ref)
        and (
            series_reason.requested(q.question)
            or preference_reason.requested(q.question)
            or personal.reason_requested(q.question)
        )
    ):
        state = await db.scalar(
            select(Turn.presentation_state).where(
                Turn.chat_ref == existing.chat_ref,
                Turn.turn_ref == q.parent,
                Turn.status == "completed",
                Turn.model == "boundary",
            )
        )
        previous_display = presentation.stored(state)
        if (
            previous_display.slot_proof
            or (previous_display.preference_proof and preference_reason.requested(q.question))
            or (previous_display.habit_basis and personal.reason_requested(q.question))
        ):
            # Keep even a stale or withdrawn explanation out of dialogue and extraction.
            route = "slot_reason"
            reason_for = q.parent
    if (
        view
        and intake
        and agenda_only is None
        and q.parent == q.head
        and not (
            q.source
            or q.quote
            or q.excerpt
            or q.presentation_ref
            or pair
            or series
            or personal_request
            or course
            or suggestion
            or detail
        )
    ):
        is_direct = direct_metadata(intake)
        weekly_request = weekly_language.recognize(q.question, day) if is_direct else None
        goal_request = (
            monthly_language.recognize(q.question, day)
            if is_direct and not weekly_request
            else None
        )
        # A partial interpretation cannot drop a qualifier or expose the target
        # to general dialogue. Only a complete source can start either read.
        if (
            not goal_request
            and route != "discussion"
            and not weekly_request
            and (monthly_language.unresolved_target(q.question) or weekly_language.hint(q.question))
        ):
            route = "monthly_clarify"
            reading = None
        if (
            not goal_request
            and not weekly_request
            and existing
            and q.parent
            and not month_change
            and is_direct
        ):
            choice = monthly_language.continuation(q.question, day)
            if (
                choice is not None
                or monthly_language.constrained_reply(q.question)
                or existing.weekly_hint
            ):
                saved = await db.scalar(
                    select(Turn.presentation_state).where(
                        Turn.chat_ref == existing.chat_ref,
                        Turn.turn_ref == q.parent,
                        Turn.model == "boundary",
                        Turn.status == "completed",
                        Turn.read_zone == view.effective_zone_id,
                        Turn.source_ref.is_(None),
                        Turn.quote_ref.is_(None),
                        Turn.quotation.is_(None),
                        Turn.timeline_action.is_(None),
                    )
                )
                bound = presentation.stored(saved)
                if (
                    bound.weekly_goal
                    and bound.summary_excluded
                    and (
                        bound.weekly_goal.activity
                        or bound.weekly_goal.personal
                        or (
                            not (writing or fact or reading or title_query or summary or reason_for)
                            and route in {"dialogue", "clarify", "interpret"}
                        )
                    )
                    and bound.weekly_goal.accepts(q.question, day)
                ):
                    prior_week = bound
                elif bound.monthly_goal and bound.recorded_month and not bound.activity_time:
                    if choice is None:
                        route = "monthly_clarify"
                        reading = None
                    else:
                        prior_goal = bound
                        goal_choice = choice
        if goal_request or prior_goal or weekly_request or prior_week:
            reading = fact = None
            route = "fact"
    availability_source = None
    if (
        (
            route in {"dialogue", "clarify"}
            or (route == "read" and reading and reading.kind == "follow")
        )
        and intake
        and existing
        and not existing.replay
        and q.parent
        and q.parent == q.head
        and not (q.source or q.quote or q.excerpt or q.presentation_ref)
        and reply_hint(intake.text)
    ):
        # Classify before dialogue/extraction. Revalidate under the conversation
        # lock below. Only consecutive clarification receipts on this branch qualify.
        pending_parent = await db.scalar(
            select(Turn).where(
                Turn.chat_ref == existing.chat_ref,
                Turn.turn_ref == q.parent,
                Turn.status == "completed",
                Turn.availability_receipt.is_not(None),
            )
        )
        if pending_parent:
            availability_source = await availability.pending_input(
                db, pending_parent, intake, existing.revision, watch_cadence
            )
            if availability_source:
                reading = None
                route = "availability"
    if (
        exclude_from_memory
        and not protect_next
        and (
            (personal_request and personal_request.kind in {"declare", "exclude"})
            or (not reading and preferences.requested_operation(q, None) is Operation.PREFERENCE)
            or series
        )
    ):
        route = "silent"
        personal_request = series = pair = None
    total = None
    prior_quantity = quantity_basis = quantity_reply = None
    if (
        route == "dialogue"
        and intake
        and view
        and not writing
        and not reading
        and not (q.source or q.quote or q.excerpt or q.presentation_ref)
        and q.parent == q.head
        and not personal_request
        and not exclude_from_memory
    ):
        total = quantity_reports.total_request(intake, day)
        if total:
            route = "objective_total"
        elif quantity_reports.addressed(intake):
            route = "clarify"
        elif (
            existing
            and q.parent
            and existing.head_ref == q.parent
            and (quantity_reports.possible_reply(q.question) or quantity_reports.continuing(intake))
        ):
            raw_quantity = await db.scalar(
                select(Turn.presentation_state).where(
                    Turn.chat_ref == existing.chat_ref,
                    Turn.turn_ref == q.parent,
                    Turn.status == "completed",
                    Turn.model == "boundary",
                    Turn.timeline_action.is_(None),
                )
            )
            binding = presentation.stored(raw_quantity)
            prior_quantity = binding.quantity_basis
            if prior_quantity:
                route = "objective_reply"
            elif binding.quantity_reply and quantity_reports.continuing(intake):
                route = "objective_total"
    operation = route in {"simulate", "propose", "plan_clarification"}
    limited = route in {"availability", "move", "clarify", "monthly_clarify"}
    conversational = route in {"discussion", "dialogue", "interpret"}
    # Prepare a read-only candidate before the global monetary lock. The account,
    # revision, expected head and ancestry checks below remain authoritative.
    candidate = None
    snapshot = None
    candidate_work = None
    if (
        existing
        and not existing.replay
        and q.parent
        and q.head
        and conversational
        and route != "interpret"
        and not (writing or q.quote)
    ):
        snapshot = (
            await db.execute(
                select(Conversation.chat_ref, Conversation.revision).where(
                    Conversation.account_ref == account,
                    Conversation.client_ref == q.id,
                    Conversation.head_ref == q.head,
                    ~Conversation.deleted,
                    ~Conversation.archived,
                    ~select(Turn.turn_ref)
                    .where(Turn.chat_ref == Conversation.chat_ref, Turn.request_ref == q.request)
                    .exists(),
                )
            )
        ).one_or_none()
        if snapshot:
            candidate_work = new_native_ref()
            candidate = await context(
                db,
                snapshot.chat_ref,
                q,
                owner=account,
                work_id=candidate_work,
                resume=view is not None,
            )
    # Serialize accounting across all UAT owners and workers. No provider I/O in this lock.
    # All admissions for the same owner serialize even on an empty chat. A
    # potentially expensive Timeline query never holds the global budget lock.
    budget_locked = conversational and not writing and not (existing and existing.replay)
    if budget_locked:
        await lock_budget(db)
    if view:
        await require_interactive(db, view, idle)
    c = await owned(db, account, q.id)
    creating = c is None
    if c and c.deleted:
        raise problem("missing", 404)
    if not c:
        if q.head or q.parent or q.source:
            raise problem("missing", 404)
        c = Conversation(
            chat_ref=new_native_ref(),
            account_ref=account,
            client_ref=q.id,
            title=" ".join(q.question.split())[:72],
            pinned=False,
            archived=False,
            deleted=False,
            revision=1,
            updated_at=datetime.now(UTC),
        )
    prior = None if creating else await _prior(db, c.chat_ref, q.request)
    if prior:
        # A previous admission proves history, never the right to see it now.
        if identity:
            replay = origin.resolve(
                c.chat_ref, c.revision, prior.turn_ref, Operation.RECEIPT, q, None
            )
            async with private_read(db, identity, idle, replay.turn, ReadOperation.RECEIPT):
                receipt = _replay(q, prior)
                await recover(db, account)
                receipt.state = prior.status
            return receipt, None
        if not await session_active(db, principal, idle):
            raise problem("session", 403)
        receipt = _replay(q, prior)
        await recover(db, account)
        receipt.state = prior.status
        return receipt, None
    if c.archived or c.head_ref != q.head:
        checkpoint(Checkpoint.SUPERSEDED)
        raise problem("conflict")
    if q.parent != c.head_ref:
        try:
            await prepare_chat_transition(db, account)
        except MemoryConflictError as exc:
            raise problem("conflict") from exc
    turn = candidate_work or new_native_ref()
    parent = (
        await db.scalar(
            select(Turn)
            .execution_options(populate_existing=availability_source is not None)
            .where(
                Turn.chat_ref == c.chat_ref,
                Turn.turn_ref == q.parent,
                Turn.status == "completed",
            )
        )
        if view and q.parent
        else None
    )

    # Resolve before any effect and only after the replay path. The display
    # cannot authorize a command or silently turn a quotation into consent.
    confirmation = None
    position = week.CONFIRM.get(actions.decision(q.question))
    if q.presentation_ref is not None or (
        position is not None and (require_display or surface is not None)
    ):
        if (
            not view
            or not surface
            or not q.presentation_ref
            or not parent
            or parent.turn_ref != c.head_ref
            or q.source
            or q.quote
            or q.excerpt
            or position is None
        ):
            raise problem("conflict")
        confirmation = await presentation.resolve(
            db, view, idle, c, parent, surface, q.presentation_ref, position + 1
        )
        if not confirmation or confirmation.position != position:
            raise problem("conflict")

    indicated = week.preference(actions.decision(q.question))
    shown = None
    if (
        indicated is not None
        and view
        and surface
        and parent
        and parent.timeline_action
        and parent.turn_ref == c.head_ref
        and route == "dialogue"
        and not (q.source or q.quote or q.excerpt)
    ):
        displayed_choice = await presentation.resolve(
            db, view, idle, c, parent, surface, None, indicated + 1
        )
        if displayed_choice:
            shown = displayed_choice.position

    requested = Operation.DIALOGUE
    if (
        route == "objective_total"
        or prior_quantity
        or reason_for
        or goal_request
        or prior_goal
        or weekly_request
        or prior_week
        or route in {"availability", "series_scope"}
    ):
        requested = Operation.READ
    elif pair or series or detail:
        requested = Operation.PREFERENCE
    elif personal_request:
        requested = {
            "recall": Operation.READ,
            "block_purchase": Operation.CONTROL,
            "exclude": Operation.CONTROL,
            "retract": Operation.CONTROL,
            "declare": Operation.PREFERENCE,
        }.get(personal_request.kind, Operation.DIALOGUE)
    elif suggestion or reading or fact or course or title_query or summary or month_change:
        requested = Operation.READ
    elif route == "revise_duration":
        requested = Operation.REVISE
    elif operation:
        requested = Operation.SIMULATE if route == "simulate" else Operation.PROPOSE
    elif view and route == "dialogue":
        requested = (
            preferences.requested_operation(q, parent)
            or actions.requested_step(q.question, parent)
            or Operation.DIALOGUE
        )
    basis = origin.resolve(c.chat_ref, c.revision, turn, requested, q, parent)
    category = (
        route
        if route in {"dialogue", "interpret", "mixed", "silent"}
        else ("clarify" if route in {"clarify", "monthly_clarify"} else "native")
    )
    phase_signal(Axis.REQUEST, category)
    phase_signal(Axis.CLAUSES, len(intake.segments) if intake else None)
    if basis.origin is origin.Origin.UNRESOLVED:
        phase_signal(Axis.VERIFICATION, "unresolved")
    elif category == "clarify":
        phase_signal(Axis.VERIFICATION, "clarify")
    elif protect_next or exclude_from_memory:
        phase_signal(Axis.VERIFICATION, "restricted")
    if basis.origin is origin.Origin.CONTINUATION:
        record(Signal.CONTINUE)
    elif basis.origin is origin.Origin.UNRESOLVED:
        record(Signal.UNRESOLVED)
    # Only now can recovery change stale attempts, or a new conversation be created.
    await recover(db, account)
    if creating:
        db.add(c)
        await db.flush()
    if intake is not None:
        intake = intake.bind_new_turn(c.chat_ref, c.revision + int(c.head_ref is not None))
    if c.head_ref:
        current = await db.get(Turn, c.head_ref)
        if not current or current.status == "running":
            raise problem("busy")
        if q.source:
            source = await db.scalar(
                select(Turn).where(Turn.chat_ref == c.chat_ref, Turn.turn_ref == q.source)
            )
            if not source or source.parent_ref != q.parent:
                raise problem("conflict")
        elif not q.parent or await tip_for(db, c.chat_ref, q.parent) != q.parent:
            raise problem("conflict")
    if q.quote and not course:
        # Re-read the selected source on the authorized path under the
        # conversation lock, even if a native handler will answer locally.
        candidate = await context(db, c.chat_ref, q, owner=account, work_id=turn)

    reply: Reply | None = None
    resolved_day = None
    ticket: actions.Saved | None = None
    owner = None
    summary_excluded = agenda_only is not None or exclude_from_memory
    if view and identity and not limited and route != "silent":
        owner = await db.scalar(
            select(Owner)
            .where(Owner.account_ref == account, Owner.self_person_ref == view.self_person_ref)
            .with_for_update()
        )
        if not owner:
            raise problem("session", 403)
        summary_excluded = summary_excluded or owner.memory_paused is True
    admission = None
    if route == "silent":
        reply = Reply("")
    elif route == "interpret":
        if view and owner and intake and candidate_view:
            admission = await interpretation.admit(
                db,
                view,
                owner,
                candidate_view,
                intake,
                cadence=watch_cadence,
                notices=notices_available,
            )
        else:
            checkpoint(
                Checkpoint.INTERPRET,
                policy="unavailable",
                parts=len(intake.segments) if intake else None,
            )
        if admission is None:
            reply = Reply(interpretation.fallback(q.language))
            record(Signal.P2_UNAVAILABLE)
    if view and identity and owner is not None and route not in {"discussion", "interpret"}:
        if route == "series_scope" and intake:
            summary_excluded = True
            if q.source or q.quote or q.excerpt or q.parent != q.head or q.presentation_ref:
                raise problem("conflict")
            async with private_read(db, view, idle, turn, ReadOperation.DAY):
                reply = await series_scope.answer(db, view, intake, q.language == "it")
        elif reason_for:
            # The stored answer is safe even after withdrawal. The authorized
            # window projects the explanation only for the current exchange.
            summary_excluded = True
            reply = Reply(series_reason.unavailable(q.language == "it"))
        elif series:
            await require_interactive(db, view, idle, lock=True)
            reply, ticket, series_stamp = await series_preference.preview(
                db, view, q, parent, now, owner, basis, series, idle
            )
            if ticket and series_stamp:
                ticket = ticket.model_copy(update={"preference_basis": series_stamp})
        elif suggestion:
            summary_excluded = True
            async with private_read(db, view, idle, turn, ReadOperation.AVAILABILITY) as access:
                if not access.valid_until:
                    raise problem("session", 403)
                reply = await series_suggestion.answer(
                    db,
                    view,
                    owner,
                    suggestion,
                    now,
                    access.valid_until,
                    q.language == "it",
                    turn=turn,
                )
        elif personal_request:
            # Like an explicit preference, intake can advance the owner revision.
            # Cross-chat reading happens only inside the protected window projection.
            await require_interactive(db, view, idle, lock=True)
            answer, stamp = await personal.handle(
                db,
                owner,
                c,
                personal_request,
                turn,
                now,
                q.language == "it",
                q.question,
                parent,
                view,
            )
            if stamp == "register":
                save_declaration = True
            elif isinstance(stamp, int):
                daily_generation = None if exclude_from_memory else stamp
            else:
                habit_basis = stamp
            reply = Reply(answer)
            if part := personal_request.preference:
                if not intake or exclude_from_memory:
                    raise problem("conflict")
                preference_source = prepare_intake(
                    part.memory,
                    request=q.request,
                    owner=account,
                    branch=c.chat_ref,
                    revision=intake.revision,
                    accepted=now,
                    zone=view.effective_zone_id,
                    locale=q.language,
                )
                try:
                    decision = await preference(
                        db,
                        view,
                        q.model_copy(update={"question": part.memory}),
                        parent if part.relative else None,
                        now,
                        owner,
                        basis,
                        preference_source,
                    )
                except MemoryConflictError as exc:
                    raise problem("conflict") from exc
                if not decision or decision.revision:
                    raise problem("conflict")
                reports = (
                    (answer, decision.text)
                    if part.span[0] > part.remainder[0]
                    else (decision.text, answer)
                )
                reply = replace(decision, text="\n\n".join(reports))
        elif summary:
            async with private_read(db, view, idle, turn, ReadOperation.HISTORY):
                message, summary_key = await summaries.prepare(
                    db, view, c, summary, q.language == "it"
                )
                reply = Reply(message)
        elif intake and route == "objective_total":
            summary_excluded = True
            async with (
                private_read(db, view, idle, turn, ReadOperation.HISTORY)
                if total is None
                else nullcontext(),
                private_read(db, view, idle, turn, ReadOperation.DAY),
                private_read(db, view, idle, turn, ReadOperation.OBJECTIVES),
            ):
                checked_total = await quantity_reports.clarify_total(
                    db,
                    view,
                    intake,
                    total,
                    contributions.Scope(
                        account, view.self_person_ref, owner.memory_generation, turn
                    ),
                    idle,
                    previous_ref=q.parent,
                )
                if isinstance(checked_total, quantity_reports.Comparison):
                    if not checked_total.needs_clarification():
                        quantity_reply = checked_total.basis
                        reply = Reply(quantity_reports.recheck(q.language == "it"))
                    else:
                        quantity_basis = checked_total.basis
                        reply = Reply(checked_total.question(q.language == "it"))
                else:
                    reply = Reply(checked_total)
        elif prior_quantity and route == "objective_reply":
            summary_excluded = True
            reply = Reply(quantity_reports.recheck(q.language == "it"))
            if (
                parent
                and parent.turn_ref == c.head_ref == q.parent == q.head
                and parent.model == "boundary"
                and parent.read_zone == view.effective_zone_id
            ):
                await db.refresh(parent, ["presentation_state"])
                if presentation.stored(
                    parent.presentation_state
                ).quantity_basis == prior_quantity and quantity_reports.clarification(q.question):
                    quantity_reply = quantity_reports.reply_stamp(
                        prior_quantity, parent.turn_ref, turn, q.question
                    )
        elif title_query and route == "titles":
            async with private_read(db, view, idle, turn, ReadOperation.DAY):
                reply = Reply(
                    await timeline_titles.answer(db, view, title_query, q.language == "it")
                )
        elif course:
            async with (
                private_read(db, view, idle, turn, ReadOperation.HISTORY),
                private_read(db, view, idle, turn, ReadOperation.DAY),
            ):
                message, ticket = await courses.answer(
                    db, view, idle, c, q, parent, surface, course, now
                )
                reply = Reply(message)
        elif weekly_request or prior_week:
            summary_excluded = True
            reply = Reply(activity_time.unavailable(q.language == "it"))
            async with private_read(db, view, idle, turn, ReadOperation.SESSIONS) as grant:
                if weekly_request:
                    weekly_state = await weekly_goal.start(db, view, day, weekly_request)
                elif prior_week and prior_week.weekly_goal:
                    if (
                        not parent
                        or parent.turn_ref != c.head_ref
                        or parent.read_zone != view.effective_zone_id
                    ):
                        raise problem("conflict")
                    await db.refresh(parent, ["presentation_state"])
                    if presentation.stored(parent.presentation_state) != prior_week:
                        raise problem("conflict")
                    weekly_state = await weekly_goal.follow(
                        db, view, idle, turn, now, prior_week.weekly_goal, q.question, access=grant
                    )
                if weekly_state and weekly_state.plan.windows:
                    weekly_view = await weekly_goal.project(
                        db, view, idle, turn, weekly_state, now, q.language == "it", access=grant
                    )
                    weekly_state = weekly_state.model_copy(
                        update={
                            "plan": weekly_state.plan.model_copy(
                                update={"pending": weekly_view.prompt}
                            ),
                        }
                    )
        elif month_change or prior_goal or goal_request:
            # Resolve only the immediate server-side read under the current head
            # lock. Neither a title nor a previous answer establishes scope.
            async with private_read(db, view, idle, turn, ReadOperation.SESSIONS) as grant:
                anchor = presentation.Record()
                if (
                    not goal_request
                    and parent
                    and parent.turn_ref == c.head_ref
                    and parent.model == "boundary"
                    and parent.read_zone == view.effective_zone_id
                    and not (
                        parent.source_ref
                        or parent.quote_ref
                        or parent.quotation
                        or parent.timeline_action
                    )
                ):
                    await db.refresh(parent, ["presentation_state"])
                    anchor = presentation.stored(parent.presentation_state)
                if goal_request:
                    recorded_month = goal_request.month
                    goal = monthly_goal.Goal(
                        minutes=goal_request.minutes,
                        windows=goal_request.windows,
                        session=principal.auth_session_ref,
                    )
                    reply = Reply(activity_time.unavailable(q.language == "it"))
                elif prior_goal:
                    prior_target = anchor.monthly_goal
                    if (
                        anchor != prior_goal
                        or not prior_target
                        or prior_target.session != principal.auth_session_ref
                        or goal_choice is None
                        or not anchor.recorded_month
                    ):
                        raise problem("conflict")
                    recorded_month = anchor.recorded_month
                    if (
                        goal_choice is True
                        and prior_target.pending
                        and prior_target.pending.kind == "recover"
                    ):
                        fresh = await monthly_goal.project(
                            db,
                            view,
                            idle,
                            turn,
                            recorded_month,
                            prior_target,
                            now,
                            q.language == "it",
                            access=grant,
                        )
                        if fresh.prompt != prior_target.pending:
                            prior_target = prior_target.model_copy(update={"pending": None})
                    goal = prior_target.follow(goal_choice, day.replace(day=1))
                    reply = Reply(activity_time.unavailable(q.language == "it"))
                elif month_change and anchor.activity_time and not anchor.recorded_month:
                    activity_scope = anchor.activity_time.model_copy(
                        update={"month": month_change.apply(anchor.activity_time.month)}
                    )
                    # As for the initial question, the window rechecks identity
                    # and current evidence, including homonyms and withdrawals.
                    reply = Reply(activity_time.unavailable(q.language == "it"))
                elif month_change and anchor.recorded_month and not anchor.activity_time:
                    recorded_month = month_change.apply(anchor.recorded_month)
                    if anchor.monthly_goal:
                        if anchor.monthly_goal.session != principal.auth_session_ref:
                            raise problem("conflict")
                        goal = anchor.monthly_goal.revise(principal.auth_session_ref)
                    reply = Reply(activity_time.unavailable(q.language == "it"))
                else:
                    limited = True
                if goal and recorded_month:
                    summary_excluded = True
                    if goal.windows or recorded_month < day.replace(day=1):
                        projected = await monthly_goal.project(
                            db,
                            view,
                            idle,
                            turn,
                            recorded_month,
                            goal,
                            now,
                            q.language == "it",
                            access=grant,
                        )
                        goal = goal.model_copy(update={"pending": projected.prompt})
        elif fact:
            async with private_read(db, view, idle, turn, fact.operation) as access:
                if fact.selection and offered_times:
                    if not parent or parent.turn_ref != c.head_ref:
                        raise problem("conflict")
                    await db.refresh(parent, ["presentation_state"])
                    if (
                        presentation.stored(parent.presentation_state).activity_time
                        != offered_times
                    ):
                        raise problem("conflict")
                    activity_scope = await activity_time.select_option(
                        db, view, offered_times, fact.selection
                    )
                    if not activity_scope:
                        activity_scope = offered_times
                elif fact.operation is ReadOperation.SESSIONS and fact.title and fact.day:
                    activity_scope = await activity_time.resolve(
                        db, view, fact.day, fact.title, routine=fact.routine
                    )
                if activity_scope:
                    # Only persist a fallback. The authorized window projects the fresh answer.
                    reply = Reply(activity_time.unavailable(q.language == "it"))
                elif fact.operation is ReadOperation.SESSIONS and fact.title and fact.day:
                    reply = Reply(activity_time.clarification(q.language == "it"))
                elif (
                    fact.operation is ReadOperation.SESSIONS
                    and fact.day
                    and not (fact.title or fact.selection or fact.historical)
                ):
                    recorded_month = fact.day
                    reply = Reply(activity_time.unavailable(q.language == "it"))
                else:
                    reply = Reply(
                        await facts.answer(
                            db, view, fact, q.language == "it", now, work=turn, access=access
                        )
                    )
        elif reading:
            if parent and parent.timeline_day:
                kind = reading.kind
                if kind == "follow":
                    # Preserve the question, never the old answer. Do not silently
                    # broaden availability or sessions into a list of private titles.
                    for ancestor in await path(db, c.chat_ref, parent.turn_ref, limit=12):
                        if not ancestor.timeline_day or ancestor.status != "completed":
                            break
                        previous = parse_ask(
                            ancestor.question, day, ancestor.timeline_day, prior_kind="follow"
                        )
                        if not previous:
                            break
                        if previous.kind != "follow":
                            kind = previous.kind
                            break
                reading = (
                    parse_ask(q.question, day, parent.timeline_day, prior_kind=kind) or reading
                )
            if reading.kind == "follow":
                reading = replace(reading, day=None)
            async with private_read(db, view, idle, turn, reading.operation) as access:
                answer, resolved_day = await ask_day(
                    db, view, reading, access, now, q.language == "it", identity.effective_zone_id
                )
                reply = Reply(answer)
        else:
            if writing or requested in {
                Operation.CONTROL,
                Operation.PREFERENCE,
                Operation.CORRECT,
                Operation.SAVE,
            }:
                await require_interactive(db, view, idle, lock=True)
            action = (
                None
                if pair or detail
                else await actions.handle(
                    db,
                    view,
                    q.model_copy(update={"question": agenda_only}) if agenda_only else q,
                    parent,
                    now,
                    c.revision + int(c.head_ref is not None),
                    turn,
                    basis,
                    intake=intake,
                    idle=idle,
                    notices_available=notices_available,
                    shown=shown,
                    confirmed_option=confirmation,
                )
            )
            if action:
                reply = action.reply
                ticket = action.ticket
                if ticket and requested is Operation.SIMULATE:
                    raise problem("conflict")
            elif (
                exclude_from_memory
                and agenda_only is None
                and requested not in {Operation.CONTROL, Operation.READ}
            ):
                # No preference handler or secondary extraction from this source.
                if requested in {Operation.PREFERENCE, Operation.CORRECT, Operation.SAVE}:
                    reply = Reply("")
                    route = "silent"
            elif agenda_only is not None:
                # A local veto cannot fall through to a personal write or a model.
                raise problem("conflict")
            else:
                memory = (
                    q.model_copy(update={"question": pair.memory if pair else detail})
                    if pair or detail
                    else q
                )
                try:
                    claim_source = prepare_intake(
                        memory.question,
                        request=q.request,
                        owner=account,
                        branch=c.chat_ref,
                        revision=c.revision,
                        accepted=now,
                        zone=view.effective_zone_id,
                        locale=q.language,
                        external=bool(q.source or q.quote or q.excerpt),
                    )
                    linked_preview = None
                    shared = None
                    if isinstance(pair, Pair) and pair.shared_activity:
                        linked_preview = await _agenda_preview(
                            db, view, q, parent, now, c, turn, pair, idle
                        )
                        move = linked_preview.ticket
                        preview_target = None
                        if move is not None:
                            if not isinstance(move, actions.Ticket) or not move.source:
                                raise problem("conflict")
                            preview_target = move.source.activity
                        shared = preferences.SharedActivity(pair.request, preview_target)
                    reply = await preference(
                        db,
                        view,
                        memory,
                        parent,
                        now,
                        owner,
                        basis,
                        claim_source,
                        shared=shared,
                    )
                except MemoryConflictError as exc:
                    raise problem("conflict") from exc
                if pair:
                    if not reply:
                        raise problem("conflict")
                    preview = linked_preview or await _agenda_preview(
                        db, view, q, parent, now, c, turn, pair, idle
                    )
                    if reply.revision and isinstance(preview.ticket, actions.Ticket):
                        # One live confirmation at a time. Discard the calendar
                        # ticket and re-evaluate the original request afterwards.
                        deferred_agenda = True
                        it = q.language == "it"
                        info = actions.describe(preview.ticket, it)
                        note = (
                            "L\u2019agenda è invariata. Ora decidi solo sulla preferenza. Poi ti mostrerò l\u2019anteprima per l\u2019agenda."
                            if it
                            else "Your calendar is unchanged. Decide only on the preference now. I\u2019ll show the calendar preview next."
                        )
                        reply = replace(reply, text=f"{info}\n\n{note}\n\n{reply.text}")
                    else:
                        ticket = preview.ticket
                        first, second = (
                            (preview.reply, reply) if reply.revision else (reply, preview.reply)
                        )
                        reply = replace(reply, text=f"{first.text}\n\n{second.text}")
                elif (
                    reply
                    and parent
                    and parent.proposal_revision
                    and parent.read_zone == view.effective_zone_id
                    and parent.model == "boundary"
                    and not parent.timeline_action
                    and not (parent.source_ref or parent.quote_ref or parent.quotation)
                    and requested in {Operation.CONTROL, Operation.SAVE}
                    and preferences.decision_on_proposal(q.question)
                    and direct(claim_source)
                    and basis.permits(requested, parent)
                ):
                    await db.refresh(parent, ["presentation_state"])
                    if presentation.stored(parent.presentation_state).deferred_agenda:
                        deferred = paired(parent.question, parent.created_at, parent.read_zone)
                        if deferred and deferred.request.day >= day:
                            preview = await _agenda_preview(
                                db, view, q, parent, now, c, turn, deferred, idle
                            )
                            ticket = preview.ticket
                            reply = Reply(f"{reply.text}\n\n{preview.reply.text}")
                        else:
                            reply = Reply(
                                reply.text
                                + (
                                    "\n\nRipeti la richiesta per l\u2019agenda."
                                    if q.language == "it"
                                    else "\n\nRepeat the calendar request."
                                )
                            )
            if writing and not reply:
                reply = Reply(
                    "Nessuna proposta attiva. Nessuna modifica."
                    if q.language == "it"
                    else "No active proposal. No changes."
                )
        if reply and not reading:
            await require_interactive(db, view, idle, lock=True)
    if view and route == "dialogue" and not reply and incomplete_change(q.question):
        reply = Reply(
            "Nessuna modifica. Indica tipo, titolo, giorno e operazione. Per una ricorrenza specifica se intendi la singola occorrenza o la serie. Per le altre opzioni usa l'editor della Timeline."
            if q.language == "it"
            else "No changes. Specify the type, title, day and action. For recurring items choose a single occurrence or the series. Use the Timeline editor for other options."
        )
    frame = (
        extraction(q.question, day)
        if view and route == "dialogue" and allow_title and gateway.enabled() and not reply
        else None
    )
    title_destination = gateway.qualified(CalendarProfile.TITLE, q.language) if frame else None
    historical = None
    if route == "availability" and view and intake and not q.source and not q.quote:
        if availability_source and (
            not parent
            or parent.turn_ref != c.head_ref
            or await availability.pending_input(db, parent, intake, c.revision, watch_cadence)
            != availability_source
        ):
            raise problem("conflict")
        message, historical = await availability.answer(
            db, view, idle, turn, intake, cadence=watch_cadence, previous=availability_source
        )
        historical = historical.bind(c.chat_ref, turn, q.request)
        reply = Reply(message)
    elif (
        view
        and not reply
        and not title_destination
        and (
            frame is not None
            or (route == "dialogue" and incomplete(q.question))
            or (route == "clarify" and local_schedule_gap)
        )
    ):
        reply = Reply(
            "Con questi dati non posso preparare la modifica. Indica una sola attività da spostare o un'attività o evento da creare, titolo, giorno e ora. Per creare serve anche la durata."
            if q.language == "it"
            else "Please specify one activity to move or one activity or event to create, its title, date and time. Include a duration for new entries."
        )
    elif limited:
        reply = Reply(
            "Con questi dati non posso eseguire la richiesta."
            if q.language == "it"
            else "I can't execute that request as written."
        )
    plan: Plan | Resolution | None
    if route == "silent":
        # A local control is complete without publishing an assistant response.
        plan = None
    elif reply:
        plan = Resolution("native", reply.text)
    elif admission or frame:
        # Never route a masked payload through dialogue or its model selector.
        if admission:
            payload, destination = admission.payload, admission.destination
        else:
            if not frame or not title_destination:
                raise problem("conflict")
            payload, destination = frame.payload(), title_destination
        plan = prepare(
            q.model_copy(update={"question": payload}),
            [],
            account,
            turn,
            now + timedelta(seconds=55),
            extracting=True,
            destination=destination,
        )
    elif candidate is not None:
        if snapshot is not None and (c.chat_ref, c.revision) != (
            snapshot.chat_ref,
            snapshot.revision,
        ):
            raise problem("conflict")
        plan = prepare(q, candidate, account, turn, now + timedelta(seconds=55))
        if view and (candidate.lists or isinstance(plan, ListQuestion)):
            async with private_read(db, view, idle, turn, ReadOperation.HISTORY):
                if not await unchanged(db, c.chat_ref, (), candidate.cut):
                    raise problem("conflict")
    else:
        history = await context(db, c.chat_ref, q, owner=account, work_id=turn)
        plan = prepare(q, history, account, turn, now + timedelta(seconds=55))
    cost = 0
    allocation = None
    dispatch_access = None
    if isinstance(plan, Plan):
        if requested is not Operation.DIALOGUE:
            raise problem("conflict")
        if not gateway.available():
            raise problem("disabled", 503)
        if view:
            dispatch_access = await require_interactive(db, view, idle, lock=True)
        cost = plan.maximum
        if not budget_locked:
            raise problem("budget", 429)
        allocation = await quota.allocate(db, account, plan.admission.profiles[0])
        if allocation is None:
            raise problem("budget", 429)
        running_count = await db.scalar(
            select(func.count())
            .select_from(Turn)
            .join(Conversation)
            .where(Conversation.account_ref == account, Turn.status == "running")
        )
        if running_count and running_count >= 2:
            raise problem("busy", 429)
    if route != "interpret" and not isinstance(plan, Plan):
        checkpoint(
            Checkpoint.REVISE
            if month_change or requested is Operation.REVISE
            else Checkpoint.DIRECT,
            parts=len(intake.segments) if intake else None,
            reserved_nano=0,
        )
    period_review = None
    if (
        owner
        and not exclude_from_memory
        and position is not None
        and q.presentation_ref
        and parent
        and parent.timeline_action
        and isinstance(ticket, Bundle)
        and ticket.state == "applied"
        and ticket.applied_turn == turn
        and ticket.steps
    ):
        offered = actions.saved_action(parent.timeline_action)
        step = ticket.steps[0]
        if (
            isinstance(offered, week.Proposal)
            and offered.equivalent
            and step.change.kind == "move"
            and step.subject
            and await week.permits_learning(db, parent, offered)
            and await period_choices.enabled(db, owner)
        ):
            period_review = step.subject
    display = presentation.Record(
        activity_time=activity_scope,
        recorded_month=recorded_month,
        monthly_goal=goal,
        weekly_goal=weekly_state,
        period_review=period_review,
        inference=reply.inference if reply else None,
        reply_to=q.presentation_ref,
        summary_key=summary_key,
        summary_excluded=summary_excluded,
        memory_boundary="next" if protect_next else "excluded" if exclude_from_memory else None,
        deferred_agenda=deferred_agenda,
        series_question=principal.auth_session_ref if series and series.ambiguous else None,
        series_detail=await detail_stamp(
            db, view.self_person_ref, principal.auth_session_ref, minutes=reply.ask_minutes
        )
        if view
        and reply
        and not pair
        and (
            reply.ask_minutes
            or (reply.clarify_series and (not previous_detail or len(previous_detail[1]) < 2))
        )
        else None,
        series_preference=series_stamp,
        slot_proof=reply.slot_proof if reply else None,
        preference_proof=reply.preference_proof if reply else None,
        reason_for=reason_for,
        quantity_basis=quantity_basis,
        quantity_reply=quantity_reply,
        habit_basis=habit_basis,
        daily_generation=daily_generation,
        lists=plan.lists if isinstance(plan, ListQuestion) and view else None,
    )
    row = Turn(
        turn_ref=turn,
        request_language=q.language,
        expected_head=q.head,
        view_zone_id=q.view_zone_id,
        read_zone=view.effective_zone_id if view and reply else None,
        availability_receipt=historical.model_dump_json() if historical else None,
        timeline_day=resolved_day,
        presentation_state=(
            display.model_dump_json()
            if display.reply_to
            or display.activity_time
            or display.weekly_goal
            or display.recorded_month
            or display.inference
            or display.lists
            or display.summary_key
            or display.deferred_agenda
            or display.series_detail
            or display.series_question
            or display.series_preference
            or display.slot_proof
            or display.preference_proof
            or display.reason_for
            or display.summary_excluded
            or display.habit_basis
            or display.daily_generation
            else None
        ),
        proposal_activity_ref=reply.proposed if reply else None,
        proposal_revision=reply.revision if reply else None,
        chat_ref=c.chat_ref,
        request_ref=q.request,
        parent_ref=q.parent,
        question=q.question,
        source_ref=q.source,
        quote_ref=q.quote,
        quotation=q.excerpt,
        created_at=now,
        status="running",
        model=plan.model if isinstance(plan, Plan) else "boundary",
        reserved=cost,
        charge=cost,
        quota_revision=allocation.revision if allocation else None,
        quota_at=allocation.at if allocation else None,
        quota_ceiling=allocation.ceiling if allocation else None,
        quota_tokens=allocation.tokens if allocation else None,
        quota_tariff=allocation.tariff if allocation else None,
    )
    if c.head_ref is not None:
        if view and (not parent or parent.turn_ref != c.head_ref or parent.timeline_action):
            await presentation_retention.supersede(
                db, c, selected=q.presentation_ref if period_review else None
            )
        c.revision += 1
    c.head_ref = row.turn_ref
    c.updated_at = now
    db.add(row)
    job = None
    if isinstance(plan, Plan):
        job = Job(
            principal,
            plan,
            idle,
            basis,
            plan.access,
            dispatch_access,
            fingerprint(row, current=True),
            (view, frame) if view and frame else None,
            admission.pending if admission else None,
        )
    else:
        if plan is not None and not plan.text:
            raise problem("disabled", 503)
        row.answer = plan.text if plan is not None else ""
        row.status = "completed"
        row.finished_at = now
        if (
            parent
            and reply
            and view
            and isinstance(ticket, Bundle)
            and ticket.state == "applied"
            and ticket.applied_turn == turn
            and len(ticket.steps) == 1
            and ticket.steps[0].change.kind == "routine"
        ):
            # The personal owner independently matches this provisional receipt
            # inside the same transaction. Bind the final answer after settlement.
            row.timeline_action = ticket.model_dump_json()
            reply, ticket = await series_preference.settle(
                db, view, q, parent, now, basis, ticket, reply, idle
            )
            row.answer = reply.text
        row.timeline_action = actions.serialize(row, ticket)
        if save_declaration:
            if not view or not intake or exclude_from_memory or not reply:
                raise problem("conflict")
            try:
                await register_declaration(
                    db,
                    view,
                    row,
                    now,
                    contributions.Chat(turn, intake),
                    preference=reply.declaration,
                )
            except MemoryConflictError as exc:
                raise problem("conflict") from exc
        elif reply and reply.declaration is not None:
            if exclude_from_memory:
                raise problem("conflict")
            if not view or not intake or q.quote or q.source or q.excerpt or q.parent != q.head:
                raise problem("conflict")
            # Bind provenance to the completed user turn in this same transaction.
            # The owner re-parses the stored request, including a separate agenda clause.
            await db.flush()
            try:
                await apply_memory(
                    db,
                    view,
                    reply.declaration,
                    now,
                    proposal=DirectPreference(intake, turn, additional=reply.additional),
                )
            except MemoryConflictError as exc:
                raise problem("conflict") from exc
        if period_review and owner and q.presentation_ref:
            await db.flush()
            period_work.enqueue(db, owner, row, q.presentation_ref)
    return ChatReceipt(
        id=q.id, turn=turn, state=row.status, timeline_changed=actions.changed(ticket)
    ), job


async def active(factory: Factory, job: Job) -> bool:
    async with factory.begin() as db:
        return await db.scalar(
            select(Turn.status).where(Turn.turn_ref == job.turn)
        ) == "running" and await authorized(db, job)


async def execute(ledger: Ledger) -> Answer:
    plan = ledger.job.plan
    dialogue = gateway.dialogue(
        plan.admission,
        plan.access,
        plan.question,
        plan.quoted,
        plan.selection.routing,
        ledger.job.extraction is not None or ledger.job.interpretation is not None,
        ledger.claim,
        ledger.settle,
        measure_transport=ledger.measure_transport,
    )
    signal = ModelCancellationSignal()
    task = asyncio.create_task(dialogue.run_projected(plan.turn, plan.history, signal))
    try:
        while not task.done():
            done, _ = await asyncio.wait({task}, timeout=1)
            if not done and not await active(ledger.factory, ledger.job):
                signal.cancel()
                break
        return await task
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


async def complete(factory: Factory, job: Job, *, review: bool = False) -> AnswerProof | None:
    # A misdirected worker has no authority even to stop the original turn.
    if job.owner.account_ref != job.plan.turn.scope.account:
        return None
    started = monotonic()
    ledger = Ledger(factory, job)
    answer = Answer("cancelled")
    if await active(factory, job):
        answer = await execute(ledger)
    async with factory.begin() as db:
        c, row = await locked_turn(db, job)
        entries = await attempts(db, row)
        # Another worker owns this turn. Never overwrite its receipt or publish twice.
        if (
            [a.attempt_ref for a in entries] != ledger.claimed
            or row.finished_at
            or row.status != "running"
        ):
            if not entries:
                aggregate(row, entries)
            return None
        aggregate(row, entries)
        if c.deleted or c.head_ref != job.turn:
            checkpoint(Checkpoint.SUPERSEDED)
            return None
        row.latency_ms = round((monotonic() - started) * 1000)
        row.finished_at = datetime.now(UTC)
        c.revision += 1
        if (
            ledger.stale
            or not job.matches(row)
            or not await authorized(db, job)
            or not job.plan.verified()
            or not await unchanged(db, c.chat_ref, job.plan.stamps, job.plan.cut)
            or answer.reason in {"cancelled", "access_changed"}
        ):
            record(Signal.STOPPED)
            if job.interpretation:
                record(Signal.P2_STALE)
            row.status = "stopped"
        elif any(a.outcome in {"unknown", "dispatching", "conflict"} for a in entries):
            if job.interpretation:
                record(Signal.P2_UNAVAILABLE)
            row.status = "unknown"
        elif (
            answer.text
            and answer.reason == "published"
            and not credential_material(answer.text)
            and entries
            and entries[-1].outcome == "completed"
            and entries[-1].attempt_ref == answer.attempt
            and ledger.publishable(answer.attempt)
            and row.finished_at < job.plan.access.expires
        ):
            row.status = "completed"
            row.answer = (
                answer.text
                if not job.interpretation
                else interpretation.fallback(row.request_language or "it")
            )
            if job.interpretation:
                row.read_zone = job.interpretation.ctx.effective_zone_id
                # Flush the settled receipt before the owner validates provenance.
                # A rejected projection cannot roll back usage or leak raw output.
                await db.flush()
                try:
                    async with db.begin_nested():
                        reconciled = await job.interpretation.publish(
                            db,
                            c,
                            row,
                            job.basis,
                            job.idle,
                            entries[-1].attempt_ref,
                            ledger.interpretation_view,
                            job.plan.turn.text,
                            answer.text,
                        )
                        if reconciled:
                            await db.flush()
                            # The owner may advance its own revision. Recheck the
                            # exclusive publication deadline, not the pre-write snapshot.
                            if not ledger.publishable(answer.attempt):
                                raise interpretation.StaleInterpretationError
                except interpretation.StaleInterpretationError:
                    record(Signal.P2_STALE)
                    row.status = "stopped"
                    row.answer = None
                    row.read_zone = None
                except ProposalError:
                    record(Signal.P2_INVALID)
                except ValueError, MemoryConflictError, ProblemError, SQLAlchemyError:
                    record(Signal.P2_CONFLICT)
                else:
                    record(Signal.P2_MATCH if reconciled else Signal.P2_STALE)
            elif job.extraction:
                ctx, frame = job.extraction
                # Job.matches re-established the complete original frame under the lock.
                interpreted = frame.resolve(answer.text)
                # The provider has no operation ID, approval or direct execution path.
                # Preserve actual provider identity and costs in the attempt ledger.
                row.read_zone = ctx.effective_zone_id
                row.answer = (
                    "Indica tipo, titolo, giorno, orario e durata in una sola richiesta. Nessuna modifica."
                    if row.request_language == "it"
                    else "Specify type, title, day, time and duration in one request. No changes."
                )
                if interpreted and ctx.principal == job.owner:
                    request = ChatSend(
                        id=c.client_ref,
                        request=row.request_ref,
                        question=row.question,
                        language="it" if row.request_language == "it" else "en",
                        parent=row.parent_ref,
                        head=row.expected_head,
                    )
                    result = await actions.handle(
                        db,
                        ctx,
                        request,
                        None,
                        row.finished_at,
                        c.revision,
                        row.turn_ref,
                        replace(job.basis, operation=Operation.PROPOSE),
                        interpreted,
                    )
                    if result:
                        row.answer = result.reply.text
                        row.timeline_action = actions.serialize(row, result.ticket)
            elif review:
                return ledger.publication_proof(row, entries[-1])
        elif (
            job.interpretation
            and entries
            and entries[-1].outcome in {"invalid", "incomplete", "refused"}
        ):
            record(
                {
                    "refused": Signal.P2_REFUSED,
                    "incomplete": Signal.P2_INCOMPLETE,
                    "invalid": Signal.P2_MALFORMED,
                }[entries[-1].outcome]
            )
            row.status = "refused" if entries[-1].outcome == "refused" else "failed"
        elif (entries and entries[-1].outcome == "refused") or answer.reason in {
            "refused",
            "verification_failed",
            "repair_required",
        }:
            row.status = "refused"
        else:
            row.status = "failed"
    return None
