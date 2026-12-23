"""Separate owner decision for source-dependent declarations."""

from alembic import op

revision = "20261223_223"
down_revision = "20261223_222"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.account_application_context ADD COLUMN declaration_control text")
    op.execute(
        "GRANT UPDATE (declaration_control) ON dante.account_application_context TO dante_runtime"
    )
    op.execute("""
        ALTER TABLE dante.memory_receipt DROP CONSTRAINT ck_memory_receipt_command,
        ADD CONSTRAINT ck_memory_receipt_command CHECK (
            generation>1 AND length(intent)=64 AND
            action IN ('EDIT','PAUSE','RESUME','FORGET','FORGET_ALL','WITHDRAW','SUMMARIES_ON','SUMMARIES_OFF','DECLARATION','SOURCE'))
    """)


def downgrade() -> None:
    raise RuntimeError("Preserve owner exclusions and source withdrawal decisions")
