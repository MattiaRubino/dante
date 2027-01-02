"""PostgreSQL integrity boundaries for the personal world catalog."""

from typing import Any
from uuid import UUID, uuid4, uuid7

import psycopg
import pytest
from psycopg import errors, sql
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from dante.modules.temporal.world_links import WorldChange, WorldLinks
from dante.platform.http.problem import ProblemError

pytestmark = pytest.mark.postgres

type Scope = tuple[UUID, UUID]


def _owner(database: Any) -> psycopg.Connection[Any]:
    connection = psycopg.connect(
        **database.connection_kwargs("dante_migrator", database.cluster.migrator_password),
        autocommit=True,
    )
    connection.execute("SET ROLE dante_owner")
    return connection


def _context(connection: psycopg.Connection[Any]) -> Scope:
    account, person = uuid7(), uuid7()
    connection.execute(
        "INSERT INTO dante.account(account_ref, status_code, created_at) VALUES (%s, 'active', now())",
        (account,),
    )
    row = connection.execute(
        "SELECT account_ref, self_person_ref FROM dante.ensure_account_application_context(%s, %s)",
        (account, person),
    ).fetchone()
    assert row == (account, person)
    return account, person


def _insert_world(
    connection: psycopg.Connection[Any], scope: Scope, world: UUID, page: UUID, name: str = "Corsa"
) -> None:
    connection.execute(
        """
        INSERT INTO dante.world
            (account_ref, self_person_ref, world_ref, name, search_key, icon_key, color_key,
             revision, initial_page_ref, created_at, changed_at)
        VALUES (%s, %s, %s, %s, 'corsa', 'run', '#57e0d2', 1, %s, now(), now())
        """,
        (*scope, world, name, page),
    )


def _create(connection: psycopg.Connection[Any], scope: Scope) -> tuple[UUID, UUID]:
    world, page = uuid7(), uuid7()
    with connection.transaction():
        _insert_world(connection, scope, world, page)
        connection.execute(
            """
            INSERT INTO dante.world_page
                (account_ref, self_person_ref, world_ref, page_ref, page_position, format_version)
            VALUES (%s, %s, %s, %s, 0, 1)
            """,
            (*scope, world, page),
        )
        connection.execute(
            """
            INSERT INTO dante.world_personal_state
                (account_ref, self_person_ref, world_ref, favorite, favorite_revision)
            VALUES (%s, %s, %s, false, 1)
            """,
            (*scope, world),
        )
        connection.execute(
            """
            INSERT INTO dante.world_catalog_generation AS catalog
                (account_ref, self_person_ref, generation)
            VALUES (%s, %s, 1)
            ON CONFLICT (account_ref, self_person_ref)
            DO UPDATE SET generation = catalog.generation + 1
            """,
            scope,
        )
    return world, page


