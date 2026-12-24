"""Independent civil times and optional origin. Convert legacy pointers under owner lock."""

from alembic import op

revision = "20261224_225"
down_revision = "20261223_224"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""ALTER TABLE dante.chat_conversation
        ADD CONSTRAINT uq_chat_owner_origin UNIQUE (account_ref, chat_ref)""")
    op.execute("""CREATE TABLE dante.memory_habit (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        entry_ref uuid NOT NULL,
        revision uuid NOT NULL,
        habit text NOT NULL,
        condition text NOT NULL,
        minute integer NOT NULL,
        generation bigint NOT NULL,
        saved_at timestamptz NOT NULL,
        corrected boolean NOT NULL,
        semantic_version integer NOT NULL,
        CONSTRAINT pk_memory_habit PRIMARY KEY (account_ref,self_person_ref,entry_ref),
        CONSTRAINT uq_memory_habit_scope UNIQUE (account_ref,self_person_ref,habit,condition),
        CONSTRAINT uq_memory_habit_version UNIQUE (account_ref,self_person_ref,entry_ref,revision),
        CONSTRAINT ck_memory_habit_value CHECK (habit IN ('wake','rise','breakfast','lunch','dinner','bedtime') AND condition IN ('usual','office','home','friday') AND minute BETWEEN 0 AND 1439 AND generation > 0 AND semantic_version = 1 AND isfinite(saved_at) AND uuid_extract_version(entry_ref) IS NOT DISTINCT FROM 7 AND uuid_extract_version(revision) IS NOT DISTINCT FROM 7),
        CONSTRAINT fk_memory_habit_owner FOREIGN KEY (account_ref,self_person_ref)
          REFERENCES dante.account_application_context(account_ref,self_person_ref) ON DELETE CASCADE
    )""")
    op.execute("""CREATE TABLE dante.memory_habit_origin (
        account_ref uuid NOT NULL,
        self_person_ref uuid NOT NULL,
        entry_ref uuid NOT NULL,
        revision uuid NOT NULL,
        chat_ref uuid NOT NULL,
        turn_ref uuid NOT NULL,
        CONSTRAINT pk_memory_habit_origin PRIMARY KEY (account_ref,self_person_ref,entry_ref),
        CONSTRAINT uq_memory_habit_source UNIQUE (account_ref,chat_ref,turn_ref),
        CONSTRAINT fk_habit_source_value FOREIGN KEY (account_ref,self_person_ref,entry_ref,revision)
          REFERENCES dante.memory_habit(account_ref,self_person_ref,entry_ref,revision) ON DELETE CASCADE,
        CONSTRAINT fk_habit_source_chat FOREIGN KEY (account_ref,chat_ref)
          REFERENCES dante.chat_conversation(account_ref,chat_ref) ON DELETE CASCADE,
        CONSTRAINT fk_habit_source_turn FOREIGN KEY (chat_ref,turn_ref)
          REFERENCES dante.chat_turn(chat_ref,turn_ref) ON DELETE CASCADE
    )""")
    op.execute("""GRANT SELECT, INSERT, DELETE ON
        dante.memory_habit, dante.memory_habit_origin TO dante_runtime""")


def downgrade() -> None:
    raise RuntimeError("Independent personal values cannot be reconstructed from chat pointers")
