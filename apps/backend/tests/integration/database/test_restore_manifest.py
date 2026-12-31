"""Physical point-in-time recovery of a real move and private notice in the disposable fixture."""

import asyncio
import json
import re
import subprocess
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid7

import pytest
from sqlalchemy import select
from tests.integration.database.catalog_support import CANDIDATE_HEAD
from tests.integration.database.watch_support import (
    MIN,
    SPEC,
    Scenario,
    materialize_routine,
    owner_scene,
)

from dante.modules.chat import move_receipt
from dante.modules.chat.contracts import ChatChange, ChatSend
from dante.modules.chat.history import change
from dante.modules.chat.restore import READER_VERSION, RetiredChat, withdrawal_check
from dante.modules.chat.service import admit
from dante.modules.intelligence.application.capacity import Schedule
from dante.modules.watches.authority import WorkError
from dante.modules.watches.resumption import check_clocks
from dante.platform.database.mappings.chat import ChatConversationRow
from dante.platform.database.mappings.plan_move import PlanMoveReceiptRow
from dante.platform.recovery.incident import Timeline, measure
from dante.platform.recovery.restore_catalog import ACCESS_QUERY, CATALOG_QUERY, RECOVERY_EVIDENCE
from dante.platform.recovery.restore_manifest import (
    Backup,
    Build,
    Inventory,
    Manifest,
    Point,
    Replay,
    assess,
    lsn,
    observed_point,
)

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


def _inside(container: str, script: str, *args: str) -> str:
    """Only the disposable PostgreSQL container. No host paths or shell substitutions."""
    if not re.fullmatch(r"dante-pytest-[0-9a-f]{12}", container):
        raise ValueError("not_disposable")
    result = subprocess.run(  # noqa: S603
        ["docker", "exec", "-i", "--user", "postgres", container, "sh", "-eu", "-s", "--", *args],  # noqa: S607
        input=script,
        capture_output=True,
        text=True,
        timeout=150,
        check=False,
    )
    if result.returncode:
        pytest.fail(result.stderr[-1400:])
    return result.stdout.strip()


_COPY = """
umask 077
root=$(mktemp -d)
mkdir "$root/full" "$root/gap"
pg_basebackup -U postgres -D "$root/base" -X stream -c fast
pg_verifybackup "$root/base" >&2
echo "$root"
cat "$root/base/backup_manifest"
"""

# Each directory exists only in the throw-away container's writable layer.
# Only complete segments are copied, and one is deliberately omitted from gap.
_ARCHIVE = """
root=$1
missing=$2
shift 2
for file do
    cp "$PGDATA/pg_wal/$file" "$root/full/$file"
    cmp "$PGDATA/pg_wal/$file" "$root/full/$file"
    if test "$file" != "$missing"; then
        ln "$root/full/$file" "$root/gap/$file"
    fi
done
for dir in full gap; do
    for path in "$root/$dir/"*; do
        echo "$dir $(basename "$path") $(stat -c %s "$path")"
    done
done
"""

