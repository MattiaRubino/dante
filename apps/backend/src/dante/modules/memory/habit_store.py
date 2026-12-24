"""Private current civil times. The caller serializes mutations on the context row."""

from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import delete, insert, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import MemoryHabitOriginRow as Origin
from dante.platform.database.mappings.chat import MemoryHabitRow as Value

from .rules import Habit, Situation


async def current(
    db: AsyncSession,
    owner: Owner,
    habit: Habit | None = None,
    situations: set[Situation] | None = None,
) -> list[Value]:
    query = select(Value).where(
        Value.account_ref == owner.account_ref,
        Value.self_person_ref == owner.self_person_ref,
        Value.semantic_version == 1,
        Value.generation <= owner.memory_generation,
    )
    if habit is not None:
        query = query.where(Value.habit == habit)
    if situations is not None:
        query = query.where(Value.condition.in_(situations))
    return list(
        await db.scalars(
            query.order_by(Value.habit, Value.condition).execution_options(populate_existing=True)
        )
    )


async def origin(db: AsyncSession, value: Value) -> tuple[UUID, UUID] | None:
    row = (
        await db.execute(
            select(Origin.chat_ref, Origin.turn_ref).where(
                Origin.account_ref == value.account_ref,
                Origin.self_person_ref == value.self_person_ref,
                Origin.entry_ref == value.entry_ref,
                Origin.revision == value.revision,
            )
        )
    ).one_or_none()
    return (row.chat_ref, row.turn_ref) if row else None


async def title(db: AsyncSession, value: Value) -> str:
    """The optional explanation is visible only on the current accessible branch."""
    return (
        await db.scalar(
            text("""
        WITH RECURSIVE source AS (
          SELECT c.chat_ref,c.head_ref,c.title,o.turn_ref
          FROM dante.memory_habit_origin o
          JOIN dante.chat_conversation c USING(account_ref,chat_ref)
          JOIN dante.chat_turn original ON original.chat_ref=o.chat_ref AND original.turn_ref=o.turn_ref
          WHERE o.account_ref=:account AND o.self_person_ref=:person
            AND o.entry_ref=:entry AND o.revision=:revision AND NOT c.deleted AND NOT c.archived
          FOR SHARE OF c,original SKIP LOCKED
        ), lineage AS (
          SELECT t.chat_ref,t.turn_ref,t.parent_ref,t.status FROM dante.chat_turn t
          JOIN source s ON s.chat_ref=t.chat_ref AND s.head_ref=t.turn_ref
          UNION
          SELECT t.chat_ref,t.turn_ref,t.parent_ref,t.status FROM dante.chat_turn t
          JOIN lineage l ON l.chat_ref=t.chat_ref AND l.parent_ref=t.turn_ref
          WHERE l.status<>'deleted'
        )
        SELECT s.title FROM source s JOIN lineage l USING(chat_ref,turn_ref)
        WHERE l.status='completed'
    """),
            {
                "account": value.account_ref,
                "person": value.self_person_ref,
                "entry": value.entry_ref,
                "revision": value.revision,
            },
        )
        or ""
    )


async def forget(db: AsyncSession, owner: Owner, value: Value | None = None) -> None:
    stmt = delete(Value).where(
        Value.account_ref == owner.account_ref, Value.self_person_ref == owner.self_person_ref
    )
    if value is not None:
        stmt = stmt.where(Value.entry_ref == value.entry_ref, Value.revision == value.revision)
    removed = await db.scalar(stmt.returning(Value.entry_ref))
    if value is not None and removed != value.entry_ref:
        raise ValueError("stale_habit")


async def unlink(db: AsyncSession, owner: Owner, chat: UUID) -> None:
    await db.execute(
        delete(Origin).where(
            Origin.account_ref == owner.account_ref,
            Origin.self_person_ref == owner.self_person_ref,
            Origin.chat_ref == chat,
        )
    )


async def correct(
    db: AsyncSession, owner: Owner, value: Value, minute: int, revision: UUID, saved: datetime
) -> None:
    """Keep the original link if present. Never reacquire its chat during profile edits."""
    changed = await db.scalar(
        update(Value)
        .where(
            Value.account_ref == owner.account_ref,
            Value.self_person_ref == owner.self_person_ref,
            Value.entry_ref == value.entry_ref,
            Value.revision == value.revision,
            Value.semantic_version == 1,
            Value.generation <= owner.memory_generation,
        )
        .values(
            minute=minute,
            revision=revision,
            generation=owner.memory_generation,
            saved_at=saved,
            corrected=True,
        )
        .returning(Value.entry_ref)
    )
    if changed != value.entry_ref:
        raise ValueError("stale_habit")


async def save(
    db: AsyncSession,
    owner: Owner,
    *,
    habit: Habit,
    condition: Situation,
    minute: int,
    revision: UUID,
    saved: datetime,
    corrected: bool,
    source: tuple[UUID, UUID] | None,
    previous: Value | None = None,
) -> None:
    """Replace one revision atomically. No history or chat payload in personal storage."""
    entry = previous.entry_ref if previous else uuid7()
    if previous:
        await forget(db, owner, previous)
    key = {
        "account_ref": owner.account_ref,
        "self_person_ref": owner.self_person_ref,
        "entry_ref": entry,
        "revision": revision,
    }
    await db.execute(
        insert(Value).values(
            **key,
            habit=habit,
            condition=condition,
            minute=minute,
            corrected=corrected,
            saved_at=saved,
            generation=owner.memory_generation,
            semantic_version=1,
        )
    )
    if source:
        await db.execute(insert(Origin).values(**key, chat_ref=source[0], turn_ref=source[1]))
