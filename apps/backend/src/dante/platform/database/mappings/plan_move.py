"""Native placement evidence and its separately consumable follow-up."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class PlanMoveReceiptRow(Base):
    __tablename__ = "plan_move_receipt"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_plan_move_receipt_context",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "proposal_ref"],
            name="uq_plan_move_receipt_proposal",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "native_operation"],
            name="uq_plan_move_receipt_native",
        ),
        UniqueConstraint(
            *["account_ref", "self_person_ref", "card_ref"], name="uq_plan_move_receipt_card"
        ),
        CheckConstraint(
            "length(operation_id) BETWEEN 1 AND 128 AND length(native_operation) BETWEEN 1 AND 160 AND intent_fingerprint ~ '^[0-9a-f]{64}$' AND prior_state <> result_state",
            name="identity",
        ),
        CheckConstraint(
            "(occurrence_ref IS NOT NULL AND operation_id !~ '^plan:') OR (occurrence_ref IS NULL AND operation_id = 'plan:' || proposal_ref::text AND native_operation ~ '^b12c-confirm:[0-9a-f-]{36}$' AND notice_state <> 'NONE')",
            name="origin",
        ),
        CheckConstraint(
            "committed_at < starts_at AND starts_at < ends_at AND length(zone_id) BETWEEN 1 AND 100",
            name="time",
        ),
        CheckConstraint(
            "(notice_state = 'NONE' AND due_before IS NULL) OR (notice_state IN ('PENDING','PUBLISHED','WITHDRAWN','EXPIRED') AND due_before IS NOT NULL AND committed_at < due_before AND due_before <= starts_at)",
            name="terms",
        ),
        CheckConstraint(
            "(notice_state = 'PUBLISHED' AND published_at IS NOT NULL AND card_ref IS NOT NULL AND uuid_extract_version(card_ref) IS NOT DISTINCT FROM 7 AND published_at >= committed_at AND published_at < due_before AND (opened_at IS NULL OR opened_at >= published_at)) OR (notice_state <> 'PUBLISHED' AND card_ref IS NULL AND published_at IS NULL AND opened_at IS NULL)",
            name="publication",
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    native_operation: Mapped[str] = mapped_column(Text)
    proposal_ref: Mapped[UUID]
    intent_fingerprint: Mapped[str] = mapped_column(Text)
    occurrence_ref: Mapped[UUID | None]
    schedule_ref: Mapped[UUID]
    prior_state: Mapped[UUID]
    result_state: Mapped[UUID]
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    zone_id: Mapped[str] = mapped_column(Text)
    committed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    notice_state: Mapped[str] = mapped_column(Text)
    due_before: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    card_ref: Mapped[UUID | None]
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
