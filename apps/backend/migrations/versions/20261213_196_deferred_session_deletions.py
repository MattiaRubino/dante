"""Commit staged Session deletions with their owning editor Save.

Revision ID: 20261213_196
Revises: 20261211_195
"""

from alembic import op

revision: str = "20261213_196"
down_revision: str | None = "20261211_195"
branch_labels: tuple[str, ...] | None = None
depends_on: tuple[str, ...] | None = None

_SQL = r"""
CREATE TABLE dante.activity_session_deletion_operation (
 self_person_ref uuid NOT NULL CONSTRAINT fk_activity_session_deletion_operation_person REFERENCES dante.person(person_ref),
 operation_id text NOT NULL,
 activity_ref uuid NOT NULL CONSTRAINT fk_activity_session_deletion_operation_activity REFERENCES dante.activity_intention(activity_ref) ON DELETE CASCADE,
 intent_fingerprint text NOT NULL,
 result jsonb,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CONSTRAINT pk_activity_session_deletion_operation PRIMARY KEY(self_person_ref,operation_id),
 CONSTRAINT ck_activity_session_deletion_operation_operation_id CHECK(operation_id=btrim(operation_id) AND char_length(operation_id) BETWEEN 1 AND 200),
 CONSTRAINT ck_activity_session_deletion_operation_fingerprint CHECK(intent_fingerprint ~ '^[0-9a-f]{64}$')
);
ALTER TABLE dante.activity_session_deletion_operation OWNER TO dante_owner;
REVOKE ALL ON dante.activity_session_deletion_operation FROM PUBLIC,dante_runtime,dante_migrator;

CREATE FUNCTION dante.get_self_activity_recording_impact_hash(actor uuid, activity uuid)
RETURNS text LANGUAGE sql SECURITY DEFINER VOLATILE PARALLEL UNSAFE
SET search_path=pg_catalog,dante,pg_temp AS $$
 SELECT encode(sha256(convert_to(
   dante.get_self_activity_session_impact_hash(actor,activity) || ':' ||
   COALESCE((SELECT string_agg(mark.target_ref::text || ':' ||
       extract(epoch FROM mark.recorded_at)::text,';' ORDER BY mark.target_ref)
     FROM dante.activity_session_not_performed mark WHERE mark.activity_ref=activity),''),
   'UTF8')),'hex')
 WHERE EXISTS(SELECT 1 FROM dante.activity_intention owner
   WHERE owner.activity_ref=activity AND owner.self_person_ref=actor AND owner.retired_at IS NULL);
$$;

CREATE FUNCTION dante.apply_self_session_recording_deletions(
 actor uuid, activity uuid, requested_operation text, fingerprint text,
 expected_impact text, sessions jsonb, marks jsonb, requested_result jsonb)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER VOLATILE PARALLEL UNSAFE
SET search_path=pg_catalog,dante,pg_temp AS $$
DECLARE prior record; target uuid; current_hash text;
BEGIN
 IF requested_operation IS NULL OR requested_operation<>btrim(requested_operation)
 OR char_length(requested_operation) NOT BETWEEN 1 AND 200 OR fingerprint IS NULL
 OR fingerprint !~ '^[0-9a-f]{64}$'
 OR sessions IS NULL OR jsonb_typeof(sessions)<>'array' OR jsonb_array_length(sessions)>101
 OR marks IS NULL OR jsonb_typeof(marks)<>'array' OR jsonb_array_length(marks)>101
 THEN RAISE EXCEPTION 'Invalid deletion group' USING ERRCODE='23514',CONSTRAINT='session_editor_invalid'; END IF;
 PERFORM 1 FROM dante.activity_intention owner WHERE owner.activity_ref=activity
 AND owner.self_person_ref=actor AND owner.retired_at IS NULL FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Activity unavailable' USING ERRCODE='23503',CONSTRAINT='session_editor_activity_unavailable'; END IF;
 PERFORM 1 FROM dante.native_address address WHERE address.native_ref=activity FOR UPDATE;
 SELECT * INTO prior FROM dante.activity_session_deletion_operation receipt
 WHERE receipt.self_person_ref=actor AND receipt.operation_id=requested_operation;
 IF FOUND THEN
   IF prior.activity_ref<>activity OR prior.intent_fingerprint<>fingerprint THEN
     RAISE EXCEPTION 'Deletion operation reused' USING ERRCODE='23505',CONSTRAINT='session_editor_operation_reused';
   END IF;
   IF requested_result IS NOT NULL AND prior.result IS NULL THEN
     UPDATE dante.activity_session_deletion_operation SET result=requested_result
       WHERE self_person_ref=actor AND operation_id=requested_operation;
     RETURN jsonb_build_object('replayed',false,'result',requested_result);
   END IF;
   RETURN jsonb_build_object('replayed',true,'result',prior.result);
 END IF;
 IF requested_result IS NOT NULL OR jsonb_array_length(sessions)+jsonb_array_length(marks)=0
 OR expected_impact IS NULL THEN
   RAISE EXCEPTION 'Invalid deletion group' USING ERRCODE='23514',CONSTRAINT='session_editor_invalid';
 END IF;
 PERFORM 1 FROM dante.session real JOIN dante.session_execution_subject subject
 ON subject.session_ref=real.session_ref WHERE subject.subject_native_ref=activity
 ORDER BY real.session_ref FOR UPDATE OF real;
 current_hash:=dante.get_self_activity_recording_impact_hash(actor,activity);
 IF current_hash IS DISTINCT FROM expected_impact THEN
   RAISE EXCEPTION 'Recordings changed since confirmation' USING ERRCODE='23505',CONSTRAINT='activity_lifecycle_stale';
 END IF;
 IF EXISTS(SELECT 1 FROM jsonb_array_elements_text(sessions) wanted
   WHERE NOT EXISTS(SELECT 1 FROM dante.list_self_subject_sessions(actor,activity) real
     WHERE real.session_ref=wanted.value::uuid)) THEN
   RAISE EXCEPTION 'Session unavailable' USING ERRCODE='23503',CONSTRAINT='session_editor_activity_unavailable';
 END IF;
 IF EXISTS(SELECT 1 FROM jsonb_array_elements(marks) wanted
   WHERE NOT EXISTS(SELECT 1 FROM dante.activity_session_not_performed mark
     WHERE mark.activity_ref=activity AND mark.planned_schedule_ref IS NOT DISTINCT FROM
       CASE WHEN wanted.value='null'::jsonb THEN NULL ELSE (wanted.value #>> '{}')::uuid END)) THEN
   RAISE EXCEPTION 'Outcome unavailable' USING ERRCODE='23505',CONSTRAINT='activity_lifecycle_stale';
 END IF;
 IF jsonb_array_length(marks)>0 THEN
   PERFORM dante.apply_self_session_outcomes(actor,activity,
     'delete-outcomes:' || encode(sha256(convert_to(requested_operation,'UTF8')),'hex'),
     fingerprint,marks,'[]'::jsonb);
 END IF;
 FOR target IN SELECT DISTINCT wanted.value::uuid
   FROM jsonb_array_elements_text(sessions) wanted
   ORDER BY wanted.value::uuid LOOP
   -- Children must precede every main, regardless of UI selection order.
   IF dante.get_self_session_planned_schedule(actor,target) IS NOT NULL THEN
     PERFORM dante.delete_self_activity_session_attempt(actor,activity,target,
       dante.get_self_activity_session_impact_hash(actor,activity));
   END IF;
 END LOOP;
 FOR target IN SELECT DISTINCT wanted.value::uuid
   FROM jsonb_array_elements_text(sessions) wanted ORDER BY wanted.value::uuid LOOP
   IF EXISTS(SELECT 1 FROM dante.list_self_subject_sessions(actor,activity) real
     WHERE real.session_ref=target) THEN
     PERFORM dante.delete_self_activity_session_attempt(actor,activity,target,
       dante.get_self_activity_session_impact_hash(actor,activity));
   END IF;
 END LOOP;
 INSERT INTO dante.activity_session_deletion_operation(self_person_ref,operation_id,
   activity_ref,intent_fingerprint) VALUES(actor,requested_operation,activity,fingerprint);
 RETURN jsonb_build_object('replayed',false,'result',NULL);
END;
$$;
"""


def upgrade() -> None:
    db = op.get_bind()
    db.exec_driver_sql(_SQL)
    for signature in (
        "dante.get_self_activity_recording_impact_hash(uuid,uuid)",
        "dante.apply_self_session_recording_deletions(uuid,uuid,text,text,text,jsonb,jsonb,jsonb)",
    ):
        db.exec_driver_sql(f"ALTER FUNCTION {signature} OWNER TO dante_owner")
        db.exec_driver_sql(
            f"REVOKE ALL ON FUNCTION {signature} FROM PUBLIC,dante_runtime,dante_migrator"
        )
        db.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {signature} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Staged Session deletion history requires a forward migration")
