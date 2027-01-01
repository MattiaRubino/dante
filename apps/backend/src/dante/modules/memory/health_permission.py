"""Versioned permission for the owner's private proposal purpose only.

This record is neither a clinical assertion nor authority to send data to a
provider. The owner lock is shared with withdrawal and recovery. No chat
message, photo, model output or information about a condition belongs here.
"""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid7

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.platform.database.mappings.chat import MemoryHealthPermissionRow as Permission
from dante.platform.database.mappings.chat import MemoryHealthReceiptRow as Receipt

from .owner import MemoryConflictError, locked


class HealthPermissionChoice(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    purpose: Literal["health_proposals"]
    notice_version: StrictInt = Field(ge=1, le=1)
    decision: Literal["grant", "pause", "resume", "revoke"]
    confirm_erasure: StrictBool
    expected: UUID | None
    request: UUID


class HealthPermissionState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    revision: UUID | None
    granted: bool
    paused: bool
    changed_at: datetime | None


async def _current(db: AsyncSession, ctx: DanteContext) -> Permission | None:
    owner = await locked(db, ctx)
    row: Permission | None = await db.scalar(
        select(Permission)
        .where(
            Permission.account_ref == owner.account_ref,
            Permission.self_person_ref == owner.self_person_ref,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return row


def _project(row: Permission | None) -> HealthPermissionState:
    if row is None:
        return HealthPermissionState(revision=None, granted=False, paused=False, changed_at=None)
    if row.notice_version != 1 or row.purpose != "health_proposals":
        raise MemoryConflictError
    return HealthPermissionState(
        revision=row.revision,
        granted=row.granted,
        paused=row.decision == "pause",
        changed_at=row.changed_at,
    )


async def state(db: AsyncSession, ctx: DanteContext) -> HealthPermissionState:
    return _project(await _current(db, ctx))


async def require_grant(db: AsyncSession, ctx: DanteContext, revision: UUID) -> None:
    """Check again at use and publication. Re-grant never revives older work."""
    current = await state(db, ctx)
    if not current.granted or current.revision != revision:
        raise MemoryConflictError


async def retained(
    db: AsyncSession, ctx: DanteContext, revision: UUID, *, allow_pause: bool
) -> Permission:
    """Only self-management may inspect retained values while use is paused."""
    row = await _current(db, ctx)
    current = _project(row)
    if (
        row is None
        or current.revision != revision
        or not (current.granted or (allow_pause and current.paused))
    ):
        raise MemoryConflictError
    return row


def _same_request(row: Permission | None, command: HealthPermissionChoice) -> bool:
    if command.confirm_erasure != (command.decision == "revoke"):
        raise MemoryConflictError
    if row is not None and row.request_ref == command.request:
        if (row.previous, row.decision, row.purpose, row.notice_version) != (
            command.expected,
            command.decision,
            command.purpose,
            command.notice_version,
        ):
            raise MemoryConflictError
        return True
    return False


async def decision_receipt(
    db: AsyncSession, ctx: DanteContext, command: HealthPermissionChoice
) -> HealthPermissionState:
    """Only the currently attested decision can be recovered, never an older grant."""
    row = await _current(db, ctx)
    if not _same_request(row, command):
        raise MemoryConflictError
    return _project(row)


async def decide(
    db: AsyncSession, ctx: DanteContext, command: HealthPermissionChoice, now: datetime
) -> HealthPermissionState:
    return await _decide(db, ctx, command, now, restored=None)


async def _decide(
    db: AsyncSession,
    ctx: DanteContext,
    command: HealthPermissionChoice,
    now: datetime,
    *,
    restored: UUID | None,
) -> HealthPermissionState:
    if restored is not None and command.decision not in {"pause", "revoke"}:
        raise MemoryConflictError
    row = await _current(db, ctx)
    current = _project(row)
    if _same_request(row, command):
        return current
    allowed = (
        {"pause", "revoke"}
        if current.granted
        else {"resume", "revoke"}
        if current.paused
        else {"grant"}
    )
    if current.revision != command.expected or command.decision not in allowed:
        raise MemoryConflictError
    if row is None:
        row = Permission(
            account_ref=ctx.principal.account_ref,
            self_person_ref=ctx.self_person_ref,
            purpose=command.purpose,
        )
        db.add(row)
    if command.decision == "revoke":
        # The receipt FK erases all current envelopes in the same transaction.
        # Withdrawal must still work when the decryption service is unavailable.
        await db.execute(
            delete(Receipt).where(
                Receipt.account_ref == row.account_ref,
                Receipt.self_person_ref == row.self_person_ref,
            )
        )
        row.store_head = None
    row.previous = command.expected
    row.request_ref = command.request
    row.revision = restored if restored is not None else uuid7()
    row.notice_version = command.notice_version
    row.decision = command.decision
    row.granted = command.decision in {"grant", "resume"}
    row.changed_at = now
    await db.flush()
    return _project(row)
