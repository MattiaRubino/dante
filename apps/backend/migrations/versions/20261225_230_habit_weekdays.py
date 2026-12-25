"""Expand the habitual weekday domain without converting conversations."""

from alembic import op

revision = "20261225_230"
down_revision = "20261224_229"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.memory_habit
        DROP CONSTRAINT ck_memory_habit_value,
        ADD CONSTRAINT ck_memory_habit_value CHECK (habit IN ('wake','rise','breakfast','lunch','dinner','bedtime') AND condition IN ('usual','office','home','monday','tuesday','wednesday','thursday','friday','saturday','sunday') AND minute BETWEEN 0 AND 1439 AND generation > 0 AND semantic_version = 1 AND isfinite(saved_at) AND uuid_extract_version(entry_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(revision) IS NOT DISTINCT FROM 7)""")


def downgrade() -> None:
    raise RuntimeError("Preserve independent weekday declarations")
