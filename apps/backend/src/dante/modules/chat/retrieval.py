"""Private Home reader. No cross-chat lookup, command or navigation authority."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.conversation import (
    descriptive_terms,
    identifiers,
    query_terms,
)
from dante.modules.memory.evidence import Checkpoint, rebuild, verify_quarantine
from dante.modules.memory.owner import MemoryConflictError
from dante.modules.search.application import SearchApplication, SearchFamilyRegistry
from dante.modules.search.contracts import (
    NativeSearchTargetRef,
    NavigationResult,
    SearchCurrentness,
    SearchEligibilityEnvelope,
    SearchExecutionRequest,
    SearchFamilyActivationState,
    SearchFamilyEligibility,
    SearchFamilyId,
    SearchFamilyRegistration,
    SearchGuarantee,
    SearchHit,
    SearchPageRequest,
    SearchPresentationRequest,
    SearchQueryMode,
    SearchResult,
    SearchTemporalIntent,
)
from dante.modules.search.ports.query import SearchNavigationExecution, SearchQueryExecution

from .contracts import problem
from .presentation_retention import retire_imported_displays

_FAMILY = SearchFamilyId("chat.dialogue")
_LIMIT = 12
_REGISTRY = SearchFamilyRegistry(
    (
        SearchFamilyRegistration(
            family_id=_FAMILY,
            owning_capability="chat",
            source_semantics="private_ancestry",
            query_modes=frozenset({SearchQueryMode.KEYWORD}),
            filter_fields=frozenset(),
            safe_projection_fields=frozenset({"turn_ref", "title"}),
            safe_facet_fields=frozenset(),
            supports_current=True,
            supports_history=False,
            supports_source_reread=True,
            maximum_guarantee=SearchGuarantee.BEST_EFFORT,
            eligibility_requirement_codes=frozenset({"private_branch"}),
            query_implementation_id="chat.simple.v1",
            basis_mapping="turn_version",
            coherence_requirement="branch_cut",
            snapshot_requirement="owner_reread",
            currentness_rule="live_branch",
            publication_revalidation_requirement="before_dispatch_and_delivery",
            activation_evidence_ref="test_chat_retrieval",
            direct_proof_ids=("test_history_pressure",),
            activation_state=SearchFamilyActivationState.ACTIVE,
        ),
    )
)

# The same authorized universe is used by discovery and the two final checks.
# xmin is only a transient MVCC comparison during this work, never a durable ID.
# A tombstone cuts the chain. Without a verified root, neither the hit
# nor adjacent material from the old prefix may enter a rebuilt context.
_CHAIN = """
WITH RECURSIVE chain AS (
 SELECT t.turn_ref,t.parent_ref,0 AS depth,t.xmin::text AS version
 FROM dante.chat_turn t JOIN dante.chat_conversation c USING(chat_ref)
 WHERE t.chat_ref=:chat AND t.turn_ref=:tip AND c.account_ref=:owner
   AND c.client_ref=:client AND NOT c.deleted AND NOT c.archived AND t.status<>'deleted'
 UNION ALL
 SELECT t.turn_ref,t.parent_ref,c.depth+1,t.xmin::text
 FROM chain c JOIN dante.chat_turn t ON t.turn_ref=c.parent_ref AND t.chat_ref=:chat
 WHERE t.status<>'deleted'
), stamp AS (
 SELECT sha256(convert_to(string_agg(turn_ref::text || '/' || version, ',' ORDER BY depth),'UTF8')) AS value
 FROM chain HAVING bool_or(parent_ref IS NULL)
)
"""
# Derive ranks and ancestry from the same statement snapshot. The final
# comparison may veto this batch but can never supply replacement hits.
_SNAPSHOT = text(_CHAIN + " SELECT value FROM stamp")  # noqa: S608 - static SQL only
_CODES = text(
    _CHAIN  # noqa: S608 - static SQL only, values are bound
    + """
 SELECT t.turn_ref FROM chain c JOIN dante.chat_turn t
   ON t.turn_ref=c.turn_ref AND t.chat_ref=:chat
 WHERE c.depth>=:recent AND t.status='completed' AND t.model<>'boundary'
   AND t.read_zone IS NULL AND t.timeline_action IS NULL
   AND (SELECT value FROM stamp) = :expected
   AND regexp_split_to_array(lower(t.question || ' ' || t.answer),'[^a-z0-9_-]+') @> CAST(:codes AS text[])
 ORDER BY CASE WHEN CAST(:terms AS text) = '' THEN 0
   ELSE ts_rank(to_tsvector('pg_catalog.simple'::regconfig,t.question || ' ' || t.answer),
                to_tsquery('pg_catalog.simple'::regconfig,:terms)) END DESC,
   c.depth,t.turn_ref LIMIT :hits
