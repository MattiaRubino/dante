"""Revocable, current-branch lunch declarations. No transcript or model authority."""

import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation

from .admission import normalized
from .rules import DeclarationControl, Situation


class InvalidDecisionError(Exception):
    pass


class Pointer(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    condition: Situation
    chat: UUID
    turn: UUID
    corrected: int | None = Field(default=None, ge=0, lt=1440, strict=True)


class PreviousPolicy(BaseModel):
    """Version one used a blanket opt-in. Preserve all prior denials."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    version: Literal[1] = 1
    enabled: bool = False
    rejected: bool = False
    blocked: bool = False
    purchases: bool = False
    pointers: tuple[Pointer, ...] = Field(default=(), max_length=3)


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    version: Literal[2]
    rejected: bool = False
    blocked: bool = False
    purchases: bool = False
    pointers: tuple[Pointer, ...] = Field(default=(), max_length=3)

    @model_validator(mode="after")
    def unique(self) -> Policy:
        if len({p.condition for p in self.pointers}) != len(self.pointers):
            raise ValueError("invalid_scope")
        return self

    def forget_chat(self, chat: UUID) -> Policy:
        return self.model_copy(
            update={"pointers": tuple(p for p in self.pointers if p.chat != chat)}
        )

    def revise(self, item: Pointer) -> Policy:
        others = tuple(p for p in self.pointers if p.condition != item.condition)
        return self.model_copy(update={"pointers": (*others, item)})


class DeclarationView(BaseModel):
    condition: Situation
    minute: int
    source: str
    recorded: datetime
    corrected: bool


class DeclarationPage(BaseModel):
    rejected: bool
    blocked: bool
    purchases: bool
    items: list[DeclarationView]
    common_minute: int | None


async def load(db: AsyncSession, owner: Owner) -> Policy:
    await db.refresh(owner, ["declaration_control"])
    try:
        if owner.declaration_control is None:
            return Policy(version=2)
        try:
            return Policy.model_validate_json(owner.declaration_control)
        except ValueError:
            old = PreviousPolicy.model_validate_json(owner.declaration_control)
            return Policy(
                version=2,
                blocked=old.blocked or not old.enabled,
                rejected=old.rejected,
                purchases=old.purchases,
                pointers=old.pointers,
            )
    except ValueError as exc:
        raise InvalidDecisionError from exc


def store(owner: Owner, policy: Policy) -> None:
    owner.declaration_control = policy.model_dump_json()


def change(policy: Policy, command: DeclarationControl) -> Policy:
    op = command.operation
    if op in {"REJECT", "ALLOW_INFERENCE"}:
        return policy.model_copy(update={"rejected": op == "REJECT"})
    if op in {"BLOCK_PURCHASE", "UNBLOCK_PURCHASE"}:
        return policy.model_copy(update={"purchases": op == "BLOCK_PURCHASE"})
    if op in {"BLOCK", "UNBLOCK"}:
        if policy.blocked == (op == "BLOCK"):
            raise InvalidDecisionError
        return policy.model_copy(update={"blocked": op == "BLOCK", "pointers": ()})
    item = next((p for p in policy.pointers if p.condition == command.situation), None)
    if not item:
        raise InvalidDecisionError
    if op == "REMOVE":
        return policy.model_copy(
            update={"pointers": tuple(p for p in policy.pointers if p != item)}
        )
    if op != "CORRECT" or policy.blocked:
        raise InvalidDecisionError
    return policy.revise(item.model_copy(update={"corrected": command.minute}))


_WHEN: dict[str, Situation] = {
    "quando sono in ufficio": "office",
    "nei giorni in ufficio": "office",
    "in ufficio": "office",
    "a casa": "home",
    "quando sono a casa": "home",
    "il venerdì": "friday",
    "at the office": "office",
    "when i'm at the office": "office",
    "at home": "home",
    "on fridays": "friday",
}
_DECLARE = re.compile(
    r"(?:(?:da questo mese|da oggi|from now on|starting this month) )?("
    + "|".join(re.escape(s) for s in _WHEN)
    + r") (?:pranzo (?:sempre )?alle|i (?:always )?(?:have|eat) lunch at) ([01]?\d|2[0-3])(?:[:.]([0-5]\d))?(, a casa dipende|, at home it depends)?"
)


def condition(value: str | None) -> Situation | None:
    return _WHEN.get(value) if value else None


def statement(question: str) -> tuple[Situation, int] | None:
    if "?" in question or "\n" in question:
        return None
    match = _DECLARE.fullmatch(normalized(question))
    if not match or (match[4] and _WHEN[match[1]] != "office"):
        return None
    return _WHEN[match[1]], int(match[2]) * 60 + int(match[3] or 0)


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
          AND t.timeline_action IS NULL AND t.proposal_revision IS NULL
    """),
            {"chat": item.chat, "turn": item.turn, "head": source.head_ref},
        )
    ).one_or_none()
    if not row:
        return None
    claim = statement(row.question)
    if not claim or claim[0] != item.condition:
        return None
    return DeclarationView(
        condition=item.condition,
        minute=claim[1] if item.corrected is None else item.corrected,
        source=source.title,
        recorded=row.created_at,
        corrected=item.corrected is not None,
    )


async def inventory(db: AsyncSession, owner: Owner) -> DeclarationPage:
    policy = await load(db, owner)
    items = [v for item in policy.pointers if (v := await read_item(db, owner, item))]
    common = None
    if not policy.rejected and not policy.blocked:
        times = {v.condition: v.minute for v in items}
        if "office" in times and times["office"] == times.get("home"):
            common = times["office"]
    return DeclarationPage(
        rejected=policy.rejected,
        blocked=policy.blocked,
        purchases=policy.purchases,
        items=items,
        common_minute=common,
    )
