"""Allow one direct turn to explain multiple independently mutable times."""

from alembic import op

revision = "20261228_236"
down_revision = "20261227_235"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.memory_habit_origin
                  DROP CONSTRAINT uq_memory_habit_source""")
    op.execute("""CREATE INDEX ix_memory_habit_source
                  ON dante.memory_habit_origin(account_ref,chat_ref,turn_ref)""")


def downgrade() -> None:
    raise RuntimeError("Preserve shared habit origins")
