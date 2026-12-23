"""Record the native move and any deferred publication together."""

from alembic import op

revision = "20261223_217"
down_revision = "20261223_216"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.plan_move_receipt (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        operation_id text NOT NULL,
        native_operation text NOT NULL,
        proposal_ref uuid NOT NULL,
        intent_fingerprint text NOT NULL,
        occurrence_ref uuid NOT NULL,
        schedule_ref uuid NOT NULL,
        prior_state uuid NOT NULL,
        result_state uuid NOT NULL,
        starts_at timestamptz NOT NULL,
        ends_at timestamptz NOT NULL,
        zone_id text NOT NULL,
        committed_at timestamptz NOT NULL,
        notice_state text NOT NULL,
        due_before timestamptz,
        card_ref uuid,
        published_at timestamptz,
        opened_at timestamptz,
        CONSTRAINT pk_plan_move_receipt PRIMARY KEY (account_ref, self_person_ref, operation_id),
        CONSTRAINT fk_plan_move_receipt_context FOREIGN KEY (account_ref, self_person_ref) REFERENCES dante.account_application_context(account_ref, self_person_ref),
        CONSTRAINT uq_plan_move_receipt_proposal UNIQUE (account_ref, self_person_ref, proposal_ref),
        CONSTRAINT uq_plan_move_receipt_native UNIQUE (account_ref, self_person_ref, native_operation),
        CONSTRAINT uq_plan_move_receipt_card UNIQUE (account_ref, self_person_ref, card_ref),
        CONSTRAINT ck_plan_move_receipt_identity CHECK (length(operation_id) BETWEEN 1 AND 128 AND length(native_operation) BETWEEN 1 AND 160 AND intent_fingerprint ~ '^[0-9a-f]{64}$' AND prior_state <> result_state),
        CONSTRAINT ck_plan_move_receipt_time CHECK (committed_at < starts_at AND starts_at < ends_at AND length(zone_id) BETWEEN 1 AND 100),
        CONSTRAINT ck_plan_move_receipt_terms CHECK ((notice_state = 'NONE' AND due_before IS NULL) OR (notice_state IN ('PENDING','PUBLISHED','WITHDRAWN','EXPIRED') AND due_before IS NOT NULL AND committed_at < due_before AND due_before <= starts_at)),
        CONSTRAINT ck_plan_move_receipt_publication CHECK ((notice_state = 'PUBLISHED' AND published_at IS NOT NULL AND card_ref IS NOT NULL AND uuid_extract_version(card_ref) IS NOT DISTINCT FROM 7 AND published_at >= committed_at AND published_at < due_before AND (opened_at IS NULL OR opened_at >= published_at)) OR (notice_state <> 'PUBLISHED' AND card_ref IS NULL AND published_at IS NULL AND opened_at IS NULL))
    )""")
    op.execute("""GRANT SELECT, INSERT, UPDATE(notice_state, card_ref, published_at, opened_at)
        ON dante.plan_move_receipt TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve plan move receipts through forward revisions")
