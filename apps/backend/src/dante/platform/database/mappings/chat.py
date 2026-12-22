"""Private general dialogue. No domain subjects or cross-conversation parents."""

from datetime import date, datetime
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
        CheckConstraint("request_language IN ('it','en')", name="language"),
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

    request_language: Mapped[str | None] = mapped_column(Text)
    expected_head: Mapped[UUID | None]
    view_zone_id: Mapped[str | None] = mapped_column(Text)
    availability_receipt: Mapped[str | None] = mapped_column(Text)
    timeline_action: Mapped[str | None] = mapped_column(Text)
    timeline_day: Mapped[date | None]
    read_zone: Mapped[str | None] = mapped_column(Text)
    proposal_activity_ref: Mapped[UUID | None] = mapped_column(
        ForeignKey(
            "dante.activity_intention.activity_ref",
            name="fk_chat_proposal_activity",
            ondelete="SET NULL",
        )
    )
    proposal_revision: Mapped[UUID | None]


class ChatAttemptRow(Base):
    __tablename__ = "chat_attempt"
    __table_args__ = (
        UniqueConstraint("invocation_ref"),
        UniqueConstraint("turn_ref", "ordinal"),
        CheckConstraint(
            "uuid_extract_version(attempt_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(invocation_ref) IS NOT DISTINCT FROM 7 AND ordinal IN (1,2) AND length(route) = 64",
            name="identity",
        ),
        CheckConstraint(
            "reserved >= 0 AND charge >= 0 AND input_tokens >= 0 AND output_tokens >= 0 AND cached_tokens >= 0 AND write_tokens >= 0 AND reasoning_tokens >= 0 AND reasoning_tokens <= output_tokens AND cached_tokens + write_tokens <= input_tokens",
            name="accounting",
        ),
        CheckConstraint(
            "outcome IN ('dispatching','unknown','rejected','completed','incomplete','invalid','settled','refused','conflict') AND ((outcome = 'dispatching') = (finished_at IS NULL)) AND (outcome NOT IN ('dispatching','unknown','conflict') OR charge >= reserved) AND (outcome <> 'rejected' OR charge = 0)",
            name="outcome",
        ),
    )

    attempt_ref: Mapped[UUID] = mapped_column(primary_key=True)
    turn_ref: Mapped[UUID] = mapped_column(ForeignKey("dante.chat_turn.turn_ref"))
    invocation_ref: Mapped[UUID]
    ordinal: Mapped[int]
    policy: Mapped[str] = mapped_column(Text)
    strategy: Mapped[str] = mapped_column(Text)
    route: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(Text)
    tariff: Mapped[str] = mapped_column(Text)
    reserved: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    outcome: Mapped[str] = mapped_column(Text)
    charge: Mapped[int] = mapped_column(BigInteger)
    input_tokens: Mapped[int | None]
    output_tokens: Mapped[int | None]
    cached_tokens: Mapped[int | None]
    write_tokens: Mapped[int | None]
    reasoning_tokens: Mapped[int | None]
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ActivityPreferenceRow(Base):
    __tablename__ = "activity_preference"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_preference_owner",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["activity_ref", "self_person_ref"],
            ["dante.activity_intention.activity_ref", "dante.activity_intention.self_person_ref"],
            name="fk_preference_activity",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "(minutes IS NOT NULL OR period IS NOT NULL) AND minutes BETWEEN 1 AND 1440 AND period IN ('morning','afternoon','evening')",
            name="value",
        ),
        CheckConstraint(
            "(temporary = (until_at IS NOT NULL)) AND (until_at IS NULL OR until_at > since_at) AND char_length(zone_id) BETWEEN 1 AND 255",
            name="window",
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID]
    activity_ref: Mapped[UUID] = mapped_column(primary_key=True)
    temporary: Mapped[bool] = mapped_column(primary_key=True)
    minutes: Mapped[int | None]
    period: Mapped[str | None] = mapped_column(Text)
    zone_id: Mapped[str] = mapped_column(Text)
    since_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    until_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revision: Mapped[UUID]
