"""One materialized routine instance. Only the server's reviewed proposal is executable."""

from datetime import datetime
from hashlib import sha256
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application import mandate as auth
from dante.modules.intelligence.application.turn_graph import Intake
from dante.modules.intelligence.application.turn_policy import (
    InstanceRequest,
    Occurrence,
    Scope,
    partition,
)
from dante.modules.temporal import availability, personal_plan
from dante.modules.temporal.application import TimelineNamedZoneLocalActivityItem
from dante.modules.temporal.occurrence import CalendarCoordinate, OccurrenceApplication
from dante.modules.temporal.placement_read import HistoricalPlacementSession
from dante.modules.temporal.recurrence import CalendarRecurrence, RecurrenceApplication
from dante.modules.temporal.routine_occurrence_policy import RoutineOccurrencePolicyApplication
from dante.platform.database.mappings.chat import ChatConversationRow, ChatTurnRow
from dante.platform.time import resolve_local_time
from dante.platform.titles import title_key

from . import move_receipt
from .access import require_interactive
from .change_basis import Bundle, require, unique
from .origin import CommandBasis, Operation, TurnAction
from .timeline_checks import validate_clock, window


class ActiveSessionError(personal_plan.ProtectedPlanError):
    """The owner has started recording this activity or its occurrence."""


class PreviousSlotOccupiedError(personal_plan.ProtectedPlanError):
    """The original placement is no longer available for a return move."""


class Applied(TurnAction):
    model_config = ConfigDict(frozen=True, extra="forbid")
    state: Literal["applied"] = "applied"
    placement: UUID
    operation: str
    creations: Bundle | None = None


