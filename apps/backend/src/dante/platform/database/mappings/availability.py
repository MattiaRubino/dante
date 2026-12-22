"""Private, person-scoped revision. Never an occupancy or reservation."""

from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, ForeignKey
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
