"""Private account conversations, immutable ancestry and bounded usage receipts."""

from alembic import op

revision = "20261220_203"
down_revision = "20261218_202"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE dante.chat_conversation (
            chat_ref UUID NOT NULL,
            account_ref UUID NOT NULL,
            client_ref UUID NOT NULL,
            title TEXT NOT NULL,
            pinned BOOLEAN NOT NULL,
            archived BOOLEAN NOT NULL,
            deleted BOOLEAN NOT NULL,
            revision INTEGER NOT NULL,
            head_ref UUID,
            read_ref UUID,
            updated_at TIMESTAMP WITH TIME ZONE NOT NULL,
            CONSTRAINT pk_chat_conversation PRIMARY KEY (chat_ref),
            CONSTRAINT ck_chat_conversation_uuidv7 CHECK (uuid_extract_version(chat_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_chat_conversation_metadata CHECK (revision > 0 AND char_length(title) <= 120 AND (deleted = (title = ''))),
            CONSTRAINT uq_chat_conversation_account_ref_client_ref UNIQUE (account_ref, client_ref),
            CONSTRAINT fk_chat_conversation_account_ref_account FOREIGN KEY(account_ref) REFERENCES dante.account (account_ref)
        )
    """)
    op.execute("""
        CREATE INDEX ix_chat_library ON dante.chat_conversation (account_ref, archived, pinned, updated_at)
    """)
    op.execute(
        "GRANT SELECT, INSERT, UPDATE(title,pinned,archived,deleted,revision,head_ref,read_ref,updated_at) ON dante.chat_conversation TO dante_runtime"
    )
    op.execute("""
        CREATE TABLE dante.chat_turn (
            turn_ref UUID NOT NULL,
            chat_ref UUID NOT NULL,
            request_ref UUID NOT NULL,
            parent_ref UUID,
            source_ref UUID,
            quote_ref UUID,
            quotation TEXT,
            question TEXT NOT NULL,
            answer TEXT,
            status TEXT NOT NULL,
            model TEXT NOT NULL,
            reserved BIGINT NOT NULL,
            charge BIGINT NOT NULL,
            input_tokens INTEGER,
            cached_tokens INTEGER,
            output_tokens INTEGER,
            reasoning_tokens INTEGER,
            latency_ms INTEGER,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL,
            finished_at TIMESTAMP WITH TIME ZONE,
            CONSTRAINT pk_chat_turn PRIMARY KEY (turn_ref),
            CONSTRAINT ck_chat_turn_uuidv7 CHECK (uuid_extract_version(turn_ref) IS NOT DISTINCT FROM 7),
            CONSTRAINT ck_chat_turn_publication CHECK (status IN ('running','completed','stopped','failed','unknown','deleted','refused') AND ((answer IS NOT NULL) = (status = 'completed'))),
            CONSTRAINT ck_chat_turn_receipt CHECK (charge >= 0 AND reserved >= 0 AND char_length(question) <= 8000 AND (status = 'deleted') = (question = '')),
            CONSTRAINT uq_chat_turn_chat_ref_turn_ref UNIQUE (chat_ref, turn_ref),
            CONSTRAINT uq_chat_turn_chat_ref_request_ref UNIQUE (chat_ref, request_ref),
            CONSTRAINT fk_chat_turn_parent FOREIGN KEY(chat_ref, parent_ref) REFERENCES dante.chat_turn (chat_ref, turn_ref),
            CONSTRAINT fk_chat_turn_chat_ref_chat_conversation FOREIGN KEY(chat_ref) REFERENCES dante.chat_conversation (chat_ref)
        )
    """)
    op.execute("""
        CREATE INDEX ix_chat_path ON dante.chat_turn (chat_ref, parent_ref, turn_ref)
    """)
    op.execute("""
        CREATE UNIQUE INDEX ix_chat_running ON dante.chat_turn (chat_ref) WHERE status = 'running'
    """)
    op.execute(
        "GRANT SELECT, INSERT, UPDATE(question,answer,quotation,status,charge,input_tokens,cached_tokens,output_tokens,reasoning_tokens,latency_ms,finished_at) ON dante.chat_turn TO dante_runtime"
    )


def downgrade() -> None:
    raise RuntimeError("Private chat requires a forward migration")
