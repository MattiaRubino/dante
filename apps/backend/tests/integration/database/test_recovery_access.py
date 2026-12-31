"""Effective permissions for a recovery baseline on disposable PostgreSQL."""

import asyncio
import json
from pathlib import Path
from typing import Any

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from tests.integration.database.watch_support import owner_scene

from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.actual_runtime import ActualApplication, ActualRealizationView
from dante.modules.temporal.life_area import LifeAreaApplication
from dante.platform.recovery.restore_catalog import ACCESS_QUERY

pytestmark = pytest.mark.postgres

_DICTIONARY = Path(__file__).resolve().parents[5] / "docs/database/dictionary"
_ROLES = ("dante_runtime", "dante_migrator", "dante_observer")
type Right = tuple[str, str, str, str, str, bool]


def _expected() -> set[Right]:
    counts = json.loads((_DICTIONARY / "scope.json").read_text(encoding="utf-8"))[
        "current_materialization"
    ]["standalone_entries"]
    expected: set[Right] = set()
    for family in ("tables", "views", "routines"):
        paths = list((_DICTIONARY / family).glob("*.json"))
        assert len(paths) == counts[family]
        for path in paths:
            entry = json.loads(path.read_text(encoding="utf-8"))
            security = entry["security"]
            name = entry["object"]["name"]
            expected.add((family, name, security["owner_role"], "OWNER", "", False))
            if family == "routines":
                routine = entry["structure"]["routine"]
                expected.add(
                    (
                        family,
                        name,
                        "",
                        routine["security"],
                        ",".join(routine["function_search_path"]),
                        False,
                    )
                )
            for grant in security["expected_grants"]:
                for column in grant["columns"] or [""]:
                    expected.add(
                        (
                            family,
                            name,
                            grant["grantee"],
                            grant["privilege"],
                            column,
                            grant["grant_option"],
                        )
                    )
    assert sum(right[3] == "OWNER" for right in expected) == counts["total"]
    return expected


# One snapshot. Effective checks include inherited and PUBLIC rights. Only emit
# column deltas relative to the table grant, including extra delegation rights.
_MATRIX = """
WITH roles AS (
    SELECT oid, rolname::text AS who FROM pg_roles WHERE rolname=ANY(%s)
), relations AS MATERIALIZED (
    SELECT c.oid, c.relname::text AS name, c.relowner,
           CASE WHEN relkind='v' THEN 'views' ELSE 'tables' END AS family
      FROM pg_class c
     WHERE c.relnamespace='dante'::regnamespace AND relkind IN ('r','p','v','m')
       AND relname <> 'alembic_version'
), routines AS MATERIALIZED (
    SELECT p.oid, p.proname::text AS name, p.proowner, p.prosecdef, p.proconfig
      FROM pg_proc p WHERE p.pronamespace='dante'::regnamespace
), rights AS MATERIALIZED (
    SELECT t.*, r.oid AS actor, r.who, p,
           has_table_privilege(r.oid,t.oid,p) AS permitted,
           has_table_privilege(r.oid,t.oid,p||' WITH GRANT OPTION') AS grantable
      FROM relations t CROSS JOIN roles r
      CROSS JOIN unnest(ARRAY['SELECT','INSERT','UPDATE','REFERENCES','DELETE',
                              'TRUNCATE','TRIGGER','MAINTAIN']) p
)
SELECT family, name, pg_get_userbyid(relowner)::text, 'OWNER', '', false FROM relations
UNION ALL
SELECT 'routines', name, pg_get_userbyid(proowner)::text, 'OWNER', '', false FROM routines
UNION ALL
SELECT 'routines', name, '', CASE WHEN prosecdef THEN 'DEFINER' ELSE 'INVOKER' END,
       coalesce((SELECT replace(substr(setting,13), ', ', ',') FROM unnest(proconfig) setting
                  WHERE starts_with(setting, 'search_path=')), ''), false
  FROM routines
UNION ALL
SELECT family, name, who, p, '', grantable FROM rights WHERE permitted
UNION ALL
SELECT family, name, who, p, a.attname::text, flags.delegable
  FROM (SELECT * FROM rights WHERE p IN ('SELECT','INSERT','UPDATE','REFERENCES')) x
  JOIN pg_attribute a ON a.attrelid=x.oid AND a.attnum>0 AND NOT a.attisdropped
 CROSS JOIN LATERAL (
     SELECT has_column_privilege(actor,x.oid,a.attnum,p||' WITH GRANT OPTION') AS delegable
 ) flags
 WHERE (NOT permitted AND has_column_privilege(actor,x.oid,a.attnum,p))
    OR (NOT grantable AND flags.delegable)
UNION ALL
SELECT 'routines', f.name, who, 'EXECUTE', '',
       has_function_privilege(r.oid,f.oid,'EXECUTE WITH GRANT OPTION')
  FROM routines f CROSS JOIN roles r
 WHERE has_function_privilege(r.oid,f.oid,'EXECUTE')
"""


