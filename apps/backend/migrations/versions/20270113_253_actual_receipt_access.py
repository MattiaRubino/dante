"""Remove the migration login's direct read of private Actual receipts."""

from alembic import op

revision = "20270113_253"
down_revision = "20270112_252"
branch_labels = None
depends_on = None


def upgrade() -> None:
    db = op.get_bind()
    db.exec_driver_sql(
        "REVOKE SELECT ON TABLE dante.actual_realization_operation FROM dante_migrator"
    )
    # A grant from another source must not silently survive this transition.
    db.exec_driver_sql("""
        DO $check$
        BEGIN
            IF pg_catalog.has_any_column_privilege(
                'dante_migrator', 'dante.actual_realization_operation', 'SELECT'
            ) THEN
                RAISE EXCEPTION 'Unexpected migrator access to Actual receipts';
            END IF;
        END
        $check$
    """)


def downgrade() -> None:
    raise RuntimeError("Do not restore direct access to private Actual receipts")
