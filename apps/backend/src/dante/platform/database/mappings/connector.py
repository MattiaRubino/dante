"""Durable scoped integration state and attempt evidence."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class ConnectorRecordRow(Base):
    __tablename__ = "connector_record"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_connector_record_context",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "version_ref"], name="uq_connector_record_revision"
        ),
        CheckConstraint(
            "(kind IN ('MIRROR','ACCESS') AND entry_ref = connection_ref) OR (kind = 'EFFECT' AND entry_ref <> connection_ref)",
            name="kind",
        ),
        CheckConstraint("changed_at >= recorded_at", name="time"),
        CheckConstraint(
            "jsonb_typeof(payload) = 'object' AND payload ? 'format' AND payload->>'format' IS NOT DISTINCT FROM '1' AND octet_length(payload::text) <= 1048576",
            name="body",
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(Text, primary_key=True)
    entry_ref: Mapped[UUID] = mapped_column(primary_key=True)
    connection_ref: Mapped[UUID]
    history_ref: Mapped[UUID]
    version_ref: Mapped[UUID]
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    payload: Mapped[dict[str, object]] = mapped_column(JSONB)
