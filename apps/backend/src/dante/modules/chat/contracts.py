"""Closed Home contracts. All refs except the submission key are conversation-scoped."""

from datetime import UTC, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from dante.modules.temporal.placement_read import PlacementWindow
from dante.platform.http.problem import ProblemError
from dante.platform.time import validate_iana_timezone


def problem(reason: str, status: int = 409) -> ProblemError:
    return ProblemError(
        status=status,
        code="chat." + reason,
        category="chat",
        title="Conversation unavailable",
        detail="Check the conversation state.",
    )


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ChatQuery(Input):
    query: str = Field(default="", max_length=120, pattern=r"^[^\x00]*$")
    archived: bool = False
    within: UUID | None = None
    offset: int = Field(default=0, ge=0, le=1_000_000)


class ChatItem(BaseModel):
    id: UUID
    title: str
    revision: int
    pinned: bool
    isolated: bool = False
    archived: bool
    unread: bool
    pending: bool
    updated: datetime
    match: UUID | None = None
    excerpt: str | None = None


class ChatLibrary(BaseModel):
    items: list[ChatItem]
    more: bool


class ChatWindow(Input):
    id: UUID
    branch: UUID | None = None
    before: UUID | None = None
    after: UUID | None = None


class ChatExchange(BaseModel):
    id: UUID
    parent: UUID | None
    request: UUID
    question: str
    answer: str | None
    status: str
    quote: UUID | None
    excerpt: str | None
    instance_decision: bool = False
    activity_options: list[str] | None = Field(default=None, min_length=2, max_length=2)
    variants: list[UUID]
    created: datetime
    finished: datetime | None


class PresentationV1(Input):
    """Server-issued order of one complete page of numbered alternatives."""

    id: UUID
    turn: UUID
    view: UUID
    revision: int = Field(strict=True, gt=0)
    surface_ref: UUID
    page_ref: UUID
    ordered_options: list[UUID] = Field(min_length=1, max_length=2)
    event_ref: UUID

    @model_validator(mode="after")
    def unique_options(self) -> Self:
        if len(set(self.ordered_options)) != len(self.ordered_options):
            raise ValueError("Repeated option")
        return self


class ChatPage(BaseModel):
    presentation: PresentationV1 | None = None
    item: ChatItem
    head: UUID
    tip: UUID
    turns: list[ChatExchange]
    older: bool
    newer: bool


class ChatSend(Input):
    presentation_ref: UUID | None = None
    view_zone_id: str | None = Field(default=None, min_length=1, max_length=255)
    id: UUID
    request: UUID
    head: UUID | None = None
    parent: UUID | None = None
    source: UUID | None = None
    question: str = Field(min_length=1, max_length=8000, pattern=r"^[^\x00]*$")
    quote: UUID | None = None
    excerpt: str | None = Field(default=None, min_length=1, max_length=1000, pattern=r"^[^\x00]*$")
    language: Literal["it", "en"] = "it"


class ChatChange(Input):
    id: UUID
    action: Literal[
        "pin",
        "unpin",
        "archive",
        "restore",
        "rename",
        "delete",
        "read",
        "stop",
        "isolate",
        "unisolate",
    ]
    revision: int | None = None
    turn: UUID | None = None
    title: str | None = Field(
        default=None, min_length=1, max_length=120, pattern=r"^[^\x00-\x1f]*$"
    )


class ChatReceipt(BaseModel):
    timeline_changed: bool = False
    id: UUID
    turn: UUID | None
    state: str


class ChatOutcomeQuery(Input):
    id: UUID
    request: UUID
    include_current: bool = Field(default=False, strict=True)


class _Projection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Interval(_Projection):
    start: AwareDatetime
    end: AwareDatetime
    zone: str

    @model_validator(mode="after")
    def ordered(self) -> Self:
        validate_iana_timezone(self.zone)
        if self.start.astimezone(UTC) >= self.end.astimezone(UTC):
            raise ValueError("Invalid availability interval")
        return self


class BasePart(_Projection):
    clause: UUID
    as_of: AwareDatetime


class ReadPart(BasePart):
    kind: Literal["availability"]
    result: Literal["WINDOW", "NO_WINDOW", "UNKNOWN", "DENIED"]
    window: Interval | None

    @model_validator(mode="after")
    def check_window(self) -> Self:
        if (self.result == "WINDOW") != (self.window is not None):
            raise ValueError("Inconsistent availability result")
        return self


class WatchView(_Projection):
    ref: UUID
    revision: int = Field(gt=0)
    state: Literal["ACTIVE", "STOPPED", "EXPIRED", "FAILED", "REVOKED", "PUBLISHED"]
    deadline: AwareDatetime
    card_ref: UUID | None

    @model_validator(mode="after")
    def check_card(self) -> Self:
        if self.card_ref and self.state != "PUBLISHED":
            raise ValueError("Unpublished card")
        return self


class WatchPart(BasePart):
    kind: Literal["watch"]
    admission: Literal[
        "NOT_REQUESTED", "CONDITION_FALSE", "UNRESOLVED", "REFUSED", "ACCEPTED", "OUTCOME_UNKNOWN"
    ]
    current: WatchView | None

    @model_validator(mode="after")
    def check_admission(self) -> Self:
        if self.current and self.admission != "ACCEPTED":
            raise ValueError("No verified admission")
        return self


class MovePart(BasePart):
    kind: Literal["move"]
    result: Literal["preview", "awaiting_confirmation", "committed", "rejected", "uncertain"]
    evidence_ref: UUID | None
    current: PlacementWindow | None = None

    @model_validator(mode="after")
    def verified(self) -> Self:
        if self.current is not None and self.result != "committed":
            raise ValueError("Current placement requires a committed move")
        return self


class MemoryPart(BasePart):
    kind: Literal["memory"]
    result: Literal["candidate", "adopted", "corrected", "suspended", "withdrawn"]
    controlled_ref: UUID | None


class LimitPart(BasePart):
    kind: Literal["limit"]
    reason: Literal[
        "incomplete", "unsupported", "unavailable", "needs_input", "not_permitted", "superseded"
    ]


OutcomePart = Annotated[
    ReadPart | WatchPart | MovePart | MemoryPart | LimitPart, Field(discriminator="kind")
]
TurnState = Literal["running", "completed", "stopped", "refused", "failed", "unknown"]
SyncHint = Literal["timeline", "plan", "watches", "memory"]


class ChatOutcomeV1(_Projection):
    version: Literal[1]
    id: UUID
    request: UUID
    turn: UUID
    turn_state: TurnState
    parts: list[OutcomePart]
    sync: list[SyncHint]

    @model_validator(mode="after")
    def unique_parts(self) -> Self:
        if len({(p.clause, p.kind) for p in self.parts}) != len(self.parts):
            raise ValueError("Duplicate outcome part")
        return self
