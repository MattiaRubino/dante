"""Preserve a main Session until its recorded internal Sessions are removed.

Revision ID: 20261211_195
Revises: 20261210_194
"""

from alembic import op

revision: str = "20261211_195"
down_revision: str | None = "20261210_194"
branch_labels: tuple[str, ...] | None = None
depends_on: tuple[str, ...] | None = None

_GUARDED_DELETE = r"""
CREATE OR REPLACE FUNCTION dante.delete_self_activity_session_attempt(
    requested_actor uuid, requested_activity uuid, requested_session uuid,
    expected_fingerprint text
) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER VOLATILE PARALLEL UNSAFE
SET search_path=pg_catalog,dante,pg_temp
AS $lifecycle$
DECLARE current_fingerprint text;
BEGIN
    PERFORM 1 FROM dante.activity_intention AS activity
     WHERE activity.activity_ref=requested_activity
       AND activity.self_person_ref=requested_actor
       AND activity.retired_at IS NULL FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION USING ERRCODE='23503',
            CONSTRAINT='activity_lifecycle_unavailable',
            MESSAGE='Activity unavailable';
    END IF;
    PERFORM 1 FROM dante.native_address AS address
     WHERE address.native_ref=requested_activity FOR UPDATE;
    PERFORM 1 FROM dante.session AS real
      JOIN dante.session_execution_subject AS subject
        ON subject.session_ref=real.session_ref
     WHERE subject.subject_native_ref=requested_activity
       AND real.session_ref=requested_session
     FOR UPDATE OF real;
    IF NOT FOUND THEN
        RAISE EXCEPTION USING ERRCODE='23503',
            CONSTRAINT='activity_lifecycle_session_unavailable',
            MESSAGE='Session unavailable in this Activity';
    END IF;
    current_fingerprint := dante.get_self_activity_session_impact_hash(
        requested_actor,requested_activity
    );
    IF expected_fingerprint IS NULL OR
       current_fingerprint IS DISTINCT FROM expected_fingerprint THEN
        RAISE EXCEPTION USING ERRCODE='23505',
            CONSTRAINT='activity_lifecycle_stale',
            MESSAGE='Session attempts changed since confirmation';
    END IF;
    IF dante.get_self_session_planned_schedule(requested_actor,requested_session) IS NULL
       AND (
           EXISTS (
               SELECT 1 FROM dante.list_self_subject_sessions(requested_actor,requested_activity) AS child
                WHERE child.session_ref <> requested_session
                  AND dante.get_self_session_planned_schedule(requested_actor,child.session_ref) IS NOT NULL
           )
           OR EXISTS (
               SELECT 1 FROM dante.activity_session_not_performed AS child
                WHERE child.activity_ref=requested_activity
                  AND child.planned_schedule_ref IS NOT NULL
           )
       ) THEN
        RAISE EXCEPTION USING ERRCODE='23514',
            CONSTRAINT='activity_main_session_has_recorded_children',
            MESSAGE='Delete recorded internal Sessions before the main Session';
    END IF;
    RETURN dante.delete_self_activity_lifecycle_graph(
        requested_actor,requested_activity,'single',requested_session
    );
END;
$lifecycle$;
"""


def upgrade() -> None:
    db = op.get_bind()
    db.exec_driver_sql(_GUARDED_DELETE)
    signature = "dante.delete_self_activity_session_attempt(uuid,uuid,uuid,text)"
    db.exec_driver_sql(f"ALTER FUNCTION {signature} OWNER TO dante_owner")
    db.exec_driver_sql(
        f"REVOKE ALL ON FUNCTION {signature} FROM PUBLIC,dante_runtime,dante_migrator"
    )
    db.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {signature} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Session hierarchy deletion protection is forward-only")
