"""Withdrawal-only reconciliation for an isolated restore, never an HTTP command.

The recovery owner holds exclusive access and independently attests both
checkpoints and intervening withdrawals. Historical receipt keys are supplied
by the isolated writer, never included with chat text or old values in the feed. Unsupported changes keep the restored family in quarantine.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import MemoryReceiptRow as Receipt

from . import health_permission, owner
from .evidence import Checkpoint, manifest, rebuild
from .owner import MemoryConflictError
from .rules import MemoryChange


@dataclass(frozen=True, slots=True, repr=False)
class Withdrawal:
    command: MemoryChange | health_permission.HealthPermissionChoice
    revision: UUID
    recorded: datetime
    receipt_format: str | None = None

    def __post_init__(self) -> None:
        change = self.command
        if (
            (
                self.receipt_format is not None
                and (
                    not isinstance(self.receipt_format, str) or not isinstance(change, MemoryChange)
                )
            )
            or not isinstance(self.revision, UUID)
            or self.revision.version != 7
            or not isinstance(self.recorded, datetime)
            or self.recorded.utcoffset() is None
            or not isinstance(change, (MemoryChange, health_permission.HealthPermissionChoice))
        ):
            raise MemoryConflictError
        require_restriction(change)
        if change.expected == self.revision:
            raise MemoryConflictError


def require_restriction(change: MemoryChange | health_permission.HealthPermissionChoice) -> None:
    if isinstance(change, MemoryChange):
        if not owner.restorable_restriction(change):
            raise MemoryConflictError
        return
    # Internal copies can bypass Pydantic construction. A historical
    # restriction must refer to an existing permission under this notice.
    try:
        checked = health_permission.HealthPermissionChoice.model_validate(dict(change), strict=True)
    except ValueError:
        raise MemoryConflictError from None
    if (
        checked.decision not in {"pause", "revoke"}
        or checked.confirm_erasure != (checked.decision == "revoke")
        or checked.expected is None
    ):
        raise MemoryConflictError


@dataclass(frozen=True, slots=True, repr=False)
class Recovery:
    base: Checkpoint
    latest: Checkpoint
    withdrawals: tuple[Withdrawal, ...]
    # Ordered request IDs from the independently closed segment. Never
    # reconstruct this coverage index from the imported commands or DB.
    committed: tuple[UUID, ...] = ()
    # Issued from the authoritative history, never defaulted from the copy.
    commitment: str | None = None


def segment_digest(
    base: Checkpoint, latest: Checkpoint, withdrawals: tuple[Withdrawal, ...]
) -> str:
    """Bind the complete ordered segment, including superseded decisions.

    Produce this on the source side when closing the segment. Only the digest
    crosses the attestation boundary. A digest alone does not establish trust.
    """
    digest = sha256(b"dante.personal-withdrawals.v1\n")

    def feed(*fields: object) -> None:
        digest.update(
            json.dumps(fields, sort_keys=True, separators=(",", ":"), allow_nan=False).encode(
                "ascii"
            )
        )
        digest.update(b"\n")

    for cut in (base, latest):
        feed(
            str(cut.account),
            str(cut.person),
            cut.generation,
            str(cut.revision) if cut.revision else None,
            cut.status,
            cut.manifest,
        )
    feed(len(withdrawals))
    for index, event in enumerate(withdrawals):
        feed(
            index,
            "memory" if isinstance(event.command, MemoryChange) else "permission",
            event.command.model_dump(mode="json"),
            str(event.revision),
            event.recorded.astimezone(UTC).isoformat(timespec="microseconds"),
            event.receipt_format,
        )
    return digest.hexdigest()


def _validated(proof: Recovery | None, current: Owner, limit: int) -> Recovery:
    return validate_segment(proof, current.account_ref, current.self_person_ref, limit)


def validate_segment(proof: Recovery | None, account: UUID, person: UUID, limit: int) -> Recovery:
    if (
        not isinstance(proof, Recovery)
        or type(limit) is not int
        or limit < 1
        or not isinstance(proof.withdrawals, tuple)
        or not isinstance(proof.committed, tuple)
        or len(proof.withdrawals) > limit
        or len(proof.committed) != len(proof.withdrawals)
        or (bool(proof.withdrawals) and proof.commitment is None)
        or (
            proof.commitment is not None
            and (
                not isinstance(proof.commitment, str)
                or re.fullmatch(r"[a-f0-9]{64}", proof.commitment) is None
            )
        )
        or any(
            not isinstance(c, Checkpoint)
            or c.status != "COMMITTED"
            or (c.account, c.person) != (account, person)
            or type(c.generation) is not int
            or c.generation < 1
            or (c.revision is not None and not isinstance(c.revision, UUID))
            or (c.generation > 1 and c.revision is None)
            or not isinstance(c.manifest, str)
            or re.fullmatch(r"[a-f0-9]{64}", c.manifest) is None
            for c in (proof.base, proof.latest)
        )
        or (not proof.withdrawals and proof.base != proof.latest)
        or (bool(proof.withdrawals) and proof.base.manifest == proof.latest.manifest)
    ):
        raise MemoryConflictError

    # Health has its own revision lineage, independent of ordinary
    # generations. Timestamps cannot order the two families.
    generation, revision = proof.base.generation, proof.base.revision
    health: Withdrawal | None = None
    revisions: set[UUID] = set()
    requests: set[UUID] = set()
    for request, event in zip(proof.committed, proof.withdrawals, strict=True):
        if (
            not isinstance(event, Withdrawal)
            or not isinstance(request, UUID)
            or event.command.request != request
            or request in requests
            or event.revision in revisions
        ):
            raise MemoryConflictError
        requests.add(request)
        revisions.add(event.revision)
        if isinstance(event.command, MemoryChange):
            if event.command.expected != revision or event.revision == revision:
                raise MemoryConflictError
            generation += 1
            revision = event.revision
        else:
            if health is not None and (
                health.revision != event.command.expected
                or not isinstance(health.command, health_permission.HealthPermissionChoice)
                or health.command.decision != "pause"
                or event.command.decision != "revoke"
            ):
                raise MemoryConflictError
            health = event
    if (generation, revision) != (proof.latest.generation, proof.latest.revision):
        raise MemoryConflictError
    if proof.commitment is not None and proof.commitment != segment_digest(
        proof.base, proof.latest, proof.withdrawals
    ):
        raise MemoryConflictError
    return proof


async def _verify_replay(
    db: AsyncSession, ctx: DanteContext, current: Owner, proof: Recovery
) -> None:
    """A lost acknowledgement never waives checks on the supplied withdrawals."""
    if proof.latest.generation > proof.base.generation:
        expected = iter(w for w in proof.withdrawals if isinstance(w.command, MemoryChange))
        rows = await db.stream_scalars(
            select(Receipt)
            .where(
                Receipt.account_ref == current.account_ref,
                Receipt.self_person_ref == current.self_person_ref,
                Receipt.generation > proof.base.generation,
                Receipt.generation <= proof.latest.generation,
            )
            .order_by(Receipt.generation)
            .execution_options(populate_existing=True, yield_per=128)
        )
        try:
            async for row in rows:
                event = next(expected, None)
                if (
                    event is None
                    or not isinstance(event.command, MemoryChange)
                    or row.request_ref != event.command.request
                    or row.action != event.command.action
                    or row.revision != event.revision
                    or row.recorded_at != event.recorded.astimezone(UTC)
                    or (
                        event.receipt_format is not None
                        and owner.receipt_format(row.intent) != event.receipt_format
                    )
                ):
                    raise MemoryConflictError
                owner._verified_receipt(db, current, row, event.command, None, "SETTINGS", None)
        finally:
            await rows.close()
        if next(expected, None) is not None:
            raise MemoryConflictError
    # Only the terminal permission survives a revocation. Never reconstruct
    # protected data to prove that the earlier pause preceded it.
    for event in reversed(proof.withdrawals):
        if isinstance(event.command, health_permission.HealthPermissionChoice):
            state = await health_permission.decision_receipt(db, ctx, event.command)
            if (
                state.revision != event.revision
                or state.granted
                or state.paused != (event.command.decision == "pause")
                or state.changed_at != event.recorded.astimezone(UTC)
            ):
                raise MemoryConflictError
            break


async def reconcile(
    db: AsyncSession,
    ctx: DanteContext,
    *,
    authority: Callable[[], Recovery | None],
    now: datetime,
    limit: int,
) -> frozenset[UUID]:
    """Never expose the imported generation, even for an apparently complete queue."""
    async with db.begin_nested():
        current = await owner.locked(db, ctx)
        trusted = _validated(authority(), current, limit)
        # When only the permission changed, both ordinary headers match.
        # Compare the manifest to disambiguate those cuts. Otherwise a
        # replay needs just the single complete scan inside rebuild().
        original = None
        if trusted.withdrawals and trusted.base.matches(current):
            original = await manifest(db, ctx)
        if trusted.latest.matches(current) and (
            original is None or original == trusted.latest.manifest
        ):
            await _verify_replay(db, ctx, current, trusted)
        else:
            if original != trusted.base.manifest:
                raise MemoryConflictError
            for event in trusted.withdrawals:
                command = event.command
                if isinstance(command, MemoryChange):
                    result = await owner._apply(
                        db,
                        ctx,
                        command,
                        event.recorded,
                        restored=event.revision,
                        restored_format=event.receipt_format,
                    )
                    if result.replay or result.applied != event.revision:
                        raise MemoryConflictError
                else:
                    permission = await health_permission._decide(
                        db, ctx, command, event.recorded, restored=event.revision
                    )
                    if (
                        permission.revision != event.revision
                        or permission.granted
                        or permission.paused != (command.decision == "pause")
                    ):
                        raise MemoryConflictError
            await db.flush()
        # Verify the full final projection, including the absence of omitted
        # records and all scope revisions. A mismatch rolls back the savepoint.
        projection = await rebuild(db, ctx, now=now, independent=trusted.latest)
        if _validated(authority(), current, limit) != trusted:
            raise MemoryConflictError
        return projection
