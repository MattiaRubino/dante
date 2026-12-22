"""Private local work, server epochs and receipts. No ingress is active on upgrade."""

from alembic import op

revision = "20261222_207"
down_revision = "20261222_206"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE dante.watch_epoch (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            epoch bigint NOT NULL,
            history_ref uuid NOT NULL,
            generation bigint NOT NULL,
            state text NOT NULL,
            opens_at timestamp with time zone NOT NULL,
            ends_at timestamp with time zone NOT NULL,
            format_version bigint NOT NULL,
            guard bigint NOT NULL,
            CONSTRAINT pk_watch_epoch PRIMARY KEY (account_ref, self_person_ref, epoch),
            CONSTRAINT fk_watch_epoch_context FOREIGN KEY (account_ref, self_person_ref) REFERENCES dante.account_application_context (account_ref, self_person_ref),
            CONSTRAINT ck_watch_epoch_uuidv7 CHECK (uuid_extract_version(history_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_watch_epoch_bounds CHECK (epoch > 0 AND generation > 0 AND format_version > 0 AND ends_at > opens_at AND guard = 1),
            CONSTRAINT ck_watch_epoch_state CHECK (state IN ('OPEN','DRAINING','ISOLATED'))
        )""")
    op.execute(
        """CREATE UNIQUE INDEX ix_watch_epoch_issuer ON dante.watch_epoch (account_ref, self_person_ref) WHERE state = 'OPEN'"""
    )
    op.execute("""GRANT SELECT ON dante.watch_epoch TO dante_runtime""")
    op.execute("""GRANT UPDATE(guard) ON dante.watch_epoch TO dante_runtime""")
    op.execute("""CREATE TABLE dante.watch_command (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            envelope_ref uuid NOT NULL,
            epoch bigint NOT NULL,
            kind text NOT NULL,
            request_ref uuid NOT NULL,
            clause_ref uuid NOT NULL,
            turn_ref uuid NOT NULL,
            intent text NOT NULL,
            issued_at timestamp with time zone NOT NULL,
            expires_at timestamp with time zone NOT NULL,
            CONSTRAINT pk_watch_command PRIMARY KEY (account_ref, self_person_ref, envelope_ref),
            CONSTRAINT uq_watch_command_key UNIQUE (account_ref, self_person_ref, kind, request_ref, clause_ref),
            CONSTRAINT uq_watch_command_origin UNIQUE (account_ref, self_person_ref, turn_ref, kind, clause_ref),
            CONSTRAINT uq_watch_command_epoch UNIQUE (account_ref, self_person_ref, epoch, envelope_ref),
            CONSTRAINT fk_watch_command_epoch FOREIGN KEY (account_ref, self_person_ref, epoch) REFERENCES dante.watch_epoch (account_ref, self_person_ref, epoch),
            CONSTRAINT fk_watch_command_turn FOREIGN KEY (turn_ref) REFERENCES dante.chat_turn (turn_ref),
            CONSTRAINT ck_watch_command_uuidv7 CHECK (uuid_extract_version(envelope_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_watch_command_kind CHECK (kind IN ('CREATE','STOP','REVISE')),
            CONSTRAINT ck_watch_command_intent CHECK (length(intent) = 64 AND translate(intent, '0123456789abcdef', '') = '' AND expires_at > issued_at)
        )""")
    op.execute(
        """CREATE INDEX ix_watch_command_turn ON dante.watch_command (turn_ref, account_ref)"""
    )
    op.execute("""GRANT SELECT ON dante.watch_command TO dante_runtime""")
    op.execute("""GRANT INSERT ON dante.watch_command TO dante_runtime""")
    op.execute("""CREATE TABLE dante.private_watch (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            watch_ref uuid NOT NULL,
            epoch bigint NOT NULL,
            envelope_ref uuid NOT NULL,
            revision bigint NOT NULL,
            state text NOT NULL,
            starts_at timestamp with time zone NOT NULL,
            ends_at timestamp with time zone NOT NULL,
            duration_seconds bigint NOT NULL,
            zone text NOT NULL,
            anchor_at timestamp with time zone NOT NULL,
            cadence_seconds bigint NOT NULL,
            deadline timestamp with time zone NOT NULL,
            node_limit bigint NOT NULL,
            unit_limit bigint NOT NULL,
            exam_limit bigint NOT NULL,
            nodes bigint NOT NULL,
            units bigint NOT NULL,
            exams bigint NOT NULL,
            CONSTRAINT pk_private_watch PRIMARY KEY (account_ref, self_person_ref, watch_ref),
            CONSTRAINT uq_private_watch_admission UNIQUE (account_ref, self_person_ref, envelope_ref),
            CONSTRAINT fk_private_watch_command FOREIGN KEY (account_ref, self_person_ref, epoch, envelope_ref) REFERENCES dante.watch_command (account_ref, self_person_ref, epoch, envelope_ref),
            CONSTRAINT ck_private_watch_uuidv7 CHECK (uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(envelope_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_private_watch_state CHECK (revision > 0 AND state IN ('ACTIVE','STOPPED','REVOKED','EXPIRED','FAILED','PUBLISHED')),
            CONSTRAINT ck_private_watch_bounds CHECK (anchor_at < deadline AND deadline <= starts_at AND starts_at < ends_at AND duration_seconds > 0 AND duration_seconds <= extract(epoch from (ends_at - starts_at)) AND cadence_seconds > 0 AND char_length(zone) BETWEEN 1 AND 255),
            CONSTRAINT ck_private_watch_budget CHECK (nodes BETWEEN 0 AND node_limit AND units BETWEEN 0 AND unit_limit AND exams BETWEEN nodes AND exam_limit AND node_limit > 0 AND unit_limit > 0 AND exam_limit > 0)
        )""")
    op.execute(
        """CREATE INDEX ix_private_watch_inventory ON dante.private_watch (account_ref, self_person_ref, state, anchor_at, watch_ref)"""
    )
    op.execute("""GRANT SELECT ON dante.private_watch TO dante_runtime""")
    op.execute("""GRANT INSERT ON dante.private_watch TO dante_runtime""")
    op.execute(
        """GRANT UPDATE(revision, state, deadline, nodes, units, exams) ON dante.private_watch TO dante_runtime"""
    )
    op.execute("""CREATE TABLE dante.watch_revision (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            watch_ref uuid NOT NULL,
            revision bigint NOT NULL,
            envelope_ref uuid NOT NULL,
            decision text NOT NULL,
            recorded_at timestamp with time zone NOT NULL,
            deadline timestamp with time zone NOT NULL,
            CONSTRAINT pk_watch_revision PRIMARY KEY (account_ref, self_person_ref, watch_ref, revision),
            CONSTRAINT uq_watch_revision_command UNIQUE (account_ref, self_person_ref, envelope_ref),
            CONSTRAINT fk_watch_revision_watch FOREIGN KEY (account_ref, self_person_ref, watch_ref) REFERENCES dante.private_watch (account_ref, self_person_ref, watch_ref),
            CONSTRAINT fk_watch_revision_command FOREIGN KEY (account_ref, self_person_ref, envelope_ref) REFERENCES dante.watch_command (account_ref, self_person_ref, envelope_ref),
            CONSTRAINT ck_watch_revision_uuidv7 CHECK (uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(envelope_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_watch_revision_decision CHECK ((revision = 1 AND decision = 'ACCEPTED') OR (revision > 1 AND decision IN ('REVISED','STOPPED')))
        )""")
    op.execute("""GRANT SELECT ON dante.watch_revision TO dante_runtime""")
    op.execute("""GRANT INSERT ON dante.watch_revision TO dante_runtime""")
    op.execute("""CREATE TABLE dante.watch_check (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            watch_ref uuid NOT NULL,
            check_ref uuid NOT NULL,
            revision bigint NOT NULL,
            slot bigint NOT NULL,
            due_at timestamp with time zone NOT NULL,
            units bigint NOT NULL,
            state text NOT NULL,
            generation bigint NOT NULL,
            worker_ref uuid,
            lease_until timestamp with time zone,
            observed_at timestamp with time zone,
            missed_through bigint,
            CONSTRAINT pk_watch_check PRIMARY KEY (account_ref, self_person_ref, watch_ref, check_ref),
            CONSTRAINT uq_watch_check_occasion UNIQUE (account_ref, self_person_ref, watch_ref, revision, slot),
            CONSTRAINT fk_watch_check_revision FOREIGN KEY (account_ref, self_person_ref, watch_ref, revision) REFERENCES dante.watch_revision (account_ref, self_person_ref, watch_ref, revision),
            CONSTRAINT ck_watch_check_uuidv7 CHECK (uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(check_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_watch_check_bounds CHECK (slot > 0 AND units > 0 AND generation >= 0 AND revision > 0),
            CONSTRAINT ck_watch_check_state CHECK (state IN ('DUE','HELD','CANCELLED','GAP','NO_WINDOW','UNKNOWN','WINDOW')),
            CONSTRAINT ck_watch_check_lease CHECK ((state = 'HELD') = (worker_ref IS NOT NULL) AND (worker_ref IS NULL) = (lease_until IS NULL) AND (lease_until IS NULL OR (generation > 0 AND lease_until > due_at))),
            CONSTRAINT ck_watch_check_proof CHECK ((observed_at IS NOT NULL) = (state IN ('WINDOW','NO_WINDOW','UNKNOWN')) AND (observed_at IS NULL OR observed_at >= due_at) AND (state = 'GAP') = (missed_through IS NOT NULL) AND (missed_through IS NULL OR missed_through >= slot))
        )""")
    op.execute(
        """CREATE INDEX ix_watch_check_due ON dante.watch_check (due_at, check_ref) WHERE state = 'DUE'"""
    )
    op.execute(
        """CREATE INDEX ix_watch_check_expiry ON dante.watch_check (lease_until, check_ref) WHERE state = 'HELD'"""
    )
    op.execute("""GRANT SELECT ON dante.watch_check TO dante_runtime""")
    op.execute("""GRANT INSERT ON dante.watch_check TO dante_runtime""")
    op.execute(
        """GRANT UPDATE(state, generation, worker_ref, lease_until, observed_at, missed_through) ON dante.watch_check TO dante_runtime"""
    )
    op.execute("""CREATE TABLE dante.watch_consumption (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            watch_ref uuid NOT NULL,
            cause_ref uuid NOT NULL,
            revision bigint NOT NULL,
            slot bigint NOT NULL,
            units bigint NOT NULL,
            decision text NOT NULL,
            check_ref uuid,
            CONSTRAINT pk_watch_consumption PRIMARY KEY (account_ref, self_person_ref, watch_ref, cause_ref),
            CONSTRAINT fk_watch_consumption_revision FOREIGN KEY (account_ref, self_person_ref, watch_ref, revision) REFERENCES dante.watch_revision (account_ref, self_person_ref, watch_ref, revision),
            CONSTRAINT fk_watch_consumption_check FOREIGN KEY (account_ref, self_person_ref, watch_ref, check_ref) REFERENCES dante.watch_check (account_ref, self_person_ref, watch_ref, check_ref),
            CONSTRAINT ck_watch_consumption_uuidv7 CHECK (uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_watch_consumption_decision CHECK (slot > 0 AND units > 0 AND decision IN ('RESERVED','LINKED','LIMIT') AND (check_ref IS NULL) = (decision = 'LIMIT'))
        )""")
    op.execute("""GRANT SELECT ON dante.watch_consumption TO dante_runtime""")
    op.execute("""GRANT INSERT ON dante.watch_consumption TO dante_runtime""")
    op.execute("""CREATE TABLE dante.watch_publication (
            account_ref uuid NOT NULL,
            self_person_ref uuid NOT NULL,
            watch_ref uuid NOT NULL,
            check_ref uuid NOT NULL,
            card_ref uuid NOT NULL,
            window_start timestamp with time zone NOT NULL,
            window_end timestamp with time zone NOT NULL,
            decided_at timestamp with time zone NOT NULL,
            CONSTRAINT pk_watch_publication PRIMARY KEY (account_ref, self_person_ref, watch_ref),
            CONSTRAINT uq_watch_publication_card UNIQUE (account_ref, self_person_ref, card_ref),
            CONSTRAINT fk_watch_publication_check FOREIGN KEY (account_ref, self_person_ref, watch_ref, check_ref) REFERENCES dante.watch_check (account_ref, self_person_ref, watch_ref, check_ref),
            CONSTRAINT ck_watch_publication_uuidv7 CHECK (uuid_extract_version(watch_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(check_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(card_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_watch_publication_bounds CHECK (window_start < window_end AND decided_at < window_start)
        )""")
    op.execute("""GRANT SELECT ON dante.watch_publication TO dante_runtime""")
    op.execute("""GRANT INSERT ON dante.watch_publication TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Durable watch receipts require a forward migration")
