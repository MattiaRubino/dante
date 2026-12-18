"""Reopen explicit non-performance atomically, retaining durable operation history."""

from collections.abc import Sequence

from alembic import op

revision: str = "20261210_194"
down_revision: str | None = "20261209_193"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SQL = r"""
CREATE TABLE dante.activity_session_outcome_operation (
 self_person_ref uuid NOT NULL CONSTRAINT fk_activity_session_outcome_operation_person REFERENCES dante.person(person_ref),
 operation_id text NOT NULL,
 activity_ref uuid NOT NULL CONSTRAINT fk_activity_session_outcome_operation_activity REFERENCES dante.activity_intention(activity_ref) ON DELETE CASCADE,
 intent_fingerprint text NOT NULL,
 before_outcomes jsonb NOT NULL,
 after_outcomes jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CONSTRAINT pk_activity_session_outcome_operation PRIMARY KEY(self_person_ref,operation_id),
 CONSTRAINT ck_activity_session_outcome_operation_operation_id CHECK(operation_id=btrim(operation_id) AND char_length(operation_id) BETWEEN 1 AND 200),
 CONSTRAINT ck_activity_session_outcome_operation_fingerprint CHECK(intent_fingerprint ~ '^[0-9a-f]{64}$')
);
ALTER TABLE dante.activity_session_outcome_operation OWNER TO dante_owner;
REVOKE ALL ON dante.activity_session_outcome_operation FROM PUBLIC,dante_runtime,dante_migrator;

CREATE FUNCTION dante.apply_self_session_outcomes(actor uuid, activity uuid,
 requested_operation text, fingerprint text, reopen jsonb, not_performed jsonb)
RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER VOLATILE PARALLEL UNSAFE
SET search_path=pg_catalog,dante,pg_temp AS $$
DECLARE prior record; before_marks jsonb; after_marks jsonb; value jsonb; planned uuid;
BEGIN
 IF requested_operation IS NULL OR requested_operation<>btrim(requested_operation)
 OR char_length(requested_operation) NOT BETWEEN 1 AND 200 OR fingerprint !~ '^[0-9a-f]{64}$'
 OR reopen IS NULL OR jsonb_typeof(reopen)<>'array' OR jsonb_array_length(reopen)>101
 OR not_performed IS NULL OR jsonb_typeof(not_performed)<>'array' OR jsonb_array_length(not_performed)>101
 THEN RAISE EXCEPTION 'Invalid outcome command' USING ERRCODE='23514',CONSTRAINT='session_editor_invalid'; END IF;
 PERFORM 1 FROM dante.activity_intention owner WHERE owner.activity_ref=activity
 AND owner.self_person_ref=actor AND owner.retired_at IS NULL FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Activity unavailable' USING ERRCODE='23503',CONSTRAINT='session_editor_activity_unavailable'; END IF;
 SELECT * INTO prior FROM dante.activity_session_outcome_operation receipt
 WHERE receipt.self_person_ref=actor AND receipt.operation_id=requested_operation;
 IF FOUND THEN
   IF prior.activity_ref<>activity OR prior.intent_fingerprint<>fingerprint THEN
     RAISE EXCEPTION 'Outcome operation reused' USING ERRCODE='23505',CONSTRAINT='session_editor_operation_reused';
   END IF;
   RETURN true;
 END IF;
 SELECT coalesce(jsonb_agg(to_jsonb(mark) ORDER BY mark.target_ref),'[]'::jsonb) INTO before_marks
 FROM dante.activity_session_not_performed mark WHERE mark.activity_ref=activity;
 IF reopen @> '[null]'::jsonb THEN
   DELETE FROM dante.activity_session_not_performed mark WHERE mark.activity_ref=activity;
 ELSE
   IF jsonb_array_length(reopen)>0 AND EXISTS(
     SELECT 1 FROM dante.activity_session_not_performed mark WHERE mark.activity_ref=activity AND mark.planned_schedule_ref IS NULL
   ) THEN RAISE EXCEPTION 'Reopen the main outcome first' USING ERRCODE='23514',CONSTRAINT='session_not_performed_terminal'; END IF;
   FOR value IN SELECT * FROM jsonb_array_elements(reopen) LOOP
     planned := (value #>> '{}')::uuid;
     DELETE FROM dante.activity_session_not_performed mark
     WHERE mark.activity_ref=activity AND mark.planned_schedule_ref=planned;
   END LOOP;
 END IF;
 FOR value IN SELECT * FROM jsonb_array_elements(not_performed) LOOP
   planned := CASE WHEN value='null'::jsonb THEN NULL ELSE (value #>> '{}')::uuid END;
   PERFORM dante.write_self_session_not_performed(actor,activity,planned);
 END LOOP;
 SELECT coalesce(jsonb_agg(to_jsonb(mark) ORDER BY mark.target_ref),'[]'::jsonb) INTO after_marks
 FROM dante.activity_session_not_performed mark WHERE mark.activity_ref=activity;
 INSERT INTO dante.activity_session_outcome_operation(self_person_ref,operation_id,activity_ref,intent_fingerprint,before_outcomes,after_outcomes)
 VALUES(actor,requested_operation,activity,fingerprint,before_marks,after_marks);
 RETURN false;
END;
$$;

CREATE FUNCTION dante.guard_recorded_session_outcome_edit()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER VOLATILE PARALLEL UNSAFE
SET search_path=pg_catalog,dante,pg_temp AS $$
DECLARE owner_ref uuid; previous_mode text; next_mode text;
BEGIN
 IF TG_TABLE_NAME='activity_schedule_role' THEN
   IF OLD.retired_at IS NOT NULL OR NEW.retired_at IS NULL THEN RETURN NEW; END IF;
   IF EXISTS(SELECT 1 FROM dante.activity_session_not_performed mark WHERE mark.activity_ref=OLD.activity_ref AND mark.planned_schedule_ref=OLD.schedule_ref) THEN
     RAISE EXCEPTION 'Remove the recorded outcome before retiring its planned Session' USING ERRCODE='23505',CONSTRAINT='planned_schedule_retirement_conflict';
   END IF;
 ELSE
   owner_ref:=NEW.activity_ref;
   IF NOT EXISTS(SELECT 1 FROM dante.activity_session_not_performed mark WHERE mark.activity_ref=owner_ref) THEN RETURN NEW; END IF;
   SELECT state.mode_code INTO previous_mode FROM dante.activity_execution_policy_current_history history
   JOIN dante.activity_execution_policy_state state ON state.state_ref=history.state_ref
   WHERE history.activity_ref=owner_ref ORDER BY history.current_from_at DESC LIMIT 1;
   SELECT mode_code INTO next_mode FROM dante.activity_execution_policy_state WHERE state_ref=NEW.state_ref;
   IF previous_mode IS DISTINCT FROM next_mode THEN
     RAISE EXCEPTION 'Remove recorded outcomes before changing capture' USING ERRCODE='23505',CONSTRAINT='activity_profile_recorded_truth';
   END IF;
 END IF;
 RETURN NEW;
END;
$$;
CREATE TRIGGER tr_recorded_outcome_capture BEFORE INSERT ON dante.activity_execution_policy_current_history
FOR EACH ROW EXECUTE FUNCTION dante.guard_recorded_session_outcome_edit();
CREATE TRIGGER tr_recorded_outcome_retirement BEFORE UPDATE OF retired_at ON dante.activity_schedule_role
FOR EACH ROW EXECUTE FUNCTION dante.guard_recorded_session_outcome_edit();

"""


def upgrade() -> None:
    bind = op.get_bind()
    bind.exec_driver_sql(_SQL)
    guard = "dante.guard_recorded_session_outcome_edit()"
    bind.exec_driver_sql(f"ALTER FUNCTION {guard} OWNER TO dante_owner")
    bind.exec_driver_sql(f"REVOKE ALL ON FUNCTION {guard} FROM PUBLIC,dante_runtime,dante_migrator")
    signature = "dante.apply_self_session_outcomes(uuid,uuid,text,text,jsonb,jsonb)"
    bind.exec_driver_sql(f"ALTER FUNCTION {signature} OWNER TO dante_owner")
    bind.exec_driver_sql(
        f"REVOKE ALL ON FUNCTION {signature} FROM PUBLIC,dante_runtime,dante_migrator"
    )
    bind.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {signature} TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Outcome correction requires a reviewed forward migration")
