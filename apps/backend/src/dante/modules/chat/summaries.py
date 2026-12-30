"""Revocable topic-only recall. No raw cross-conversation messages leave PostgreSQL."""

import re
from dataclasses import dataclass
from hashlib import sha256
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from . import presentation

# Change with the policy that defines eligible sources and topic projection.
_POLICY = "home-topics/v1"
_REQUEST = re.compile(
    r"(?:riassumi(?:mi)? (?:l['\u2019]altra chat|la chat)|summari[sz]e (?:the )?(?:other )?chat)"
    r'(?: [«“"]([^»”"]{1,120})[»”"])?(?:,? (?:poi ti dico io|then wait))?[.!?]*',
    re.I,
)

# SQL returns closed labels only. The caller cannot supply a regex or a label.
_TOPICS = (
    (
        r"\m(cors[oi]|lezion[ei]|laboratori[oi]|courses?|lessons?|workshops?)\M",
        "corsi e lezioni",
        "courses and lessons",
    ),
    (
        r"\m(agenda|calendari[oi]|orari[oi]|settimana|calendar|schedules?|week)\M",
        "organizzazione del tempo",
        "scheduling",
    ),
    (
        r"\m(studio|studiare|esam[ei]|study|studying|exams?)\M",
        "studio ed esami",
        "study and exams",
    ),
    (r"\m(allenament[oi]|palestra|sport|workouts?|gym)\M", "allenamento", "exercise"),
    (r"\m(viaggi[oi]|vacanz[ae]|travel|trips?|holiday)\M", "viaggi", "travel"),
    (
        r"\m(lavoro|progett[oi]|riunion[ei]|work|projects?|meetings?)\M",
        "lavoro e progetti",
        "work and projects",
    ),
    (r"\m(ricett[ae]|cucina|cooking|recipes?)\M", "cucina", "cooking"),
)


@dataclass(frozen=True)
class Request:
    title: str | None


def recognize(question: str) -> Request | None:
    match = _REQUEST.fullmatch(" ".join(question.split()))
    return Request(match[1]) if match else None


def unavailable(it: bool) -> str:
    return (
        "Sintesi non disponibile. Nessuna azione avviata."
        if it
        else "Summary unavailable. No action started."
    )


async def source_key(
    db: AsyncSession, ctx: DanteContext, dest: Conversation, req: Request
) -> tuple[UUID, str] | None:
    account = ctx.principal.account_ref
    if dest.account_ref != account or dest.deleted or dest.archived or dest.isolated:
        return None
    # Destination is locked by the caller. Never wait on a second chat lock.
    generation = await db.scalar(
        select(Owner.memory_generation)
        .where(
            Owner.account_ref == account,
            Owner.self_person_ref == ctx.self_person_ref,
            Owner.memory_paused.is_not(True),
            Owner.chat_summaries.is_(True),
        )
        .with_for_update()
    )
    if not generation:
        return None
    scope = select(Conversation.chat_ref).where(
        Conversation.account_ref == account,
        Conversation.chat_ref != dest.chat_ref,
        Conversation.deleted.is_(False),
        Conversation.archived.is_(False),
        Conversation.isolated.is_not(True),
        Conversation.head_ref.is_not(None),
    )
    if req.title:
        scope = scope.where(func.lower(Conversation.title) == func.lower(req.title))
    candidates = list(await db.scalars(scope.limit(2)))
    if len(candidates) != 1:
        return None
    # Bind the locked version, even if a previous read populated the identity map.
    source = (
        await db.execute(
            select(Conversation.chat_ref, Conversation.head_ref, Conversation.revision)
            .where(Conversation.chat_ref == candidates[0], Conversation.chat_ref.in_(scope))
            .with_for_update(skip_locked=True)
        )
    ).one_or_none()
    if not source or not source.head_ref:
        return None
    key = sha256(
        repr(
            (
                _POLICY,
                account,
                generation,
                dest.chat_ref,
                source.chat_ref,
                source.head_ref,
                source.revision,
            )
        ).encode()
    ).hexdigest()
    return source.head_ref, key


