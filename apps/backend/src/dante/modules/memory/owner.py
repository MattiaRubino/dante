"""Private owner. All mutations serialize on the same account context as Home."""

import hmac
import json
import re
from base64 import urlsafe_b64encode
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
from typing import Literal
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from pydantic import BaseModel
from sqlalchemy import ColumnElement, delete, func, insert, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, undefer

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.preference_language import compatible_reference
from dante.modules.intelligence.application.turn_graph import Intake, accepted_at, prepare
from dante.modules.temporal.availability_guard import lock_roots, read_root
from dante.platform.config.receipts import RECEIPT_KEYS, ReceiptKeys
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import (
    ActivityPreferenceRow as Rule,
)
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import (
    ChatConversationRow as Conversation,
)
from dante.platform.database.mappings.chat import (
    ChatTurnRow as Turn,
)
from dante.platform.database.mappings.chat import MemoryHabitOriginRow as HabitOrigin
from dante.platform.database.mappings.chat import MemoryHabitRow as HabitValue
from dante.platform.database.mappings.chat import (
    MemoryReceiptRow as Receipt,
)
from dante.platform.database.mappings.chat import (
    MemorySupportRow as Support,
)
from dante.platform.database.titles import title_expression

from . import bands, contributions, declarations, habit_store, habits, period_choices, targets
from .admission import (
    ActivityClaim,
    ChatApproval,
    Coordinated,
    DirectPreference,
    Pair,
    PeriodRevision,
    SeriesName,
    SeriesPair,
    SeriesPreference,
    activity_name,
    clarified_declaration,
    detail_answer,
    detail_minutes,
    direct,
    mixed_turn,
    period_revision,
    preference_batch,
    referenced_choice,
    scope_answer,
    series_name,
    series_pair,
    starts_on,
)
from .claims import direct_source
from .rules import Band, MemoryChange, SeriesKind, exclusions, expiry, layers, upcoming


def turn_memory_boundary() -> ColumnElement[str | None]:
    """Server-only limit on the source turn, independent of chat visibility."""
    return func.jsonb_extract_path_text(func.jsonb(Turn.presentation_state), "memory_boundary")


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


async def current_knowledge(db: AsyncSession, owner: Owner, at: datetime) -> bool:
    """A live read cannot precede the generation it observed.

    Do not advance the caller's effective time or expose future fields.
    The unique owner/generation index bounds this check independently of
    history size. Historical reads have their own explicit knowledge cut.
    """
    if owner.memory_generation == 1:
        return True
    return (
        await db.scalar(
            select(Receipt.recorded_at <= at).where(
                Receipt.account_ref == owner.account_ref,
                Receipt.self_person_ref == owner.self_person_ref,
                Receipt.generation == owner.memory_generation,
            )
        )
        is True
    )


async def _record(
    db: AsyncSession,
    owner: Owner,
    key: UUID,
    intent: str,
    action: str,
    now: datetime,
    chat_result: str | None = None,
    *,
    restored: UUID | None = None,
) -> UUID:
    owner.memory_generation += 1
    revision = restored if restored is not None else uuid7()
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


async def previous_preference(
    db: AsyncSession,
    owner: Owner,
    source: Intake,
    parent: UUID | None,
) -> Activity | targets.Series | None:
    """Follow a single live personal adoption on the immediate parent only."""
    if not parent or owner.memory_paused or source.owner != owner.account_ref:
        return None
    choice = referenced_choice(source.text, source=source)
    if not choice:
        return None
    account, person = owner.account_ref, owner.self_person_ref
    # The receipt, original message and remaining support must agree. Neither
    # an assistant answer, a proposed target nor history alone proves adoption.
    fields = list(
        await db.scalars(
            select(Rule)
            .join(
                Receipt,
                (Receipt.account_ref == Rule.account_ref)
                & (Receipt.self_person_ref == Rule.self_person_ref)
                & (Receipt.generation == Rule.generation)
                & (Receipt.revision == Rule.revision),
            )
            .join(Turn, Turn.turn_ref == Receipt.request_ref)
            .join(
                Support,
                (Support.account_ref == Rule.account_ref)
                & (Support.self_person_ref == Rule.self_person_ref)
                & (Support.field_ref == Rule.field_ref)
                & (Support.turn_ref == Turn.turn_ref)
                & (Support.generation == Rule.generation),
            )
            .where(
                Rule.account_ref == account,
                Rule.self_person_ref == person,
                Rule.origin == "CHAT",
                Rule.disposition == "SET",
                Receipt.action == "EDIT",
                Receipt.chat_result.in_(("adopted", "corrected")),
                Turn.chat_ref == source.branch,
                Turn.turn_ref == parent,
                Turn.status == "completed",
                Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
                Turn.read_zone == source.zone,
                Turn.source_ref.is_(None),
                Turn.quote_ref.is_(None),
                Turn.quotation.is_(None),
                Turn.timeline_action.is_(None),
                turn_memory_boundary().is_(None),
                Support.root_ref == parent,
                Support.purpose == "EXPLAIN_ADOPTION",
            )
            .execution_options(populate_existing=True)
        )
    )
    keys = {targets.key(field) for field in fields}
    if len(keys) != 1:
        return None
    key = keys.pop()
    if not compatible_reference(choice.title, key[1]):
        return None
    known = await targets.fields(db, owner, [key], source.accepted)
    active = layers(known, source.accepted, source.accepted)
    if not {v.field_ref for v in fields}.issubset({v.field_ref for v in active.values()}):
        return None
    return await targets.referenced(db, person, key)


async def period_subject(
    db: AsyncSession, owner: Owner, change: PeriodRevision, now: datetime
) -> tuple[UUID, str] | None:
    """An implicit subject is a proposal only. Require exactly one live matching base."""
    matches: list[tuple[UUID, str]]
    if change.title:
        if series_name(change.title):
            return None
        matches = list(
            (
                await db.execute(
                    select(Activity.activity_ref, Activity.title)
                    .where(
                        Activity.self_person_ref == owner.self_person_ref,
                        Activity.retired_at.is_(None),
                        title_expression(Activity.title) == title_expression(change.title),
                    )
                    .limit(2)
                )
            ).tuples()
        )
        if len(matches) != 1:
            return None
    else:
        entries = await inventory(db, owner, now, limit=101)
        if len(entries) > 100:
            return None
        matches = [(ref, title) for ref, title, retired in entries if not retired]
    grouped = targets.by_subject(
        await targets.activity_periods(db, owner, {ref for ref, _ in matches}, now)
    )
    candidates = []
    for ref, title in matches:
        rule = layers(grouped.get((ref, None), []), now, now).get((False, "period"))
        if rule is not None and rule.period == change.previous:
            candidates.append((ref, title))
    return candidates[0] if len(candidates) == 1 else None


async def series_source(
    db: AsyncSession,
    branch: UUID,
    text: str,
    parent: UUID | None,
    at: datetime,
    zone: str,
    session: UUID,
) -> SeriesPair | None:
    """Only a live direct child can disambiguate a previously asked question."""
    choice = scope_answer(text)
    if not choice or not parent:
        return series_pair(text, at, zone)
    row = (
        await db.execute(
            select(Turn.question, Turn.created_at, Turn.presentation_state).where(
                Turn.chat_ref == branch,
                Turn.turn_ref == parent,
                Turn.model == "boundary",
                Turn.read_zone == zone,
                Turn.status == "completed",
                Turn.timeline_action.is_(None),
                Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
                Turn.quote_ref.is_(None),
                Turn.source_ref.is_(None),
                Turn.quotation.is_(None),
            )
        )
    ).one_or_none()
    if not row or json.loads(row.presentation_state or "{}").get("series_question") != str(session):
        return None
    local = ZoneInfo(zone)
    if (
        at < row.created_at
        or row.created_at.astimezone(local).date() != at.astimezone(local).date()
    ):
        return None
    pair = series_pair(row.question, row.created_at, zone)
    if not pair or not pair.ambiguous:
        return None
    if choice == "activity":
        return replace(pair, ambiguous=False)
    return replace(pair, ambiguous=False, series="event" if pair.change.event else "routine")


