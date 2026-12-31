"""MIG-B. Distinguish proven local non-dispatch from possible remote rejection."""

from alembic import op

revision = "20270110_250"
down_revision = "20270109_249"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Preserve all old outcomes. In particular zero charge does not imply non-dispatch.
    op.execute("""ALTER TABLE dante.chat_attempt
        DROP CONSTRAINT ck_chat_attempt_outcome,
        ADD CONSTRAINT ck_chat_attempt_outcome CHECK (
            outcome IN ('dispatching','unknown','rejected','not_sent','completed','incomplete','invalid','settled','refused','conflict')
            AND ((outcome = 'dispatching') = (finished_at IS NULL))
            AND (outcome NOT IN ('dispatching','unknown','conflict') OR charge >= reserved)
            AND (outcome <> 'rejected' OR charge = 0)
            AND (outcome <> 'not_sent' OR
                 (charge = 0 AND quota_revision IS NOT NULL AND input_tokens IS NULL
                  AND output_tokens IS NULL AND cached_tokens IS NULL
                  AND write_tokens IS NULL AND reasoning_tokens IS NULL))
        )""")


def downgrade() -> None:
    raise RuntimeError("Preserve proof of unsent Home attempts")
