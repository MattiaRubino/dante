"""Account-owned Home profile prompt, independent of domain Person."""

from alembic import op

revision = "20261218_200"
down_revision = "20261216_199"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE dante.account_profile (
          account_ref uuid CONSTRAINT pk_account_profile PRIMARY KEY,
          offered_at timestamptz NOT NULL,
          given_name text,
          family_name text,
          saved_at timestamptz,
          CONSTRAINT fk_account_profile_account_ref_account
            FOREIGN KEY(account_ref) REFERENCES dante.account(account_ref),
          CONSTRAINT ck_account_profile_names CHECK (
            (given_name IS NULL OR (given_name=btrim(given_name)
                AND char_length(given_name) BETWEEN 1 AND 128))
            AND (family_name IS NULL OR (family_name=btrim(family_name)
                AND char_length(family_name) BETWEEN 1 AND 128))
          ),
          CONSTRAINT ck_account_profile_timeline CHECK (
            isfinite(offered_at) AND (saved_at IS NULL OR
              (isfinite(saved_at) AND saved_at>=offered_at))
          )
        )
    """)
    op.execute(
        "GRANT SELECT, INSERT(account_ref,offered_at), UPDATE(given_name,family_name,saved_at) ON dante.account_profile TO dante_runtime"
    )


def downgrade() -> None:
    raise RuntimeError("Account profiles require a forward migration")
