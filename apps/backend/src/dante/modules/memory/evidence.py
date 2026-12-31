"""Proof grouping for positive statements only, and fail-closed projection recovery.

A derivative is never the authority. Its lookup keys must match a fresh owner
read, including the absence of other rules. Reopening after a restore also
requires a trusted checkpoint supplied independently of the restored database.
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from typing import Literal
from uuid import UUID

from sqlalchemy import delete, func, select, text, true, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased
from sqlalchemy.sql import ColumnElement

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.dispatch import Task
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.home_gateway import interpretation_origins
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import (
    ActivityPreferenceRow as Rule,
)
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import (
    ChatConversationRow as Conversation,
)
from dante.platform.database.mappings.chat import (
    ChatTurnRow as Turn,
)
from dante.platform.database.mappings.chat import MemoryCopyRow, MemoryPeriodWorkRow
from dante.platform.database.mappings.chat import MemoryHabitOriginRow as HabitOrigin
from dante.platform.database.mappings.chat import MemoryHabitRow as HabitValue
from dante.platform.database.mappings.chat import MemoryHealthPermissionRow as HealthPermission
from dante.platform.database.mappings.chat import MemoryHealthReceiptRow as HealthReceipt
from dante.platform.database.mappings.chat import MemoryHealthStatementRow as HealthStatement
from dante.platform.database.mappings.chat import (
    MemoryReceiptRow as Receipt,
)
from dante.platform.database.mappings.chat import (
    MemorySupportRow as Support,
)

from . import targets as subjects
from .owner import MemoryConflictError, locked, require_receipt_key, selected_rules
from .rules import SeriesKind, layers


@dataclass(frozen=True, slots=True)
class Evidence:
    source: UUID
    root: UUID
    requires: frozenset[UUID] = frozenset()


def surviving(proofs: Iterable[Evidence], permitted: frozenset[UUID]) -> frozenset[UUID]:
    """Alternatives must each meet ALL requirements, copies count once per original."""
    return frozenset(
        p.root
        for p in proofs
        if p.source in permitted and p.root in permitted and p.requires <= permitted
    )


async def explanations(db: AsyncSession, ctx: DanteContext, fields: list[Rule]) -> set[UUID]:
    """Check both ends of each pointer. Only live personal declarations support provenance."""
    root = aliased(Turn)
    original = aliased(Conversation)
    adoption = aliased(Rule)
    direct = aliased(Support)
    confirmation = aliased(Turn)
    # The source of a verified extraction is the user's original turn.
    # Require the exact historical route as well as the owner's receipt below.
    interpreted = (
        select(Attempt.attempt_ref)
        .where(
            Attempt.turn_ref == root.turn_ref,
            Attempt.model == root.model,
            Attempt.ordinal == 1,
            Attempt.outcome == "completed",
            Attempt.strategy == Task.EXTRACTION.value,
            tuple_(
                root.request_language, Attempt.policy, Attempt.route, Attempt.model, Attempt.tariff
            ).in_(interpretation_origins(Profile.MEMORY)),
        )
        .correlate(root)
        .exists()
    )
    # A pointer to a declaration alone is insufficient. The same field and
    # value must have their own committed adoption rooted in that declaration.
    basis = (
        select(confirmation.turn_ref.label("decision"))
        .select_from(direct)
        .join(
            adoption,
            (adoption.field_ref == direct.field_ref)
            & (adoption.account_ref == direct.account_ref)
            & (adoption.self_person_ref == direct.self_person_ref),
        )
        .join(
            Receipt,
            (Receipt.account_ref == adoption.account_ref)
            & (Receipt.self_person_ref == adoption.self_person_ref)
            & (Receipt.generation == adoption.generation)
            & (Receipt.revision == adoption.revision),
        )
        .join(confirmation, confirmation.turn_ref == Receipt.request_ref)
        .where(
            Receipt.action == "EDIT",
            confirmation.status == "completed",
            (
                (confirmation.parent_ref == direct.root_ref)
                & root.proposal_revision.is_not(None)
                & (root.proposal_activity_ref == Rule.target_ref)
            )
            | (
                (confirmation.turn_ref == direct.root_ref)
                & root.proposal_revision.is_(None)
                & root.proposal_activity_ref.is_(None)
                & ((root.model == "boundary") | interpreted)
                & root.source_ref.is_(None)
                & root.quote_ref.is_(None)
                & root.quotation.is_(None)
                & Receipt.chat_result.in_(("adopted", "corrected"))
            )
            | (
                (confirmation.parent_ref == direct.root_ref)
                & (confirmation.expected_head == root.turn_ref)
                & root.timeline_action.is_not(None)
                & confirmation.timeline_action.is_not(None)
                & Receipt.chat_result.in_(("adopted", "corrected"))
            ),
            confirmation.chat_ref == root.chat_ref,
            direct.account_ref == Rule.account_ref,
            direct.self_person_ref == Rule.self_person_ref,
            direct.turn_ref == Support.root_ref,
            direct.root_ref == Support.root_ref,
            direct.generation == adoption.generation,
            direct.purpose == Support.purpose,
            adoption.origin == "CHAT",
            adoption.target_ref.is_not_distinct_from(Rule.target_ref),
            adoption.routine_ref.is_not_distinct_from(Rule.routine_ref),
            adoption.event_ref.is_not_distinct_from(Rule.event_ref),
            adoption.dimension == Rule.dimension,
            adoption.weekly == Rule.weekly,
            adoption.ends_at.is_not_distinct_from(Rule.ends_at),
            # Independently affirmed immediate values may share support.
            # A dated instruction cannot explain a different future boundary.
            ((adoption.since_at <= adoption.confirmed_at) & (Rule.since_at <= Rule.confirmed_at))
            | (adoption.since_at == Rule.since_at),
            adoption.disposition == Rule.disposition,
            adoption.minutes.is_not_distinct_from(Rule.minutes),
            adoption.period.is_not_distinct_from(Rule.period),
            adoption.generation <= Rule.generation,
        )
        .correlate(Rule, Support, root)
        .lateral()
    )
    result = await db.execute(
        select(
            Support.field_ref,
            Support.turn_ref,
            Support.root_ref,
            basis.c.decision,
        )
        .join(
            Rule,
            (Rule.field_ref == Support.field_ref)
            & (Rule.self_person_ref == Support.self_person_ref)
            & (Rule.account_ref == Support.account_ref),
        )
        .join(Turn, Turn.turn_ref == Support.turn_ref)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .join(root, root.turn_ref == Support.root_ref)
        .join(original, original.chat_ref == root.chat_ref)
        .join(basis, true())
        .where(
            Support.account_ref == ctx.principal.account_ref,
            Support.self_person_ref == ctx.self_person_ref,
            Support.field_ref.in_([r.field_ref for r in fields]),
            Support.purpose == "EXPLAIN_ADOPTION",
            Conversation.account_ref == ctx.principal.account_ref,
            original.account_ref == ctx.principal.account_ref,
            Support.generation == Rule.generation,
            Rule.origin == "CHAT",
        )
    )
    groups: dict[UUID, list[Evidence]] = {}
    required: set[UUID] = set()
    for field, contribution, origin, decision in result:
        groups.setdefault(field, []).append(Evidence(contribution, origin, frozenset({decision})))
        required.update((contribution, origin, decision))
    if not required:
        return set()
    # Optional provenance only. Lock the candidate endpoints without waiting
    # behind a writer. Walk each relevant chat once, never loading message text.
    # A proposal on the current branch cannot replace assent on a sibling.
    live = frozenset(
        await db.scalars(
            text("""
            WITH RECURSIVE candidates AS (
              SELECT c.chat_ref,c.head_ref,t.turn_ref
              FROM dante.chat_turn t JOIN dante.chat_conversation c USING(chat_ref)
              WHERE c.account_ref=:account AND NOT c.deleted AND NOT c.archived
                AND t.turn_ref=ANY(CAST(:refs AS uuid[])) AND t.status='completed'
              FOR SHARE OF c,t SKIP LOCKED
            ), lineage(chat_ref,turn_ref) AS (
              SELECT DISTINCT chat_ref,head_ref FROM candidates
              UNION
              SELECT t.chat_ref,t.parent_ref FROM lineage l
              JOIN dante.chat_turn t USING(chat_ref,turn_ref)
              WHERE t.status<>'deleted' AND t.parent_ref IS NOT NULL
            )
            SELECT turn_ref FROM candidates JOIN lineage USING(chat_ref,turn_ref)
            """),
            {"account": ctx.principal.account_ref, "refs": list(required)},
        )
    )
    return {field for field, proofs in groups.items() if surviving(proofs, live)}


@dataclass(frozen=True, slots=True)
class Checkpoint:
    account: UUID
    person: UUID
    generation: int
    revision: UUID | None
    status: Literal["PREPARED", "COMMITTED"]
    manifest: str

    def matches(self, owner: Owner) -> bool:
        return (
            self.status == "COMMITTED"
            and type(self.generation) is int
            and self.generation == owner.memory_generation
            and self.revision == owner.memory_revision
            and (self.account, self.person) == (owner.account_ref, owner.self_person_ref)
        )


async def manifest(db: AsyncSession, ctx: DanteContext) -> str:
    """Fingerprint a consistent cut for independent custody before any restore.

    A generation alone cannot distinguish a partial import mixing old fields or
    support links with a current account header. Never include conversation text.
    """
    return await _manifest(db, await locked(db, ctx), mode="snapshot")


async def _manifest(
    db: AsyncSession, owner: Owner, *, mode: Literal["snapshot", "rebuild", "recheck"]
) -> str:
    # Parent links are bound by the exact manifest already checked at
    # rebuild. Receipt readers depend on the *current* session, not on
    # stored rows, so check them again in the existing ordered scan.
    verify_history = mode != "snapshot"
    account, person = owner.account_ref, owner.self_person_ref
    digest = sha256()

    def feed(*values: object) -> None:
        row = [v.astimezone(UTC).isoformat() if isinstance(v, datetime) else v for v in values]
        digest.update(json.dumps(row, default=str, separators=(",", ":")).encode() + b"\n")

    await db.refresh(owner, ["chat_summaries", "declaration_control"])
    feed(
        "personal-memory-v9",
        owner.declaration_control,
        owner.chat_summaries,
        account,
        person,
        owner.memory_generation,
        owner.memory_revision,
        owner.memory_paused,
    )
    # A mixed restore can preserve the owner revision but roll back a
    # per-chat exclusion. Bind the independent checkpoint to those controls.
    scopes = await db.stream(
        select(
            Conversation.chat_ref,
            Conversation.client_ref,
            func.encode(func.sha256(func.convert_to(Conversation.title, text("'UTF8'"))), "hex"),
            Conversation.isolated,
            Conversation.revision,
            Conversation.head_ref,
            Conversation.deleted,
            Conversation.archived,
        )
        .where(Conversation.account_ref == account)
        .order_by(Conversation.chat_ref)
    )
    async for scope in scopes:
        feed("chat_scope", *scope)
    # A mixed backup can roll back just one message while preserving its
    # status, ids and the conversation header. Only consume digests computed
    # by PostgreSQL. No text, per-turn hashes or MVCC ids in the checkpoint.
    turns = await db.stream(
        text("""
        SELECT t.chat_ref, t.turn_ref, t.parent_ref, t.status, t.model,
               t.quote_ref,t.source_ref,t.proposal_revision,t.proposal_activity_ref,
               t.request_ref,t.request_language,t.expected_head,t.created_at,t.finished_at,
               t.view_zone_id,t.timeline_day,
               a.attempt_ref,a.invocation_ref,a.outcome,a.strategy,a.policy,a.route,a.model,a.tariff,
               sha256(convert_to(jsonb_build_array(
                   t.question,t.answer,t.quotation,t.timeline_action,
                   t.read_zone,t.availability_receipt,t.presentation_state
               )::text,'UTF8'))
        FROM dante.chat_turn t
        JOIN dante.chat_conversation c USING(chat_ref)
        LEFT JOIN dante.chat_attempt a ON a.turn_ref=t.turn_ref AND a.ordinal=1
        WHERE c.account_ref=:owner
        ORDER BY t.chat_ref,t.turn_ref
        """),
        {"owner": account},
    )
    count = 0
    async for row in turns:
        feed("chat_turn", *row[:-1], bytes(row[-1]).hex())
        count += 1
    if mode == "rebuild" and count:
        # One parent per turn, unique within its chat. Descending from every
        # root visits each reachable node exactly once. A detached cycle is
        # unreachable, even if the primary checkpoint includes that cycle.
        rooted = await db.scalar(
            text("""
            WITH RECURSIVE tree(chat_ref, turn_ref) AS (
                SELECT t.chat_ref, t.turn_ref
                FROM dante.chat_conversation c JOIN dante.chat_turn t USING(chat_ref)
                WHERE c.account_ref=:owner AND t.parent_ref IS NULL
                UNION ALL
                SELECT t.chat_ref, t.turn_ref
                FROM tree p JOIN dante.chat_turn t
                  ON t.chat_ref=p.chat_ref AND t.parent_ref=p.turn_ref
            )
            SELECT count(*) FROM tree
            """),
            {"owner": account},
        )
        if rooted != count:
            raise MemoryConflictError
    # The migration baseline has no receipt. Later generations form a
    # contiguous sequence. Check it during the existing ordered scan.
    generation = 1
    revision: UUID | None = None
    for model, order in (
        (HealthPermission, (HealthPermission.account_ref,)),
        (HealthReceipt, (HealthReceipt.generation,)),
        (HealthStatement, (HealthStatement.entry_ref,)),
        (HabitValue, (HabitValue.entry_ref,)),
        (HabitOrigin, (HabitOrigin.entry_ref,)),
        (Rule, (Rule.field_ref,)),
        (Support, (Support.field_ref, Support.turn_ref)),
        (Receipt, (Receipt.generation,)),
    ):
        query = (
            select(model.__table__)
            .where(
                model.account_ref == account,
                model.self_person_ref == person,
            )
            .order_by(*order)
        )
        rows = await db.stream(query)
        async for record in rows:
            feed(model.__tablename__, *record)
            if verify_history and model is Receipt:
                generation += 1
                if record.generation != generation:
                    raise MemoryConflictError
                require_receipt_key(db, record.intent)
                revision = record.revision
    if verify_history and (
        generation != owner.memory_generation
        or (generation > 1 and revision != owner.memory_revision)
    ):
        raise MemoryConflictError
    # Local handles never survive isolated recovery. External obligations
    # must match the independent cut even when the owner version is unchanged.
    obligations = await db.stream(
        select(MemoryCopyRow.__table__)
        .where(
            MemoryCopyRow.account_ref == account,
            MemoryCopyRow.self_person_ref == person,
            MemoryCopyRow.surface == "EXTERNAL",
        )
        .order_by(MemoryCopyRow.copy_ref)
    )
    async for obligation in obligations:
        feed("memory_copy", *obligation)
    return digest.hexdigest()


def _local_handles(account: UUID, person: UUID) -> tuple[ColumnElement[bool], ...]:
    return (
        MemoryCopyRow.account_ref == account,
        MemoryCopyRow.self_person_ref == person,
        MemoryCopyRow.surface.in_(("EXPORT", "PREPARATION")),
    )


async def verify_quarantine(db: AsyncSession, ctx: DanteContext, expected: Checkpoint) -> None:
    """Compare again under the owner lock. Do not repair a changed copy here."""
    owner = await locked(db, ctx)
    if (
        not isinstance(expected, Checkpoint)
        or not expected.matches(owner)
        or await _manifest(db, owner, mode="recheck") != expected.manifest
    ):
        raise MemoryConflictError
    # Neither disposable work nor local handles are part of the durable
    # manifest. Their presence now signals a broken quarantine.
    handles = select(MemoryCopyRow.copy_ref).where(
        *_local_handles(ctx.principal.account_ref, ctx.self_person_ref)
    )
    work = select(MemoryPeriodWorkRow.turn_ref).where(
        MemoryPeriodWorkRow.account_ref == ctx.principal.account_ref
    )
    if await db.scalar(select(handles.exists() | work.exists())) is not False:
        raise MemoryConflictError


async def rebuild(
    db: AsyncSession,
    ctx: DanteContext,
    *,
    now: datetime,
    independent: Checkpoint | None,
    pending: Checkpoint | None = None,
) -> frozenset[UUID]:
    """Rebuild the local source index from canonical rows, never by trusting imported values.

    A deferred job must supply its admission cut as pending. Never retag
    a result from a previous generation with the current restore proof.
    The caller supplies the latest attested head, never an HTTP parameter.
    With a gap or an unresolved withdrawal the restored family stays isolated.
    """
    owner = await locked(db, ctx)
    if (
        not isinstance(independent, Checkpoint)
        or not independent.matches(owner)
        or (pending is not None and (pending != independent or not pending.matches(owner)))
    ):
        raise MemoryConflictError
    account, person = owner.account_ref, owner.self_person_ref
    if independent.manifest != await _manifest(db, owner, mode="rebuild"):
        raise MemoryConflictError
    # A pause suppresses projection, never verification. Generation one
    # alone may contain migrated fields without a corresponding command.
    orphan = await db.scalar(
        select(Rule.field_ref)
        .outerjoin(
            Receipt,
            (Receipt.account_ref == Rule.account_ref)
            & (Receipt.self_person_ref == Rule.self_person_ref)
            & (Receipt.generation == Rule.generation)
            & (Receipt.revision == Rule.revision)
            & (Receipt.action == "EDIT"),
        )
        .where(
            Rule.account_ref == account,
            Rule.self_person_ref == person,
            ((Rule.origin == "LEGACY") & (Rule.generation != 1))
            | ((Rule.origin != "LEGACY") & Receipt.request_ref.is_(None)),
        )
        .limit(1)
    )
    if orphan is not None:
        raise MemoryConflictError
    # No local package or assignment survives either restore entry point.
    # Preserve external obligations verified by the independent manifest.
    await db.execute(delete(MemoryCopyRow).where(*_local_handles(account, person)))
    await db.execute(delete(MemoryPeriodWorkRow).where(MemoryPeriodWorkRow.account_ref == account))
    if owner.memory_paused:
        return frozenset()
    # Enumerate native identities only. Read the actual fields once through
    # the authorized reader, even for long histories of the same subject.
    identities = await db.stream(
        select(Rule.target_ref, Rule.routine_ref, Rule.event_ref)
        .where(
            Rule.account_ref == account, Rule.self_person_ref == person, Rule.confirmed_at <= now
        )
        .distinct()
        .order_by(Rule.target_ref, Rule.routine_ref, Rule.event_ref)
    )
    verified: set[UUID] = set()
    # Partition by subject, never by field. Every version of a dimension
    # must compete in the same resolution, regardless of history length.
    async for batch in identities.partitions(512):
        targets: dict[SeriesKind | None, list[UUID]] = {}
        for activity, routine, event in batch:
            if activity is not None:
                targets.setdefault(None, []).append(activity)
            elif routine is not None:
                targets.setdefault("routine", []).append(routine)
            elif event is not None:
                targets.setdefault("event", []).append(event)
        current: list[Rule] = []
        for kind, refs in targets.items():
            rules = await selected_rules(db, owner, refs, now, series=kind)
            for history in subjects.by_subject(rules).values():
                current.extend(
                    field for field in layers(history, now, now).values() if field.origin == "CHAT"
                )
        if current:
            verified.update(await explanations(db, ctx, current))
    return frozenset(verified)
