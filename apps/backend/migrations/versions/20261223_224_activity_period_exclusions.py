"""Explicit activity exclusions share the existing owner, receipt and availability fence."""

from alembic import op

revision = "20261223_224"
down_revision = "20261223_223"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE dante.activity_preference
        DROP CONSTRAINT ck_activity_preference_value,
        ADD CONSTRAINT ck_activity_preference_value CHECK (
            (disposition='SET' AND ( (dimension='minutes' AND minutes IS NOT NULL AND minutes BETWEEN 1 AND 1440 AND period IS NULL) OR (dimension='period' AND minutes IS NULL AND period IS NOT NULL AND period IN ('morning','afternoon','evening')))) OR (disposition='MASK' AND weekly AND minutes IS NULL AND period IS NULL AND dimension IN ('minutes','period')) OR (disposition='EXCLUDE' AND NOT weekly AND minutes IS NULL AND period IS NOT NULL AND period IN ('morning','afternoon','evening','night') AND dimension='exclude_' || period AND origin='CHAT')
        )
    """)


def downgrade() -> None:
    raise RuntimeError("Cannot discard explicit activity constraints")
