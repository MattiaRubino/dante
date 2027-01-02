"""PostgreSQL projections. Traverse only references before loading a bounded page of text."""

from contextlib import nullcontext
from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID, uuid7

from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import load_only, undefer

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.memory.owner import (
    MemoryConflictError,
    chat_result,
    prepare_chat_transition,
    withdraw_chat,
)
from dante.modules.temporal.placement_read import HistoricalPlacementSession
from dante.modules.watches.authority import Authority, WorkError
from dante.modules.watches.receipts import for_turn
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.observability.metrics import (
    EXPLANATION_TELEMETRY,
    ExplanationFamily,
    ExplanationTelemetry,
)

from . import (
    activity_time,
    facts,
    monthly_goal,
    move_receipt,
    occurrence_move,
    personal,
    preference_reason,
    preferences,
    presentation,
    presentation_retention,
    protected_content,
    quantity_reports,
    series_reason,
    summaries,
    week,
    weekly_goal,
)
from .access import private_read, series_slot_read
from .actions import Ticket, changed, instance_button, verified_action
from .availability import Historical
from .change_basis import Bundle
from .contracts import (
    ChatChange,
    ChatExchange,
    ChatItem,
    ChatLibrary,
    ChatOutcomeQuery,
    ChatOutcomeV1,
    ChatPage,
    ChatQuery,
    ChatReceipt,
    ChatWindow,
    MemoryPart,
    MovePart,
    OutcomePart,
    SyncHint,
    WatchPart,
    WatchView,
    problem,
)


async def owned(db: AsyncSession, owner: UUID, key: UUID) -> Conversation | None:
    return (
        await db.scalars(
            select(Conversation)
            .where(Conversation.account_ref == owner, Conversation.client_ref == key)
            # A preflight lookup can predate an archive, withdrawal or branch
            # change. Use the revision actually locked for both reads and writes.
            .execution_options(populate_existing=True)
            .with_for_update()
        )
    ).one_or_none()


async def withdrawn_basis(
    db: AsyncSession,
    ctx: DanteContext,
    key: UUID,
    dependencies: frozenset[UUID],
) -> frozenset[UUID]:
    """Fence chat contributions before local recomputation in this transaction.

    The caller supplies only the chat roots of an already authorized derivation.
    A surviving root never grants access to text, another chat or a new purpose.
    Independent measurements and adopted rules keep their own owner gates.
    """
    if not dependencies:
        return frozenset()
    # Refresh the locked destination even if this session previously loaded it.
    scope = await db.scalar(
        select(Conversation)
        .options(undefer(Conversation.isolated))
        .where(
            Conversation.account_ref == ctx.principal.account_ref,
            Conversation.client_ref == key,
            Conversation.deleted.is_(False),
            Conversation.archived.is_(False),
            Conversation.isolated.is_not(True),
        )
        .execution_options(populate_existing=True)
        .with_for_update()
    )
    if not scope or not scope.head_ref:
        return dependencies
    rows = await db.execute(
        text("""
        WITH RECURSIVE lineage AS (
          SELECT turn_ref,parent_ref,status FROM dante.chat_turn
          WHERE chat_ref=:chat AND turn_ref=:head AND status<>'deleted'
          UNION
          SELECT t.turn_ref,t.parent_ref,t.status FROM dante.chat_turn t
          JOIN lineage l ON t.turn_ref=l.parent_ref
          WHERE t.chat_ref=:chat AND t.status<>'deleted'
        )
        SELECT l.turn_ref, l.parent_ref,
          (t.answer IN (:it,:en) OR
           CAST(t.presentation_state AS jsonb)->>'summary_key' IS NOT NULL) AS summary,
          CASE WHEN (l.parent_ref IS NOT NULL AND p.status IS DISTINCT FROM 'completed')
                 OR p.answer IN (:it,:en)
                 OR CAST(p.presentation_state AS jsonb)->>'summary_key' IS NOT NULL
               THEN t.question END AS reply,
          p.status AS parent_status
        FROM lineage l
        JOIN dante.chat_turn t ON t.chat_ref=:chat AND t.turn_ref=l.turn_ref
        LEFT JOIN dante.chat_turn p ON p.chat_ref=:chat AND p.turn_ref=l.parent_ref
        WHERE l.status='completed' AND l.turn_ref=ANY(CAST(:dependencies AS uuid[]))
        """),
        {
            "chat": scope.chat_ref,
            "head": scope.head_ref,
            "dependencies": list(dependencies),
            "it": summaries.unavailable(True),
            "en": summaries.unavailable(False),
        },
    )
    # A short reply inherits the exact binding of its parent. A complete new
    # statement on the same branch does not. Recheck each binding once, without
    # retaining the projection or granting access to the originating proposal.
    live: set[UUID] = set()
    eligible: dict[UUID, bool] = {}
    for row in rows:
        binding = None
        if row.summary:
            binding = row.turn_ref
        elif row.reply and preferences.decision_on_proposal(row.reply):
            if row.parent_status != "completed":
                continue
            binding = row.parent_ref
        if binding is not None:
            if binding not in eligible:
                turn = await db.get(Turn, binding, populate_existing=True)
                eligible[binding] = (
                    turn is not None and await summaries.project(db, ctx, scope, turn) is not None
                )
            if not eligible[binding]:
                continue
        live.add(row.turn_ref)
    return dependencies.difference(live)


