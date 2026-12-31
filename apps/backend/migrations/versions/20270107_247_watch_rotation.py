"""MIG-B. Bound private watch rotation without granting permission to run."""

from alembic import op

revision = "20270107_247"
down_revision = "20270106_246"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.execution_slot
        ADD COLUMN watch_service_us bigint,
        ADD CONSTRAINT ck_execution_slot_watch_cost CHECK (watch_service_us IS NULL OR (watch_service_us >= 0 AND NOT control AND children = 0 AND tokens = 0 AND memory = 0))""")
    op.execute("""CREATE TABLE dante.watch_rotation (
        scope uuid NOT NULL,
        owner_ref uuid NOT NULL,
        revision bigint NOT NULL,
        ticket bigint NOT NULL,
        credit bigint NOT NULL,
        expires_at timestamp with time zone NOT NULL,
        person_ref uuid,
        watch_ref uuid,
        attempt uuid,
        CONSTRAINT pk_watch_rotation PRIMARY KEY (scope, owner_ref),
        CONSTRAINT fk_watch_rotation_pool FOREIGN KEY (scope) REFERENCES dante.execution_pool(scope),
        CONSTRAINT ck_watch_rotation_state CHECK (revision > 0 AND ticket > 0 AND credit BETWEEN -1000000 AND 1000000 AND isfinite(expires_at) AND ((person_ref IS NULL AND watch_ref IS NULL AND attempt IS NULL) OR (person_ref IS NOT NULL AND watch_ref IS NOT NULL AND attempt IS NOT NULL)))
    )""")
    op.execute("""GRANT SELECT, INSERT, DELETE,
        UPDATE (revision, ticket, credit, expires_at, person_ref, watch_ref, attempt)
        ON dante.watch_rotation TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Preserve watch rotation and outstanding execution permits")
