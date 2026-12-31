"""MIG-B. Versioned Home limits and admission evidence, without repricing prior turns."""

from alembic import op

revision = "20270105_245"
down_revision = "20270104_244"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.chat_quota_policy (
        revision bigint NOT NULL,
        project_nano bigint,
        account_nano bigint,
        window_seconds bigint,
        project_calls bigint,
        account_calls bigint,
        project_tokens bigint,
        account_tokens bigint,
        CONSTRAINT pk_chat_quota_policy PRIMARY KEY (revision),
        CONSTRAINT ck_chat_quota_policy_limits CHECK (revision > 0 AND project_nano >= 0 AND account_nano >= 0 AND project_calls >= 0 AND account_calls >= 0 AND project_tokens >= 0 AND account_tokens >= 0 AND ((window_seconds IS NULL AND project_calls IS NULL AND account_calls IS NULL AND project_tokens IS NULL AND account_tokens IS NULL) OR (window_seconds IS NOT NULL AND window_seconds BETWEEN 1 AND 2147483647 AND (project_calls IS NOT NULL OR account_calls IS NOT NULL OR project_tokens IS NOT NULL OR account_tokens IS NOT NULL))))
    )""")
    op.execute("INSERT INTO dante.chat_quota_policy (revision) VALUES (1)")
    op.execute("GRANT SELECT ON dante.chat_quota_policy TO dante_runtime")
    op.execute("""ALTER TABLE dante.chat_turn
        ADD COLUMN quota_revision bigint,
        ADD COLUMN quota_at timestamp with time zone,
        ADD COLUMN quota_ceiling bigint,
        ADD COLUMN quota_tokens bigint,
        ADD COLUMN quota_tariff text,
        ADD CONSTRAINT fk_chat_turn_quota FOREIGN KEY (quota_revision) REFERENCES dante.chat_quota_policy (revision),
        ADD CONSTRAINT ck_chat_turn_quota CHECK ((quota_revision IS NULL AND quota_at IS NULL AND quota_ceiling IS NULL AND quota_tokens IS NULL AND quota_tariff IS NULL) OR (quota_revision IS NOT NULL AND quota_at IS NOT NULL AND quota_ceiling IS NOT NULL AND quota_tokens IS NOT NULL AND quota_tariff IS NOT NULL AND length(quota_tariff) BETWEEN 1 AND 128 AND isfinite(quota_at) AND quota_ceiling >= 0 AND quota_tokens > 0))""")
    op.execute(
        "CREATE INDEX ix_chat_turn_quota ON dante.chat_turn (quota_at) WHERE quota_at IS NOT NULL"
    )
    op.execute("""ALTER TABLE dante.chat_attempt
        ADD COLUMN quota_revision bigint,
        ADD COLUMN quota_at timestamp with time zone,
        ADD COLUMN quota_ceiling bigint,
        ADD COLUMN quota_tokens bigint,
        ADD CONSTRAINT fk_chat_attempt_quota FOREIGN KEY (quota_revision) REFERENCES dante.chat_quota_policy (revision),
        ADD CONSTRAINT ck_chat_attempt_quota CHECK ((quota_revision IS NULL AND quota_at IS NULL AND quota_ceiling IS NULL AND quota_tokens IS NULL) OR (quota_revision IS NOT NULL AND quota_at IS NOT NULL AND quota_ceiling IS NOT NULL AND quota_tokens IS NOT NULL AND isfinite(quota_at) AND quota_ceiling >= 0 AND quota_tokens > 0))""")
    op.execute(
        "CREATE INDEX ix_chat_attempt_quota ON dante.chat_attempt (quota_at) WHERE quota_at IS NOT NULL"
    )
    op.execute("CREATE INDEX ix_chat_turn_charged ON dante.chat_turn (turn_ref) WHERE charge > 0")


def downgrade() -> None:
    raise RuntimeError("Preserve Home quota evidence")