async def existing_series(
    db: AsyncSession,
    owner: Owner,
    session: UUID,
    source: Intake,
    parent: UUID | None,
    name: SeriesName,
) -> list[targets.Series]:
    """Resolve an explicit title or a direct reference to the just-created series."""
    person = owner.self_person_ref
    if not name.pointing:
        return await targets.matching(db, person, name, source.zone)
    if not parent or name.start or name.invalid or not direct(source):
        return []
    receipt = await db.scalar(
        select(Turn.timeline_action).where(
            Turn.chat_ref == source.branch,
            Turn.turn_ref == parent,
            Turn.model == "boundary",
            Turn.status == "completed",
            Turn.read_zone == source.zone,
            Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
            Turn.source_ref.is_(None),
            Turn.quotation.is_(None),
            Turn.quote_ref.is_(None),
        )
    )
    if not receipt:
        return []
    try:
        bundle = json.loads(receipt)
        (step,) = bundle["steps"]
        change = step["change"]
        if (
            bundle["state"] != "applied"
            or bundle["applied_turn"] != str(parent)
            or bundle["session"] != str(session)
            or bundle["actor"] != str(person)
            or bundle["owner"] != str(owner.account_ref)
            or bundle["zone"] != source.zone
            or change["kind"] != "routine"
        ):
            return []
        kind: SeriesKind = "event" if change["event"] else "routine"
        ref, state = UUID(step["subject"]), UUID(step["recurrence_state"])
        title = change["title"]
    except ValueError, KeyError, TypeError, AttributeError:
        return []
    if (name.kind and name.kind != kind) or not isinstance(title, str):
        return []
    matches = await targets.matching(db, person, SeriesName(title, kind), source.zone, ref=ref)
    return [s for s in matches if s.state == state]


async def detail_stamp(
    db: AsyncSession, person: UUID, session: UUID, *, minutes: bool = False
) -> str:
    return sha256(repr((session, await read_root(db, person), minutes)).encode()).hexdigest()


async def detail_source(
    db: AsyncSession, person: UUID, session: UUID, source: Intake, parent: UUID | None
) -> tuple[str, tuple[str, ...]] | None:
    minutes = detail_minutes(source.text) is not None
    if not parent or not direct(source) or not (minutes or detail_answer(source.text)):
        return None
    previous: UUID | None = parent
    answers: list[str] = []
    # One original question, plus scope, type and start date. Never walk
    # arbitrary history or treat an ordinary message as a pending prompt.
    for _ in range(4):
        if not previous:
            return None
        current = await _detail_turn(db, person, session, source, previous, minutes and not answers)
        if not current:
            return None
        question, previous = current
        if not detail_answer(question):
            return question, tuple(reversed(answers))
        answers.append(question)
    return None


async def _detail_turn(
    db: AsyncSession, person: UUID, session: UUID, source: Intake, parent: UUID, minutes: bool
) -> tuple[str, UUID | None] | None:
    row = (
        await db.execute(
            select(Turn.question, Turn.created_at, Turn.presentation_state, Turn.parent_ref).where(
                Turn.chat_ref == source.branch,
                Turn.turn_ref == parent,
                Turn.model == "boundary",
                Turn.read_zone == source.zone,
                Turn.status == "completed",
                Turn.timeline_action.is_(None),
                Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
                Turn.source_ref.is_(None),
                Turn.quotation.is_(None),
                Turn.quote_ref.is_(None),
            )
        )
    ).one_or_none()
    if not row:
        return None
    stamp = json.loads(row.presentation_state or "{}").get("series_detail")
    zone = ZoneInfo(source.zone)
    if (
        not stamp
        or row.created_at > source.accepted
        or row.created_at.astimezone(zone).date() != source.accepted.astimezone(zone).date()
        or stamp != await detail_stamp(db, person, session, minutes=minutes)
    ):
        return None
    return str(row.question), row.parent_ref


