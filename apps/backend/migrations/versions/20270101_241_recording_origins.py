"""Expose bounded recording provenance to private estimates."""

from alembic import op

revision = "20270101_241"
down_revision = "20261231_240"
branch_labels = None
depends_on = None

_SIGNATURE = "dante.list_self_activity_estimate_attempts(uuid,uuid)"


def upgrade() -> None:
    op.create_index(
        "ix_session_editor_operation_session_state",
        "session_editor_operation",
        ["session_ref", "resulting_material_state_ref"],
        schema="dante",
    )
    bind = op.get_bind()
    bind.exec_driver_sql("""
        CREATE FUNCTION dante.list_self_activity_estimate_attempts(
            requested_actor uuid, requested_activity uuid
        ) RETURNS TABLE(
            session_ref uuid, planned_schedule_ref uuid, timing_material_state_ref uuid,
            started_at timestamptz, ended_at timestamptz, pause_ranges jsonb,
            capture_origin text, corrected boolean
        )
        LANGUAGE sql SECURITY DEFINER STABLE PARALLEL RESTRICTED
        SET search_path=pg_catalog,dante,pg_temp AS $function$
        SELECT a.*,
            CASE WHEN num_nonnulls(timer.session_ref, manual.session_ref,
                                   original.editor_state) <> 1 THEN 'unknown'
                 WHEN timer.session_ref IS NOT NULL THEN 'timer'
                 ELSE 'manual' END,
            first_state.material_state_ref IS DISTINCT FROM a.timing_material_state_ref
            AND EXISTS (
                SELECT FROM dante.session_editor_operation edit
                WHERE edit.session_ref=a.session_ref
                  AND edit.resulting_material_state_ref=a.timing_material_state_ref
                  AND edit.self_person_ref=requested_actor
            )
        FROM dante.list_self_activity_session_editor_attempts(requested_actor,requested_activity) a
        LEFT JOIN dante.session_start_operation timer
          ON timer.session_ref=a.session_ref AND timer.self_person_ref=requested_actor
         AND timer.subject_native_ref=requested_activity
        LEFT JOIN dante.session_manual_record_operation manual
          ON manual.session_ref=a.session_ref AND manual.self_person_ref=requested_actor
         AND manual.subject_native_ref=requested_activity
        LEFT JOIN LATERAL (
            SELECT h.material_state_ref FROM dante.session_timing_current_history h
            WHERE h.session_ref=a.session_ref ORDER BY h.current_from_at LIMIT 1
        ) first_state ON true
        LEFT JOIN LATERAL (
            SELECT e.resulting_material_state_ref AS editor_state
            FROM dante.session_editor_operation e
            WHERE e.session_ref=a.session_ref AND e.self_person_ref=requested_actor
              AND e.resulting_material_state_ref=first_state.material_state_ref LIMIT 1
        ) original ON true
        $function$
    """)
    bind.exec_driver_sql(f"ALTER FUNCTION {_SIGNATURE} OWNER TO dante_owner")
    bind.exec_driver_sql(
        f"REVOKE ALL ON FUNCTION {_SIGNATURE} FROM PUBLIC,dante_runtime,dante_migrator"
    )
    bind.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {_SIGNATURE} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve recording origin checks through forward revisions")
