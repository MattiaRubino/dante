"""Attest only new memory changes initiated by a chat turn."""

from alembic import op

revision = "20261223_220"
down_revision = "20261223_219"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Historical request keys alone cannot prove the command came from Chat.
    op.execute("""
        ALTER TABLE dante.memory_receipt ADD COLUMN chat_result text,
        ADD CONSTRAINT ck_memory_receipt_chat_result CHECK (
            chat_result IS NULL OR
            (action = 'EDIT' AND chat_result IN ('adopted','corrected')) OR
            (action = 'FORGET' AND chat_result = 'withdrawn') OR
            (action = 'PAUSE' AND chat_result = 'suspended') OR
            (action = 'RESUME' AND chat_result = 'resumed')
        )
    """)


def downgrade() -> None:
    raise RuntimeError("Preserve memory chat outcomes and their historical origin")
