"""Read a bounded, authorized path before assembling any provider payload."""

from dataclasses import dataclass, field
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.conversation import (
    CHOICE,
    REVIEW,
    RULES,
    STANDALONE,
    query_terms,
)
from dante.modules.intelligence.application.dispatch import Resolution
from dante.modules.intelligence.application.intent import coverage
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from .contracts import ChatSend, problem
from .history import path

RECENT = 24
MAX_SIGNALS = 48
# Route words are fixed application data. No user regular expression or SQL.
_STATE = r"\m(?:" + "|".join(RULES.values()) + r")\M"
# Do not let ordinary temporal expressions (e.g. "today") displace a
# distant prohibition. More than the protected capacity requires refocusing.
_PROTECTED = (
    r"\m(?:mai|vietat[oa]|evita|escludi|esclus[oa]|niente|senza|never|avoid|exclude|without|must|cannot|"
    r"non (?:fare|spostare|inviare|modificare|cancellare|cambiare)|do not|don.t|"
    + RULES["discussion"]
    + r")\M"
)
_OPTIONS = r"(\m[1-4A-D][.):]\s.*\m[2-4B-D][.):]\s|\m(option|opzione|proposta) [2-4B-D]\M)"


@dataclass(frozen=True, slots=True)
class Branch:
    rows: list[Turn] = field(repr=False)
    depth: dict[UUID, int]
    partial: bool
    overflow: bool
    quote: Turn | None = field(default=None, repr=False)
    dependencies: tuple[Turn, ...] = field(default=(), repr=False)


def fingerprint(row: Turn) -> bytes:
    # Transient comparison only. No user text or stand-alone fingerprints in logs/receipts.
    return sha256(
        repr(
            (
                row.parent_ref,
                row.question,
                row.answer,
                row.quotation,
                row.quote_ref,
                row.status,
                row.model,
                row.read_zone,
                row.timeline_action,
            )
        ).encode()
    ).digest()


async def unchanged(db: AsyncSession, chat: UUID, stamps: tuple[tuple[UUID, bytes], ...]) -> bool:
    if not stamps:
        return True
    expected = dict(stamps)
    rows = await db.scalars(
        select(Turn)
        .where(Turn.chat_ref == chat, Turn.turn_ref.in_(expected.keys()))
        .with_for_update(read=True)
    )
    return {r.turn_ref: fingerprint(r) for r in rows} == expected


# Walk only identifiers. Materialize text in Python for a bounded set of hits.
# depth is measured on the *original* branch, including local and stopped turns.
_DISTANT = text(r"""
WITH RECURSIVE chain AS (
    SELECT turn_ref,parent_ref,0 AS depth FROM dante.chat_turn
    WHERE chat_ref=:chat AND turn_ref=:tip
    UNION ALL
    SELECT t.turn_ref,t.parent_ref,c.depth+1 FROM dante.chat_turn t
    JOIN chain c ON t.turn_ref=c.parent_ref WHERE t.chat_ref=:chat
), scored AS MATERIALIZED (
    SELECT c.depth,c.turn_ref,c.parent_ref,
      CASE WHEN t.question ~* :signals THEN
          CASE WHEN t.question ~* :protected THEN 3
               WHEN t.question ~* :decision THEN 2 ELSE 1 END
          ELSE 0 END AS priority,
      CASE WHEN :ordinal THEN
          t.answer ~* :options OR t.question ~* :options
          OR t.question ~ '(^|[:,;])\s*[A-D]\s+.*[:,;]\s*[A-D]\s+'
          OR t.answer ~ '(^|[:,;])\s*[A-D]\s+.*[:,;]\s*[A-D]\s+'
          ELSE false END AS choices,
      CASE WHEN :terms='' OR (t.question || ' ' || t.answer) !~* :needle THEN 0 ELSE ts_rank(
          to_tsvector('simple', t.question || ' ' || t.answer),
          to_tsquery('simple',:terms)) END AS relevance
    FROM chain c JOIN dante.chat_turn t ON t.turn_ref=c.turn_ref AND t.chat_ref=:chat
    WHERE c.depth>=:recent AND t.status='completed' AND t.model<>'boundary' AND t.read_zone IS NULL AND t.timeline_action IS NULL
), protected AS (
    SELECT depth,priority FROM scored WHERE priority>0
    ORDER BY priority DESC, relevance DESC, depth LIMIT :marks
), hits AS (
    SELECT depth FROM scored WHERE relevance>0 OR choices
    ORDER BY choices DESC,relevance DESC, depth LIMIT 12
), selected AS (
    SELECT depth FROM protected
    UNION SELECT depth+1 FROM protected
    UNION SELECT depth-1 FROM protected
    UNION SELECT depth FROM hits
    UNION SELECT depth-1 FROM hits
    UNION SELECT depth+1 FROM hits
    UNION SELECT depth FROM (SELECT min(depth) AS depth FROM scored
        WHERE :review GROUP BY depth/16 ORDER BY depth LIMIT 12) samples
)
SELECT c.turn_ref,c.depth,(SELECT count(*) FROM protected WHERE priority=3) AS markers
FROM chain c WHERE c.parent_ref IS NULL OR c.turn_ref=CAST(:quote AS uuid)
 OR c.depth IN (SELECT depth FROM selected)
ORDER BY c.depth
""")


