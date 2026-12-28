"""Personal controls and one-way conversion of previously admitted time declarations."""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid7

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.database.mappings.chat import MemoryHabitRow as HabitValue

from . import habit_store, habits
from .rules import DeclarationControl, Habit, Situation


class InvalidDecisionError(Exception):
    pass


class PreviousPointer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    condition: Literal["office", "home", "friday"]
    chat: UUID
    turn: UUID
    corrected: int | None = Field(default=None, ge=0, lt=1440, strict=True)


class PreviousPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    version: Literal[2]
    rejected: bool = False
    blocked: bool = False
    purchases: bool = False
    pointers: tuple[PreviousPointer, ...] = Field(default=(), max_length=3)


class OptInPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    version: Literal[1] = 1
    enabled: bool = False
    rejected: bool = False
    blocked: bool = False
    purchases: bool = False
    pointers: tuple[PreviousPointer, ...] = Field(default=(), max_length=3)


class Pointer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    habit: Habit
    condition: Literal["office", "home", "friday", "usual"]
    chat: UUID
    turn: UUID
    corrected: int | None = Field(default=None, ge=0, lt=1440, strict=True)


class PerHabitPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    version: Literal[3]
    rejected: bool = False
    restrictions: tuple[Habit, ...] = ()
    purchases: bool = False
    pointers: tuple[Pointer, ...] = ()


HABITS: tuple[Habit, ...] = ("wake", "rise", "breakfast", "lunch", "dinner", "bedtime")


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    version: Literal[4, 5]
    unconverted: int = Field(default=0, ge=0, le=24)
    rejected: bool = False
    restrictions: tuple[Habit, ...] = ()
    purchases: bool = False
    pointers: tuple[Pointer, ...] = ()
    periods_blocked: bool
    periods_rejected: bool
    periods_since: AwareDatetime | None = None

    @model_validator(mode="after")
    def unique(self) -> Policy:
        if (
            (self.version == 5 and self.pointers)
            or len({(p.habit, p.condition) for p in self.pointers}) != len(self.pointers)
            or len({p.turn for p in self.pointers}) != len(self.pointers)
            or len(set(self.restrictions)) != len(self.restrictions)
            or any(self.excludes(p.habit) for p in self.pointers)
        ):
            raise ValueError("invalid_scope")
        return self

    def excludes(self, habit: Habit) -> bool:
        return habit in self.restrictions

    @property
    def allows_period_inference(self) -> bool:
        return self.periods_rejected is False and self.periods_blocked is False

    def allows_common_time(self, habit: str) -> bool:
        # The only qualified across-location derivation. Direct declarations
        # and a requested day/place intersection are separate operations.
        return habit == "lunch" and habit not in self.restrictions and self.rejected is False

    def allows_joint_read(self, sources: tuple[HabitValue, ...]) -> bool:
        """Only compare one habit within its governed, transient purpose."""
        if len(sources) != 2:
            return False
        first, second = sources
        if (
            first.habit != second.habit
            or first.habit in self.restrictions
            or first.account_ref != second.account_ref
            or first.self_person_ref != second.self_person_ref
        ):
            return False
        conditions = {first.condition, second.condition}
        if conditions == {"office", "home"}:
            return self.allows_common_time(first.habit)
        return bool(conditions & {"office", "home"}) and bool(
            conditions.intersection(habits.WEEKDAYS)
        )


class DeclarationView(BaseModel):
    habit: Habit
    condition: Situation
    minute: int
    source: str
    recorded: datetime
    corrected: bool


class DeclarationPage(BaseModel):
    periods_blocked: bool
    periods_rejected: bool
    habits_blocked: bool
    rejected: bool
    blocked: bool
    purchases: bool
    restrictions: tuple[Habit, ...]
    items: list[DeclarationView]
    common_minute: int | None


