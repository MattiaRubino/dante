"""Withdrawal-only reconciliation for an isolated restore, never an HTTP command.

The recovery owner holds exclusive access and independently attests both
checkpoints and intervening withdrawals. Historical receipt keys are supplied
by the isolated writer, never included with chat text or old values in the feed. Unsupported changes keep the restored family in quarantine.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext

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
            or change.confirm_erasure is not True
        ):
            raise MemoryConflictError
        if isinstance(change, MemoryChange):
            if not owner.restorable_erasure(change):
                raise MemoryConflictError
            return
        # Internal copies can bypass Pydantic construction. A historical
        # revocation must refer to an existing permission under this notice.
        try:
            checked = health_permission.HealthPermissionChoice.model_validate(
                dict(change), strict=True
            )
        except ValueError:
            raise MemoryConflictError from None
        if checked.decision != "revoke" or checked.expected is None:
            raise MemoryConflictError


@dataclass(frozen=True, slots=True, repr=False)
class Recovery:
    base: Checkpoint
    latest: Checkpoint
    withdrawals: tuple[Withdrawal, ...]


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
        trusted = authority()
        if (
            trusted is None
            or type(limit) is not int
            or limit < 1
            or not isinstance(trusted.withdrawals, tuple)
            or len(trusted.withdrawals) > limit
            or any(
                c.status != "COMMITTED"
                or (c.account, c.person) != (current.account_ref, current.self_person_ref)
                for c in (trusted.base, trusted.latest)
            )
            or len({w.revision for w in trusted.withdrawals}) != len(trusted.withdrawals)
            or len({w.command.request for w in trusted.withdrawals}) != len(trusted.withdrawals)
        ):
            raise MemoryConflictError
        original = await manifest(db, ctx)
        if original != trusted.latest.manifest:
            if original != trusted.base.manifest or not trusted.base.matches(current):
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
                        or permission.paused
                    ):
                        raise MemoryConflictError
            await db.flush()
        # Verify the full final projection, including the absence of omitted
        # records and all scope revisions. A mismatch rolls back the savepoint.
        projection = await rebuild(db, ctx, now=now, independent=trusted.latest)
        if authority() != trusted:
            raise MemoryConflictError
        return projection
