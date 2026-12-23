"""Keep technical presentation receipts separate from proposals and consent."""

from alembic import op

revision = "20261223_221"
down_revision = "20261223_220"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.chat_turn ADD COLUMN presentation_state text")
    op.execute("GRANT UPDATE (presentation_state) ON dante.chat_turn TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve chat presentation evidence and replay identity")
