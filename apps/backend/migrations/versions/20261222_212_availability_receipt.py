"""Optional H05 turn receipt. Existing dialogue never creates a watch."""

from alembic import op

revision = "20261222_212"
down_revision = "20261222_211"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.chat_turn ADD COLUMN availability_receipt text")
    op.execute("GRANT UPDATE(availability_receipt) ON dante.chat_turn TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve historical availability receipts and forward readers")
