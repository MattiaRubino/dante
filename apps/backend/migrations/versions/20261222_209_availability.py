"""One personal availability revision across native and direct writers."""

from alembic import op

revision = "20261222_209"
down_revision = "20261222_208"
branch_labels = None
depends_on = None

# Field and lookup path for both old and new row images. Only changes to a
# current binding, payload or decision input can invalidate the projection.
_ROUTES = {
    "self_person_ref direct": """
        account_application_context activity_intention event_expectation
        routine_intention plan_intention activity_decomposition activity_execution_policy
        activity_decomposition_policy activity_preference schedule_placement_lock
        event_recurring_seed event_occurrence_policy routine_occurrence_policy
        recurring_structure_policy_revision routine_occurrence_activity_instance
        recurring_occurrence_supersession occurrence_profile_edit occurrence_skip
        occurrence_exclusion open_recurrence_allowance conditional_temporal_intent
        temporal_objective temporal_objective_definition_revision
    """,
    "subject_native_ref subject": "schedule temporal_constraint session_execution_subject actual",
    "source_native_ref subject": "occurrence_generation",
    "activity_ref subject": """
        activity_schedule_role activity_session_not_performed activity_responsibility
        activity_execution_policy_current_history activity_execution_policy_state
        activity_decomposition_policy_current_history activity_decomposition_policy_state
    """,
    "event_ref subject": """
        event_expected_participation event_agenda_current event_recurrence_state
        event_recurrence_current_history
    """,
    "routine_ref subject": "routine_recurrence_state routine_recurrence_current_history",
    "plan_ref subject": """
        plan_work_current_history plan_work_state plan_current_work_state
        plan_dependency plan_step plan_step_in_state
    """,
    "dependency_ref dependency": """
        plan_dependency_current_history plan_dependency_state plan_dependency_current_state
    """,
    "decomposition_ref decomposition": """
        activity_decomposition_current_history activity_decomposition_state
    """,
    "occurrence_ref subject": """
        occurrence_generation_calendar occurrence_generation_elapsed occurrence_generation_cyclic
        occurrence_generation_quota occurrence_generation_actual_anchor
    """,
    "schedule_ref schedule": """
        schedule_placement_current_history schedule_placement_state
        schedule_movement_policy_current_history schedule_movement_policy_state
    """,
    "material_state_ref placement": """
        schedule_placement_absolute_state schedule_placement_named_zone_state
        schedule_placement_floating_local_state schedule_placement_date_state
        schedule_placement_coarse_local_period_state
    """,
    "session_ref session": """
        session_timing_current_history session_timing_state session_planned_schedule_link
    """,
    "material_state_ref timing": "session_timing_absolute session_timing_elapsed session_timing_pause",
    "constraint_ref constraint": "temporal_constraint_current_history temporal_constraint_state",
    "material_state_ref rule": """
        temporal_constraint_boundary_state temporal_constraint_boundary_absolute_state
        temporal_constraint_duration_state temporal_constraint_window_state
        temporal_constraint_window_absolute_state
    """,
    "actual_ref actual": "actual_realization_current_history actual_realization_state",
    "material_state_ref realization": "actual_realization_timing",
    "actual_material_state_ref realization": "actual_realization_session_basis",
}

for _owner in ("routine", "event"):
    _ROUTES[f"material_state_ref {_owner}"] = " ".join(
        f"{_owner}_recurrence_{suffix}"
        for suffix in (
            "boundary_state",
            "calendar_dst_policy",
            "calendar_month_day",
            "calendar_ordinal_weekday",
            "calendar_state",
            "calendar_wall_time",
            "calendar_weekday",
            "calendar_year_month_day",
            "cycle_position",
            "cyclic_state",
            "elapsed_anchor_source",
            "elapsed_state",
            "quota_state",
        )
    )


# All identifiers are fixed by this revision. No dynamic SQL or caller-supplied
# ownership hint is accepted by the definer. Old and new subjects may differ.
_INVALIDATE = """
CREATE FUNCTION dante.invalidate_availability() RETURNS trigger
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
        IF membership AND
            (NEW.account_ref,NEW.self_person_ref,NEW.timezone_mode,NEW.fixed_zone_id)
             IS NOT DISTINCT FROM
            (OLD.account_ref,OLD.self_person_ref,OLD.timezone_mode,OLD.fixed_zone_id)
        THEN RETURN NULL; END IF;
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
"""


def upgrade() -> None:
    # Fence pre-upgrade DML before seeding, with locks held to the DDL commit.
    routes = {name: key.split() for key, names in _ROUTES.items() for name in names.split()}
    tables = ", ".join(f"dante.{name}" for name in sorted({"person", *routes}))
    op.execute(f"LOCK TABLE {tables} IN SHARE ROW EXCLUSIVE MODE")
    op.execute("""CREATE TABLE dante.availability_guard (
        self_person_ref uuid NOT NULL,
        membership_rev bigint NOT NULL, basis_rev bigint NOT NULL, epoch bigint NOT NULL,
        basis_xid bigint NOT NULL, membership_xid bigint NOT NULL, guard bigint NOT NULL,
        CONSTRAINT pk_availability_guard PRIMARY KEY (self_person_ref),
        CONSTRAINT fk_availability_guard_person FOREIGN KEY (self_person_ref)
            REFERENCES dante.person(person_ref) ON DELETE CASCADE,
        CONSTRAINT ck_availability_guard_bounds CHECK (membership_rev > 0 AND basis_rev > 0
            AND epoch > 0 AND basis_xid >= 0 AND membership_xid >= 0 AND guard = 1)
    )""")
    op.execute("""INSERT INTO dante.availability_guard
                   SELECT person_ref,1,1,1,0,0,1 FROM dante.person""")
    op.execute("GRANT SELECT, UPDATE(guard) ON dante.availability_guard TO dante_runtime")
    op.execute(_INVALIDATE)
    op.execute("REVOKE ALL ON FUNCTION dante.invalidate_availability() FROM PUBLIC, dante_runtime")
    op.execute("""CREATE TRIGGER av_person AFTER INSERT ON dante.person
                 FOR EACH ROW EXECUTE FUNCTION dante.invalidate_availability()""")
    for name, (column, route) in sorted(routes.items()):
        op.execute(
            f"CREATE TRIGGER av_{name} AFTER INSERT OR UPDATE OR DELETE ON dante.{name} "
            f"FOR EACH ROW EXECUTE FUNCTION dante.invalidate_availability('{column}', '{route}')"
        )


def downgrade() -> None:
    raise RuntimeError("Drain protected readers and use a forward availability migration")
