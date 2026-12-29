"""Allow a governed Plan Step decision to own one private receipt."""

from alembic import op

revision = "20261229_238"
down_revision = "20261228_237"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql("""
        ALTER TABLE dante.plan_move_receipt
          ALTER COLUMN occurrence_ref DROP NOT NULL,
          ADD CONSTRAINT ck_plan_move_receipt_origin CHECK (
            (occurrence_ref IS NOT NULL AND operation_id !~ '^plan:') OR (occurrence_ref IS NULL AND operation_id = 'plan:' || proposal_ref::text AND native_operation ~ '^b12c-confirm:[0-9a-f-]{36}$' AND notice_state <> 'NONE')
          )
    """)


def downgrade() -> None:
    raise RuntimeError("Preserve governed plan receipts through forward revisions")
