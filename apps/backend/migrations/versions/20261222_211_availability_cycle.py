"""Fence incomplete materialization while preserving native checkpoint replay."""

from alembic import op

revision = "20261222_211"
down_revision = "20261222_210"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.availability_cycle (
        self_person_ref uuid NOT NULL, operation_id text NOT NULL,
        source_ref uuid NOT NULL, starts date NOT NULL, ends date NOT NULL, zone text NOT NULL,
        generation bigint NOT NULL, epoch bigint NOT NULL, membership_rev bigint NOT NULL,
        phase text NOT NULL, last_step bigint NOT NULL,
        CONSTRAINT pk_availability_cycle PRIMARY KEY (self_person_ref,operation_id),
        CONSTRAINT fk_availability_cycle_guard FOREIGN KEY (self_person_ref)
            REFERENCES dante.availability_guard(self_person_ref),
        CONSTRAINT ck_availability_cycle_bounds CHECK (
            generation > 0 AND epoch > 0 AND membership_rev > 0 AND ends > starts AND
            ((phase = 'pending' AND last_step = 1) OR (phase = 'closed' AND last_step = 2)))
    )""")
    op.execute("""CREATE UNIQUE INDEX ix_availability_cycle_pending
                  ON dante.availability_cycle(self_person_ref,source_ref) WHERE phase='pending'""")
    op.execute("""CREATE TRIGGER av_availability_cycle AFTER INSERT OR UPDATE OR DELETE
        ON dante.availability_cycle FOR EACH ROW
        EXECUTE FUNCTION dante.invalidate_availability('self_person_ref','direct')""")
    op.execute("""GRANT SELECT, INSERT, UPDATE(generation,phase,last_step)
        ON dante.availability_cycle TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Drain materialization cycles before forward retirement")
