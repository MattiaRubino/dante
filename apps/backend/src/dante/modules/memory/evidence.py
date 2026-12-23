"""Proof grouping for positive statements only, and fail-closed projection recovery.

A derivative is never the authority. Its lookup keys must match a fresh owner
read, including the absence of other rules. Reopening after a restore also
requires a trusted checkpoint supplied independently of the restored database.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.chat import (
    ActivityPreferenceRow as Rule,
)
from dante.platform.database.mappings.chat import (
    ChatConversationRow as Conversation,
)
from dante.platform.database.mappings.chat import (
    ChatTurnRow as Turn,
)
from dante.platform.database.mappings.chat import (
    MemoryReceiptRow as Receipt,
)
from dante.platform.database.mappings.chat import (
    MemorySupportRow as Support,
)

from .owner import MemoryConflictError, locked, selected_rules
from .rules import layers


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
    result = await db.execute(
        select(Support.field_ref, Support.turn_ref, Support.root_ref)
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
        .where(
            Support.account_ref == ctx.principal.account_ref,
            Support.self_person_ref == ctx.self_person_ref,
            Support.field_ref.in_([r.field_ref for r in fields]),
            Support.purpose == "EXPLAIN_ADOPTION",
            Conversation.account_ref == ctx.principal.account_ref,
            original.account_ref == ctx.principal.account_ref,
            Conversation.deleted.is_(False),
            original.deleted.is_(False),
            Turn.status == "completed",
            root.status == "completed",
            root.proposal_revision.is_not(None),
            root.proposal_activity_ref == Rule.target_ref,
            Support.generation == Rule.generation,
            Rule.origin == "CHAT",
        )
    )
    # Joined permissions are conjunctive. Multiple copies of a root do not
    # increase support, and a single surviving original suffices for availability.
    return {field for field, _, _ in result}


@dataclass(frozen=True, slots=True)
class Checkpoint:
    account: UUID
    person: UUID
    generation: int
    revision: UUID | None
    status: Literal["PREPARED", "COMMITTED"]


async def rebuild(
    db: AsyncSession, ctx: DanteContext, *, now: datetime, independent: Checkpoint | None
) -> frozenset[UUID]:
    """Rebuild the local source index from canonical rows, never by trusting imported values.

    The caller supplies the latest attested head, never an HTTP parameter.
    With a gap or an unresolved withdrawal the restored family stays isolated.
    """
    owner = await locked(db, ctx)
    if (
        not independent
        or independent.status != "COMMITTED"
        or (independent.account, independent.person, independent.generation, independent.revision)
        != (
            owner.account_ref,
            owner.self_person_ref,
            owner.memory_generation,
            owner.memory_revision,
        )
    ):
        raise MemoryConflictError
    account, person = owner.account_ref, owner.self_person_ref
    # Uniqueness per owner and the database lower bound make these sufficient.
    count, highest = (
        await db.execute(
            select(func.count(), func.max(Receipt.generation)).where(
                Receipt.account_ref == account, Receipt.self_person_ref == person
            )
        )
    ).one()
    if count != owner.memory_generation - 1 or (highest or 1) != owner.memory_generation:
        raise MemoryConflictError
    if owner.memory_paused:
        return frozenset()
    fields = list(
        await db.scalars(
            select(Rule).where(Rule.account_ref == account, Rule.self_person_ref == person)
        )
    )
    if any(field.generation > owner.memory_generation for field in fields):
        raise MemoryConflictError
    targets = {r.target_ref for r in fields}
    allowed = await selected_rules(db, owner, list(targets), now)
    current = [
        r
        for ref in targets
        for r in layers([row for row in allowed if row.target_ref == ref], now, now).values()
    ]
    return frozenset(await explanations(db, ctx, current))