_RESTORE = """
root=$1
db=$2
target=$3
line=$4
archive=$5
data=$(mktemp -d "$root/target.XXXXXXXX")
cp -a "$root/base/." "$data/"
touch "$data/recovery.signal"
cat >> "$data/postgresql.auto.conf" <<CONFIG
listen_addresses = ''
unix_socket_directories = '$data'
archive_mode = off
hot_standby = off
shared_preload_libraries = 'pg_stat_statements'
restore_command = 'cp $root/$archive/%f %p'
recovery_target_timeline = '$line'
recovery_target_name = '$target'
recovery_target_action = 'promote'
CONFIG
trap 'if test -f "$data/postmaster.pid"; then pg_ctl -D "$data" -m fast -w stop >&2; fi' EXIT
# pg_ctl can return while the startup process is still replaying.
pg_ctl -D "$data" -l "$data/server.log" -W start >&2
attempt=0
while ! grep -Fq 'database system is ready to accept connections' "$data/server.log" 2>/dev/null; do
    if grep -Fq 'database system is shut down' "$data/server.log" || test "$attempt" -ge 800; then
        break
    fi
    attempt=$((attempt + 1))
    sleep 0.1
done
if ! pg_isready -q -h "$data" -U postgres -d "$db"; then
    if grep -Fq 'recovery ended before configured recovery target was reached' "$data/server.log"; then
        echo incomplete
        exit 0
    fi
    tail -n 12 "$data/server.log" >&2
    exit 1
fi
if ! grep -F 'restore point' "$data/server.log" | grep -Fq "$target"; then
    tail -n 18 "$data/server.log" >&2
    exit 1
fi
psql -X -U postgres -h "$data" -d "$db" -qAt -v ON_ERROR_STOP=1 <<'SQL'
CHECKPOINT;
SET search_path = pg_catalog, pg_temp;
SELECT json_build_object(
    'name', current_setting('recovery_target_name'),
    'timeline', (SELECT timeline_id FROM pg_control_checkpoint()),
    'history', (SELECT pg_read_file('pg_wal/'||upper(lpad(to_hex(timeline_id),8,'0'))||'.history')
                FROM pg_control_checkpoint()),
    'catalog', (CATALOG_QUERY),
    'access', (ACCESS_QUERY),
    'cluster', (SELECT system_identifier::text FROM pg_control_system()),
    'end', pg_last_wal_replay_lsn()::text,
    'promoted', NOT pg_is_in_recovery(),
    'archive', current_setting('archive_mode'),
    'listen', current_setting('listen_addresses'),
    'version', current_setting('server_version_num'),
    'schema', (SELECT version_num FROM dante.alembic_version),
    'extensions', (SELECT json_object_agg(extname,extversion) FROM pg_extension),
    'withdrawn', (WITHDRAWAL_QUERY),
    'clock', clock_timestamp(),
    'watches', (SELECT json_agg(json_build_array(
       w.watch_ref,w.deadline,c.due_at,c.state,c.generation
    )) FROM dante.private_watch w JOIN dante.watch_check c
       USING (account_ref,self_person_ref,watch_ref,revision) WHERE w.state='ACTIVE'),
    'alerts', (SELECT count(*) FROM dante.watch_publication),
    'habits', (SELECT json_agg(json_build_array(entry_ref,revision,minute)) FROM dante.memory_habit),
    'origins', (SELECT count(*) FROM dante.memory_habit_origin),
    'receipts', (SELECT json_agg(json_build_array(
       r.operation_id,r.result_state,r.notice_state,r.card_ref,r.opened_at IS NOT NULL,c.material_state_ref
    ) ORDER BY r.committed_at) FROM dante.plan_move_receipt r JOIN dante.schedule_current_placement c
         ON c.scoped_owner_ref=r.schedule_ref)
);
SQL
"""


def _point(s: Scenario, name: str) -> int:
    with s.admin() as db:
        end = db.execute("SELECT pg_create_restore_point(%s)::text", (name,)).fetchone()
        assert end
        db.execute("SELECT pg_switch_wal()")
        return lsn(end[0])