def item(c: Conversation, status: str) -> ChatItem:
    return ChatItem(
        id=c.client_ref,
        title=c.title,
        archived=c.archived,
        pinned=c.pinned,
        isolated=c.isolated is True,
        revision=c.revision,
        updated=c.updated_at,
        pending=status == "running",
        unread=status == "completed" and c.read_ref != c.head_ref,
        match=None,
        excerpt=None,
    )


# Resolve an authorized head before counting a position in the page. Keep
# point reads distinct even when PostgreSQL selects a generic prepared plan.
_HEADERS = """
    SELECT c.client_ref AS id, c.title, c.revision, c.pinned, COALESCE(c.isolated,false) AS isolated,
           c.archived, c.updated_at AS updated, (h.status='running') AS pending,
           (h.status='completed' AND c.read_ref IS DISTINCT FROM h.turn_ref) AS unread
"""
_HEAD_LOOKUP = """
    JOIN LATERAL (
        SELECT t.status, t.turn_ref FROM dante.chat_turn t
        WHERE t.chat_ref=c.chat_ref AND t.turn_ref=c.head_ref
        LIMIT 1
    ) h ON true
"""
_HEAD = " FROM dante.chat_conversation c " + _HEAD_LOOKUP
_VISIBLE = """
    WHERE c.account_ref=:owner AND NOT c.deleted AND c.head_ref IS NOT NULL
"""
_ORDER = " ORDER BY c.pinned DESC, c.updated_at DESC, c.chat_ref"
_LIST = _HEADERS + _HEAD + _VISIBLE + " AND c.archived=:archived"
_LIBRARY_PAGE = text(_LIST + _ORDER + " LIMIT 31 OFFSET :skip")
_THREAD_PAGE = text(_LIST + " AND c.client_ref=:within OFFSET :skip")

_MATCH = """
    ,m.turn_ref AS match, substring(m.body FROM greatest(1,m.pos-35) FOR 140) AS excerpt
"""
_CONTENT = """
        SELECT t.turn_ref, v.body, strpos(lower(v.body),lower(:needle)) AS pos
        FROM dante.chat_turn t
        CROSS JOIN LATERAL (SELECT t.question || ' ' || coalesce(t.answer,'') AS body) v
        WHERE t.chat_ref=c.chat_ref AND t.status<>'deleted' AND strpos(lower(v.body),lower(:needle))>0
        ORDER BY t.turn_ref DESC
"""
_THREAD_SEARCH = text(
    _HEADERS
    + _MATCH
    + _HEAD
    + " JOIN LATERAL ("
    + _CONTENT
    + " LIMIT 31 OFFSET :skip) m ON true"
    + _VISIBLE
    + " AND c.client_ref=:within ORDER BY m.turn_ref DESC"
)

