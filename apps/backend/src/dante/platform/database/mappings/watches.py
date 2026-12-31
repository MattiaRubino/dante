"""Scoped private watch state. No cascading relation to the chat payload."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class WatchEpochRow(Base):
    __tablename__ = "watch_epoch"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_watch_epoch_context",
        ),
        CheckConstraint("uuid_extract_version(history_ref) IS NOT DISTINCT FROM 7", name="uuidv7"),
        CheckConstraint(
            "epoch > 0 AND generation > 0 AND format_version > 0 AND ends_at > opens_at AND guard = 1",
            name="bounds",
        ),
        CheckConstraint("state IN ('OPEN','DRAINING','ISOLATED')", name="state"),
        Index(
            "ix_watch_epoch_issuer",
            *["account_ref", "self_person_ref"],
            unique=True,
            postgresql_where=text("state = 'OPEN'"),
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    epoch: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    history_ref: Mapped[UUID]
    generation: Mapped[int] = mapped_column(BigInteger)
    state: Mapped[str] = mapped_column(Text)
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    format_version: Mapped[int] = mapped_column(BigInteger)
    guard: Mapped[int] = mapped_column(BigInteger)


class WatchCommandRow(Base):
    __tablename__ = "watch_command"
    __table_args__ = (
        UniqueConstraint(
            *["account_ref", "self_person_ref", "kind", "request_ref", "clause_ref"],
            name="uq_watch_command_key",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "turn_ref", "kind", "clause_ref"],
            name="uq_watch_command_origin",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "epoch", "envelope_ref"],
            name="uq_watch_command_epoch",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "epoch"],
            [
                "dante.watch_epoch.account_ref",
                "dante.watch_epoch.self_person_ref",
                "dante.watch_epoch.epoch",
            ],
            name="fk_watch_command_epoch",
        ),
        ForeignKeyConstraint(
            ["turn_ref"], ["dante.chat_turn.turn_ref"], name="fk_watch_command_turn"
        ),
        CheckConstraint("uuid_extract_version(envelope_ref) IS NOT DISTINCT FROM 7", name="uuidv7"),
        CheckConstraint("kind IN ('CREATE','STOP','REVISE')", name="kind"),
        CheckConstraint(
            "length(intent) = 64 AND translate(intent, '0123456789abcdef', '') = '' AND expires_at > issued_at",
            name="intent",
        ),
        Index("ix_watch_command_turn", *["turn_ref", "account_ref"], unique=False),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    envelope_ref: Mapped[UUID] = mapped_column(primary_key=True)
    epoch: Mapped[int] = mapped_column(BigInteger)
    kind: Mapped[str] = mapped_column(Text)
    request_ref: Mapped[UUID]
    clause_ref: Mapped[UUID]
    turn_ref: Mapped[UUID]
    intent: Mapped[str] = mapped_column(Text)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PrivateWatchRow(Base):
    __tablename__ = "private_watch"
    __table_args__ = (
        UniqueConstraint(
            *["account_ref", "self_person_ref", "envelope_ref"], name="uq_private_watch_admission"
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "epoch", "envelope_ref"],
            [
                "dante.watch_command.account_ref",
                "dante.watch_command.self_person_ref",
                "dante.watch_command.epoch",
                "dante.watch_command.envelope_ref",
            ],
            name="fk_private_watch_command",
        ),
        CheckConstraint(
            "uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(envelope_ref) IS NOT DISTINCT FROM 7",
            name="uuidv7",
        ),
        CheckConstraint(
            "revision > 0 AND state IN ('ACTIVE','STOPPED','REVOKED','EXPIRED','FAILED','PUBLISHED')",
            name="state",
        ),
        CheckConstraint(
            "anchor_at < deadline AND deadline <= starts_at AND starts_at < ends_at AND duration_seconds > 0 AND duration_seconds <= extract(epoch from (ends_at - starts_at)) AND cadence_seconds > 0 AND char_length(zone) BETWEEN 1 AND 255",
            name="bounds",
        ),
        CheckConstraint(
            "nodes BETWEEN 0 AND node_limit AND units BETWEEN 0 AND unit_limit AND exams BETWEEN nodes AND exam_limit AND node_limit > 0 AND unit_limit > 0 AND exam_limit > 0",
            name="budget",
        ),
        ForeignKeyConstraint(
            ["execution_scope"], ["dante.execution_pool.scope"], name="fk_private_watch_pool"
        ),
        CheckConstraint(
            "(execution_scope IS NULL AND execution_revision IS NULL AND reserved_us IS NULL) OR (execution_scope IS NOT NULL AND execution_revision IS NOT NULL AND execution_revision > 0 AND reserved_us IS NOT NULL AND reserved_us > 0 AND reserved_us <= cadence_seconds::numeric * 1000000 AND isfinite(anchor_at) AND isfinite(deadline))",
            name="calendar",
        ),
        Index(
            "ix_private_watch_calendar",
            "execution_scope",
            "state",
            "deadline",
            postgresql_where=text("execution_scope IS NOT NULL"),
        ),
        Index(
            "ix_private_watch_inventory",
            *["account_ref", "self_person_ref", "state", "anchor_at", "watch_ref"],
            unique=False,
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    watch_ref: Mapped[UUID] = mapped_column(primary_key=True)
    epoch: Mapped[int] = mapped_column(BigInteger)
    envelope_ref: Mapped[UUID]
    revision: Mapped[int] = mapped_column(BigInteger)
    state: Mapped[str] = mapped_column(Text)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_seconds: Mapped[int] = mapped_column(BigInteger)
    zone: Mapped[str] = mapped_column(Text)
    anchor_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cadence_seconds: Mapped[int] = mapped_column(BigInteger)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    node_limit: Mapped[int] = mapped_column(BigInteger)
    unit_limit: Mapped[int] = mapped_column(BigInteger)
    exam_limit: Mapped[int] = mapped_column(BigInteger)
    nodes: Mapped[int] = mapped_column(BigInteger)
    units: Mapped[int] = mapped_column(BigInteger)
    exams: Mapped[int] = mapped_column(BigInteger)
    failure: Mapped[str | None] = mapped_column(Text)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    execution_scope: Mapped[UUID | None]
    execution_revision: Mapped[int | None] = mapped_column(BigInteger)
    reserved_us: Mapped[int | None] = mapped_column(BigInteger)


class WatchRevisionRow(Base):
    __tablename__ = "watch_revision"
    __table_args__ = (
        UniqueConstraint(
            *["account_ref", "self_person_ref", "envelope_ref"], name="uq_watch_revision_command"
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "watch_ref"],
            [
                "dante.private_watch.account_ref",
                "dante.private_watch.self_person_ref",
                "dante.private_watch.watch_ref",
            ],
            name="fk_watch_revision_watch",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "envelope_ref"],
            [
                "dante.watch_command.account_ref",
                "dante.watch_command.self_person_ref",
                "dante.watch_command.envelope_ref",
            ],
            name="fk_watch_revision_command",
        ),
        CheckConstraint(
            "uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(envelope_ref) IS NOT DISTINCT FROM 7",
            name="uuidv7",
        ),
        CheckConstraint(
            "(revision = 1 AND decision = 'ACCEPTED') OR (revision > 1 AND decision IN ('REVISED','STOPPED'))",
            name="decision",
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    watch_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    envelope_ref: Mapped[UUID]
    decision: Mapped[str] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WatchCheckRow(Base):
    __tablename__ = "watch_check"
    __table_args__ = (
        UniqueConstraint(
            *["account_ref", "self_person_ref", "watch_ref", "revision", "slot"],
            name="uq_watch_check_occasion",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "watch_ref", "revision"],
            [
                "dante.watch_revision.account_ref",
                "dante.watch_revision.self_person_ref",
                "dante.watch_revision.watch_ref",
                "dante.watch_revision.revision",
            ],
            name="fk_watch_check_revision",
        ),
        CheckConstraint(
            "uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(check_ref) IS NOT DISTINCT FROM 7",
            name="uuidv7",
        ),
        CheckConstraint(
            "slot > 0 AND units > 0 AND generation >= 0 AND revision > 0", name="bounds"
        ),
        CheckConstraint(
            "state IN ('DUE','HELD','CANCELLED','GAP','NO_WINDOW','UNKNOWN','WINDOW')", name="state"
        ),
        CheckConstraint(
            "(state = 'HELD') = (worker_ref IS NOT NULL) AND (worker_ref IS NULL) = (lease_until IS NULL) AND (lease_until IS NULL OR (generation > 0 AND lease_until > due_at))",
            name="lease",
        ),
        CheckConstraint(
            "(observed_at IS NOT NULL) = (state IN ('WINDOW','NO_WINDOW','UNKNOWN')) AND (observed_at IS NULL OR observed_at >= due_at) AND (state = 'GAP') = (missed_through IS NOT NULL) AND (missed_through IS NULL OR missed_through >= slot)",
            name="proof",
        ),
        Index(
            "ix_watch_check_due",
            *["due_at", "check_ref"],
            unique=False,
            postgresql_where=text("state = 'DUE'"),
        ),
        Index(
            "ix_watch_check_expiry",
            *["lease_until", "check_ref"],
            unique=False,
            postgresql_where=text("state = 'HELD'"),
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    watch_ref: Mapped[UUID] = mapped_column(primary_key=True)
    check_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[int] = mapped_column(BigInteger)
    slot: Mapped[int] = mapped_column(BigInteger)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    units: Mapped[int] = mapped_column(BigInteger)
    state: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(BigInteger)
    worker_ref: Mapped[UUID | None]
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    missed_through: Mapped[int | None] = mapped_column(BigInteger)


class WatchConsumptionRow(Base):
    __tablename__ = "watch_consumption"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "watch_ref", "revision"],
            [
                "dante.watch_revision.account_ref",
                "dante.watch_revision.self_person_ref",
                "dante.watch_revision.watch_ref",
                "dante.watch_revision.revision",
            ],
            name="fk_watch_consumption_revision",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "watch_ref", "check_ref"],
            [
                "dante.watch_check.account_ref",
                "dante.watch_check.self_person_ref",
                "dante.watch_check.watch_ref",
                "dante.watch_check.check_ref",
            ],
            name="fk_watch_consumption_check",
        ),
        CheckConstraint("uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7", name="uuidv7"),
        CheckConstraint(
            "slot > 0 AND units > 0 AND decision IN ('RESERVED','LINKED','LIMIT') AND (check_ref IS NULL) = (decision = 'LIMIT')",
            name="decision",
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    watch_ref: Mapped[UUID] = mapped_column(primary_key=True)
    cause_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[int] = mapped_column(BigInteger)
    slot: Mapped[int] = mapped_column(BigInteger)
    units: Mapped[int] = mapped_column(BigInteger)
    decision: Mapped[str] = mapped_column(Text)
    check_ref: Mapped[UUID | None]


class WatchPublicationRow(Base):
    __tablename__ = "watch_publication"
    __table_args__ = (
        UniqueConstraint(
            *["account_ref", "self_person_ref", "card_ref"], name="uq_watch_publication_card"
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "watch_ref", "check_ref"],
            [
                "dante.watch_check.account_ref",
                "dante.watch_check.self_person_ref",
                "dante.watch_check.watch_ref",
                "dante.watch_check.check_ref",
            ],
            name="fk_watch_publication_check",
        ),
        CheckConstraint(
            "uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(check_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(card_ref) IS NOT DISTINCT FROM 7",
            name="uuidv7",
        ),
        CheckConstraint("window_start < window_end AND decided_at < window_start", name="bounds"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    watch_ref: Mapped[UUID] = mapped_column(primary_key=True)
    check_ref: Mapped[UUID]
    card_ref: Mapped[UUID]
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    window_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
