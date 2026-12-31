"""Operator limits and outstanding physical execution permits."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class ExecutionPoolRow(Base):
    __tablename__ = "execution_pool"
    __table_args__ = (
        CheckConstraint(
            "revision > 0 AND sequence >= 0 AND controls > 0 AND occupied_elsewhere >= 0 AND connections >= controls AND connections - controls >= occupied_elsewhere AND in_flight > 0 AND per_owner > 0 AND sequence_tokens > 0 AND total_tokens >= sequence_tokens AND memory >= 0",
            name="state",
        ),
    )

    scope: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[int] = mapped_column(BigInteger)
    sequence: Mapped[int] = mapped_column(BigInteger)
    connections: Mapped[int] = mapped_column(BigInteger)
    controls: Mapped[int] = mapped_column(BigInteger)
    occupied_elsewhere: Mapped[int] = mapped_column(BigInteger)
    in_flight: Mapped[int] = mapped_column(BigInteger)
    per_owner: Mapped[int] = mapped_column(BigInteger)
    sequence_tokens: Mapped[int] = mapped_column(BigInteger)
    total_tokens: Mapped[int] = mapped_column(BigInteger)
    memory: Mapped[int] = mapped_column(BigInteger)


class ExecutionSlotRow(Base):
    __tablename__ = "execution_slot"
    __table_args__ = (
        ForeignKeyConstraint(
            ["scope"], ["dante.execution_pool.scope"], name="fk_execution_slot_pool"
        ),
        CheckConstraint(
            "revision > 0 AND children >= 0 AND tokens >= 0 AND memory >= 0 AND (NOT control OR (children = 0 AND tokens = 0 AND memory = 0)) AND isfinite(started_at) AND isfinite(valid_until) AND started_at < valid_until",
            name="state",
        ),
        CheckConstraint(
            "watch_service_us IS NULL OR (watch_service_us >= 0 AND NOT control AND children = 0 AND tokens = 0 AND memory = 0)",
            name="watch_cost",
        ),
    )

    scope: Mapped[UUID] = mapped_column(primary_key=True)
    attempt: Mapped[UUID] = mapped_column(primary_key=True)
    permit: Mapped[UUID] = mapped_column()
    owner_ref: Mapped[UUID] = mapped_column()
    worker_ref: Mapped[UUID] = mapped_column()
    revision: Mapped[int] = mapped_column(BigInteger)
    control: Mapped[bool] = mapped_column(Boolean)
    children: Mapped[int] = mapped_column(BigInteger)
    tokens: Mapped[int] = mapped_column(BigInteger)
    memory: Mapped[int] = mapped_column(BigInteger)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    watch_service_us: Mapped[int | None] = mapped_column(BigInteger)


class WatchRotationRow(Base):
    __tablename__ = "watch_rotation"
    __table_args__ = (
        ForeignKeyConstraint(
            ["scope"], ["dante.execution_pool.scope"], name="fk_watch_rotation_pool"
        ),
        CheckConstraint(
            "revision > 0 AND ticket > 0 AND credit BETWEEN -1000000 AND 1000000 AND isfinite(expires_at) AND ((person_ref IS NULL AND watch_ref IS NULL AND attempt IS NULL) OR (person_ref IS NOT NULL AND watch_ref IS NOT NULL AND attempt IS NOT NULL))",
            name="state",
        ),
    )

    scope: Mapped[UUID] = mapped_column(primary_key=True)
    owner_ref: Mapped[UUID] = mapped_column(primary_key=True)
    revision: Mapped[int] = mapped_column(BigInteger)
    ticket: Mapped[int] = mapped_column(BigInteger)
    credit: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    person_ref: Mapped[UUID | None]
    watch_ref: Mapped[UUID | None]
    attempt: Mapped[UUID | None]
