"""Source-side receipts for the independent withdrawal journal.

Only the canonical owner may execute the original command. The operator
persists PREPARED before that commit and conditionally appends COMMITTED
after readback. Neither function opens traffic or performs an external write.
"""

import json
from hashlib import sha256

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.chat import MemoryReceiptRow as Receipt

from . import health_permission, owner
from .evidence import Checkpoint, manifest
from .owner import MemoryConflictError
from .recovery import Recovery, Withdrawal, require_restriction, segment_digest, validate_segment
from .rules import MemoryChange

type Command = MemoryChange | health_permission.HealthPermissionChoice


def _preparation(ctx: DanteContext, base: Checkpoint, command: Command) -> str:
    if not isinstance(command, (MemoryChange, health_permission.HealthPermissionChoice)):
        raise MemoryConflictError
    require_restriction(command)
    validate_segment(Recovery(base, base, ()), ctx.principal.account_ref, ctx.self_person_ref, 1)
    if isinstance(command, MemoryChange) and command.expected != base.revision:
        raise MemoryConflictError
    fields = (
        "dante.withdrawal.prepared.v1",
        segment_digest(base, base, ()),
        "memory" if isinstance(command, MemoryChange) else "permission",
        command.model_dump(mode="json"),
    )
    return sha256(
        json.dumps(fields, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")
    ).hexdigest()


async def prepare(
    factory: async_sessionmaker[AsyncSession], ctx: DanteContext, base: Checkpoint, command: Command
) -> str:
    """Compare with the independently pinned base before recording a preparation."""
    identity = _preparation(ctx, base, command)
    async with factory.begin() as db:
        current = await owner.locked(db, ctx)
        if not base.matches(current):
            raise MemoryConflictError
        if isinstance(command, MemoryChange):
            if await db.get(Receipt, (base.account, base.person, command.request)) is not None:
                raise MemoryConflictError
        else:
            permission = await health_permission.state(db, ctx)
            if permission.revision != command.expected or not (
                permission.granted or (permission.paused and command.decision == "revoke")
            ):
                raise MemoryConflictError
        if await manifest(db, ctx) != base.manifest:
            raise MemoryConflictError
    return identity


async def readback(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    base: Checkpoint,
    command: Command,
    *,
    prepared: str,
) -> Recovery:
    """Read the exact receipt in a new transaction, even if the caller lost the response."""
    if prepared != _preparation(ctx, base, command):
        raise MemoryConflictError
    async with factory.begin() as db:
        current = await owner.locked(db, ctx)
        if isinstance(command, MemoryChange):
            receipt = await db.get(Receipt, (base.account, base.person, command.request))
            if receipt is None or receipt.generation != current.memory_generation:
                raise MemoryConflictError
            result = owner._verified_receipt(db, current, receipt, command, None, "SETTINGS", None)
            event = Withdrawal(
                command, result.applied, receipt.recorded_at, owner.receipt_format(receipt.intent)
            )
        else:
            state = await health_permission.decision_receipt(db, ctx, command)
            if (
                not state.revision
                or not state.changed_at
                or state.granted
                or state.paused != (command.decision == "pause")
            ):
                raise MemoryConflictError
            event = Withdrawal(command, state.revision, state.changed_at)
        latest = Checkpoint(
            base.account,
            base.person,
            current.memory_generation,
            current.memory_revision,
            "COMMITTED",
            await manifest(db, ctx),
        )
        proof = Recovery(
            base, latest, (event,), (command.request,), segment_digest(base, latest, (event,))
        )
        return validate_segment(proof, base.account, base.person, 1)


def assemble(
    base: Checkpoint, steps: tuple[Recovery, ...], *, committed: tuple[str, ...], limit: int
) -> Recovery:
    """The journal supplies its independently closed sequence, never the restored copy."""
    if (
        not isinstance(base, Checkpoint)
        or not isinstance(steps, tuple)
        or not isinstance(committed, tuple)
        or type(limit) is not int
        or limit < 1
        or len(steps) > limit
        or len(steps) != len(committed)
    ):
        raise MemoryConflictError
    end = base
    events = []
    for step, expected in zip(steps, committed, strict=True):
        validate_segment(step, base.account, base.person, 1)
        if len(step.withdrawals) != 1 or step.commitment != expected or step.base != end:
            raise MemoryConflictError
        events.append(step.withdrawals[0])
        end = step.latest
    rows = tuple(events)
    result = Recovery(
        base, end, rows, tuple(row.command.request for row in rows), segment_digest(base, end, rows)
    )
    return validate_segment(result, base.account, base.person, limit)
