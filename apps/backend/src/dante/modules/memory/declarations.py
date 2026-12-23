"""Revocable, current-branch habitual time declarations. No transcript or model authority."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation

from . import habits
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
    condition: Situation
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
    version: Literal[4]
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
            len({(p.habit, p.condition) for p in self.pointers}) != len(self.pointers)
            or len({p.turn for p in self.pointers}) != len(self.pointers)
            or len(set(self.restrictions)) != len(self.restrictions)
            or any(self.excludes(p.habit) for p in self.pointers)
        ):
            raise ValueError("invalid_scope")
        return self

    def excludes(self, habit: Habit) -> bool:
        return habit in self.restrictions

    def allows_joint_read(self, sources: tuple[Pointer, ...]) -> bool:
        """Only compare one habit within its governed, transient purpose."""
        if len(sources) != 2 or any(p not in self.pointers for p in sources):
            return False
        first, second = sources
        if first.habit != second.habit or self.excludes(first.habit):
            return False
        conditions = {first.condition, second.condition}
        if conditions == {"office", "home"}:
            return first.habit == "lunch" and not self.rejected
        return conditions in ({"office", "friday"}, {"home", "friday"})

    def forget_chat(self, chat: UUID) -> Policy:
        return self.model_copy(
            update={"pointers": tuple(p for p in self.pointers if p.chat != chat)}
        )

    def without(self, habit: Habit, condition: Situation | None = None) -> Policy:
        others = tuple(
            p
            for p in self.pointers
            if p.habit != habit or (condition is not None and p.condition != condition)
        )
        return self.model_copy(update={"pointers": others})

    def revise(self, item: Pointer) -> Policy:
        if self.excludes(item.habit):
            raise InvalidDecisionError
        others = self.without(item.habit, item.condition).pointers
        return self.model_copy(update={"pointers": (*others, item)})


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
    return decode(owner.declaration_control)


def store(owner: Owner, policy: Policy) -> None:
    owner.declaration_control = Policy.model_validate(policy.model_dump()).model_dump_json()


def change(policy: Policy, command: DeclarationControl) -> Policy:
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
        return policy.model_copy(update={"restrictions": HABITS, "pointers": ()})
    if op == "UNBLOCK_HABITS":
        if not policy.restrictions:
            raise InvalidDecisionError
        return policy.model_copy(update={"restrictions": ()})
    habit = command.habit or "lunch"
    item = next(
        (p for p in policy.pointers if p.habit == habit and p.condition == command.situation), None
    )
    if not item:
        raise InvalidDecisionError
    if op == "REMOVE":
        return policy.model_copy(
            update={"pointers": tuple(p for p in policy.pointers if p != item)}
        )
    if op != "CORRECT" or policy.excludes(habit):
        raise InvalidDecisionError
    return policy.revise(item.model_copy(update={"corrected": command.minute}))


async def read_item(db: AsyncSession, owner: Owner, item: Pointer) -> DeclarationView | None:
    # Never wait for a second conversation under the owner lock. Revalidate
    # lineage before materializing just this user's original declaration.
    source = (
        await db.execute(
            select(Conversation.head_ref, Conversation.title)
            .where(
                Conversation.chat_ref == item.chat,
                Conversation.account_ref == owner.account_ref,
                ~Conversation.deleted,
                ~Conversation.archived,
            )
            .with_for_update(skip_locked=True)
        )
    ).one_or_none()
    if not source or not source.head_ref:
        return None
    row = (
        await db.execute(
            text("""
        WITH RECURSIVE lineage AS (
          SELECT turn_ref,parent_ref FROM dante.chat_turn WHERE chat_ref=:chat AND turn_ref=:head
          UNION
          SELECT t.turn_ref,t.parent_ref FROM dante.chat_turn t
          JOIN lineage l ON l.parent_ref=t.turn_ref WHERE t.chat_ref=:chat
        )
        SELECT t.question,t.created_at FROM dante.chat_turn t JOIN lineage USING(turn_ref)
        WHERE t.turn_ref=:turn AND t.chat_ref=:chat AND t.status='completed' AND t.model='boundary'
          AND t.source_ref IS NULL AND t.quote_ref IS NULL AND t.quotation IS NULL
          AND t.timeline_action IS NULL AND t.proposal_revision IS NULL AND t.proposal_activity_ref IS NULL
          AND t.parent_ref IS NOT DISTINCT FROM t.expected_head
          AND EXISTS (SELECT 1 FROM dante.memory_receipt r WHERE r.account_ref=:account
              AND r.self_person_ref=:person AND r.request_ref=t.turn_ref AND r.action='SOURCE')
    """),
            {
                "chat": item.chat,
                "turn": item.turn,
                "head": source.head_ref,
                "account": owner.account_ref,
                "person": owner.self_person_ref,
            },
        )
    ).one_or_none()
    if not row:
        return None
    claim = habits.statement(row.question)
    if not claim or (claim.habit, claim.condition) != (item.habit, item.condition):
        return None
    return DeclarationView(
        condition=item.condition,
        habit=claim.habit,
        minute=claim.minute if item.corrected is None else item.corrected,
        source=source.title,
        recorded=row.created_at,
        corrected=item.corrected is not None,
    )


async def inventory(db: AsyncSession, owner: Owner) -> DeclarationPage:
    policy = await load(db, owner)
    items = [v for item in policy.pointers if (v := await read_item(db, owner, item))]
    common = None
    common_sources = tuple(
        p for p in policy.pointers if p.habit == "lunch" and p.condition in {"office", "home"}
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
