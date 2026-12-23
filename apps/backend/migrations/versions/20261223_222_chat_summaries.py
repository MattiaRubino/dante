"""Explicit authorization for short cross-chat topic summaries."""

from alembic import op

revision = "20261223_222"
down_revision = "20261223_221"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.account_application_context ADD COLUMN chat_summaries boolean")
    op.execute(
        "GRANT UPDATE (chat_summaries) ON dante.account_application_context TO dante_runtime"
    )
    op.execute("ALTER TABLE dante.chat_conversation ADD COLUMN isolated boolean")
    op.execute("GRANT UPDATE (isolated) ON dante.chat_conversation TO dante_runtime")
    op.execute("""
        ALTER TABLE dante.memory_receipt DROP CONSTRAINT ck_memory_receipt_command,
        ADD CONSTRAINT ck_memory_receipt_command CHECK (
            generation>1 AND length(intent)=64 AND
            action IN ('EDIT','PAUSE','RESUME','FORGET','FORGET_ALL','WITHDRAW','SUMMARIES_ON','SUMMARIES_OFF'))
    """)


def downgrade() -> None:
    raise RuntimeError("Preserve conversation isolation and explicit account decisions")
