"""MIG-B. Quarantine the shared Home budget before restoring paid work."""

from alembic import op

revision = "20270103_243"
down_revision = "20270102_242"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.chat_budget_control (
        scope text NOT NULL,
        generation bigint NOT NULL,
        recovery_ref uuid,
        isolated boolean NOT NULL,
        verified text,
        CONSTRAINT pk_chat_budget_control PRIMARY KEY (scope),
        CONSTRAINT ck_chat_budget_control_state CHECK (scope = 'HOME' AND ((generation = 0 AND recovery_ref IS NULL AND NOT isolated AND verified IS NULL) OR (generation > 0 AND recovery_ref IS NOT NULL AND ((isolated AND verified IS NULL) OR (NOT isolated AND verified IS NOT NULL AND length(verified) = 64 AND translate(verified, '0123456789abcdef', '') = '')))))
    )""")
    op.execute("""INSERT INTO dante.chat_budget_control (scope, generation, isolated)
        VALUES ('HOME', 0, false)""")
    op.execute("GRANT SELECT ON dante.chat_budget_control TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve shared budget recovery decisions")
