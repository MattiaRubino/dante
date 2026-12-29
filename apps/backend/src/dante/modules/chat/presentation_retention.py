"""Retire display receipts independently of messages and committed commands."""

import asyncio
import logging
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import Text, case, cast, func, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import load_only

from dante.modules.memory.period_choices import WINDOW
from dante.platform.database.mappings.auth import AccountRow, AuthSessionRow
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from .contracts import problem
from .course_types import CoursePage
from .presentation import PeriodWitness, Record, course_view, stored

_PAGE = 512
# Both fields are text. A damaged legacy row must not stop retirement
# for another account sharing this page. Preserve unreadable data for repair.
_RECORD = cast(
    case((func.pg_input_is_valid(Turn.presentation_state, "jsonb"), Turn.presentation_state)), JSONB
)
_ACTION = cast(
    case((func.pg_input_is_valid(Turn.timeline_action, "jsonb"), Turn.timeline_action)), JSONB
)
_EVENTS = _RECORD["events"][0].is_not(None)


def _retired(record: Record, selected: str | None) -> Record:
    # Preserve only independent evidence of a choice that actually committed.
    # A missing or ambiguous legacy receipt is never reconstructed from a plan.
    witness = record.period_witness
    if witness and (record.events or str(witness.event_ref) != selected):
        witness = None
    elif not witness and selected:
        matches = [e for e in record.events if str(e.event_ref) == selected]
        if len(matches) == 1 and len(matches[0].ordered_options) == 2:
            witness = PeriodWitness.model_validate(matches[0].model_dump(exclude={"surface_ref"}))
    return record.model_copy(update={"events": (), "period_witness": witness})


async def supersede(
    db: AsyncSession,
    conversation: Conversation,
    *,
    selected: UUID | None = None,
    archive: bool = False,
) -> None:
    """Under the conversation lock, after resolving a choice and before advancing."""
    if not conversation.head_ref:
        return
    if archive:
        # Even a quoted list is unavailable while archived. Keep other fields.
        await db.execute(
            update(Turn)
            .where(
                Turn.chat_ref == conversation.chat_ref,
                _ACTION["state"].astext == "course_list",
                _EVENTS,
            )
            .values(presentation_state=cast(_RECORD.op("-")("events"), Text))
            .execution_options(synchronize_session=False)
        )
    # Prior lists can still support an explicit quotation in the active branch.
    row = await db.scalar(
        select(Turn)
        .where(
            Turn.chat_ref == conversation.chat_ref,
            Turn.turn_ref == conversation.head_ref,
            _ACTION["state"].astext == "pending",
            _EVENTS,
        )
        .options(load_only(Turn.turn_ref, Turn.presentation_state, raiseload=True))
        .execution_options(populate_existing=True)
        .with_for_update()
    )
    if row:
        result = _retired(stored(row.presentation_state), str(selected) if selected else None)
        if selected and not result.period_witness:
            raise problem("conflict")
        row.presentation_state = result.model_dump_json()
    elif selected:
        raise problem("conflict")


async def retire_imported_displays(db: AsyncSession, account: UUID) -> None:
    """Only on an isolated copy. The caller must attest the exact result or roll back."""
    # A restored auth_session is never independent evidence of access.
    # Preserve separate T2 witnesses and every other field. Do not derive a
    # new witness, infer a selection or try to repair an unknown version.
    rows = await db.stream_scalars(
        select(Turn)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .where(Conversation.account_ref == account, Turn.presentation_state.is_not(None))
        .options(load_only(Turn.turn_ref, Turn.presentation_state, raiseload=True))
        .order_by(Turn.turn_ref)
        .with_for_update(of=Turn)
        .execution_options(populate_existing=True, yield_per=_PAGE)
    )
    try:
        async for batch in rows.partitions():
            for turn in batch:
                record = stored(turn.presentation_state)
                if record.events:
                    if record.period_witness:
                        raise ValueError
                    turn.presentation_state = record.model_copy(
                        update={"events": ()}
                    ).model_dump_json()
            await db.flush()
    finally:
        await rows.close()


