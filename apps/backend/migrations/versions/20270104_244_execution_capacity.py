"""MIG-B. Share immediate execution capacity without enabling any deployment."""

from alembic import op

revision = "20270104_244"
down_revision = "20270103_243"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.execution_pool (
        scope uuid NOT NULL,
        revision bigint NOT NULL,
        sequence bigint NOT NULL,
        connections bigint NOT NULL,
        controls bigint NOT NULL,
        occupied_elsewhere bigint NOT NULL,
        in_flight bigint NOT NULL,
        per_owner bigint NOT NULL,
        sequence_tokens bigint NOT NULL,
        total_tokens bigint NOT NULL,
        memory bigint NOT NULL,
        CONSTRAINT pk_execution_pool PRIMARY KEY (scope),
        CONSTRAINT ck_execution_pool_state CHECK (revision > 0 AND sequence >= 0 AND controls > 0 AND occupied_elsewhere >= 0 AND connections >= controls AND connections - controls >= occupied_elsewhere AND in_flight > 0 AND per_owner > 0 AND sequence_tokens > 0 AND total_tokens >= sequence_tokens AND memory >= 0)
    )""")
    op.execute("GRANT SELECT, UPDATE (sequence) ON dante.execution_pool TO dante_runtime")
    op.execute("""CREATE TABLE dante.execution_slot (
        scope uuid NOT NULL,
        attempt uuid NOT NULL,
        permit uuid NOT NULL,
        owner_ref uuid NOT NULL,
        worker_ref uuid NOT NULL,
        revision bigint NOT NULL,
        control boolean NOT NULL,
        children bigint NOT NULL,
        tokens bigint NOT NULL,
        memory bigint NOT NULL,
        started_at timestamp with time zone NOT NULL,
        valid_until timestamp with time zone NOT NULL,
        CONSTRAINT pk_execution_slot PRIMARY KEY (scope, attempt),
        CONSTRAINT fk_execution_slot_pool FOREIGN KEY (scope) REFERENCES dante.execution_pool(scope),
        CONSTRAINT ck_execution_slot_state CHECK (revision > 0 AND children >= 0 AND tokens >= 0 AND memory >= 0 AND (NOT control OR (children = 0 AND tokens = 0 AND memory = 0)) AND isfinite(started_at) AND isfinite(valid_until) AND started_at < valid_until)
    )""")
    op.execute("GRANT SELECT, INSERT, DELETE ON dante.execution_slot TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve physical execution permits")
