"""Preserve turn identity and account for each outbound invocation separately."""

from alembic import op

revision = "20261220_204"
down_revision = "20261220_203"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE dante.chat_turn
          ADD COLUMN request_language TEXT,
          ADD COLUMN expected_head UUID,
          ADD CONSTRAINT ck_chat_turn_language CHECK (request_language IN ('it','en'))
    """)
    op.execute("GRANT UPDATE(reserved) ON dante.chat_turn TO dante_runtime")
    op.execute("""
        CREATE TABLE dante.chat_attempt (
            attempt_ref UUID NOT NULL,
            turn_ref UUID NOT NULL,
            invocation_ref UUID NOT NULL,
            ordinal INTEGER NOT NULL,
            policy TEXT NOT NULL,
            strategy TEXT NOT NULL,
            route TEXT NOT NULL,
            model TEXT NOT NULL,
            tariff TEXT NOT NULL,
            reserved BIGINT NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL,
            outcome TEXT NOT NULL,
            charge BIGINT NOT NULL,
            input_tokens INTEGER,
            output_tokens INTEGER,
            cached_tokens INTEGER,
            write_tokens INTEGER,
            reasoning_tokens INTEGER,
            finished_at TIMESTAMP WITH TIME ZONE,
            CONSTRAINT pk_chat_attempt PRIMARY KEY (attempt_ref),
            CONSTRAINT fk_chat_attempt_turn_ref_chat_turn FOREIGN KEY (turn_ref) REFERENCES dante.chat_turn(turn_ref),
            CONSTRAINT uq_chat_attempt_invocation_ref UNIQUE (invocation_ref),
            CONSTRAINT uq_chat_attempt_turn_ref_ordinal UNIQUE (turn_ref,ordinal),
            CONSTRAINT ck_chat_attempt_identity CHECK (uuid_extract_version(attempt_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(invocation_ref) IS NOT DISTINCT FROM 7 AND ordinal IN (1,2) AND length(route) = 64),
            CONSTRAINT ck_chat_attempt_accounting CHECK (reserved >= 0 AND charge >= 0 AND input_tokens >= 0 AND output_tokens >= 0 AND cached_tokens >= 0 AND write_tokens >= 0 AND reasoning_tokens >= 0 AND reasoning_tokens <= output_tokens AND cached_tokens + write_tokens <= input_tokens),
            CONSTRAINT ck_chat_attempt_outcome CHECK (outcome IN ('dispatching','unknown','rejected','completed','incomplete','invalid','refused','conflict') AND ((outcome = 'dispatching') = (finished_at IS NULL)) AND (outcome NOT IN ('dispatching','unknown','conflict') OR charge >= reserved) AND (outcome <> 'rejected' OR charge = 0))
        )
    """)
    op.execute(
        "GRANT SELECT, INSERT, UPDATE(outcome,charge,input_tokens,output_tokens,cached_tokens,write_tokens,reasoning_tokens,finished_at) ON dante.chat_attempt TO dante_runtime"
    )


def downgrade() -> None:
    raise RuntimeError("Attempt receipts require a forward migration")