# Both archive states have the same ordering within the owner's index.
# Merge the two ordered streams. Keep the newest matching turn of each
# conversation (even for a matching title), and offset only after merging.
_SEARCH_HITS = (
    _HEADERS
    + ", c.chat_ref"
    + _MATCH
    + _HEAD
    + " LEFT JOIN LATERAL ("
    + _CONTENT
    + " LIMIT 1) m ON true"
    + _VISIBLE
    + " AND (m.turn_ref IS NOT NULL OR strpos(lower(c.title),lower(:needle))>0)"
)
# Include all peers at the boundary before ordering ties by chat_ref.
_PREFIX = " ORDER BY c.pinned DESC,c.updated_at DESC FETCH FIRST :prefix ROWS WITH TIES"
_ACTIVE = _SEARCH_HITS + " AND NOT c.archived" + _PREFIX
_ARCHIVED = _SEARCH_HITS + " AND c.archived" + _PREFIX
_LIBRARY_SEARCH = text(
    "".join(
        (
            """SELECT id, title, revision, pinned, isolated, archived,
                  updated, pending, unread, match, excerpt
           FROM ((""",
            _ACTIVE,
            ") UNION ALL (",
            _ARCHIVED,
            """)) hits
           ORDER BY pinned DESC, updated DESC, chat_ref
           LIMIT 31 OFFSET :skip""",
        )
    )
)


async def library(db: AsyncSession, owner: UUID, q: ChatQuery) -> ChatLibrary:
    if isinstance(db, HistoricalPlacementSession):
        raise problem("unavailable", 503)
    protected_content.require_noncredential(q.query)
    await db.flush()
    if q.query:
        statement = _THREAD_SEARCH if q.within is not None else _LIBRARY_SEARCH
    else:
        statement = _THREAD_PAGE if q.within is not None else _LIBRARY_PAGE
    rows = await db.execute(
        statement,
        {
            "owner": owner,
            "within": q.within,
            "needle": q.query,
            "archived": q.archived,
            "skip": q.offset,
            "prefix": q.offset + 31,
        },
    )
    hits = [ChatItem.model_validate(dict(r)) for r in rows.mappings()]
    return ChatLibrary(items=hits[:30], more=len(hits) > 30)


async def tip_for(db: AsyncSession, chat: UUID, branch: UUID) -> UUID:
    tip = await db.scalar(
        text("""
    WITH RECURSIVE tree AS (
        SELECT turn_ref FROM dante.chat_turn WHERE chat_ref=:chat AND turn_ref=:branch
        UNION ALL
        SELECT t.turn_ref FROM dante.chat_turn t JOIN tree ON t.parent_ref=tree.turn_ref WHERE t.chat_ref=:chat
    ) SELECT turn_ref FROM tree ORDER BY turn_ref DESC LIMIT 1
    """),
        {"chat": chat, "branch": branch},
    )
    if not isinstance(tip, UUID):
        raise problem("missing", 404)
    return tip


# Never trust a cursor as a new root. Follow this tip until membership
# is proven. From that point walk only the requested number of ancestors.
_PAGE_QUERY = """
    WITH RECURSIVE chain AS (
        SELECT turn_ref,parent_ref,0 AS depth,
            CASE WHEN CAST(:cursor AS uuid) IS NULL THEN CAST(:count AS integer) - 1
                 WHEN turn_ref=:cursor THEN CASE WHEN :forward THEN 0 ELSE :count END
            END AS remaining
        FROM dante.chat_turn WHERE chat_ref=:chat AND turn_ref=:tip
        UNION ALL
        SELECT t.turn_ref,t.parent_ref,chain.depth+1,
            CASE WHEN t.turn_ref=:cursor THEN CASE WHEN :forward THEN 0 ELSE :count END
                 ELSE chain.remaining-1 END
        FROM dante.chat_turn t JOIN chain ON t.turn_ref=chain.parent_ref
        WHERE t.chat_ref=:chat AND (chain.remaining IS NULL OR chain.remaining>0)
    )
    SELECT turn_ref FROM chain WHERE CAST(:cursor AS uuid) IS NULL OR
        (CASE WHEN :forward THEN -depth ELSE depth END) >
        (SELECT CASE WHEN :forward THEN -depth ELSE depth END FROM chain WHERE turn_ref=:cursor)
    ORDER BY CASE WHEN :forward THEN -depth ELSE depth END LIMIT :count
"""


