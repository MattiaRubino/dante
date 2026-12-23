"""Private owner. All mutations serialize on the same account context as Home."""

from collections.abc import Sequence
from datetime import datetime
from hashlib import sha256
from uuid import UUID, uuid7

from pydantic import BaseModel
from sqlalchemy import delete, func, insert, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.turn_graph import prepare
from dante.modules.temporal.availability_guard import lock_roots
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import (
    ActivityPreferenceRow as Rule,
)
from dante.platform.database.mappings.chat import (
    ChatConversationRow as Conversation,
)
from dante.platform.database.mappings.chat import (
    ChatTurnRow as Turn,
)
from dante.platform.database.mappings.chat import (
    MemoryReceiptRow as Receipt,
)
from dante.platform.database.mappings.chat import (
    MemorySupportRow as Support,
)

from . import declarations
from .admission import ActivityClaim, ChatApproval
from .rules import MemoryChange, expiry, layers


class MemoryConflictError(Exception):
    """Opaque to the caller. Re-read state before a different decision."""


class MemoryResult(BaseModel):
    applied: UUID
    current: UUID | None
    replay: bool


async def locked(db: AsyncSession, ctx: DanteContext) -> Owner:
    owner = await db.scalar(
        select(Owner)
        .where(
            Owner.account_ref == ctx.principal.account_ref,
            Owner.self_person_ref == ctx.self_person_ref,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not owner:
        raise MemoryConflictError
    return owner


async def _record(
    db: AsyncSession,
    owner: Owner,
    key: UUID,
    intent: str,
    action: str,
    now: datetime,
    chat_result: str | None = None,
) -> UUID:
    owner.memory_generation += 1
    revision = uuid7()
    owner.memory_revision = revision
    entry = insert(Receipt).values(
        account_ref=owner.account_ref,
        self_person_ref=owner.self_person_ref,
        request_ref=key,
        intent=intent,
        action=action,
        generation=owner.memory_generation,
        revision=revision,
        recorded_at=now,
    )
    # Withdrawal during a historical upgrade must not need the new column.
    if chat_result is not None:
        entry = entry.values(chat_result=chat_result)
    await db.execute(entry)
    return revision


async def _verify_proposal(
    db: AsyncSession,
    owner: Owner,
    approval: ChatApproval,
    command: MemoryChange,
    now: datetime,
) -> None:
    """Rebuild the approved patch from the current source, never from assistant output."""
    account, person = owner.account_ref, owner.self_person_ref
    if not approval.matches(account, person, command, now):
        raise MemoryConflictError
    turn = approval.turn
    original = (
        await db.execute(
            select(Turn.question, Turn.request_ref, Turn.created_at, Turn.request_language)
            .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
            .where(
                Conversation.account_ref == account,
                Conversation.chat_ref == turn.branch,
                Conversation.revision == turn.revision,
                Conversation.head_ref == approval.parent,
                Conversation.deleted.is_(False),
                Conversation.archived.is_(False),
                Turn.turn_ref == approval.parent,
                Turn.status == "completed",
                Turn.model == "boundary",
                Turn.source_ref.is_(None),
                Turn.quote_ref.is_(None),
                Turn.quotation.is_(None),
                Turn.timeline_action.is_(None),
                Turn.proposal_revision.is_not(None),
                Turn.proposal_revision == command.expected,
                Turn.proposal_activity_ref == command.target,
                Turn.read_zone == command.zone,
            )
        )
    ).one_or_none()
    if not original or original.request_language not in {"it", "en"}:
        raise MemoryConflictError
    source = prepare(
        original.question,
        request=original.request_ref,
        owner=account,
        branch=turn.branch,
        revision=turn.revision,
        accepted=original.created_at,
        zone=command.zone,
        locale=original.request_language,
    )
    claim = ActivityClaim.from_source(source)
    if not claim or not claim.permits(command):
        raise MemoryConflictError
    # The activity owner lock has already been taken. Check the title again
    # here, including a namesake created since the preview.
    matches = await db.scalars(
        select(Activity.activity_ref)
        .where(
            Activity.self_person_ref == person,
            Activity.retired_at.is_(None),
            func.lower(Activity.title) == func.lower(claim.title),
        )
        .limit(2)
    )
    if list(matches) != [command.target]:
        raise MemoryConflictError


async def apply(
    db: AsyncSession,
    ctx: DanteContext,
    command: MemoryChange,
    now: datetime,
    *,
    proposal: ChatApproval | None = None,
    chat_control: bool = False,
) -> MemoryResult:
    owner = await locked(db, ctx)
    account, person = owner.account_ref, owner.self_person_ref
    if chat_control and (proposal is not None or command.action not in {"PAUSE", "RESUME"}):
        raise MemoryConflictError
    origin = "CHAT" if proposal is not None or chat_control else "SETTINGS"
    payload = command.model_dump(exclude_none=True, mode="json")
    payload["changes"] = sorted(payload["changes"], key=lambda x: (x["weekly"], x["dimension"]))
    digest = sha256(
        repr((origin, proposal.parent if proposal else None, payload)).encode()
    ).hexdigest()
    prior = await db.get(Receipt, (account, person, command.request))
    if prior:
        if prior.intent != digest:
            raise MemoryConflictError
        return MemoryResult(applied=prior.revision, current=owner.memory_revision, replay=True)
    if command.expected != owner.memory_revision or command.zone != ctx.effective_zone_id:
        raise MemoryConflictError
    if command.week_end is not None and command.week_end != expiry(now, command.zone):
        raise MemoryConflictError
    if command.effective_from and command.effective_from > now:
        raise MemoryConflictError
    if owner.memory_paused and any(c.operation == "SET" for c in command.changes):
        raise MemoryConflictError
    target = command.target
    scope = [Rule.account_ref == account, Rule.self_person_ref == person]
    if target:
        await lock_roots(db, person)
        scope.append(Rule.target_ref == target)
        if command.action == "FORGET" and not await db.scalar(
            select(Rule.field_ref).where(*scope).limit(1)
        ):
            raise MemoryConflictError
        if command.action == "EDIT" and not await db.scalar(
            select(Activity.activity_ref).where(
                Activity.activity_ref == target,
                Activity.self_person_ref == person,
                Activity.retired_at.is_(None),
            )
        ):
            raise MemoryConflictError
    if proposal is not None:
        await _verify_proposal(db, owner, proposal, command, now)
    result = None
    if chat_control:
        result = "suspended" if command.action == "PAUSE" else "resumed"
    elif proposal is not None:
        if command.action == "FORGET":
            result = "withdrawn"
        elif command.action == "EDIT" and target:
            current = layers(await selected_rules(db, owner, [target], now), now, now)
            replaced = any(
                (prior_field := current.get((field.weekly, field.dimension))) is not None
                and (
                    prior_field.disposition != field.operation
                    or prior_field.minutes != field.minutes
                    or prior_field.period != field.period
                )
                for field in command.changes
            )
            result = "corrected" if replaced else "adopted"
        else:
            raise MemoryConflictError
    if command.control or command.action == "FORGET_ALL":
        try:
            policy = await declarations.load(db, owner)
            if command.control:
                if command.control.operation == "CORRECT":
                    pointer = next(
                        (x for x in policy.pointers if x.condition == command.control.situation),
                        None,
                    )
                    if not pointer or not await declarations.read_item(db, owner, pointer):
                        raise MemoryConflictError
                policy = declarations.change(policy, command.control, owner.memory_paused is True)
            else:
                policy = policy.model_copy(update={"pointers": ()})
            declarations.store(owner, policy)
        except declarations.InvalidDecisionError as exc:
            raise MemoryConflictError from exc
    revision = await _record(db, owner, command.request, digest, command.action, now, result)
    if command.action in {"SUMMARIES_ON", "SUMMARIES_OFF"}:
        if command.action == "SUMMARIES_ON" and owner.memory_paused:
            raise MemoryConflictError
        owner.chat_summaries = command.action == "SUMMARIES_ON"
    if command.action in {"PAUSE", "RESUME"}:
        owner.memory_paused = command.action == "PAUSE"
    if command.action in {"FORGET", "FORGET_ALL"}:
        # Physical erasure includes prior versions. Dependent supports cascade.
        await db.execute(delete(Rule).where(*scope))
    for op in command.changes:
        if op.operation in {"REMOVE_OVERRIDE", "RETIRE_BASE"}:
            await db.execute(
                delete(Rule).where(*scope, Rule.weekly == op.weekly, Rule.dimension == op.dimension)
            )
            continue
        ref = uuid7()
        db.add(
            Rule(
                account_ref=account,
                self_person_ref=person,
                target_ref=target,
                weekly=op.weekly,
                minutes=op.minutes,
                period=op.period,
                zone_id=command.zone,
                since_at=command.effective_from or now,
                ends_at=command.week_end if op.weekly else None,
                confirmed_at=now,
                revision=revision,
                field_ref=ref,
                dimension=op.dimension,
                disposition=op.operation,
                generation=owner.memory_generation,
                origin=origin,
            )
        )
        if proposal is not None:
            await db.flush()
            db.add(
                Support(
                    account_ref=account,
                    self_person_ref=person,
                    field_ref=ref,
                    turn_ref=proposal.parent,
                    root_ref=proposal.parent,
                    purpose="EXPLAIN_ADOPTION",
                    generation=owner.memory_generation,
                )
            )
    await db.flush()
    return MemoryResult(applied=revision, current=revision, replay=False)


async def record_source(
    db: AsyncSession, owner: Owner, turn: UUID, policy: declarations.Policy, now: datetime
) -> None:
    """The unique admitted turn is replayed by Home before reaching this point."""
    declarations.store(owner, policy)
    await _record(db, owner, turn, sha256(turn.bytes).hexdigest(), "SOURCE", now)
    await db.flush()


async def chat_result(
    db: AsyncSession, account: UUID, person: UUID, turn: UUID
) -> tuple[str, datetime] | None:
    """Only explicit chat receipts. A settings request may reuse a public turn ID."""
    row = (
        await db.execute(
            select(Receipt.chat_result, Receipt.recorded_at, Receipt.action).where(
                Receipt.account_ref == account,
                Receipt.self_person_ref == person,
                Receipt.request_ref == turn,
                or_(Receipt.chat_result.is_not(None), Receipt.action == "SOURCE"),
            )
        )
    ).one_or_none()
    if row is not None and row.action == "SOURCE":
        return "source", row.recorded_at
    if row is None or row.chat_result is None:
        return None
    return row.chat_result, row.recorded_at


async def withdraw_chat(db: AsyncSession, account: UUID, chat: UUID, now: datetime) -> None:
    """Remove pointers to the conversation and copies rooted in it, without removing an adoption."""
    owner = await db.scalar(
        select(Owner)
        .where(Owner.account_ref == account)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not owner:
        return
    # The upgrade fixture also exercises chat deletion before this column exists.
    if await db.scalar(
        text("""SELECT EXISTS (SELECT FROM pg_catalog.pg_attribute
        WHERE attrelid='dante.account_application_context'::regclass
        AND attname='declaration_control' AND NOT attisdropped)""")
    ):
        policy = await declarations.load(db, owner)
        updated = policy.forget_chat(chat)
        if updated != policy:
            declarations.store(owner, updated)
    turns = select(Turn.turn_ref).where(Turn.chat_ref == chat)
    await db.execute(
        delete(Support)
        .where(
            Support.account_ref == account,
            Support.self_person_ref == owner.self_person_ref,
            or_(Support.turn_ref.in_(turns), Support.root_ref.in_(turns)),
        )
        .execution_options(synchronize_session=False)
    )
    # Also invalidate in-flight projections which relied on absence of a source.
    key = uuid7()
    await _record(db, owner, key, sha256(key.bytes).hexdigest(), "WITHDRAW", now)
    await db.flush()


async def selected_rules(
    db: AsyncSession, owner: Owner, refs: Sequence[UUID], known: datetime, *, inspect: bool = False
) -> list[Rule]:
    if not refs or (owner.memory_paused and not inspect):
        return []
    query = (
        select(Rule)
        .join(Activity, Activity.activity_ref == Rule.target_ref)
        .where(
            Rule.account_ref == owner.account_ref,
            Rule.self_person_ref == owner.self_person_ref,
            Activity.self_person_ref == owner.self_person_ref,
            Rule.target_ref.in_(refs),
            Rule.generation <= owner.memory_generation,
            Rule.confirmed_at <= known,
        )
    )
    if not inspect:
        query = query.where(Activity.retired_at.is_(None))
    return list(await db.scalars(query))


async def inventory(
    db: AsyncSession,
    owner: Owner,
    now: datetime,
    *,
    after: UUID | None = None,
    target: UUID | None = None,
    limit: int = 50,
) -> list[tuple[UUID, str, bool]]:
    if not 1 <= limit <= 101:
        raise ValueError("invalid_page")
    query = select(Activity.activity_ref, Activity.title, Activity.retired_at.is_not(None)).where(
        Activity.self_person_ref == owner.self_person_ref,
        select(Rule.field_ref)
        .where(
            Rule.account_ref == owner.account_ref,
            Rule.self_person_ref == owner.self_person_ref,
            Rule.generation <= owner.memory_generation,
            Rule.target_ref == Activity.activity_ref,
            Rule.confirmed_at <= now,
            Rule.since_at <= now,
            or_(Rule.ends_at.is_(None), Rule.ends_at > now),
        )
        .exists(),
    )
    if target:
        query = query.where(Activity.activity_ref == target)
    if after:
        query = query.where(Activity.activity_ref > after)
    return list((await db.execute(query.order_by(Activity.activity_ref).limit(limit))).tuples())