async def _verify_proposal(
    db: AsyncSession,
    owner: Owner,
    approval: ChatApproval | DirectPreference | SeriesPreference,
    command: MemoryChange,
    now: datetime,
    ctx: DanteContext,
    *,
    part: Intake | None = None,
    group: Coordinated | None = None,
) -> None:
    """Rebuild the approved patch from the current source, never from assistant output."""
    session = ctx.principal.auth_session_ref
    account, person = owner.account_ref, owner.self_person_ref
    if command.scheduled_for and command.scheduled_for.astimezone(UTC) <= now.astimezone(UTC):
        raise MemoryConflictError
    turn = approval.turn
    # Validate the admitted partition before extracting any independent directive.
    # A clean reparse of its text cannot restore authority lost at ingress.
    if not direct_source(turn):
        raise MemoryConflictError
    proof = approval.proof if isinstance(approval, DirectPreference) else None
    if proof and proof.projection.profile is not Profile.MEMORY:
        raise MemoryConflictError
    if isinstance(approval, DirectPreference):
        if (
            command.action != "EDIT"
            or command.request != approval.work
            or not command.changes
            or any(field.operation != "SET" for field in command.changes)
            or command.confirm_erasure
            or command.release
            or command.inference
            or command.effective_from
            or command.current_since
            or turn.owner != account
            or turn.zone != command.zone
            or not accepted_at(turn, now)
        ):
            raise MemoryConflictError
        source_ref = approval.work
        required = [
            Turn.created_at == now,
            Turn.request_ref == turn.request,
            Turn.question == turn.text,
            Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
            Turn.proposal_revision.is_(None),
            Turn.proposal_activity_ref.is_(None),
        ]
    elif isinstance(approval, SeriesPreference):
        if (
            command.action != "EDIT"
            or command.request != approval.work
            or not command.changes
            or any(field.operation != "SET" for field in command.changes)
            or command.confirm_erasure
            or command.inference
            or command.release
            or command.effective_from
            or command.current_since
            or turn.owner != account
            or turn.zone != command.zone
            or approval.session != session
            or now.utcoffset() is None
            or turn.accepted.astimezone(UTC) > now.astimezone(UTC)
        ):
            raise MemoryConflictError
        source_ref = approval.parent
        successor = aliased(Turn)
        required = [
            select(successor.turn_ref)
            .where(
                successor.chat_ref == turn.branch,
                successor.turn_ref == approval.work,
                successor.parent_ref == source_ref,
                successor.expected_head == source_ref,
                successor.created_at == now,
                successor.status == "completed",
                successor.model == "boundary",
                successor.timeline_action == approval.receipt,
                successor.read_zone == command.zone,
                successor.source_ref.is_(None),
                successor.quote_ref.is_(None),
                successor.quotation.is_(None),
            )
            .exists(),
            Turn.created_at == turn.accepted,
            Turn.request_ref == turn.request,
            Turn.question == turn.text,
            Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
            Turn.timeline_action.is_not(None),
            Turn.proposal_revision.is_(None),
            Turn.proposal_activity_ref.is_(None),
        ]
    else:
        if not approval.matches(account, person, command, now):
            raise MemoryConflictError
        source_ref = approval.parent
        required = [
            Turn.timeline_action.is_(None),
            Turn.proposal_revision.is_not(None),
            Turn.proposal_revision == command.expected,
            Turn.proposal_activity_ref == command.target,
        ]
    original = (
        await db.execute(
            select(
                Turn.question,
                Turn.request_ref,
                Turn.created_at,
                Turn.request_language,
                Turn.timeline_action,
                Turn.parent_ref,
                Turn.presentation_state,
            )
            .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
            .where(
                Conversation.account_ref == account,
                Conversation.chat_ref == turn.branch,
                Conversation.revision
                == turn.revision + int(isinstance(approval, SeriesPreference)),
                Conversation.head_ref
                == (approval.work if isinstance(approval, SeriesPreference) else source_ref),
                Conversation.deleted.is_(False),
                Conversation.archived.is_(False),
                Turn.turn_ref == source_ref,
                Turn.status == "completed",
                (
                    select(Attempt.attempt_ref)
                    .where(
                        Attempt.turn_ref == Turn.turn_ref,
                        Attempt.model == Turn.model,
                        Attempt.attempt_ref == proof.attempt,
                        Attempt.ordinal == 1,
                        Attempt.route == proof.digest,
                        Attempt.outcome == "completed",
                    )
                    .exists()
                    if proof
                    else Turn.model == "boundary"
                ),
                Turn.source_ref.is_(None),
                Turn.quote_ref.is_(None),
                Turn.quotation.is_(None),
                *required,
                turn_memory_boundary().is_(None),
                Turn.read_zone == command.zone,
            )
        )
    ).one_or_none()
    if not original or original.request_language not in {"it", "en"}:
        raise MemoryConflictError
    # A reply may be in a different language from the proposal it confirms.
    # A direct statement or series declaration is the original itself.
    if not isinstance(approval, ChatApproval) and original.request_language != turn.locale:
        raise MemoryConflictError
    inferred = json.loads(original.presentation_state or "{}").get("inference")
    if command.inference is not None or inferred is not None:
        if not command.inference or inferred != str(command.inference):
            raise MemoryConflictError
        return
    # For a batch, _apply reconstructed the graph once under the owner lock.
    # The query above still checks the exact text, instant, zone and revision
    # for every command. This projection never comes from the caller.
    pair = group or mixed_turn(original.question, original.created_at, command.zone)
    content = pair.memory if pair else original.question
    joint = None
    if part is not None:
        if not isinstance(approval, DirectPreference) or proof:
            raise MemoryConflictError
        if isinstance(pair, Coordinated):
            # The complete command tuple was zipped with reconstructed sources
            # before any write. Only that group can coexist with a preview.
            if (
                len(pair.declarations) != len(approval.additional) + 1
                or part.text not in pair.declarations
            ):
                raise MemoryConflictError
        elif pair or original.timeline_action:
            raise MemoryConflictError
        content = part.text
    elif isinstance(pair, Coordinated) and len(pair.declarations) > 1:
        # Never accept just the first change of a multi-target statement.
        raise MemoryConflictError
    elif isinstance(approval, DirectPreference) and not pair and not proof:
        # Neither the chat projection nor a preceding turn can authorize
        # a partial preference. Reconstruct the entire direct partition.
        joint = habits.combined(original.question, has_parent=original.parent_ref is not None)
        if joint:
            content = joint.preference.memory
        else:
            prior = await detail_source(db, person, session, turn, original.parent_ref)
            if prior:
                content = clarified_declaration(prior[0], turn.text, prior[1]) or content
    if isinstance(approval, SeriesPreference):
        series = await series_source(
            db,
            turn.branch,
            original.question,
            original.parent_ref,
            original.created_at,
            command.zone,
            approval.session,
        )
        if (
            not series
            or series.ambiguous
            or series.series != command.series
            or json.loads(original.presentation_state or "{}").get("series_preference")
            != (
                series.binding(command.expected, command.zone)
                if command.series
                else approval.binding(command)
            )
        ):
            raise MemoryConflictError
        content = series.memory
    elif original.timeline_action and not pair:
        raise MemoryConflictError
    source = prepare(
        content,
        request=original.request_ref,
        owner=account,
        branch=turn.branch,
        revision=turn.revision,
        accepted=original.created_at,
        zone=command.zone,
        locale=original.request_language,
    )
    if proof:
        if pair or original.timeline_action:
            raise MemoryConflictError
        try:
            source = proof.for_owner(source)
        except ValueError as exc:
            raise MemoryConflictError from exc
    linked = pair if isinstance(pair, Pair) and pair.shared_activity else None
    if linked and (not isinstance(approval, DirectPreference) or proof or not linked.graph(turn)):
        raise MemoryConflictError
    if linked or (
        isinstance(approval, DirectPreference)
        and not proof
        and not pair
        and (content == original.question or (joint is not None and joint.preference.relative))
    ):
        relative = referenced_choice(source.text, source=source)
        if linked and not relative:
            raise MemoryConflictError
        if relative:
            resolved = (
                await targets.on_day(db, ctx, linked.request.title, linked.request.day)
                if linked
                else await previous_preference(db, owner, source, original.parent_ref)
            )
            if not resolved:
                raise MemoryConflictError
            key = (
                (resolved.ref, resolved.kind)
                if isinstance(resolved, targets.Series)
                else (resolved.activity_ref, None)
            )
            when = (
                starts_on(relative.date_phrase, now, source.zone) if relative.date_phrase else None
            )
            if (
                key != (command.target, command.series)
                or (relative.date_phrase and not when)
                or command.scheduled_for != when
                or command.week_end != (expiry(now, source.zone) if relative.bounded else None)
                or command.changes != relative.fields()
            ):
                raise MemoryConflictError
            return
    scope = contributions.Scope(account, person, owner.memory_generation, command.request)
    proposal = contributions.preference(
        scope, contributions.Chat(source_ref, source, command.target, command.series)
    )
    if isinstance(approval, DirectPreference):
        declared = proposal.claim if proposal else None
        series_subject = series_name(declared.title) if declared else None
        if series_subject or command.series:
            if (
                not proposal
                or not series_subject
                or not command.series
                or not proposal.permits(command)
            ):
                raise MemoryConflictError
            found = await existing_series(
                db, owner, session, source, original.parent_ref, series_subject
            )
            if len(found) != 1 or (found[0].ref, found[0].kind) != (command.target, command.series):
                raise MemoryConflictError
            return
    if command.series:
        if not isinstance(approval, SeriesPreference) or not series:
            raise MemoryConflictError
        if (
            not proposal
            or not proposal.permits(command)
            or command.target != await bound_target(db, person, approval, series)
        ):
            raise MemoryConflictError
        return
    previous = await db.get(Turn, original.parent_ref) if original.parent_ref else None
    instruction = await bands.contextual(db, account, person, turn.branch, source.text, previous)
    if command.scheduled_for and (instruction or period_revision(source.text)):
        raise MemoryConflictError
    if instruction:
        selected = await bands.subject(db, person, instruction)
        if (
            not direct(source)
            or not selected
            or selected.activity_ref != command.target
            or instruction.operation == "exclude"
            or command.action != "EDIT"
            or command.effective_from is not None
            or command.release != (instruction.band if instruction.operation == "release" else None)
            or command.changes
            != ((instruction.choice(),) if instruction.operation == "prefer" else ())
        ):
            raise MemoryConflictError
        return
    if command.release:
        raise MemoryConflictError
    if revision := period_revision(source.text):
        if not direct(source):
            raise MemoryConflictError
        subject = await period_subject(db, owner, revision, now)
        if (
            not subject
            or command.target != subject[0]
            or command.action != "EDIT"
            or command.changes != (revision.change(),)
            or command.effective_from is not None
        ):
            raise MemoryConflictError
        return
    if not proposal or not proposal.permits(command):
        raise MemoryConflictError
    title = proposal.claim.title
    if isinstance(approval, DirectPreference):
        explicit_activity = activity_name(title)
        if not explicit_activity and await targets.matching(
            db, person, SeriesName(title), command.zone
        ):
            raise MemoryConflictError
        title = explicit_activity or title
    # The activity owner lock has already been taken. Check the title again
    # here, including a namesake created since the preview.
    matches = await db.scalars(
        select(Activity.activity_ref)
        .where(
            Activity.self_person_ref == person,
            Activity.retired_at.is_(None),
            title_expression(Activity.title) == title_expression(title),
        )
        .limit(2)
    )
    if list(matches) != [command.target]:
        raise MemoryConflictError