async def path(
    db: AsyncSession,
    chat: UUID,
    tip: UUID,
    cursor: UUID | None = None,
    forward: bool = False,
    limit: int = 21,
) -> list[Turn]:
    # Only IDs pass through recursive work tables. No off-branch prompt or answer leaves SQL.
    ids = list(
        await db.scalars(
            text(_PAGE_QUERY),
            {"chat": chat, "tip": tip, "cursor": cursor, "forward": forward, "count": limit},
        )
    )
    if not ids:
        raise problem("missing", 404)
    records = {
        t.turn_ref: t
        for t in await db.scalars(select(Turn).where(Turn.chat_ref == chat, Turn.turn_ref.in_(ids)))
    }
    return [records[i] for i in ids]


async def outcome(
    db: AsyncSession,
    owner: UUID,
    q: ChatOutcomeQuery,
    *,
    person: UUID | None = None,
    viewer_zone: str | None = None,
    authority: Authority | None = None,
) -> ChatOutcomeV1:
    """No recovery worker, dispatch, prompt reconstruction or read acknowledgement."""
    if isinstance(db, HistoricalPlacementSession):
        raise problem("unavailable", 503)
    return await _outcome(db, owner, q, person=person, viewer_zone=viewer_zone, authority=authority)


async def recovered_outcome(
    live: AsyncSession,
    copy: AsyncSession,
    ctx: DanteContext,
    idle: int,
    q: ChatOutcomeQuery,
) -> ChatOutcomeV1:
    """A retained fact never restores a deleted conversation or its reader's authority.

    The host supplies two short transactions. Only the current owner can
    authorize release. Do not lock it across a read of the isolated copy.
    """
    if isinstance(live, HistoricalPlacementSession) or not isinstance(
        copy, HistoricalPlacementSession
    ):
        raise problem("unavailable", 503)
    owner = ctx.principal.account_ref
    accessible = (
        select(Turn.turn_ref)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .where(
            Conversation.account_ref == owner,
            Conversation.client_ref == q.id,
            Conversation.deleted.is_(False),
            Turn.request_ref == q.request,
            Turn.status != "deleted",
        )
    )
    async with private_read(live, ctx, idle, uuid7(), ReadOperation.RECEIPT):
        turn = await live.scalar(accessible)
        if turn is None:
            raise problem("missing", 404)
        result = await _outcome(
            copy, owner, q, person=ctx.self_person_ref, viewer_zone=None, authority=None
        )
        if (
            result.turn != turn
            or await live.scalar(accessible.with_for_update(read=True, of=Conversation)) != turn
        ):
            raise problem("missing", 404)
        return result