"""
)
_LEXICAL = text(
    _CHAIN  # noqa: S608 - two static SQL literals, all values are bound
    + """
 SELECT t.turn_ref
 FROM chain c JOIN dante.chat_turn t ON t.turn_ref=c.turn_ref AND t.chat_ref=:chat
 WHERE c.depth>=:recent AND t.status='completed' AND t.model<>'boundary'
   AND t.read_zone IS NULL AND t.timeline_action IS NULL
   AND (SELECT value FROM stamp) = :expected
   AND to_tsvector('pg_catalog.simple'::regconfig,t.question || ' ' || t.answer)
      @@ to_tsquery('pg_catalog.simple'::regconfig,:terms)
 ORDER BY ts_rank(to_tsvector('pg_catalog.simple'::regconfig,t.question || ' ' || t.answer),
     to_tsquery('pg_catalog.simple'::regconfig,:terms)) DESC,c.depth,t.turn_ref
 LIMIT :hits
"""
)


@dataclass(frozen=True, slots=True)
class BranchCut:
    owner: UUID
    client: UUID
    chat: UUID
    tip: UUID
    version: bytes = field(repr=False)

    @property
    def params(self) -> dict[str, UUID]:
        return {"owner": self.owner, "chat": self.chat, "tip": self.tip, "client": self.client}

    async def current(self, db: AsyncSession, chat: UUID) -> bool:
        return self.chat == chat and self.version == await db.scalar(_SNAPSHOT, self.params)


async def capture(db: AsyncSession, owner: UUID, client: UUID, chat: UUID, tip: UUID) -> BranchCut:
    version = await db.scalar(
        _SNAPSHOT, {"owner": owner, "client": client, "chat": chat, "tip": tip}
    )
    if not version:
        raise problem("conflict")
    return BranchCut(owner, client, chat, tip, version)


def exact_passage(answer: str, excerpt: str) -> bool:
    # Pure repetition has no other context to attribute. Otherwise even
    # overlapping matches cannot identify the original occurrence.
    first = answer.find(excerpt)
    return (
        bool(excerpt.strip())
        and first >= 0
        and (first == answer.rfind(excerpt) or not answer.replace(excerpt, "").strip())
    )


_RESTORED_QUOTES = text(
    _CHAIN  # noqa: S608 - fixed recovery query
    + """
    SELECT t.quotation, original.answer
    FROM chain c JOIN dante.chat_turn t ON t.turn_ref=c.turn_ref AND t.chat_ref=:chat
    LEFT JOIN chain ancestor ON ancestor.turn_ref=t.quote_ref AND ancestor.depth>c.depth
    LEFT JOIN dante.chat_turn original ON original.turn_ref=ancestor.turn_ref
       AND original.chat_ref=:chat AND original.status='completed'
       AND original.model<>'boundary' AND original.read_zone IS NULL
       AND original.timeline_action IS NULL
    WHERE (t.quote_ref IS NOT NULL OR t.quotation IS NOT NULL)
       AND t.status='completed' AND t.model<>'boundary'
       AND t.read_zone IS NULL AND t.timeline_action IS NULL
    """
)


async def _verify_restored_quotes(db: AsyncSession, cut: BranchCut) -> None:
    # Validate every edge, including ancestors outside normal retrieval limits.
    # A matching checkpoint may accurately reflect an already broken quotation.
    rows = await db.stream(_RESTORED_QUOTES, cut.params, execution_options={"yield_per": 64})
    try:
        async for excerpt, answer in rows:
            if not answer or not excerpt or not exact_passage(answer, excerpt):
                raise MemoryConflictError
    finally:
        await rows.close()


_GENERATION = text("""
    SELECT i.indexrelid, c.relfilenode, pg_get_indexdef(i.indexrelid)
      FROM pg_catalog.pg_index i
      JOIN pg_catalog.pg_class c ON c.oid=i.indexrelid
      JOIN pg_catalog.pg_am a ON a.oid=c.relam
     WHERE i.indexrelid=to_regclass('dante.ix_chat_dialogue_lexical')
       AND i.indrelid='dante.chat_turn'::regclass
       AND i.indisvalid AND i.indisready AND i.indislive
       AND a.amname='gin' AND i.indnkeyatts=1 AND i.indpred IS NOT NULL
       AND pg_get_indexdef(i.indexrelid,1,true) =
           $$to_tsvector('simple'::regconfig, (question || ' '::text) || answer)$$
       AND pg_get_expr(i.indpred,i.indrelid,true) =
           $$status = 'completed'::text AND model <> 'boundary'::text AND read_zone IS NULL AND timeline_action IS NULL$$
