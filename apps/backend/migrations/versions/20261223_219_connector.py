"""Separate connector recovery from effects and native facts."""

from alembic import op

revision = "20261223_219"
down_revision = "20261223_218"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.connector_record (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        kind text NOT NULL,
        entry_ref uuid NOT NULL,
        connection_ref uuid NOT NULL,
        history_ref uuid NOT NULL,
        version_ref uuid NOT NULL,
        recorded_at timestamptz NOT NULL,
        changed_at timestamptz NOT NULL,
        payload jsonb NOT NULL,
        CONSTRAINT pk_connector_record PRIMARY KEY (account_ref, self_person_ref, kind, entry_ref),
        CONSTRAINT fk_connector_record_context FOREIGN KEY (account_ref, self_person_ref) REFERENCES dante.account_application_context(account_ref, self_person_ref),
        CONSTRAINT uq_connector_record_revision UNIQUE (account_ref, self_person_ref, version_ref),
        CONSTRAINT ck_connector_record_kind CHECK ((kind = 'MIRROR' AND entry_ref = connection_ref) OR (kind = 'EFFECT' AND entry_ref <> connection_ref)),
        CONSTRAINT ck_connector_record_time CHECK (changed_at >= recorded_at),
        CONSTRAINT ck_connector_record_body CHECK (jsonb_typeof(payload) = 'object' AND payload ? 'format' AND payload->>'format' IS NOT DISTINCT FROM '1' AND octet_length(payload::text) <= 1048576)
    )""")
    op.execute("""GRANT SELECT, INSERT, UPDATE(changed_at, version_ref, payload)
        ON dante.connector_record TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve connector evidence through forward revisions")
