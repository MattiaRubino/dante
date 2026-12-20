"""Private general dialogue. No domain subjects or cross-conversation parents."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class ChatConversationRow(Base):
    __tablename__ = "chat_conversation"
    __table_args__ = (
        CheckConstraint("uuid_extract_version(chat_ref) IS NOT DISTINCT FROM 7", name="uuidv7"),
        CheckConstraint(
            "revision > 0 AND char_length(title) <= 120 AND (deleted = (title = ''))",
            name="metadata",
        ),
        UniqueConstraint("account_ref", "client_ref"),
        Index("ix_chat_library", "account_ref", "archived", "pinned", "updated_at"),
    )

    chat_ref: Mapped[UUID] = mapped_column(primary_key=True)
    account_ref: Mapped[UUID] = mapped_column(ForeignKey("dante.account.account_ref"))
    client_ref: Mapped[UUID]
    title: Mapped[str] = mapped_column(Text)
    pinned: Mapped[bool]
    archived: Mapped[bool]
    deleted: Mapped[bool]
    revision: Mapped[int]
    head_ref: Mapped[UUID | None]
    read_ref: Mapped[UUID | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ChatTurnRow(Base):
    __tablename__ = "chat_turn"
    __table_args__ = (
        CheckConstraint("uuid_extract_version(turn_ref) IS NOT DISTINCT FROM 7", name="uuidv7"),
        CheckConstraint(
            "status IN ('running','completed','stopped','failed','unknown','deleted','refused') AND ((answer IS NOT NULL) = (status = 'completed'))",
            name="publication",
        ),
        CheckConstraint(
            "charge >= 0 AND reserved >= 0 AND char_length(question) <= 8000 AND (status = 'deleted') = (question = '')",
            name="receipt",
        ),
        UniqueConstraint("chat_ref", "turn_ref"),
        UniqueConstraint("chat_ref", "request_ref"),
        ForeignKeyConstraint(
            ["chat_ref", "parent_ref"],
            ["dante.chat_turn.chat_ref", "dante.chat_turn.turn_ref"],
            name="fk_chat_turn_parent",
        ),
        Index("ix_chat_path", "chat_ref", "parent_ref", "turn_ref"),
        Index(
            "ix_chat_running", "chat_ref", unique=True, postgresql_where=text("status = 'running'")
        ),
    )

    turn_ref: Mapped[UUID] = mapped_column(primary_key=True)
    chat_ref: Mapped[UUID] = mapped_column(ForeignKey("dante.chat_conversation.chat_ref"))
    request_ref: Mapped[UUID]
    parent_ref: Mapped[UUID | None]
    source_ref: Mapped[UUID | None]
    quote_ref: Mapped[UUID | None]
    quotation: Mapped[str | None] = mapped_column(Text)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(Text)
    reserved: Mapped[int] = mapped_column(BigInteger)
    charge: Mapped[int] = mapped_column(BigInteger)
    input_tokens: Mapped[int | None]
    cached_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    reasoning_tokens: Mapped[int | None]
    latency_ms: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
