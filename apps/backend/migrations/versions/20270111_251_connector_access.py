"""MIG-B. Separate per-connection access coordination from mirror and effect lifecycles."""

from alembic import op

revision = "20270111_251"
down_revision = "20270110_250"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.connector_record
        DROP CONSTRAINT ck_connector_record_kind,
        ADD CONSTRAINT ck_connector_record_kind CHECK (
            (kind IN ('MIRROR','ACCESS') AND entry_ref = connection_ref)
            OR (kind = 'EFFECT' AND entry_ref <> connection_ref)
        )""")


def downgrade() -> None:
    raise RuntimeError("Preserve connector access decisions")
