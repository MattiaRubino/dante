"""SQLAlchemy mapping for the authenticated DANTE application context."""

from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKeyConstraint,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base
from dante.platform.database.references import NativeRef


class AccountApplicationContextRow(Base):
    """Current application context for one Account; Account and Person remain distinct."""

    __tablename__ = "account_application_context"
    __table_args__ = (
        CheckConstraint("memory_generation > 0", name="memory_generation"),
        UniqueConstraint("account_ref", "self_person_ref", name="uq_context_owner_person"),
        CheckConstraint(
            "timezone_mode IN ('follow_device','fixed')",
            name="timezone_mode",
        ),
        CheckConstraint(
            "(timezone_mode='follow_device' AND fixed_zone_id IS NULL) OR "
            "(timezone_mode='fixed' AND fixed_zone_id IS NOT NULL "
            "AND fixed_zone_id=btrim(fixed_zone_id) AND fixed_zone_id<>'' "
            "AND char_length(fixed_zone_id)<=255 "
            "AND fixed_zone_id !~ '^[+-]([0-9]{2}|[0-9]{4}|[0-9]{2}:[0-9]{2})$')",
            name="timezone_policy",
        ),
        CheckConstraint(
            "(ui_locale IS NULL OR ui_locale IN ('it','en')) AND (date_style IS NULL OR date_style IN ('long','dmy','mdy','iso')) AND (hour_cycle IS NULL OR hour_cycle IN ('h12','h23')) AND (preferences_revision IS NULL OR preferences_revision>0)",
            name="preferences",
        ),
        ForeignKeyConstraint(
            ["account_ref"],
            ["dante.account.account_ref"],
            name="fk_account_application_context_account_ref_account",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        CheckConstraint(
            "(ui_locale IS NULL OR ui_locale IN ('it','en')) AND (date_style IS NULL OR date_style IN ('long','dmy','mdy','iso')) AND (hour_cycle IS NULL OR hour_cycle IN ('h12','h23')) AND (preferences_revision IS NULL OR preferences_revision>0)",
            name="preferences",
        ),
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_account_application_context_self_person_ref_person",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    timezone_mode: Mapped[str] = mapped_column(Text, nullable=False)
    fixed_zone_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    ui_locale: Mapped[str | None] = mapped_column(Text, nullable=True)
    date_style: Mapped[str | None] = mapped_column(Text, nullable=True)
    hour_cycle: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferences_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_paused: Mapped[bool | None]
    chat_summaries: Mapped[bool | None] = mapped_column(deferred=True)
    declaration_control: Mapped[str | None] = mapped_column(Text, deferred=True)
    memory_revision: Mapped[UUID | None]
    memory_generation: Mapped[int] = mapped_column(BigInteger, server_default=text("1"))
