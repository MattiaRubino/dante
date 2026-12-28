"""Private D5 store for server-resolved declarations. No chat or external adapter.

Only synthetic producers supply the opaque vocabulary and keys at this stage.
All writes share the permission lock. The transaction belongs to the caller.
"""

import hmac
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from secrets import token_bytes
from typing import Self, override
from uuid import UUID, uuid7

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    StrictBool,
    ValidationError,
    field_validator,
    model_validator,
)
from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.chat.access import require_interactive
from dante.platform.database.mappings.chat import MemoryHealthPermissionRow as Permission
from dante.platform.database.mappings.chat import MemoryHealthReceiptRow as Receipt
from dante.platform.database.mappings.chat import MemoryHealthStatementRow as Statement

from . import health_constraints as policy
from . import health_permission
from .owner import MemoryConflictError
from .source_derivations import Lineage, Ref


@dataclass(frozen=True, slots=True, repr=False)
class Keys:
    sealing: bytes
    authentication: bytes

    def __post_init__(self) -> None:
        if (
            len(self.sealing) != 32
            or len(self.authentication) != 32
            or self.sealing == self.authentication
        ):
            raise ValueError("invalid_key_material")


class _Private(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        hide_input_in_errors=True,
        strict=True,
        revalidate_instances="always",
    )

    @override
    def __repr__(self) -> str:
        return "<protected>"

    @override
    def __str__(self) -> str:
        return "<protected>"


