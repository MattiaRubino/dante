"""Real PostgreSQL acceptance tests for Alembic authority and drift detection."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid7

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy.exc import DBAPIError
from tests.integration.database.catalog_support import CANDIDATE_HEAD

pytestmark = pytest.mark.postgres

# The current head is forward-only; the earlier B01/B02 downgrade guard
# fixtures intentionally exercise the last historically reversible snapshot.
_HISTORICAL_REVERSIBLE_HEAD = "20260917_29"
_B02_REVISION_PARENT = "20260909_21"
_B02_SCHEMA_HEAD = "20260909_20"
_PRE_B02_HEAD = "20260908_19"
_PRE_B01_HEAD = "20260906_18"
_PRE_VERTICAL_BASE_HEAD = "20260904_17"
_CP6_HEAD = "20260826_08"
_RECOVERY_HEAD = "20260830_09"
_ACCESS_HEAD = "20260904_16"
_TRUSTED_SEARCH_PATH = "pg_catalog,dante,pg_temp"


def test_activity_lifecycle_functions_expose_only_bounded_runtime_capabilities(
    migrated_database: Any,
) -> None:
    with psycopg.connect(
        **migrated_database.connection_kwargs(
            "dante_migrator", migrated_database.cluster.migrator_password
        )
    ) as connection:
        connection.execute("SET ROLE dante_owner")
        grants = connection.execute("""
            SELECT has_function_privilege(
                       'dante_runtime',
                       'dante.delete_self_activity_lifecycle_graph(uuid,uuid,text,uuid)',
                       'EXECUTE'),
                   has_function_privilege(
                       'dante_runtime',
                       'dante.delete_self_activity_sessions(uuid,uuid,text)',
                       'EXECUTE'),
                   has_function_privilege(
                       'dante_runtime',
                       'dante.delete_self_activity_hard(uuid,uuid,text)',
                       'EXECUTE'),
                   has_function_privilege(
                       'dante_runtime',
                       'dante.delete_self_activity_session_attempt(uuid,uuid,uuid,text)',
                       'EXECUTE'),
                   has_table_privilege('dante_runtime','dante.session','DELETE'),
                   has_table_privilege('dante_runtime','dante.activity','DELETE')
        """).fetchone()
        assert grants == (False, True, True, True, False, False)


def _floating_local(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    # A floating-local Schedule value intentionally has no timezone/offset.
    return datetime(year, month, day, hour, minute)  # noqa: DTZ001


def _current_revisions(database: Any) -> set[str]:
    with psycopg.connect(
        **database.connection_kwargs(
            "dante_migrator",
            database.cluster.migrator_password,
        )
    ) as connection:
        identity = connection.execute(
            "SELECT session_user, current_user, current_setting('search_path')"
        ).fetchone()
        assert identity is not None
        assert identity[0:2] == ("dante_migrator", "dante_migrator")
        assert str(identity[2]).replace(" ", "") == _TRUSTED_SEARCH_PATH

        connection.execute("SET ROLE dante_owner")
        elevated = connection.execute(
            "SELECT session_user, current_user, current_setting('search_path')"
        ).fetchone()
        assert elevated is not None
        assert elevated[0:2] == ("dante_migrator", "dante_owner")
        assert str(elevated[2]).replace(" ", "") == _TRUSTED_SEARCH_PATH

        rows = connection.execute(
            "SELECT version_num FROM dante.alembic_version ORDER BY version_num"
        ).fetchall()
        return {str(row[0]) for row in rows}


def _recovery_row_snapshot(
    connection: psycopg.Connection[Any],
    *,
    person_ref: UUID,
    live_session_ref: UUID,
    live_state_ref: UUID,
    retired_session_ref: UUID,
    retired_state_ref: UUID,
    suppression_ref: UUID,
) -> tuple[Any, ...]:
    row = connection.execute(
        """
        SELECT
          (SELECT count(*) FROM dante.person WHERE person_ref=%s),
          (SELECT count(*) FROM dante.session WHERE session_ref=%s),
          (SELECT started_at FROM dante.session_timing_absolute WHERE material_state_ref=%s),
          (SELECT count(*) FROM dante.native_current_material_state
             WHERE native_owner_ref=%s AND facet_code='session.timing'
               AND material_state_ref=%s),
          (SELECT count(*) FROM dante.session_timing_current_history
             WHERE session_ref=%s AND material_state_ref=%s),
          (SELECT count(*) FROM dante.session WHERE session_ref=%s),
          (SELECT retirement_code FROM dante.material_state_retirement
             WHERE material_state_ref=%s AND recovery_suppression_ref=%s),
          (SELECT count(*) FROM dante.session_timing_absolute WHERE material_state_ref=%s),
          (SELECT count(*) FROM dante.native_current_material_state
             WHERE native_owner_ref=%s AND facet_code='session.timing'
               AND material_state_ref=%s),
          (SELECT count(*) FROM dante.session_timing_current_history
             WHERE session_ref=%s AND material_state_ref=%s)
        """,
        (
            person_ref,
            live_session_ref,
            live_state_ref,
            live_session_ref,
            live_state_ref,
            live_session_ref,
            live_state_ref,
            retired_session_ref,
            retired_state_ref,
            suppression_ref,
            retired_state_ref,
            retired_session_ref,
            retired_state_ref,
            retired_session_ref,
            retired_state_ref,
        ),
    ).fetchone()
    assert row is not None
    return tuple(row)


def test_fresh_database_reaches_the_single_repository_head(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    with psycopg.connect(
        host=provisioned_database.cluster.host,
        port=provisioned_database.cluster.port,
        dbname=provisioned_database.name,
        user=provisioned_database.cluster.admin_user,
        password=provisioned_database.cluster.admin_password,
    ) as connection:
        before = connection.execute("SELECT to_regclass('dante.alembic_version')").fetchone()
        assert before == (None,)

    script = ScriptDirectory.from_config(alembic_config)
    assert script.get_heads() == [CANDIDATE_HEAD]

    command.upgrade(alembic_config, "head")
    assert _current_revisions(provisioned_database) == {CANDIDATE_HEAD}


def test_chat_upgrade_preserves_existing_account_and_is_replayable(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, "20261218_202")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    owner = uuid7()
    with psycopg.connect(**credentials) as connection:
        connection.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (owner,),
        )
    command.upgrade(alembic_config, "20261220_203")
    chat, turn = uuid7(), uuid7()
    with psycopg.connect(**credentials) as connection:
        connection.execute(
            "INSERT INTO dante.chat_conversation VALUES (%s,%s,%s,'synthetic',false,false,false,1,%s,NULL,now())",
            (chat, owner, uuid7(), turn),
        )
        connection.execute(
            """INSERT INTO dante.chat_turn
            (turn_ref,chat_ref,request_ref,question,answer,status,model,reserved,charge,created_at)
            VALUES (%s,%s,%s,'first','second','completed','fixture',500,230,now())""",
            (turn, chat, uuid7()),
        )
    command.upgrade(alembic_config, "20261222_206")
    with psycopg.connect(**credentials) as connection:
        connection.execute("UPDATE dante.chat_turn SET timeline_action='legacy'")
    command.upgrade(alembic_config, "20261227_235")
    with psycopg.connect(**credentials) as connection:
        person = connection.execute(
            "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
            (owner, uuid7()),
        ).fetchone()
        assert person
        rev = uuid7()
        bindings = []
        for condition in ("home", "usual"):
            entry = uuid7()
            connection.execute(
                """INSERT INTO dante.memory_habit
                    (account_ref,self_person_ref,entry_ref,revision,habit,condition,minute,
                    generation,saved_at,corrected,semantic_version)
                    VALUES (%s,%s,%s,%s,'wake',%s,405,2,now(),false,1)""",
                (owner, person[0], entry, rev, condition),
            )
            bindings.append((owner, person[0], entry, rev, chat, turn))
        link = """INSERT INTO dante.memory_habit_origin
                  (account_ref,self_person_ref,entry_ref,revision,chat_ref,turn_ref)
                  VALUES (%s,%s,%s,%s,%s,%s)"""
        connection.execute(link, bindings[0])
        with pytest.raises(psycopg.errors.UniqueViolation) as old, connection.transaction():
            connection.execute(link, bindings[1])
        assert old.value.diag.constraint_name == "uq_memory_habit_source"
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as connection:
        assert connection.execute(
            "SELECT account_ref,status_code FROM dante.account"
        ).fetchall() == [(owner, "active")]
        origins = "SELECT account_ref,self_person_ref,entry_ref,revision,chat_ref,turn_ref FROM dante.memory_habit_origin"
        assert connection.execute(origins).fetchall() == bindings[:1]
        connection.execute(link, bindings[1])
        assert set(connection.execute(origins).fetchall()) == set(bindings)
        with pytest.raises(psycopg.errors.UniqueViolation) as same, connection.transaction():
            connection.execute(link, bindings[0])
        assert same.value.diag.constraint_name == "pk_memory_habit_origin"
        assert connection.execute("SELECT head_ref FROM dante.chat_conversation").fetchall() == [
            (turn,)
        ]
        assert connection.execute(
            "SELECT turn_ref,question,answer,charge,request_language,expected_head FROM dante.chat_turn"
        ).fetchall() == [(turn, "first", "second", 230, None, None)]
        assert connection.execute("SELECT count(*) FROM dante.activity_preference").fetchone() == (
            0,
        )
        assert connection.execute(
            "SELECT timeline_day,proposal_revision,timeline_action,availability_receipt,"
            "presentation_state FROM dante.chat_turn"
        ).fetchone() == (None, None, "legacy", None, None)
        assert connection.execute("SELECT count(*) FROM dante.memory_copy").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM dante.memory_period_work").fetchone() == (
            0,
        )
        assert connection.execute("SELECT count(*) FROM dante.watch_command").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM dante.private_watch").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM dante.chat_attempt").fetchone() == (0,)
    assert _current_revisions(db) == {CANDIDATE_HEAD}


def test_monthly_projection_upgrade_keeps_unrelated_answers_and_read_identity(
    provisioned_database: Any, alembic_config: Config
) -> None:
    from dante.modules.chat.activity_time import unavailable

    command.upgrade(alembic_config, "20261226_233")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    owner, chat = uuid7(), uuid7()
    bound = '{"recorded_month":"2026-03-01","activity_time":null}'
    cases = [
        ("it", "boundary", bound, unavailable(True)),
        ("en", "boundary", bound, unavailable(False)),
        ("it", "fixture", bound, "keep"),
        ("it", "boundary", '{"recorded_month":null}', "keep"),
        ("en", "boundary", "{}", "keep"),
        ("en", "boundary", None, "keep"),
    ]
    expected = {}
    with psycopg.connect(**credentials) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (owner,),
        )
        conn.execute(
            """INSERT INTO dante.chat_conversation
           (chat_ref,account_ref,client_ref,title,pinned,archived,deleted,revision,updated_at)
           VALUES (%s,%s,%s,'synthetic',false,false,false,1,now())""",
            (chat, owner, uuid7()),
        )
        for lang, model, marker, reply in cases:
            turn = uuid7()
            conn.execute(
                """INSERT INTO dante.chat_turn
             (turn_ref,chat_ref,request_ref,question,answer,status,model,reserved,charge,created_at,read_zone,request_language,presentation_state)
             VALUES (%s,%s,%s,'question',%s,'completed',%s,0,0,now(),'Europe/Rome',%s,%s)""",
                (turn, chat, uuid7(), "47 min" if reply != "keep" else reply, model, lang, marker),
            )
            expected[turn] = ("question", reply, 0, marker)
    for _ in range(2):
        command.upgrade(alembic_config, "head")
        with psycopg.connect(**credentials) as conn:
            rows = conn.execute(
                "SELECT turn_ref,question,answer,charge,presentation_state FROM dante.chat_turn WHERE chat_ref=%s",
                (chat,),
            )
            assert {r[0]: r[1:] for r in rows} == expected


def test_historical_reversible_head_round_trips_to_base_and_back(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    assert _current_revisions(provisioned_database) == {_HISTORICAL_REVERSIBLE_HEAD}

    command.downgrade(alembic_config, "base")
    assert _current_revisions(provisioned_database) == set()

    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    assert _current_revisions(provisioned_database) == {_HISTORICAL_REVERSIBLE_HEAD}


def test_existing_people_receive_empty_guards_on_upgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_208")
    with pytest.raises(RuntimeError, match="Charge movements require a forward migration"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261222_208"}
    db = provisioned_database
    kwargs = db.connection_kwargs("dante_migrator", db.cluster.migrator_password)
    with psycopg.connect(**kwargs) as conn:
        conn.execute("SET ROLE dante_owner")
        actor = conn.execute("SELECT uuidv7()").fetchone()
        assert actor
        conn.execute("INSERT INTO dante.person VALUES (%s)", actor)
        conn.execute("INSERT INTO dante.native_address VALUES (%s,'person')", actor)
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**kwargs) as conn:
        conn.execute("SET ROLE dante_owner")
        assert conn.execute(
            "SELECT membership_rev,basis_rev,epoch FROM dante.availability_guard WHERE self_person_ref=%s",
            actor,
        ).fetchone() == (1, 1, 1)


def test_availability_guard_cannot_be_removed(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_209")
    with pytest.raises(RuntimeError, match="Drain protected readers"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261222_209"}


def test_availability_routing_is_forward_only(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_210")
    with pytest.raises(
        RuntimeError, match="Availability record routing requires a forward migration"
    ):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261222_210"}


def test_protected_storage_upgrade_preserves_permission_without_backfill(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261224_228")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    with psycopg.connect(**credentials) as conn:
        for decision in (None, "grant", "pause", "resume", "revoke"):
            account = uuid7()
            conn.execute(
                "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
                (account,),
            )
            row = conn.execute(
                "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
                (account, uuid7()),
            ).fetchone()
            assert row
            if decision is not None:
                conn.execute(
                    """INSERT INTO dante.memory_health_permission
                    (account_ref, self_person_ref, revision, request_ref, previous, purpose,
                     notice_version, granted, changed_at, decision)
                    VALUES (%s,%s,%s,%s,%s,'health_proposals',1,%s,now(),%s)""",
                    (
                        account,
                        row[0],
                        uuid7(),
                        uuid7(),
                        None if decision == "grant" else uuid7(),
                        decision in {"grant", "resume"},
                        decision,
                    ),
                )
        before = conn.execute(
            "SELECT * FROM dante.memory_health_permission ORDER BY account_ref"
        ).fetchall()
        assert len(before) == 4
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as conn:
        after = conn.execute("""SELECT account_ref,self_person_ref,revision,request_ref,previous,
            purpose,notice_version,granted,changed_at,decision,store_head
            FROM dante.memory_health_permission ORDER BY account_ref""").fetchall()
        assert after == [(*original, None) for original in before]
        assert conn.execute("SELECT count(*) FROM dante.memory_health_statement").fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM dante.memory_health_receipt").fetchone() == (0,)


def test_weekday_upgrade_keeps_prior_values_and_rejects_unknown_conditions(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261224_229")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    account = uuid7()
    with psycopg.connect(**credentials) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (account,),
        )
        row = conn.execute(
            "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
            (account, uuid7()),
        ).fetchone()
        assert row
        insert = """INSERT INTO dante.memory_habit(account_ref,self_person_ref,entry_ref,revision,habit,condition,minute,generation,saved_at,corrected,semantic_version)
        VALUES (%s,%s,%s,%s,'wake',%s,405,2,now(),true,1)"""
        for condition in ("friday", "usual", "home", "office"):
            conn.execute(insert, (account, row[0], uuid7(), uuid7(), condition))
        query = "SELECT * FROM dante.memory_habit ORDER BY entry_ref"
        before = conn.execute(query).fetchall()
        assert len(before) == 4
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute(insert, (account, row[0], uuid7(), uuid7(), "monday"))
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as conn:
        assert conn.execute(query).fetchall() == before
        for condition in ("monday", "tuesday", "wednesday", "thursday", "saturday", "sunday"):
            conn.execute(insert, (account, row[0], uuid7(), uuid7(), condition))
        for invalid in ("tomorrow", "2027-01-05", "monday-office", ""):
            with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
                conn.execute(insert, (account, row[0], uuid7(), uuid7(), invalid))
        assert len(conn.execute(query).fetchall()) == 10


def test_attention_progress_upgrade_preserves_existing_receipts(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, "20261230_239")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    account, slot, topic = uuid7(), uuid7(), uuid7()
    with psycopg.connect(**credentials) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (account,),
        )
        person = conn.execute(
            "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
            (account, uuid7()),
        ).fetchone()
        assert person
        conn.execute(
            """INSERT INTO dante.attention_entry(account_ref,self_person_ref,kind,entry_ref,topic_ref,version_ref,state,basis_ref,recorded_at,changed_at,use_before)
            VALUES(%s,%s,'SLOT',%s,%s,%s,'UNKNOWN',%s,now(),now(),now()+interval '1 hour')""",
            (account, person[0], slot, topic, uuid7(), uuid7()),
        )
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as conn:
        assert conn.execute("SELECT entry_ref,state FROM dante.attention_entry").fetchall() == [
            (slot, "UNKNOWN")
        ]
        assert conn.execute("SELECT count(*) FROM dante.attention_progress").fetchone() == (0,)
        query = "INSERT INTO dante.attention_progress VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,now())"
        args = account, person[0], "PERIOD", uuid7(), topic, uuid7(), 1, uuid7(), uuid7()
        conn.execute(query, args)
        with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
            conn.execute(query, args)
        for pos, bad, error in (
            (1, uuid7(), psycopg.errors.ForeignKeyViolation),
            (2, "SAMPLE", psycopg.errors.CheckViolation),
            (6, 0, psycopg.errors.CheckViolation),
        ):
            altered: list[Any] = list(args)
            altered[pos] = bad
            with pytest.raises(error), conn.transaction():
                conn.execute(query, altered)


def test_recording_origin_upgrade_preserves_prior_editor_receipts(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    import asyncio
    from datetime import timedelta

    from dante.modules.temporal.authoring import TemporalAuthoringApplication
    from dante.modules.temporal.session_runtime import SessionApplication
    from dante.platform.database.references import NativeRef
    from dante.platform.database.runtime import create_database_runtime

    db = provisioned_database
    command.upgrade(alembic_config, "20261231_240")
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    account = uuid7()
    with psycopg.connect(**credentials) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (account,),
        )
        result = conn.execute(
            "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
            (account, uuid7()),
        ).fetchone()
        assert result
        actor = NativeRef(result[0])

    async def prior() -> UUID:
        runtime = create_database_runtime(db.runtime_settings())
        try:
            created = await TemporalAuthoringApplication(runtime.session_factory).create_activity(
                self_person_ref=actor,
                operation_id="existing:activity",
                title="Archive",
                session_capture_mode="record_and_live",
            )
            activity = created.item.subject_native_ref
            start = datetime(2026, 1, 1, 10, tzinfo=UTC)
            await SessionApplication(runtime.session_factory).write_editor(
                self_person_ref=actor,
                activity_ref=activity,
                operation_id="existing:manual",
                session_ref=None,
                expected_material_state_ref=None,
                planned_schedule_ref=None,
                started_at=start,
                ended_at=start + timedelta(minutes=33),
                pause_ranges=[],
            )
            return activity
        finally:
            await runtime.dispose()

    args = actor, asyncio.run(prior())
    with psycopg.connect(**credentials) as conn:
        rows = conn.execute(
            "SELECT * FROM dante.list_self_activity_session_editor_attempts(%s,%s)", args
        ).fetchall()
        assert len(rows) == 1
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as conn:
        query = "SELECT * FROM dante.list_self_activity_estimate_attempts(%s,%s)"
        assert conn.execute(query, args).fetchall() == [(*rows[0], "manual", False)]
        # A legacy attempt lacking a receipt cannot be assigned a capture
        # type from the shape of the interval. Discard this fixture change.
        with conn.transaction(force_rollback=True):
            conn.execute(
                "DELETE FROM dante.session_editor_operation WHERE session_ref=%s", (rows[0][0],)
            )
            assert conn.execute(query, args).fetchall() == [(*rows[0], "unknown", False)]
        assert conn.execute(query, args).fetchall() == [(*rows[0], "manual", False)]


def test_plan_watch_upgrade_does_not_infer_mandates(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20270101_241")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    with psycopg.connect(**credentials) as conn:
        assert conn.execute("select to_regclass('dante.plan_watch')").fetchone() == (None,)
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as conn:
        assert conn.execute("select count(*) from dante.plan_watch").fetchone() == (0,)
        assert (
            conn.execute("""select has_column_privilege('dante_runtime','dante.plan_watch','terms_ref','UPDATE'),
          has_table_privilege('dante_runtime','dante.plan_watch','DELETE'),
          has_column_privilege('dante_runtime','dante.plan_watch','card_ref','UPDATE')""").fetchone()
            == (False, False, True)
        )


def test_current_repository_head_refuses_downgrade_by_design(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    """Protect the current forward-only migration and its canonical schema."""
    command.upgrade(alembic_config, "head")
    assert _current_revisions(provisioned_database) == {CANDIDATE_HEAD}

    # The current forward-only head refuses rollback; older guards are
    # exercised separately at their own historical revisions.
    with pytest.raises(RuntimeError, match="Preserve owner-scoped availability reads"):
        command.downgrade(alembic_config, "-1")

    assert _current_revisions(provisioned_database) == {CANDIDATE_HEAD}


@pytest.mark.parametrize(
    ("revision", "message"),
    [
        ("20261223_221", "Preserve chat presentation evidence"),
        ("20261223_222", "Preserve conversation isolation"),
        ("20261223_223", "Preserve owner exclusions"),
        ("20261223_224", "Cannot discard explicit activity constraints"),
        ("20261224_225", "Independent personal values"),
        ("20261224_226", "Preserve personal permission withdrawals"),
        ("20261224_227", "Preserve independent health pauses"),
        ("20261224_228", "Preserve independent personal time corrections"),
        ("20261224_229", "Preserve protected personal withdrawals"),
        ("20261225_230", "Preserve independent weekday declarations"),
        ("20261225_231", "Preserve scoped routine inventory reads"),
        ("20261226_234", "Preserve private monthly projections"),
        ("20261227_235", "Preserve unresolved personal copy obligations"),
        ("20261228_236", "Preserve shared habit origins"),
        ("20261228_237", "Preserve period review leases"),
        ("20261229_238", "Preserve governed plan receipts"),
        ("20261230_239", "Preserve delegation balances and unresolved reservations"),
        ("20261231_240", "Preserve verified observation cursors"),
        ("20270101_241", "Preserve recording origin checks"),
        ("20270102_242", "Preserve plan watch receipts"),
        ("20270103_243", "Preserve shared budget recovery decisions"),
        ("20270104_244", "Preserve physical execution permits"),
        ("20270105_245", "Preserve Home quota evidence"),
        ("20270106_246", "Preserve historical Home quota access paths"),
        ("20270107_247", "Preserve watch rotation and outstanding execution permits"),
        ("20270108_248", "Preserve private watch capacity commitments"),
        ("20270109_249", "Preserve operational incident state and pending delivery"),
        ("20270110_250", "Preserve proof of unsent Home attempts"),
        ("20270111_251", "Preserve connector access decisions"),
    ],
)
def test_personal_context_migrations_still_refuse_downgrade(
    provisioned_database: Any, alembic_config: Config, revision: str, message: str
) -> None:
    command.upgrade(alembic_config, revision)
    with pytest.raises(RuntimeError, match=message):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {revision}


def test_memory_chat_outcomes_still_refuse_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261223_220")
    with pytest.raises(RuntimeError, match="Preserve memory chat outcomes"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261223_220"}


def test_connector_evidence_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261223_219")
    with pytest.raises(RuntimeError, match="Preserve connector evidence"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261223_219"}


def test_attention_controls_still_refuse_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261223_218")
    with pytest.raises(RuntimeError, match="Preserve attention controls"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261223_218"}


def test_move_receipts_still_refuse_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261223_217")
    with pytest.raises(RuntimeError, match="Preserve plan move receipts"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261223_217"}


def test_dialogue_index_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261223_216")
    with pytest.raises(RuntimeError, match="Retire the dialogue index through a forward migration"):
        command.downgrade(alembic_config, "-1")

    assert _current_revisions(provisioned_database) == {"20261223_216"}


def test_memory_head_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261223_215")
    with pytest.raises(
        RuntimeError, match="Preserve field-level memory restrictions and withdrawals"
    ):
        command.downgrade(alembic_config, "-1")

    assert _current_revisions(provisioned_database) == {"20261223_215"}


def test_home_release_requires_drained_runtime_and_turns(
    provisioned_database: Any, alembic_config: Config
) -> None:
    from pathlib import Path
    from time import monotonic, sleep

    command.upgrade(alembic_config, "20261218_202")
    db = provisioned_database
    sql = (Path(__file__).resolve().parents[5] / "infra/uat/check_home_drain.sql").read_text()
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    with psycopg.connect(**credentials, autocommit=True) as admin:
        assert admin.execute(sql).statusmessage == "DO"
    command.upgrade(alembic_config, "20261226_233")
    with psycopg.connect(**credentials, autocommit=True) as admin:

        def drained() -> bool:
            try:
                return admin.execute(sql).statusmessage == "DO"
            except psycopg.errors.ObjectInUse:
                return False

        assert drained()
        with psycopg.connect(
            **db.connection_kwargs("dante_runtime", db.cluster.runtime_password), autocommit=True
        ) as runtime:
            runtime.execute("PREPARE compatible AS SELECT minutes FROM dante.activity_preference")
            assert runtime.execute("EXECUTE compatible").fetchall() == []
            assert not drained()
        deadline = monotonic() + 3
        while not drained() and monotonic() < deadline:
            sleep(0.01)
        assert drained()
        owner, chat, turn = uuid7(), uuid7(), uuid7()
        admin.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (owner,),
        )
        admin.execute(
            """INSERT INTO dante.chat_conversation
          (chat_ref,account_ref,client_ref,title,pinned,archived,deleted,revision,updated_at)
          VALUES (%s,%s,%s,'synthetic',false,false,false,1,now())""",
            (chat, owner, uuid7()),
        )
        admin.execute(
            """INSERT INTO dante.chat_turn
         (turn_ref,chat_ref,request_ref,question,status,model,reserved,charge,created_at,request_language)
          VALUES (%s,%s,%s,'synthetic','running','fixture',0,0,now(),'it')""",
            (turn, chat, uuid7()),
        )
        assert not drained()
        assert not drained()
        admin.execute("UPDATE dante.chat_turn SET status='stopped' WHERE turn_ref=%s", (turn,))
        assert drained()
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as conn:
        assert conn.execute(sql).statusmessage == "DO"
        assert conn.execute(
            "SELECT status FROM dante.chat_turn WHERE turn_ref=%s", (turn,)
        ).fetchone() == ("stopped",)


def test_confirmed_preferences_split_without_new_consent(
    provisioned_database: Any, alembic_config: Config
) -> None:
    """Compare the real 205 reader's two levels across a DST boundary after upgrade."""
    command.upgrade(alembic_config, "20261222_214")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    account, person, target, base, exception = (uuid7() for _ in range(5))
    with psycopg.connect(**credentials) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (account,),
        )
        row = conn.execute(
            "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
            (account, person),
        ).fetchone()
        assert row
        person = row[0]
        conn.execute("INSERT INTO dante.activity VALUES (%s)", (target,))
        conn.execute(
            "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,'Synthetic',now())",
            (target, person),
        )
        conn.execute(
            """INSERT INTO dante.activity_preference VALUES
           (%s,%s,%s,false,45,'evening','Europe/Rome','2027-03-01 11:00Z',NULL,'2027-03-01 11:00Z',%s),
           (%s,%s,%s,true,NULL,'morning','Europe/Rome','2027-03-26 11:00Z','2027-03-28 22:00Z','2027-03-26 11:00Z',%s)""",
            (account, person, target, base, account, person, target, exception),
        )
        before = conn.execute(
            """SELECT temporary,minutes,period,zone_id,since_at,until_at,confirmed_at,revision
            FROM dante.activity_preference WHERE account_ref=%s ORDER BY temporary""",
            (account,),
        ).fetchall()
    # A connection pool can retain prepared plans after its last transaction.
    from psycopg import sql

    with psycopg.connect(**credentials, autocommit=True) as pool:
        pool.execute("SET ROLE dante_runtime")
        pool.execute(
            sql.SQL("""
            PREPARE old_read AS SELECT temporary,minutes,period,zone_id,since_at,until_at,confirmed_at,revision
            FROM dante.activity_preference WHERE account_ref={} AND activity_ref={} ORDER BY temporary
            """).format(account, target)
        )
        pool.execute(
            sql.SQL("""
            PREPARE old_expire AS DELETE FROM dante.activity_preference
            WHERE account_ref={} AND activity_ref={} AND temporary AND until_at<='2027-03-28 22:00Z'
            """).format(account, target)
        )
        pool.execute(
            sql.SQL("""
            PREPARE old_write AS INSERT INTO dante.activity_preference
            (account_ref,self_person_ref,activity_ref,temporary,minutes,period,zone_id,since_at,until_at,confirmed_at,revision)
            VALUES ({},{},{},true,60,NULL,'Europe/Rome','2027-03-26 11:00Z','2027-03-28 22:00Z','2027-03-26 11:00Z',{})
            """).format(account, person, target, uuid7())
        )

        def check_drained() -> None:
            with psycopg.connect(**credentials) as gate:
                gate.execute("LOCK TABLE dante.activity_preference IN ACCESS EXCLUSIVE MODE NOWAIT")

        with pool.transaction(force_rollback=True):
            assert pool.execute("EXECUTE old_read").fetchall() == before
            with pytest.raises(psycopg.errors.LockNotAvailable):
                check_drained()
            assert pool.execute("EXECUTE old_expire").rowcount == 1
            assert pool.execute("EXECUTE old_write").rowcount == 1
            assert pool.execute("EXECUTE old_read").fetchall()[1][1] == 60
        assert pool.execute("EXECUTE old_read").fetchall() == before
        check_drained()
        command.upgrade(alembic_config, "20261226_232")

        def resume_legacy(statement: str) -> None:
            with pool.transaction():
                assert (
                    pool.execute(
                        "UPDATE dante.account_application_context SET memory_paused=true WHERE account_ref=%s",
                        (account,),
                    ).rowcount
                    == 1
                )
                pool.execute(statement)

        for statement in ("EXECUTE old_read", "EXECUTE old_write", "EXECUTE old_expire"):
            with pytest.raises(psycopg.errors.UndefinedColumn):
                resume_legacy(statement)
            assert pool.execute(
                "SELECT memory_paused,memory_revision FROM dante.account_application_context WHERE account_ref=%s",
                (account,),
            ).fetchone() == (None, None)
        assert pool.execute(
            "SELECT weekly,dimension FROM dante.activity_preference WHERE account_ref=%s AND target_ref=%s ORDER BY weekly,dimension",
            (account, target),
        ).fetchall() == [(False, "minutes"), (False, "period"), (True, "period")]
    with psycopg.connect(**credentials) as conn:
        fields = conn.execute(
            "SELECT to_jsonb(p) FROM dante.activity_preference p ORDER BY field_ref"
        ).fetchall()
        assert len(fields) == 3
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**credentials) as conn:
        assert (
            conn.execute(
                """SELECT to_jsonb(p) - 'routine_ref' - 'event_ref' FROM dante.activity_preference p
            WHERE routine_ref IS NULL AND event_ref IS NULL ORDER BY field_ref"""
            ).fetchall()
            == fields
        )
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute("UPDATE dante.activity_preference SET target_ref=NULL")
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute("UPDATE dante.activity_preference SET routine_ref=target_ref")
        with pytest.raises(psycopg.errors.ForeignKeyViolation), conn.transaction():
            conn.execute(
                "UPDATE dante.activity_preference SET event_ref=target_ref,target_ref=NULL"
            )
        assert (
            conn.execute(
                """SELECT weekly,max(minutes),max(period),zone_id,since_at,ends_at,confirmed_at,revision
            FROM dante.activity_preference WHERE account_ref=%s AND target_ref=%s AND self_person_ref=%s
            AND disposition='SET' AND origin='LEGACY' AND generation=1
            GROUP BY weekly,zone_id,since_at,ends_at,confirmed_at,revision ORDER BY weekly""",
                (account, target, person),
            ).fetchall()
            == before
        )
        assert conn.execute(
            "SELECT dimension,weekly FROM dante.activity_preference ORDER BY weekly,dimension"
        ).fetchall() == [("minutes", False), ("period", False), ("period", True)]
        assert conn.execute(
            "SELECT memory_paused,memory_revision,memory_generation FROM dante.account_application_context WHERE account_ref=%s",
            (account,),
        ).fetchone() == (None, None, 1)
        assert conn.execute("SELECT count(*) FROM dante.memory_support").fetchone() == (0,)
        with pytest.raises(psycopg.errors.UndefinedColumn):
            conn.execute(
                "DELETE FROM dante.activity_preference WHERE activity_ref=%s AND temporary",
                (target,),
            )


