"""Type preference subjects without synthesizing activity intentions."""

from alembic import op

revision = "20261226_233"
down_revision = "20261226_232"
branch_labels = None
depends_on = None


def upgrade() -> None:
    db = op.get_bind()
    db.exec_driver_sql("""
        ALTER TABLE dante.activity_preference
          ALTER COLUMN target_ref DROP NOT NULL,
          ADD COLUMN routine_ref uuid,
          ADD COLUMN event_ref uuid
    """)
    for kind, table in (("routine", "routine_intention"), ("event", "event_expectation")):
        db.exec_driver_sql(
            f"CREATE UNIQUE INDEX uq_{table}_preference_owner "
            f"ON dante.{table} ({kind}_ref, self_person_ref)"
        )
        db.exec_driver_sql(f"""
            ALTER TABLE dante.activity_preference
            ADD CONSTRAINT fk_preference_{kind} FOREIGN KEY ({kind}_ref, self_person_ref)
            REFERENCES dante.{table} ({kind}_ref, self_person_ref) ON DELETE CASCADE
        """)
        db.exec_driver_sql(f"""
            CREATE UNIQUE INDEX uq_preference_{kind}_generation ON dante.activity_preference
                (account_ref, self_person_ref, {kind}_ref, weekly, dimension, generation)
                WHERE {kind}_ref IS NOT NULL
        """)
    db.exec_driver_sql("""
        ALTER TABLE dante.activity_preference ADD CONSTRAINT ck_activity_preference_subject
        CHECK (num_nonnulls(target_ref, routine_ref, event_ref) = 1
               AND (target_ref IS NOT NULL OR disposition <> 'EXCLUDE'))
    """)


def downgrade() -> None:
    raise RuntimeError("Preserve independent personal preference subjects")
