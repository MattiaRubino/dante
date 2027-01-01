"""One call per admitted operation. No implicit retries, endpoint overrides or login tokens."""

from datetime import UTC, datetime
from typing import Protocol, runtime_checkable
from uuid import UUID

from dante.modules.intelligence.contracts.connector import (
    Attempt,
    Busy,
    CancelAttempt,
    CancelReceipt,
    CreationAttempt,
    Link,
    Page,
    Position,
    Proof,
    Scope,
    SegmentedBusy,
    Signal,
    UnknownStatus,
)


class PermanentFormatError(Exception):
    """The adapter cannot decode this response under the pinned protocol."""


def expired_calendar_cursor(
    position: Position, *, status_code: int, invalid_sync_token: bool
) -> Page:
    """Normalize only Calendar's qualified incremental sync error, never a generic 410."""
    if (
        type(status_code) is not int
        or status_code != 410
        or invalid_sync_token is not True
        or position.base is None
    ):
        raise PermanentFormatError("unqualified_sync_failure")
    return Page(position=position, status="expired")


class StatusDeferredError(Exception):
    """Authenticated earliest instant for the next check of this operation only."""

    def __init__(self, retry_at: datetime):
        if retry_at.utcoffset() is None:
            raise ValueError("unqualified_retry_time")
        self.retry_at = retry_at.astimezone(UTC)
        super().__init__("status_deferred")


class CalendarAdapter(Protocol):
    @property
    def binding(self) -> tuple[Link, UUID]:
        """Pinned service account and destination."""
        ...

    async def busy(self, scope: Scope) -> Busy | SegmentedBusy: ...
    async def page(self, position: Position) -> Page: ...
    async def patch(self, attempt: Attempt) -> Proof: ...
    async def status(self, correlation: UUID, operation: UUID | None) -> Proof: ...
    def sources(self, scope: Scope) -> frozenset[UUID]:
        """Resolve the current stable source IDs locally, without transport I/O."""
        ...

    def authentic(self, message: Signal | Proof | UnknownStatus) -> bool:
        """Local verification including producer, channel or operation binding."""
        ...


@runtime_checkable
class CreationAdapter(Protocol):
    async def create(self, attempt: CreationAttempt) -> Proof: ...


@runtime_checkable
class CancellationAdapter(Protocol):
    async def cancel(self, attempt: CancelAttempt) -> CancelReceipt: ...
    def authentic_receipt(self, message: CancelReceipt) -> bool: ...
