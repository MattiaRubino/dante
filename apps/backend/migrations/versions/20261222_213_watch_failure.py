"""Retain the cause of an irreversible watch failure without calendar content."""

from alembic import op

revision = "20261222_213"
down_revision = "20261222_212"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.private_watch ADD COLUMN failure text")
    op.execute("GRANT UPDATE(failure) ON dante.private_watch TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve independent watch failure evidence")