def decode(raw: str | None) -> Policy:
    if raw is None:
        return Policy(version=4, periods_blocked=False, periods_rejected=False)
    try:
        try:
            return Policy.model_validate_json(raw)
        except ValueError:
            try:
                legacy = PerHabitPolicy.model_validate_json(raw)
            except ValueError:
                pass
            else:
                return Policy(
                    version=4,
                    periods_blocked=False,
                    periods_rejected=False,
                    restrictions=legacy.restrictions,
                    rejected=legacy.rejected,
                    purchases=legacy.purchases,
                    pointers=legacy.pointers,
                )
            old: PreviousPolicy | OptInPolicy
            try:
                old = PreviousPolicy.model_validate_json(raw)
            except ValueError:
                old = OptInPolicy.model_validate_json(raw)
        blocked = old.blocked or (isinstance(old, OptInPolicy) and not old.enabled)
        return Policy(
            version=4,
            periods_blocked=False,
            periods_rejected=False,
            restrictions=("lunch",) if blocked else (),
            rejected=old.rejected,
            purchases=old.purchases,
            pointers=()
            if blocked
            else tuple(
                Pointer(
                    habit="lunch",
                    condition=p.condition,
                    chat=p.chat,
                    turn=p.turn,
                    corrected=p.corrected,
                )
                for p in old.pointers
            ),
        )
    except ValueError as exc:
        raise InvalidDecisionError from exc


async def load(db: AsyncSession, owner: Owner) -> Policy:
    await db.refresh(owner, ["declaration_control"])
    policy = decode(owner.declaration_control)
    if policy.version == 5 or not policy.pointers:
        return policy
    # Readers that encounter v1-4 must serialize and recheck before converting.
    await db.refresh(
        owner, ["declaration_control", "memory_revision", "memory_generation"], with_for_update=True
    )
    policy = decode(owner.declaration_control)
    if policy.version == 5 or not policy.pointers:
        return policy
    revision = owner.memory_revision
    if not revision:
        raise InvalidDecisionError
    unavailable = 0
    # Validate the whole batch before writing, even if a caller handles contention.
    checked = [(item, await _legacy_source(db, owner, item)) for item in policy.pointers]
    for item, legacy in checked:
        if legacy is None:
            unavailable += 1
            continue
        await habit_store.insert_times(
            db,
            owner,
            [(uuid7(), habits.Statement(item.habit, item.condition, legacy.minute))],
            saved=legacy.recorded,
            revision=revision if legacy.corrected else legacy.source_revision,
            corrected=legacy.corrected,
            source=(item.chat, item.turn),
        )
    converted = policy.model_copy(update={"version": 5, "pointers": (), "unconverted": unavailable})
    store(owner, converted)
    await db.flush()
    return converted


def store(owner: Owner, policy: Policy) -> None:
    data = policy.model_dump()
    data["version"] = 5
    owner.declaration_control = Policy.model_validate(data).model_dump_json(exclude={"pointers"})


async def change(
    db: AsyncSession,
    owner: Owner,
    policy: Policy,
    command: DeclarationControl,
    revision: UUID,
    now: datetime,
) -> Policy:
    op = command.operation
    if op in {"REJECT", "ALLOW_INFERENCE"}:
        return policy.model_copy(update={"rejected": op == "REJECT"})
    if op in {"BLOCK_PURCHASE", "UNBLOCK_PURCHASE"}:
        return policy.model_copy(update={"purchases": op == "BLOCK_PURCHASE"})
    if op in {"REJECT_PERIODS", "ALLOW_PERIODS"}:
        if policy.periods_rejected == (op == "REJECT_PERIODS"):
            raise InvalidDecisionError
        return policy.model_copy(update={"periods_rejected": op == "REJECT_PERIODS"})
    if op in {"BLOCK_PERIODS", "UNBLOCK_PERIODS"}:
        if policy.periods_blocked == (op == "BLOCK_PERIODS"):
            raise InvalidDecisionError
        return policy.model_copy(update={"periods_blocked": op == "BLOCK_PERIODS"})
    if op == "BLOCK_HABITS":
        if set(policy.restrictions) == set(HABITS):
            raise InvalidDecisionError
        await habit_store.forget(db, owner)
        return policy.model_copy(update={"restrictions": HABITS})
    if op == "UNBLOCK_HABITS":
        if not policy.restrictions:
            raise InvalidDecisionError
        return policy.model_copy(update={"restrictions": ()})
    habit = command.habit or "lunch"
    if not command.situation or policy.excludes(habit):
        raise InvalidDecisionError
    items = await habit_store.current(db, owner, habit, {command.situation})
    if not items:
        raise InvalidDecisionError
    item = items[0]
    if op == "REMOVE":
        await habit_store.forget(db, owner, item)
    elif op == "CORRECT" and command.minute is not None:
        await habit_store.correct(db, owner, item, command.minute, revision, now)
    else:
        raise InvalidDecisionError
    return policy


class _LegacyTime(BaseModel):
    source_revision: UUID
    minute: int
    recorded: datetime
    corrected: bool


