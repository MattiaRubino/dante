"""Read a bounded, authorized path before assembling any provider payload."""

from dataclasses import dataclass, field
from hashlib import sha256
from uuid import UUID, uuid7

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence.application.conversation import (
    CHALLENGE,
    CHOICE,
    REVIEW,
    RULES,
    STANDALONE,
)
from dante.modules.intelligence.application.dispatch import Resolution
from dante.modules.intelligence.application.evidence import dialogue_objective, plan_for_dialogue
from dante.modules.intelligence.application.intent import coverage
from dante.modules.intelligence.contracts.context import (
    ContextPlan,
    ContextResourceConstraints,
    RealityScope,
    RealityScopeKind,
)
from dante.modules.intelligence.contracts.retrieval import RetrievalPlan
from dante.modules.intelligence.home_gateway import LIMITS
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from . import clarification, presentation
from .contracts import ChatSend, problem
from .history import path
from .retrieval import BranchCut, candidates, capture

RECENT = 24
MAX_SIGNALS = 48
# Route words are fixed application data. No user regular expression or SQL.
_STATE = r"\m(?:" + "|".join(RULES.values()) + r")\M"
# Do not let ordinary temporal expressions (e.g. "today") displace a
# distant prohibition or decision. Both are mandatory in the reducer.
_PROTECTED = r"\m(?:" + CHALLENGE + r")\M"
_OPTIONS = r"(\m([1-9][0-9]{0,4}|[A-Z])[.):]\s.*\m([1-9][0-9]{0,4}|[A-Z])[.):]\s|\m(option|opzione|proposta) ([1-9][0-9]{0,4}|[A-Z])\M)"


@dataclass(frozen=True, slots=True)
class Acquisition:
    context: ContextPlan
    retrieval: RetrievalPlan


def acquisition(
    q: ChatSend, owner: UUID, work_id: UUID, *, purpose: str = "dialogue"
) -> Acquisition:
    needs = (uuid7(), uuid7())
    contract = ContextPlan(
        uuid7(),
        1,
        work_id,
        1,
        dialogue_objective(purpose),
        purpose,
        str(owner),
        RealityScope(RealityScopeKind.OPEN_WORLD_ASSERTION),
        str(q.id),
        ContextResourceConstraints(
            2 * (RECENT + 3 * MAX_SIGNALS + 64) + 1, LIMITS.input_bytes, LIMITS.input_bytes, 1
        ),
        needs,
        protected_need_ids=needs[:1],
        actor_binding=str(owner),
    )
    retrieval = plan_for_dialogue(contract)
    return Acquisition(contract, retrieval)


@dataclass(frozen=True, slots=True)
class Branch:
    rows: list[Turn] = field(repr=False)
    depth: dict[UUID, int]
    partial: bool
    overflow: bool
    quote: Turn | None = field(default=None, repr=False)
    dependencies: tuple[Turn, ...] = field(default=(), repr=False)
    cut: BranchCut | None = field(default=None, repr=False)
    acquisition: Acquisition | None = None
    lists: tuple[UUID, ...] | None = field(default=None, repr=False)