async def _outcome(
    db: AsyncSession,
    owner: UUID,
    q: ChatOutcomeQuery,
    *,
    person: UUID | None,
    viewer_zone: str | None,
    authority: Authority | None,
) -> ChatOutcomeV1:
    # A single scoped read. The text is used only to compare a local action
    # to the displayed turn, never sent through the outcome protocol.
    isolated = isinstance(db, HistoricalPlacementSession)
    query = (
        select(Turn)
        .options(
            load_only(
                Turn.turn_ref,
                Turn.status,
                Turn.timeline_action,
                Turn.availability_receipt,
                Turn.chat_ref,
                Turn.parent_ref,
                Turn.finished_at,
                Turn.proposal_activity_ref,
                Turn.proposal_revision,
                Turn.read_zone,
                Turn.request_ref,
                Turn.expected_head,
                Turn.source_ref,
                Turn.quote_ref,
                Turn.quotation,
                Turn.created_at,
                Turn.request_language,
                Turn.view_zone_id,
                Turn.question,
                Turn.answer,
            )
        )
        .execution_options(populate_existing=True)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .where(
            Conversation.account_ref == owner,
            Conversation.client_ref == q.id,
            Conversation.deleted.is_(False),
            Turn.request_ref == q.request,
            Turn.status != "deleted",
        )
    )
    if not isolated:
        query = query.with_for_update(read=True, of=Conversation)
    row = await db.scalar(query)
    if row is None:
        raise problem("missing", 404)
    turn, state, raw = row.turn_ref, row.status, row.availability_receipt
    conversation, parent, finished = row.chat_ref, row.parent_ref, row.finished_at
    target, revision, zone = row.proposal_activity_ref, row.proposal_revision, row.read_zone
    action = verified_action(row) if state == "completed" else None
    try:
        watches = () if isolated else await for_turn(db, authority, owner, turn)
    except WorkError as exc:
        raise problem("unavailable", 503) from exc
    if any(w.request != q.request or w.turn != turn for w in watches):
        raise problem("unavailable", 503)
    parts: list[OutcomePart] = [
        WatchPart(
            kind="watch",
            clause=w.clause,
            as_of=w.decided,
            admission="ACCEPTED",
            current=WatchView.model_validate(
                {
                    "ref": w.watch,
                    "revision": w.revision,
                    "state": w.state,
                    "deadline": w.deadline,
                    "card_ref": w.card,
                }
            ),
        )
        for w in watches
    ]
    sync: list[SyncHint] = []
    if not isolated and changed(action):
        sync.extend(("timeline", "plan"))
    # No previews or derived state on a copy with unknown subsequent history.
    if (
        state == "completed"
        and person is not None
        and finished is not None
        and (not isolated or isinstance(action, occurrence_move.Applied))
    ):
        offers: tuple[occurrence_move.Offer, ...] = ()
        if isinstance(action, occurrence_move.Offer):
            offers = (action,)
        elif isinstance(action, week.Proposal):
            offers = tuple(c.instance for c in action.choices if c.instance is not None)
        if offers:
            for offer in offers:
                if (offer.owner, offer.actor, offer.conversation, offer.proposal) != (
                    owner,
                    person,
                    conversation,
                    turn,
                ):
                    raise problem("conflict")
            parts.append(
                MovePart(
                    kind="move",
                    clause=turn,
                    as_of=finished,
                    result="awaiting_confirmation",
                    evidence_ref=None,
                )
            )
        elif isinstance(action, occurrence_move.Applied):
            committed = current = None
            if parent and action.operation == f"chat:{turn}":
                committed, current = await move_receipt.committed_move(
                    db,
                    owner,
                    person,
                    turn,
                    parent,
                    action.placement,
                    include_current=q.include_current,
                    viewer_zone=viewer_zone,
                )
            parts.append(
                MovePart(
                    kind="move",
                    clause=turn,
                    as_of=committed or finished,
                    result="committed" if committed else "uncertain",
                    **({"current": current} if q.include_current else {}),
                    evidence_ref=None,
                )
            )
        elif (
            raw is None
            and zone is not None
            and (
                action is None
                or (isinstance(action, Ticket) and action.state == "pending")
                or (
                    isinstance(action, Bundle)
                    and action.state == "applied"
                    and action.applied_turn == turn
                    and action.owner == owner
                    and action.actor == person
                    and len(action.steps) == 1
                    and action.steps[0].change.kind == "routine"
                )
            )
        ):
            # A calendar preview or applied series can accompany the independent memory
            # receipt. Only the owner's committed receipt permits a sync hint.
            if target is not None and revision is not None:
                parts.append(
                    MemoryPart(
                        kind="memory",
                        clause=turn,
                        as_of=finished,
                        result="candidate",
                        controlled_ref=None,
                    )
                )
            else:
                personal = action.personal if isinstance(action, Bundle) else None
                try:
                    memory = await chat_result(
                        db,
                        owner,
                        person,
                        turn,
                        expected=((personal.revision, personal.result) if personal else None),
                    )
                except MemoryConflictError as exc:
                    raise problem("unavailable", 503) from exc
                if memory is not None:
                    result, recorded = memory
                    sync.append("memory")
                    # V1 has no "resumed" result. Refresh without inventing an adoption.
                    if result not in {"resumed", "source"}:
                        parts.append(
                            MemoryPart.model_validate(
                                {
                                    "kind": "memory",
                                    "clause": turn,
                                    "as_of": recorded,
                                    "result": result,
                                    "controlled_ref": None,
                                }
                            )
                        )
    if watches:
        sync.append("watches")
    if not isolated and raw is not None:
        receipt = Historical.load(raw)
        receipt.check_history(row)
        if watches:
            terms = receipt.offer
            if (
                len(watches) != 1
                or not terms
                or not receipt.conditional
                or not receipt.ingress
                or watches[0].epoch != receipt.ingress.epoch
                or not watches[0].matches_offer(
                    receipt.conditional.clause,
                    terms.span.start,
                    terms.span.end,
                    terms.minutes * 60,
                    terms.span.zone,
                    terms.deadline,
                    terms.cadence * 60,
                )
            ):
                raise problem("unavailable", 503)
        parts.insert(0, receipt.reading)
        if receipt.conditional and not watches:
            parts.append(receipt.conditional)
    return ChatOutcomeV1.model_validate(
        {
            "version": 1,
            "id": q.id,
            "request": q.request,
            "turn": turn,
            "turn_state": state,
            "parts": parts,
            "sync": sync,
        }
    )


