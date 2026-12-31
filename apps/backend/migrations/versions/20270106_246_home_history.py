"""MIG-B. Bound trailing-window reads across the pre-quota history."""

from alembic import op

revision = "20270106_246"
down_revision = "20270105_245"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX ix_chat_turn_quota_history ON dante.chat_turn (created_at) "
        "WHERE quota_at IS NULL AND charge > 0"
    )
    op.execute(
        "CREATE INDEX ix_chat_attempt_quota_history ON dante.chat_attempt (created_at) "
        "WHERE quota_at IS NULL"
    )


def downgrade() -> None:
    raise RuntimeError("Preserve historical Home quota access paths")
