"""Private general dialogue. No domain subjects or cross-conversation parents."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    FetchedValue,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class ChatConversationRow(Base):
    __tablename__ = "chat_conversation"
    # The isolation flag is explicitly loaded by summary readers. The legacy
    # move writer must not request it via INSERT RETURNING before revision 222.
    __mapper_args__ = {"eager_defaults": False}  # noqa: RUF012 - SQLAlchemy mapper configuration
    __table_args__ = (
        CheckConstraint("uuid_extract_version(chat_ref) IS NOT DISTINCT FROM 7", name="uuidv7"),
        CheckConstraint(
            "revision > 0 AND char_length(title) <= 120 AND (deleted = (title = ''))",
            name="metadata",
        ),
        UniqueConstraint("account_ref", "client_ref"),
        UniqueConstraint("account_ref", "chat_ref", name="uq_chat_owner_origin"),
        Index("ix_chat_library", "account_ref", "archived", "pinned", "updated_at"),
    )

    chat_ref: Mapped[UUID] = mapped_column(primary_key=True)
    account_ref: Mapped[UUID] = mapped_column(ForeignKey("dante.account.account_ref"))
    client_ref: Mapped[UUID]
    title: Mapped[str] = mapped_column(Text)
    pinned: Mapped[bool]
    archived: Mapped[bool]
    isolated: Mapped[bool | None] = mapped_column(deferred=True, server_default=FetchedValue())
    deleted: Mapped[bool]
    revision: Mapped[int]
    head_ref: Mapped[UUID | None]
    read_ref: Mapped[UUID | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ChatTurnRow(Base):
    __tablename__ = "chat_turn"
    # No INSERT RETURNING of the optional presentation column on pre-221 writers.
    __mapper_args__ = {"eager_defaults": False}  # noqa: RUF012 - SQLAlchemy mapper configuration
    __table_args__ = (
        CheckConstraint(
            "(quota_revision IS NULL AND quota_at IS NULL AND quota_ceiling IS NULL AND quota_tokens IS NULL AND quota_tariff IS NULL) OR (quota_revision IS NOT NULL AND quota_at IS NOT NULL AND quota_ceiling IS NOT NULL AND quota_tokens IS NOT NULL AND quota_tariff IS NOT NULL AND length(quota_tariff) BETWEEN 1 AND 128 AND isfinite(quota_at) AND quota_ceiling >= 0 AND quota_tokens > 0)",
            name="quota",
        ),
        ForeignKeyConstraint(
            ["quota_revision"], ["dante.chat_quota_policy.revision"], name="fk_chat_turn_quota"
        ),
        Index(
            "ix_chat_turn_quota_history",
            "created_at",
            postgresql_where=text("quota_at IS NULL AND charge > 0"),
        ),
        Index("ix_chat_turn_quota", "quota_at", postgresql_where=text("quota_at IS NOT NULL")),
        Index("ix_chat_turn_charged", "turn_ref", postgresql_where=text("charge > 0")),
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
        Index(
            "ix_chat_dialogue_lexical",
            text("to_tsvector('simple'::regconfig, (question || ' '::text) || answer)"),
            postgresql_using="gin",
            postgresql_where=text(
                "status='completed' AND model <> 'boundary' AND read_zone IS NULL AND timeline_action IS NULL"
            ),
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
    presentation_state: Mapped[str | None] = mapped_column(
        Text, deferred=True, server_default=FetchedValue()
    )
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
    quota_revision: Mapped[int | None] = mapped_column(BigInteger)
    quota_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    quota_ceiling: Mapped[int | None] = mapped_column(BigInteger)
    quota_tokens: Mapped[int | None] = mapped_column(BigInteger)
    quota_tariff: Mapped[str | None] = mapped_column(Text)


class ChatAttemptRow(Base):
    __tablename__ = "chat_attempt"
    __table_args__ = (
        CheckConstraint(
            "(quota_revision IS NULL AND quota_at IS NULL AND quota_ceiling IS NULL AND quota_tokens IS NULL) OR (quota_revision IS NOT NULL AND quota_at IS NOT NULL AND quota_ceiling IS NOT NULL AND quota_tokens IS NOT NULL AND isfinite(quota_at) AND quota_ceiling >= 0 AND quota_tokens > 0)",
            name="quota",
        ),
        ForeignKeyConstraint(
            ["quota_revision"], ["dante.chat_quota_policy.revision"], name="fk_chat_attempt_quota"
        ),
        Index(
            "ix_chat_attempt_quota_history", "created_at", postgresql_where=text("quota_at IS NULL")
        ),
        Index("ix_chat_attempt_quota", "quota_at", postgresql_where=text("quota_at IS NOT NULL")),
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
            "outcome IN ('dispatching','unknown','rejected','not_sent','completed','incomplete','invalid','settled','refused','conflict') AND ((outcome = 'dispatching') = (finished_at IS NULL)) AND (outcome NOT IN ('dispatching','unknown','conflict') OR charge >= reserved) AND (outcome <> 'rejected' OR charge = 0) AND (outcome <> 'not_sent' OR (charge = 0 AND quota_revision IS NOT NULL AND input_tokens IS NULL AND output_tokens IS NULL AND cached_tokens IS NULL AND write_tokens IS NULL AND reasoning_tokens IS NULL))",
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
    quota_revision: Mapped[int | None] = mapped_column(BigInteger)
    quota_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    quota_ceiling: Mapped[int | None] = mapped_column(BigInteger)
    quota_tokens: Mapped[int | None] = mapped_column(BigInteger)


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
            ["target_ref", "self_person_ref"],
            ["dante.activity_intention.activity_ref", "dante.activity_intention.self_person_ref"],
            name="fk_preference_activity",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["routine_ref", "self_person_ref"],
            ["dante.routine_intention.routine_ref", "dante.routine_intention.self_person_ref"],
            name="fk_preference_routine",
            ondelete="CASCADE",
        ),
        Index(
            "uq_preference_routine_generation",
            "account_ref",
            "self_person_ref",
            "routine_ref",
            "weekly",
            "dimension",
            "generation",
            unique=True,
            postgresql_where=text("routine_ref IS NOT NULL"),
        ),
        ForeignKeyConstraint(
            ["event_ref", "self_person_ref"],
            ["dante.event_expectation.event_ref", "dante.event_expectation.self_person_ref"],
            name="fk_preference_event",
            ondelete="CASCADE",
        ),
        Index(
            "uq_preference_event_generation",
            "account_ref",
            "self_person_ref",
            "event_ref",
            "weekly",
            "dimension",
            "generation",
            unique=True,
            postgresql_where=text("event_ref IS NOT NULL"),
        ),
        CheckConstraint(
            "num_nonnulls(target_ref, routine_ref, event_ref) = 1 AND (target_ref IS NOT NULL OR disposition <> 'EXCLUDE')",
            name="subject",
        ),
        CheckConstraint(
            "(disposition='SET' AND ( (dimension='minutes' AND minutes IS NOT NULL AND minutes BETWEEN 1 AND 1440 AND period IS NULL) OR (dimension='period' AND minutes IS NULL AND period IS NOT NULL AND period IN ('morning','afternoon','evening')))) OR (disposition='MASK' AND weekly AND minutes IS NULL AND period IS NULL AND dimension IN ('minutes','period')) OR (disposition='EXCLUDE' AND NOT weekly AND minutes IS NULL AND period IS NOT NULL AND period IN ('morning','afternoon','evening','night') AND dimension='exclude_' || period AND origin='CHAT')",
            name="value",
        ),
        CheckConstraint(
            "(weekly = (ends_at IS NOT NULL)) AND (ends_at IS NULL OR ends_at > since_at) AND char_length(zone_id) BETWEEN 1 AND 255",
            name="window",
        ),
        CheckConstraint(
            "uuid_extract_version(field_ref) IS NOT DISTINCT FROM 7 AND generation>0 AND origin IN ('LEGACY','CHAT','SETTINGS')",
            name="lineage",
        ),
        Index(
            "uq_preference_generation",
            *["account_ref", "self_person_ref", "target_ref", "weekly", "dimension", "generation"],
            unique=True,
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    target_ref: Mapped[UUID | None]
    routine_ref: Mapped[UUID | None]
    event_ref: Mapped[UUID | None]
    weekly: Mapped[bool]
    minutes: Mapped[int | None]
    period: Mapped[str | None] = mapped_column(Text)
    zone_id: Mapped[str] = mapped_column(Text)
    since_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revision: Mapped[UUID]
    field_ref: Mapped[UUID] = mapped_column(primary_key=True)
    dimension: Mapped[str] = mapped_column(Text)
    disposition: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(BigInteger)
    origin: Mapped[str] = mapped_column(Text)


class MemoryCopyRow(Base):
    """Opaque, revocable locator. No content, request body or transport address."""

    __tablename__ = "memory_copy"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_memory_copy_owner",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "generation>0 AND surface IN ('PREPARATION','EXPORT','EXTERNAL') AND isfinite(expires_at) AND (surface!='EXPORT' OR recipient_ref=self_person_ref)",
            name="scope",
        ),
        Index("ix_memory_copy_expiry", "surface", "expires_at", "copy_ref"),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    copy_ref: Mapped[UUID] = mapped_column(primary_key=True)
    recipient_ref: Mapped[UUID]
    policy_ref: Mapped[UUID]
    surface: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class MemoryReceiptRow(Base):
    __tablename__ = "memory_receipt"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_memory_receipt_owner",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "generation>1 AND length(intent)=64 AND action IN ('EDIT','PAUSE','RESUME','FORGET','FORGET_ALL','WITHDRAW','SUMMARIES_ON','SUMMARIES_OFF','DECLARATION','SOURCE')",
            name="command",
        ),
        CheckConstraint(
            "chat_result IS NULL OR (action = 'EDIT' AND chat_result IN ('adopted','corrected')) "
            "OR (action = 'FORGET' AND chat_result = 'withdrawn') "
            "OR (action = 'PAUSE' AND chat_result = 'suspended') "
            "OR (action = 'RESUME' AND chat_result = 'resumed')",
            name="chat_result",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "generation"], name="uq_memory_receipt_generation"
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    request_ref: Mapped[UUID] = mapped_column(primary_key=True)
    intent: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(BigInteger)
    revision: Mapped[UUID]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    chat_result: Mapped[str | None] = mapped_column(Text, deferred=True)


class MemorySupportRow(Base):
    __tablename__ = "memory_support"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "field_ref"],
            [
                "dante.activity_preference.account_ref",
                "dante.activity_preference.self_person_ref",
                "dante.activity_preference.field_ref",
            ],
            name="fk_memory_support_field",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["turn_ref"],
            ["dante.chat_turn.turn_ref"],
            name="fk_memory_support_turn",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["root_ref"],
            ["dante.chat_turn.turn_ref"],
            name="fk_memory_support_root",
            ondelete="CASCADE",
        ),
        CheckConstraint("purpose='EXPLAIN_ADOPTION' AND generation>0", name="use"),
        Index(
            "ix_memory_support_root", *["account_ref", "self_person_ref", "root_ref"], unique=False
        ),
        Index(
            "ix_memory_support_turn", *["account_ref", "self_person_ref", "turn_ref"], unique=False
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    field_ref: Mapped[UUID] = mapped_column(primary_key=True)
    turn_ref: Mapped[UUID] = mapped_column(primary_key=True)
    root_ref: Mapped[UUID]
    purpose: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(BigInteger)


class MemoryHabitRow(Base):
    """One current personal value per civil habit and situation."""

    __tablename__ = "memory_habit"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_memory_habit_owner",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "account_ref", "self_person_ref", "habit", "condition", name="uq_memory_habit_scope"
        ),
        UniqueConstraint(
            "account_ref",
            "self_person_ref",
            "entry_ref",
            "revision",
            name="uq_memory_habit_version",
        ),
        CheckConstraint(
            "habit IN ('wake','rise','breakfast','lunch','dinner','bedtime') AND condition IN ('usual','office','home','monday','tuesday','wednesday','thursday','friday','saturday','sunday') AND minute BETWEEN 0 AND 1439 AND generation > 0 AND semantic_version = 1 AND isfinite(saved_at) AND uuid_extract_version(entry_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(revision) IS NOT DISTINCT FROM 7",
            name="value",
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    entry_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[UUID]
    habit: Mapped[str] = mapped_column(Text)
    condition: Mapped[str] = mapped_column(Text)
    minute: Mapped[int]
    generation: Mapped[int] = mapped_column(BigInteger)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    corrected: Mapped[bool]
    semantic_version: Mapped[int]


class MemoryHabitOriginRow(Base):
    """Optional explanation of one exact revision. Never owns the value."""

    __tablename__ = "memory_habit_origin"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "entry_ref", "revision"],
            [
                "dante.memory_habit.account_ref",
                "dante.memory_habit.self_person_ref",
                "dante.memory_habit.entry_ref",
                "dante.memory_habit.revision",
            ],
            name="fk_habit_source_value",
            onupdate="CASCADE",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["account_ref", "chat_ref"],
            ["dante.chat_conversation.account_ref", "dante.chat_conversation.chat_ref"],
            name="fk_habit_source_chat",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["chat_ref", "turn_ref"],
            ["dante.chat_turn.chat_ref", "dante.chat_turn.turn_ref"],
            name="fk_habit_source_turn",
            ondelete="CASCADE",
        ),
        Index("ix_memory_habit_source", "account_ref", "chat_ref", "turn_ref"),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    entry_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[UUID]
    chat_ref: Mapped[UUID]
    turn_ref: Mapped[UUID]


class MemoryHealthPermissionRow(Base):
    """Only the current self permission for the versioned health proposal purpose."""

    __tablename__ = "memory_health_permission"
    __table_args__ = (
        CheckConstraint(
            "store_head IS NULL OR (decision <> 'revoke' AND uuid_extract_version(store_head) IS NOT DISTINCT FROM 7)",
            name="head",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_memory_health_permission_owner",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "(decision IN ('grant','resume') AND granted) OR (decision IN ('pause','revoke') AND NOT granted)",
            name="decision",
        ),
        CheckConstraint(
            "purpose = 'health_proposals' AND notice_version = 1 AND isfinite(changed_at) AND uuid_extract_version(revision) IS NOT DISTINCT FROM 7 AND (previous IS NULL OR (uuid_extract_version(previous) IS NOT DISTINCT FROM 7 AND previous <> revision)) AND (granted OR previous IS NOT NULL)",
            name="value",
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[UUID]
    request_ref: Mapped[UUID]
    previous: Mapped[UUID | None]
    purpose: Mapped[str] = mapped_column(Text)
    notice_version: Mapped[int]
    granted: Mapped[bool]
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decision: Mapped[str] = mapped_column(Text)
    store_head: Mapped[UUID | None]


class MemoryHealthReceiptRow(Base):
    __tablename__ = "memory_health_receipt"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.memory_health_permission.account_ref",
                "dante.memory_health_permission.self_person_ref",
            ],
            name="fk_memory_health_receipt_owner",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "uuid_extract_version(revision) IS NOT DISTINCT FROM 7 AND generation > 0 AND octet_length(intent) = 32 AND octet_length(state_tag) = 32",
            name="value",
        ),
        UniqueConstraint(
            "account_ref", "self_person_ref", "revision", name="uq_memory_health_receipt_revision"
        ),
        UniqueConstraint(
            "account_ref",
            "self_person_ref",
            "generation",
            name="uq_memory_health_receipt_generation",
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    request_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[UUID]
    generation: Mapped[int] = mapped_column(BigInteger)
    intent: Mapped[bytes] = mapped_column(LargeBinary)
    state_tag: Mapped[bytes] = mapped_column(LargeBinary)


class MemoryHealthStatementRow(Base):
    __tablename__ = "memory_health_statement"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "revision"],
            [
                "dante.memory_health_receipt.account_ref",
                "dante.memory_health_receipt.self_person_ref",
                "dante.memory_health_receipt.revision",
            ],
            name="fk_memory_health_statement_owner",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "uuid_extract_version(entry_ref) IS NOT DISTINCT FROM 7 AND octet_length(sealed) BETWEEN 29 AND 4096",
            name="value",
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    entry_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[UUID]
    sealed: Mapped[bytes] = mapped_column(LargeBinary)


class MemoryPeriodWorkRow(Base):
    """Leased work and disposable receipt, one per eligible selection."""

    __tablename__ = "memory_period_work"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_memory_period_work_owner",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["account_ref", "chat_ref"],
            ["dante.chat_conversation.account_ref", "dante.chat_conversation.chat_ref"],
            name="fk_memory_period_work_chat",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["chat_ref", "turn_ref"],
            ["dante.chat_turn.chat_ref", "dante.chat_turn.turn_ref"],
            name="fk_memory_period_work_turn",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            """generation>0 AND method=1 AND isfinite(created_at) AND isfinite(expires_at)
            AND expires_at=created_at+interval '2160 hours'
            AND due_at BETWEEN created_at AND expires_at AND attempts BETWEEN 0 AND 3
            AND ((attempts=0 AND lease_ref IS NULL AND due_at=created_at)
                 OR (attempts>0 AND lease_ref IS NOT NULL))
            AND (proof IS NULL OR (octet_length(proof)=32 AND attempts>0 AND due_at=expires_at))""",
            name="state",
        ),
        Index("ix_memory_period_work_due", "due_at", "created_at", "turn_ref"),
        Index("ix_memory_period_work_owner", "account_ref", "chat_ref"),
    )
    turn_ref: Mapped[UUID] = mapped_column(primary_key=True)
    chat_ref: Mapped[UUID]
    account_ref: Mapped[UUID]
    self_person_ref: Mapped[UUID]
    event_ref: Mapped[UUID]
    generation: Mapped[int] = mapped_column(BigInteger)
    method: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int]
    lease_ref: Mapped[UUID | None]
    proof: Mapped[bytes | None] = mapped_column(LargeBinary)