async def window(
    db: AsyncSession,
    owner: UUID,
    q: ChatWindow,
    *,
    session: UUID | None = None,
    ctx: DanteContext | None = None,
    surface: UUID | None = None,
    idle: int | None = None,
) -> ChatPage:
    if isinstance(db, HistoricalPlacementSession):
        raise problem("unavailable", 503)
    c = await owned(db, owner, q.id)
    if not c or c.deleted or not c.head_ref:
        raise problem("missing", 404)
    if q.before and q.after:
        raise problem("cursor")
    tip = await tip_for(db, c.chat_ref, q.branch) if q.branch else c.head_ref
    rows = (await path(db, c.chat_ref, tip, q.before or q.after, bool(q.after)))[:20]
    # A hit can be many pages from the leaf. Anchor the first read at the hit
    # while retaining the leaf as the continuation point for the next turn.
    if q.branch and not q.before and not q.after and not any(r.turn_ref == q.branch for r in rows):
        rows = await path(db, c.chat_ref, q.branch, limit=20)
    if not q.after:
        rows.reverse()
    parents = {r.parent_ref for r in rows}
    variants: dict[UUID | None, list[UUID]] = {}
    for parent, ref in await db.execute(
        select(Turn.parent_ref, Turn.turn_ref)
        .where(
            Turn.chat_ref == c.chat_ref,
            Turn.parent_ref.in_([p for p in parents if p])
            | (Turn.parent_ref.is_(None) if None in parents else False),
        )
        .order_by(Turn.turn_ref)
    ):
        variants.setdefault(parent, []).append(ref)
    head = await db.get(Turn, c.head_ref)
    if not head or head.chat_ref != c.chat_ref:
        raise problem("missing", 404)
    await db.refresh(c, ["isolated"])
    brief = None
    activity_options = None
    if (
        ctx
        and ctx.principal.account_ref == owner
        and session == ctx.principal.auth_session_ref
        and tip == c.head_ref == rows[-1].turn_ref
    ):
        brief = await summaries.project(db, ctx, c, head)
        if brief is None:
            brief = await personal.project(db, ctx, c, head)
        if (
            idle is not None
            and not c.archived
            and not brief
            and head.model == "boundary"
            and head.status == "completed"
            and head.read_zone == ctx.effective_zone_id
            and not (head.quote_ref or head.quotation or head.source_ref)
        ):
            await db.refresh(head, ["presentation_state"])
            binding = presentation.stored(head.presentation_state)
            scope, month = binding.activity_time, binding.recorded_month
            if (
                binding.quantity_reply
                and binding.summary_excluded
                and not binding.memory_boundary
                and head.parent_ref == head.expected_head
                and not head.timeline_action
            ):
                async with private_read(
                    db,
                    ctx,
                    idle,
                    head.turn_ref,
                    ReadOperation.HISTORY,
                    also=(ReadOperation.DAY, ReadOperation.OBJECTIVES),
                ):
                    # owned() holds the conversation FOR UPDATE through this
                    # projection. The active tip and archive checks above use
                    # that locked revision. Source and session checks remain live.
                    brief = await quantity_reports.project_total(
                        db, ctx, head, idle, binding.quantity_reply
                    )
            elif binding.reason_for and binding.reason_for == head.parent_ref == head.expected_head:
                family = None
                started = perf_counter()
                async with private_read(db, ctx, idle, head.turn_ref, ReadOperation.HISTORY):
                    state = await db.scalar(
                        select(Turn.presentation_state).where(
                            Turn.chat_ref == c.chat_ref,
                            Turn.turn_ref == binding.reason_for,
                            Turn.status == "completed",
                            Turn.model == "boundary",
                            Turn.read_zone == ctx.effective_zone_id,
                            Turn.source_ref.is_(None),
                            Turn.quote_ref.is_(None),
                            Turn.quotation.is_(None),
                            Turn.timeline_action.is_(None),
                        )
                    )
                    previous = presentation.stored(state)
                    # Only the authorized parent reveals whether this is
                    # derived from a slot. Do not require calendar access
                    # for an independent habit or direct preference.
                    async with (
                        series_slot_read(db, ctx, idle, head.turn_ref)
                        if previous.slot_proof
                        else nullcontext()
                    ):
                        if previous.habit_basis:
                            family = ExplanationFamily.HABIT
                            brief = await personal.explain(
                                db,
                                ctx,
                                binding.reason_for,
                                previous.habit_basis,
                                head.question,
                                head.request_language == "it",
                            )
                        elif (
                            previous.slot_proof
                            and series_reason.requested(head.question)
                            and not preference_reason.asks_for_period(head.question)
                        ):
                            family = ExplanationFamily.SERIES_SLOT
                            brief = await previous.slot_proof.project(
                                db,
                                ctx,
                                binding.reason_for,
                                head.request_language == "it",
                            )
                        elif previous.preference_proof:
                            family = ExplanationFamily.PREFERENCE
                            brief = await previous.preference_proof.project(
                                db,
                                ctx,
                                binding.reason_for,
                                head.request_language == "it",
                                head.question,
                                at=previous.slot_proof.start if previous.slot_proof else None,
                            )
                telemetry = db.info.get(EXPLANATION_TELEMETRY)
                if family and isinstance(telemetry, ExplanationTelemetry):
                    telemetry.record(
                        family, bool(brief and brief != head.answer), perf_counter() - started
                    )
            elif binding.weekly_goal:
                if (
                    binding.summary_excluded
                    and not (scope or month or head.timeline_action)
                    and head.parent_ref == head.expected_head
                ):
                    async with private_read(
                        db, ctx, idle, head.turn_ref, ReadOperation.SESSIONS
                    ) as grant:
                        weekly = await weekly_goal.project(
                            db,
                            ctx,
                            idle,
                            head.turn_ref,
                            binding.weekly_goal,
                            datetime.now(UTC),
                            head.request_language == "it",
                            access=grant,
                        )
                        brief, activity_options = weekly.text, weekly.options
            elif bool(scope) != bool(month):
                async with private_read(
                    db, ctx, idle, head.turn_ref, ReadOperation.SESSIONS
                ) as grant:
                    it = head.request_language == "it"
                    if scope:
                        brief, activity_options = await activity_time.project(
                            db, ctx, scope, it, datetime.now(UTC), work=head.turn_ref, access=grant
                        )
                    elif month and month.day == 1 and binding.monthly_goal:
                        result = await monthly_goal.project(
                            db,
                            ctx,
                            idle,
                            head.turn_ref,
                            month,
                            binding.monthly_goal,
                            datetime.now(UTC),
                            it,
                            access=grant,
                        )
                        brief = result.text
                    elif month and month.day == 1:
                        brief = await facts.answer(
                            db,
                            ctx,
                            facts.Question(ReadOperation.SESSIONS, month),
                            it,
                            datetime.now(UTC),
                            work=head.turn_ref,
                            access=grant,
                        )
    page = ChatPage(
        item=item(c, head.status),
        head=c.head_ref,
        tip=tip,
        older=bool(rows[0].parent_ref),
        newer=rows[-1].turn_ref != tip,
        turns=[
            ChatExchange(
                id=r.turn_ref,
                request=r.request_ref,
                parent=r.parent_ref,
                question=r.question,
                answer=(brief if brief and r.turn_ref == c.head_ref else r.answer)
                if r.status == "completed"
                else None,
                status=r.status,
                quote=r.quote_ref,
                excerpt=r.quotation,
                activity_options=activity_options if r.turn_ref == c.head_ref else None,
                instance_decision=bool(
                    not c.archived
                    and r.status == "completed"
                    and tip == c.head_ref == r.turn_ref
                    and instance_button(r, session, c.revision)
                ),
                variants=variants[r.parent_ref],
                created=r.created_at,
                finished=r.finished_at,
            )
            for r in rows
        ],
    )

    if (
        surface is not None
        and ctx is not None
        and session == ctx.principal.auth_session_ref
        and tip == c.head_ref == rows[-1].turn_ref
    ):
        offered = presentation.manifest(c, head, ctx, surface)
        if offered is not None:
            page.presentation = offered
    return page