async def _legacy_source(db: AsyncSession, owner: Owner, item: Pointer) -> _LegacyTime | None:
    # Never wait for a second conversation under the owner lock. Revalidate
    # lineage before materializing just this user's original declaration.
    source = (
        await db.execute(
            select(Conversation.head_ref)
            .where(
                Conversation.chat_ref == item.chat,
                Conversation.account_ref == owner.account_ref,
                ~Conversation.deleted,
                ~Conversation.archived,
            )
            .with_for_update(skip_locked=True)
        )
    ).one_or_none()
    if not source and await db.scalar(
        select(Conversation.chat_ref).where(
            Conversation.chat_ref == item.chat,
            Conversation.account_ref == owner.account_ref,
            ~Conversation.deleted,
            ~Conversation.archived,
        )
    ):
        # Contention must roll back conversion rather than retire a valid pointer.
        raise InvalidDecisionError
    if not source or not source.head_ref:
        return None
    candidate = select(Turn.turn_ref).where(Turn.chat_ref == item.chat, Turn.turn_ref == item.turn)
    if not await db.scalar(candidate.with_for_update(read=True, skip_locked=True)):
        if await db.scalar(candidate):
            raise InvalidDecisionError
        return None
    row = (
        await db.execute(
            text("""
        WITH RECURSIVE lineage AS (
          SELECT turn_ref,parent_ref FROM dante.chat_turn
          WHERE chat_ref=:chat AND turn_ref=:head AND status<>'deleted'
          UNION
          SELECT t.turn_ref,t.parent_ref FROM dante.chat_turn t
          JOIN lineage l ON l.parent_ref=t.turn_ref WHERE t.chat_ref=:chat AND t.status<>'deleted'
        )
        SELECT t.question,t.created_at,r.revision FROM dante.chat_turn t JOIN lineage USING(turn_ref)
        JOIN dante.memory_receipt r ON r.account_ref=:account AND r.self_person_ref=:person
            AND r.request_ref=t.turn_ref AND r.action='SOURCE' AND r.generation<=:generation
        WHERE t.turn_ref=:turn AND t.chat_ref=:chat AND t.status='completed' AND t.model='boundary'
          AND t.source_ref IS NULL AND t.quote_ref IS NULL AND t.quotation IS NULL
          AND t.timeline_action IS NULL AND t.proposal_revision IS NULL AND t.proposal_activity_ref IS NULL
          AND t.parent_ref IS NOT DISTINCT FROM t.expected_head

    """),
            {
                "chat": item.chat,
                "turn": item.turn,
                "head": source.head_ref,
                "generation": owner.memory_generation,
                "account": owner.account_ref,
                "person": owner.self_person_ref,
            },
        )
    ).one_or_none()
    if not row:
        return None
    claim = habits.statement_v1(row.question)
    if not claim or (claim.habit, claim.condition) != (item.habit, item.condition):
        return None
    return _LegacyTime(
        source_revision=row.revision,
        minute=claim.minute if item.corrected is None else item.corrected,
        recorded=row.created_at,
        corrected=item.corrected is not None,
    )


async def inventory(db: AsyncSession, owner: Owner) -> DeclarationPage:
    policy = await load(db, owner)
    values = [
        entry
        for entry in await habit_store.current(db, owner)
        if entry.habit not in policy.restrictions
    ]
    titles = await habit_store.titles(db, owner, values)
    items = [
        DeclarationView.model_validate(
            {
                "habit": entry.habit,
                "condition": entry.condition,
                "minute": entry.minute,
                "recorded": entry.saved_at,
                "corrected": entry.corrected,
                "source": titles.get(entry.entry_ref, ""),
            }
        )
        for entry in values
    ]
    common = None
    common_sources = tuple(
        p for p in values if p.habit == "lunch" and p.condition in {"office", "home"}
    )
    if policy.allows_joint_read(common_sources):
        times = {v.condition: v.minute for v in items if v.habit == "lunch"}
        if "office" in times and times["office"] == times.get("home"):
            common = times["office"]
    return DeclarationPage(
        periods_blocked=policy.periods_blocked,
        periods_rejected=policy.periods_rejected,
        habits_blocked=set(policy.restrictions) == set(HABITS),
        rejected=policy.rejected,
        blocked=policy.excludes("lunch"),
        restrictions=policy.restrictions,
        purchases=policy.purchases,
        items=items,
        common_minute=common,
    )
