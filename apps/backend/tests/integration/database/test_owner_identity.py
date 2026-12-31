"""Check the shape of AI owner keys, including constraints with unchanged names."""

import json
from pathlib import Path
from typing import Any
from uuid import uuid7

import psycopg
import pytest
from sqlalchemy import Table
from tests.integration.database.watch_support import MIN, Scenario
from tests.integration.database.watch_support import scene as scene

from dante.platform.database.metadata import Base

pytestmark = pytest.mark.postgres
_TABLES = Path(__file__).resolve().parents[5] / "docs/database/dictionary/tables"
_FAMILIES = {
    "attention",
    "availability",
    "billing",
    "capacity",
    "chat",
    "connector",
    "delegation",
    "plan_move",
    "service_incident",
    "watches",
}
_ACTION = {"NO ACTION": "a", "CASCADE": "c", "SET NULL": "n"}

_COLUMNS = """
SELECT c.relname, a.attname, format_type(a.atttypid, a.atttypmod), NOT a.attnotnull
FROM pg_class c JOIN pg_attribute a ON c.oid=a.attrelid
WHERE c.relnamespace='dante'::regnamespace AND c.relname=ANY(%s)
  AND a.attnum>0 AND NOT a.attisdropped
"""

# Compare the two ordered arrays, not sets. An exchange of two UUID columns
# is material even if the types, owner names and number of columns match.
_KEYS = """
SELECT src.relname, k.conname, k.contype,
       ARRAY(SELECT a.attname FROM unnest(k.conkey) WITH ORDINALITY AS x(n,i)
             JOIN pg_attribute a ON (a.attrelid,a.attnum)=(k.conrelid,x.n) ORDER BY i),
       ns.nspname, dst.relname,
       ARRAY(SELECT a.attname FROM unnest(k.confkey) WITH ORDINALITY AS x(n,i)
             JOIN pg_attribute a ON (a.attrelid,a.attnum)=(k.confrelid,x.n) ORDER BY i),
       CASE WHEN k.contype='f' THEN k.confdeltype END,
       CASE WHEN k.contype='f' THEN k.confupdtype END,
       k.convalidated, k.conenforced, k.condeferrable
FROM pg_constraint k JOIN pg_class src ON src.oid=k.conrelid
LEFT JOIN pg_class dst ON dst.oid=k.confrelid
LEFT JOIN pg_namespace ns ON ns.oid=dst.relnamespace
WHERE src.relnamespace='dante'::regnamespace AND src.relname=ANY(%s)
  AND k.contype IN ('p','f','u')
"""


def test_private_identities_and_relations_match_their_declared_owner(
    migrated_database: Any,
) -> None:
    mappings = {
        mapper.local_table.name: mapper.class_.__module__.rsplit(".", 1)[-1]
        for mapper in Base.registry.mappers
        if isinstance(mapper.local_table, Table)
        and mapper.class_.__module__.rsplit(".", 1)[-1] in _FAMILIES
    }
    assert set(mappings.values()) == _FAMILIES
    expected_columns = {}
    expected_keys = {}
    for table in mappings:
        entry = json.loads((_TABLES / f"{table}.json").read_text(encoding="utf-8"))
        structure = entry["structure"]
        for col in structure["columns"]:
            expected_columns[table, col["name"]] = col["postgres_type"], col["nullable"]
        for kind, keys in (
            ("p", [structure["primary_key"]]),
            ("u", structure["unique_constraints"]),
            ("f", structure["foreign_keys"]),
        ):
            for key in keys:
                target = key.get("target", {})
                expected_keys[table, key["name"]] = (
                    kind,
                    key["columns"],
                    target.get("schema"),
                    target.get("table"),
                    target.get("columns", []),
                    _ACTION[key["on_delete"]] if target else None,
                    _ACTION[key["on_update"]] if target else None,
                )

    with psycopg.connect(
        **migrated_database.connection_kwargs(
            migrated_database.cluster.admin_user, migrated_database.cluster.admin_password
        )
    ) as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        columns = {
            (table, name): (data_type, nullable)
            for table, name, data_type, nullable in db.execute(_COLUMNS, (list(mappings),))
        }
        keys = {}
        for table, name, *parts, valid, enforced, deferred in db.execute(_KEYS, (list(mappings),)):
            assert valid, (table, name)
            assert enforced, (table, name)
            assert not deferred, (table, name)
            keys[table, name] = tuple(parts)
    assert columns == expected_columns
    assert keys == expected_keys
    for (table, name), (kind, nullable) in columns.items():
        if name.endswith("_ref"):
            assert kind == "uuid", (table, name)
        if name in {"account_ref", "self_person_ref"}:
            assert not nullable
        if name.endswith("_at"):
            assert kind == "timestamp with time zone", (table, name)
        assert kind not in {"real", "double precision", "timestamp without time zone"}
    for (table, name), (category, local, _, parent, remote, _, _) in keys.items():
        if category != "f" or parent not in mappings:
            continue
        for axis in ("account_ref", "self_person_ref"):
            if (table, axis) in columns and (parent, axis) in columns:
                assert (axis, axis) in zip(local, remote, strict=True), (table, name, axis)


@pytest.mark.asyncio
async def test_plan_mandate_cannot_cross_one_dimension_of_the_epoch(scene: Scenario) -> None:
    f = scene.fence
    account, person = f.owner.key
    with scene.admin() as db:
        for scope in ((uuid7(), person), (account, uuid7())):
            with pytest.raises(psycopg.errors.ForeignKeyViolation) as failure, db.transaction():
                db.execute(
                    """INSERT INTO dante.plan_watch
                    (account_ref,self_person_ref,watch_ref,epoch,generation,history_ref,
                    terms_ref,admitted_at,deadline,cadence,state,changed_at,position)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,900,'ACTIVE',%s,0)""",
                    (
                        *scope,
                        uuid7(),
                        f.epoch,
                        f.generation,
                        f.history,
                        uuid7(),
                        scene.at,
                        scene.at + 90 * MIN,
                        scene.at,
                    ),
                )
            assert failure.value.diag.constraint_name == "fk_plan_watch_epoch"
        assert db.execute("SELECT count(*) FROM dante.plan_watch").fetchone() == (0,)