class Declaration(_Private):
    """Direct self statement. Opaque codes only. No diagnosis or inferred restriction."""

    dimension: UUID
    scope: UUID
    value: UUID
    declared_at: AwareDatetime
    mode: policy.Mode
    start: AwareDatetime
    end: AwareDatetime | None
    subsequent: tuple[tuple[AwareDatetime, AwareDatetime], ...] = ()

    @field_validator("subsequent")
    @classmethod
    def _spans(
        cls, spans: tuple[tuple[datetime, datetime], ...]
    ) -> tuple[tuple[datetime, datetime], ...]:
        return tuple((start.astimezone(UTC), end.astimezone(UTC)) for start, end in spans)

    @field_validator("declared_at", "start", "end")
    @classmethod
    def _utc(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(UTC) if value is not None else None

    @model_validator(mode="after")
    def _bounds(self) -> Self:
        policy.Episode(self.mode, self.start, self.end, "unproven")
        last = self.end
        for start, end in self.subsequent:
            if self.mode != "intermittent" or last is None or start < last or end <= start:
                raise ValueError("invalid_episode_order")
            last = end
        return self


class Change(_Private):
    """The expected collection revision fences stale edits and confirmed erasure."""

    request: UUID
    permission: UUID
    expected: UUID | None
    target: UUID | None
    declaration: Declaration | None
    confirm_erasure: StrictBool

    @model_validator(mode="after")
    def _intent(self) -> Self:
        erase = self.declaration is None
        if self.confirm_erasure != erase or (erase and self.target is None):
            raise ValueError("invalid_erasure")
        return self


@dataclass(frozen=True, slots=True, repr=False)
class Entry:
    ref: UUID
    revision: UUID
    declaration: Declaration


@dataclass(frozen=True, slots=True, repr=False)
class Collection:
    revision: UUID | None
    entries: tuple[Entry, ...]


def _binding(owner: Permission) -> bytes:
    # Self is the sole author and subject. A pause changes the permission
    # revision, without breaking the binding of retained declarations.
    return (
        b"dante:health_proposals:self:v1:" + owner.account_ref.bytes + owner.self_person_ref.bytes
    )


def _tag(keys: Keys, owner: Permission, revision: UUID, rows: list[Statement]) -> bytes:
    digest = hmac.new(
        keys.authentication, b"collection:" + _binding(owner) + revision.bytes, sha256
    )
    for row in sorted(rows, key=lambda x: x.entry_ref):
        digest.update(row.entry_ref.bytes + row.revision.bytes + sha256(row.sealed).digest())
    return digest.digest()


def _open(keys: Keys, owner: Permission, row: Statement) -> Entry:
    aad = _binding(owner) + row.entry_ref.bytes + row.revision.bytes
    try:
        raw = AESGCM(keys.sealing).decrypt(row.sealed[:12], row.sealed[12:], aad)
        return Entry(row.entry_ref, row.revision, Declaration.model_validate_json(raw))
    except InvalidTag, ValidationError:
        raise MemoryConflictError from None


async def _load(db: AsyncSession, owner: Permission, keys: Keys) -> tuple[int, list[Statement]]:
    # Authenticate the whole collection before decoding even one entry.
    # An empty/mixed import must not silently remove a restriction.
    head = await db.scalar(
        select(Receipt)
        .where(
            Receipt.account_ref == owner.account_ref,
            Receipt.self_person_ref == owner.self_person_ref,
        )
        .order_by(Receipt.generation.desc())
        .limit(1)
        .execution_options(populate_existing=True)
    )
    rows = list(
        await db.scalars(
            select(Statement)
            .where(
                Statement.account_ref == owner.account_ref,
                Statement.self_person_ref == owner.self_person_ref,
            )
            .order_by(Statement.entry_ref)
            .execution_options(populate_existing=True)
        )
    )
    if head is None:
        if rows or owner.store_head is not None:
            raise MemoryConflictError
        return 0, []
    if head.revision != owner.store_head or not hmac.compare_digest(
        head.state_tag, _tag(keys, owner, head.revision, rows)
    ):
        raise MemoryConflictError
    return head.generation, rows


async def review(
    db: AsyncSession, ctx: DanteContext, idle: int, permission: UUID, keys: Keys
) -> Collection:
    """Private owner management. Never use as a projection for proposals or search."""
    await require_interactive(db, ctx, idle)
    owner = await health_permission.retained(db, ctx, permission, allow_pause=True)
    _, rows = await _load(db, owner, keys)
    entries = tuple(_open(keys, owner, row) for row in rows)
    await require_interactive(db, ctx, idle, lock=True)
    return Collection(owner.store_head, entries)


async def apply(
    db: AsyncSession, ctx: DanteContext, idle: int, command: Change, keys: Keys
) -> UUID:
    """Return only the original receipt version on replay, never old content."""
    await require_interactive(db, ctx, idle)
    command = Change.model_validate(command)
    owner = await health_permission.retained(
        db, ctx, command.permission, allow_pause=command.declaration is None
    )
    intent = hmac.digest(
        keys.authentication,
        b"change:" + _binding(owner) + command.model_dump_json().encode(),
        "sha256",
    )
    return await _store(db, ctx, idle, owner, command, keys, intent, resolve_target=False)


def _direct_intent(
    keys: Keys, owner: Permission, request: UUID, expected: UUID | None, source_tag: bytes
) -> bytes:
    if len(source_tag) != 32:
        raise MemoryConflictError
    return hmac.digest(
        keys.authentication,
        b"direct:"
        + _binding(owner)
        + owner.revision.bytes
        + request.bytes
        + (expected.bytes if expected else b"")
        + source_tag,
        "sha256",
    )


async def direct_receipt(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    keys: Keys,
    *,
    request: UUID,
    permission: UUID,
    expected: UUID | None,
    source_tag: bytes,
) -> UUID | None:
    """Check the original delivery before reinterpreting or redoing any local read."""
    await require_interactive(db, ctx, idle)
    owner = await health_permission.retained(db, ctx, permission, allow_pause=False)
    previous = await db.get(
        Receipt, (owner.account_ref, owner.self_person_ref, request), populate_existing=True
    )
    if previous is None:
        return None
    if not hmac.compare_digest(
        previous.intent, _direct_intent(keys, owner, request, expected, source_tag)
    ):
        raise MemoryConflictError
    await require_interactive(db, ctx, idle, lock=True)
    return previous.revision


async def declare(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    command: Change,
    keys: Keys,
    *,
    source_tag: bytes,
) -> UUID:
    """Adopt one direct self declaration on a verified branch, never an erasure.

    The caller authenticates the complete original input before resolving it.
    A retry may arrive after correction or with another parser and clock.
    Only the original receipt can be returned. No lookup by current value.
    """
    await require_interactive(db, ctx, idle)
    command = Change.model_validate(command)
    if command.target is not None or command.declaration is None:
        raise MemoryConflictError
    owner = await health_permission.retained(db, ctx, command.permission, allow_pause=False)
    intent = _direct_intent(keys, owner, command.request, command.expected, source_tag)
    return await _store(db, ctx, idle, owner, command, keys, intent, resolve_target=True)


async def _store(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    owner: Permission,
    command: Change,
    keys: Keys,
    intent: bytes,
    *,
    resolve_target: bool,
) -> UUID:
    account, person = owner.account_ref, owner.self_person_ref
    previous = await db.get(Receipt, (account, person, command.request), populate_existing=True)
    if previous is not None:
        if not hmac.compare_digest(intent, previous.intent):
            raise MemoryConflictError
        await require_interactive(db, ctx, idle, lock=True)
        return previous.revision
    if owner.store_head != command.expected:
        raise MemoryConflictError
    generation, rows = await _load(db, owner, keys)
    current = {row.entry_ref: _open(keys, owner, row).declaration for row in rows}
    target = command.target
    if target is not None and target not in current:
        raise MemoryConflictError
    revision = uuid7()
    value = command.declaration
    if value is not None:
        matches = [
            ref
            for ref, saved in current.items()
            if (saved.dimension, saved.scope) == (value.dimension, value.scope)
        ]
        if resolve_target and len(matches) == 1:
            target = matches[0]
        if matches != ([target] if target is not None else []):
            raise MemoryConflictError
    after = [row for row in rows if row.entry_ref != target]
    addition = None
    if value is not None:
        entry = target or uuid7()
        nonce = token_bytes(12)
        aad = _binding(owner) + entry.bytes + revision.bytes
        sealed = nonce + AESGCM(keys.sealing).encrypt(nonce, value.model_dump_json().encode(), aad)
        if len(sealed) > 4096:
            raise MemoryConflictError
        addition = Statement(
            account_ref=account,
            self_person_ref=person,
            entry_ref=entry,
            revision=revision,
            sealed=sealed,
        )
        after.append(addition)

    await require_interactive(db, ctx, idle, lock=True)
    await db.execute(
        insert(Receipt).values(
            account_ref=account,
            self_person_ref=person,
            request_ref=command.request,
            revision=revision,
            generation=generation + 1,
            intent=intent,
            state_tag=_tag(keys, owner, revision, after),
        )
    )
    if target is not None:
        await db.execute(
            delete(Statement).where(
                Statement.account_ref == account,
                Statement.self_person_ref == person,
                Statement.entry_ref == target,
            )
        )
    if addition is not None:
        db.add(addition)
    owner.store_head = revision
    await db.flush()
    return revision


@dataclass(frozen=True, slots=True, repr=False)
class Finding:
    """One local comparison, bound to the exact statement revision evaluated."""

    revision: UUID
    effect: policy.Effect
    source: Ref | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.revision, UUID) or self.effect not in {
            "compatible",
            "incompatible",
            "unproven",
            "conflict",
        }:
            raise ValueError("invalid comparison evidence")


