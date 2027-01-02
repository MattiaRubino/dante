"""Private persistence rows for the personal world catalog."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base


class WorldRow(Base):
    """Personal world identity and display metadata with a required initial page."""

    __tablename__ = "world"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_world_context",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "world_ref", "initial_page_ref"],
            [
                "dante.world_page.account_ref",
                "dante.world_page.self_person_ref",
                "dante.world_page.world_ref",
                "dante.world_page.page_ref",
            ],
            name="fk_world_initial_page",
            use_alter=True,
            deferrable=True,
            initially="DEFERRED",
        ),
        CheckConstraint("uuid_extract_version(world_ref) IS NOT DISTINCT FROM 7", name="ref"),
        CheckConstraint(
            "char_length(name) BETWEEN 1 AND 60 AND name IS NFC NORMALIZED AND name !~ '[\\x01-\\x1f\\x7f-\\x9f\\u2028\\u2029]' AND name !~ '^[[:space:]\\u00a0\\u1680\\u2000-\\u200a\\u202f\\u205f\\u3000\\ufeff]|[[:space:]\\u00a0\\u1680\\u2000-\\u200a\\u202f\\u205f\\u3000\\ufeff]$'",
            name="name",
        ),
        CheckConstraint("search_key ~ '[^[:space:]]'", name="search_key"),
        CheckConstraint(
            "icon_key IN ('run', 'book-2', 'music', 'plane', 'plant-2', 'heart', 'camera', 'coin', 'bike', 'mountain', 'brush', 'language', 'dumbbell', 'code', 'school', 'paw', 'briefcase', 'world', 'compass', 'rocket', 'tools-kitchen-2', 'leaf', 'home', 'target')",
            name="icon",
        ),
        CheckConstraint(
            "color_key IN ('#57e0d2', '#ad99ff', '#ff8eb9', '#79baff', '#a3e381', '#ffd07c', '#ff9557', '#7ce0ff', '#ed93ff', '#f87e7c')",
            name="color",
        ),
        CheckConstraint("revision BETWEEN 1 AND 9007199254740991", name="revision"),
        CheckConstraint(
            "isfinite(created_at) AND isfinite(changed_at) AND created_at <= changed_at",
            name="time",
        ),
        Index("ix_world_created", "account_ref", "self_person_ref", "created_at", "world_ref"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    world_ref: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    search_key: Mapped[str] = mapped_column(Text)
    icon_key: Mapped[str] = mapped_column(Text)
    color_key: Mapped[str] = mapped_column(Text)
    revision: Mapped[int] = mapped_column(BigInteger)
    initial_page_ref: Mapped[UUID]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WorldPageRow(Base):
    """Ordered page identity inside one world, including the empty first page."""

    __tablename__ = "world_page"
    __table_args__ = (
        UniqueConstraint(
            "account_ref",
            "self_person_ref",
            "world_ref",
            "page_position",
            name="uq_world_page_position",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "world_ref"],
            ["dante.world.account_ref", "dante.world.self_person_ref", "dante.world.world_ref"],
            name="fk_world_page_world",
        ),
        CheckConstraint("uuid_extract_version(page_ref) IS NOT DISTINCT FROM 7", name="ref"),
        CheckConstraint("page_position >= 0", name="position"),
        CheckConstraint("format_version > 0", name="format"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    world_ref: Mapped[UUID] = mapped_column(primary_key=True)
    page_ref: Mapped[UUID] = mapped_column(primary_key=True)
    page_position: Mapped[int] = mapped_column(Integer)
    format_version: Mapped[int] = mapped_column(Integer)


class WorldPersonalStateRow(Base):
    """Independent favorite and recent opening state of a single personal world."""

    __tablename__ = "world_personal_state"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "world_ref"],
            ["dante.world.account_ref", "dante.world.self_person_ref", "dante.world.world_ref"],
            name="fk_world_personal_state_world",
        ),
        CheckConstraint("favorite_revision BETWEEN 1 AND 9007199254740991", name="revision"),
        CheckConstraint("last_opened_at IS NULL OR isfinite(last_opened_at)", name="opened"),
        Index(
            "ix_world_personal_state_opened",
            "account_ref",
            "self_person_ref",
            "last_opened_at",
            "world_ref",
        ),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    world_ref: Mapped[UUID] = mapped_column(primary_key=True)
    favorite: Mapped[bool]
    favorite_revision: Mapped[int] = mapped_column(BigInteger)
    last_opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WorldCatalogGenerationRow(Base):
    """Single cursor invalidation counter per personal catalog."""

    __tablename__ = "world_catalog_generation"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_world_catalog_generation_context",
        ),
        CheckConstraint("generation > 0", name="generation"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    generation: Mapped[int] = mapped_column(BigInteger)


class WorldOperationRow(Base):
    """Minimal successful command receipt independent of live world content."""

    __tablename__ = "world_operation"
    __table_args__ = (
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_world_operation_context",
        ),
        CheckConstraint(
            "uuid_extract_version(operation_id) IS NOT DISTINCT FROM 4 AND uuid_extract_version(world_ref) IS NOT DISTINCT FROM 7",
            name="ids",
        ),
        CheckConstraint("octet_length(fingerprint) = 32", name="digest"),
        CheckConstraint(
            "isfinite(created_at) AND isfinite(expires_at) AND expires_at > created_at AND created_at < replay_until AND replay_until <= expires_at",
            name="window",
        ),
        CheckConstraint(
            """
