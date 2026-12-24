"""Protected self declarations and versioned replay. No historical import."""

from alembic import op

revision = "20261224_229"
down_revision = "20261224_228"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.memory_health_permission
        ADD COLUMN store_head uuid,
        ADD CONSTRAINT ck_memory_health_permission_head CHECK (store_head IS NULL OR (decision <> 'revoke' AND uuid_extract_version(store_head) IS NOT DISTINCT FROM 7))""")
    op.execute("GRANT UPDATE (store_head) ON dante.memory_health_permission TO dante_runtime")
    op.execute("""CREATE TABLE dante.memory_health_receipt (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        request_ref uuid NOT NULL,
        revision uuid NOT NULL,
        generation bigint NOT NULL,
        intent bytea NOT NULL,
        state_tag bytea NOT NULL,
        CONSTRAINT pk_memory_health_receipt PRIMARY KEY (account_ref, self_person_ref, request_ref),
        CONSTRAINT fk_memory_health_receipt_owner FOREIGN KEY (account_ref, self_person_ref)
            REFERENCES dante.memory_health_permission (account_ref, self_person_ref) ON DELETE CASCADE,
        CONSTRAINT ck_memory_health_receipt_value CHECK (uuid_extract_version(revision) IS NOT DISTINCT FROM 7 AND generation > 0 AND octet_length(intent) = 32 AND octet_length(state_tag) = 32),
        CONSTRAINT uq_memory_health_receipt_revision UNIQUE (account_ref, self_person_ref, revision),
        CONSTRAINT uq_memory_health_receipt_generation UNIQUE (account_ref, self_person_ref, generation)
    )""")
    op.execute("GRANT SELECT, INSERT, DELETE ON dante.memory_health_receipt TO dante_runtime")
    op.execute("""CREATE TABLE dante.memory_health_statement (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        entry_ref uuid NOT NULL,
        revision uuid NOT NULL,
        sealed bytea NOT NULL,
        CONSTRAINT pk_memory_health_statement PRIMARY KEY (account_ref, self_person_ref, entry_ref),
        CONSTRAINT fk_memory_health_statement_owner FOREIGN KEY (account_ref, self_person_ref, revision)
            REFERENCES dante.memory_health_receipt (account_ref, self_person_ref, revision) ON DELETE CASCADE,
        CONSTRAINT ck_memory_health_statement_value CHECK (uuid_extract_version(entry_ref) IS NOT DISTINCT FROM 7 AND octet_length(sealed) BETWEEN 29 AND 4096)
    )""")
    op.execute("GRANT SELECT, INSERT, DELETE ON dante.memory_health_statement TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve protected personal withdrawals")
