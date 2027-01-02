"""Create the personal world catalog without granting application access."""

from alembic import op

revision = "20270114_254"
down_revision = "20270113_253"
branch_labels = None
depends_on = None


def upgrade() -> None:
    db = op.get_bind()
    db.exec_driver_sql(r"""
        CREATE TABLE dante.world (
            account_ref uuid NOT NULL,
                self_person_ref uuid NOT NULL,
                world_ref uuid NOT NULL,
                name text NOT NULL,
                search_key text NOT NULL,
                icon_key text NOT NULL,
                color_key text NOT NULL,
                revision bigint NOT NULL,
                initial_page_ref uuid NOT NULL,
                created_at timestamp with time zone NOT NULL,
                changed_at timestamp with time zone NOT NULL,
                CONSTRAINT pk_world PRIMARY KEY (account_ref, self_person_ref, world_ref),
                CONSTRAINT fk_world_context FOREIGN KEY (account_ref, self_person_ref)
                REFERENCES dante.account_application_context (account_ref, self_person_ref),
                CONSTRAINT ck_world_ref CHECK (uuid_extract_version(world_ref) IS NOT DISTINCT FROM 7),
                CONSTRAINT ck_world_name CHECK (char_length(name) BETWEEN 1 AND 60 AND name IS NFC NORMALIZED AND name !~ '[\x01-\x1f\x7f-\x9f\u2028\u2029]' AND name !~ '^[[:space:]\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000\ufeff]|[[:space:]\u00a0\u1680\u2000-\u200a\u202f\u205f\u3000\ufeff]$'),
                CONSTRAINT ck_world_search_key CHECK (search_key ~ '[^[:space:]]'),
                CONSTRAINT ck_world_icon CHECK (icon_key IN ('run', 'book-2', 'music', 'plane', 'plant-2', 'heart', 'camera', 'coin', 'bike', 'mountain', 'brush', 'language', 'dumbbell', 'code', 'school', 'paw', 'briefcase', 'world', 'compass', 'rocket', 'tools-kitchen-2', 'leaf', 'home', 'target')),
                CONSTRAINT ck_world_color CHECK (color_key IN ('#57e0d2', '#ad99ff', '#ff8eb9', '#79baff', '#a3e381', '#ffd07c', '#ff9557', '#7ce0ff', '#ed93ff', '#f87e7c')),
                CONSTRAINT ck_world_revision CHECK (revision BETWEEN 1 AND 9007199254740991),
                CONSTRAINT ck_world_time CHECK (isfinite(created_at) AND isfinite(changed_at) AND created_at <= changed_at)
        )
    """)
    db.exec_driver_sql("""
        CREATE INDEX ix_world_created ON dante.world (account_ref, self_person_ref, created_at, world_ref)
    """)
    db.exec_driver_sql("""
        CREATE TABLE dante.world_page (
            account_ref uuid NOT NULL,
                self_person_ref uuid NOT NULL,
                world_ref uuid NOT NULL,
                page_ref uuid NOT NULL,
                page_position integer NOT NULL,
                format_version integer NOT NULL,
                CONSTRAINT pk_world_page PRIMARY KEY (account_ref, self_person_ref, world_ref, page_ref),
                CONSTRAINT uq_world_page_position UNIQUE (account_ref, self_person_ref, world_ref, page_position),
                CONSTRAINT fk_world_page_world FOREIGN KEY (account_ref, self_person_ref, world_ref)
                REFERENCES dante.world (account_ref, self_person_ref, world_ref),
                CONSTRAINT ck_world_page_ref CHECK (uuid_extract_version(page_ref) IS NOT DISTINCT FROM 7),
                CONSTRAINT ck_world_page_position CHECK (page_position >= 0),
                CONSTRAINT ck_world_page_format CHECK (format_version > 0)
        )
    """)
    # Resolve the cycle only after both tables exist. Check the first page at commit.
    db.exec_driver_sql("""
        ALTER TABLE dante.world ADD CONSTRAINT fk_world_initial_page FOREIGN KEY (account_ref, self_person_ref, world_ref, initial_page_ref)
            REFERENCES dante.world_page (account_ref, self_person_ref, world_ref, page_ref) DEFERRABLE INITIALLY DEFERRED
    """)
    db.exec_driver_sql("""
        CREATE TABLE dante.world_personal_state (
            account_ref uuid NOT NULL,
                self_person_ref uuid NOT NULL,
                world_ref uuid NOT NULL,
                favorite boolean NOT NULL,
                favorite_revision bigint NOT NULL,
                last_opened_at timestamp with time zone,
                CONSTRAINT pk_world_personal_state PRIMARY KEY (account_ref, self_person_ref, world_ref),
                CONSTRAINT fk_world_personal_state_world FOREIGN KEY (account_ref, self_person_ref, world_ref)
                REFERENCES dante.world (account_ref, self_person_ref, world_ref),
                CONSTRAINT ck_world_personal_state_revision CHECK (favorite_revision BETWEEN 1 AND 9007199254740991),
                CONSTRAINT ck_world_personal_state_opened CHECK (last_opened_at IS NULL OR isfinite(last_opened_at))
        )
    """)
    db.exec_driver_sql("""
        CREATE INDEX ix_world_personal_state_opened ON dante.world_personal_state (account_ref, self_person_ref, last_opened_at, world_ref)
    """)
    db.exec_driver_sql("""
        CREATE TABLE dante.world_catalog_generation (
            account_ref uuid NOT NULL,
                self_person_ref uuid NOT NULL,
                generation bigint NOT NULL,
                CONSTRAINT pk_world_catalog_generation PRIMARY KEY (account_ref, self_person_ref),
                CONSTRAINT fk_world_catalog_generation_context FOREIGN KEY (account_ref, self_person_ref)
                REFERENCES dante.account_application_context (account_ref, self_person_ref),
                CONSTRAINT ck_world_catalog_generation_generation CHECK (generation > 0)
        )
    """)
    db.exec_driver_sql("""
        CREATE TABLE dante.world_operation (
            account_ref uuid NOT NULL,
                self_person_ref uuid NOT NULL,
                world_ref uuid NOT NULL,
                operation_id uuid NOT NULL,
                command text NOT NULL,
                fingerprint bytea NOT NULL,
                outcome text NOT NULL,
                result_revision bigint,
                first_page_ref uuid,
                favorite boolean,
                opened_at timestamp with time zone,
                created_at timestamp with time zone NOT NULL,
                replay_until timestamp with time zone NOT NULL,
                expires_at timestamp with time zone NOT NULL,
                CONSTRAINT pk_world_operation PRIMARY KEY (account_ref, self_person_ref, operation_id),
                CONSTRAINT fk_world_operation_context FOREIGN KEY (account_ref, self_person_ref)
                REFERENCES dante.account_application_context (account_ref, self_person_ref),
                CONSTRAINT ck_world_operation_ids CHECK (uuid_extract_version(operation_id) IS NOT DISTINCT FROM 4 AND uuid_extract_version(world_ref) IS NOT DISTINCT FROM 7),
                CONSTRAINT ck_world_operation_digest CHECK (octet_length(fingerprint) = 32),
                CONSTRAINT ck_world_operation_window CHECK (isfinite(created_at) AND isfinite(expires_at) AND expires_at > created_at AND created_at < replay_until AND replay_until <= expires_at),
                CONSTRAINT ck_world_operation_result CHECK ((result_revision IS NULL OR result_revision BETWEEN 1 AND 9007199254740991) AND
            (first_page_ref IS NULL OR uuid_extract_version(first_page_ref) IS NOT DISTINCT FROM 7) AND
            (opened_at IS NULL OR isfinite(opened_at)) AND
            ((command = 'W03' AND outcome = 'created' AND result_revision = 1 AND result_revision IS NOT NULL AND first_page_ref IS NOT NULL AND favorite IS NULL AND opened_at IS NULL)
            OR (command = 'W04' AND outcome IN ('updated','unchanged') AND result_revision IS NOT NULL AND first_page_ref IS NULL AND favorite IS NULL AND opened_at IS NULL)
            OR (command = 'W06' AND outcome = 'removed' AND result_revision IS NULL AND first_page_ref IS NULL AND favorite IS NULL AND opened_at IS NULL)
            OR (command = 'W07' AND outcome IN ('updated','unchanged') AND result_revision IS NOT NULL AND first_page_ref IS NULL AND favorite IS NOT NULL AND opened_at IS NULL)
            OR (command = 'W08' AND outcome = 'opened' AND result_revision IS NULL AND first_page_ref IS NULL AND favorite IS NULL AND opened_at IS NOT NULL)))
        )
    """)
    db.exec_driver_sql("""
        CREATE INDEX ix_world_operation_expiry ON dante.world_operation (expires_at)
    """)
    db.exec_driver_sql("""
        CREATE TABLE dante.world_removal_preview (
            account_ref uuid NOT NULL,
                self_person_ref uuid NOT NULL,
                world_ref uuid NOT NULL,
                preview_ref uuid NOT NULL,
                operation_id uuid NOT NULL,
                expected_revision bigint NOT NULL,
                impact_fingerprint bytea NOT NULL,
                created_at timestamp with time zone NOT NULL,
                expires_at timestamp with time zone NOT NULL,
                CONSTRAINT pk_world_removal_preview PRIMARY KEY (account_ref, self_person_ref, preview_ref),
                CONSTRAINT uq_world_removal_preview_intent UNIQUE (account_ref, self_person_ref, operation_id),
                CONSTRAINT fk_world_removal_preview_world FOREIGN KEY (account_ref, self_person_ref, world_ref)
                REFERENCES dante.world (account_ref, self_person_ref, world_ref),
                CONSTRAINT ck_world_removal_preview_ids CHECK (uuid_extract_version(preview_ref) IS NOT DISTINCT FROM 4 AND uuid_extract_version(operation_id) IS NOT DISTINCT FROM 4 AND preview_ref <> operation_id),
                CONSTRAINT ck_world_removal_preview_revision CHECK (expected_revision BETWEEN 1 AND 9007199254740991),
                CONSTRAINT ck_world_removal_preview_digest CHECK (octet_length(impact_fingerprint) = 32),
                CONSTRAINT ck_world_removal_preview_window CHECK (isfinite(created_at) AND isfinite(expires_at) AND expires_at > created_at)
        )
    """)
    db.exec_driver_sql("""
        CREATE INDEX ix_world_removal_preview_target ON dante.world_removal_preview (account_ref, self_person_ref, world_ref)
    """)
    db.exec_driver_sql("""
        CREATE INDEX ix_world_removal_preview_expiry ON dante.world_removal_preview (expires_at)
    """)
    db.exec_driver_sql("""
        REVOKE ALL PRIVILEGES ON TABLE
            dante.world,
            dante.world_page,
            dante.world_personal_state,
            dante.world_catalog_generation,
            dante.world_operation,
            dante.world_removal_preview
        FROM PUBLIC, dante_runtime, dante_migrator
    """)


def downgrade() -> None:
    raise RuntimeError("Preserve private world data. Use a forward migration.")
