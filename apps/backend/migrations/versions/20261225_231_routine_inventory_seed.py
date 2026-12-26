"""Find a current Routine occurrence without traversing unrelated Activities."""

from alembic import op

revision = "20261225_231"
down_revision = "20261225_230"
branch_labels = None
depends_on = None

_SIGNATURE = "dante.get_self_routine_inventory_seed(uuid,uuid)"


def upgrade() -> None:
    db = op.get_bind()
    db.exec_driver_sql("""
        CREATE FUNCTION dante.get_self_routine_inventory_seed(
            requested_person uuid, requested_routine uuid
        ) RETURNS uuid
        LANGUAGE sql SECURITY DEFINER STABLE PARALLEL RESTRICTED
        SET search_path = pg_catalog, dante, pg_temp
        AS $function$
            -- Any current member identifies the same inventory. Skips and
            -- placements do not remove membership. Never synthesize a date.
            SELECT g.occurrence_ref
              FROM dante.routine_intention AS r
              JOIN dante.occurrence_generation AS g ON g.source_native_ref=r.routine_ref
             WHERE r.routine_ref=requested_routine
               AND r.self_person_ref=requested_person
               AND r.lifecycle_state='active'
               AND NOT EXISTS (
                   SELECT 1 FROM dante.recurring_occurrence_supersession AS s
                    WHERE s.occurrence_ref=g.occurrence_ref
               )
             LIMIT 1
        $function$
    """)
    db.exec_driver_sql(f"ALTER FUNCTION {_SIGNATURE} OWNER TO dante_owner")
    db.exec_driver_sql(
        f"REVOKE ALL ON FUNCTION {_SIGNATURE} FROM PUBLIC,dante_migrator,dante_runtime"
    )
    db.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {_SIGNATURE} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve scoped routine inventory reads")
