"""Normalized references for the offline connector profile. Never wire tokens or credentials."""

from datetime import UTC, datetime
from typing import Literal, Self, get_args
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    PositiveInt,
    field_validator,
    model_validator,
)


class Record(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        strict=True,
        hide_input_in_errors=True,
        revalidate_instances="always",
    )

    @field_validator(
        "start",
        "end",
        "observed",
        "original_start",
        "expires",
        "deadline",
        "started",
        "deduplicate_until",
        "retry_at",
        check_fields=False,
    )
    @classmethod
    def absolute(cls, value: object) -> object:
        # Never compare the two folds of a local hour as equal.
        if isinstance(value, datetime):
            if value.utcoffset() is None:
                raise ValueError("missing_timezone")
            return value.astimezone(UTC)
        return value


class Window(Record):
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.start >= self.end:
            raise ValueError("empty_window")
        return self


class Link(Record):
    connection: UUID
    generation: PositiveInt
    organization: UUID
    account: UUID
    service: Literal["offline.calendar"] = "offline.calendar"
    protocol: PositiveInt = 1
    translator: PositiveInt = 1


class Scope(Record):
    link: Link
    collection: UUID
    filters: UUID
    window: Window
    expansion: Literal["instances"] = "instances"
    id_format: Literal["stable"] = "stable"


Verb = Literal["busy", "sync", "patch", "status", "create", "cancel"]
Mode = Literal["canonical_import", "mirror", "live_read", "projection", "action"]


class Profile(Record):
    verb: Verb
    mode: Mode
    recipient: UUID
    purpose: UUID
    fields: frozenset[str]
    guarantees: frozenset[str]
    version: PositiveInt = 1
    protocol: PositiveInt = 1
    translator: PositiveInt = 1
    service: Literal["offline.calendar"] = "offline.calendar"
    lifetime_seconds: PositiveInt
    max_checks: PositiveInt
    max_pages: PositiveInt
    max_changes: PositiveInt


class Grant(Record):
    ref: UUID
    owner: tuple[UUID, UUID]
    scope: Scope
    recipient: UUID
    purpose: UUID
    expires: AwareDatetime
    mandate: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    credential_ref: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    operations: frozenset[Verb]
    fields: frozenset[str]
    version: PositiveInt = 1


class Busy(Record):
    scope: Scope
    observed: AwareDatetime
    intervals: tuple[Window, ...]
    complete: bool


class BusySegment(Record):
    """Full intersections inside the parent window, never clipped at a cut."""

    revision: UUID
    answer: Busy
    # Independent boundary inventory at the start, not inferred from answer.
    incoming: tuple[Window, ...]


class SegmentedBusy(Record):
    """One offline translator reply. Never implies permission for follow-up calls."""

    partial: Busy
    revision: UUID
    segments: tuple[BusySegment, ...]


class External(Record):
    scope: Scope
    object_id: UUID
    original_start: AwareDatetime | None = None


class Change(Record):
    target: External
    revision: UUID
    previous: UUID | None = None
    state: Literal["present", "cancelled", "outside", "hidden"] = "present"
    slot: Window | None = None
    origin: Literal["independent", "echo", "unknown", "mixed"] = "unknown"
    command: UUID | None = None
    correlation: UUID | None = None

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if (self.state == "present") != (self.slot is not None):
            raise ValueError("invalid_change")
        if (self.command is None) != (self.correlation is None) or (self.origin == "echo") != (
            self.command is not None
        ):
            raise ValueError("invalid_correlation")
        return self


class Position(Record):
    scope: Scope
    base: UUID | None
    continuation: UUID | None
    loading: UUID
    claim: UUID


class Page(Record):
    position: Position
    changes: tuple[Change, ...] = ()
    more: UUID | None = None
    checkpoint: UUID | None = None
    status: Literal["ok", "partial", "expired"] = "ok"


class Channel(Record):
    ref: UUID
    scope: Scope
    producer: UUID
    expires: AwareDatetime


class Signal(Record):
    channel: Channel
    event: UUID


class Command(Record):
    ref: UUID
    target: External
    basis: UUID
    desired: Window
    expires: AwareDatetime
    invitation: bool = False
    replace_all: bool = False
    require_free: bool = False


class Creation(Record):
    """Create-only, immutable destination ID. No attendees, recurrence or updates."""

    ref: UUID
    target: External
    desired: Window
    expires: AwareDatetime


class CancelRequest(Record):
    ref: UUID
    original: UUID
    operation: UUID
    target: External


class _Admission(Record):
    correlation: UUID
    grant: UUID
    admission: UUID
    profile: Profile
    started: AwareDatetime
    deduplicate_until: AwareDatetime


class Attempt(_Admission):
    command: Command
    before: Window


class CreationAttempt(_Admission):
    command: Creation


class CancelAttempt(_Admission):
    command: CancelRequest


class CancelReceipt(Record):
    """Acknowledgment of receipt only. Never confirms an operation was cancelled."""

    command: UUID
    operation: UUID
    correlation: UUID


type ProofResult = Literal["accepted", "applied", "conflict", "rejected", "observed"]


class Callback(Record):
    target: External
    correlation: UUID
    command: UUID


class UnknownStatus(Callback):
    """Adapter-normalized identity only. Never copy a vendor payload into the journal."""

    result: str = Field(min_length=1, max_length=128, repr=False)
    operation: UUID

    @field_validator("result")
    @classmethod
    def unknown(cls, value: str) -> str:
        if not value.strip() or value in get_args(ProofResult.__value__):
            raise ValueError("not_an_unknown_status")
        return value


class Proof(Callback):
    result: ProofResult
    operation: UUID
    revision: UUID | None = None
    observed: Window | None = None
    delivered: bool | None = None
    # A group error is never evidence of a particular member's result.
    group_error: bool = Field(default=False, exclude_if=lambda value: not value)

    @model_validator(mode="after")
    def check_result(self) -> Self:
        if (self.result == "applied") != (self.revision is not None):
            raise ValueError("missing_or_unexpected_version")
        if (self.result == "observed") != (self.observed is not None):
            raise ValueError("missing_or_unexpected_observation")
        if self.group_error and self.result not in {"applied", "rejected", "conflict"}:
            raise ValueError("no_terminal_member")
        if self.delivered is not None and self.result != "applied":
            raise ValueError("no_delivery_basis")
        return self