def _observed(conn: psycopg.Connection[Any]) -> set[Right]:
    rows = conn.execute(_MATRIX, (list(_ROLES),)).fetchall()
    # The Dictionary uses one name per function. Never collapse an overload.
    assert len(rows) == len(set(rows))
    return set(rows)


def test_recovery_access_matches_the_current_dictionary(migrated_database: Any) -> None:
    expected = _expected()
    cluster = migrated_database.cluster
    with psycopg.connect(
        **migrated_database.connection_kwargs(cluster.admin_user, cluster.admin_password)
    ) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        conn.execute("SET LOCAL search_path = pg_catalog, pg_temp")
        access = conn.execute(ACCESS_QUERY).fetchone()
        assert access
        assert access[0]
        observed = _observed(conn)
        assert observed == expected
        with conn.transaction(force_rollback=True):
            conn.execute("REVOKE SELECT ON dante.watch_check FROM dante_runtime")
            conn.execute("REVOKE UPDATE(answer) ON dante.chat_turn FROM dante_runtime")
            conn.execute("REVOKE SELECT ON dante.session_current_timing FROM dante_runtime")
            conn.execute(
                "REVOKE EXECUTE ON FUNCTION dante.list_self_scheduled_occurrences(uuid) FROM dante_runtime"
            )
            assert conn.execute(ACCESS_QUERY).fetchone() == access
            reduced = _observed(conn)
            assert reduced < expected
            assert expected - reduced == {
                ("tables", "watch_check", "dante_runtime", "SELECT", "", False),
                ("tables", "chat_turn", "dante_runtime", "UPDATE", "answer", False),
                ("views", "session_current_timing", "dante_runtime", "SELECT", "", False),
                (
                    "routines",
                    "list_self_scheduled_occurrences",
                    "dante_runtime",
                    "EXECUTE",
                    "",
                    False,
                ),
            }
        assert _observed(conn) == expected


@pytest.mark.asyncio
async def test_actual_receipt_upgrade_removes_only_the_migrator_read(
    provisioned_database: Any,
    alembic_config: Config,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = provisioned_database
    await asyncio.to_thread(command.upgrade, alembic_config, "20270112_252")
    async with owner_scene(db, monkeypatch) as scene:
        person = scene.ctx.self_person_ref
        area = (
            await LifeAreaApplication(scene.factory).create(
                self_person_ref=person, operation_id="receipt:area", name="Fieldwork"
            )
        ).area
        activity = (
            await TemporalActivityApplication(scene.factory).create_activity(
                self_person_ref=person,
                operation_id="receipt:activity",
                title="Field notes",
                life_area_ref=area.life_area_ref,
            )
        ).activity
        actuals = ActualApplication(scene.factory)

        async def record() -> ActualRealizationView:
            return await actuals.record(
                self_person_ref=person,
                operation_id="receipt:before-upgrade",
                subject_kind="activity",
                subject_native_ref=activity.activity_ref,
                realization_occurred=True,
                expected_material_state_ref=None,
            )

        original = await record()
        assert not original.replayed
        with scene.admin() as conn:
            before = _observed(conn)
            receipt = conn.execute("SELECT * FROM dante.actual_realization_operation").fetchall()
            assert len(receipt) == 1
        right = ("tables", "actual_realization_operation", "dante_migrator", "SELECT", "", False)
        assert right in before
        # The second invocation must leave both the receipt and the ACL unchanged.
        for _ in range(2):
            await asyncio.to_thread(command.upgrade, alembic_config, "head")
            with scene.admin() as conn:
                assert _observed(conn) == before - {right}
                assert (
                    conn.execute("SELECT * FROM dante.actual_realization_operation").fetchall()
                    == receipt
                )
            replay = await record()
            assert replay.replayed
            assert replay.actual_ref == original.actual_ref
            assert replay.material_state_ref == original.material_state_ref
        with psycopg.connect(
            **db.connection_kwargs("dante_migrator", db.cluster.migrator_password)
        ) as conn:
            assert conn.execute(
                "SELECT current_user, has_schema_privilege('dante','USAGE')"
            ).fetchone() == ("dante_migrator", False)
            with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
                conn.execute("SELECT 1 FROM dante.actual_realization_operation LIMIT 1")
            conn.execute("SET LOCAL ROLE dante_owner")
            assert (
                conn.execute("SELECT * FROM dante.actual_realization_operation").fetchall()
                == receipt
            )
