"""One call per admitted operation. No implicit retries, endpoint overrides or login tokens."""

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
)


class PermanentFormatError(Exception):
    """The adapter cannot decode this response under the pinned protocol."""


class CalendarAdapter(Protocol):
    @property
    def binding(self) -> tuple[Link, UUID]:
        """Pinned service account and destination."""
        ...

    async def busy(self, scope: Scope) -> Busy | SegmentedBusy: ...
    async def page(self, position: Position) -> Page: ...
    async def patch(self, attempt: Attempt) -> Proof: ...
    async def status(self, correlation: UUID, operation: UUID | None) -> Proof: ...
    def authentic(self, message: Signal | Proof) -> bool:
        """Local verification including producer, channel or operation binding."""
        ...


@runtime_checkable
class CreationAdapter(Protocol):
    async def create(self, attempt: CreationAttempt) -> Proof: ...


@runtime_checkable
class CancellationAdapter(Protocol):
    async def cancel(self, attempt: CancelAttempt) -> CancelReceipt: ...
    def authentic_receipt(self, message: CancelReceipt) -> bool: ...
