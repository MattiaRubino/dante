"""First opening of the single private card. Published evidence stays immutable."""

from alembic import op

revision = "20261222_214"
down_revision = "20261222_213"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.private_watch ADD COLUMN opened_at timestamptz")
    op.execute("GRANT UPDATE(opened_at) ON dante.private_watch TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve private notification opening evidence")
