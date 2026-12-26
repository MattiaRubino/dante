"""Witness explicit calendar skips without exposing reasons or inferring missing dates."""

from alembic import op

revision = "20261226_232"
down_revision = "20261225_231"
branch_labels = None
depends_on = None

_SIGNATURE = "dante.list_self_skipped_calendar_coordinates(uuid,uuid[],date,date)"


def upgrade() -> None:
    db = op.get_bind()
    db.exec_driver_sql("""
        CREATE FUNCTION dante.list_self_skipped_calendar_coordinates(
            requested_person uuid, requested_sources uuid[], requested_start date, requested_stop date
        ) RETURNS TABLE(
            source_native_ref uuid, governing_recurrence_state_ref uuid,
            generated_date date, generated_wall_time time without time zone,
            clock_basis_code text, zone_id text, resolved_at timestamp with time zone
        )
        LANGUAGE sql SECURITY DEFINER STABLE PARALLEL RESTRICTED
        SET search_path = pg_catalog, dante, pg_temp
        AS $function$
            SELECT g.source_native_ref, g.governing_recurrence_state_ref,
                   c.generated_date, c.generated_wall_time, c.clock_basis_code,
                   c.zone_id, c.resolved_at
              FROM dante.occurrence_generation AS g
              JOIN dante.occurrence_generation_calendar AS c USING (occurrence_ref)
              JOIN dante.occurrence_skip AS s USING (occurrence_ref)
             WHERE s.self_person_ref=requested_person
               AND cardinality(requested_sources) BETWEEN 1 AND 10000
               AND g.source_native_ref=ANY(requested_sources)
               AND g.origin_code='recurrence_generated'
               AND c.generated_date>=requested_start AND c.generated_date<requested_stop
               AND NOT EXISTS (
                   SELECT 1 FROM dante.recurring_occurrence_supersession AS x
                    WHERE x.occurrence_ref=g.occurrence_ref
               )
               AND (EXISTS (
                   SELECT 1 FROM dante.routine_intention AS r
                    WHERE r.routine_ref=g.source_native_ref AND r.self_person_ref=requested_person
                      AND r.lifecycle_state='active'
               ) OR EXISTS (
                   SELECT 1 FROM dante.event_expectation AS e
                    WHERE e.event_ref=g.source_native_ref AND e.self_person_ref=requested_person
               ))
             LIMIT 10001
        $function$
    """)
    db.exec_driver_sql(f"ALTER FUNCTION {_SIGNATURE} OWNER TO dante_owner")
    db.exec_driver_sql(
        f"REVOKE ALL ON FUNCTION {_SIGNATURE} FROM PUBLIC,dante_migrator,dante_runtime"
    )
    db.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {_SIGNATURE} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve verified calendar skip coverage")