class Offer(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    state: Literal["pending"] = "pending"
    method: Literal["materialized-envelope/v1", "materialized-envelope/v2"]
    owner: UUID
    actor: UUID
    session: UUID
    conversation: UUID
    proposal: UUID
    revision: int = Field(strict=True, ge=1)
    zone: str
    title: str
    source: personal_plan.Source
    routine: UUID
    rule: UUID
    start: datetime
    end: datetime
    proof: str = Field(pattern=r"^[a-f0-9]{64}$")
    notify: StrictBool
    # Leave historical bytes untouched. Receipts bind the reviewed representation.
    scope: Literal["single"] | None = Field(default=None, exclude_if=lambda value: value is None)
    require_free: StrictBool | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def check_envelope(self) -> Self:
        if not self.source.occurrence or not self.source.occurrence.int:
            raise ValueError("unresolved_occurrence")
        if self.method == "materialized-envelope/v1":
            if {"scope", "require_free"} & self.model_fields_set:
                raise ValueError("unexpected_move_conditions")
        elif self.scope != "single" or self.require_free is not True:
            raise ValueError("unsupported_move_conditions")
        return self

    def for_reader(self, version: int) -> Self:
        """Compare meaning only. Never replace the accepted wire form in storage."""
        if type(version) is not int or version not in (1, 2):
            raise ValueError("unknown_move_reader")
        if version == 1:
            if self.method != "materialized-envelope/v1":
                raise ValueError("lossy_move_downgrade")
            return self
        if self.method == "materialized-envelope/v2":
            return self
        # The v1 producer checks one materialized instance and a free interval.
        return self.model_copy(
            update={"method": "materialized-envelope/v2", "scope": "single", "require_free": True}
        )

    def consequences(self) -> auth.ChangeSet:
        recipient = self.owner, self.actor
        scope = auth.Scope(
            *recipient,
            self.conversation,
            self.proposal,
            self.revision,
            self.session,
            auth.Level.EXACT,
        )
        effects = [auth.Consequence(auth.Right.MOVE, self.source.schedule, recipient)]
        if self.notify:
            effects.append(
                auth.Consequence(
                    auth.Right.REQUEST_RECEIPT, self.source.schedule, recipient, auth.Right.MOVE
                )
            )
        return auth.ChangeSet(scope, tuple(effects))


def _occupied(source: personal_plan.Source, zone: str) -> availability.Window:
    return availability.Window(
        resolve_local_time(source.start, zone), resolve_local_time(source.end, zone)
    )


async def _snapshot(
    db: AsyncSession, ctx: DanteContext, title: str, start: datetime, now: datetime
) -> tuple[personal_plan.Source, UUID, UUID, str, tuple[availability.Occupation, ...]]:
    if start.tzinfo is not None or start.second or start.microsecond:
        raise personal_plan.ProtectedPlanError
    day = start.date()
    proof = await availability.personal_day(db, ctx, day)
    if not proof:
        raise personal_plan.ProtectedPlanError
    row = unique(
        [
            x
            for x in await window(db, ctx, day)
            if hasattr(x, "activity_ref") and title_key(x.title) == title_key(title)
        ]
    )
    if not isinstance(row, TimelineNamedZoneLocalActivityItem) or row.title != title:
        raise personal_plan.ProtectedPlanError
    placed = unique([x for x in proof.occupied if x.schedule == row.schedule_ref])
    if not placed.occurrence:
        raise personal_plan.ProtectedPlanError
    if await db.scalar(
        text("""SELECT EXISTS(
        SELECT FROM dante.list_self_subject_sessions(:actor,:activity) WHERE ended_at IS NULL
        UNION ALL SELECT FROM dante.list_self_subject_sessions(:actor,:occurrence) WHERE ended_at IS NULL)"""),
        {
            "actor": ctx.self_person_ref,
            "activity": row.activity_ref,
            "occurrence": placed.occurrence,
        },
    ):
        raise ActiveSessionError
    source = await personal_plan.inspect_source(
        db, ctx, row.activity_ref, title, occurrence=placed.occurrence
    )
    zone = ctx.effective_zone_id
    actor = ctx.self_person_ref
    validate_clock(source.start, source.end, zone, now)
    require(
        source.start.date() == day
        and placed.interval == _occupied(source, zone)
        and source.state == placed.state == row.placement_material_state_ref
        and placed.origin == placed.destination == zone
    )
    others = tuple(x for x in proof.occupied if x.schedule != source.schedule)
    require(all(x.occurrence != placed.occurrence for x in others))
    factory = async_sessionmaker(await db.connection(), join_transaction_mode="create_savepoint")
    instance = await OccurrenceApplication(factory).get(
        self_person_ref=actor, occurrence_ref=placed.occurrence
    )
    coord = instance.coordinate
    routine = instance.source_native_ref
    rule = await RecurrenceApplication(factory).get(
        owner="routine", self_person_ref=actor, owner_ref=routine
    )
    policy = await RoutineOccurrencePolicyApplication(factory).get(
        self_person_ref=actor, routine_ref=routine
    )
    if (
        instance.skipped
        or instance.origin_code != "recurrence_generated"
        or not isinstance(coord, CalendarCoordinate)
        or coord.generated_date != day
        or coord.clock_basis_code != "named_zone"
        or coord.zone_id != zone
        or not rule
        or not isinstance(rule.recurrence, CalendarRecurrence)
        or rule.material_state_ref != instance.governing_recurrence_state_ref
        or not policy
        or policy.reminder_lead_minutes is not None
        or policy.duration_minutes * 60 != (source.end - source.start).total_seconds()
    ):
        raise personal_plan.ProtectedPlanError
    stamp = sha256(repr((proof, instance, rule, policy)).encode()).hexdigest()
    return source, routine, rule.material_state_ref, stamp, others


async def preview(
    db: AsyncSession,
    ctx: DanteContext,
    *,
    title: str,
    start: datetime,
    now: datetime,
    conversation: UUID,
    proposal: UUID,
    revision: int,
    notify: bool,
) -> Offer:
    plan, _ = await _checked_preview(
        db,
        ctx,
        title=title,
        start=start,
        now=now,
        conversation=conversation,
        proposal=proposal,
        revision=revision,
        notify=notify,
    )
    return plan


async def _checked_preview(
    db: AsyncSession,
    ctx: DanteContext,
    *,
    title: str,
    start: datetime,
    now: datetime,
    conversation: UUID,
    proposal: UUID,
    revision: int,
    notify: bool,
    previous: tuple[Offer, UUID] | None = None,
) -> tuple[Offer, tuple[availability.Occupation, ...]]:
    require(not isinstance(db, HistoricalPlacementSession))
    source, routine, rule, stamp, others = await _snapshot(db, ctx, title, start, now)
    end = start + (source.end - source.start)
    require(source.start != start)
    zone = ctx.effective_zone_id
    validate_clock(start, end, zone, now)
    a, b = resolve_local_time(start, zone), resolve_local_time(end, zone)
    if previous:
        prior, placement = previous
        require(
            source.activity == prior.source.activity
            and source.schedule == prior.source.schedule
            and source.occurrence == prior.source.occurrence
            and source.state == placement
            and (source.start, source.end) == (prior.start, prior.end)
            and (start, end) == (prior.source.start, prior.source.end)
            and (routine, rule) == (prior.routine, prior.rule)
        )
    if any(a < x.interval.end and b > x.interval.start for x in others):
        if previous:
            raise PreviousSlotOccupiedError
        raise personal_plan.ProtectedPlanError
    await personal_plan.preflight(db, ctx, source, start, end, proposal)
    return Offer(
        method="materialized-envelope/v1",
        owner=ctx.principal.account_ref,
        actor=ctx.self_person_ref,
        session=ctx.principal.auth_session_ref,
        zone=zone,
        conversation=conversation,
        proposal=proposal,
        revision=revision,
        title=title,
        source=source,
        routine=routine,
        rule=rule,
        start=start,
        end=end,
        notify=notify,
        proof=stamp,
    ), others


async def from_intake(
    db: AsyncSession, ctx: DanteContext, turn: Intake, request: InstanceRequest, proposal: UUID
) -> Offer:
    require(turn.owner == ctx.principal.account_ref and turn.zone == ctx.effective_zone_id)
    plan = await preview(
        db,
        ctx,
        title=request.title,
        start=request.start,
        now=turn.accepted,
        proposal=proposal,
        revision=turn.revision,
        conversation=turn.branch,
        notify=request.notify,
    )
    if not plan.source.occurrence:
        raise personal_plan.ProtectedPlanError
    bounds = _occupied(plan.source, plan.zone)
    target = Occurrence(
        request.label,
        plan.source.occurrence,
        plan.source.state,
        plan.rule,
        bounds.start,
        bounds.end,
    )
    verified = partition(turn, Scope(own_calendar=True, occurrences=(target,)))
    require(
        verified.preview
        and verified.preview.matches(
            target,
            resolve_local_time(plan.start, plan.zone),
            resolve_local_time(plan.end, plan.zone),
        )
    )
    return plan


async def accept(
    db: AsyncSession,
    ctx: DanteContext,
    *,
    basis: CommandBasis,
    parent: ChatTurnRow,
    idle: int,
    client: UUID,
) -> move_receipt.Evidence:
    """Called under the conversation lock, after an explicit acceptance gesture."""
    require(db.in_transaction() and basis.permits(Operation.ACCEPT, parent))
    if not parent.timeline_action:
        raise personal_plan.ProtectedPlanError
    plan = Offer.model_validate_json(parent.timeline_action)
    return await apply_reviewed(db, ctx, plan, basis=basis, parent=parent, idle=idle, client=client)


async def apply_reviewed(
    db: AsyncSession,
    ctx: DanteContext,
    plan: Offer,
    *,
    basis: CommandBasis,
    parent: ChatTurnRow,
    idle: int,
    client: UUID,
    choice_index: int | None = None,
) -> move_receipt.Evidence:
    """Consume only a server offer selected by the single or joint command owner."""
    require(not isinstance(db, HistoricalPlacementSession))
    require(db.in_transaction() and basis.permits(Operation.ACCEPT, parent))
    if not parent.timeline_action:
        raise personal_plan.ProtectedPlanError
    # Joint commands bind the immutable set of reviewed choices as well as
    # the selected movement. Their replay belongs to the whole Home turn.
    intent = plan.model_dump_json()
    if choice_index is not None:
        # Import here because a weekly choice embeds this module's Offer.
        from .week import Proposal

        proposal = Proposal.model_validate_json(parent.timeline_action)
        require(
            proposal.matches(parent)
            and type(choice_index) is int
            and 0 <= choice_index < len(proposal.choices)
            and proposal.choices[choice_index].instance == plan
            and not plan.notify
        )
        digest = sha256(parent.timeline_action.encode()).hexdigest()
        intent = f"{digest}:{choice_index}:{intent}"
    else:
        require(Offer.model_validate_json(parent.timeline_action) == plan)
    require(
        (
            plan.owner,
            plan.actor,
            plan.session,
            plan.zone,
            plan.conversation,
            plan.proposal,
            plan.revision,
        )
        == (
            ctx.principal.account_ref,
            ctx.self_person_ref,
            ctx.principal.auth_session_ref,
            ctx.effective_zone_id,
            basis.conversation,
            basis.predecessor,
            basis.revision,
        )
    )
    async with db.begin_nested():
        await require_interactive(db, ctx, idle, lock=True)
        # Serialize duplicate consumers before the first receipt read, including
        # across processes. The public Home admission also owns this row.
        require(
            await db.scalar(
                select(ChatConversationRow.chat_ref)
                .where(
                    ChatConversationRow.account_ref == plan.owner,
                    ChatConversationRow.chat_ref == plan.conversation,
                    ChatConversationRow.client_ref == client,
                    ChatConversationRow.deleted.is_(False),
                )
                .with_for_update()
            )
        )
        await require_interactive(db, ctx, idle, lock=True)
        committed = await move_receipt.lookup(db, ctx, basis.turn, intent)
        if committed:
            require(choice_index is None)
            return committed
        require(
            await db.scalar(
                select(ChatConversationRow.chat_ref)
                .join(ChatTurnRow, ChatTurnRow.chat_ref == ChatConversationRow.chat_ref)
                .where(
                    ChatTurnRow.turn_ref == plan.proposal,
                    ChatTurnRow.status == "completed",
                    ChatTurnRow.timeline_action == parent.timeline_action,
                    ChatConversationRow.account_ref == plan.owner,
                    ChatConversationRow.chat_ref == plan.conversation,
                    ChatConversationRow.head_ref == plan.proposal,
                    ChatConversationRow.revision == plan.revision,
                    ChatConversationRow.deleted.is_(False),
                    ChatConversationRow.archived.is_(False),
                )
                .with_for_update()
            )
        )
        before = await move_receipt.now(db)
        fresh, unaffected = await _checked_preview(
            db,
            ctx,
            title=plan.title,
            start=plan.start,
            now=before,
            conversation=plan.conversation,
            proposal=plan.proposal,
            revision=plan.revision,
            notify=plan.notify,
        )
        # No displayed choice can substitute for the live temporal preflight above.
        rights = {auth.Right.ACCEPT, auth.Right.MOVE}
        if choice_index is None and plan.notify:
            rights.add(auth.Right.REQUEST_RECEIPT)
        limits = (
            resolve_local_time(plan.source.start, plan.zone),
            resolve_local_time(plan.start, plan.zone),
        )
        require(
            auth.decide(
                approved=plan.consequences(),
                current=fresh.consequences(),
                rights=frozenset(rights),
                protected=fresh.for_reader(2) == plan.for_reader(2),
                at=before,
                deadlines=limits,
            )
            is auth.Verdict.ALLOW
        )
        result = await personal_plan.move(
            db, ctx, plan.source, plan.title, plan.start, plan.end, basis.turn
        )
        current, routine, rule, _, others = await _snapshot(
            db, ctx, plan.title, plan.start, await move_receipt.now(db)
        )
        require(
            current == result
            and routine == plan.routine
            and rule == plan.rule
            and others == unaffected
        )
        await require_interactive(db, ctx, idle, lock=True)
        receipt = await move_receipt.record(
            db,
            ctx,
            basis.turn,
            plan.proposal,
            intent,
            plan.source,
            result,
            plan.notify,
        )
        # The receipt INSERT itself can wait. Roll the entire savepoint back if
        # the session or either placement crossed its limit in the meantime.
        await require_interactive(db, ctx, idle, lock=True)
        require(await move_receipt.now(db) < min(limits))
        return receipt


async def inverse_preview(
    db: AsyncSession,
    ctx: DanteContext,
    *,
    basis: CommandBasis,
    parent: ChatTurnRow,
    idle: int,
    client: UUID,
) -> Offer:
    """Reconstruct a single return target from the live branch and the committed effect.

    No authority to move, replay a notice, or invert a compound decision.
    """
    require(not isinstance(db, HistoricalPlacementSession))
    require(db.in_transaction() and basis.permits(Operation.INVERSE, parent))
    await require_interactive(db, ctx, idle)
    if not parent.timeline_action or not parent.parent_ref:
        raise personal_plan.ProtectedPlanError
    action = Applied.model_validate_json(parent.timeline_action)
    require(
        action.creations is None
        and action.matches(parent)
        and action.operation == f"chat:{parent.turn_ref}"
    )
    # Re-bind the client, the current head and the reviewed offer in one read.
    from sqlalchemy.orm import aliased

    offered = aliased(ChatTurnRow)
    raw = await db.scalar(
        select(offered.timeline_action)
        .select_from(ChatConversationRow)
        .join(ChatTurnRow, ChatTurnRow.turn_ref == ChatConversationRow.head_ref)
        .join(offered, offered.turn_ref == ChatTurnRow.parent_ref)
        .where(
            ChatConversationRow.account_ref == ctx.principal.account_ref,
            ChatConversationRow.chat_ref == basis.conversation,
            ChatConversationRow.client_ref == client,
            ChatConversationRow.deleted.is_(False),
            ChatConversationRow.archived.is_(False),
            ChatConversationRow.revision == basis.revision,
            ChatTurnRow.chat_ref == basis.conversation,
            ChatTurnRow.turn_ref == parent.turn_ref,
            ChatTurnRow.status == "completed",
            ChatTurnRow.timeline_action == parent.timeline_action,
            offered.chat_ref == basis.conversation,
            offered.turn_ref == parent.parent_ref,
            offered.status == "completed",
        )
    )
    if not raw:
        raise personal_plan.ProtectedPlanError
    prior = Offer.model_validate_json(raw)
    require(
        prior.owner == ctx.principal.account_ref
        and prior.actor == ctx.self_person_ref
        and prior.session == ctx.principal.auth_session_ref
        and prior.conversation == basis.conversation
        and prior.proposal == parent.parent_ref
        and prior.revision + 1 == basis.revision
        and prior.zone == ctx.effective_zone_id
    )
    committed = await move_receipt.lookup(db, ctx, parent.turn_ref, prior.model_dump_json())
    require(
        committed
        and committed.result == action.placement
        and committed.operation == action.operation
    )
    candidate, _ = await _checked_preview(
        db,
        ctx,
        title=prior.title,
        start=prior.source.start,
        now=await move_receipt.now(db),
        conversation=basis.conversation,
        proposal=basis.turn,
        revision=basis.revision + 1,
        notify=False,
        previous=(prior, action.placement),
    )
    await require_interactive(db, ctx, idle)
    return candidate