@dataclass(frozen=True, slots=True, repr=False)
class Comparison:
    proposal: policy.Proposal
    complete: bool
    findings: tuple[Finding, ...]
    # Only for a locally derived comparison. Direct producer attestations
    # have no lineage and may not be mixed into this evidence population.
    lineage: Lineage | None = None


def _effects(
    ctx: DanteContext, entries: dict[UUID, Declaration], comparison: Comparison
) -> dict[UUID, set[policy.Effect]] | None:
    graph = comparison.lineage
    if graph is not None:
        cut = graph.cut
        proposal = comparison.proposal
        if (
            cut.scope.account != ctx.principal.account_ref
            or cut.scope.person != ctx.self_person_ref
            or cut.scope.work != proposal.proposal_revision
            or cut.revision != proposal.evidence_revision
            or cut.purpose != proposal.permission
        ):
            return None
        admitted = graph.admitted(
            proof.source for proof in comparison.findings if isinstance(proof.source, Ref)
        )
    effects: dict[UUID, set[policy.Effect]] = {}
    for proof in comparison.findings:
        if proof.revision not in entries:
            return None
        if graph is not None:
            if not isinstance(proof.source, Ref):
                return None
            if proof.source not in admitted:
                continue
        elif proof.source is not None:
            return None
        effects.setdefault(proof.revision, set()).add(proof.effect)
    if graph is not None:
        graph.ensure_current()
    return effects


def _compare(
    ctx: DanteContext, entries: dict[UUID, Declaration], comparison: Comparison
) -> policy.Result:
    if comparison.complete is not True:
        return "UNAVAILABLE"
    try:
        effects = _effects(ctx, entries, comparison)
    except PermissionError:
        return "STALE"
    if effects is None:
        return "UNAVAILABLE"
    episodes = []
    for revision, value in entries.items():
        evidence = effects.get(revision, {"unproven"})
        effect: policy.Effect = next(iter(evidence)) if len(evidence) == 1 else "conflict"
        episodes.append(policy.Episode(value.mode, value.start, value.end, effect))
        episodes.extend(
            policy.Episode("intermittent", start, end, effect) for start, end in value.subsequent
        )
    snapshot = policy.Snapshot(
        ctx.principal.account_ref, ctx.self_person_ref, comparison.proposal, True, tuple(episodes)
    )
    return policy.evaluate(ctx, comparison.proposal, snapshot)


