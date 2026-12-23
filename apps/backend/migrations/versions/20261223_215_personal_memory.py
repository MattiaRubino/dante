"""One owner for dimensioned personal rules, use generations and provenance."""

from alembic import op

revision = "20261223_215"
down_revision = "20261222_214"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Fence pending confirmations presented under the level-replacement contract.
    # Do not infer consent from an unset pause or reconstruct lost source text.
    op.execute("""ALTER TABLE dante.account_application_context
        ADD COLUMN memory_generation bigint NOT NULL DEFAULT 1,
        ADD CONSTRAINT ck_account_application_context_memory_generation CHECK (memory_generation > 0)""")
    op.execute(
        "GRANT UPDATE(memory_generation) ON dante.account_application_context TO dante_runtime"
    )
    op.execute("""UPDATE dante.account_application_context SET memory_revision=uuidv7()
        WHERE memory_revision IS NOT NULL AND EXISTS (
          SELECT FROM dante.chat_turn t JOIN dante.chat_conversation c USING(chat_ref)
          WHERE c.account_ref=account_application_context.account_ref
          AND t.proposal_revision=account_application_context.memory_revision)""")

    # Renamed columns fail closed for clients that cannot express MASK (including
    # their expiry purge). The same table, owner FKs and invalidation trigger survive.
    op.execute("ALTER TABLE dante.activity_preference RENAME COLUMN temporary TO weekly")
    op.execute("ALTER TABLE dante.activity_preference RENAME COLUMN activity_ref TO target_ref")
    op.execute("ALTER TABLE dante.activity_preference RENAME COLUMN until_at TO ends_at")
    op.execute("""ALTER TABLE dante.activity_preference
        DROP CONSTRAINT pk_activity_preference, DROP CONSTRAINT ck_activity_preference_value,
        ADD COLUMN field_ref uuid, ADD COLUMN dimension text, ADD COLUMN disposition text,
        ADD COLUMN generation bigint, ADD COLUMN origin text""")
    op.execute("""INSERT INTO dante.activity_preference
        (account_ref,self_person_ref,target_ref,weekly,minutes,period,zone_id,since_at,ends_at,
         confirmed_at,revision,field_ref,dimension,disposition,generation,origin)
        SELECT account_ref,self_person_ref,target_ref,weekly,NULL,period,zone_id,since_at,ends_at,
               confirmed_at,revision,uuidv7(),'period','SET',1,'LEGACY'
        FROM dante.activity_preference WHERE minutes IS NOT NULL AND period IS NOT NULL""")
    op.execute("""UPDATE dante.activity_preference SET field_ref=uuidv7(),
        dimension=CASE WHEN minutes IS NULL THEN 'period' ELSE 'minutes' END,
        period=CASE WHEN minutes IS NULL THEN period END,
        disposition='SET', generation=1, origin='LEGACY' WHERE field_ref IS NULL""")
    op.execute("""ALTER TABLE dante.activity_preference
        ALTER COLUMN field_ref SET NOT NULL, ALTER COLUMN dimension SET NOT NULL,
        ALTER COLUMN disposition SET NOT NULL, ALTER COLUMN generation SET NOT NULL,
        ALTER COLUMN origin SET NOT NULL,
        ADD CONSTRAINT pk_activity_preference PRIMARY KEY(account_ref,self_person_ref,field_ref),
        ADD CONSTRAINT ck_activity_preference_value CHECK (
          (disposition='SET' AND (
            (dimension='minutes' AND minutes IS NOT NULL AND minutes BETWEEN 1 AND 1440 AND period IS NULL)
            OR (dimension='period' AND minutes IS NULL AND period IS NOT NULL AND period IN ('morning','afternoon','evening'))))
          OR (disposition='MASK' AND weekly AND minutes IS NULL AND period IS NULL AND dimension IN ('minutes','period'))),
        ADD CONSTRAINT ck_activity_preference_lineage CHECK (
          uuid_extract_version(field_ref) IS NOT DISTINCT FROM 7 AND generation>0 AND origin IN ('LEGACY','CHAT','SETTINGS'))""")
    op.execute("""CREATE UNIQUE INDEX uq_preference_generation ON dante.activity_preference
        (account_ref,self_person_ref,target_ref,weekly,dimension,generation)""")

    op.execute("""CREATE TABLE dante.memory_receipt (
        account_ref uuid NOT NULL, self_person_ref uuid NOT NULL, request_ref uuid NOT NULL,
        intent text NOT NULL, action text NOT NULL, generation bigint NOT NULL,
        revision uuid NOT NULL, recorded_at timestamptz NOT NULL,
        CONSTRAINT pk_memory_receipt PRIMARY KEY(account_ref,self_person_ref,request_ref),
        CONSTRAINT fk_memory_receipt_owner FOREIGN KEY(account_ref,self_person_ref)
          REFERENCES dante.account_application_context(account_ref,self_person_ref) ON DELETE CASCADE,
        CONSTRAINT ck_memory_receipt_command CHECK (generation>1 AND length(intent)=64 AND
          action IN ('EDIT','PAUSE','RESUME','FORGET','FORGET_ALL','WITHDRAW')),
        CONSTRAINT uq_memory_receipt_generation UNIQUE(account_ref,self_person_ref,generation))""")
    op.execute("GRANT SELECT, INSERT ON dante.memory_receipt TO dante_runtime")
    op.execute("""CREATE TABLE dante.memory_support (
        account_ref uuid NOT NULL, self_person_ref uuid NOT NULL, field_ref uuid NOT NULL,
        turn_ref uuid NOT NULL, root_ref uuid NOT NULL, purpose text NOT NULL, generation bigint NOT NULL,
        CONSTRAINT pk_memory_support PRIMARY KEY(account_ref,self_person_ref,field_ref,turn_ref),
        CONSTRAINT fk_memory_support_field FOREIGN KEY(account_ref,self_person_ref,field_ref)
          REFERENCES dante.activity_preference(account_ref,self_person_ref,field_ref) ON DELETE CASCADE,
        CONSTRAINT fk_memory_support_turn FOREIGN KEY(turn_ref) REFERENCES dante.chat_turn(turn_ref) ON DELETE CASCADE,
        CONSTRAINT fk_memory_support_root FOREIGN KEY(root_ref) REFERENCES dante.chat_turn(turn_ref) ON DELETE CASCADE,
        CONSTRAINT ck_memory_support_use CHECK (purpose='EXPLAIN_ADOPTION' AND generation>0))""")
    op.execute(
        "CREATE INDEX ix_memory_support_root ON dante.memory_support(account_ref,self_person_ref,root_ref)"
    )
    op.execute(
        "CREATE INDEX ix_memory_support_turn ON dante.memory_support(account_ref,self_person_ref,turn_ref)"
    )
    op.execute("GRANT SELECT, INSERT, DELETE ON dante.memory_support TO dante_runtime")


def downgrade() -> None:
    raise RuntimeError("Preserve field-level memory restrictions and withdrawals")
