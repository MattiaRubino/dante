"""Index only the private dialogue corpus eligible for branch recall."""

from alembic import op

revision = "20261223_216"
down_revision = "20261223_215"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE INDEX ix_chat_dialogue_lexical ON dante.chat_turn
        USING gin(to_tsvector('pg_catalog.simple'::regconfig, question || ' ' || answer))
        WHERE status='completed' AND model <> 'boundary'
          AND read_zone IS NULL AND timeline_action IS NULL""")


def downgrade() -> None:
    raise RuntimeError("Retire the dialogue index through a forward migration")