async def change(db: AsyncSession, owner: UUID, m: ChatChange) -> ChatReceipt:
    protected_content.require_noncredential(m.title)
    c = await owned(db, owner, m.id)
    if not c or c.deleted:
        raise problem("missing", 404)
    result = ChatReceipt(id=m.id, turn=c.head_ref, state=m.action)
    if m.action in ("stop", "read"):
        if not c.head_ref or m.turn != c.head_ref:
            raise problem("conflict")
        head = await db.get(Turn, c.head_ref, with_for_update=True)
        if not head or head.chat_ref != c.chat_ref:
            raise problem("missing", 404)
        if m.action == "stop" and head.status == "running":
            head.status = "stopped"
            head.finished_at = datetime.now(UTC)
        if m.action == "read" and head.status == "completed":
            c.read_ref = m.turn
        result.state = head.status
        return result
    if c.revision != m.revision or (m.action == "delete" and c.head_ref != m.turn):
        raise problem("conflict")
    if m.action == "rename" and protected_content.excluded(m.title):
        raise problem("protected_content", 422)
    if m.action != "delete":
        await presentation_retention.supersede(db, c, archive=m.action == "archive")
    c.revision += 1
    if m.action == "rename":
        if not m.title:
            raise problem("title", 422)
        c.title = m.title
    elif m.action in ("archive", "restore"):
        try:
            await prepare_chat_transition(db, owner)
        except MemoryConflictError as exc:
            raise problem("conflict") from exc
        c.archived = m.action == "archive"
    elif m.action in ("pin", "unpin"):
        c.pinned = m.action == "pin"
    elif m.action in ("isolate", "unisolate"):
        c.isolated = m.action == "isolate"
    elif m.action == "delete":
        try:
            await withdraw_chat(db, owner, c.chat_ref, datetime.now(UTC))
        except MemoryConflictError as exc:
            raise problem("conflict") from exc
        c.deleted = True
        c.title = ""
        c.head_ref = c.read_ref = None
        # The 217 data-bearing upgrade also retires chats before 221 exists.
        # Check the physical column, never infer its absence from privileges.
        has_presentations = await db.scalar(
            text("""SELECT EXISTS (
                SELECT FROM pg_catalog.pg_attribute
                WHERE attrelid='dante.chat_turn'::regclass
                AND attname='presentation_state' AND NOT attisdropped
            )""")
        )
        erase = update(Turn)
        if has_presentations:
            erase = erase.values(presentation_state=None)
        await db.execute(
            erase.where(Turn.chat_ref == c.chat_ref).values(
                status="deleted",
                question="",
                answer=None,
                quotation=None,
                view_zone_id=None,
                read_zone=None,
                timeline_day=None,
                timeline_action=None,
                availability_receipt=None,
                proposal_activity_ref=None,
                proposal_revision=None,
            )
        )
    return result
