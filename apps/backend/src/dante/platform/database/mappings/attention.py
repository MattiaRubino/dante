"""Durable attention controls and receipts without source content."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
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
