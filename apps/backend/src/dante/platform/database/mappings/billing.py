"""Verified amount movements, scoped by person and original attempt."""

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


class ChatChargeProofRow(Base):
    __tablename__ = "chat_charge_proof"
    __table_args__ = (
        UniqueConstraint(
            *["account_ref", "self_person_ref", "identity"], name="uq_chat_charge_proof_identity"
        ),
        UniqueConstraint(*["attempt_ref", "ordinal"], name="uq_chat_charge_proof_position"),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_chat_charge_proof_context",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "attempt_ref", "previous"],
            [
                "dante.chat_charge_proof.account_ref",
                "dante.chat_charge_proof.self_person_ref",
                "dante.chat_charge_proof.attempt_ref",
                "dante.chat_charge_proof.ordinal",
            ],
            name="fk_chat_charge_proof_previous",
        ),
        ForeignKeyConstraint(
            ["attempt_ref"], ["dante.chat_attempt.attempt_ref"], name="fk_chat_charge_proof_attempt"
        ),
        CheckConstraint(
            "ordinal > 0 AND ((ordinal = 1 AND previous IS NULL) OR (ordinal > 1 AND previous IS NOT NULL AND previous = ordinal - 1))",
            name="sequence",
        ),
        CheckConstraint(
            "kind IN ('partial','final','substitute','increment') AND (ordinal > 1 OR kind IN ('partial','final')) AND length(identity) = 64 AND translate(identity, '0123456789abcdef', '') = ''",
            name="proof",
        ),
        CheckConstraint(
            "amount >= 0 AND confirmed >= 0 AND held >= confirmed AND (kind = 'increment' OR amount = confirmed) AND (kind = 'partial' OR held = confirmed)",
            name="balance",
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    attempt_ref: Mapped[UUID] = mapped_column(primary_key=True)
    ordinal: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    previous: Mapped[int | None] = mapped_column(BigInteger)
    identity: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    amount: Mapped[int] = mapped_column(BigInteger)
    confirmed: Mapped[int] = mapped_column(BigInteger)
    held: Mapped[int] = mapped_column(BigInteger)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