async def test_named_replay_requires_contiguous_wal_and_preserves_delivery(
    migrated_database: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Place the first check before the copy, with an absolute deadline well
    # beyond the entire rehearsal. Use the restored server's own clock below.
    start = datetime.now(UTC) - 16 * MIN
    async with owner_scene(migrated_database, monkeypatch, watch_start=start) as s:
        await _replay(s)


async def _replay(s: Scenario) -> None:
    mandate = replace(
        SPEC, starts=s.at + 180 * MIN, ends=s.at + 360 * MIN, deadline=s.at + 120 * MIN
    )
    watch = await s.submit(await s.envelope(mandate), mandate)
    container = s.db.cluster.container_name
    day = datetime.now(UTC).date() + timedelta(days=12)
    await materialize_routine(s, day, "Laboratorio", s.ctx.effective_zone_id)
    head = s.origin.turn

    async def send(question: str, *, moved: bool) -> UUID:
        request = ChatSend(id=s.chat, request=uuid7(), head=head, parent=head, question=question)
        async with s.factory.begin() as db:
            response, job = await admit(
                db, s.ctx.principal, request, 3600, identity=s.ctx, notices_available=True
            )
            assert job is None
            assert response.timeline_changed is moved
            assert response.turn
            return response.turn

    head = await send("A casa pranzo alle 12", moved=False)
    with s.admin() as admin:
        (habit,) = admin.execute(
            "SELECT entry_ref,revision,minute FROM dante.memory_habit"
        ).fetchall()
        assert habit[2] == 720
    head = await send(
        f"Sposta solo Laboratorio del {day} alle 13:15. Mandami una notifica", moved=False
    )
    raw = await asyncio.to_thread(_inside, container, _COPY)
    root, payload = raw.split("\n", 1)
    assert re.fullmatch(r"/tmp/tmp\.[a-zA-Z0-9]+", root)  # noqa: S108 - validate mktemp output only
    manifest = json.loads(payload)
    (wal_range,) = manifest["WAL-Ranges"]
    with s.admin() as admin:
        metadata = admin.execute("""SELECT system_identifier,pg_size_bytes(current_setting('wal_segment_size')),
            current_setting('server_version_num'),(SELECT version_num FROM dante.alembic_version)
            FROM pg_control_system()""").fetchone()
        assert metadata
        cluster, size, version, schema = metadata
        extensions = admin.execute("SELECT extname,extversion FROM pg_extension").fetchall()
        admin.execute("SET LOCAL search_path = pg_catalog, pg_temp")
        catalog = admin.execute(RECOVERY_EVIDENCE).fetchone()
        assert catalog
        assert catalog[0]
        assert catalog[1]
        assert schema == CANDIDATE_HEAD
    assert int(manifest["System-Identifier"]) == cluster
    base = Backup(uuid7(), cluster, wal_range["Timeline"], lsn(wal_range["End-LSN"]), size)
    build = Build(
        int(version),
        frozenset(extensions),
        schema,
        "private-move-reader-v1",
        catalog[0],
        catalog[1],
    )
    head = await send("Confermo", moved=True)
    async with s.factory.begin() as db:
        row = (await db.scalars(select(PlanMoveReceiptRow))).one()
        assert row.notice_state == "PENDING"
        assert row.operation_id == f"chat:{head}"
        result = str(row.result_state)
    first = head
    before = Point(base, "before_delivery", _point(s, "before_delivery"))
    middle = _point(s, "intermediate_segment")
    (publication,) = await move_receipt.recover(s.factory, s.ctx, 3600)
    assert publication.card
    after = Point(base, "after_delivery", _point(s, "after_delivery"))
    async with s.factory.begin() as db:
        (opened,) = await move_receipt.cards(db, s.ctx, 3600, open_ref=publication.card)
        assert opened.opened

    head = await send(f"Sposta solo Laboratorio del {day} alle 15:40", moved=False)
    head = await send("Confermo", moved=True)
    async with s.factory.begin() as db:
        latest = str(
            (
                await db.scalars(
                    select(PlanMoveReceiptRow.result_state).where(
                        PlanMoveReceiptRow.operation_id == f"chat:{head}"
                    )
                )
            ).one()
        )
        assert latest != result
        chat = (
            await db.scalars(
                select(ChatConversationRow).where(ChatConversationRow.client_ref == s.chat)
            )
        ).one()
        proof = RetiredChat(
            s.ctx.principal.account_ref,
            s.ctx.self_person_ref,
            chat.chat_ref,
            s.chat,
            chat.revision + 1,
        )
        await change(
            db,
            proof.account,
            ChatChange(id=s.chat, action="delete", turn=head, revision=chat.revision),
        )
    async with s.factory.begin() as db:
        assert await db.scalar(withdrawal_check(proof)) is True
        for other in (
            replace(proof, revision=proof.revision - 1),
            replace(proof, account=uuid7()),
            replace(proof, person=uuid7()),
            replace(proof, client=uuid7()),
            replace(proof, chat=uuid7()),
        ):
            assert await db.scalar(withdrawal_check(other)) is False
    final = Point(base, "after_withdrawal", _point(s, "after_withdrawal"))
    # psql on the private socket. Only the fixture's UUIDs and integer revision are bound.
    query = withdrawal_check(proof).compile(compile_kwargs={"literal_binds": True})
    script = (
        _RESTORE.replace("WITHDRAWAL_QUERY", str(query))
        .replace("CATALOG_QUERY", CATALOG_QUERY)
        .replace("ACCESS_QUERY", ACCESS_QUERY)
    )

    missing = base.filename((middle - 1) // size)
    needed = [base.filename(i) for i in range(base.end // size, (final.end - 1) // size + 1)]
    assert missing in needed[1:-1]
    output = await asyncio.to_thread(_inside, container, _ARCHIVE, root, missing, *needed)
    files: dict[str, set[str]] = {"full": set(), "gap": set()}
    for line in output.splitlines():
        folder, filename, length = line.split()
        assert int(length) == size
        files[folder].add(filename)
    assert files["full"] == set(needed)
    assert files["gap"] == set(needed) - {missing}

    async def restore(target: Point, folder: str, state: str | None) -> None:
        archive = Inventory(base, True, frozenset(files[folder]))
        request = Manifest(target, build, ())
        check = assess(request, archive, None)
        assert not check.database_matched
        # The rehearsal starts on the source clock. No live incident is inferred.
        with s.admin() as db:
            started = db.execute("SELECT clock_timestamp()").fetchone()
            assert started
        event = Timeline(target, watch.watch, started[0], started[0], started[0])
        # Run the deliberately impossible target only in this negative rehearsal.
        output = await asyncio.to_thread(
            _inside, container, script, root, s.db.name, target.name, str(base.timeline), folder
        )
        if state is None:
            assert check.first_missing == missing
            assert check.uncovered_bytes == target.end - ((middle - 1) // size) * size
            assert output == "incomplete"
            return
        assert check.first_missing is None
        data = json.loads(output)
        assert data["promoted"]
        assert data["archive"] == "off"
        assert data["listen"] == ""
        assert data["catalog"] == catalog[0]
        assert data["access"] == catalog[1]
        point = observed_point(
            base,
            cluster=int(data["cluster"]),
            promoted_timeline=data["timeline"],
            history=data["history"],
            name=data["name"],
            replay_end=data["end"],
        )
        observed = Build(
            int(data["version"]),
            frozenset(data["extensions"].items()),
            data["schema"],
            READER_VERSION,
            data["catalog"],
            data["access"],
        )
        replay = Replay(point, observed, frozenset(), frozenset())
        matched = assess(request, archive, replay)
        assert matched.database_matched
        card = str(publication.card) if state == "PUBLISHED" else None
        assert data["habits"] == [[str(habit[0]), str(habit[1]), habit[2]]]
        assert data["withdrawn"] is (target == final)
        # Rehearse only the timing veto. No worker, authority or publication
        # on the promoted copy. Inject skew without changing any system clock.
        ((ref, deadline, due, status, generation),) = data["watches"]
        assert (ref, status, generation, data["alerts"]) == (str(watch.watch), "DUE", 0, 0)
        observed_at = datetime.fromisoformat(data["clock"])
        report = measure(
            matched,
            replace(event, database_ready=observed_at),
            sources=frozenset({base.ref}),
            last_intact={},
            lost=frozenset(),
            unresolved=frozenset(),
            inventory_complete=False,
        )
        timing = report.timeline.elapsed("database_ready")
        assert timing is not None
        assert timing.maximum == observed_at - started[0]
        assert report.timeline.elapsed("first_read") is None
        assert report.timeline.elapsed("outputs_open") is None
        assert report.worst_gap is None
        assert datetime.fromisoformat(due) == s.at + 15 * MIN <= observed_at
        assert datetime.fromisoformat(deadline) == mandate.deadline
        margin = timedelta(seconds=2)
        schedule = Schedule(datetime.fromisoformat(deadline), MIN, MIN, margin)
        for direction in (-1, 1):
            aligned = check_clocks(observed_at, observed_at + direction * margin, margin)
            assert schedule.useful(aligned)
            assert schedule.slack(aligned) == mandate.deadline - observed_at - 2 * MIN - margin
            with pytest.raises(WorkError, match="invalid_recovery_clock"):
                check_clocks(
                    observed_at, observed_at + direction * (margin + timedelta.resolution), margin
                )
        assert not schedule.useful(mandate.deadline)
        if target == final:
            assert data["origins"] == 0
            assert data["receipts"] == [
                [f"chat:{first}", result, state, card, True, latest],
                [f"chat:{head}", latest, "NONE", None, False, latest],
            ]
        else:
            assert data["origins"] == 1
            assert data["receipts"] == [[f"chat:{first}", result, state, card, False, result]]

    await restore(after, "gap", None)
    await restore(before, "gap", "PENDING")
    await restore(after, "full", "PUBLISHED")
    await restore(final, "full", "PUBLISHED")
    assert not await move_receipt.recover(s.factory, s.ctx, 3600)
    async with s.factory.begin() as db:
        (unchanged,) = await move_receipt.cards(db, s.ctx, 3600)
        assert unchanged == opened


async def test_same_revision_cannot_hide_a_different_recovery_catalog(
    migrated_database: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with owner_scene(migrated_database, monkeypatch) as scene:
        with scene.admin() as conn:

            def fingerprint() -> str:
                row = conn.execute(CATALOG_QUERY).fetchone()
                assert row
                assert re.fullmatch("[0-9a-f]{64}", row[0])
                return str(row[0])

            conn.execute("SET LOCAL search_path = pg_catalog, pg_temp")
            expected = fingerprint()
            missed = []
            for ddl in (
                "ALTER TABLE dante.schedule DISABLE TRIGGER av_schedule",
                "ALTER FUNCTION dante.invalidate_availability() SECURITY INVOKER",
                "REVOKE EXECUTE ON FUNCTION dante.list_self_scheduled_occurrences(uuid) FROM dante_runtime",
                "REVOKE UPDATE(answer) ON dante.chat_turn FROM dante_runtime",
                "REVOKE SELECT ON dante.chat_turn FROM dante_runtime",
                "ALTER TABLE dante.chat_turn ENABLE ROW LEVEL SECURITY",
                "CREATE POLICY recovery_probe ON dante.chat_turn FOR SELECT USING (false)",
                "ALTER TABLE dante.chat_turn ADD COLUMN recovery_marker integer",
                "ALTER TABLE dante.chat_turn ADD CONSTRAINT recovery_check CHECK (true) NOT VALID",
                "DROP INDEX dante.ix_chat_turn_quota_history",
            ):
                with conn.transaction(force_rollback=True):
                    conn.execute(ddl)
                    if fingerprint() == expected:
                        missed.append(ddl)
                assert fingerprint() == expected
            assert not missed


async def test_recovery_requires_independent_role_evidence_with_unchanged_objects(
    migrated_database: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from psycopg import sql

    async with owner_scene(migrated_database, monkeypatch) as scene:
        with scene.admin() as conn:
            conn.execute("SET LOCAL search_path = pg_catalog, pg_temp")
            database = sql.Identifier(migrated_database.name)

            def evidence() -> tuple[str, str | None]:
                row = conn.execute(RECOVERY_EVIDENCE).fetchone()
                assert row
                return row[0], row[1]

            catalog, access = evidence()
            assert access
            missing = []
            for ddl in (
                "ALTER ROLE dante_runtime NOLOGIN",
                "ALTER ROLE dante_migrator NOLOGIN",
                "ALTER ROLE dante_observer NOLOGIN",
                "REVOKE dante_owner FROM dante_migrator",
                "REVOKE pg_read_all_stats FROM dante_observer",
                "ALTER ROLE dante_runtime IN DATABASE {} RESET search_path",
                "ALTER ROLE dante_observer IN DATABASE {} SET search_path = pg_catalog, pg_temp",
                "ALTER ROLE dante_migrator IN DATABASE {} SET search_path = pg_catalog",
                "REVOKE CONNECT ON DATABASE {} FROM dante_runtime",
                "REVOKE TEMPORARY ON DATABASE {} FROM dante_owner",
                "REVOKE USAGE ON SCHEMA public FROM dante_owner",
            ):
                with conn.transaction(force_rollback=True):
                    conn.execute(sql.SQL(ddl).format(database))
                    same_objects, current = evidence()
                    assert same_objects == catalog
                    if current is not None:
                        missing.append(ddl)
                assert evidence() == (catalog, access)
            assert not missing

            # Connection limits affect availability but leave the role graph intact.
            with conn.transaction(force_rollback=True):
                conn.execute("ALTER ROLE dante_runtime CONNECTION LIMIT 0")
                same_objects, changed = evidence()
                assert same_objects == catalog
                assert changed
                assert changed != access
            with conn.transaction(force_rollback=True):
                conn.execute(
                    sql.SQL(
                        "ALTER ROLE dante_runtime IN DATABASE {} SET application_name = 'probe'"
                    ).format(database)
                )
                assert evidence() == (catalog, access)
            assert evidence() == (catalog, access)
