"""Durable attention controls and receipts without source content."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class AttentionEntryRow(Base):
    __tablename__ = "attention_entry"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_attention_entry_context",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "version_ref"], name="uq_attention_entry_revision"
        ),
        CheckConstraint(
            "(kind = 'TOPIC' AND entry_ref = topic_ref AND state IN ('ON','OFF') AND use_before IS NULL) OR (kind = 'PANEL' AND state IN ('SHOWN','LATER','DISMISSED') AND use_before IS NOT NULL) OR (kind = 'SLOT' AND state IN ('RESERVED','UNKNOWN','ACCEPTED','RELEASED') AND use_before IS NOT NULL)",
            name="kind",
        ),
        CheckConstraint(
            "changed_at >= recorded_at AND (use_before IS NULL OR recorded_at < use_before)",
            name="time",
        ),
        CheckConstraint(
            "(state = 'LATER' AND resume_at IS NOT NULL AND resume_at > changed_at AND resume_at < use_before) OR (state <> 'LATER' AND resume_at IS NULL)",
            name="defer",
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(Text, primary_key=True)
    entry_ref: Mapped[UUID] = mapped_column(primary_key=True)
    topic_ref: Mapped[UUID]
    version_ref: Mapped[UUID]
    state: Mapped[str] = mapped_column(Text)
    basis_ref: Mapped[UUID]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    use_before: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resume_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AttentionProgressRow(Base):
    """Last contiguous, source-certified cut. No mandate or delivery information."""

    __tablename__ = "attention_progress"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_attention_progress_context",
        ),
        CheckConstraint("kind IN ('PERIOD', 'TRANSITION')", name="kind"),
        CheckConstraint("through_position > 0", name="position"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(Text, primary_key=True)
    stream_ref: Mapped[UUID] = mapped_column(primary_key=True)
    topic_ref: Mapped[UUID]
    history_ref: Mapped[UUID]
    through_position: Mapped[int] = mapped_column(BigInteger)
    boundary_ref: Mapped[UUID]
    batch_ref: Mapped[UUID]
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PlanWatchRow(Base):
    """Single-use receipt and current cursor. Only verified intervals can be displayed."""

    __tablename__ = "plan_watch"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "epoch"],
            [
                "dante.watch_epoch.account_ref",
                "dante.watch_epoch.self_person_ref",
                "dante.watch_epoch.epoch",
            ],
            name="fk_plan_watch_epoch",
        ),
        CheckConstraint("state IN ('ACTIVE','STOPPED','EXPIRED','PUBLISHED')", name="state"),
        CheckConstraint(
            "epoch > 0 AND generation > 0 AND cadence BETWEEN 1 AND 86400 AND position >= 0",
            name="limits",
        ),
        CheckConstraint(
            "admitted_at < deadline AND admitted_at <= changed_at AND (state NOT IN ('ACTIVE','PUBLISHED') OR changed_at < deadline)",
            name="time",
        ),
        CheckConstraint(
            "(state = 'PUBLISHED' AND position > 0 AND card_ref IS NOT NULL AND basis_ref IS NOT NULL AND slots IS NOT NULL AND starts IS NOT NULL AND ends IS NOT NULL) OR (state <> 'PUBLISHED' AND card_ref IS NULL AND basis_ref IS NULL AND slots IS NULL AND starts IS NULL AND ends IS NULL)",
            name="receipt",
        ),
        CheckConstraint(
            "slots IS NULL OR (cardinality(slots) BETWEEN 1 AND 100 AND cardinality(starts) = cardinality(slots) AND cardinality(ends) = cardinality(slots) AND array_ndims(slots) = 1 AND array_ndims(starts) = 1 AND array_ndims(ends) = 1 AND array_position(slots,NULL) IS NULL AND array_position(starts,NULL) IS NULL AND array_position(ends,NULL) IS NULL AND 0 <= ALL(slots) AND 100 > ALL(slots) AND deadline <= ALL(starts))",
            name="card",
        ),
    )
    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    watch_ref: Mapped[UUID] = mapped_column(primary_key=True)
    epoch: Mapped[int] = mapped_column(BigInteger)
    generation: Mapped[int] = mapped_column(BigInteger)
    history_ref: Mapped[UUID]
    terms_ref: Mapped[UUID]
    admitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cadence: Mapped[int] = mapped_column(BigInteger)
    state: Mapped[str] = mapped_column(Text)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    position: Mapped[int] = mapped_column(BigInteger)
    card_ref: Mapped[UUID | None]
    basis_ref: Mapped[UUID | None]
    slots: Mapped[list[int] | None] = mapped_column(ARRAY(Integer))
    starts: Mapped[list[datetime] | None] = mapped_column(ARRAY(DateTime(timezone=True)))
    ends: Mapped[list[datetime] | None] = mapped_column(ARRAY(DateTime(timezone=True)))
