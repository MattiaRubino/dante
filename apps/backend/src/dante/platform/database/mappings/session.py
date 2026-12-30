"""SQLAlchemy row mappings for the Session timing/history family."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from dante.platform.database.metadata import Base
from dante.platform.database.references import MaterialStateRef, NativeRef, ScopedRecordRef


class SessionTimingStateRow(Base):
    """Session timing MaterialState envelope."""

    __tablename__ = "session_timing_state"
    __table_args__ = (
        CheckConstraint(
            "timing_form_code IN ('absolute','elapsed_only')",
            name="timing_form",
        ),
        ForeignKeyConstraint(
            ["material_state_ref"],
            ["dante.material_state_address.material_state_ref"],
            name="fk_session_timing_state_state_address",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_timing_state_session_ref_session",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        Index("ix_session_timing_state_session_ref", "session_ref"),
    )

    material_state_ref: Mapped[MaterialStateRef] = mapped_column(primary_key=True)
    session_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    timing_form_code: Mapped[str] = mapped_column(Text, nullable=False)


class SessionTimingAbsoluteRow(Base):
    """Absolute Session timing payload."""

    __tablename__ = "session_timing_absolute"
    __table_args__ = (
        CheckConstraint(
            "start_precision_code IN ('exact','approximate','rounded') AND isfinite(started_at)",
            name="start_precision",
        ),
        CheckConstraint(
            "(ended_at IS NULL AND end_precision_code IS NULL) OR "
            "(ended_at IS NOT NULL AND end_precision_code IS NOT NULL "
            "AND isfinite(ended_at) "
            "AND end_precision_code IN ('exact','approximate','rounded'))",
            name="end_precision",
        ),
        CheckConstraint(
            "ended_at IS NULL OR ended_at > started_at",
            name="interval_order",
        ),
        ForeignKeyConstraint(
            ["material_state_ref"],
            ["dante.session_timing_state.material_state_ref"],
            name="fk_session_timing_absolute_timing_state",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
    )

    material_state_ref: Mapped[MaterialStateRef] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    start_precision_code: Mapped[str] = mapped_column(Text, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_precision_code: Mapped[str | None] = mapped_column(Text)


class SessionTimingElapsedRow(Base):
    """Elapsed-only Session timing payload."""

    __tablename__ = "session_timing_elapsed"
    __table_args__ = (
        CheckConstraint(
            "elapsed_seconds NOT IN "
            "('NaN'::numeric,'Infinity'::numeric,'-Infinity'::numeric) "
            "AND elapsed_seconds > 0",
            name="elapsed_positive",
        ),
        CheckConstraint(
            "elapsed_precision_code IN ('exact','approximate','rounded')",
            name="elapsed_precision",
        ),
        ForeignKeyConstraint(
            ["material_state_ref"],
            ["dante.session_timing_state.material_state_ref"],
            name="fk_session_timing_elapsed_timing_state",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
    )

    material_state_ref: Mapped[MaterialStateRef] = mapped_column(primary_key=True)
    elapsed_seconds: Mapped[Decimal] = mapped_column(Numeric, nullable=False)
    elapsed_precision_code: Mapped[str] = mapped_column(Text, nullable=False)


class SessionTimingPauseRow(Base):
    """Pause interval within an absolute Session timing state."""

    __tablename__ = "session_timing_pause"
    __table_args__ = (
        CheckConstraint(
            "pause_precision_code IN ('exact','approximate','rounded') AND isfinite(paused_at)",
            name="pause_precision",
        ),
        CheckConstraint(
            "resume_precision_code IS NULL OR "
            "resume_precision_code IN ('exact','approximate','rounded')",
            name="resume_precision",
        ),
        CheckConstraint(
            "(resumed_at IS NULL AND resume_precision_code IS NULL) OR "
            "(resumed_at IS NOT NULL AND isfinite(resumed_at) "
            "AND resume_precision_code IS NOT NULL AND resumed_at > paused_at)",
            name="resume_pair",
        ),
        ForeignKeyConstraint(
            ["material_state_ref"],
            ["dante.session_timing_absolute.material_state_ref"],
            name="fk_session_timing_pause_timing_absolute",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        Index(
            "ux_session_timing_pause_open",
            "material_state_ref",
            unique=True,
            postgresql_where=text("resumed_at IS NULL"),
        ),
    )

    material_state_ref: Mapped[MaterialStateRef] = mapped_column(primary_key=True)
    paused_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    pause_precision_code: Mapped[str] = mapped_column(Text, nullable=False)
    resumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resume_precision_code: Mapped[str | None] = mapped_column(Text)


class SessionTimingCurrentHistoryRow(Base):
    """Session timing currentness history."""

    __tablename__ = "session_timing_current_history"
    __table_args__ = (
        CheckConstraint(
            "isfinite(current_from_at) AND (current_until_at IS NULL OR "
            "(isfinite(current_until_at) AND current_until_at > current_from_at))",
            name="current_interval",
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_timing_current_history_session_ref_session",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["material_state_ref"],
            ["dante.session_timing_state.material_state_ref"],
            name="fk_session_timing_current_history_timing_state",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        Index(
            "ux_session_timing_current_history_open",
            "session_ref",
            unique=True,
            postgresql_where=text("current_until_at IS NULL"),
        ),
        Index(
            "ix_session_timing_current_history_material_state_ref",
            "material_state_ref",
        ),
    )

    session_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    material_state_ref: Mapped[MaterialStateRef] = mapped_column(nullable=False)
    current_from_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    current_until_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SessionExecutionSubjectRow(Base):
    """Typed Session subject. Activity or Occurrence only."""

    __tablename__ = "session_execution_subject"
    __table_args__ = (
        CheckConstraint(
            "uuid_extract_version(session_ref) IS NOT DISTINCT FROM 7",
            name="session_uuidv7",
        ),
        CheckConstraint(
            "uuid_extract_version(subject_native_ref) IS NOT DISTINCT FROM 7",
            name="subject_uuidv7",
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_execution_subject_session_ref_session",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["subject_native_ref"],
            ["dante.native_address.native_ref"],
            name="fk_session_execution_subject_subject_native_ref_native_address",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
    )

    session_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    subject_native_ref: Mapped[NativeRef] = mapped_column(nullable=False)


class SessionPlannedScheduleLinkRow(Base):
    """Optional immutable provenance from a real Session to one planned Schedule."""

    __tablename__ = "session_planned_schedule_link"
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session_execution_subject.session_ref"],
            name="fk_session_planned_schedule_link_session",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
        ),
        ForeignKeyConstraint(
            ["schedule_ref"],
            ["dante.activity_schedule_role.schedule_ref"],
            name="fk_session_planned_schedule_link_role",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
        ),
        Index("ix_session_planned_schedule_link_schedule_ref", "schedule_ref"),
    )

    session_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    schedule_ref: Mapped[ScopedRecordRef] = mapped_column(nullable=False)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SessionStartOperationRow(Base):
    """Immutable start receipt. The operation id is not the Session identity."""

    __tablename__ = "session_start_operation"
    __table_args__ = (
        UniqueConstraint("session_ref", name="uq_session_start_operation_session_ref"),
        CheckConstraint(
            "operation_id=btrim(operation_id) AND operation_id<>'' "
            "AND char_length(operation_id)<=200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_session_start_operation_self_person_ref_person",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_start_operation_session_ref_session",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
    )

    self_person_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    intent_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    session_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    subject_native_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SessionManualRecordOperationRow(Base):
    """Immutable receipt for one retrospective self-owned Activity Session."""

    __tablename__ = "session_manual_record_operation"
    __table_args__ = (
        UniqueConstraint("session_ref", name="uq_session_manual_record_operation_session_ref"),
        CheckConstraint(
            "operation_id=btrim(operation_id) AND operation_id<>'' "
            "AND char_length(operation_id)<=200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_session_manual_record_operation_person",
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_manual_record_operation_session",
        ),
    )

    self_person_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    intent_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    session_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    subject_native_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SessionEditorOperationRow(Base):
    """Idempotent receipt for recording or correcting an Activity Session."""

    __tablename__ = "session_editor_operation"
    __table_args__ = (
        Index(
            "ix_session_editor_operation_session_state",
            "session_ref",
            "resulting_material_state_ref",
        ),
        CheckConstraint(
            "operation_id=btrim(operation_id) AND operation_id<>'' "
            "AND char_length(operation_id)<=200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_session_editor_operation_person",
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_editor_operation_session",
        ),
        ForeignKeyConstraint(
            ["resulting_material_state_ref"],
            ["dante.session_timing_state.material_state_ref"],
            name="fk_session_editor_operation_state",
        ),
    )

    self_person_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    intent_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    session_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    resulting_material_state_ref: Mapped[MaterialStateRef] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SessionEndOperationRow(Base):
    """Immutable end receipt bound to expected and produced timing states."""

    __tablename__ = "session_end_operation"
    __table_args__ = (
        CheckConstraint(
            "operation_id=btrim(operation_id) AND operation_id<>'' "
            "AND char_length(operation_id)<=200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_session_end_operation_self_person_ref_person",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_end_operation_session_ref_session",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
        ForeignKeyConstraint(
            ["resulting_material_state_ref"],
            ["dante.material_state_address.material_state_ref"],
            name="fk_session_end_operation_resulting_state_address",
            match="SIMPLE",
            onupdate="NO ACTION",
            ondelete="NO ACTION",
            deferrable=False,
        ),
    )

    self_person_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    intent_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    session_ref: Mapped[NativeRef] = mapped_column(nullable=False, unique=True)
    expected_material_state_ref: Mapped[MaterialStateRef] = mapped_column(nullable=False)
    resulting_material_state_ref: Mapped[MaterialStateRef] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class _SessionTransitionOperationRow(Base):
    """Shared immutable receipt shape; concrete tables represent one transition."""

    __abstract__ = True
    self_person_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    intent_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    session_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    expected_material_state_ref: Mapped[MaterialStateRef] = mapped_column(nullable=False)
    resulting_material_state_ref: Mapped[MaterialStateRef] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SessionPauseOperationRow(_SessionTransitionOperationRow):
    __tablename__ = "session_pause_operation"
    __table_args__ = (
        CheckConstraint(
            "operation_id=btrim(operation_id) AND operation_id<>'' AND char_length(operation_id)<=200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_session_pause_operation_self_person_ref_person",
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_pause_operation_session_ref_session",
        ),
        ForeignKeyConstraint(
            ["resulting_material_state_ref"],
            ["dante.material_state_address.material_state_ref"],
            name="fk_session_pause_operation_resulting_state_address",
        ),
    )


class SessionResumeOperationRow(_SessionTransitionOperationRow):
    __tablename__ = "session_resume_operation"
    __table_args__ = (
        CheckConstraint(
            "operation_id=btrim(operation_id) AND operation_id<>'' AND char_length(operation_id)<=200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_session_resume_operation_self_person_ref_person",
        ),
        ForeignKeyConstraint(
            ["session_ref"],
            ["dante.session.session_ref"],
            name="fk_session_resume_operation_session_ref_session",
        ),
        ForeignKeyConstraint(
            ["resulting_material_state_ref"],
            ["dante.material_state_address.material_state_ref"],
            name="fk_session_resume_operation_resulting_state_address",
        ),
    )


class ActivitySessionNotPerformedRow(Base):
    """Explicit absence of execution, scoped to the Activity or its named part."""

    __tablename__ = "activity_session_not_performed"
    __table_args__ = (
        ForeignKeyConstraint(
            ["activity_ref"],
            ["dante.activity_intention.activity_ref"],
            ondelete="CASCADE",
            name="fk_activity_session_not_performed_activity",
        ),
        ForeignKeyConstraint(
            ["planned_schedule_ref"],
            ["dante.activity_schedule_role.schedule_ref"],
            ondelete="CASCADE",
            name="fk_activity_session_not_performed_planned",
        ),
        CheckConstraint("target_ref=coalesce(planned_schedule_ref,activity_ref)", name="target"),
    )
    activity_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    target_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    planned_schedule_ref: Mapped[ScopedRecordRef | None] = mapped_column(nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("clock_timestamp()")
    )


class ActivitySessionOutcomeOperationRow(Base):
    """Immutable receipt and before/after evidence for explicit outcome corrections."""

    __tablename__ = "activity_session_outcome_operation"
    __table_args__ = (
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_activity_session_outcome_operation_person",
        ),
        ForeignKeyConstraint(
            ["activity_ref"],
            ["dante.activity_intention.activity_ref"],
            ondelete="CASCADE",
            name="fk_activity_session_outcome_operation_activity",
        ),
        CheckConstraint(
            "operation_id=btrim(operation_id) AND char_length(operation_id) BETWEEN 1 AND 200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
    )
    self_person_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    activity_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    intent_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    before_outcomes: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    after_outcomes: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("clock_timestamp()")
    )


class ActivitySessionDeletionOperationRow(Base):
    """Accepted atomic Save receipt; finalized once inside the owning transaction."""

    __tablename__ = "activity_session_deletion_operation"
    __table_args__ = (
        ForeignKeyConstraint(
            ["self_person_ref"],
            ["dante.person.person_ref"],
            name="fk_activity_session_deletion_operation_person",
        ),
        ForeignKeyConstraint(
            ["activity_ref"],
            ["dante.activity_intention.activity_ref"],
            ondelete="CASCADE",
            name="fk_activity_session_deletion_operation_activity",
        ),
        CheckConstraint(
            "operation_id=btrim(operation_id) AND char_length(operation_id) BETWEEN 1 AND 200",
            name="operation_id",
        ),
        CheckConstraint("intent_fingerprint ~ '^[0-9a-f]{64}$'", name="fingerprint"),
    )
    self_person_ref: Mapped[NativeRef] = mapped_column(primary_key=True)
    operation_id: Mapped[str] = mapped_column(Text, primary_key=True)
    activity_ref: Mapped[NativeRef] = mapped_column(nullable=False)
    intent_fingerprint: Mapped[str] = mapped_column(Text, nullable=False)
    result: Mapped[dict[str, object] | list[dict[str, object]] | None] = mapped_column(
        JSONB, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("clock_timestamp()")
    )
