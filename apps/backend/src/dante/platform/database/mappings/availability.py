"""Private, person-scoped revision. Never an occupancy or reservation."""

from datetime import date
from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class AvailabilityGuardRow(Base):
    __tablename__ = "availability_guard"
    __table_args__ = (
        CheckConstraint(
            "membership_rev > 0 AND basis_rev > 0 AND epoch > 0 AND basis_xid >= 0 "
            "AND membership_xid >= 0 AND guard = 1",
            name="bounds",
        ),
    )
    self_person_ref: Mapped[UUID] = mapped_column(
        ForeignKey(
            "dante.person.person_ref", name="fk_availability_guard_person", ondelete="CASCADE"
        ),
        primary_key=True,
    )
    membership_rev: Mapped[int] = mapped_column(BigInteger)
    basis_rev: Mapped[int] = mapped_column(BigInteger)
    epoch: Mapped[int] = mapped_column(BigInteger)
    basis_xid: Mapped[int] = mapped_column(BigInteger)
    membership_xid: Mapped[int] = mapped_column(BigInteger)
    guard: Mapped[int] = mapped_column(BigInteger)


class AvailabilityCycleRow(Base):
    __tablename__ = "availability_cycle"
    __table_args__ = (
        CheckConstraint(
            "generation > 0 AND epoch > 0 AND membership_rev > 0 AND ends > starts AND "
            "((phase = 'pending' AND last_step = 1) OR (phase = 'closed' AND last_step = 2))",
            name="bounds",
        ),
        Index(
            "ix_availability_cycle_pending",
            "self_person_ref",
            "source_ref",
            unique=True,
            postgresql_where=text("phase = 'pending'"),
        ),
    )
    self_person_ref: Mapped[UUID] = mapped_column(
        ForeignKey("dante.availability_guard.self_person_ref", name="fk_availability_cycle_guard"),
        primary_key=True,
    )
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    source_ref: Mapped[UUID]
    starts: Mapped[date]
    ends: Mapped[date]
    zone: Mapped[str] = mapped_column(Text)
    generation: Mapped[int] = mapped_column(BigInteger)
    epoch: Mapped[int] = mapped_column(BigInteger)
    membership_rev: Mapped[int] = mapped_column(BigInteger)
    phase: Mapped[str] = mapped_column(Text)
    last_step: Mapped[int] = mapped_column(BigInteger)
