"""Separate private suggestions and reservations from explicit watch receipts."""

from alembic import op

revision = "20261223_218"
down_revision = "20261223_217"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.attention_entry (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        kind text NOT NULL,
        entry_ref uuid NOT NULL,
        topic_ref uuid NOT NULL,
        version_ref uuid NOT NULL,
        state text NOT NULL,
        basis_ref uuid NOT NULL,
        recorded_at timestamptz NOT NULL,
        changed_at timestamptz NOT NULL,
        use_before timestamptz,
        resume_at timestamptz,
        CONSTRAINT pk_attention_entry PRIMARY KEY (account_ref, self_person_ref, kind, entry_ref),
        CONSTRAINT fk_attention_entry_context FOREIGN KEY (account_ref, self_person_ref) REFERENCES dante.account_application_context(account_ref, self_person_ref),
        CONSTRAINT uq_attention_entry_revision UNIQUE (account_ref, self_person_ref, version_ref),
        CONSTRAINT ck_attention_entry_kind CHECK ((kind = 'TOPIC' AND entry_ref = topic_ref AND state IN ('ON','OFF') AND use_before IS NULL) OR (kind = 'PANEL' AND state IN ('SHOWN','LATER','DISMISSED') AND use_before IS NOT NULL) OR (kind = 'SLOT' AND state IN ('RESERVED','UNKNOWN','ACCEPTED','RELEASED') AND use_before IS NOT NULL)),
        CONSTRAINT ck_attention_entry_time CHECK (changed_at >= recorded_at AND (use_before IS NULL OR recorded_at < use_before)),
        CONSTRAINT ck_attention_entry_defer CHECK ((state = 'LATER' AND resume_at IS NOT NULL AND resume_at > changed_at AND resume_at < use_before) OR (state <> 'LATER' AND resume_at IS NULL))
    )""")
    op.execute("""GRANT SELECT, INSERT, UPDATE(state, changed_at, version_ref, basis_ref, resume_at, use_before)
        ON dante.attention_entry TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve attention controls through forward revisions")
