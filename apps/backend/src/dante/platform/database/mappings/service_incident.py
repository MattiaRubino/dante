"""Current operational incident state and pending delivery only."""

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
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class ServiceIncidentRow(Base):
    __tablename__ = "service_incident"
    __table_args__ = (
        CheckConstraint(
            "environment = 'prod' AND fault IN ('service','source','notification','access','duplicate','stale_worker') AND isfinite(observed_at) AND condition IN ('breach','clear','uncertain') AND severity >= 0 AND coalesce(array_ndims(impact),1) = 1 AND array_position(impact,NULL) IS NULL AND (stable_since IS NULL OR (isfinite(stable_since) AND stable_since <= observed_at AND condition = 'clear' AND reconciled AND announced_at IS NOT NULL)) AND ((announced_at IS NULL AND announced_severity IS NULL AND announced_impact IS NULL) OR (announced_at IS NOT NULL AND isfinite(announced_at) AND announced_at <= observed_at AND announced_severity IS NOT NULL AND announced_severity >= 0 AND announced_impact IS NOT NULL AND coalesce(array_ndims(announced_impact),1) = 1 AND array_position(announced_impact,NULL) IS NULL))",
            name="state",
        ),
    )

    environment: Mapped[str] = mapped_column(Text, primary_key=True)
    service_ref: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    owner_ref: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    fault: Mapped[str] = mapped_column(Text, primary_key=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    condition: Mapped[str] = mapped_column(Text)
    severity: Mapped[int] = mapped_column(BigInteger)
    impact: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    reconciled: Mapped[bool] = mapped_column(Boolean)
    inhibited: Mapped[bool] = mapped_column(Boolean)
    announced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    announced_severity: Mapped[int | None] = mapped_column(BigInteger)
    announced_impact: Mapped[list[UUID] | None] = mapped_column(ARRAY(Uuid))
    stable_since: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ServiceAlertRow(Base):
    __tablename__ = "service_alert"
    __table_args__ = (
        CheckConstraint(
            "uuid_extract_version(delivery_ref) IS NOT DISTINCT FROM 7 AND isfinite(observed_at) AND action IN ('open','update','resolved') AND severity >= 0 AND ((lease_ref IS NULL AND lease_until IS NULL) OR (lease_ref IS NOT NULL AND uuid_extract_version(lease_ref) IS NOT DISTINCT FROM 7 AND lease_until IS NOT NULL AND isfinite(lease_until) AND lease_until > observed_at))",
            name="state",
        ),
        ForeignKeyConstraint(
            ["environment", "service_ref", "owner_ref", "fault"],
            [
                "dante.service_incident.environment",
                "dante.service_incident.service_ref",
                "dante.service_incident.owner_ref",
                "dante.service_incident.fault",
            ],
            name="fk_service_alert_group",
        ),
        UniqueConstraint("delivery_ref", name="uq_service_alert_delivery"),
    )

    environment: Mapped[str] = mapped_column(Text, primary_key=True)
    service_ref: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    owner_ref: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    fault: Mapped[str] = mapped_column(Text, primary_key=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    delivery_ref: Mapped[UUID] = mapped_column(Uuid)
    action: Mapped[str] = mapped_column(Text)
    severity: Mapped[int] = mapped_column(BigInteger)
    lease_ref: Mapped[UUID | None] = mapped_column(Uuid)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
