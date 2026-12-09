"""Persist explicit non-performance without manufacturing a Session or timing."""

from collections.abc import Sequence

from alembic import op

revision: str = "20261209_193"
down_revision: str | None = "20261125_192"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SQL = r"""
CREATE TABLE dante.activity_session_not_performed (
    activity_ref uuid NOT NULL CONSTRAINT fk_activity_session_not_performed_activity REFERENCES dante.activity_intention(activity_ref) ON DELETE CASCADE,
    target_ref uuid NOT NULL,
    planned_schedule_ref uuid CONSTRAINT fk_activity_session_not_performed_planned REFERENCES dante.activity_schedule_role(schedule_ref) ON DELETE CASCADE,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT pk_activity_session_not_performed PRIMARY KEY (activity_ref,target_ref),
    CONSTRAINT ck_activity_session_not_performed_target CHECK (
        target_ref=coalesce(planned_schedule_ref,activity_ref))
);
ALTER TABLE dante.activity_session_not_performed OWNER TO dante_owner;
REVOKE ALL ON dante.activity_session_not_performed FROM PUBLIC,dante_runtime,dante_migrator;

CREATE FUNCTION dante.list_self_session_not_performed(actor uuid, activity uuid DEFAULT NULL)
RETURNS TABLE(activity_ref uuid, planned_schedule_ref uuid, recorded_at timestamptz)
LANGUAGE sql SECURITY DEFINER STABLE SET search_path=pg_catalog,dante,pg_temp AS $$
 SELECT mark.activity_ref,mark.planned_schedule_ref,mark.recorded_at
 FROM dante.activity_session_not_performed mark
 JOIN dante.activity_intention owner ON owner.activity_ref=mark.activity_ref
 WHERE owner.self_person_ref=actor AND owner.retired_at IS NULL
 AND (activity IS NULL OR mark.activity_ref=activity);
$$;

CREATE FUNCTION dante.write_self_session_not_performed(actor uuid, activity uuid, planned uuid)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,dante,pg_temp AS $$
BEGIN
 PERFORM 1 FROM dante.activity_intention owner
 WHERE owner.activity_ref=activity AND owner.self_person_ref=actor AND owner.retired_at IS NULL FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Activity unavailable' USING ERRCODE='23503', CONSTRAINT='session_editor_activity_unavailable'; END IF;
 IF planned IS NOT NULL AND NOT EXISTS (
   SELECT 1 FROM dante.activity_schedule_role role
   WHERE role.activity_ref=activity AND role.schedule_ref=planned AND role.role_code='planned'
 ) THEN RAISE EXCEPTION 'Planned Session unavailable' USING ERRCODE='23503', CONSTRAINT='session_editor_planned_unavailable'; END IF;
 IF planned IS NULL AND NOT EXISTS (
   SELECT 1 FROM dante.activity_execution_policy_current_history current
   JOIN dante.activity_execution_policy_state state ON state.state_ref=current.state_ref
   WHERE current.activity_ref=activity AND current.current_until_at IS NULL
   AND state.mode_code IN ('live','record_and_live')
 ) THEN RAISE EXCEPTION 'Main Session disabled' USING ERRCODE='23514', CONSTRAINT='session_editor_capture_disabled'; END IF;
 -- A declaration cannot erase any real execution, including a running child.
 IF EXISTS (
   SELECT 1 FROM dante.session_execution_subject subject
   LEFT JOIN dante.session_planned_schedule_link link ON link.session_ref=subject.session_ref
   WHERE subject.subject_native_ref=activity
   AND (planned IS NULL OR link.schedule_ref=planned)
 ) THEN RAISE EXCEPTION 'A recorded Session cannot be declared not performed' USING ERRCODE='23514', CONSTRAINT='session_not_performed_recorded'; END IF;
 INSERT INTO dante.activity_session_not_performed(activity_ref,target_ref,planned_schedule_ref)
 VALUES(activity,coalesce(planned,activity),planned) ON CONFLICT DO NOTHING;
 IF planned IS NULL THEN
   INSERT INTO dante.activity_session_not_performed(activity_ref,target_ref,planned_schedule_ref)
   SELECT activity,role.schedule_ref,role.schedule_ref FROM dante.activity_schedule_role role
   WHERE role.activity_ref=activity AND role.role_code='planned' ON CONFLICT DO NOTHING;
 END IF;
END;
$$;

CREATE FUNCTION dante.guard_session_not_performed()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,dante,pg_temp AS $$
DECLARE owner_ref uuid; target uuid;
BEGIN
 IF TG_TABLE_NAME='session_execution_subject' THEN
   owner_ref:=NEW.subject_native_ref; target:=owner_ref;
 ELSE
   SELECT subject_native_ref INTO owner_ref FROM dante.session_execution_subject WHERE session_ref=NEW.session_ref;
   target:=NEW.schedule_ref;
 END IF;
 -- Share the writer's owner lock so live Play cannot race the declaration.
 PERFORM 1 FROM dante.activity_intention WHERE activity_ref=owner_ref FOR UPDATE;
 IF EXISTS (SELECT 1 FROM dante.activity_session_not_performed mark
 WHERE mark.activity_ref=owner_ref AND mark.target_ref=target) THEN
   RAISE EXCEPTION 'Session declared not performed' USING ERRCODE='23514', CONSTRAINT='session_not_performed_terminal';
 END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER tr_session_subject_not_performed BEFORE INSERT ON dante.session_execution_subject
FOR EACH ROW EXECUTE FUNCTION dante.guard_session_not_performed();
CREATE TRIGGER tr_session_planned_not_performed BEFORE INSERT ON dante.session_planned_schedule_link
FOR EACH ROW EXECUTE FUNCTION dante.guard_session_not_performed();
"""


def upgrade() -> None:
    bind = op.get_bind()
    bind.exec_driver_sql(_SQL)
    for signature in (
        "dante.list_self_session_not_performed(uuid,uuid)",
        "dante.write_self_session_not_performed(uuid,uuid,uuid)",
        "dante.guard_session_not_performed()",
    ):
        bind.exec_driver_sql(f"ALTER FUNCTION {signature} OWNER TO dante_owner")
        bind.exec_driver_sql(
            f"REVOKE ALL ON FUNCTION {signature} FROM PUBLIC,dante_runtime,dante_migrator"
        )
        if "guard_" not in signature:
            bind.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {signature} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Non-performance declarations require a reviewed forward migration")
