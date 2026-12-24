"""Correct saved personal times without reacquiring chat or message locks."""

from alembic import op

revision = "20261224_228"
down_revision = "20261224_227"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.memory_habit_origin
        DROP CONSTRAINT fk_habit_source_value,
        ADD CONSTRAINT fk_habit_source_value
            FOREIGN KEY (account_ref, self_person_ref, entry_ref, revision)
            REFERENCES dante.memory_habit (account_ref, self_person_ref, entry_ref, revision)
            ON UPDATE CASCADE ON DELETE CASCADE""")
    op.execute("""GRANT UPDATE (revision, minute, generation, saved_at, corrected)
        ON dante.memory_habit TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve independent personal time corrections")
