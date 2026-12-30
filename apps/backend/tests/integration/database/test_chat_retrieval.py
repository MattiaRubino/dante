"""Private branch retrieval on disposable PostgreSQL. Administrative setup only."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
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
        psycopg.connect(**credentials) as barrier,
        psycopg.connect(**credentials) as late,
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
        # Assign an XID before the snapshot, without taking a writer lock on chat_turn.
        # This transaction will only touch the table after both scans.
        assigned = late.execute("SELECT pg_current_xact_id()").fetchone()
        assert assigned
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
            # Pin the validation horizon, never use that old view for serving.
            barrier.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            assert barrier.execute(state).fetchone() == before
            assert barrier.execute(
                "SELECT pg_visible_in_snapshot(%s::xid8, pg_current_snapshot())", assigned
            ).fetchone() == (False,)
            writer.commit()
            assert not task.done()
            assert reader.execute(state).fetchone() == before
            assert not reader.execute(find, ("retiredterm",)).fetchall()
            assert not reader.execute(find, ("oldterm",)).fetchall()
            assert reader.execute(find, ("revisedterm",)).fetchall() == [(ids[1],)]
            deadline = monotonic() + 12
            while not reader.execute(
                """SELECT 1 FROM pg_stat_progress_create_index
                   WHERE pid=%s AND relid='dante.chat_turn'::regclass
                   AND phase='waiting for old snapshots'""",
                (maintenance.info.backend_pid,),
            ).fetchone():
                if task.done():
                    task.result()
                    pytest.fail("replacement escaped the validation horizon")
                if monotonic() > deadline:
                    pytest.fail("replacement did not finish its scans")
                sleep(0.02)
            assert (
                late.execute(
                    """UPDATE dante.chat_turn SET question='postscanterm'
                   WHERE turn_ref=%s RETURNING pg_current_xact_id()""",
                    (ids[1],),
                ).fetchone()
                == assigned
            )
            late.commit()
            assert reader.execute(state).fetchone() == before
            assert reader.execute(find, ("postscanterm",)).fetchall() == [(ids[1],)]
        finally:
            late.rollback()
            barrier.rollback()
            writer.rollback()
        task.result(timeout=30)
        after = reader.execute(state).fetchone()
        assert after
        assert before[0] != after[0]
        assert after[1:] == (True, True, True)
        plan = reader.execute("EXPLAIN " + find, ("postscanterm",)).fetchall()
        assert "ix_chat_dialogue_lexical" in str(plan)
        assert not reader.execute(find, ("retiredterm",)).fetchall()
        assert not reader.execute(find, ("oldterm",)).fetchall()
        assert not reader.execute(find, ("revisedterm",)).fetchall()
        assert reader.execute(find, ("postscanterm",)).fetchall() == [(ids[1],)]


@pytest.mark.asyncio
async def test_indexed_assistant_summary_revalidates_its_full_quotation_chain(
    migrated_database: Any,
) -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.chat.context import context, unchanged
    from dante.modules.chat.contracts import ChatSend
    from dante.modules.chat.planner import Plan, prepare
    from dante.modules.chat.retrieval import candidates, capture
    from dante.platform.database.runtime import create_database_runtime
    from dante.platform.http.problem import ProblemError

    owner = uuid7()
    instance = migrated_database
    creds = instance.connection_kwargs(instance.cluster.admin_user, instance.cluster.admin_password)
    with psycopg.connect(**creds) as admin:
        chat, key, ids = seed(admin, owner, ["passaggio"] * 80)
        # Synthetic model outputs on the real PostgreSQL index. Only the
        # nearest summary is in the recent window. Earlier roots are distant.
        chain = (ids[4], ids[12], ids[21], ids[-1])
        outputs = (
            "Esempio didattico",
            "Per Inglese preferisco la mattina",
            "Inglese di mattina",
            "Fascia suggerita nella sintesi",
        )
        for i, ref in enumerate(chain):
            admin.execute(
                """UPDATE dante.chat_turn SET model=%s,answer=%s,quote_ref=%s,quotation=%s
                   WHERE turn_ref=%s""",
                (
                    f"model-{i}",
                    outputs[i],
                    chain[i - 1] if i else None,
                    outputs[i - 1] if i else None,
                    ref,
                ),
            )
    runtime = create_database_runtime(instance.runtime_settings())
    try:
        q = ChatSend(
            id=key,
            request=uuid4(),
            parent=ids[-1],
            head=ids[-1],
            quote=ids[-1],
            excerpt=outputs[-1],
            question="Spiegami il significato di questo passaggio",
        )
        work = uuid7()
        async with runtime.session_factory.begin() as db:
            cut = await capture(db, owner, key, chat, ids[-1])
            assert set(await candidates(db, cut, "Inglese", 0)) == {ids[12], ids[21]}
            branch = await context(db, chat, q, owner=owner, work_id=work)
            assert set(chain[:-1]) <= {row.turn_ref for row in branch.dependencies}
            result = prepare(q, branch, owner, work, datetime.now(UTC) + timedelta(seconds=55))
            assert isinstance(result, Plan)
            assert result.verified()
            assert set(chain) <= {ref for ref, _ in result.stamps}
            assert not set(chain[:-1]).intersection(result.selection.refs)
        # Repeated words in two different contexts no longer locate one passage.
        for answer, allowed in (
            (outputs[0] + " " + outputs[0], True),
            (outputs[0] + " prima, " + outputs[0] + " dopo", False),
        ):
            with psycopg.connect(**creds) as admin:
                admin.execute(
                    "UPDATE dante.chat_turn SET answer=%s WHERE turn_ref=%s", (answer, chain[0])
                )
            async with runtime.session_factory.begin() as db:
                assert not await unchanged(db, chat, result.stamps, result.cut)
                if allowed:
                    await context(db, chat, q, owner=owner, work_id=uuid7())
                else:
                    with pytest.raises(ProblemError) as error:
                        await context(db, chat, q, owner=owner, work_id=uuid7())
                    assert error.value.code == "chat.quote"
        with psycopg.connect(**creds) as admin:
            admin.execute(
                "UPDATE dante.chat_turn SET answer='rettificato' WHERE turn_ref=%s", (chain[0],)
            )
            for table in ("activity_preference", "memory_support", "memory_receipt"):
                assert admin.execute(
                    psycopg.sql.SQL("SELECT count(*) FROM dante.{}").format(
                        psycopg.sql.Identifier(table)
                    )
                ).fetchone() == (0,)
        async with runtime.session_factory.begin() as db:
            assert not await unchanged(db, chat, result.stamps, result.cut)
            with pytest.raises(ProblemError):
                await context(db, chat, q, owner=owner, work_id=uuid7())
    finally:
        await runtime.engine.dispose()


@pytest.mark.asyncio
async def test_homonyms_are_scoped_before_ranking_and_unsent_turns_fence_delivery(
    migrated_database: Any,
) -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.chat.context import context, unchanged
    from dante.modules.chat.contracts import ChatQuery, ChatSend
    from dante.modules.chat.history import library
    from dante.modules.chat.planner import Plan, prepare
    from dante.modules.chat.retrieval import candidates, capture
    from dante.platform.database.runtime import create_database_runtime
    from dante.platform.http.problem import ProblemError

    owner, other = uuid7(), uuid7()
    instance = migrated_database
    creds = instance.connection_kwargs(instance.cluster.admin_user, instance.cluster.admin_password)
    with psycopg.connect(**creds) as admin:
        chat, key, ids = seed(
            admin,
            owner,
            [
                "opening",
                "Ho comprato la fotocamera B2-17",
                "Ho comprato la fotocamera B2-71",
                *["neutral"] * 32,
                "Poi l'ho venduta",
                *["neutral"] * 35,
            ],
        )
        seed(admin, other, ["fotocamera B2-17 hidden owner"])
        seed(admin, owner, ["fotocamera B2-17 other conversation"])
        admin.execute(
            """INSERT INTO dante.chat_turn
            (turn_ref,chat_ref,request_ref,parent_ref,question,answer,status,model,reserved,charge,created_at,finished_at)
            VALUES (uuidv7(),%s,uuidv7(),%s,'fotocamera B2-17','secret sibling','completed','fixture',0,0,now(),now())""",
            (chat, ids[0]),
        )
    runtime = create_database_runtime(instance.runtime_settings())
    try:
        async with runtime.session_factory.begin() as db:
            with pytest.raises(ProblemError):
                await capture(db, other, key, chat, ids[-1])
            assert not (await library(db, other, ChatQuery(within=key, query="fotocamera"))).items
            cut = await capture(db, owner, key, chat, ids[-1])
            assert set(await candidates(db, cut, "fotocamera", 24)) == {ids[1], ids[2]}
            started = monotonic()
            hits = await candidates(db, cut, "B2-17", 24)
            assert hits == [ids[1]]
            q = ChatSend(
                id=key,
                request=uuid4(),
                parent=ids[-1],
                head=ids[-1],
                question="Ricordi la fotocamera B2-17?",
            )
            work = uuid7()
            branch = await context(db, chat, q, owner=owner, work_id=work)
            plan = prepare(q, branch, owner, work, datetime.now(UTC) + timedelta(seconds=55))
            assert isinstance(plan, Plan)
            assert plan.verified()
            assert branch.acquisition
            assert branch.acquisition.retrieval is plan.retrieval
            assert not replace(plan, wire_bytes=()).verified()
            assert not replace(
                plan, retrieval=replace(plan.retrieval, context_plan_revision=2)
            ).verified()
            assert not replace(plan, bundle=replace(plan.bundle, counter=frozenset())).verified()
            with pytest.raises(ProblemError):
                prepare(q, branch, owner, uuid7(), datetime.now(UTC) + timedelta(seconds=55))
            assert not plan.bundle.complete
            assert ids[1] in plan.bundle.support
            assert ids[35] in plan.bundle.counter
            from tooling.ai_lab.retrieval import Trace, Verdict, diagnose

            universe = frozenset(ids)
            group = frozenset({ids[1], ids[35]})
            selected = frozenset(plan.selection.refs)
            trace = Trace(
                need=work,
                anchors=frozenset({ids[1]}),
                required=group,
                available=universe,
                permitted=universe,
                indexed=universe,
                candidates=frozenset(hits),
                expanded=frozenset(row.turn_ref for row in branch.rows),
                ranked=plan.bundle.support | plan.bundle.counter,
                context=selected,
                exposed=frozenset(),
                verdict=Verdict.NOT_RUN,
                cost=0,
                elapsed_ns=int((monotonic() - started) * 1e9),
            )
            report = diagnose((trace,))
            assert report.recall == 1
            assert not report.losses
            assert report.cost_per_valid is None
            assert not report.compare_candidates
            assert ids[2] not in plan.selection.refs
            assert plan.bundle.count() is None
            assert all("secret" not in p.assistant for p in plan.history)
            assert await unchanged(db, chat, plan.stamps, plan.cut)
            assert ids[21] not in plan.selection.refs
        # A newly relevant correction invalidates the plan despite unchanged hit IDs.
        with psycopg.connect(**creds) as admin:
            admin.execute(
                "UPDATE dante.chat_turn SET question='Rettifico: B2-17' WHERE turn_ref=%s",
                (ids[21],),
            )
        async with runtime.session_factory.begin() as db:
            assert not await unchanged(db, chat, plan.stamps, plan.cut)
            fresh = await capture(db, owner, key, chat, ids[-1])
            before = await context(db, chat, q, owner=owner, work_id=uuid7())
            # The root is a neighbour of the actual match. It must not be
            # reattached as auxiliary context after a partially applied purge.
            assert ids[0] in before.depth
        with psycopg.connect(**creds, autocommit=True) as admin:
            admin.execute(
                "UPDATE dante.chat_turn SET question='',answer=NULL,status='deleted' WHERE turn_ref=%s",
                (ids[0],),
            )
            admin.execute("REINDEX INDEX dante.ix_chat_dialogue_lexical")
        async with runtime.session_factory.begin() as db:
            assert not await fresh.current(db, chat)
            assert not await candidates(db, fresh, "B2-17", 24)
            for _ in range(2):
                with pytest.raises(ProblemError):
                    await context(db, chat, q, owner=owner, work_id=uuid7())
        with psycopg.connect(**creds) as admin:
            # Reconcile the remaining branch against a verified independent
            # root. The retired ancestor must stay outside the new scope.
            admin.execute("UPDATE dante.chat_turn SET parent_ref=NULL WHERE turn_ref=%s", (ids[1],))
        async with runtime.session_factory.begin() as db:
            recovered = await context(db, chat, q, owner=owner, work_id=uuid7())
            assert ids[0] not in recovered.depth
            assert ids[1] in recovered.depth
            assert not await fresh.current(db, chat)
            fresh = await capture(db, owner, key, chat, ids[-1])
            assert await candidates(db, fresh, "B2-17", 24) == [ids[21], ids[1]]
        with psycopg.connect(**creds) as admin:
            admin.execute(
                "UPDATE dante.chat_conversation SET archived=true WHERE chat_ref=%s", (chat,)
            )
        async with runtime.session_factory.begin() as db:
            assert not await fresh.current(db, chat)
            assert not await candidates(db, fresh, "fotocamera", 24)
    finally:
        await runtime.engine.dispose()


@pytest.mark.asyncio
async def test_distant_required_decisions_cannot_disappear_behind_the_retrieval_limit(
    migrated_database: Any,
) -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.chat.context import MAX_SIGNALS, RECENT, context
    from dante.modules.chat.contracts import ChatSend
    from dante.modules.chat.planner import Plan, prepare
    from dante.platform.database.runtime import create_database_runtime

    runtime = create_database_runtime(migrated_database.runtime_settings())
    creds = migrated_database.connection_kwargs(
        migrated_database.cluster.admin_user, migrated_database.cluster.admin_password
    )
    try:
        for count in (MAX_SIGNALS, MAX_SIGNALS + 1):
            owner = uuid7()
            choices = [
                ("Preferisco" if i % 2 else "I prefer") + f" option {i}" for i in range(count)
            ]
            with psycopg.connect(**creds) as admin:
                chat, key, ids = seed(admin, owner, ["oggi"] * 10 + choices + ["altro"] * RECENT)
            q = ChatSend(
                id=key,
                request=uuid4(),
                parent=ids[-1],
                head=ids[-1],
                question="Descrivi le alternative",
            )
            work = uuid7()
            async with runtime.session_factory.begin() as db:
                branch = await context(db, chat, q, owner=owner, work_id=work)
                plan = prepare(q, branch, owner, work, datetime.now(UTC) + timedelta(seconds=45))
                if count == MAX_SIGNALS:
                    assert not branch.overflow
                    assert isinstance(plan, Plan)
                    assert set(ids[10 : 10 + count]) <= plan.selection.required
                    assert plan.verified()
                else:
                    assert branch.overflow
                    assert not isinstance(plan, Plan)
                    assert plan.text
                    assert "verificare tutti i vincoli" in plan.text
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_search_rejects_changed_terms_constraints_or_authority_before_ranking(
    migrated_database: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.chat import retrieval
    from dante.modules.search.contracts import SearchPageRequest, SearchResult
    from dante.modules.search.ports.query import SearchQueryExecution
    from dante.platform.database.runtime import create_database_runtime
    from dante.platform.http.problem import ProblemError

    owner = uuid7()
    instance = migrated_database
    creds = instance.connection_kwargs(instance.cluster.admin_user, instance.cluster.admin_password)
    with psycopg.connect(**creds) as admin:
        chat, key, ids = seed(
            admin, owner, ["Mosaico LAB4-73", "Mosaico LAB4-37", *(["neutral"] * 32)]
        )
    runtime = create_database_runtime(instance.runtime_settings())
    original = retrieval._PrivateReader.search

    async def verify(
        reader: retrieval._PrivateReader, request: SearchQueryExecution
    ) -> SearchResult:
        (family,) = request.families
        changes = (
            replace(request, query=request.query.split(",")[0]),
            replace(request, query=request.query.replace("LAB4-73", "LAB4-37")),
            replace(request, query=request.query.replace("45", "54")),
            replace(request, page=SearchPageRequest(13)),
            replace(request, access=replace(request.access, authz_basis_refs=(str(uuid7()),))),
            replace(
                request, access=replace(request.access, represented_party_binding=str(uuid7()))
            ),
            replace(request, families=(replace(family, excluded_scopes=family.source_scopes),)),
            replace(request, families=(replace(family, include_navigation=True),)),
            replace(request, families=(replace(family, source_lifecycle_exclusions=frozenset()),)),
            replace(request, include_count=True),
        )
        for changed in changes:
            with pytest.raises(ProblemError):
                await original(reader, changed)
        return await original(reader, request)

    monkeypatch.setattr(retrieval._PrivateReader, "search", verify)
    try:
        async with runtime.session_factory.begin() as db:
            cut = await retrieval.capture(db, owner, key, chat, ids[-1])
            for query in (
                "Mosaico LAB4-73 per 45 minuti, tranne il sabato",
                "Mosaic LAB4-73 for 45 minutes, except on Saturdays",
            ):
                assert await retrieval.candidates(db, cut, query, 24) == [ids[0]]
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_rebuilt_and_direct_reads_reject_late_hits_even_at_equal_cardinality(
    migrated_database: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy import text

    from dante.modules.chat import retrieval
    from dante.modules.search.contracts import SearchResult
    from dante.modules.search.ports.query import SearchQueryExecution
    from dante.platform.database.runtime import create_database_runtime
    from dante.platform.http.problem import ProblemError

    owner = uuid7()
    instance = migrated_database
    creds = instance.connection_kwargs(instance.cluster.admin_user, instance.cluster.admin_password)
    runtime = create_database_runtime(instance.runtime_settings())
    original = retrieval._PrivateReader.search
    try:
        with psycopg.connect(**creds, autocommit=True) as admin:
            admin.execute("SET statement_timeout='15s'")
            chat, key, ids = seed(admin, owner, ["oldedition", *(["neutral"] * 32)])

            def inventory() -> dict[UUID, str]:
                return dict(
                    admin.execute(
                        "SELECT turn_ref,xmin::text FROM dante.chat_turn WHERE chat_ref=%s AND status='completed'",
                        (chat,),
                    ).fetchall()
                )

            before = inventory()
            async with runtime.session_factory.begin() as db:
                old = await retrieval.capture(db, owner, key, chat, ids[-1])
                assert await retrieval.candidates(db, old, "oldedition", 24) == [ids[0]]
            admin.execute(
                "UPDATE dante.chat_turn SET question='newedition' WHERE turn_ref=%s", (ids[0],)
            )
            changed = inventory()
            assert changed.keys() == before.keys()
            assert {k for k in changed if changed[k] != before[k]} == {ids[0]}
            async with runtime.session_factory.begin() as db:
                current = await retrieval.capture(db, owner, key, chat, ids[-1])
                assert not await old.current(db, chat)
                assert not await retrieval.candidates(db, old, "newedition", 24)
            admin.execute("REINDEX INDEX dante.ix_chat_dialogue_lexical")
            assert inventory() == changed
            for mode in ("SET LOCAL enable_seqscan=off", "SET LOCAL enable_bitmapscan=off"):
                async with runtime.session_factory.begin() as db:
                    await db.execute(text(mode))
                    assert await current.current(db, chat)
                    assert not await retrieval.candidates(db, old, "newedition", 24)
                    assert not await retrieval.candidates(db, current, "oldedition", 24)
                    assert await retrieval.candidates(db, current, "newedition", 24) == [ids[0]]

            async def withdraw(
                reader: retrieval._PrivateReader, request: SearchQueryExecution
            ) -> SearchResult:
                result = await original(reader, request)
                assert len(result.hits) == 1
                with admin.transaction():
                    admin.execute(
                        "UPDATE dante.chat_turn SET question='',answer=NULL,status='deleted' WHERE turn_ref=%s",
                        (ids[0],),
                    )
                    admin.execute(
                        "UPDATE dante.chat_turn SET parent_ref=NULL WHERE turn_ref=%s", (ids[1],)
                    )
                return result

            async with runtime.session_factory.begin() as db:
                with monkeypatch.context() as patch:
                    patch.setattr(retrieval._PrivateReader, "search", withdraw)
                    with pytest.raises(ProblemError):
                        await retrieval.candidates(db, current, "newedition", 24)
                assert not await current.current(db, chat)
                await db.execute(text("SET LOCAL enable_bitmapscan=off"))
                fresh = await retrieval.capture(db, owner, key, chat, ids[-1])
                assert not await retrieval.candidates(db, fresh, "newedition", 24)
                assert await retrieval.candidates(db, fresh, "neutral", 24)
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_exact_identifiers_rank_before_truncating_the_authorized_branch(
    migrated_database: Any,
) -> None:
    from sqlalchemy import text

    from dante.modules.chat.retrieval import candidates, capture
    from dante.platform.database.runtime import create_database_runtime

    owner = uuid7()
    instance = migrated_database
    creds = instance.connection_kwargs(instance.cluster.admin_user, instance.cluster.admin_password)
    with psycopg.connect(**creds) as admin:
        chat, key, ids = seed(
            admin,
            owner,
            [
                "Quarzo ZX-84",
                "Quartz ZX-84",
                "ZX-84 NX-93 Quartz Quarzo",
                *["ZX-84"] * 21,
                "Quartz Quarzo ZX-48",
                "ZX-84-X Quarzo Quartz",
                *["recent"] * 27,
            ],
        )
        seed(admin, owner, ["Quartz ZX-84"])
        seed(admin, uuid7(), ["Quarzo ZX-84"])
    runtime = create_database_runtime(instance.runtime_settings())
    try:
        async with runtime.session_factory.begin() as db:
            cut = await capture(db, owner, key, chat, ids[-1])
            for mode in ("SET LOCAL enable_seqscan=off", "SET LOCAL enable_bitmapscan=off"):
                await db.execute(text(mode))
                for i, query in enumerate(("Quarzo zx-84", "ZX-84 quartz")):
                    refs = await candidates(db, cut, query, 24)
                    assert len(set(refs)) == 12
                    assert refs[:2] == [ids[2], ids[i]]
                    assert set(refs) <= set(ids[:24])
                assert await candidates(db, cut, "ZX-84 NX-93", 24) == [ids[2]]
                assert await candidates(db, cut, "ZX-84", 24) == ids[23:11:-1]
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_summary_after_branch_withdrawal_is_rebuilt_from_the_surviving_source(
    migrated_database: Any,
) -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.chat.context import context, unchanged
    from dante.modules.chat.contracts import ChatSend
    from dante.modules.chat.planner import Plan, prepare
    from dante.platform.database.runtime import create_database_runtime

    owner = uuid7()
    instance = migrated_database
    creds = instance.connection_kwargs(instance.cluster.admin_user, instance.cluster.admin_password)
    with psycopg.connect(**creds) as admin:
        chat, key, ids = seed(admin, owner, ["Taccuino di astronomia", "Note del laboratorio"])
    runtime = create_database_runtime(instance.runtime_settings())

    async def recap(tip: UUID) -> Plan:
        q = ChatSend(
            id=key, request=uuid4(), parent=tip, head=tip, question="Riassumi la conversazione"
        )
        work = uuid7()
        async with runtime.session_factory.begin() as db:
            branch = await context(db, chat, q, owner=owner, work_id=work)
            answer = prepare(q, branch, owner, work, datetime.now(UTC) + timedelta(seconds=50))
            assert isinstance(answer, Plan)
            assert answer.verified()
            assert await unchanged(db, chat, answer.stamps, answer.cut)
            return answer

    try:
        combined = await recap(ids[-1])
        assert combined.selection.refs == tuple(ids)
        with psycopg.connect(**creds) as admin:
            admin.execute(
                "UPDATE dante.chat_conversation SET head_ref=%s, revision=revision+1 WHERE chat_ref=%s",
                (ids[0], chat),
            )
            # A different tip alone is not withdrawal. Historical branches can
            # remain readable. Retire the source in the same owner transaction.
            admin.execute(
                "UPDATE dante.chat_turn SET status='deleted', question='', answer=NULL WHERE turn_ref=%s",
                (ids[-1],),
            )
        async with runtime.session_factory.begin() as db:
            assert not await unchanged(db, chat, combined.stamps, combined.cut)
            assert not await unchanged(db, chat, combined.stamps[:1], combined.cut)
        fresh = await recap(ids[0])
        assert fresh.context.plan_id != combined.context.plan_id
        assert fresh.selection.refs == (ids[0],)
        assert tuple(ref for ref, _ in fresh.stamps) == (ids[0],)
        assert tuple(pair.user for pair in fresh.history) == ("Taccuino di astronomia",)
        assert fresh.composition.fragments != combined.composition.fragments
    finally:
        await runtime.engine.dispose()
