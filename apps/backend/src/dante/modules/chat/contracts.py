"""Closed Home contracts. All refs except the submission key are conversation-scoped."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from dante.platform.http.problem import ProblemError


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
    variants: list[UUID]
    created: datetime
    finished: datetime | None


class ChatPage(BaseModel):
    item: ChatItem
    head: UUID
    tip: UUID
    turns: list[ChatExchange]
    older: bool
    newer: bool


class ChatSend(Input):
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
    action: Literal["pin", "unpin", "archive", "restore", "rename", "delete", "read", "stop"]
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