async def bound_target(
    db: AsyncSession, person: UUID, proof: SeriesPreference, pair: SeriesPair
) -> UUID:
    """Only a verified receipt can supply the as-yet unknown native identity."""
    if not pair.series:
        raise MemoryConflictError
    try:
        receipt = json.loads(proof.receipt)
        (step,) = receipt["steps"]
        ref = UUID(step["subject"])
        state = UUID(step["recurrence_state"])
        if (
            receipt["state"] != "applied"
            or receipt["applied_turn"] != str(proof.work)
            or receipt["session"] != str(proof.session)
            or receipt["actor"] != str(person)
            or receipt["owner"] != str(proof.turn.owner)
            or step["change"] != pair.change.model_dump(mode="json")
        ):
            raise MemoryConflictError
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise MemoryConflictError from exc
    if state != await targets.current(db, person, pair.series, ref):
        raise MemoryConflictError
    return ref


async def adopt_series_preference(
    db: AsyncSession,
    ctx: DanteContext,
    proof: SeriesPreference,
    memory: str,
    stamp: str,
    now: datetime,
) -> tuple[MemoryChange, MemoryResult]:
    """Rebuild from the declaration and compare to the proposal before any personal write."""
    owner = await locked(db, ctx)
    source = proof.turn
    claim = ActivityClaim.from_source(
        prepare(
            memory,
            request=source.request,
            owner=source.owner,
            branch=source.branch,
            revision=source.revision,
            accepted=source.accepted,
            zone=source.zone,
            locale=source.locale,
        )
    )
    if not claim or claim.erase or not claim.fields:
        raise MemoryConflictError
    root = await db.get(Turn, proof.parent)
    if not root or proof.session != ctx.principal.auth_session_ref:
        raise MemoryConflictError
    pair = await series_source(
        db, source.branch, source.text, root.parent_ref, source.accepted, source.zone, proof.session
    )
    if not pair or pair.ambiguous or pair.memory != memory:
        raise MemoryConflictError
    if pair.series:
        target = await bound_target(db, owner.self_person_ref, proof, pair)
    else:
        matches = list(
            await db.scalars(
                select(Activity.activity_ref)
                .where(
                    Activity.self_person_ref == owner.self_person_ref,
                    Activity.retired_at.is_(None),
                    title_expression(Activity.title) == title_expression(claim.title),
                )
                .limit(2)
            )
        )
        if len(matches) != 1:
            raise MemoryConflictError
        target = matches[0]
    command = MemoryChange(
        request=proof.work,
        expected=owner.memory_revision,
        action="EDIT",
        target=target,
        series=pair.series,
        changes=claim.fields,
        zone=source.zone,
        week_end=claim.week_end,
        scheduled_for=claim.scheduled_for,
    )
    if (
        pair.binding(owner.memory_revision, source.zone) if pair.series else proof.binding(command)
    ) != stamp:
        raise MemoryConflictError
    return command, await apply(db, ctx, command, now, proposal=proof)


async def confirm_series_preference(
    db: AsyncSession,
    ctx: DanteContext,
    proof: SeriesPreference,
    response: tuple[MemoryChange, MemoryResult],
    now: datetime,
) -> tuple[UUID, Literal["adopted", "corrected"]]:
    """Only acknowledge a result for the exact call in this savepoint."""
    if not isinstance(response, tuple) or len(response) != 2:
        raise MemoryConflictError
    command, result = response
    source = proof.turn
    if (
        not isinstance(command, MemoryChange)
        or command.request != proof.work
        or source.owner != ctx.principal.account_ref
    ):
        raise MemoryConflictError
    if command.action != "EDIT":
        raise MemoryConflictError
    receipt = await _confirm_chat(db, ctx, command, result, proof, now)
    return receipt.revision, "adopted" if receipt.chat_result == "adopted" else "corrected"


async def apply_chat(
    db: AsyncSession,
    ctx: DanteContext,
    command: MemoryChange,
    now: datetime,
    *,
    proposal: ChatApproval | DirectPreference | None = None,
    chat_control: bool = False,
) -> None:
    """One new Home gesture. A committed replay must have resolved at the turn boundary."""
    if (proposal is None) != chat_control:
        raise MemoryConflictError
    result = await apply(db, ctx, command, now, proposal=proposal, chat_control=chat_control)
    await _confirm_chat(db, ctx, command, result, proposal, now)


async def _confirm_chat(
    db: AsyncSession,
    ctx: DanteContext,
    command: MemoryChange,
    result: MemoryResult,
    proof: ChatApproval | DirectPreference | SeriesPreference | None,
    now: datetime,
) -> Receipt:
    if proof and proof.work != command.request:
        raise MemoryConflictError
    source_ref = (
        proof.work if isinstance(proof, DirectPreference) else proof.parent if proof else None
    )
    allowed = {
        "EDIT": ("adopted", "corrected"),
        "FORGET": ("withdrawn",),
        "PAUSE": ("suspended",),
        "RESUME": ("resumed",),
    }.get(command.action, ())
    # The gesture is new. Retries only follow a rolled-back savepoint, never
    # a prior commit. Compare both revisions and the intent under the owner lock.
    pair = (
        await db.execute(
            select(Receipt, Owner)
            .options(undefer(Receipt.chat_result))
            .join(
                Owner,
                (Owner.account_ref == Receipt.account_ref)
                & (Owner.self_person_ref == Receipt.self_person_ref)
                & (Owner.memory_revision == Receipt.revision)
                & (Owner.memory_generation == Receipt.generation),
            )
            .where(
                Receipt.account_ref == ctx.principal.account_ref,
                Receipt.self_person_ref == ctx.self_person_ref,
                Receipt.request_ref == command.request,
            )
            .execution_options(populate_existing=True)
        )
    ).one_or_none()
    if not pair:
        raise MemoryConflictError
    receipt, owner = pair
    if (
        not isinstance(result, MemoryResult)
        or result.replay is not False
        or not isinstance(receipt, Receipt)
        or receipt.action != command.action
        or receipt.recorded_at != now
        or receipt.chat_result not in allowed
        or result.applied != receipt.revision
        or result.current != receipt.revision
    ):
        raise MemoryConflictError
    _verified_receipt(db, owner, receipt, command, proof, "CHAT", source_ref)
    return receipt