def fingerprint(row: Turn, *, current: bool = False) -> bytes:
    # Transient comparison only. No user text or stand-alone fingerprints in logs/receipts.
    return sha256(
        repr(
            (
                row.chat_ref,
                row.turn_ref,
                row.request_ref,
                row.parent_ref,
                row.expected_head,
                row.source_ref,
                row.request_language,
                row.view_zone_id,
                row.presentation_state if current else None,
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


async def unchanged(
    db: AsyncSession, chat: UUID, stamps: tuple[tuple[UUID, bytes], ...], cut: BranchCut | None
) -> bool:
    if cut and not await cut.current(db, chat):
        return False
    if not stamps:
        return True
    expected = dict(stamps)
    if len(expected) != len(stamps):
        return False
    rows = await db.scalars(
        select(Turn)
        .where(Turn.chat_ref == chat, Turn.turn_ref.in_(expected.keys()))
        .with_for_update(read=True)
        .execution_options(populate_existing=True)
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
      CASE WHEN t.question ~* :protected THEN 3
           WHEN t.question ~* :decision THEN 2
           WHEN t.question ~* :signals THEN 1 ELSE 0 END AS priority,
      CASE WHEN :ordinal THEN
          t.answer ~* :options OR t.question ~* :options
          OR t.question ~ '(^|[:,;])\s*[A-D]\s+.*[:,;]\s*[A-D]\s+'
          OR t.answer ~ '(^|[:,;])\s*[A-D]\s+.*[:,;]\s*[A-D]\s+'
          ELSE false END AS choices,
      coalesce(13-array_position(CAST(:matches AS uuid[]),c.turn_ref),0) AS relevance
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
SELECT c.turn_ref,c.depth,(SELECT count(*) FROM protected WHERE priority>=2) AS markers,
       (SELECT count(*) FROM scored WHERE choices) AS list_count
FROM chain c WHERE c.parent_ref IS NULL OR c.turn_ref=CAST(:quote AS uuid)
 OR c.turn_ref=ANY(CAST(:lists AS uuid[]))
 OR c.depth IN (SELECT depth FROM selected)
ORDER BY c.depth
""")


def _exact_passage(answer: str, excerpt: str) -> bool:
    # Pure repetition has no other context to attribute. Otherwise even
    # overlapping matches cannot identify the original occurrence.
    first = answer.find(excerpt)
    return (
        bool(excerpt.strip())
        and first >= 0
        and (first == answer.rfind(excerpt) or not answer.replace(excerpt, "").strip())
    )


async def context(
    db: AsyncSession, chat: UUID, q: ChatSend, *, owner: UUID, work_id: UUID, resume: bool = False
) -> Branch:
    local = isinstance(coverage(q.question, q.language, quoted=bool(q.quote)), Resolution)
    if bool(q.quote) != bool(q.excerpt) or (q.quote and not q.parent):
        raise problem("quote")
    if not q.parent or ((local or STANDALONE.search(q.question)) and not q.quote):
        return Branch([], {}, False, False)
    intent = acquisition(q, owner, work_id)
    cut = await capture(db, owner, q.id, chat, q.parent)
    rows = await path(db, chat, q.parent, limit=RECENT)
    depths = {r.turn_ref: j for j, r in enumerate(rows)}
    # An immediate answer can name just the topic. Recover its candidate sources
    # inside the same ancestor query even if neither is still recent.
    lists = None
    if (
        resume
        and not (q.source or q.quote or q.excerpt)
        and rows[0].turn_ref == q.parent == q.head
        and rows[0].model == "boundary"
        and not rows[0].timeline_action
        and clarification.reply_topic(q.question, q.language == "it")
    ):
        await db.refresh(rows[0], ["presentation_state"])
        lists = presentation.stored(rows[0].presentation_state).lists
    partial = bool(rows[-1].parent_ref)
    overflow = False
    if partial and (not local or q.quote not in depths):
        matches = await candidates(db, cut, q.question, RECENT)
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
                "matches": matches,
                "lists": list(lists or ()),
                "marks": MAX_SIGNALS + 1,
            },
        )
        extra = {}
        for ref, depth, marks, list_count in found:
            # The retrieval window cannot prove uniqueness if some competing
            # lists were omitted by the hits limit.
            overflow = marks > MAX_SIGNALS or list_count > 12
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
            or not _exact_passage(quoted.answer, q.excerpt)
        ):
            raise problem("quote")
    # A previous quotation may target a source outside the new retrieval set.
    # Do not let a retained excerpt survive a removed or incompatible source.
    historical = [
        r
        for r in rows
        if (r.quotation or r.quote_ref)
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
            ), lineage AS (
                SELECT turn_ref,depth FROM chain WHERE turn_ref=ANY(CAST(:refs AS uuid[]))
                UNION
                SELECT c.turn_ref,c.depth FROM lineage l
                JOIN dante.chat_turn t ON t.turn_ref=l.turn_ref AND t.chat_ref=:chat
                JOIN chain c ON c.turn_ref=t.quote_ref AND c.depth>l.depth
                WHERE t.status='completed' AND t.model<>'boundary'
                  AND t.timeline_action IS NULL AND t.read_zone IS NULL
            )
            SELECT turn_ref,depth FROM lineage
            WHERE NOT (turn_ref=ANY(CAST(:known AS uuid[]))) LIMIT :cap
        """),
            {
                "chat": chat,
                "tip": q.parent,
                "refs": list(missing),
                "known": list(depths),
                "cap": intent.retrieval.max_candidates + 1,
            },
        )
        older = dict(ancestors.tuples().all())
        if len(older) > intent.retrieval.max_candidates:
            raise problem("length", 422)
        depths.update(older)
        extra_sources = tuple(
            await db.scalars(
                select(Turn).where(Turn.chat_ref == chat, Turn.turn_ref.in_(older.keys()))
            )
        )
    available = {s.turn_ref: s for s in (*rows, *extra_sources)}
    for item in (*historical, *(row for row in extra_sources if row.quote_ref or row.quotation)):
        origin = available.get(item.quote_ref) if item.quote_ref else None
        if (
            not origin
            or origin.status != "completed"
            or origin.model == "boundary"
            or origin.read_zone
            or origin.timeline_action
            or not origin.answer
            or not item.quotation
            or not _exact_passage(origin.answer, item.quotation)
            or depths[origin.turn_ref] <= depths[item.turn_ref]
        ):
            raise problem("quote")
    if 2 * (len(rows) + len(extra_sources)) + 1 > intent.retrieval.max_candidates:
        overflow = True
    return Branch(rows, depths, partial, overflow, quoted, extra_sources, cut, intent, lists)
