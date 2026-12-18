"""Account presentation preferences and column-scoped timezone changes."""

from alembic import op

revision = "20261218_202"
down_revision = "20261218_201"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE dante.account_application_context
            ADD COLUMN ui_locale text,
            ADD COLUMN date_style text,
            ADD COLUMN hour_cycle text,
            ADD COLUMN preferences_revision integer,
            ADD CONSTRAINT ck_account_application_context_preferences
            CHECK ((ui_locale IS NULL OR ui_locale IN ('it','en')) AND (date_style IS NULL OR date_style IN ('long','dmy','mdy','iso')) AND (hour_cycle IS NULL OR hour_cycle IN ('h12','h23')) AND (preferences_revision IS NULL OR preferences_revision>0))
    """)
    op.execute("""
        GRANT UPDATE (date_style, fixed_zone_id, hour_cycle, preferences_revision, timezone_mode, ui_locale)
        ON dante.account_application_context TO dante_runtime
    """)


def downgrade() -> None:
    raise RuntimeError("Account preferences require a forward migration")
