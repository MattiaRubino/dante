"""Private identity decisions for a typed native owner, never a global alias registry."""

from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid7

from sqlalchemy import func, select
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


@dataclass(frozen=True, slots=True, repr=False)
class Detach:
    """Revoke one exact, positive decision. Never consume a shared proof."""

    cut: Cut
    request: UUID
    link: Link


type Decision = Link | Withdrawal | Detach


@dataclass(frozen=True, slots=True, repr=False)
class Mandate:
    """Server-only authorization from the native writer for this command and no other."""

    change: Decision
    session: UUID
    actor: UUID
    policy: UUID
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if (
            not all(isinstance(k, UUID) for k in (self.session, self.actor, self.policy))
            or self.start.utcoffset() is None
            or self.end.utcoffset() is None
        ):
            raise ValueError("unverified authority")
        object.__setattr__(self, "start", self.start.astimezone(UTC))
        object.__setattr__(self, "end", self.end.astimezone(UTC))
        if self.end <= self.start:
            raise ValueError("invalid mandate interval")

    def permits(self, ctx: DanteContext, change: Decision, at: datetime) -> bool:
        scope = self.change.cut.scope
        return (
            self.change == change
            and self.session == ctx.principal.auth_session_ref
            and self.actor == ctx.self_person_ref == scope.person
            and ctx.principal.account_ref == scope.account
            and at.utcoffset() is not None
            and self.start <= at.astimezone(UTC) < self.end
        )


@dataclass(frozen=True, slots=True, repr=False)
class Separation:
    """Internal explanation only. A surviving path rules out a full separation."""

    revision: UUID
    affected: frozenset[Key]
    path: tuple[Key, ...]

    @property
    def separated(self) -> bool:
        return not self.path


@dataclass(frozen=True, slots=True, repr=False)
class Population:
    """One complete validity slice. Proofs on a single link are jointly necessary."""

    cut: Cut
    cards: tuple[Card, ...]
    links: tuple[Link, ...]
    evidence: frozenset[UUID]


@dataclass(frozen=True, slots=True, repr=False)
class StoredIndex:
    """Native readback. None means invalidated, an empty tuple means built but empty."""

    cut: Cut
    entries: tuple[tuple[Key, Key], ...] | None


class NativeOwner(Protocol):
    """Server-only port. Validate scope, purpose, original records and mandate here.

    Use the caller's transaction throughout. Advance the revision on any change
    of access, membership, evidence or applicability, including time boundaries.
    """

    async def read(self, db: AsyncSession, expected: Cut) -> Population: ...

    async def receipt(self, db: AsyncSession, expected: Cut, key: UUID) -> Decision | None: ...

    async def read_index(self, db: AsyncSession, expected: Cut) -> StoredIndex:
        """Read the actual projection from storage, preserving duplicate rows."""
        ...

    async def mandate(
        self, db: AsyncSession, ctx: DanteContext, change: Decision, *, committed: Cut | None = None
    ) -> Mandate | None:
        """Recheck the original command's authorization even after advancing its revision."""
        ...

    async def commit_change(
        self,
        db: AsyncSession,
        change: Decision,
        updated: Population,
        *,
        mandate: Mandate,
        separation: Separation | None,
    ) -> bool:
        """CAS the cut and mandate. Record receipt, internal effect and invalidation atomically."""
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


async def _verify_population(db: AsyncSession, native: NativeOwner, expected: Population) -> None:
    """Check the entire accepted slice through delivery, independently of native row order."""
    current = await native.read(db, expected.cut)
    if (
        current.cut != expected.cut
        or len(current.cards) != len(expected.cards)
        or len(current.links) != len(expected.links)
        or current.evidence != expected.evidence
        or Counter(current.cards) != Counter(expected.cards)
        or Counter(current.links) != Counter(expected.links)
    ):
        raise MemoryConflictError


async def _now(db: AsyncSession) -> datetime:
    # Transaction time is frozen while a writer waits for a lock.
    now = await db.scalar(select(func.clock_timestamp()))
    if not isinstance(now, datetime):
        raise MemoryConflictError
    return now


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
    key = change.decision if isinstance(change, Link) else change.request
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
    permission = await native.mandate(db, ctx, change)
    if not permission or not permission.permits(ctx, change, await _now(db)):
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
    elif isinstance(change, Detach):
        if not change.link.same or change.link not in value.links:
            raise MemoryConflictError
        links = tuple(item for item in value.links if item != change.link)
    else:
        links = (*value.links, change)
    cut = replace(expected, revision=uuid7())
    updated = Population(
        cut,
        tuple(replace(card, cut=cut) for card in value.cards),
        tuple(replace(edge, cut=cut) for edge in links),
        evidence,
    )
    separation = None
    if isinstance(change, Link):
        _projection(updated, limit)
    elif isinstance(change, Detach):
        left, right = change.link.left, change.link.right
        affected = _projection(value, limit).bind(frozenset({left, right}))
        if not affected:
            raise MemoryConflictError
        path = _projection(updated, limit).path(left, right)
        separation = Separation(cut.revision, affected, path)
    await require_interactive(db, ctx, idle, lock=True)
    if await native.mandate(db, ctx, change) != permission or not permission.permits(
        ctx, change, await _now(db)
    ):
        raise MemoryConflictError
    # Roll back a late refusal even when an outer transaction catches it.
    async with db.begin_nested():
        if not await native.commit_change(
            db, change, updated, mandate=permission, separation=separation
        ):
            raise MemoryConflictError
        if await native.receipt(db, expected, key) != change:
            raise MemoryConflictError
        await _verify_population(db, native, updated)
        await _admit(db, ctx, idle, updated.cut)
        if await native.read_index(db, updated.cut) != StoredIndex(updated.cut, None):
            raise MemoryConflictError
        if await native.mandate(db, ctx, change, committed=updated.cut) != permission:
            raise MemoryConflictError
        if not permission.permits(ctx, change, await _now(db)):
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
    async with db.begin_nested():
        # A writer may modify its input. Keep the independently computed
        # expectation separate and compare full native keys, not labels or IDs.
        if not await native.publish(db, expected, representatives.copy()):
            raise MemoryConflictError
        stored = await native.read_index(db, expected)
        if (
            stored.cut != expected
            or stored.entries is None
            or len(stored.entries) != len(representatives)
            or set(stored.entries) != representatives.items()
        ):
            raise MemoryConflictError
        await _verify_population(db, native, value)
        await _admit(db, ctx, idle, expected)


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
    if len(current) > limit or len(current) != len(grants) or Counter(current) != Counter(grants):
        raise MemoryConflictError
    await _verify_population(db, native, value)
    await _admit(db, ctx, idle, expected)
    await require_interactive(db, ctx, idle, lock=True)
    return answer
