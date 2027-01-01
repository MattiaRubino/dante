"""C24 before C26 before C16. Never infer recovery authority from a restored row."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import Literal, Protocol, runtime_checkable
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Context,
)
from dante.platform.database.mappings.auth import AccountRow
from dante.platform.database.mappings.watches import PrivateWatchRow as Watch
from dante.platform.database.mappings.watches import WatchEpochRow as Epoch


class WorkError(ValueError):
    """Abort the entire unit of work. Never retry under a fresh identity."""


COMMAND_SECONDS = 3.0


@asynccontextmanager
async def write_transaction(
    factory: async_sessionmaker[AsyncSession], end: float | None = None
) -> AsyncIterator[AsyncSession]:
    # Include connection checkout and owner-lock waits in the same budget
    # as solving. Never cancel commit/rollback to report a false rejection.
    if end is None:
        end = monotonic() + COMMAND_SECONDS
    async with factory.begin() as db:
        budget = asyncio.timeout(end - monotonic())
        try:
            async with budget:
                yield db
                if monotonic() >= end:
                    raise WorkError("timeout")
        except TimeoutError as exc:
            if not budget.expired():
                raise
            raise WorkError("timeout") from exc


@dataclass(frozen=True, slots=True)
class Owner:
    account: UUID
    person: UUID

    @property
    def key(self) -> tuple[UUID, UUID]:
        return self.account, self.person


@dataclass(frozen=True, slots=True)
class Fence:
    """Short-lived capability from the independent authority, never a request field."""

    owner: Owner
    history: UUID
    epoch: int
    generation: int
    valid_until: datetime
    version: int = 1

    def __post_init__(self) -> None:
        if self.valid_until.utcoffset() is None or any(
            type(n) is not int or n < 1 for n in (self.epoch, self.generation, self.version)
        ):
            raise WorkError("bad_authority")
        # A local repeated hour has two distinct instants even with one tzinfo.
        object.__setattr__(self, "valid_until", self.valid_until.astimezone(UTC))


class Authority(Protocol):
    def current(self, owner: Owner, epoch: int) -> Fence | None:
        """Local check of an independently fenced grant. No remote I/O under lock.

        Return None on lost authority, unknown restore coverage, pending revocation,
        unaccounted outputs, or an incompatible history. No default issuer.
        """
        ...


@runtime_checkable
class TimedAuthority(Authority, Protocol):
    def current_at(self, owner: Owner, epoch: int, database_at: datetime) -> Fence | None:
        """Check the same live grant against the current transaction's clock sample."""
        ...


def current_at(authority: Authority, owner: Owner, epoch: int, at: datetime) -> Fence | None:
    if isinstance(authority, TimedAuthority):
        return authority.current_at(owner, epoch, at)
    return authority.current(owner, epoch)


def permits_at(authority: Authority, fence: Fence, at: datetime) -> bool:
    """Check the database sample too, even if the host still grants the same epoch."""
    return current_at(authority, fence.owner, fence.epoch, at) == fence and at < fence.valid_until


@dataclass(frozen=True, slots=True)
class Profile:
    """Independent switches. No authority is recovered from the application database."""

    cadence_minutes: int
    capacity: int
    controls: bool = False
    admit: bool = False
    check: bool = False
    publish: bool = False
    expose: bool = False
    source: Literal["AVAILABLE", "UNKNOWN", "REMOVED"] = "UNKNOWN"
    revoked: bool = False

    @property
    def ready(self) -> bool:
        return self.admit is True and self.can_fulfill

    @property
    def can_fulfill(self) -> bool:
        """A covered mandate needs live controls and resources, not new issuance."""
        return (
            all(x is True for x in (self.controls, self.check, self.publish, self.expose))
            and self.revoked is False
            and self.source == "AVAILABLE"
            and type(self.cadence_minutes) is int
            and 0 < self.cadence_minutes <= 1440
            and type(self.capacity) is int
            and 0 < self.capacity < 2**63
        )

    def covers(self, watch: Watch, due: datetime | None) -> bool:
        """The pending check is already reserved. Count only later grid instants."""
        if not self.can_fulfill or self.cadence_minutes * 60 != watch.cadence_seconds:
            return False
        remaining = 0
        if due is not None:
            step = timedelta(seconds=watch.cadence_seconds)
            if not watch.anchor_at < due < watch.deadline or (due - watch.anchor_at) % step:
                return False
            remaining = (watch.deadline - due - timedelta.resolution) // step
        return all(
            used + remaining <= min(limit, self.capacity)
            for used, limit in (
                (watch.nodes, watch.node_limit),
                (watch.units, watch.unit_limit),
                (watch.exams, watch.exam_limit),
            )
        )

    @property
    def can_show_card(self) -> bool:
        """A past publication is visible only with a current exposure grant."""
        return (
            self.expose is True
            and self.revoked is False
            and self.source in {"AVAILABLE", "UNKNOWN"}
        )


@runtime_checkable
class Policy(Authority, Protocol):
    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        """Local snapshot under the same owner fence. None target means new issuance."""
        ...


async def now(db: AsyncSession) -> datetime:
    # transaction_timestamp would ignore time spent waiting for the lock.
    value: datetime = (await db.execute(text("SELECT clock_timestamp()"))).scalar_one()
    return value


async def guard(db: AsyncSession, f: Fence, *, control: bool = False) -> Epoch:
    if not db.in_transaction():
        raise WorkError("transaction_required")
    if await db.scalar(
        text("SELECT pg_is_in_recovery() OR current_setting('transaction_read_only') = 'on'")
    ):
        raise WorkError("primary_required")
    row = await db.get(
        Epoch, (*f.owner.key, f.epoch), with_for_update={"read": True}, populate_existing=True
    )
    if row is None or row.state == "ISOLATED":
        raise WorkError("isolated")
    if (
        row.format_version != 1
        or f.version != row.format_version
        or f.history != row.history_ref
        or row.generation != f.generation
    ):
        raise WorkError("stale_generation")
    if not control and row.state != "OPEN":
        raise WorkError("retired_epoch")
    return row


async def authorized(
    db: AsyncSession, authority: Authority, f: Fence, epoch: Epoch, *, control: bool = False
) -> datetime:
    at = await now(db)
    if (
        not permits_at(authority, f, at)
        or at < epoch.opens_at
        or (not control and at >= epoch.ends_at)
    ):
        raise WorkError("unproven_history")
    return at


async def lock_owner(db: AsyncSession, owner: Owner) -> None:
    # Account has a dedicated lock capability. Direct FOR UPDATE is forbidden.
    await db.execute(
        text("SELECT dante.acquire_account_security_lock(:account)"), {"account": owner.account}
    )
    current = await db.scalar(
        select(Context.self_person_ref)
        .join(AccountRow, AccountRow.account_ref == Context.account_ref)
        .where(Context.account_ref == owner.account, AccountRow.status_code == "active")
        .with_for_update(read=True, of=Context)
    )
    if current != owner.person:
        raise WorkError("owner_changed")
