"""Current purpose-specific self permission. No grant backfill or medical payload."""

from alembic import op

revision = "20261224_226"
down_revision = "20261224_225"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.memory_health_permission (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        revision uuid NOT NULL,
        request_ref uuid NOT NULL,
        previous uuid,
        purpose text NOT NULL,
        notice_version integer NOT NULL,
        granted boolean NOT NULL,
        changed_at timestamptz NOT NULL,
        CONSTRAINT pk_memory_health_permission PRIMARY KEY (account_ref, self_person_ref),
        CONSTRAINT fk_memory_health_permission_owner FOREIGN KEY (account_ref, self_person_ref)
          REFERENCES dante.account_application_context(account_ref, self_person_ref) ON DELETE CASCADE,
        CONSTRAINT ck_memory_health_permission_value CHECK (purpose = 'health_proposals' AND notice_version = 1 AND isfinite(changed_at) AND uuid_extract_version(revision) IS NOT DISTINCT FROM 7 AND (previous IS NULL OR (uuid_extract_version(previous) IS NOT DISTINCT FROM 7 AND previous <> revision)) AND (granted OR previous IS NOT NULL))
    )""")
    op.execute(
        """GRANT SELECT, INSERT, UPDATE (revision, request_ref, previous, notice_version, granted, changed_at) ON dante.memory_health_permission TO dante_runtime"""
    )


def downgrade() -> None:
    raise RuntimeError("Preserve personal permission withdrawals")
