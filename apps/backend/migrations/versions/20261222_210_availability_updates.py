"""Resolve context-specific record fields only inside the membership branch."""

from alembic import op

revision = "20261222_210"
down_revision = "20261222_209"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PL/pgSQL resolves record fields before evaluating an AND expression.
    # Preserve the trigger OID, ACL and transaction identity across the fix.
    op.execute("""
CREATE OR REPLACE FUNCTION dante.invalidate_availability() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, dante, pg_temp AS $$
DECLARE
    keys uuid[] := '{}';
    roots uuid[] := '{}';
    k uuid;
    subject uuid;
    person_id uuid;
    tx bigint := pg_current_xact_id()::text::bigint;
    membership boolean := TG_TABLE_NAME = 'account_application_context';
BEGIN
    IF TG_TABLE_NAME = 'person' THEN
        INSERT INTO dante.availability_guard VALUES (NEW.person_ref,1,1,1,0,0,1);
        RETURN NULL;
    END IF;
    IF TG_OP = 'UPDATE' THEN
        IF NEW IS NOT DISTINCT FROM OLD THEN RETURN NULL; END IF;
        IF membership THEN
            IF
            (NEW.account_ref,NEW.self_person_ref,NEW.timezone_mode,NEW.fixed_zone_id)
             IS NOT DISTINCT FROM
            (OLD.account_ref,OLD.self_person_ref,OLD.timezone_mode,OLD.fixed_zone_id)
        THEN RETURN NULL; END IF;
        END IF;
    END IF;
    IF TG_OP <> 'INSERT' THEN
        keys := array_append(keys,(to_jsonb(OLD)->>TG_ARGV[0])::uuid);
    END IF;
    IF TG_OP <> 'DELETE' THEN
        keys := array_append(keys,(to_jsonb(NEW)->>TG_ARGV[0])::uuid);
    END IF;
    FOR k IN SELECT DISTINCT unnest(keys) LOOP
        CASE TG_ARGV[1]
        WHEN 'direct' THEN roots := array_append(roots,k); CONTINUE;
        WHEN 'subject' THEN subject := k;
        WHEN 'placement' THEN
            SELECT s.subject_native_ref INTO subject FROM dante.schedule s
              JOIN dante.schedule_placement_state p USING(schedule_ref)
             WHERE p.material_state_ref=k;
        WHEN 'schedule' THEN
            SELECT subject_native_ref INTO subject FROM dante.schedule WHERE schedule_ref=k;
        WHEN 'timing' THEN
            SELECT s.subject_native_ref INTO subject FROM dante.session_execution_subject s
              JOIN dante.session_timing_state t USING(session_ref) WHERE t.material_state_ref=k;
        WHEN 'session' THEN
            SELECT subject_native_ref INTO subject FROM dante.session_execution_subject
             WHERE session_ref=k;
        WHEN 'constraint' THEN
            SELECT subject_native_ref INTO subject FROM dante.temporal_constraint
             WHERE constraint_ref=k;
        WHEN 'rule' THEN
            SELECT c.subject_native_ref INTO subject FROM dante.temporal_constraint c
              JOIN dante.temporal_constraint_state t USING(constraint_ref)
             WHERE t.material_state_ref=k;
        WHEN 'event' THEN
            SELECT event_ref INTO subject FROM dante.event_recurrence_state
             WHERE material_state_ref=k;
        WHEN 'routine' THEN
            SELECT routine_ref INTO subject FROM dante.routine_recurrence_state
             WHERE material_state_ref=k;
        WHEN 'dependency' THEN
            SELECT plan_ref INTO subject FROM dante.plan_dependency WHERE dependency_ref=k;
        WHEN 'decomposition' THEN
            SELECT parent_activity_ref INTO subject FROM dante.activity_decomposition
             WHERE decomposition_ref=k;
        WHEN 'actual' THEN
            SELECT subject_native_ref INTO subject FROM dante.actual WHERE actual_ref=k;
        WHEN 'realization' THEN
            SELECT a.subject_native_ref INTO subject FROM dante.actual a
              JOIN dante.actual_realization_state r USING(actual_ref)
             WHERE r.material_state_ref=k;
        END CASE;
        -- Detached facts cannot enter an agenda until the corresponding
        -- binding (also guarded) is inserted. Deletes of that binding use OLD.
        SELECT COALESCE((SELECT source_native_ref FROM dante.occurrence_generation
                         WHERE occurrence_ref=subject),subject) INTO subject;
        FOR person_id IN
            SELECT self_person_ref FROM dante.activity_intention WHERE activity_ref=subject
            UNION ALL SELECT self_person_ref FROM dante.event_expectation WHERE event_ref=subject
            UNION ALL SELECT self_person_ref FROM dante.routine_intention WHERE routine_ref=subject
            UNION ALL SELECT self_person_ref FROM dante.plan_intention WHERE plan_ref=subject
        LOOP
            roots := array_append(roots,person_id);
        END LOOP;
    END LOOP;
    FOR person_id IN SELECT DISTINCT unnest(roots) ORDER BY 1 LOOP
        -- Lock even when already dirty. Repeated changes in one transaction
        -- have one causal identity, including writes through savepoints.
        PERFORM 1 FROM dante.availability_guard WHERE self_person_ref=person_id FOR UPDATE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'Missing personal availability guard' USING ERRCODE='23503';
        END IF;
        UPDATE dante.availability_guard
           SET basis_rev=basis_rev+(basis_xid<>tx)::integer, basis_xid=tx,
               membership_rev=membership_rev+(membership AND membership_xid<>tx)::integer,
               membership_xid=CASE WHEN membership THEN tx ELSE membership_xid END
         WHERE self_person_ref=person_id AND (basis_xid<>tx OR (membership AND membership_xid<>tx));
    END LOOP;
    RETURN NULL;
END $$;
""")


def downgrade() -> None:
    raise RuntimeError("Availability record routing requires a forward migration")
