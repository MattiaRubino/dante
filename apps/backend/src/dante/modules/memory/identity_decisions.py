"""Private identity decisions for a typed native owner, never a global alias registry."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from typing import Protocol
from uuid import UUID, uuid7

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive

from .owner import MemoryConflictError, locked
from .source_identity import Card, Choice, Cut, Eligibility, Inquiry, Key, Link, Match, References


@dataclass(frozen=True, slots=True, repr=False)
class Withdrawal:
    cut: Cut
    request: UUID
    proof: UUID


type Decision = Link | Withdrawal


@dataclass(frozen=True, slots=True, repr=False)
class Population:
    """One complete validity slice. Proofs on a single link are jointly necessary."""

    cut: Cut
    cards: tuple[Card, ...]
    links: tuple[Link, ...]
    evidence: frozenset[UUID]


class NativeOwner(Protocol):
    """Server-only port. Validate scope, purpose, original records and mandate here.

    Use the caller's transaction throughout. Advance the revision on any change
    of access, membership, evidence or applicability, including time boundaries.
    """

    async def read(self, db: AsyncSession, expected: Cut) -> Population: ...

    async def receipt(self, db: AsyncSession, expected: Cut, key: UUID) -> Decision | None: ...

    async def commit_change(self, db: AsyncSession, change: Decision, updated: Population) -> bool:
        """CAS on change.cut, record decision + receipt and invalidate dependents together."""
        ...

    async def publish(
        self, db: AsyncSession, expected: Cut, representatives: dict[Key, Key]
    ) -> bool:
        """CAS the derived index. Representatives are never native write addresses."""
        ...


async def _owner_generation(db: AsyncSession, ctx: DanteContext, idle: int, expected: Cut) -> int:
    await require_interactive(db, ctx, idle)
    scope = expected.scope
    if not expected.complete or (scope.account, scope.person) != (
        ctx.principal.account_ref,
        ctx.self_person_ref,
    ):
        raise MemoryConflictError
    # Covers even disconnected components with no decision rows yet.
    owner = await locked(db, ctx)
    return owner.memory_generation


async def _admit(db: AsyncSession, ctx: DanteContext, idle: int, expected: Cut) -> None:
    if expected.scope.generation != await _owner_generation(db, ctx, idle, expected):
        raise MemoryConflictError


def _validate(value: Population, limit: int, *, withdrawing: bool) -> None:
    if type(limit) is not int or len(value.cards) + len(value.links) > limit:
        raise ValueError("reference budget")
    pairs: set[tuple[Key, Key]] = set()
    seen: set[UUID] = set()
    for item in value.cards:
        if item.cut != value.cut:
            raise MemoryConflictError
    for edge in value.links:
        pair = min(edge.left, edge.right), max(edge.left, edge.right)
        if (
            edge.cut != value.cut
            or pair in pairs
            or edge.decision in seen
            or not edge.proofs
            or (not edge.proofs <= value.evidence and (edge.same or not withdrawing))
        ):
            raise MemoryConflictError
        pairs.add(pair)
        seen.add(edge.decision)


def _projection(value: Population, limit: int) -> References:
    _validate(value, limit, withdrawing=False)
    return References(
        value.cut,
        value.cards,
        value.links,
        evidence=value.evidence,
        current=lambda cut: cut == value.cut and cut.complete,
        limit=limit,
    )


async def apply(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    native: NativeOwner,
    change: Decision,
    *,
    limit: int,
) -> bool:
    """An exact replay is a no-op, never an assertion that the old relation still holds."""
    expected = change.cut
    generation = await _owner_generation(db, ctx, idle, expected)
    key = change.request if isinstance(change, Withdrawal) else change.decision
    if not isinstance(key, UUID):
        raise MemoryConflictError
    # The receipt is scoped to the authenticated owner. An exact replay
    # requires no source access, even if a later withdrawal changed generation.
    prior = await native.receipt(db, expected, key)
    if prior is not None:
        if prior != change:
            raise MemoryConflictError
        await require_interactive(db, ctx, idle, lock=True)
        return False
    if expected.scope.generation != generation:
        raise MemoryConflictError
    value = await native.read(db, expected)
    if value.cut != expected:
        raise MemoryConflictError
    _validate(value, limit, withdrawing=isinstance(change, Withdrawal))
    evidence = value.evidence
    if isinstance(change, Withdrawal):
        if change.proof not in evidence:
            raise MemoryConflictError
        evidence = evidence - {change.proof}
        # A separation veto cannot be lifted implicitly. Withhold an unresolved
        # population until its native owner has requalified the separation.
        links = tuple(
            item for item in value.links if change.proof not in item.proofs or not item.same
        )
    else:
        links = (*value.links, change)
    cut = replace(expected, revision=uuid7())
    updated = Population(
        cut,
        tuple(replace(card, cut=cut) for card in value.cards),
        tuple(replace(edge, cut=cut) for edge in links),
        evidence,
    )
    if isinstance(change, Link):
        _projection(updated, limit)
    await require_interactive(db, ctx, idle, lock=True)
    if not await native.commit_change(db, change, updated):
        raise MemoryConflictError
    return True


async def rebuild(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    native: NativeOwner,
    expected: Cut,
    *,
    limit: int,
) -> None:
    """Treat a delayed job as a request to reread. Never publish its old payload."""
    await _admit(db, ctx, idle, expected)
    value = await native.read(db, expected)
    if value.cut != expected:
        raise MemoryConflictError
    view = _projection(value, limit)
    representatives: dict[Key, Key] = {}
    for card in value.cards:
        if card.key not in representatives:
            group = view.bind(frozenset({card.key}))
            if not group:
                raise MemoryConflictError
            representatives.update(dict.fromkeys(group, min(group)))
    await require_interactive(db, ctx, idle, lock=True)
    if not await native.publish(db, expected, representatives):
        raise MemoryConflictError


async def lookup(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    native: NativeOwner,
    request: Inquiry,
    eligible: Callable[[AsyncSession, Inquiry], Awaitable[tuple[Eligibility, ...]]],
    *,
    limit: int,
    label: str = "",
    direct: frozenset[Key] = frozenset(),
    choice: Choice | None = None,
) -> Match:
    """Read only. Both native and role readers must fence their versions through use."""
    expected = request.cut
    await _admit(db, ctx, idle, expected)
    if type(limit) is not int or limit <= 0 or len(direct) > limit:
        raise ValueError("reference budget")
    grants = await eligible(db, request)
    if len(grants) > limit:
        raise ValueError("reference budget")
    value = await native.read(db, expected)
    if value.cut != expected:
        raise MemoryConflictError
    answer = _projection(value, limit).resolve(
        request, grants, label=label, direct=direct, choice=choice, limit=limit
    )
    current = await eligible(db, request)
    if (
        len(current) > limit
        or set(current) != set(grants)
        or (await native.read(db, expected)).cut != expected
    ):
        raise MemoryConflictError
    await require_interactive(db, ctx, idle, lock=True)
    return answer
