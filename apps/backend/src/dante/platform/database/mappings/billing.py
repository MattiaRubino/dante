"""Verified amount movements, scoped by person and original attempt."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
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


class ChatBudgetControlRow(Base):
    __tablename__ = "chat_budget_control"
    __table_args__ = (
        CheckConstraint(
            "scope = 'HOME' AND ((generation = 0 AND recovery_ref IS NULL AND NOT isolated AND verified IS NULL) OR (generation > 0 AND recovery_ref IS NOT NULL AND ((isolated AND verified IS NULL) OR (NOT isolated AND verified IS NOT NULL AND length(verified) = 64 AND translate(verified, '0123456789abcdef', '') = ''))))",
            name="state",
        ),
    )

    scope: Mapped[str] = mapped_column(Text, primary_key=True)
    generation: Mapped[int] = mapped_column(BigInteger)
    recovery_ref: Mapped[UUID | None]
    isolated: Mapped[bool] = mapped_column(Boolean)
    verified: Mapped[str | None] = mapped_column(Text)


class ChatQuotaPolicyRow(Base):
    __tablename__ = "chat_quota_policy"
    __table_args__ = (
        CheckConstraint(
            "revision > 0 AND project_nano >= 0 AND account_nano >= 0 AND project_calls >= 0 AND account_calls >= 0 AND project_tokens >= 0 AND account_tokens >= 0 AND ((window_seconds IS NULL AND project_calls IS NULL AND account_calls IS NULL AND project_tokens IS NULL AND account_tokens IS NULL) OR (window_seconds IS NOT NULL AND window_seconds BETWEEN 1 AND 2147483647 AND (project_calls IS NOT NULL OR account_calls IS NOT NULL OR project_tokens IS NOT NULL OR account_tokens IS NOT NULL)))",
            name="limits",
        ),
    )

    revision: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    project_nano: Mapped[int | None] = mapped_column(BigInteger)
    account_nano: Mapped[int | None] = mapped_column(BigInteger)
    window_seconds: Mapped[int | None] = mapped_column(BigInteger)
    project_calls: Mapped[int | None] = mapped_column(BigInteger)
    account_calls: Mapped[int | None] = mapped_column(BigInteger)
    project_tokens: Mapped[int | None] = mapped_column(BigInteger)
    account_tokens: Mapped[int | None] = mapped_column(BigInteger)
