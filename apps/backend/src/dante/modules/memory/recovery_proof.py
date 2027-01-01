"""Receive an independently sealed withdrawal segment on an isolated copy.

The host owns the monotonic cursor, exclusive quarantine and the live local
revocation feed. Neither the restored DB nor a document can choose the pin.
Success is a reconciliation check only, never a service opening.
"""

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.jose import verify_attestation
from dante.context.contracts import DanteContext

from .evidence import verify_quarantine
from .owner import MemoryConflictError
from .recovery import Recovery, reconcile


class Position(BaseModel):
    """One position per closed withdrawal, independent of WAL and ordinary generations."""

    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", hide_input_in_errors=True)
    backup: UUID
    history: UUID
    epoch: int = Field(gt=0)
    stream: UUID
    cursor: int = Field(ge=0)
    previous: UUID
    sequence: int = Field(ge=0)
    segment: UUID


@dataclass(frozen=True, slots=True, repr=False)
class Grant:
    issuer: UUID
    audience: UUID
    kid: UUID
    x: str
    y: str
    position: Position
    digest: str
    start: datetime
    end: datetime
    recoverable_until: datetime

    def __post_init__(self) -> None:
        p = self.position
        if (
            type(p) is not Position
            or not isinstance(self.digest, str)
            or re.fullmatch(r"[a-f0-9]{64}", self.digest) is None
            or not all(
                isinstance(v, UUID) and v.int
                for v in (
                    self.issuer,
                    self.audience,
                    self.kid,
                    p.backup,
                    p.history,
                    p.stream,
                    p.previous,
                    p.segment,
                )
            )
            or not all(
                isinstance(s, str) and len(s) == 43 and s.isascii() for s in (self.x, self.y)
            )
            or not all(type(v) is int for v in (p.cursor, p.sequence, p.epoch))
            or p.epoch < 1
            or not 0 <= p.cursor <= p.sequence
            or (p.sequence == p.cursor) != (p.previous == p.segment)
        ):
            raise MemoryConflictError
        for key in ("start", "end", "recoverable_until"):
            object.__setattr__(self, key, _instant(getattr(self, key)))
        if self.end <= self.start:
            raise MemoryConflictError


class _Seal(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", hide_input_in_errors=True)
    schema_id: Literal["personal-withdrawals-v1"]
    iss: UUID
    aud: UUID
    iat: int
    exp: int
    position: Position
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    pending: int = Field(ge=0)
    protected_until: int
    exhaustive: bool
    prior_workers_fenced: bool


def _instant(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise MemoryConflictError
    return value.astimezone(UTC)


async def _read(fetch: Callable[[], Awaitable[bytes]], grant: Grant) -> _Seal:
    try:
        raw = verify_attestation(await fetch(), kid=str(grant.kid), x=grant.x, y=grant.y)
        seal = _Seal.model_validate_json(raw)
        start = datetime.fromtimestamp(seal.iat, UTC)
        end = datetime.fromtimestamp(seal.exp, UTC)
        retention = datetime.fromtimestamp(seal.protected_until, UTC)
    except ValueError, OverflowError, OSError, RecursionError:
        raise MemoryConflictError from None
    if (
        seal.iss != grant.issuer
        or seal.aud != grant.audience
        or seal.position != grant.position
        or seal.digest != grant.digest
        or seal.pending
        or not seal.exhaustive
        or not seal.prior_workers_fenced
        or not grant.start <= start < end <= grant.end
        or retention < max(end, grant.recoverable_until)
    ):
        raise MemoryConflictError
    return seal


async def reconcile_copy(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    proof: Recovery,
    *,
    current: Callable[[], Grant | None],
    fetch: Callable[[], Awaitable[bytes]],
    clock: Callable[[], datetime],
    limit: int,
) -> None:
    """Read the independent authority without holding a SQL connection.

    current() must be a nonblocking, locally fenced sample. A gap or a
    disconnected feed yields None. After commit a refusal keeps the copy
    isolated. Never undo a restriction to compensate for a lost response.
    """
    grant = current()
    if (
        not isinstance(grant, Grant)
        or not isinstance(proof, Recovery)
        or grant.digest != proof.commitment
        or not isinstance(proof.withdrawals, tuple)
        or type(limit) is not int
        or limit < 1
        or len(proof.withdrawals) > limit
        or grant.position.sequence - grant.position.cursor != len(proof.withdrawals)
    ):
        raise MemoryConflictError
    last = _instant(clock())
    if not grant.start <= last < grant.end:
        raise MemoryConflictError
    seal = await _read(fetch, grant)
    start = datetime.fromtimestamp(seal.iat, UTC)
    end = datetime.fromtimestamp(seal.exp, UTC)

    def check() -> Recovery:
        nonlocal last
        snapshot = current()
        at = _instant(clock())
        if snapshot != grant or at < last or not start <= at < end:
            raise MemoryConflictError
        last = at
        return proof

    check()
    async with factory.begin() as db:
        await reconcile(db, ctx, authority=check, now=last, limit=limit)
        check()
    check()
    if await _read(fetch, grant) != seal:
        raise MemoryConflictError
    check()
    async with factory.begin() as db:
        await verify_quarantine(db, ctx, proof.latest)
        check()
    check()
