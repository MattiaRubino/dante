"""Track opaque, revocable copy handles without duplicating personal values."""

from alembic import op

revision = "20261227_235"
down_revision = "20261226_234"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql("""
        CREATE TABLE dante.memory_copy (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            copy_ref uuid NOT NULL,
            recipient_ref uuid NOT NULL,
            policy_ref uuid NOT NULL,
            surface text NOT NULL,
            generation bigint NOT NULL,
            expires_at timestamptz NOT NULL,
            CONSTRAINT pk_memory_copy PRIMARY KEY (account_ref, self_person_ref, copy_ref),
            CONSTRAINT fk_memory_copy_owner FOREIGN KEY (account_ref,self_person_ref)
                REFERENCES dante.account_application_context(account_ref,self_person_ref)
                ON DELETE CASCADE,
            CONSTRAINT ck_memory_copy_scope CHECK (generation>0 AND surface IN ('PREPARATION','EXPORT','EXTERNAL') AND isfinite(expires_at) AND (surface!='EXPORT' OR recipient_ref=self_person_ref))
        );
        CREATE INDEX ix_memory_copy_expiry ON dante.memory_copy(surface,expires_at,copy_ref);
        REVOKE ALL ON dante.memory_copy FROM PUBLIC,dante_runtime;
        GRANT SELECT, INSERT, DELETE ON dante.memory_copy TO dante_runtime;
        """)


def downgrade() -> None:
    raise RuntimeError("Preserve unresolved personal copy obligations")