""")


async def _generation(db: AsyncSession) -> tuple[int, int, str]:
    # Only in quarantine. A nonconcurrent rebuild can retain the OID while
    # changing the file. Neither value is a durable authorization token.
    row = (await db.execute(_GENERATION)).one_or_none()
    if not row:
        raise MemoryConflictError
    return row[0], row[1], row[2]


async def verify_restored_branch(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    client: UUID,
    *,
    independent: Checkpoint | None,
    epoch: int,
    attest: Callable[[int, UUID, Checkpoint], Awaitable[bool]],
) -> BranchCut:
    """Final private read check for an exclusively held, quarantined database.

    The recovery owner must fence older epochs and serialize the decision with
    withdrawals against the independently held head. No external I/O while
    holding SQL locks. A denial leaves the sanitized copy in quarantine.
    The returned cut is not an interactive access grant or a deployment switch.
    """
    if type(epoch) is not int or epoch < 1 or not isinstance(independent, Checkpoint):
        raise MemoryConflictError
    async with factory.begin() as db:
        cut = await recover_cut(db, ctx, client, independent=independent)
        generation = await _generation(db)
    try:
        accepted = await attest(epoch, client, independent)
    except OSError:
        raise MemoryConflictError from None
    if accepted is not True:
        raise MemoryConflictError
    # External approval concerns the exact sanitized snapshot. Do not rely on
    # exclusive quarantine having held while the local locks were released.
    # A change in another conversation can withdraw a source of this one.
    async with factory.begin() as db:
        await verify_quarantine(db, ctx, independent)
        if not await cut.current(db, cut.chat) or generation != await _generation(db):
            raise MemoryConflictError
    return cut


async def recover_cut(
    db: AsyncSession,
    ctx: DanteContext,
    client: UUID,
    *,
    independent: Checkpoint | None,
) -> BranchCut:
    """Prepare only the current leaf inside a quarantined restore transaction.

    The recovery owner supplies the latest independently held checkpoint.
    No imported index, prefix, ranking score or old MVCC version is accepted.
    """
    owner = ctx.principal.account_ref
    chat = (
        await db.execute(
            text("""
        SELECT chat_ref,head_ref FROM dante.chat_conversation
        WHERE account_ref=:owner AND client_ref=:client
          AND NOT archived AND NOT deleted AND isolated IS NOT TRUE
          AND head_ref IS NOT NULL FOR UPDATE
        """),
            {"owner": owner, "client": client},
        )
    ).one_or_none()
    if not chat:
        raise MemoryConflictError
    now = (await db.execute(text("SELECT clock_timestamp()"))).scalar_one()
    if (
        not independent
        or independent.status != "COMMITTED"
        or (independent.account, independent.person) != (owner, ctx.self_person_ref)
    ):
        raise MemoryConflictError
    async with db.begin_nested():
        try:
            await retire_imported_displays(db, owner)
        except ValueError:
            raise MemoryConflictError from None
        await rebuild(db, ctx, now=now, independent=independent)
        cut = await capture(db, owner, client, chat.chat_ref, chat.head_ref)
        await _verify_restored_quotes(db, cut)
        return cut


@dataclass(frozen=True)
class _PrivateReader:
    db: AsyncSession
    cut: BranchCut
    recent: int
    original: str = field(repr=False)

    async def resolve_navigation(self, request: SearchNavigationExecution) -> NavigationResult:
        return NavigationResult.unavailable()

    async def search(self, request: SearchQueryExecution) -> SearchResult:
        if len(request.families) != 1:
            raise problem("conflict")
        scope = request.families[0]
        if (
            # R1 admits no rewrite. Keep the whole original, including
            # exclusions and quoted terms that do not participate in rank.
            request.query != self.original
            or request.filters
            or request.interpretation_frame is not None
            or request.temporal_intent is not SearchTemporalIntent.CURRENT
            or request.requested_guarantee is not SearchGuarantee.BEST_EFFORT
            or request.maximum_guarantee is not SearchGuarantee.BEST_EFFORT
            or type(request.page.limit) is not int
            or request.page.limit != _LIMIT
            or request.access.authz_basis_refs != (str(self.cut.chat),)
            or request.access.authority_basis_refs != ("owner",)
            or request.access.visibility_basis_refs != (str(self.cut.tip),)
            or request.access.represented_party_binding is not None
            or request.access.consent_basis_refs
            or scope.family_id != _FAMILY
            or scope.query_implementation_id != "chat.simple.v1"
            or scope.source_semantics != "private_ancestry"
            or scope.owning_capability != "chat"
            or scope.source_lifecycle_exclusions != {"deleted", "archived"}
            or scope.excluded_scopes
            or scope.sensitivity_ceiling != "private"
            or scope.projection_fields != {"turn_ref", "title"}
            or scope.maximum_guarantee is not SearchGuarantee.BEST_EFFORT
            or scope.include_navigation is not False
            or scope.owner_scopes != {str(self.cut.owner)}
            or scope.source_scopes != {str(self.cut.tip)}
            or request.access.principal_binding != str(self.cut.owner)
            or request.purpose != "dialogue"
            or request.surface != "home-chat"
            or request.access.recipient != "context"
            or request.include_count is not False
            or scope.include_snippets is not False
            or scope.include_facets is not False
            or request.page.cursor is not None
        ):
            raise problem("conflict")
        codes = identifiers(request.query)
        if len(codes) > 10:
            raise problem("length", 422)
        terms = " | ".join((descriptive_terms if codes else query_terms)(request.query))
        args = {
            **self.cut.params,
            "expected": self.cut.version,
            "recent": self.recent,
            "hits": request.page.limit,
        }
        refs = await self.db.scalars(
            _CODES if codes else _LEXICAL, {**args, "codes": sorted(codes), "terms": terms}
        )
        hits = tuple(
            SearchHit(
                _FAMILY,
                NativeSearchTargetRef(ref),
                "dialogue",
                rank,
                SearchCurrentness.CURRENT,
                basis_refs=(str(self.cut.tip),),
            )
            for rank, ref in enumerate(refs, 1)
        )
        return SearchResult(hits, (), None, None, SearchGuarantee.BEST_EFFORT)


async def candidates(db: AsyncSession, cut: BranchCut, question: str, recent: int) -> list[UUID]:
    if not query_terms(question) and not identifiers(question):
        return []
    family = SearchFamilyEligibility(
        family_id=_FAMILY,
        owner_scopes=frozenset({str(cut.owner)}),
        source_scopes=frozenset({str(cut.tip)}),
        projection_fields=frozenset({"turn_ref", "title"}),
        permitted_filter_fields=frozenset(),
        permitted_facet_fields=frozenset(),
        allow_current=True,
        allow_history=False,
        allow_navigation=False,
        allow_snippets=False,
        allow_facets=False,
        allow_counts=False,
        sensitivity_ceiling="private",
        source_lifecycle_exclusions=frozenset({"deleted", "archived"}),
        excluded_scopes=frozenset(),
        revalidation_requirement="before_dispatch_and_delivery",
    )
    eligibility = SearchEligibilityEnvelope(
        principal_binding=str(cut.owner),
        represented_party_binding=None,
        purpose="dialogue",
        recipient="context",
        surface="home-chat",
        authority_basis_refs=("owner",),
        authz_basis_refs=(str(cut.chat),),
        visibility_basis_refs=(str(cut.tip),),
        consent_basis_refs=(),
        families=(family,),
    )
    service = SearchApplication(
        registry=_REGISTRY,
        query_port=_PrivateReader(db, cut, recent, question),
        max_page_size=_LIMIT,
    )
    result = await service.search(
        SearchExecutionRequest(
            query=question,
            filters=(),
            eligibility=eligibility,
            requested_family_ids=(_FAMILY,),
            temporal_intent=SearchTemporalIntent.CURRENT,
            page=SearchPageRequest(_LIMIT),
            requested_guarantee=SearchGuarantee.BEST_EFFORT,
            presentation=SearchPresentationRequest(include_snippets=False),
            purpose=eligibility.purpose,
            surface=eligibility.surface,
        )
    )
    # Ranking and release can straddle a withdrawal. Fence the entire
    # nonempty batch once, before exposing even opaque references.
    if (
        result.achieved_guarantee is not SearchGuarantee.BEST_EFFORT
        or result.limitations
        or (result.hits and not await cut.current(db, cut.chat))
    ):
        raise problem("conflict")
    return [
        hit.target.native_ref
        for hit in result.hits
        if isinstance(hit.target, NativeSearchTargetRef)
    ]
