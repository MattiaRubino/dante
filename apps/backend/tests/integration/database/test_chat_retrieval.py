"""Private branch retrieval on disposable PostgreSQL. Administrative setup only."""

from concurrent.futures import ThreadPoolExecutor
from time import monotonic, sleep
from typing import Any
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.postgres


def seed(db: Any, owner: UUID, questions: list[str]) -> tuple[UUID, UUID, list[UUID]]:
    chat, key = uuid7(), uuid4()
    ids = [uuid7() for _ in questions]
    db.execute(
        "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now()) ON CONFLICT DO NOTHING",
        (owner,),
    )
    db.execute(
        """INSERT INTO dante.chat_conversation
        (chat_ref, account_ref, client_ref,title,pinned,archived,deleted,revision,updated_at,head_ref)
        VALUES (%s,%s,%s,'English',false,false,false,1,now(),%s)""",
        (chat, owner, key, ids[-1]),
    )
    for i, question in enumerate(questions):
        db.execute(
            """INSERT INTO dante.chat_turn
            (turn_ref,chat_ref,request_ref,parent_ref,question,answer,status,model,reserved,charge,created_at,finished_at)
            VALUES (%s,%s,%s,%s,%s,'reply','completed','fixture',0,0,now(),now())""",
            (ids[i], chat, uuid7(), ids[i - 1] if i else None, question),
        )
    return chat, key, ids


def test_concurrent_reindex_observes_withdrawal_and_new_revision(
    provisioned_database: Any, alembic_config: Config
) -> None:
    """Hold a writer across PostgreSQL's concurrent replacement snapshot."""
    command.upgrade(alembic_config, "20261223_215")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    with psycopg.connect(**credentials) as setup:
        _, _, ids = seed(setup, uuid7(), ["retiredterm", "oldterm"])
    command.upgrade(alembic_config, "head")
    state = """SELECT indexrelid,indisready,indisvalid,indislive FROM pg_index
        WHERE indexrelid='dante.ix_chat_dialogue_lexical'::regclass"""
    find = """SELECT turn_ref FROM dante.chat_turn WHERE status='completed' AND model<>'boundary'
      AND read_zone IS NULL AND timeline_action IS NULL AND
      to_tsvector('pg_catalog.simple'::regconfig,question || ' ' || answer)
      @@ plainto_tsquery('pg_catalog.simple'::regconfig,%s)"""
    with (
        psycopg.connect(**credentials, autocommit=True) as reader,
        psycopg.connect(**credentials, autocommit=True) as maintenance,
        psycopg.connect(**credentials) as writer,
        ThreadPoolExecutor(max_workers=1) as pool,
    ):
        reader.execute("SET enable_seqscan=off")
        before = reader.execute(state).fetchone()
        assert before
        definition = reader.execute("SELECT pg_get_indexdef(%s,1,true)", (before[0],)).fetchone()
        assert definition == (
            "to_tsvector('simple'::regconfig, (question || ' '::text) || answer)",
        )
        assert reader.execute(find, ("retiredterm",)).fetchall() == [(ids[0],)]
        maintenance.execute("SET statement_timeout='30s'")
        writer.execute(
            "UPDATE dante.chat_turn SET question='',answer=NULL,status='deleted' WHERE turn_ref=%s",
            (ids[0],),
        )
        task = pool.submit(
            maintenance.execute, "REINDEX INDEX CONCURRENTLY dante.ix_chat_dialogue_lexical"
        )
        try:
            deadline = monotonic() + 12
            while not reader.execute(
                "SELECT 1 FROM pg_stat_progress_create_index WHERE pid=%s AND relid='dante.chat_turn'::regclass",
                (maintenance.info.backend_pid,),
            ).fetchone():
                if task.done():
                    task.result()
                    pytest.fail("replacement escaped the open writer")
                if monotonic() > deadline:
                    pytest.fail("concurrent build did not reach the protected table")
                sleep(0.02)
            assert reader.execute(state).fetchone() == before
            writer.execute(
                "UPDATE dante.chat_turn SET question='revisedterm' WHERE turn_ref=%s", (ids[1],)
            )
            writer.commit()
        finally:
            writer.rollback()
        task.result(timeout=30)
        after = reader.execute(state).fetchone()
        assert after
        assert before[0] != after[0]
        assert after[1:] == (True, True, True)
        plan = reader.execute("EXPLAIN " + find, ("revisedterm",)).fetchall()
        assert "ix_chat_dialogue_lexical" in str(plan)
        assert not reader.execute(find, ("retiredterm",)).fetchall()
        assert not reader.execute(find, ("oldterm",)).fetchall()
        assert reader.execute(find, ("revisedterm",)).fetchall() == [(ids[1],)]
