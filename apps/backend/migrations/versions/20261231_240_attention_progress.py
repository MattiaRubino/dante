"""Resume verified observation sequences without retaining source content."""

from alembic import op

revision = "20261231_240"
down_revision = "20261230_239"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.attention_progress (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        kind text NOT NULL,
        stream_ref uuid NOT NULL,
        topic_ref uuid NOT NULL,
        history_ref uuid NOT NULL,
        through_position bigint NOT NULL,
        boundary_ref uuid NOT NULL,
        batch_ref uuid NOT NULL,
        changed_at timestamptz NOT NULL,
        CONSTRAINT pk_attention_progress PRIMARY KEY (account_ref, self_person_ref, kind, stream_ref),
        CONSTRAINT fk_attention_progress_context FOREIGN KEY (account_ref, self_person_ref) REFERENCES dante.account_application_context(account_ref, self_person_ref),
        CONSTRAINT ck_attention_progress_kind CHECK (kind IN ('PERIOD', 'TRANSITION')),
        CONSTRAINT ck_attention_progress_position CHECK (through_position > 0)
    )""")
    op.execute("""GRANT SELECT, INSERT, UPDATE(through_position, boundary_ref, batch_ref, changed_at)
        ON dante.attention_progress TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve verified observation cursors through forward revisions")