def test_catalog_requires_own_initial_page_at_commit(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        scope = _context(connection)
        world, page = _create(connection, scope)
        for missing in (uuid7(), page):
            with pytest.raises(errors.ForeignKeyViolation) as failure, connection.transaction():
                _insert_world(connection, scope, uuid7(), missing)
            assert failure.value.diag.constraint_name == "fk_world_initial_page"
        with pytest.raises(errors.UniqueViolation):
            connection.execute(
                "INSERT INTO dante.world_page VALUES (%s, %s, %s, %s, 0, 1)",
                (*scope, world, uuid7()),
            )
        other, _ = _create(connection, scope)
        assert world != other
        assert connection.execute(
            """
            SELECT count(*), max(generation) FROM dante.world
            JOIN dante.world_catalog_generation USING (account_ref, self_person_ref)
            WHERE account_ref = %s AND self_person_ref = %s
            """,
            scope,
        ).fetchone() == (2, 2)


def test_catalog_rejects_mixed_owners_and_foreign_pages(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        scope, other = _context(connection), _context(connection)
        world, _ = _create(connection, scope)
        with pytest.raises(errors.ForeignKeyViolation) as failure:
            _insert_world(connection, (scope[0], other[1]), uuid7(), uuid7())
        assert failure.value.diag.constraint_name == "fk_world_context"
        with pytest.raises(errors.ForeignKeyViolation):
            connection.execute(
                "INSERT INTO dante.world_page VALUES (%s, %s, %s, %s, 1, 1)",
                (*other, world, uuid7()),
            )
        with pytest.raises(errors.ForeignKeyViolation):
            connection.execute(
                "INSERT INTO dante.world_personal_state VALUES (%s, %s, %s, true, 1, NULL)",
                (*other, world),
            )


def test_catalog_name_identity_and_separate_preference_revision(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        scope = _context(connection)
        for invalid in ("", " ", " Corsa", "Corsa\u00a0", "a\nb", "e\u0301", "x" * 61):
            with pytest.raises(errors.CheckViolation) as failure:
                _insert_world(connection, scope, uuid7(), uuid7(), invalid)
            assert failure.value.diag.constraint_name == "ck_world_name"
        with pytest.raises(errors.CheckViolation):
            _insert_world(connection, scope, uuid4(), uuid7())
        world, _ = _create(connection, scope)
        assert connection.execute(
            """
            UPDATE dante.world_personal_state SET favorite = true, favorite_revision = 2,
                last_opened_at = now()
            WHERE account_ref = %s AND self_person_ref = %s AND world_ref = %s
                AND favorite_revision = 1
            RETURNING favorite_revision
            """,
            (*scope, world),
        ).fetchone() == (2,)
        assert connection.execute(
            "SELECT revision FROM dante.world WHERE account_ref = %s AND self_person_ref = %s AND world_ref = %s",
            (*scope, world),
        ).fetchone() == (1,)


def test_removal_preserves_only_scoped_technical_evidence(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        scope = _context(connection)
        world, _ = _create(connection, scope)
        intention, preview = uuid4(), uuid4()
        key = (*scope, world)
        prepare = """
            INSERT INTO dante.world_removal_preview
                (account_ref, self_person_ref, world_ref, preview_ref, operation_id,
                 expected_revision, impact_fingerprint, created_at, expires_at)
            VALUES (%s, %s, %s, %s, %s, 1, %s, now(), now() + interval '10 minutes')
        """
        connection.execute(prepare, (*key, preview, intention, bytes(32)))
        with pytest.raises(errors.UniqueViolation):
            connection.execute(prepare, (*key, uuid4(), intention, bytes(32)))
        with pytest.raises(errors.CheckViolation):
            connection.execute(prepare, (*key, uuid4(), uuid4(), bytes(31)))
        receipt = """
            INSERT INTO dante.world_operation
                (account_ref, self_person_ref, world_ref, operation_id, command,
                 fingerprint, outcome, created_at, replay_until, expires_at)
            VALUES (%s, %s, %s, %s, %s, %s, 'removed', now(), now() + interval '1 hour',
                    now() + interval '1 day')
        """
        with pytest.raises(errors.CheckViolation):
            connection.execute(receipt, (*key, intention, "W05", bytes(32)))
        with pytest.raises(errors.ForeignKeyViolation):
            connection.execute(
                "DELETE FROM dante.world WHERE account_ref = %s AND self_person_ref = %s AND world_ref = %s",
                key,
            )
        with connection.transaction():
            for table in ("world_removal_preview", "world_personal_state", "world_page", "world"):
                deleted = connection.execute(
                    sql.SQL(
                        "DELETE FROM dante.{} WHERE account_ref = %s AND self_person_ref = %s AND world_ref = %s"
                    ).format(sql.Identifier(table)),
                    key,
                )
                assert deleted.rowcount == 1
            connection.execute(receipt, (*key, intention, "W06", bytes(32)))
        with pytest.raises(errors.UniqueViolation):
            connection.execute(receipt, (*key, intention, "W06", bytes(32)))
        assert connection.execute(
            """
            SELECT outcome FROM dante.world_operation
            WHERE account_ref = %s AND self_person_ref = %s AND operation_id = %s
            """,
            (*scope, intention),
        ).fetchone() == ("removed",)


def test_no_implicit_runtime_access_to_world_content(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        assert connection.execute("""
            SELECT has_column_privilege('dante_runtime','dante.world','name','SELECT'),
                   has_column_privilege('dante_runtime','dante.world','revision','SELECT'),
                   has_any_column_privilege('dante_runtime','dante.world','INSERT,UPDATE,REFERENCES'),
                   has_table_privilege('dante_runtime','dante.world','DELETE,TRUNCATE,TRIGGER')
        """).fetchone() == (True, False, False, False)
        for table in (
            "world_page",
            "world_personal_state",
            "world_catalog_generation",
            "world_operation",
            "world_removal_preview",
        ):
            assert connection.execute(
                """
                SELECT has_any_column_privilege('dante_runtime', %s, 'SELECT,INSERT,UPDATE,REFERENCES'),
                       has_table_privilege('dante_runtime', %s, 'DELETE,TRUNCATE,TRIGGER')
                """,
                ("dante." + table, "dante." + table),
            ).fetchone() == (False, False)


def test_receipts_are_scoped_and_reject_mixed_results(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        intent = uuid4()
        statement = """
            INSERT INTO dante.world_operation
                (account_ref, self_person_ref, world_ref, operation_id, command,
                 fingerprint, outcome, result_revision, first_page_ref, favorite, opened_at,
                 created_at, replay_until, expires_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    now(), now() + interval '1 hour', now() + interval '1 day')
        """
        for _ in range(2):
            scope = _context(connection)
            world, page = _create(connection, scope)
            key = (*scope, world)
            opened = connection.execute("SELECT now()").fetchone()
            assert opened is not None
            for command, outcome, revision, first_page, favorite, instant in (
                ("W03", "created", 1, page, None, None),
                ("W04", "unchanged", 1, None, None, None),
                ("W07", "updated", 2, None, True, None),
                ("W08", "opened", None, None, None, opened[0]),
            ):
                operation = intent if command == "W03" else uuid4()
                connection.execute(
                    statement,
                    (
                        *key,
                        operation,
                        command,
                        bytes(32),
                        outcome,
                        revision,
                        first_page,
                        favorite,
                        instant,
                    ),
                )
            for invalid in (
                ("W03", "created", None, page, None),
                ("W03", "created", 1, None, None),
                ("W04", "updated", 2, page, None),
                ("W07", "updated", 2, None, None),
                ("W08", "opened", None, None, False),
            ):
                command, outcome, rev, first_page, favorite = invalid
                with pytest.raises(errors.CheckViolation) as failure:
                    connection.execute(
                        statement,
                        (
                            *key,
                            uuid4(),
                            command,
                            bytes(32),
                            outcome,
                            rev,
                            first_page,
                            favorite,
                            None,
                        ),
                    )
                assert failure.value.diag.constraint_name == "ck_world_operation_result"


@pytest.mark.parametrize("size", [0, 1, 99, 100])
def test_world_change_has_one_bounded_ordered_selection(size: int) -> None:
    ids = [uuid7() for _ in range(size)]
    if size > 99:
        with pytest.raises(ValidationError):
            WorldChange(expected=[], refs=ids)
    else:
        assert WorldChange(expected=[], refs=ids).refs == ids
    if ids:
        with pytest.raises(ValidationError):
            WorldChange(expected=[ids[0], ids[0]], refs=[])


def test_timeline_local_override_survives_world_deletion(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        scope = _context(connection)
        first, _ = _create(connection, scope)
        second, _ = _create(connection, scope)
        other, _ = _create(connection, _context(connection))
        # An isolated native identity is sufficient to check immediate FKs.
        # Roll back before deferred generation provenance would be required.
        with connection.transaction(force_rollback=True):
            target = uuid7()
            connection.execute("INSERT INTO dante.occurrence(occurrence_ref) VALUES(%s)", (target,))

            def attach(slot: int, world: UUID | None) -> None:
                connection.execute(
                    """INSERT INTO dante.world_timeline_link
                 (account_ref,self_person_ref,kind,target_ref,slot,world_ref,occurrence_ref)
                 VALUES(%s,%s,'occurrence',%s,%s,%s,%s)""",
                    (*scope, target, slot, world, target),
                )

            attach(0, None)
            attach(1, first)
            attach(2, second)
            with pytest.raises(errors.UniqueViolation), connection.transaction():
                attach(3, first)
            with pytest.raises(errors.ForeignKeyViolation), connection.transaction():
                attach(3, other)
            with pytest.raises(errors.CheckViolation), connection.transaction():
                attach(100, first)
            for world, expected in [(first, [(None,), (second,)]), (second, [(None,)])]:
                for table in ("world_personal_state", "world_page", "world"):
                    connection.execute(
                        sql.SQL(
                            "DELETE FROM dante.{} WHERE account_ref=%s AND self_person_ref=%s AND world_ref=%s"
                        ).format(sql.Identifier(table)),
                        (*scope, world),
                    )
                assert (
                    connection.execute(
                        "SELECT world_ref FROM dante.world_timeline_link WHERE target_ref=%s ORDER BY slot",
                        (target,),
                    ).fetchall()
                    == expected
                )
            assert connection.execute(
                "SELECT occurrence_ref FROM dante.occurrence WHERE occurrence_ref=%s", (target,)
            ).fetchone() == (target,)


@pytest.mark.asyncio
async def test_world_links_transaction_and_ownership(migrated_database: Any) -> None:
    with _owner(migrated_database) as connection:
        account, actor = scope = _context(connection)
        first, _ = _create(connection, scope)
        second, _ = _create(connection, scope)
        other, _ = _create(connection, _context(connection))
    kwargs = migrated_database.connection_kwargs(
        "dante_migrator", migrated_database.cluster.migrator_password
    )
    engine = create_async_engine("postgresql+psycopg://", connect_args=kwargs)
    try:
        async with AsyncSession(engine) as session:
            await session.execute(text("SET LOCAL ROLE dante_owner"))
            ref = uuid7()
            await session.execute(
                text("INSERT INTO dante.occurrence(occurrence_ref) VALUES(:ref)"), {"ref": ref}
            )
            links = WorldLinks(session, account, actor)
            catalog = await links.catalog(None, None)
            assert {w.id for w in catalog.items} == {first, second}
            assert catalog.selected == []
            event = uuid7()
            await session.execute(
                text("INSERT INTO dante.event(event_ref) VALUES(:ref)"), {"ref": event}
            )
            await session.execute(
                text("""
                INSERT INTO dante.event_expectation(event_ref,self_person_ref,title,created_at)
                VALUES(:ref,:actor,'Viaggio',now())"""),
                {"ref": event, "actor": actor},
            )
            await links.edit("event", event, WorldChange(expected=[], refs=[second, first]))
            assert (await links.catalog("event", event)).selected == [second, first]
            with pytest.raises(ProblemError):
                await links.edit("event", event, WorldChange(expected=[first], refs=[]))
            with pytest.raises(ProblemError):
                await WorldLinks(session, uuid7(), uuid7()).catalog("event", event)
            assert (await links.catalog("event", event)).selected == [second, first]
            await links.edit("event", event, WorldChange(expected=[second, first], refs=[]))
            assert (await links.catalog("event", event)).selected == []
            await links.replace("occurrence", ref, [second, first])
            assert await links._read("occurrence", ref) == [None, second, first]
            with pytest.raises(ProblemError) as failure:
                await links.replace("occurrence", ref, [first, other])
            assert failure.value.status == 409
            assert await links._read("occurrence", ref) == [None, second, first]
            await links.replace("occurrence", ref, [])
            assert await links._read("occurrence", ref) == [None]
            await session.rollback()
            await session.execute(text("SET LOCAL ROLE dante_owner"))
            assert await links._read("occurrence", ref) == []
    finally:
        await engine.dispose()