async def adopt_exclusion(
    db: AsyncSession,
    ctx: DanteContext,
    source: Intake,
    head: UUID | None,
    target: UUID,
    band: Band,
    turn: UUID,
    now: datetime,
) -> bool:
    """Rebuild the direct instruction under the conversation, owner and activity locks."""
    account, person = ctx.principal.account_ref, ctx.self_person_ref
    zone = ctx.effective_zone_id
    if (
        not direct(source)
        or source.owner != account
        or source.zone != zone
        or not accepted_at(source, now)
    ):
        raise MemoryConflictError
    live = await db.scalar(
        select(Conversation.chat_ref)
        .where(
            Conversation.account_ref == account,
            Conversation.chat_ref == source.branch,
            Conversation.revision == source.revision,
            Conversation.head_ref == head,
            Conversation.archived.is_(False),
            Conversation.deleted.is_(False),
        )
        .with_for_update()
    )
    if not live or await db.scalar(
        select(Turn.turn_ref).where(
            Turn.chat_ref == source.branch, Turn.request_ref == source.request
        )
    ):
        raise MemoryConflictError
    owner = await locked(db, ctx)
    if owner.memory_paused:
        raise MemoryConflictError
    previous = await db.get(Turn, head) if head else None
    instruction = await bands.contextual(db, account, person, source.branch, source.text, previous)
    if not instruction or instruction.operation != "exclude" or instruction.band != band:
        raise MemoryConflictError
    await lock_roots(db, person)
    resolved = await bands.subject(db, person, instruction)
    if not resolved or resolved.activity_ref != target:
        raise MemoryConflictError
    if instruction.band in exclusions(
        await targets.activity_periods(db, owner, {target}, now), now, now
    ):
        return False
    revision = await _record(
        db, owner, turn, sha256(turn.bytes).hexdigest(), "EDIT", now, "adopted"
    )
    db.add(
        Rule(
            account_ref=account,
            self_person_ref=person,
            target_ref=target,
            weekly=False,
            minutes=None,
            period=instruction.band,
            zone_id=zone,
            since_at=now,
            ends_at=None,
            confirmed_at=now,
            revision=revision,
            field_ref=uuid7(),
            dimension="exclude_" + instruction.band,
            disposition="EXCLUDE",
            generation=owner.memory_generation,
            origin="CHAT",
        )
    )
    await db.flush()
    return True


async def apply(
    db: AsyncSession,
    ctx: DanteContext,
    command: MemoryChange,
    now: datetime,
    *,
    proposal: ChatApproval | DirectPreference | SeriesPreference | None = None,
    chat_control: bool = False,
) -> MemoryResult:
    return await _apply(
        db, ctx, command, now, proposal=proposal, chat_control=chat_control, restored=None
    )


_COMMAND_FORMAT = "memory:sha256:json:2:"
_KEYED = "mem:hmac:3:"


def receipt_format(intent: str) -> str:
    if re.fullmatch(r"[a-f0-9]{64}", intent):
        return "legacy"
    if (
        len(intent) == 64
        and (
            intent.startswith(_COMMAND_FORMAT) or re.fullmatch(r"mem:hmac:3:[0-9]{9}:", intent[:21])
        )
        and re.fullmatch(r"[a-zA-Z0-9_-]{43}", intent[21:])
    ):
        return intent[:21]
    raise MemoryConflictError


def _receipt_key(db: AsyncSession, historical: str | None) -> tuple[str, bytes | None]:
    ring = db.info.get(RECEIPT_KEYS)
    if ring is not None and not isinstance(ring, ReceiptKeys):
        raise MemoryConflictError
    if historical is None:
        if ring is None:
            return _COMMAND_FORMAT, None
        return _KEYED + ring.active + ":", ring.keys[ring.active]
    if historical in ("legacy", _COMMAND_FORMAT):
        return historical, None
    if not ring or not re.fullmatch(r"mem:hmac:3:[0-9]{9}:", historical):
        raise MemoryConflictError
    key = ring.keys.get(historical[len(_KEYED) : -1])
    if key is None:
        raise MemoryConflictError
    return historical, key


def require_receipt_key(db: AsyncSession, intent: str) -> None:
    """Check that the original receipt format remains readable after a restore."""
    _receipt_key(db, receipt_format(intent))


