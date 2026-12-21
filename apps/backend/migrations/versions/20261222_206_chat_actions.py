"""Private, server-generated proposals and verified receipts on the active chat branch."""

from alembic import op

revision = "20261222_206"
down_revision = "20261221_205"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.chat_turn ADD COLUMN timeline_action text")
    op.execute("GRANT UPDATE(timeline_action) ON dante.chat_turn TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Timeline actions require a forward migration")