async def sweep(db: AsyncSession, idle: int, cursor: UUID | None = None) -> UUID | None:
    """Bound even the scan of turns without receipts. Revisit busy rows next cycle."""
    keys = select(Turn.turn_ref).order_by(Turn.turn_ref).limit(_PAGE)
    if cursor:
        keys = keys.where(Turn.turn_ref > cursor)
    refs = (await db.scalars(keys)).all()
    if not refs:
        return None
    cursor = refs[-1] if len(refs) == _PAGE else None
    course = _ACTION["state"].astext == "course_list"
    # Only list identity requires the answer. Never fetch questions, model
    # responses for unrelated dialogue, account secrets or full calendar plans.
    rows = (
        await db.execute(
            select(
                Conversation.account_ref,
                Conversation.head_ref,
                Conversation.revision,
                Conversation.archived,
                Conversation.deleted,
                Turn,
                case((course, Turn.timeline_action)),
                case((course, Turn.answer)),
                _ACTION["choices"][0]["bundle"]["session"].astext,
            )
            .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
            .options(
                load_only(
                    Turn.turn_ref,
                    Turn.chat_ref,
                    Turn.presentation_state,
                    Turn.status,
                    raiseload=True,
                )
            )
            .where(
                Turn.turn_ref.in_(refs),
                Turn.presentation_state.is_not(None),
                or_(_EVENTS, _RECORD["period_witness"].astext.is_not(None)),
            )
            .order_by(Conversation.chat_ref, Turn.turn_ref)
            .execution_options(populate_existing=True)
            .with_for_update(of=(Conversation, Turn), skip_locked=True)
        )
    ).all()
    if not rows:
        return cursor
    now = datetime.now(UTC)
    active: dict[UUID, set[UUID]] = defaultdict(set)
    for account, session in await db.execute(
        select(AuthSessionRow.account_ref, AuthSessionRow.auth_session_ref)
        .join(AccountRow, AccountRow.account_ref == AuthSessionRow.account_ref)
        .where(
            AuthSessionRow.account_ref.in_({r[0] for r in rows}),
            AccountRow.status_code == "active",
            AuthSessionRow.revoked_at.is_(None),
            AuthSessionRow.expires_at > now,
            AuthSessionRow.last_user_activity_at > now - timedelta(seconds=idle),
        )
        .with_for_update(read=True, of=AuthSessionRow)
    ):
        active[account].add(session)
    # This selector cannot create eligibility. T2 checks the entire witness
    # again, including live branch, alternative and committed native effect.
    selected: dict[tuple[UUID, UUID | None], list[str]] = defaultdict(list)
    for chat, parent, reply in await db.execute(
        select(Turn.chat_ref, Turn.parent_ref, _RECORD["reply_to"].astext).where(
            Turn.chat_ref.in_({r[5].chat_ref for r in rows}),
            Turn.parent_ref.in_([r[5].turn_ref for r in rows]),
            Turn.status == "completed",
            Turn.created_at > now - WINDOW,
            Turn.created_at <= now,
            _RECORD["period_review"].astext.is_not(None),
            _RECORD["reply_to"].astext.is_not(None),
            _ACTION["state"].astext == "applied",
        )
    ):
        selected[chat, parent].append(reply)
    for owner, head, revision, archived, deleted, turn, page, answer, session_id in rows:
        try:
            record = stored(turn.presentation_state)
            serialized = CoursePage.model_validate_json(page).model_dump_json() if page else None
        except ValueError:
            logging.getLogger(__name__).warning("chat.presentation_retirement_invalid")
            continue
        sessions = (
            active[owner] if not archived and not deleted and turn.status == "completed" else set()
        )
        if serialized and sessions and answer:
            keep = tuple(
                e
                for e in record.events
                if any(
                    e.view
                    == course_view(
                        turn.chat_ref, turn.turn_ref, e.surface_ref, s, serialized, answer
                    )
                    for s in sessions
                )
            )
            result = record.model_copy(update={"events": keep})
        elif (
            head == turn.turn_ref
            and record.events
            and session_id
            and any(str(s) == session_id for s in sessions)
        ):
            result = record.model_copy(
                update={"events": tuple(e for e in record.events if e.revision == revision)}
            )
        else:
            links = selected.get((turn.chat_ref, turn.turn_ref), [])
            result = _retired(record, links[0] if not deleted and len(links) == 1 else None)
        if result != record:
            turn.presentation_state = result.model_dump_json()
    return cursor


@asynccontextmanager
async def running(factory: async_sessionmaker[AsyncSession], idle: int) -> AsyncIterator[None]:
    async def work() -> None:
        cursor = None
        while True:
            try:
                async with factory.begin() as db:
                    following = await sweep(db, idle, cursor)
                cursor = following
            except SQLAlchemyError, ValueError:
                logging.getLogger(__name__).warning("chat.presentation_retirement_failed")
                await asyncio.sleep(30)
                continue
            await asyncio.sleep(0.1 if cursor else 30)

    task = asyncio.create_task(work(), name="chat-presentation-retirement")
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