async def prepare(
    db: AsyncSession, ctx: DanteContext, dest: Conversation, req: Request, it: bool
) -> tuple[str, str | None]:
    await db.refresh(dest, ["isolated"])
    source = await source_key(db, ctx, dest, req)
    if source is None:
        return (
            "Non posso individuare una chat disponibile. Controlla Memoria e isolamento oppure indica il titolo esatto tra virgolette."
            if it
            else "I can't identify an available chat. Check memory and isolation or give the exact title in quotes."
        ), None
    # Persist only a fallback and a version binding. The actual summary is
    # projected under fresh authority at read time and never becomes history.
    return unavailable(it), source[1]


async def project(
    db: AsyncSession, ctx: DanteContext, dest: Conversation, head: Turn
) -> str | None:
    it = head.request_language == "it"
    if (
        head.chat_ref != dest.chat_ref
        or head.status != "completed"
        or head.answer != unavailable(it)
        or head.model != "boundary"
    ):
        return None
    req = recognize(head.question)
    if not req:
        return None
    await db.refresh(head, ["presentation_state"])
    expected = presentation.stored(head.presentation_state).summary_key
    if not expected:
        return None
    source = await source_key(db, ctx, dest, req)
    if not source or source[1] != expected:
        return None
    # Only the active parent chain. Exclude quotations, regenerated text,
    # personal-memory proposals, receipts and prior summaries. Never read answers.
    ids = list(
        await db.scalars(
            text(r"""
        WITH RECURSIVE path AS (
          SELECT chat_ref,turn_ref,parent_ref,1 AS depth FROM dante.chat_turn
          WHERE turn_ref=:head AND status<>'deleted' AND chat_ref IN (
            SELECT chat_ref FROM dante.chat_conversation WHERE account_ref=:account AND head_ref=:head
              AND isolated IS NOT TRUE AND NOT archived AND NOT deleted)
          UNION ALL
          SELECT t.chat_ref,t.turn_ref,t.parent_ref,p.depth+1 FROM dante.chat_turn t
          JOIN path p ON p.chat_ref=t.chat_ref AND p.parent_ref=t.turn_ref WHERE p.depth<64 AND t.status<>'deleted'
        ), topics AS (
          SELECT pattern,idx FROM unnest(CAST(:patterns AS text[])) WITH ORDINALITY AS terms(pattern,idx)
        )
        SELECT idx FROM path p JOIN dante.chat_turn t USING(chat_ref,turn_ref)
        JOIN topics ON t.question ~* topics.pattern
        WHERE t.status='completed' AND t.quote_ref IS NULL AND t.source_ref IS NULL
          AND t.proposal_revision IS NULL AND t.availability_receipt IS NULL
          AND t.quotation IS NULL
          AND COALESCE(CAST(t.presentation_state AS jsonb)->>'summary_excluded','false')='false'
          AND COALESCE((
            SELECT r.action FROM dante.memory_receipt r WHERE r.account_ref=:account
              AND r.action IN ('PAUSE','RESUME') AND r.recorded_at<=t.created_at
            ORDER BY r.generation DESC LIMIT 1
          ),'RESUME')<>'PAUSE'
          AND (t.model<>'boundary' AND t.timeline_action IS NULL AND t.read_zone IS NULL
               OR CAST(t.timeline_action AS jsonb)->>'state'='course_list')
        GROUP BY idx ORDER BY count(*) DESC,min(p.depth),idx LIMIT 3
    """),
            {
                "head": source[0],
                "account": dest.account_ref,
                "patterns": [topic[0] for topic in _TOPICS],
            },
        )
    )
    if not ids:
        return None
    topics = ", ".join(_TOPICS[i - 1][1 if it else 2] for i in ids)
    return (
        f"Nella parte recente e accessibile dell\u2019altra chat hai parlato di {topics}. La sintesi è parziale. Nessuna azione avviata."
        if it
        else f"Recent accessible topics in the other chat included {topics}. This is a partial summary. No action started."
    )