def _command_intent(
    account: UUID,
    person: UUID,
    command: MemoryChange,
    proposal: ChatApproval | DirectPreference | SeriesPreference | None,
    origin: str,
    source_ref: UUID | None,
    *,
    encoding: str,
    secret: bytes | None,
) -> str:
    """Compare equivalent instants while retaining the explicit civil zone and clause."""
    payload = command.model_dump(exclude_none=True, mode="json")
    if isinstance(proposal, DirectPreference) and proposal.additional:
        if encoding == "legacy":
            raise MemoryConflictError
        payload["additional"] = [
            change.model_dump(exclude_none=True, mode="json") for change in proposal.additional
        ]
    payload["changes"] = sorted(payload["changes"], key=lambda x: (x["weekly"], x["dimension"]))
    if encoding == "legacy":
        # Exact pre-transition representation for existing receipts only.
        return sha256(repr((origin, source_ref, payload)).encode()).hexdigest()
    for name in ("effective_from", "scheduled_for", "current_since", "week_end"):
        instant = getattr(command, name)
        if instant is not None:
            payload[name] = instant.astimezone(UTC).isoformat(timespec="microseconds")
    basis: tuple[str | int, ...] | None = None
    if proposal is not None:
        turn = proposal.turn
        basis = (
            str(source_ref),
            str(proposal.work),
            str(turn.owner),
            str(turn.branch),
            str(turn.request),
            turn.revision,
            turn.accepted.astimezone(UTC).isoformat(),
            turn.locale,
            turn.zone,
        )
        if isinstance(proposal, ChatApproval):
            basis += ("approval", str(proposal.subject))
        elif isinstance(proposal, SeriesPreference):
            basis += ("series", str(proposal.session), proposal.receipt)
        else:
            basis += ("direct",)
    wire = json.dumps(
        (encoding, str(account), str(person), origin, basis, payload),
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()
    digest = hmac.digest(secret, wire, "sha256") if secret is not None else sha256(wire).digest()
    return encoding + urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def _verified_receipt(
    db: AsyncSession,
    owner: Owner,
    prior: Receipt,
    command: MemoryChange,
    proposal: ChatApproval | DirectPreference | SeriesPreference | None,
    origin: str,
    source_ref: UUID | None,
) -> MemoryResult:
    encoding, secret = _receipt_key(db, receipt_format(prior.intent))
    digest = _command_intent(
        owner.account_ref,
        owner.self_person_ref,
        command,
        proposal,
        origin,
        source_ref,
        encoding=encoding,
        secret=secret,
    )
    if not hmac.compare_digest(prior.intent, digest):
        raise MemoryConflictError
    return MemoryResult(applied=prior.revision, current=owner.memory_revision, replay=True)


async def settings_receipt(
    db: AsyncSession, ctx: DanteContext, command: MemoryChange
) -> MemoryResult:
    """Check a lost acknowledgement. Never admit a new command, even when valid."""
    owner = await locked(db, ctx)
    prior = await db.get(
        Receipt, (owner.account_ref, owner.self_person_ref, command.request), populate_existing=True
    )
    if prior is None:
        raise MemoryConflictError
    return _verified_receipt(db, owner, prior, command, None, "SETTINGS", None)


def restorable_restriction(command: MemoryChange) -> bool:
    """Only original settings restrictions. No new values or restored grants."""
    try:
        # Revalidate nested fields, preserving absence versus explicit
        # nulls on value-free operations even for internal model copies.
        checked = MemoryChange.model_validate(command.model_dump(exclude_unset=True), strict=True)
    except ValueError:
        return False
    if checked != command:
        return False
    if checked.action == "DECLARATION":
        return checked.control is not None and checked.control.operation in {
            "REMOVE",
            "REJECT",
            "REJECT_PERIODS",
            "BLOCK_HABITS",
            "BLOCK_PERIODS",
            "BLOCK_PURCHASE",
        }
    if checked.action == "EDIT":
        return bool(checked.changes) and all(
            field.operation in {"REMOVE_OVERRIDE", "RETIRE_BASE", "CANCEL_PENDING"}
            for field in checked.changes
        )
    return checked.action in {"FORGET", "FORGET_ALL", "PAUSE", "SUMMARIES_OFF"}


async def _check_change(
    db: AsyncSession,
    ctx: DanteContext,
    owner: Owner,
    command: MemoryChange,
    now: datetime,
    proposal: ChatApproval | DirectPreference | SeriesPreference | None,
    chat_control: bool,
    part: Intake | None,
    group: Coordinated | None,
) -> tuple[str | None, dict[str, str]]:
    account, person = owner.account_ref, owner.self_person_ref
    if command.expected != owner.memory_revision or command.zone != ctx.effective_zone_id:
        raise MemoryConflictError
    # A new weekly choice uses the current calendar. An existing field
    # carries the boundary shown when it was selected, checked below.
    if (
        command.week_end is not None
        and command.current_since is None
        and command.week_end != expiry(now, command.zone)
    ):
        raise MemoryConflictError
    if command.effective_from and command.effective_from.astimezone(UTC) > now.astimezone(UTC):
        raise MemoryConflictError
    if owner.memory_paused and any(c.operation == "SET" for c in command.changes):
        raise MemoryConflictError
    target = command.target
    scope = [Rule.account_ref == account, Rule.self_person_ref == person]
    if target:
        await lock_roots(db, person)
        scope.append(targets.column(command.series) == target)
        if command.series:
            if proposal is not None and not isinstance(
                proposal, (SeriesPreference, DirectPreference)
            ):
                raise MemoryConflictError
            if proposal is None and not await db.scalar(
                select(Rule.field_ref).where(*scope).limit(1)
            ):
                raise MemoryConflictError
            if command.action == "EDIT" and not await targets.current(
                db, person, command.series, target
            ):
                raise MemoryConflictError
        if command.action == "FORGET" and not await db.scalar(
            select(Rule.field_ref).where(*scope).limit(1)
        ):
            raise MemoryConflictError
        if (
            command.action == "EDIT"
            and not command.series
            and not await db.scalar(
                select(Activity.activity_ref).where(
                    Activity.activity_ref == target,
                    Activity.self_person_ref == person,
                    Activity.retired_at.is_(None),
                )
            )
        ):
            raise MemoryConflictError
    # The owner and Temporal roots stay locked across all validations.
    # Load the affected dimensions at most once, even for a future change.
    prior_rows: list[Rule] = []
    if (
        target
        and command.changes
        and (
            proposal is not None
            or command.scheduled_for
            or command.current_since
            or any(c.period is not None for c in command.changes)
        )
    ):
        prior_rows = await targets.fields(
            db, owner, [(target, command.series)], now, changes=command.changes
        )
    original_zones: dict[str, str] = {}
    if command.scheduled_for is not None:
        if not target or command.scheduled_for.astimezone(UTC) <= now.astimezone(UTC):
            raise MemoryConflictError
        pending = upcoming(prior_rows, now)
        for change in command.changes:
            matching = next(
                (
                    r
                    for r in pending
                    if r.since_at == command.scheduled_for.astimezone(UTC)
                    and r.dimension == change.dimension
                ),
                None,
            )
            if matching:
                original_zones[change.dimension] = matching.zone_id
            if not matching and (proposal is None or change.operation == "CANCEL_PENDING"):
                raise MemoryConflictError
    if command.current_since is not None:
        if not target or proposal is not None:
            raise MemoryConflictError
        change = command.changes[0]
        active = layers(
            prior_rows,
            now,
            now,
        )
        shown = active.get((change.weekly, change.dimension))
        if not shown or shown.since_at != command.current_since.astimezone(UTC):
            raise MemoryConflictError
        if change.weekly:
            if command.week_end is None or shown.ends_at != command.week_end.astimezone(UTC):
                raise MemoryConflictError
            original_zones[change.dimension] = shown.zone_id
    if command.release and (
        not target
        or not await db.scalar(
            select(Rule.field_ref)
            .where(
                *scope,
                Rule.dimension == "exclude_" + command.release,
                Rule.disposition == "EXCLUDE",
            )
            .limit(1)
        )
    ):
        raise MemoryConflictError
    if (
        any(c.dimension == "period" and c.operation in {"SET", "MASK"} for c in command.changes)
        and (await declarations.load(db, owner)).periods_blocked
    ):
        raise MemoryConflictError
    if target and any(c.period for c in command.changes):
        denied = exclusions(prior_rows, now, now)
        if any(c.period in denied for c in command.changes):
            raise MemoryConflictError
    if command.inference is not None:
        if target is None:
            raise MemoryConflictError
        options = await period_choices.suggestions(
            db, owner, now, command.zone, reuse=False, target=target
        )
        if not any(
            x.target == target and x.basis == command.inference and (x.change(),) == command.changes
            for x in options
        ):
            raise MemoryConflictError
    if proposal is not None:
        await _verify_proposal(
            db,
            owner,
            proposal,
            command,
            now,
            ctx,
            part=part,
            group=group,
        )
    result = None
    if chat_control:
        result = "suspended" if command.action == "PAUSE" else "resumed"
    elif proposal is not None:
        if command.action == "FORGET":
            result = "withdrawn"
        elif command.action == "EDIT" and target:
            current = layers(
                prior_rows,
                command.scheduled_for or now,
                now,
            )
            replaced = any(
                (prior_field := current.get((field.weekly, field.dimension))) is not None
                and (
                    prior_field.disposition != field.operation
                    or prior_field.minutes != field.minutes
                    or prior_field.period != field.period
                )
                for field in command.changes
            )
            # Cancelling one pending field corrects the preference. Only
            # FORGET withdraws the entire activity's personal knowledge.
            result = "corrected" if replaced or command.release else "adopted"
        else:
            raise MemoryConflictError
    return result, original_zones


async def _write_change(
    db: AsyncSession,
    owner: Owner,
    command: MemoryChange,
    now: datetime,
    revision: UUID,
    origin: str,
    source_ref: UUID | None,
    original_zones: dict[str, str],
) -> None:
    account, person = owner.account_ref, owner.self_person_ref
    target = command.target
    scope = [Rule.account_ref == account, Rule.self_person_ref == person]
    if target:
        scope.append(targets.column(command.series) == target)
    if not command.series and (
        (command.control and command.control.operation in {"REJECT_PERIODS", "BLOCK_PERIODS"})
        or command.action in {"FORGET", "FORGET_ALL"}
        or any(c.dimension == "period" and not c.weekly for c in command.changes)
    ):
        await period_choices.clear(db, owner, target)
    if command.control and command.control.operation == "BLOCK_PERIODS":
        # Delete every revision and both layers. The FK removes their support,
        # without touching durations or the independent exclude_* dimensions.
        await lock_roots(db, person)
        await db.execute(delete(Rule).where(*scope, Rule.dimension == "period"))
    if command.action in {"FORGET", "FORGET_ALL"}:
        # Physical erasure includes prior versions. Dependent supports cascade.
        await db.execute(delete(Rule).where(*scope))
    if command.release:
        await db.execute(
            delete(Rule).where(
                *scope,
                Rule.dimension == "exclude_" + command.release,
                Rule.disposition == "EXCLUDE",
            )
        )
    supports: list[Support] = []
    for op in command.changes:
        if op.operation in {"REMOVE_OVERRIDE", "RETIRE_BASE", "CANCEL_PENDING"}:
            when = (
                Rule.since_at == command.scheduled_for
                if op.operation == "CANCEL_PENDING"
                else Rule.since_at <= now
            )
            await db.execute(
                delete(Rule).where(
                    *scope, Rule.weekly == op.weekly, Rule.dimension == op.dimension, when
                )
            )
            continue
        ref = uuid7()
        db.add(
            Rule(
                account_ref=account,
                self_person_ref=person,
                target_ref=target if not command.series else None,
                routine_ref=target if command.series == "routine" else None,
                event_ref=target if command.series == "event" else None,
                weekly=op.weekly,
                minutes=op.minutes,
                period=op.period,
                zone_id=original_zones.get(op.dimension, command.zone),
                since_at=command.scheduled_for or command.effective_from or now,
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
        if source_ref is not None:
            supports.append(
                Support(
                    account_ref=account,
                    self_person_ref=person,
                    field_ref=ref,
                    turn_ref=source_ref,
                    root_ref=source_ref,
                    purpose="EXPLAIN_ADOPTION",
                    generation=owner.memory_generation,
                )
            )

    if supports:
        # All dimensions of one target share the same source. Flush the
        # fields together before writing their optional explanation links.
        await db.flush()
        db.add_all(supports)


async def _apply(
    db: AsyncSession,
    ctx: DanteContext,
    command: MemoryChange,
    now: datetime,
    *,
    restored: UUID | None,
    restored_format: str | None = None,
    proposal: ChatApproval | DirectPreference | SeriesPreference | None = None,
    chat_control: bool = False,
) -> MemoryResult:
    if restored is not None and (
        proposal is not None or chat_control or not restorable_restriction(command)
    ):
        raise MemoryConflictError
    owner = await locked(db, ctx)
    account, person = owner.account_ref, owner.self_person_ref
    if chat_control and (proposal is not None or command.action not in {"PAUSE", "RESUME"}):
        raise MemoryConflictError
    origin = "CHAT" if proposal is not None or chat_control else "SETTINGS"
    source_ref = (
        proposal.work
        if isinstance(proposal, DirectPreference)
        else proposal.parent
        if proposal
        else None
    )
    prior = await db.get(Receipt, (account, person, command.request), populate_existing=True)
    if restored is None and restored_format is not None:
        raise MemoryConflictError
    if prior:
        return _verified_receipt(db, owner, prior, command, proposal, origin, source_ref)
    encoding, secret = _receipt_key(db, restored_format)
    digest = _command_intent(
        account,
        person,
        command,
        proposal,
        origin,
        source_ref,
        encoding=encoding,
        secret=secret,
    )
    commands: tuple[MemoryChange, ...] = (command,)
    sources: Sequence[Intake | None] = (None,)
    group = None
    if isinstance(proposal, DirectPreference) and proposal.additional:
        commands = (command, *proposal.additional)
        group, sources = preference_batch(proposal.turn)
        if (
            proposal.proof
            or len(sources) != len(commands)
            or len({(c.target, c.series) for c in commands}) != len(commands)
        ):
            raise MemoryConflictError
    # Every target, dimension and source must still be admissible under
    # the same owner revision. Never publish a prefix or consume a second gesture.
    checked = [
        await _check_change(db, ctx, owner, item, now, proposal, chat_control, source, group)
        for item, source in zip(commands, sources, strict=True)
    ]
    result = "corrected" if any(status == "corrected" for status, _ in checked) else checked[0][0]
    controls = command.control is not None or command.action == "FORGET_ALL"
    if controls:
        try:
            policy = await declarations.load(db, owner)
        except declarations.InvalidDecisionError as exc:
            raise MemoryConflictError from exc
    revision = await _record(
        db, owner, command.request, digest, command.action, now, result, restored=restored
    )
    if controls:
        try:
            if command.control:
                policy = await declarations.change(
                    db, owner, policy, command.control, revision, now
                )
                if command.control.operation in {"UNBLOCK_PERIODS", "ALLOW_PERIODS"}:
                    policy = policy.model_copy(
                        update={"periods_since": max(policy.periods_since or now, now)}
                    )
            else:
                await habit_store.forget(db, owner)
            declarations.store(owner, policy)
        except declarations.InvalidDecisionError as exc:
            raise MemoryConflictError from exc
    if command.action in {"SUMMARIES_ON", "SUMMARIES_OFF"}:
        if command.action == "SUMMARIES_ON" and owner.memory_paused:
            raise MemoryConflictError
        owner.chat_summaries = command.action == "SUMMARIES_ON"
    if command.action in {"PAUSE", "RESUME"}:
        owner.memory_paused = command.action == "PAUSE"
        if owner.memory_paused:
            await period_choices.retire_checks(db, account)
    for item, (_, zones) in zip(commands, checked, strict=True):
        await _write_change(db, owner, item, now, revision, origin, source_ref, zones)
    await db.flush()
    return MemoryResult(applied=revision, current=revision, replay=False)


async def register_declaration(
    db: AsyncSession,
    ctx: DanteContext,
    pending: Turn,
    now: datetime,
    admitted: contributions.Chat,
    *,
    preference: MemoryChange | None = None,
) -> None:
    """Only one newly completed, original user turn may supply a durable pointer.

    No caller-supplied policy, inferred value, or composed evidence can cross
    this boundary. Home already owns both locks and has resolved request replay.
    """
    message = admitted.source
    if (
        pending not in db.new
        or pending.turn_ref != admitted.turn
        or pending.chat_ref != message.branch
        or message.owner != ctx.principal.account_ref
        or message.zone != ctx.effective_zone_id
        or not accepted_at(message, now)
    ):
        raise MemoryConflictError
    chat, turn = message.branch, admitted.turn
    await db.flush()
    owner = await locked(db, ctx)
    scope = contributions.Scope(
        owner.account_ref, owner.self_person_ref, owner.memory_generation, turn
    )
    proposal = contributions.habit(scope, admitted, has_parent=pending.parent_ref is not None)
    if not proposal:
        raise MemoryConflictError
    # Compare against the stored values, not the identity-map instance.
    source = (
        await db.execute(
            select(Turn.turn_ref)
            .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
            .where(
                Conversation.account_ref == owner.account_ref,
                Conversation.chat_ref == chat,
                Conversation.head_ref == turn,
                Conversation.revision == message.revision,
                Turn.question == message.text,
                turn_memory_boundary().is_(None),
                Turn.request_ref == message.request,
                Turn.request_language == message.locale,
                Turn.read_zone == message.zone,
                ~Conversation.archived,
                ~Conversation.deleted,
                Turn.turn_ref == turn,
                Turn.created_at == now,
                Turn.parent_ref.is_not_distinct_from(Turn.expected_head),
                Turn.status == "completed",
                Turn.model == "boundary",
                Turn.source_ref.is_(None),
                Turn.quote_ref.is_(None),
                Turn.quotation.is_(None),
                Turn.timeline_action.is_(None),
                Turn.availability_receipt.is_(None),
                Turn.timeline_day.is_(None),
                Turn.proposal_revision.is_(None),
                Turn.proposal_activity_ref.is_(None),
            )
            .with_for_update(skip_locked=True)
        )
    ).one_or_none()
    if not source:
        raise MemoryConflictError
    claims = proposal.declarations.values
    policy = await declarations.load(db, owner)
    prior = await db.get(Receipt, (owner.account_ref, owner.self_person_ref, turn))
    if prior is not None or any(policy.excludes(claim.habit) for claim in claims):
        raise MemoryConflictError
    if preference is None:
        revision = await _record_source(db, owner, turn, policy, now)
    else:
        if not proposal.includes_preference:
            raise MemoryConflictError
        # Both sets of fields are independently checked in this transaction.
        # Only the EDIT issues the owner generation and the replay receipt.
        await apply_chat(db, ctx, preference, now, proposal=DirectPreference(message, turn))
        if owner.memory_revision is None:
            raise MemoryConflictError
        revision = owner.memory_revision
    await habit_store.replace_times(db, owner, claims, revision, now, (chat, turn))


async def restrict_purchases(db: AsyncSession, owner: Owner, turn: UUID, now: datetime) -> None:
    policy = await declarations.load(db, owner)
    if not policy.purchases:
        await _record_source(db, owner, turn, policy.model_copy(update={"purchases": True}), now)


async def _record_source(
    db: AsyncSession, owner: Owner, turn: UUID, policy: declarations.Policy, now: datetime
) -> UUID:
    """The unique admitted turn is replayed by Home before reaching this point."""
    declarations.store(owner, policy)
    revision = await _record(db, owner, turn, sha256(turn.bytes).hexdigest(), "SOURCE", now)
    await db.flush()
    return revision


async def retract_last_declaration(
    db: AsyncSession, owner: Owner, chat: Conversation, parent: Turn, turn: UUID, now: datetime
) -> bool:
    """Only an unedited direct source on the active leaf may be taken back implicitly."""
    if (
        chat.account_ref != owner.account_ref
        or chat.head_ref != parent.turn_ref
        or parent.chat_ref != chat.chat_ref
        or chat.deleted
        or chat.archived
    ):
        return False
    policy = await declarations.load(db, owner)
    receipt = await db.get(Receipt, (owner.account_ref, owner.self_person_ref, parent.turn_ref))
    if not receipt or receipt.action not in {"SOURCE", "EDIT"}:
        return False
    withdrawn = None
    if receipt.action == "EDIT":
        # Only a self-authored, direct adoption links a field to its own
        # gesture. Separate confirmations and settings have different roots.
        # Removing the exact version preserves subsequent corrections and
        # lets the ordinary resolver select any still-valid predecessor.
        await lock_roots(db, owner.self_person_ref)
        withdrawn = await db.scalar(
            delete(Rule)
            .where(
                Rule.account_ref == owner.account_ref,
                Rule.self_person_ref == owner.self_person_ref,
                Rule.revision == receipt.revision,
                Rule.generation == receipt.generation,
                Rule.origin == "CHAT",
                Rule.disposition == "SET",
                Support.account_ref == Rule.account_ref,
                Support.self_person_ref == Rule.self_person_ref,
                Support.field_ref == Rule.field_ref,
                Support.generation == Rule.generation,
                Support.turn_ref == parent.turn_ref,
                Support.root_ref == parent.turn_ref,
                Support.purpose == "EXPLAIN_ADOPTION",
            )
            .returning(Rule.field_ref)
            .execution_options(synchronize_session="fetch")
        )
    removed = await db.scalar(
        delete(HabitValue)
        .where(
            HabitValue.account_ref == owner.account_ref,
            HabitValue.self_person_ref == owner.self_person_ref,
            HabitValue.revision == receipt.revision,
            ~HabitValue.corrected,
            HabitOrigin.account_ref == HabitValue.account_ref,
            HabitOrigin.self_person_ref == HabitValue.self_person_ref,
            HabitOrigin.entry_ref == HabitValue.entry_ref,
            HabitOrigin.revision == HabitValue.revision,
            HabitOrigin.chat_ref == chat.chat_ref,
            HabitOrigin.turn_ref == parent.turn_ref,
        )
        .returning(HabitValue.entry_ref)
        .execution_options(synchronize_session="fetch")
    )
    if not removed and not withdrawn:
        return False
    await _record_source(db, owner, turn, policy, now)
    return True


async def prepare_chat_transition(db: AsyncSession, account: UUID) -> Owner | None:
    """Finish owner conversion before an archive, branch change or withdrawal."""
    owner = await db.scalar(
        select(Owner)
        .where(Owner.account_ref == account)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if owner is not None and await db.scalar(
        text("SELECT to_regclass('dante.memory_habit') IS NOT NULL")
    ):
        try:
            await declarations.load(db, owner)
        except declarations.InvalidDecisionError as exc:
            raise MemoryConflictError from exc
    return owner


async def chat_result(
    db: AsyncSession,
    account: UUID,
    person: UUID,
    turn: UUID,
    *,
    expected: tuple[UUID | None, str] | None = None,
) -> tuple[str, datetime] | None:
    """Only explicit chat receipts. A settings request may reuse a public turn ID."""
    row = (
        await db.execute(
            select(
                Receipt.chat_result, Receipt.recorded_at, Receipt.action, Receipt.revision
            ).where(
                Receipt.account_ref == account,
                Receipt.self_person_ref == person,
                Receipt.request_ref == turn,
                or_(Receipt.chat_result.is_not(None), Receipt.action == "SOURCE"),
            )
        )
    ).one_or_none()
    if expected is not None:
        revision, result = expected
        if revision is None:
            if row is not None:
                raise MemoryConflictError
            return None
        if not row or (row.revision, row.chat_result, row.action) != (revision, result, "EDIT"):
            raise MemoryConflictError
    if row is not None and row.action == "SOURCE":
        return "source", row.recorded_at
    if row is None or row.chat_result is None:
        return None
    return row.chat_result, row.recorded_at


async def withdraw_chat(db: AsyncSession, account: UUID, chat: UUID, now: datetime) -> None:
    """Remove explanations without withdrawing personal facts or adoptions."""
    owner = await prepare_chat_transition(db, account)
    if not owner:
        return
    if await db.scalar(text("SELECT to_regclass('dante.memory_habit_origin') IS NOT NULL")):
        await habit_store.unlink(db, owner, chat)
    if await db.scalar(text("SELECT to_regclass('dante.memory_period_work') IS NOT NULL")):
        await period_choices.retire_checks(db, account, chat=chat)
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
    db: AsyncSession,
    owner: Owner,
    refs: Sequence[UUID],
    known: datetime,
    *,
    inspect: bool = False,
    series: SeriesKind | None = None,
) -> list[Rule]:
    if not refs or (owner.memory_paused and not inspect):
        return []
    if series:
        return await targets.fields(db, owner, [(ref, series) for ref in refs], known)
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
    search: str = "",
) -> list[tuple[UUID, str, bool]]:
    if not 1 <= limit <= 101:
        raise ValueError("invalid_page")
    return await targets.activity_inventory(
        db, owner, now, after=after, target=target, limit=limit, search=search
    )