async def context(db: AsyncSession, chat: UUID, q: ChatSend) -> Branch:
    local = isinstance(coverage(q.question, q.language, quoted=bool(q.quote)), Resolution)
    if bool(q.quote) != bool(q.excerpt) or (q.quote and not q.parent):
        raise problem("quote")
    if not q.parent or ((local or STANDALONE.search(q.question)) and not q.quote):
        return Branch([], {}, False, False)
    rows = await path(db, chat, q.parent, limit=RECENT)
    depths = {r.turn_ref: j for j, r in enumerate(rows)}
    partial = bool(rows[-1].parent_ref)
    overflow = False
    if partial and (not local or q.quote not in depths):
        terms = " | ".join(query_terms(q.question))
        found = await db.execute(
            _DISTANT,
            {
                "chat": chat,
                "tip": q.parent,
                "quote": q.quote,
                "recent": RECENT,
                "signals": _STATE,
                "decision": r"\m(?:"
                + "|".join(v for k, v in RULES.items() if k != "exception")
                + r")\M",
                "protected": _PROTECTED,
                "options": _OPTIONS,
                "ordinal": bool(CHOICE.search(q.question)),
                "review": bool(REVIEW.search(q.question)),
                "terms": terms,
                "needle": "|".join(query_terms(q.question)),
                "marks": MAX_SIGNALS + 1,
            },
        )
        extra = {}
        for ref, depth, marks in found:
            overflow = marks > MAX_SIGNALS
            if ref not in depths:
                extra[ref] = depth
        if extra:
            loaded = await db.scalars(
                select(Turn).where(Turn.chat_ref == chat, Turn.turn_ref.in_(extra.keys()))
            )
            rows.extend(sorted(loaded, key=lambda r: extra[r.turn_ref]))
            depths.update(extra)
    quoted = None
    if q.quote and q.excerpt:
        quoted = next((r for r in rows if r.turn_ref == q.quote), None)
        if (
            not quoted
            or (
                (quoted.model == "boundary" or quoted.read_zone or quoted.timeline_action)
                and not local
            )
            or quoted.status != "completed"
            or not quoted.answer
            or q.excerpt not in quoted.answer
            # A pure repetition contains no other context to attribute.
            # Otherwise a repeated fragment cannot identify the intended passage.
            or (
                quoted.answer.find(q.excerpt) != quoted.answer.rfind(q.excerpt)
                and quoted.answer.replace(q.excerpt, "").strip()
            )
        ):
            raise problem("quote")
    # A previous quotation may target a source outside the new retrieval set.
    # Do not let a retained excerpt survive a removed or incompatible source.
    historical = [
        r
        for r in rows
        if r.quotation
        and r.model != "boundary"
        and not r.read_zone
        and not r.timeline_action
        and r.status == "completed"
    ]
    missing = {r.quote_ref for r in historical if r.quote_ref not in depths}
    extra_sources: tuple[Turn, ...] = ()
    if missing and partial:
        ancestors = await db.execute(
            text("""
            WITH RECURSIVE chain AS (
                SELECT turn_ref,parent_ref,0 AS depth FROM dante.chat_turn
                WHERE chat_ref=:chat AND turn_ref=:tip
                UNION ALL
                SELECT t.turn_ref,t.parent_ref,c.depth+1 FROM dante.chat_turn t
                JOIN chain c ON t.turn_ref=c.parent_ref WHERE t.chat_ref=:chat
            )
            SELECT turn_ref,depth FROM chain WHERE turn_ref=ANY(CAST(:refs AS uuid[]))
        """),
            {"chat": chat, "tip": q.parent, "refs": list(missing)},
        )
        older = dict(ancestors.tuples().all())
        depths.update(older)
        extra_sources = tuple(
            await db.scalars(
                select(Turn).where(Turn.chat_ref == chat, Turn.turn_ref.in_(older.keys()))
            )
        )
    available = {s.turn_ref: s for s in (*rows, *extra_sources)}
    for item in historical:
        origin = available.get(item.quote_ref) if item.quote_ref else None
        if (
            not origin
            or origin.status != "completed"
            or origin.model == "boundary"
            or origin.read_zone
            or origin.timeline_action
            or not origin.answer
            or not item.quotation
            or item.quotation not in origin.answer
            or depths[origin.turn_ref] <= depths[item.turn_ref]
        ):
            raise problem("quote")
    return Branch(rows, depths, partial, overflow, quoted, extra_sources)
