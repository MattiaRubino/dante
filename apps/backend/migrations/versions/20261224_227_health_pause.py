"""Separate authorization to retain from active use. Older readers see pause as denial."""

from alembic import op

revision = "20261224_227"
down_revision = "20261224_226"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE dante.memory_health_permission ADD COLUMN decision text")
    op.execute("""UPDATE dante.memory_health_permission
        SET decision = CASE WHEN granted THEN 'grant' ELSE 'revoke' END""")
    op.execute("""ALTER TABLE dante.memory_health_permission
        ALTER COLUMN decision SET NOT NULL,
        ADD CONSTRAINT ck_memory_health_permission_decision CHECK ((decision IN ('grant','resume') AND granted) OR (decision IN ('pause','revoke') AND NOT granted))""")
    op.execute("GRANT UPDATE(decision) ON dante.memory_health_permission TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve independent health pauses")
