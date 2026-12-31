"""Bound direct occurrence placement lookup to a single personal calendar."""

from alembic import op

revision = "20270112_252"
down_revision = "20270111_251"
branch_labels = None
depends_on = None

_SIGNATURE = "dante.list_self_scheduled_occurrences(uuid)"


def upgrade() -> None:
    db = op.get_bind()
    # Do not constrain generated dates or current lifecycle here. A moved
    # exception or a past assignment can still occupy the requested interval.
    db.exec_driver_sql("""
        CREATE FUNCTION dante.list_self_scheduled_occurrences(requested_person uuid)
        RETURNS TABLE(occurrence_ref uuid)
        LANGUAGE sql SECURITY DEFINER STABLE PARALLEL RESTRICTED
        SET search_path = pg_catalog, dante, pg_temp
        AS $function$
            WITH sources AS MATERIALIZED (
                SELECT e.event_ref AS source_ref
                  FROM dante.event_expectation e
                 WHERE e.self_person_ref = requested_person
                UNION
                SELECT r.routine_ref
                  FROM dante.routine_intention r
                 WHERE r.self_person_ref = requested_person
            )
            SELECT g.occurrence_ref
              FROM sources x
              JOIN dante.occurrence_generation g ON g.source_native_ref = x.source_ref
             WHERE NOT EXISTS (
                 SELECT FROM dante.occurrence_skip sk WHERE sk.occurrence_ref=g.occurrence_ref
             ) AND NOT EXISTS (
                 SELECT FROM dante.recurring_occurrence_supersession retired
                  WHERE retired.occurrence_ref=g.occurrence_ref
                    AND retired.self_person_ref=requested_person
             ) AND EXISTS (
                 SELECT FROM dante.schedule s
                   JOIN dante.schedule_current_placement c ON c.scoped_owner_ref=s.schedule_ref
                  WHERE s.subject_native_ref=g.occurrence_ref
             )
             LIMIT 10001
        $function$
    """)
    db.exec_driver_sql(f"ALTER FUNCTION {_SIGNATURE} OWNER TO dante_owner")
    db.exec_driver_sql(
        f"REVOKE ALL ON FUNCTION {_SIGNATURE} FROM PUBLIC,dante_migrator,dante_runtime"
    )
    db.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {_SIGNATURE} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve owner-scoped availability reads")
