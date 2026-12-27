"""Private current civil times. The caller serializes mutations on the context row."""

from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import Select, and_, delete, insert, select, text, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import MemoryHabitOriginRow as Origin
from dante.platform.database.mappings.chat import MemoryHabitRow as Value

from .habits import Statement
from .rules import Habit, Situation


def _authorized(
    owner: Owner,
    habit: Habit | None = None,
    situations: set[Situation] | None = None,
) -> Select[tuple[Value]]:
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
    return query.order_by(Value.habit, Value.condition).execution_options(populate_existing=True)


async def current(
    db: AsyncSession,
    owner: Owner,
    habit: Habit | None = None,
    situations: set[Situation] | None = None,
) -> list[Value]:
    return list(await db.scalars(_authorized(owner, habit, situations)))


async def with_origin_state(
    db: AsyncSession, owner: Owner, habit: Habit, situations: set[Situation]
) -> dict[str, tuple[Value, bool]]:
    """One read. A withdrawn optional origin changes the proof, never the saved value."""
    query = (
        _authorized(owner, habit, situations)
        .add_columns(Origin.entry_ref.is_not(None))
        .outerjoin(
            Origin,
            and_(
                Origin.account_ref == Value.account_ref,
                Origin.self_person_ref == Value.self_person_ref,
                Origin.entry_ref == Value.entry_ref,
                Origin.revision == Value.revision,
            ),
        )
    )
    return {entry.condition: (entry, linked) for entry, linked in await db.execute(query)}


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


async def titles(db: AsyncSession, owner: Owner, values: list[Value]) -> dict[UUID, str]:
    """Resolve only visible revisions, traversing each current chat branch once."""
    if not values:
        return {}
    if any(
        (v.account_ref, v.self_person_ref) != (owner.account_ref, owner.self_person_ref)
        for v in values
    ):
        raise ValueError("unrelated habit")
    rows = await db.execute(
        text("""
        WITH RECURSIVE wanted(entry_ref,revision) AS (
          SELECT * FROM unnest(CAST(:entries AS uuid[]),CAST(:revisions AS uuid[]))
        ), source AS (
          SELECT o.entry_ref,c.chat_ref,c.head_ref,c.title,o.turn_ref
          FROM wanted w JOIN dante.memory_habit_origin o USING(entry_ref,revision)
          JOIN dante.chat_conversation c USING(account_ref,chat_ref)
          JOIN dante.chat_turn original ON original.chat_ref=o.chat_ref AND original.turn_ref=o.turn_ref
          WHERE o.account_ref=:account AND o.self_person_ref=:person
            AND NOT c.deleted AND NOT c.archived
          FOR SHARE OF c,original SKIP LOCKED
        ), heads AS (
          SELECT DISTINCT chat_ref,head_ref FROM source
        ), lineage AS (
          SELECT t.chat_ref,t.turn_ref,t.parent_ref,t.status FROM dante.chat_turn t
          JOIN heads h ON h.chat_ref=t.chat_ref AND h.head_ref=t.turn_ref
          UNION
          SELECT t.chat_ref,t.turn_ref,t.parent_ref,t.status FROM dante.chat_turn t
          JOIN lineage l ON l.chat_ref=t.chat_ref AND l.parent_ref=t.turn_ref
          WHERE l.status<>'deleted'
        )
        SELECT s.entry_ref,s.title FROM source s JOIN lineage l USING(chat_ref,turn_ref)
        WHERE l.status='completed'
    """),
        {
            "account": owner.account_ref,
            "person": owner.self_person_ref,
            "entries": [v.entry_ref for v in values],
            "revisions": [v.revision for v in values],
        },
    )
    return {entry: title or "" for entry, title in rows}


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


async def replace_times(
    db: AsyncSession,
    owner: Owner,
    claims: tuple[Statement, ...],
    revision: UUID,
    saved: datetime,
    source: tuple[UUID, UUID],
) -> None:
    """Replace only the admitted slots, in one transaction under the owner lock."""
    slots = {(item.habit, item.condition) for item in claims}
    if not claims or len(slots) != len(claims):
        raise ValueError("unresolved_habit_slots")
    if any(item.variable_home for item in claims):
        slots.add(("lunch", "home"))
    rows = await db.execute(
        delete(Value)
        .where(
            Value.account_ref == owner.account_ref,
            Value.self_person_ref == owner.self_person_ref,
            Value.semantic_version == 1,
            Value.generation <= owner.memory_generation,
            tuple_(Value.habit, Value.condition).in_(slots),
        )
        .returning(Value.habit, Value.condition, Value.entry_ref)
    )
    existing = {(habit, condition): entry for habit, condition, entry in rows}
    await insert_times(
        db,
        owner,
        [(existing.get((item.habit, item.condition)) or uuid7(), item) for item in claims],
        revision=revision,
        saved=saved,
        source=source,
        corrected=False,
    )


async def insert_times(
    db: AsyncSession,
    owner: Owner,
    entries: list[tuple[UUID, Statement]],
    *,
    revision: UUID,
    saved: datetime,
    corrected: bool,
    source: tuple[UUID, UUID],
) -> None:
    """One insert per table. Converted legacy values remain insert-only."""
    keys = [
        {
            "account_ref": owner.account_ref,
            "self_person_ref": owner.self_person_ref,
            "entry_ref": entry,
            "revision": revision,
        }
        for entry, _ in entries
    ]
    await db.execute(
        insert(Value).values(
            [
                dict(
                    **key,
                    habit=claim.habit,
                    condition=claim.condition,
                    minute=claim.minute,
                    corrected=corrected,
                    saved_at=saved,
                    generation=owner.memory_generation,
                    semantic_version=1,
                )
                for key, (_, claim) in zip(keys, entries, strict=True)
            ]
        )
    )
    await db.execute(
        insert(Origin).values([dict(**key, chat_ref=source[0], turn_ref=source[1]) for key in keys])
    )
