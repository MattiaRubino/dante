"""Reference resolution within an already owned branch, independent of viewport."""

import re
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.dispatch import Resolution
from dante.modules.intelligence.application.intent import coverage
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from .contracts import ChatSend, problem
from .history import path

FIRST = re.compile(
    r"\b(?:prim[oa] (?:domanda|messaggio|risposta)|first (?:message|question|answer)|inizio (?:della |di questa )?(?:chat|conversazione))\b",
    re.I,
)


async def context(db: AsyncSession, chat: UUID, q: ChatSend) -> list[Turn]:
    history = await path(db, chat, q.parent, limit=24) if q.parent else []
    if q.quote or q.excerpt:
        if not (q.parent and q.quote and q.excerpt):
            raise problem("quote")
        quoted = next((t for t in history if t.turn_ref == q.quote), None)
        if not quoted and len(history) == 24:
            quoted = await ancestor(db, chat, q.parent, q.quote)
        if (
            not quoted
            # A local response can be quoted by another local request. Never
            # send its excerpt over a provider route, even on a distant branch.
            or (
                quoted.model == "boundary"
                and not isinstance(coverage(q.question, q.language, quoted=True), Resolution)
            )
            or quoted.status != "completed"
            or not quoted.answer
            or q.excerpt not in quoted.answer
        ):
            raise problem("quote")
    if q.parent and FIRST.search(q.question) and history[-1].parent_ref:
        root = await ancestor(db, chat, q.parent, None)
        if root:
            history.append(root)
    return history


async def ancestor(db: AsyncSession, chat: UUID, tip: UUID, ref: UUID | None) -> Turn | None:
    selected = await db.scalar(
        text("""
    WITH RECURSIVE chain AS (
        SELECT turn_ref,parent_ref FROM dante.chat_turn WHERE chat_ref=:chat AND turn_ref=:tip
        UNION ALL
        SELECT t.turn_ref,t.parent_ref FROM dante.chat_turn t JOIN chain ON t.turn_ref=chain.parent_ref
        WHERE t.chat_ref=:chat
    ) SELECT turn_ref FROM chain
      WHERE turn_ref=CAST(:ref AS uuid) OR (CAST(:ref AS uuid) IS NULL AND parent_ref IS NULL)
    """),
        {"chat": chat, "tip": tip, "ref": ref},
    )
    if selected is None:
        return None
    return (
        await db.scalars(select(Turn).where(Turn.chat_ref == chat, Turn.turn_ref == selected))
    ).one_or_none()
