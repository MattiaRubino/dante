"""MIG-B. Bind native future checks without taking physical slots."""

from alembic import op

revision = "20270108_248"
down_revision = "20270107_247"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.private_watch
        ADD COLUMN execution_scope uuid,
        ADD COLUMN execution_revision bigint,
        ADD COLUMN reserved_us bigint,
        ADD CONSTRAINT fk_private_watch_pool FOREIGN KEY (execution_scope) REFERENCES dante.execution_pool(scope),
        ADD CONSTRAINT ck_private_watch_calendar CHECK ((execution_scope IS NULL AND execution_revision IS NULL AND reserved_us IS NULL) OR (execution_scope IS NOT NULL AND execution_revision IS NOT NULL AND execution_revision > 0 AND reserved_us IS NOT NULL AND reserved_us > 0 AND reserved_us <= cadence_seconds::numeric * 1000000 AND isfinite(anchor_at) AND isfinite(deadline)))""")
    op.execute("""CREATE INDEX ix_private_watch_calendar
        ON dante.private_watch (execution_scope, state, deadline)
        WHERE execution_scope IS NOT NULL""")


def downgrade() -> None:
    raise RuntimeError("Preserve private watch capacity commitments")
