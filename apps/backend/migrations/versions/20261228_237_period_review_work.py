"""Stage bounded validation of voluntary period choices without storing their values."""

from alembic import op

revision = "20261228_237"
down_revision = "20261228_236"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.get_bind().exec_driver_sql("""
        CREATE TABLE dante.memory_period_work (
            turn_ref uuid NOT NULL,
            chat_ref uuid NOT NULL,
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            event_ref uuid NOT NULL,
            generation bigint NOT NULL,
            method integer NOT NULL,
            created_at timestamp with time zone NOT NULL,
            expires_at timestamp with time zone NOT NULL,
            due_at timestamp with time zone NOT NULL,
            attempts integer NOT NULL,
            lease_ref uuid,
            proof bytea,
            CONSTRAINT pk_memory_period_work PRIMARY KEY (turn_ref),
            CONSTRAINT fk_memory_period_work_owner FOREIGN KEY (account_ref, self_person_ref)
                REFERENCES dante.account_application_context(account_ref, self_person_ref) ON DELETE CASCADE,
            CONSTRAINT fk_memory_period_work_chat FOREIGN KEY (account_ref, chat_ref)
                REFERENCES dante.chat_conversation(account_ref, chat_ref) ON DELETE CASCADE,
            CONSTRAINT fk_memory_period_work_turn FOREIGN KEY (chat_ref, turn_ref)
                REFERENCES dante.chat_turn(chat_ref, turn_ref) ON DELETE CASCADE,
            CONSTRAINT ck_memory_period_work_state CHECK (
            generation>0 AND method=1 AND isfinite(created_at) AND isfinite(expires_at)
            AND expires_at=created_at+interval '2160 hours'
            AND due_at BETWEEN created_at AND expires_at AND attempts BETWEEN 0 AND 3
            AND ((attempts=0 AND lease_ref IS NULL AND due_at=created_at)
                 OR (attempts>0 AND lease_ref IS NOT NULL))
            AND (proof IS NULL OR (octet_length(proof)=32 AND attempts>0 AND due_at=expires_at)))
        );
        CREATE INDEX ix_memory_period_work_due ON dante.memory_period_work(due_at, created_at, turn_ref);
        CREATE INDEX ix_memory_period_work_owner ON dante.memory_period_work(account_ref, chat_ref);
        REVOKE ALL ON dante.memory_period_work FROM PUBLIC, dante_runtime;
        GRANT SELECT, INSERT, DELETE ON dante.memory_period_work TO dante_runtime;
        GRANT UPDATE (due_at, lease_ref, attempts, proof)
            ON dante.memory_period_work TO dante_runtime;
        """)


def downgrade() -> None:
    raise RuntimeError("Preserve period review leases")