(result_revision IS NULL OR result_revision BETWEEN 1 AND 9007199254740991) AND
(first_page_ref IS NULL OR uuid_extract_version(first_page_ref) IS NOT DISTINCT FROM 7) AND
(opened_at IS NULL OR isfinite(opened_at)) AND
((command = 'W03' AND outcome = 'created' AND result_revision = 1 AND result_revision IS NOT NULL AND first_page_ref IS NOT NULL AND favorite IS NULL AND opened_at IS NULL)
OR (command = 'W04' AND outcome IN ('updated','unchanged') AND result_revision IS NOT NULL AND first_page_ref IS NULL AND favorite IS NULL AND opened_at IS NULL)
OR (command = 'W06' AND outcome = 'removed' AND result_revision IS NULL AND first_page_ref IS NULL AND favorite IS NULL AND opened_at IS NULL)
OR (command = 'W07' AND outcome IN ('updated','unchanged') AND result_revision IS NOT NULL AND first_page_ref IS NULL AND favorite IS NOT NULL AND opened_at IS NULL)
OR (command = 'W08' AND outcome = 'opened' AND result_revision IS NULL AND first_page_ref IS NULL AND favorite IS NULL AND opened_at IS NOT NULL))
""",
            name="result",
        ),
        Index("ix_world_operation_expiry", "expires_at"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    world_ref: Mapped[UUID]
    operation_id: Mapped[UUID] = mapped_column(primary_key=True)
    command: Mapped[str] = mapped_column(Text)
    fingerprint: Mapped[bytes] = mapped_column(LargeBinary)
    outcome: Mapped[str] = mapped_column(Text)
    result_revision: Mapped[int | None] = mapped_column(BigInteger)
    first_page_ref: Mapped[UUID | None]
    favorite: Mapped[bool | None]
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    replay_until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WorldRemovalPreviewRow(Base):
    """Expiring removal intention bound to a live target and an impact digest."""

    __tablename__ = "world_removal_preview"
    __table_args__ = (
        UniqueConstraint(
            "account_ref", "self_person_ref", "operation_id", name="uq_world_removal_preview_intent"
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "world_ref"],
            ["dante.world.account_ref", "dante.world.self_person_ref", "dante.world.world_ref"],
            name="fk_world_removal_preview_world",
        ),
        CheckConstraint(
            "uuid_extract_version(preview_ref) IS NOT DISTINCT FROM 4 AND uuid_extract_version(operation_id) IS NOT DISTINCT FROM 4 AND preview_ref <> operation_id",
            name="ids",
        ),
        CheckConstraint("expected_revision BETWEEN 1 AND 9007199254740991", name="revision"),
        CheckConstraint("octet_length(impact_fingerprint) = 32", name="digest"),
        CheckConstraint(
            "isfinite(created_at) AND isfinite(expires_at) AND expires_at > created_at",
            name="window",
        ),
        Index("ix_world_removal_preview_target", "account_ref", "self_person_ref", "world_ref"),
        Index("ix_world_removal_preview_expiry", "expires_at"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    world_ref: Mapped[UUID]
    preview_ref: Mapped[UUID] = mapped_column(primary_key=True)
    operation_id: Mapped[UUID]
    expected_revision: Mapped[int] = mapped_column(BigInteger)
    impact_fingerprint: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WorldTimelineLinkRow(Base):
    """Ordered availability of a temporal target in personal worlds."""

    __tablename__ = "world_timeline_link"
    __table_args__ = (
        UniqueConstraint(
            "account_ref",
            "self_person_ref",
            "kind",
            "target_ref",
            "world_ref",
            name="uq_world_timeline_link_selection",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref"],
            [
                "dante.account_application_context.account_ref",
                "dante.account_application_context.self_person_ref",
            ],
            name="fk_world_timeline_link_context",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["account_ref", "self_person_ref", "world_ref"],
            ["dante.world.account_ref", "dante.world.self_person_ref", "dante.world.world_ref"],
            name="fk_world_timeline_link_world",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["activity_ref"],
            ["dante.activity_intention.activity_ref"],
            name="fk_world_timeline_link_activity",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["event_ref"],
            ["dante.event_expectation.event_ref"],
            name="fk_world_timeline_link_event",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["occurrence_ref"],
            ["dante.occurrence.occurrence_ref"],
            name="fk_world_timeline_link_occurrence",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["routine_state_ref"],
            ["dante.routine_recurrence_state.material_state_ref"],
            name="fk_world_timeline_link_routine_state",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["event_state_ref"],
            ["dante.event_recurrence_state.material_state_ref"],
            name="fk_world_timeline_link_event_state",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "num_nonnulls(activity_ref, event_ref, occurrence_ref, routine_state_ref, event_state_ref) = 1 AND CASE kind WHEN 'activity' THEN activity_ref WHEN 'event' THEN event_ref WHEN 'occurrence' THEN occurrence_ref WHEN 'routine_state' THEN routine_state_ref WHEN 'event_state' THEN event_state_ref END IS NOT DISTINCT FROM target_ref",
            name="target",
        ),
        CheckConstraint(
            "(slot BETWEEN 1 AND 99 AND world_ref IS NOT NULL) OR (slot = 0 AND kind = 'occurrence' AND world_ref IS NULL)",
            name="slot",
        ),
        Index("ix_world_timeline_link_world", "account_ref", "self_person_ref", "world_ref"),
    )

    account_ref: Mapped[UUID] = mapped_column(primary_key=True)
    self_person_ref: Mapped[UUID] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(Text, primary_key=True)
    target_ref: Mapped[UUID] = mapped_column(primary_key=True)
    slot: Mapped[int] = mapped_column(Integer, primary_key=True)
    world_ref: Mapped[UUID | None]
    activity_ref: Mapped[UUID | None]
    event_ref: Mapped[UUID | None]
    occurrence_ref: Mapped[UUID | None]
    routine_state_ref: Mapped[UUID | None]
    event_state_ref: Mapped[UUID | None]
