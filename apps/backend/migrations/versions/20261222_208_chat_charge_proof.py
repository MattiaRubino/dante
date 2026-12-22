"""Terminal monetary receipts never imply a verified answer."""

from alembic import op

revision = "20261222_208"
down_revision = "20261222_207"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.chat_charge_proof (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            attempt_ref uuid NOT NULL,
            ordinal bigint NOT NULL,
            previous bigint,
            identity text NOT NULL,
            kind text NOT NULL,
            amount bigint NOT NULL,
            confirmed bigint NOT NULL,
            held bigint NOT NULL,
            recorded_at timestamp with time zone NOT NULL,
            CONSTRAINT pk_chat_charge_proof PRIMARY KEY (account_ref, self_person_ref, attempt_ref, ordinal),
            CONSTRAINT uq_chat_charge_proof_identity UNIQUE (account_ref, self_person_ref, identity),
            CONSTRAINT uq_chat_charge_proof_position UNIQUE (attempt_ref, ordinal),
            CONSTRAINT fk_chat_charge_proof_context FOREIGN KEY (account_ref, self_person_ref) REFERENCES dante.account_application_context (account_ref, self_person_ref),
            CONSTRAINT fk_chat_charge_proof_previous FOREIGN KEY (account_ref, self_person_ref, attempt_ref, previous) REFERENCES dante.chat_charge_proof (account_ref, self_person_ref, attempt_ref, ordinal),
            CONSTRAINT fk_chat_charge_proof_attempt FOREIGN KEY (attempt_ref) REFERENCES dante.chat_attempt (attempt_ref),
            CONSTRAINT ck_chat_charge_proof_sequence CHECK (ordinal > 0 AND ((ordinal = 1 AND previous IS NULL) OR (ordinal > 1 AND previous IS NOT NULL AND previous = ordinal - 1))),
            CONSTRAINT ck_chat_charge_proof_proof CHECK (kind IN ('partial','final','substitute','increment') AND (ordinal > 1 OR kind IN ('partial','final')) AND length(identity) = 64 AND translate(identity, '0123456789abcdef', '') = ''),
            CONSTRAINT ck_chat_charge_proof_balance CHECK (amount >= 0 AND confirmed >= 0 AND held >= confirmed AND (kind = 'increment' OR amount = confirmed) AND (kind = 'partial' OR held = confirmed))
        )""")
    op.execute("""GRANT SELECT ON dante.chat_charge_proof TO dante_runtime""")
    op.execute("""GRANT INSERT ON dante.chat_charge_proof TO dante_runtime""")
    op.execute("ALTER TABLE dante.chat_attempt DROP CONSTRAINT ck_chat_attempt_outcome")
    op.execute(
        """ALTER TABLE dante.chat_attempt ADD CONSTRAINT ck_chat_attempt_outcome CHECK (outcome IN ('dispatching','unknown','rejected','completed','incomplete','invalid','settled','refused','conflict') AND ((outcome = 'dispatching') = (finished_at IS NULL)) AND (outcome NOT IN ('dispatching','unknown','conflict') OR charge >= reserved) AND (outcome <> 'rejected' OR charge = 0)) NOT VALID"""
    )
    op.execute("ALTER TABLE dante.chat_attempt VALIDATE CONSTRAINT ck_chat_attempt_outcome")


def downgrade() -> None:
    raise RuntimeError("Charge movements require a forward migration")