def test_opening_still_refuses_downgrade(provisioned_database: Any, alembic_config: Config) -> None:
    command.upgrade(alembic_config, "20261222_214")
    with pytest.raises(RuntimeError, match="Preserve private notification opening evidence"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261222_214"}


def test_watch_failure_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_213")
    with pytest.raises(RuntimeError, match="Preserve independent watch failure evidence"):
        command.downgrade(alembic_config, "-1")

    assert _current_revisions(provisioned_database) == {"20261222_213"}


def test_historical_availability_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_212")
    with pytest.raises(RuntimeError, match="Preserve historical availability receipts"):
        command.downgrade(alembic_config, "-1")

    assert _current_revisions(provisioned_database) == {"20261222_212"}


def test_pending_materialization_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_211")
    with pytest.raises(RuntimeError, match="Drain materialization cycles"):
        command.downgrade(alembic_config, "-1")

    assert _current_revisions(provisioned_database) == {"20261222_211"}


def test_watch_upgrade_refuses_loss_of_pending_work(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_207")
    with pytest.raises(RuntimeError, match="Durable watch receipts require a forward migration"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261222_207"}


def test_chat_action_upgrade_preserves_committed_receipts(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261222_206")
    with pytest.raises(RuntimeError, match="Timeline actions require a forward migration"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261222_206"}


def test_preference_upgrade_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261221_205")
    with pytest.raises(RuntimeError, match="Personal preferences require a forward migration"):
        command.downgrade(alembic_config, "-1")

    assert _current_revisions(provisioned_database) == {"20261221_205"}


def test_chat_receipts_still_refuse_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261220_204")
    with pytest.raises(RuntimeError, match="Attempt receipts require a forward migration"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261220_204"}


def test_private_chat_still_refuses_downgrade(
    provisioned_database: Any, alembic_config: Config
) -> None:
    command.upgrade(alembic_config, "20261220_203")
    with pytest.raises(RuntimeError, match="Private chat requires a forward migration"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261220_203"}


def test_recurring_projection_still_refuses_downgrade(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, "20261216_198")
    with pytest.raises(
        RuntimeError, match="Recurring profile projection requires a forward migration"
    ):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261216_198"}


def test_activity_series_deletion_still_refuses_downgrade(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, "20261216_197")
    with pytest.raises(RuntimeError, match="Activity series deletion requires a forward migration"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261216_197"}


def test_staged_session_deletion_still_refuses_downgrade(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, "20261213_196")
    with pytest.raises(
        RuntimeError, match="Staged Session deletion history requires a forward migration"
    ):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261213_196"}


def test_previous_elapsed_anchor_forward_only_guard_remains_enforced(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    """Keep the historical _144 downgrade guard independently testable."""
    command.upgrade(alembic_config, "20261013_144")
    with pytest.raises(RuntimeError, match="Elapsed Recurrence anchors must remain non-null"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261013_144"}


def test_relative_recurrence_anchor_and_policy_indexes_match_current_contract(
    migrated_database: Any,
) -> None:
    """The conditional anchor shape and lookup indexes survive fresh migration."""
    with psycopg.connect(
        **migrated_database.connection_kwargs(
            "dante_migrator", migrated_database.cluster.migrator_password
        )
    ) as connection:
        connection.execute("SET ROLE dante_owner")
        for prefix in ("routine", "event"):
            elapsed = f"{prefix}_recurrence_elapsed_state"
            policy = f"{prefix}_occurrence_policy"
            nullable = connection.execute(
                "SELECT attnotnull FROM pg_attribute "
                "WHERE attrelid=%s::regclass AND attname='anchor_at'",
                (f"dante.{elapsed}",),
            ).fetchone()
            assert nullable == (False,)
            index = connection.execute(
                "SELECT indisunique, pg_get_indexdef(indexrelid) FROM pg_index "
                "WHERE indexrelid=%s::regclass",
                (f"dante.ix_{policy}_{prefix}",),
            ).fetchone()
            assert index is not None
            assert index[0] is False
            assert f"({prefix}_ref)" in index[1]
            assert "self_person_ref" not in index[1]


def test_previous_routine_replay_forward_only_guard_remains_enforced(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    """Repaired Routine replay cannot be rolled back by newer heads."""
    command.upgrade(alembic_config, "20261012_143")
    assert _current_revisions(provisioned_database) == {"20261012_143"}
    with pytest.raises(RuntimeError, match="Routine replay qualification must remain canonical"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261012_143"}


def test_previous_forward_only_review_queue_guard_remains_enforced(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    """The prior review-queue migration still refuses rollback independently."""
    command.upgrade(alembic_config, "20261011_142")
    assert _current_revisions(provisioned_database) == {"20261011_142"}
    with pytest.raises(RuntimeError, match="Owner-only derived review queue is forward-only"):
        command.downgrade(alembic_config, "-1")
    assert _current_revisions(provisioned_database) == {"20261011_142"}


def test_schedule_unschedule_downgrade_refuses_to_discard_receipts(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    person_ref = uuid7()
    activity_ref = uuid7()
    schedule_ref = uuid7()
    first_state_ref = uuid7()
    restored_state_ref = uuid7()
    connection_kwargs = provisioned_database.connection_kwargs(
        "dante_migrator",
        provisioned_database.cluster.migrator_password,
    )

    with psycopg.connect(**connection_kwargs) as connection:
        connection.execute("SET ROLE dante_owner")
        connection.execute(
            "INSERT INTO dante.person(person_ref) VALUES (%s)",
            (person_ref,),
        )
        connection.execute(
            "INSERT INTO dante.native_address(native_ref,owner_family) VALUES (%s,'person')",
            (person_ref,),
        )
        connection.execute(
            "SELECT activity_ref FROM dante.create_self_activity(%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-d-activity",
                "a" * 64,
                activity_ref,
                "B02-D guard",
            ),
        )
        connection.execute(
            "SELECT schedule_ref FROM dante.establish_self_floating_schedule"
            "(%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-d-establish",
                "b" * 64,
                activity_ref,
                schedule_ref,
                first_state_ref,
                _floating_local(2026, 9, 9, 10, 0),
                _floating_local(2026, 9, 9, 11, 0),
            ),
        )
        connection.execute(
            "SELECT schedule_ref FROM dante.unschedule_self_schedule(%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-d-unschedule",
                "c" * 64,
                schedule_ref,
                first_state_ref,
            ),
        )
        connection.execute(
            "SELECT schedule_ref FROM dante.undo_self_schedule_unschedule(%s,%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-d-undo",
                "d" * 64,
                schedule_ref,
                "migration-proof:b02-d-unschedule",
                restored_state_ref,
            ),
        )

    with pytest.raises(DBAPIError, match="B02-D downgrade refused"):
        command.downgrade(alembic_config, "20260913_22")

    assert _current_revisions(provisioned_database) == {_HISTORICAL_REVERSIBLE_HEAD}
    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        preserved = connection.execute(
            """
            SELECT
              (SELECT count(*) FROM dante.schedule_unschedule_operation
                WHERE schedule_ref=%s),
              (SELECT count(*) FROM dante.schedule_unschedule_undo_operation
                WHERE schedule_ref=%s AND material_state_ref=%s),
              (SELECT count(*) FROM dante.schedule_placement_current_history
                WHERE schedule_ref=%s),
              (SELECT count(*) FROM dante.scoped_current_material_state
                WHERE scoped_owner_ref=%s
                  AND facet_code='schedule.placement'
                  AND material_state_ref=%s)
            """,
            (
                schedule_ref,
                schedule_ref,
                restored_state_ref,
                schedule_ref,
                schedule_ref,
                restored_state_ref,
            ),
        ).fetchone()
    assert preserved == (1, 1, 2, 1)


def test_schedule_revision_downgrade_refuses_to_discard_revision_receipts(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    person_ref = uuid7()
    activity_ref = uuid7()
    schedule_ref = uuid7()
    first_state_ref = uuid7()
    revised_state_ref = uuid7()
    connection_kwargs = provisioned_database.connection_kwargs(
        "dante_migrator",
        provisioned_database.cluster.migrator_password,
    )

    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        connection.execute(
            "INSERT INTO dante.person(person_ref) VALUES (%s)",
            (person_ref,),
        )
        connection.execute(
            "INSERT INTO dante.native_address(native_ref,owner_family) VALUES (%s,'person')",
            (person_ref,),
        )
        connection.execute(
            "SELECT activity_ref FROM dante.create_self_activity(%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-c-activity",
                "a" * 64,
                activity_ref,
                "B02-C guard",
            ),
        )
        connection.execute(
            "SELECT schedule_ref FROM dante.establish_self_floating_schedule"
            "(%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-c-establish",
                "b" * 64,
                activity_ref,
                schedule_ref,
                first_state_ref,
                _floating_local(2026, 9, 9, 10, 0),
                _floating_local(2026, 9, 9, 11, 0),
            ),
        )
        revised = connection.execute(
            "SELECT schedule_ref,previous_material_state_ref,material_state_ref "
            "FROM dante.revise_self_floating_schedule"
            "(%s,%s,%s,%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-c-revise",
                "c" * 64,
                schedule_ref,
                first_state_ref,
                revised_state_ref,
                _floating_local(2026, 9, 9, 12, 0),
                _floating_local(2026, 9, 9, 13, 30),
            ),
        ).fetchone()
        assert revised == (schedule_ref, first_state_ref, revised_state_ref)

    with pytest.raises(DBAPIError, match="B02-C downgrade refused"):
        command.downgrade(alembic_config, _B02_REVISION_PARENT)

    assert _current_revisions(provisioned_database) == {_HISTORICAL_REVERSIBLE_HEAD}
    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        preserved = connection.execute(
            """
            SELECT
              (SELECT count(*) FROM dante.schedule_revision_operation
                WHERE schedule_ref=%s AND material_state_ref=%s),
              (SELECT count(*) FROM dante.scoped_current_material_state
                WHERE scoped_owner_ref=%s AND facet_code='schedule.placement'
                  AND material_state_ref=%s),
              (SELECT count(*) FROM dante.schedule_placement_current_history
                WHERE schedule_ref=%s)
            """,
            (
                schedule_ref,
                revised_state_ref,
                schedule_ref,
                revised_state_ref,
                schedule_ref,
            ),
        ).fetchone()
    assert preserved == (1, 1, 2)


def test_schedule_downgrade_refuses_to_discard_canonical_history(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    person_ref = uuid7()
    activity_ref = uuid7()
    schedule_ref = uuid7()
    material_state_ref = uuid7()
    starts_local_at = _floating_local(2026, 9, 9, 18, 0)
    ends_local_at = _floating_local(2026, 9, 9, 19, 0)
    connection_kwargs = provisioned_database.connection_kwargs(
        "dante_migrator",
        provisioned_database.cluster.migrator_password,
    )

    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        connection.execute("INSERT INTO dante.person(person_ref) VALUES (%s)", (person_ref,))
        connection.execute(
            "INSERT INTO dante.native_address(native_ref,owner_family) VALUES (%s,'person')",
            (person_ref,),
        )
        created = connection.execute(
            "SELECT activity_ref FROM dante.create_self_activity(%s,%s,%s,%s,%s)",
            (
                person_ref,
                "migration-proof:b02-activity",
                "a" * 64,
                activity_ref,
                "B02 guard",
            ),
        ).fetchone()
        assert created == (activity_ref,)
        scheduled = connection.execute(
            """
            SELECT subject_native_ref,schedule_ref,material_state_ref,starts_local_at,ends_local_at,replayed
            FROM dante.establish_self_floating_schedule(%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (
                person_ref,
                "migration-proof:b02-schedule",
                "b" * 64,
                activity_ref,
                schedule_ref,
                material_state_ref,
                starts_local_at,
                ends_local_at,
            ),
        ).fetchone()
        assert scheduled == (
            activity_ref,
            schedule_ref,
            material_state_ref,
            starts_local_at,
            ends_local_at,
            False,
        )

    with pytest.raises(DBAPIError, match="B02-A downgrade refused"):
        command.downgrade(alembic_config, _PRE_B02_HEAD)

    # A failed multi-revision downgrade may already have reverted the ACL-only child.
    # Re-upgrade to the historical reversible head and prove B02 state survived.
    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    assert _current_revisions(provisioned_database) == {_HISTORICAL_REVERSIBLE_HEAD}
    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        preserved = connection.execute(
            """
            SELECT
              (SELECT count(*) FROM dante.schedule_establish_operation
                 WHERE self_person_ref=%s AND operation_id='migration-proof:b02-schedule'
                   AND schedule_ref=%s AND material_state_ref=%s),
              (SELECT count(*) FROM dante.schedule WHERE schedule_ref=%s AND subject_native_ref=%s),
              (SELECT count(*) FROM dante.scoped_current_material_state
                 WHERE scoped_owner_ref=%s AND facet_code='schedule.placement'
                   AND material_state_ref=%s)
            """,
            (
                person_ref,
                schedule_ref,
                material_state_ref,
                schedule_ref,
                activity_ref,
                schedule_ref,
                material_state_ref,
            ),
        ).fetchone()
    assert preserved == (1, 1, 1)


def test_activity_downgrade_refuses_to_discard_canonical_intention(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    command.downgrade(alembic_config, _PRE_B02_HEAD)
    assert _current_revisions(provisioned_database) == {_PRE_B02_HEAD}

    person_ref = uuid7()
    activity_ref = uuid7()
    connection_kwargs = provisioned_database.connection_kwargs(
        "dante_migrator",
        provisioned_database.cluster.migrator_password,
    )

    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        connection.execute(
            "INSERT INTO dante.person(person_ref) VALUES (%s)",
            (person_ref,),
        )
        connection.execute(
            "INSERT INTO dante.native_address(native_ref,owner_family) VALUES (%s,'person')",
            (person_ref,),
        )
        created = connection.execute(
            """
            SELECT activity_ref,title,replayed
            FROM dante.create_self_activity(%s,%s,%s,%s,%s)
            """,
            (
                person_ref,
                "migration-proof:b01",
                "a" * 64,
                activity_ref,
                "Canonical downgrade guard",
            ),
        ).fetchone()
        assert created == (activity_ref, "Canonical downgrade guard", False)

    with pytest.raises(DBAPIError, match="B01 downgrade refused"):
        command.downgrade(alembic_config, _PRE_B01_HEAD)

    assert _current_revisions(provisioned_database) == {_PRE_B02_HEAD}
    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        preserved = connection.execute(
            """
            SELECT
              (SELECT count(*) FROM dante.activity WHERE activity_ref=%s),
              (SELECT count(*) FROM dante.native_address
                 WHERE native_ref=%s AND owner_family='activity'),
              (SELECT count(*) FROM dante.activity_intention
                 WHERE activity_ref=%s AND self_person_ref=%s),
              (SELECT count(*) FROM dante.activity_create_operation
                 WHERE activity_ref=%s AND self_person_ref=%s
                   AND operation_id='migration-proof:b01')
            """,
            (
                activity_ref,
                activity_ref,
                activity_ref,
                person_ref,
                activity_ref,
                person_ref,
            ),
        ).fetchone()
    assert preserved == (1, 1, 1, 1)


def test_context_downgrade_refuses_to_orphan_live_account_person_binding(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _HISTORICAL_REVERSIBLE_HEAD)
    assert _current_revisions(provisioned_database) == {_HISTORICAL_REVERSIBLE_HEAD}

    command.downgrade(alembic_config, _PRE_B01_HEAD)
    assert _current_revisions(provisioned_database) == {_PRE_B01_HEAD}

    account_ref = uuid7()
    person_ref = uuid7()
    created_at = datetime(2026, 9, 6, 12, 0, tzinfo=UTC)
    connection_kwargs = provisioned_database.connection_kwargs(
        "dante_migrator",
        provisioned_database.cluster.migrator_password,
    )

    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        connection.execute(
            """
            INSERT INTO dante.account(account_ref,status_code,created_at,disabled_at)
            VALUES (%s,'active',%s,NULL)
            """,
            (account_ref, created_at),
        )
        context = connection.execute(
            """
            SELECT account_ref,self_person_ref,timezone_mode,fixed_zone_id
            FROM dante.ensure_account_application_context(%s,%s)
            """,
            (account_ref, person_ref),
        ).fetchone()
        assert context == (account_ref, person_ref, "follow_device", None)

    with pytest.raises(DBAPIError, match="PV-02 downgrade refused"):
        command.downgrade(alembic_config, _PRE_VERTICAL_BASE_HEAD)

    assert _current_revisions(provisioned_database) == {_PRE_B01_HEAD}
    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        preserved = connection.execute(
            """
            SELECT
              (SELECT count(*) FROM dante.account_application_context
                 WHERE account_ref=%s AND self_person_ref=%s),
              (SELECT count(*) FROM dante.person WHERE person_ref=%s),
              (SELECT count(*) FROM dante.native_address
                 WHERE native_ref=%s AND owner_family='person')
            """,
            (account_ref, person_ref, person_ref, person_ref),
        ).fetchone()
    assert preserved == (1, 1, 1)


def test_recovery_history_remains_independently_reachable(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _RECOVERY_HEAD)
    assert _current_revisions(provisioned_database) == {_RECOVERY_HEAD}

    command.downgrade(alembic_config, _CP6_HEAD)
    assert _current_revisions(provisioned_database) == {_CP6_HEAD}

    command.upgrade(alembic_config, _RECOVERY_HEAD)
    assert _current_revisions(provisioned_database) == {_RECOVERY_HEAD}


def test_existing_access_head_converges_forward_to_current_head(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _ACCESS_HEAD)
    assert _current_revisions(provisioned_database) == {_ACCESS_HEAD}

    command.upgrade(alembic_config, "head")
    assert _current_revisions(provisioned_database) == {CANDIDATE_HEAD}


def test_existing_recovery_head_converges_forward_to_current_head(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _RECOVERY_HEAD)
    assert _current_revisions(provisioned_database) == {_RECOVERY_HEAD}

    command.upgrade(alembic_config, "head")
    assert _current_revisions(provisioned_database) == {CANDIDATE_HEAD}


def test_existing_pre_vertical_base_converges_forward_to_current_head(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, _PRE_VERTICAL_BASE_HEAD)
    assert _current_revisions(provisioned_database) == {_PRE_VERTICAL_BASE_HEAD}

    command.upgrade(alembic_config, "head")
    assert _current_revisions(provisioned_database) == {CANDIDATE_HEAD}


def test_existing_recovery_rows_survive_forward_convergence_to_current_head(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    """Prove later additions do not overwrite accepted Recovery-era rows."""

    command.upgrade(alembic_config, _RECOVERY_HEAD)
    assert _current_revisions(provisioned_database) == {_RECOVERY_HEAD}

    person_ref = uuid7()
    live_session_ref = uuid7()
    live_state_ref = uuid7()
    retired_session_ref = uuid7()
    retired_state_ref = uuid7()
    suppression_ref = uuid7()
    live_started_at = datetime(2026, 9, 4, 8, 0, tzinfo=UTC)
    retired_started_at = datetime(2026, 9, 4, 8, 5, tzinfo=UTC)
    retired_at = datetime(2026, 9, 4, 8, 10, tzinfo=UTC)

    connection_kwargs = provisioned_database.connection_kwargs(
        "dante_migrator",
        provisioned_database.cluster.migrator_password,
    )
    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        with connection.transaction():
            connection.execute(
                "INSERT INTO dante.person(person_ref) VALUES (%s)",
                (person_ref,),
            )

            for session_ref, state_ref, started_at in (
                (live_session_ref, live_state_ref, live_started_at),
                (retired_session_ref, retired_state_ref, retired_started_at),
            ):
                connection.execute(
                    "INSERT INTO dante.session(session_ref) VALUES (%s)",
                    (session_ref,),
                )
                connection.execute(
                    "INSERT INTO dante.native_address(native_ref,owner_family) "
                    "VALUES (%s,'session')",
                    (session_ref,),
                )
                connection.execute(
                    "INSERT INTO dante.material_state_address"
                    "(material_state_ref,native_owner_ref,facet_code) "
                    "VALUES (%s,%s,'session.timing')",
                    (state_ref, session_ref),
                )
                connection.execute(
                    "INSERT INTO dante.session_timing_state"
                    "(material_state_ref,session_ref,timing_form_code) "
                    "VALUES (%s,%s,'absolute')",
                    (state_ref, session_ref),
                )
                connection.execute(
                    "INSERT INTO dante.session_timing_absolute"
                    "(material_state_ref,started_at,start_precision_code) "
                    "VALUES (%s,%s,'exact')",
                    (state_ref, started_at),
                )
                connection.execute(
                    "INSERT INTO dante.native_current_material_state"
                    "(native_owner_ref,facet_code,material_state_ref) "
                    "VALUES (%s,'session.timing',%s)",
                    (session_ref, state_ref),
                )
                connection.execute(
                    "INSERT INTO dante.session_timing_current_history"
                    "(session_ref,material_state_ref,current_from_at) VALUES (%s,%s,%s)",
                    (session_ref, state_ref, started_at),
                )

        with connection.transaction():
            connection.execute(
                "INSERT INTO dante.material_state_retirement"
                "(material_state_ref,retirement_code,retired_at,recovery_suppression_ref) "
                "VALUES (%s,'redacted',%s,%s)",
                (retired_state_ref, retired_at, suppression_ref),
            )
            connection.execute(
                "DELETE FROM dante.session_timing_absolute WHERE material_state_ref=%s",
                (retired_state_ref,),
            )

        before = _recovery_row_snapshot(
            connection,
            person_ref=person_ref,
            live_session_ref=live_session_ref,
            live_state_ref=live_state_ref,
            retired_session_ref=retired_session_ref,
            retired_state_ref=retired_state_ref,
            suppression_ref=suppression_ref,
        )

    assert before == (
        1,
        1,
        live_started_at,
        1,
        1,
        1,
        "redacted",
        0,
        1,
        1,
    )

    command.upgrade(alembic_config, "head")
    assert _current_revisions(provisioned_database) == {CANDIDATE_HEAD}

    with psycopg.connect(**connection_kwargs, autocommit=True) as connection:
        connection.execute("SET ROLE dante_owner")
        after = _recovery_row_snapshot(
            connection,
            person_ref=person_ref,
            live_session_ref=live_session_ref,
            live_state_ref=live_state_ref,
            retired_session_ref=retired_session_ref,
            retired_state_ref=retired_state_ref,
            suppression_ref=suppression_ref,
        )

    assert after == before


def test_alembic_check_reports_no_dante_schema_drift_with_extensions_present(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)

    with psycopg.connect(
        host=provisioned_database.cluster.host,
        port=provisioned_database.cluster.port,
        dbname=provisioned_database.name,
        user=provisioned_database.cluster.admin_user,
        password=provisioned_database.cluster.admin_password,
    ) as connection:
        extensions = {
            str(row[0])
            for row in connection.execute(
                "SELECT extname FROM pg_extension "
                "WHERE extname IN "
                "('postgis', 'vector', 'pg_trgm', 'unaccent', 'pg_stat_statements')"
            )
        }

    assert extensions == {
        "postgis",
        "vector",
        "pg_trgm",
        "unaccent",
        "pg_stat_statements",
    }


def test_alembic_rejects_injected_non_migrator_identity(
    provisioned_database: Any,
    alembic_config: Config,
) -> None:
    alembic_config.attributes["database_url"] = provisioned_database.sqlalchemy_url(
        provisioned_database.cluster.admin_user,
        provisioned_database.cluster.admin_password,
    )

    with pytest.raises(RuntimeError, match="authenticate exactly as dante_migrator"):
        command.upgrade(alembic_config, "head")


def test_preference_upgrade_preserves_independent_dimensions_and_pause_states(
    provisioned_database: Any, alembic_config: Config
) -> None:
    from datetime import timedelta
    from itertools import product

    from psycopg.rows import dict_row

    from dante.modules.memory.rules import expiry, resolve
    from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule

    command.upgrade(alembic_config, "20261221_205")
    db = provisioned_database
    credentials = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    start = datetime(2027, 3, 26, 11, tzinfo=UTC)
    choices: tuple[tuple[int | None, str | None], ...] = (
        (None, None),
        (1, None),
        (None, "evening"),
        (1440, "afternoon"),
    )
    subjects = []
    with psycopg.connect(**credentials) as conn:
        for pause, zone in product((None, False, True), ("Europe/Rome", "Pacific/Auckland")):
            account = uuid7()
            conn.execute(
                "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
                (account,),
            )
            owner = conn.execute(
                "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
                (account, uuid7()),
            ).fetchone()
            assert owner
            person = owner[0]
            head = None if pause is None else uuid7()
            conn.execute(
                "UPDATE dante.account_application_context SET memory_paused=%s,memory_revision=%s WHERE account_ref=%s",
                (pause, head, account),
            )
            end = expiry(start, zone)
            for base, override in product(choices, repeat=2):
                target = uuid7()
                conn.execute("INSERT INTO dante.activity VALUES (%s)", (target,))
                conn.execute(
                    "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,'Synthetic',now())",
                    (target, person),
                )
                weekly = (33 if override[0] else None, "morning" if override[1] else None)
                subjects.append((account, person, target, pause, head, zone, end, base, weekly))
                for temporary, values in ((False, base), (True, weekly)):
                    if values == (None, None):
                        continue
                    conn.execute(
                        "INSERT INTO dante.activity_preference VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        (
                            account,
                            person,
                            target,
                            temporary,
                            *values,
                            zone,
                            start,
                            end if temporary else None,
                            start,
                            uuid7(),
                        ),
                    )

    command.upgrade(alembic_config, "head")
    assert _current_revisions(db) == {CANDIDATE_HEAD}
    with psycopg.connect(**credentials, row_factory=dict_row) as conn:
        for account, person, target, pause, head, zone, end, base, weekly in subjects:
            state = conn.execute(
                """SELECT memory_paused,memory_revision,memory_generation,chat_summaries,declaration_control
                   FROM dante.account_application_context WHERE account_ref=%s AND self_person_ref=%s""",
                (account, person),
            ).fetchone()
            assert state == {
                "memory_paused": pause,
                "memory_revision": head,
                "memory_generation": 1,
                "chat_summaries": None,
                "declaration_control": None,
            }
            rows = [
                Rule(**record)
                for record in conn.execute(
                    "SELECT * FROM dante.activity_preference WHERE account_ref=%s AND self_person_ref=%s AND target_ref=%s",
                    (account, person, target),
                )
            ]
            assert len(rows) == sum(v is not None for v in (*base, *weekly))
            assert all(
                r.generation == 1
                and r.origin == "LEGACY"
                and r.disposition == "SET"
                and r.zone_id == zone
                and r.since_at == r.confirmed_at == start
                and r.ends_at == (end if r.weekly else None)
                for r in rows
            )
            before = end - timedelta(microseconds=1)
            assert resolve(rows, before, start).values == (
                weekly[0] or base[0],
                weekly[1] or base[1],
            )
            assert resolve(rows, end, start).values == base
        assert conn.execute("SELECT 1 FROM dante.memory_receipt").fetchone() is None
        assert conn.execute("SELECT 1 FROM dante.memory_support").fetchone() is None


def test_charge_quarantine_upgrade_preserves_prior_exposure(
    provisioned_database: Any, alembic_config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    from tests.integration.database.watch_support import owner_scene

    command.upgrade(alembic_config, "20270102_242")
    db = provisioned_database

    async def prior() -> UUID:
        async with owner_scene(db, monkeypatch, historical_turn=True) as scene:
            with scene.admin() as conn:
                assert conn.execute(
                    "SELECT to_regclass('dante.chat_budget_control')"
                ).fetchone() == (None,)
                conn.execute(
                    """UPDATE dante.chat_turn SET status='unknown', answer=NULL,
                    charge=23,reserved=23 WHERE turn_ref=%s""",
                    (scene.origin.turn,),
                )
                conn.execute(
                    """INSERT INTO dante.chat_attempt
                    (attempt_ref,turn_ref,invocation_ref,ordinal,policy,strategy,route,model,tariff,reserved,created_at,outcome,charge,finished_at)
                    VALUES (uuidv7(),%s,uuidv7(),1,'synthetic','test',repeat('a',64),'fixture','units',23,now(),'unknown',23,now())""",
                    (scene.origin.turn,),
                )
            return scene.origin.turn

    turn = asyncio.run(prior())
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(
        **db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    ) as conn:
        assert conn.execute(
            """SELECT t.charge,a.charge,a.outcome FROM dante.chat_turn t
            JOIN dante.chat_attempt a USING (turn_ref) WHERE turn_ref=%s""",
            (turn,),
        ).fetchall() == [(23, 23, "unknown")]
        assert conn.execute("SELECT * FROM dante.chat_budget_control").fetchall() == [
            ("HOME", 0, None, False, None)
        ]
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute("UPDATE dante.chat_budget_control SET generation=1")
        conn.execute("SET LOCAL ROLE dante_runtime")
        assert conn.execute("SELECT isolated FROM dante.chat_budget_control").fetchone() == (False,)
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute("UPDATE dante.chat_budget_control SET isolated=false")


def test_execution_capacity_upgrade_preserves_isolation_without_provisioning_slots(
    provisioned_database: Any, alembic_config: Config
) -> None:
    db = provisioned_database
    command.upgrade(alembic_config, "20270103_243")
    kwargs = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    scope = uuid7()
    with psycopg.connect(**kwargs) as conn:
        conn.execute(
            "UPDATE dante.chat_budget_control SET generation=1, isolated=true, recovery_ref=%s",
            (scope,),
        )
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**kwargs) as conn:
        assert conn.execute(
            "SELECT generation, isolated, recovery_ref FROM dante.chat_budget_control"
        ).fetchall() == [(1, True, scope)]
        assert not conn.execute("SELECT 1 FROM dante.execution_pool").fetchall()
        assert not conn.execute("SELECT 1 FROM dante.execution_slot").fetchall()
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute(
                "INSERT INTO dante.execution_pool VALUES (%s,1,0,2,2,1,1,1,4,8,1)", (scope,)
            )
        conn.execute("INSERT INTO dante.execution_pool VALUES (%s,1,0,2,1,0,1,1,4,8,1)", (scope,))
        conn.execute("SET LOCAL ROLE dante_runtime")
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute("UPDATE dante.execution_pool SET controls=2")
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute(
                """INSERT INTO dante.execution_slot
                VALUES (%s,%s,%s,%s,%s,1,true,0,1,0,now(),now()+interval '1 minute')""",
                (scope, uuid7(), uuid7(), uuid7(), uuid7()),
            )


def test_quota_upgrade_keeps_historical_charges_without_inventing_an_allocation(
    provisioned_database: Any, alembic_config: Config
) -> None:
    db = provisioned_database
    command.upgrade(alembic_config, "20270104_244")
    kwargs = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    owner, chat, turn = uuid7(), uuid7(), uuid7()
    with psycopg.connect(**kwargs) as conn:
        conn.execute(
            "INSERT INTO dante.account(account_ref,status_code,created_at) VALUES (%s,'active',now())",
            (owner,),
        )
        conn.execute(
            """INSERT INTO dante.chat_conversation
          (chat_ref,account_ref,client_ref,title,pinned,archived,deleted,revision,updated_at)
          VALUES (%s,%s,%s,'synthetic',false,false,false,1,now())""",
            (chat, owner, uuid7()),
        )
        conn.execute(
            """INSERT INTO dante.chat_turn
         (turn_ref,chat_ref,request_ref,question,status,model,reserved,charge,created_at,request_language)
          VALUES (%s,%s,%s,'synthetic','unknown','fixture',14,14,now(),'it')""",
            (turn, chat, uuid7()),
        )
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**kwargs) as conn:
        assert conn.execute(
            "SELECT charge,reserved,quota_revision,quota_at FROM dante.chat_turn"
        ).fetchall() == [(14, 14, None, None)]
        assert conn.execute("SELECT * FROM dante.chat_quota_policy").fetchall() == [
            (1, None, None, None, None, None, None, None)
        ]
        for window, calls in ((0, 1), (None, 2), (4, None), (1, -1)):
            with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
                conn.execute(
                    "INSERT INTO dante.chat_quota_policy (revision,window_seconds,account_calls) VALUES (2,%s,%s)",
                    (window, calls),
                )
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute("UPDATE dante.chat_turn SET quota_revision=1")
        conn.execute("SET LOCAL ROLE dante_runtime")
        for sql in (
            "UPDATE dante.chat_quota_policy SET project_nano=1",
            "INSERT INTO dante.chat_quota_policy (revision) VALUES (2)",
            "DELETE FROM dante.chat_quota_policy",
            "UPDATE dante.chat_turn SET quota_revision=NULL",
            "UPDATE dante.chat_attempt SET quota_at=NULL",
        ):
            with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
                conn.execute(sql)


def test_watch_rotation_upgrade_preserves_unconfirmed_work_without_importing_waiters(
    provisioned_database: Any, alembic_config: Config
) -> None:
    db = provisioned_database
    command.upgrade(alembic_config, "20270106_246")
    kwargs = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    scope, owner, permit = uuid7(), uuid7(), uuid7()
    with psycopg.connect(**kwargs) as conn:
        conn.execute("INSERT INTO dante.execution_pool VALUES (%s,1,7,2,1,0,1,1,4,8,1)", (scope,))
        conn.execute(
            """INSERT INTO dante.execution_slot
          VALUES (%s,%s,%s,%s,%s,1,false,0,0,0,now()-interval '2 minutes',now()-interval '1 minute')""",
            (scope, uuid7(), permit, owner, uuid7()),
        )
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**kwargs) as conn:
        conn.execute("SET LOCAL ROLE dante_runtime")
        assert conn.execute(
            "SELECT permit,watch_service_us FROM dante.execution_slot"
        ).fetchall() == [(permit, None)]
        assert not conn.execute("SELECT 1 FROM dante.watch_rotation").fetchall()
        conn.execute(
            "INSERT INTO dante.watch_rotation VALUES (%s,%s,1,8,0,now(),NULL,NULL,NULL)",
            (scope, owner),
        )
        for change in (
            "UPDATE dante.watch_rotation SET credit=-1000001",
            "UPDATE dante.watch_rotation SET credit=1000001",
            "UPDATE dante.watch_rotation SET ticket=0",
            "UPDATE dante.watch_rotation SET expires_at='infinity'",
            "UPDATE dante.watch_rotation SET attempt=owner_ref",
        ):
            with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
                conn.execute(change)
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute("UPDATE dante.watch_rotation SET owner_ref=scope")
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute("UPDATE dante.execution_slot SET watch_service_us=1")
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute(
                """INSERT INTO dante.execution_slot
                VALUES (%s,%s,%s,%s,%s,1,true,0,0,0,now(),now()+interval '1 minute',10)""",
                (scope, uuid7(), uuid7(), owner, uuid7()),
            )


def test_calendar_upgrade_keeps_earlier_watches_unbound(
    provisioned_database: Any, alembic_config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    from tests.integration.database.watch_support import SPEC, owner_scene

    db = provisioned_database
    command.upgrade(alembic_config, "20270107_247")
    ref = uuid7()

    async def prior() -> None:
        async with owner_scene(db, monkeypatch) as s:
            envelope = await s.envelope()
            with s.admin() as conn:
                conn.execute(
                    """INSERT INTO dante.private_watch
                (account_ref,self_person_ref,watch_ref,epoch,envelope_ref,revision,state,starts_at,ends_at,duration_seconds,zone,anchor_at,cadence_seconds,deadline,node_limit,unit_limit,exam_limit,nodes,units,exams)
                VALUES (%s,%s,%s,1,%s,1,'ACTIVE',%s,%s,2700,'Europe/Rome',%s,900,%s,8,8,12,0,0,0)""",
                    (
                        *s.fence.owner.key,
                        ref,
                        envelope,
                        SPEC.starts,
                        SPEC.ends,
                        s.at,
                        SPEC.deadline,
                    ),
                )

    asyncio.run(prior())
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    kwargs = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    with psycopg.connect(**kwargs) as conn:
        assert conn.execute(
            "SELECT watch_ref,deadline,execution_scope,execution_revision,reserved_us FROM dante.private_watch"
        ).fetchall() == [(ref, SPEC.deadline, None, None, None)]
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute("UPDATE dante.private_watch SET reserved_us=1")
        conn.execute("SET LOCAL ROLE dante_runtime")
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute("UPDATE dante.private_watch SET execution_revision=7")


def test_incident_upgrade_preserves_existing_service_data_and_starts_without_alerts(
    provisioned_database: Any, alembic_config: Config
) -> None:
    db = provisioned_database
    command.upgrade(alembic_config, "20270108_248")
    kwargs = db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    with psycopg.connect(**kwargs) as conn:
        before = conn.execute("SELECT count(*) FROM dante.private_watch").fetchone()
        assert conn.execute("SELECT to_regclass('dante.service_alert')").fetchone() == (None,)
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(**kwargs) as conn:
        assert conn.execute("SELECT count(*) FROM dante.private_watch").fetchone() == before
        assert conn.execute("SELECT count(*) FROM dante.service_incident").fetchone() == (0,)
        assert conn.execute("SELECT count(*) FROM dante.service_alert").fetchone() == (0,)
        conn.execute("SET LOCAL ROLE dante_runtime")
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute("DELETE FROM dante.service_incident")
        with pytest.raises(psycopg.errors.CheckViolation), conn.transaction():
            conn.execute(
                """INSERT INTO dante.service_incident
                (environment,service_ref,owner_ref,fault,observed_at,condition,severity,impact,reconciled,inhibited)
                VALUES ('dev',%s,%s,'service',now(),'breach',1,'{}',false,false)""",
                (uuid7(), uuid7()),
            )


def test_unsent_upgrade_never_infers_non_dispatch_from_a_zero_charge(
    provisioned_database: Any, alembic_config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    from tests.integration.database.watch_support import owner_scene

    db = provisioned_database
    command.upgrade(alembic_config, "20270109_249")

    async def prior() -> UUID:
        async with owner_scene(db, monkeypatch) as scene:
            with scene.admin() as conn:
                conn.execute(
                    """UPDATE dante.chat_turn SET status='failed',answer=NULL,reserved=22,
                    charge=11 WHERE turn_ref=%s""",
                    (scene.origin.turn,),
                )
                conn.execute(
                    """INSERT INTO dante.chat_attempt
                    (attempt_ref,turn_ref,invocation_ref,ordinal,policy,strategy,route,model,tariff,reserved,
                    created_at,outcome,charge,finished_at,quota_revision,quota_at,quota_ceiling,quota_tokens)
                    SELECT uuidv7(),%s,uuidv7(),i,'synthetic','test',repeat('a',64),'fixture','units',11,
                    now(),CASE WHEN i=1 THEN 'rejected' ELSE 'unknown' END,(i-1)*11,now(),1,now(),50,20
                    FROM generate_series(1,2) i""",
                    (scene.origin.turn,),
                )
            return scene.origin.turn

    turn = asyncio.run(prior())
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(
        **db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    ) as conn:
        assert conn.execute(
            """SELECT ordinal,outcome,charge,quota_tokens FROM dante.chat_attempt
            WHERE turn_ref=%s ORDER BY ordinal""",
            (turn,),
        ).fetchall() == [(1, "rejected", 0, 20), (2, "unknown", 11, 20)]
        for invalid in range(7):
            with (
                pytest.raises(psycopg.errors.CheckViolation, match="ck_chat_attempt_outcome"),
                conn.transaction(),
            ):
                conn.execute(
                    """UPDATE dante.chat_attempt SET outcome='not_sent', charge=%s,
                       input_tokens=%s,output_tokens=%s,cached_tokens=%s,reasoning_tokens=%s,write_tokens=%s,
                       quota_revision=%s,quota_at=CASE WHEN %s THEN NULL ELSE quota_at END,
                       quota_ceiling=%s,quota_tokens=%s WHERE ordinal=1 AND turn_ref=%s""",
                    (
                        int(invalid == 0),
                        *(0 if invalid == i else None for i in range(1, 6)),
                        None if invalid == 6 else 1,
                        invalid == 6,
                        None if invalid == 6 else 50,
                        None if invalid == 6 else 20,
                        turn,
                    ),
                )


def test_connector_access_preserves_prior_evidence_and_reserves_one_key_per_connection(
    provisioned_database: Any, alembic_config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio
    from uuid import uuid7

    from tests.integration.database.watch_support import owner_scene

    db = provisioned_database
    command.upgrade(alembic_config, "20270110_250")
    link, effect = uuid7(), uuid7()
    insert = """INSERT INTO dante.connector_record
        (account_ref,self_person_ref,history_ref,connection_ref,kind,entry_ref,
         version_ref,recorded_at,changed_at,payload)
        VALUES (%s,%s,%s,%s,%s,%s,uuidv7(),now(),now(),'{"format":1}'::jsonb)"""
    select = """SELECT kind,entry_ref,version_ref,payload FROM dante.connector_record
        WHERE connection_ref=%s ORDER BY kind"""

    async def prior() -> tuple[tuple[UUID, ...], list[Any]]:
        async with owner_scene(db, monkeypatch) as scene:
            identity = (*scene.fence.owner.key, scene.fence.history, link)
            with scene.admin() as conn:
                conn.execute(insert, (*identity, "MIRROR", link))
                conn.execute(insert, (*identity, "EFFECT", effect))
                return identity, conn.execute(select, (link,)).fetchall()

    identity, before = asyncio.run(prior())
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(
        **db.connection_kwargs(db.cluster.admin_user, db.cluster.admin_password)
    ) as conn:
        assert len(before) == 2
        assert conn.execute(select, (link,)).fetchall() == before
        conn.execute(insert, (*identity, "ACCESS", link))
        with pytest.raises(psycopg.errors.UniqueViolation), conn.transaction():
            conn.execute(insert, (*identity, "ACCESS", link))
        for kind, key in (
            ("MIRROR", effect),
            ("EFFECT", link),
            ("ACCESS", effect),
            ("OTHER", link),
        ):
            with (
                pytest.raises(psycopg.errors.CheckViolation, match="ck_connector_record_kind"),
                conn.transaction(),
            ):
                conn.execute(insert, (*identity, kind, key))
        assert conn.execute(select, (link,)).fetchall()[1:] == before


def test_calendar_reader_upgrade_keeps_preexisting_placements_per_owner(
    provisioned_database: Any, alembic_config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio
    from datetime import date, time, timedelta

    from tests.integration.database.watch_support import owner_scene

    from dante.modules.temporal.event_occurrence_policy import EventOccurrencePolicyApplication
    from dante.modules.temporal.recurrence import CalendarRecurrence
    from dante.modules.temporal.recurring_authoring import RecurringAuthoringApplication
    from dante.modules.temporal.routine_occurrence_materialization import (
        RoutineOccurrenceMaterializationApplication,
    )

    db = provisioned_database
    command.upgrade(alembic_config, "20270111_251")
    day = date(2027, 3, 7)

    async def create() -> tuple[UUID, set[UUID]]:
        async with owner_scene(db, monkeypatch) as scene:
            person = scene.ctx.self_person_ref
            created = await RecurringAuthoringApplication(scene.factory).create_event(
                self_person_ref=person,
                operation_id="existing:event",
                title="Private",
                life_area_intent=None,
                recurrence=CalendarRecurrence(
                    family_code="calendar_wall_clock",
                    range_kind="open",
                    expected_occurrence_count=None,
                    effective_from=day,
                    effective_until=None,
                    pattern_code="daily",
                    interval_count=1,
                    clock_basis_code="named_zone",
                    zone_id="Europe/Rome",
                    pattern_anchor_date=None,
                    wall_times=(time(9), time(17)),
                    weekdays=(),
                    month_days=(),
                    ordinal_weekdays=(),
                    year_month_days=(),
                    nonexistent_local_time_policy="skip_civil_candidate",
                    ambiguous_local_time_policy="earlier",
                ),
            )
            await EventOccurrencePolicyApplication(scene.factory).set(
                self_person_ref=person,
                event_ref=created.source_ref,
                placement_kind="timed",
                duration_minutes=30,
                duration_days=None,
                reminder_lead_minutes=None,
            )
            await RoutineOccurrenceMaterializationApplication(scene.factory).checkpoint_window(
                self_person_ref=person,
                operation_id="existing:checkpoint",
                start_date=day,
                end_date_exclusive=day + timedelta(days=2),
                effective_zone_id="Europe/Rome",
            )
            with scene.admin() as conn:
                rows = conn.execute(
                    """SELECT g.occurrence_ref FROM dante.occurrence_generation g
                  JOIN dante.schedule s ON s.subject_native_ref=g.occurrence_ref
                  JOIN dante.schedule_current_placement c ON c.scoped_owner_ref=s.schedule_ref
                  WHERE g.source_native_ref=%s""",
                    (created.source_ref,),
                ).fetchall()
                assert len(rows) == 4
                return person, {r[0] for r in rows}

    left = asyncio.run(create())
    right = asyncio.run(create())
    assert left[1].isdisjoint(right[1])
    command.upgrade(alembic_config, "head")
    command.upgrade(alembic_config, "head")
    with psycopg.connect(
        **db.connection_kwargs("dante_runtime", db.cluster.runtime_password)
    ) as conn:
        for actor, expected in [left, right, (uuid7(), set())]:
            rows = conn.execute(
                "SELECT * FROM dante.list_self_scheduled_occurrences(%s)", (actor,)
            ).fetchall()
            assert sorted(rows) == sorted((ref,) for ref in expected)
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute("SELECT occurrence_ref FROM dante.occurrence_generation")