async def _assess_all(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    proposal: policy.Proposal,
    comparisons: tuple[Comparison, ...],
    keys: Keys,
    *,
    current: Callable[[], bool] | None = None,
) -> tuple[policy.Result, ...]:
    """The owner lock covers selection through local use. Never cache across transactions."""
    await require_interactive(db, ctx, idle)
    owner = await health_permission.retained(db, ctx, proposal.permission, allow_pause=False)
    results: tuple[policy.Result, ...]
    if (
        (current is not None and current() is not True)
        or comparisons[0].proposal != proposal
        or any(
            item.proposal.permission != proposal.permission
            or item.proposal.knowledge_revision != owner.store_head
            for item in comparisons
        )
    ):
        stale: policy.Result = "STALE"
        results = (stale,) * len(comparisons)
    else:
        try:
            _, rows = await _load(db, owner, keys)
            entries = {row.revision: _open(keys, owner, row).declaration for row in rows}
            if len(entries) != len(rows):
                raise MemoryConflictError
        except MemoryConflictError:
            unavailable: policy.Result = "UNAVAILABLE"
            results = (unavailable,) * len(comparisons)
        else:
            results = tuple(_compare(ctx, entries, item) for item in comparisons)
    await health_permission.require_grant(db, ctx, proposal.permission)
    await require_interactive(db, ctx, idle, lock=True)
    for comparison in comparisons:
        if comparison.lineage is not None:
            try:
                comparison.lineage.ensure_current()
            except PermissionError:
                stale_result: policy.Result = "STALE"
                return (stale_result,) * len(comparisons)
    return results


async def assess(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    proposal: policy.Proposal,
    *,
    purpose: str,
    recipient: str,
    keys: Keys,
    comparison: Comparison,
) -> policy.Result:
    """Only a current private comparison can affect an alternative."""
    if purpose != "health_proposals" or recipient != "self":
        return "RESTRICTED"
    (result,) = await _assess_all(db, ctx, idle, proposal, (comparison,), keys)
    return result


@dataclass(frozen=True, slots=True, repr=False)
class Alternatives:
    """Local only. The producer pins the whole population including proposal evidence."""

    account: UUID
    person: UUID
    work: UUID
    version: UUID
    comparisons: tuple[Comparison, ...]


@dataclass(frozen=True, slots=True, repr=False)
class Selection:
    """None of these sets authorizes a calendar change or a clinical assurance."""

    eligible: tuple[UUID, ...]
    unresolved: frozenset[UUID]


async def screen(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    alternatives: Alternatives,
    *,
    purpose: str,
    recipient: str,
    keys: Keys,
    current: Callable[[Alternatives], bool],
    limit: int,
) -> Selection | None:
    """Filter before preference ranking. Re-evaluate the exact batch before delivery.

    The local producer must protect its own revisions through consumption.
    Missing authorization or stale evidence withholds the entire projection.
    """
    if (
        purpose != "health_proposals"
        or recipient != "self"
        or alternatives.account != ctx.principal.account_ref
        or alternatives.person != ctx.self_person_ref
    ):
        return None
    comparisons = alternatives.comparisons
    if (
        not isinstance(comparisons, tuple)
        or type(limit) is not int
        or not 0 < len(comparisons) <= limit
        or not isinstance(alternatives.work, UUID)
        or not isinstance(alternatives.version, UUID)
    ):
        return None
    ids = tuple(c.proposal.proposal_revision for c in comparisons)
    if (
        len(set(ids)) != len(ids)
        or any(not isinstance(ref, UUID) for ref in ids)
        or any(
            not isinstance(c.proposal.evidence_revision, UUID) or not isinstance(c.findings, tuple)
            for c in comparisons
        )
    ):
        return None
    results = await _assess_all(
        db,
        ctx,
        idle,
        comparisons[0].proposal,
        comparisons,
        keys,
        current=lambda: current(alternatives),
    )
    eligible = []
    unresolved = set()
    for ref, decision in zip(ids, results, strict=True):
        if decision in {"NO_CONFLICT", "NO_APPLICABLE_RULE"}:
            eligible.append(ref)
        elif decision in {"UNKNOWN", "CONFLICT"}:
            unresolved.add(ref)
        elif decision != "EXCLUDE":
            return None
    if current(alternatives) is not True:
        return None
    return Selection(tuple(eligible), frozenset(unresolved))
