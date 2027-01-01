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
from dante.platform.recovery.cutover import (
    Barrier,
    Boundary,
    Cutover,
    Exclusion,
    Promotion,
    Transition,
)
from dante.platform.recovery.handover import Dossier, Duty, Endorsement, Review, Reviewer, Status
from dante.platform.recovery.incident import Timeline, measure
from dante.platform.recovery.reopening import REQUIRED, Decision, Opening, Phase, Release, Target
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
        assert matched.manifest == request
        assert matched.manifest.build == observed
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
        # The physical server is up. Even unanimous synthetic endorsements
        # cannot substitute for the absent cuts or an authorized first read.
        candidate = Target(
            watch.watch, s.fence.owner.account, s.fence.owner.person, uuid7(), 2, 2, uuid7(), 1
        )
        reviewers = frozenset(Reviewer(role, uuid7()) for role in Duty)
        board = Review(uuid7(), candidate, request, frozenset({base.ref}), reviewers)
        dossier = Dossier(board.incident, candidate, report, frozenset())
        approvals = tuple(
            Endorsement(r, dossier, observed_at, observed_at + MIN) for r in reviewers
        )
        assert board.status(dossier, approvals, observed_at) is Status.BLOCKED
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


# No network listener, no streaming from the former writer and no copy of
# client access rules in force. Test-only role names are validated below.
_STANDBY = """
umask 077
data=$(mktemp -d /tmp/cutover.XXXXXXXX)
pg_basebackup -U postgres -D "$data" -X stream -c fast
pg_verifybackup "$data" >&2
touch "$data/standby.signal"
printf '%s\\n' 'local all postgres peer' 'local all all reject' > "$data/pg_hba.conf"
cat >> "$data/postgresql.auto.conf" <<CONFIG
listen_addresses = ''
unix_socket_directories = '$data'
archive_mode = off
hot_standby = on
shared_preload_libraries = 'pg_stat_statements'
CONFIG
pg_ctl -D "$data" -l "$data/server.log" -w start >&2
echo "$data"
"""

_STANDBY_STATE = """
data=$1
db=$2
role=$3
if psql -X -w -U "$role" -h "$data" -d "$db" -c 'SELECT 1' > /dev/null 2>"$data/check.log"; then
    exit 1
fi
grep -Fq 'pg_hba.conf rejects connection' "$data/check.log"
psql -X -U postgres -h "$data" -d "$db" -qAt -v ON_ERROR_STOP=1 <<'SQL'
SELECT pg_is_in_recovery(),current_setting('listen_addresses')='',
       NOT EXISTS (SELECT FROM pg_stat_activity WHERE backend_type='client backend' AND pid<>pg_backend_pid()),
       (SELECT string_agg(marker,',' ORDER BY marker) FROM cutover_rehearsal.probe);
SQL
"""

_PROMOTE = """
pg_ctl -D "$1" -w promote >&2
psql -X -U postgres -h "$1" -d "$2" -qAt -v ON_ERROR_STOP=1 -c 'SELECT pg_is_in_recovery()'
"""


async def _deliver(
    reader: asyncio.StreamReader, writer: asyncio.StreamWriter, marker: bytes
) -> bool:
    writer.write(marker)
    await writer.drain()
    return await asyncio.wait_for(reader.readexactly(1), 5) == b"+"


async def test_surviving_writer_cannot_commit_or_deliver_after_physical_promotion(
    migrated_database: Any,
) -> None:
    """A surviving client has both an in-flight write and an established connection."""
    import secrets

    import psycopg
    from psycopg import sql

    db = migrated_database
    cluster = db.cluster
    assert cluster.host == "127.0.0.1"
    assert re.fullmatch(r"dante-pytest-[0-9a-f]{12}", cluster.container_name)
    assert re.fullmatch(r"dante_test_[0-9a-f]{16}", db.name)
    principal = "cutover_" + uuid7().hex
    role = sql.Identifier(principal)
    credentials = db.connection_kwargs(principal, secrets.token_urlsafe(32))
    with psycopg.connect(
        **db.connection_kwargs(cluster.admin_user, cluster.admin_password), autocommit=True
    ) as admin:
        admin.execute(
            sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                role, sql.Literal(credentials["password"])
            )
        )
        try:
            admin.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(sql.Identifier(db.name), role)
            )
            admin.execute("CREATE SCHEMA cutover_rehearsal")
            admin.execute(sql.SQL("GRANT USAGE ON SCHEMA cutover_rehearsal TO {}").format(role))
            admin.execute("CREATE TABLE cutover_rehearsal.probe(marker text PRIMARY KEY)")
            admin.execute(sql.SQL("GRANT INSERT ON cutover_rehearsal.probe TO {}").format(role))
            with psycopg.connect(**credentials, autocommit=True) as previous:
                previous.execute("INSERT INTO cutover_rehearsal.probe VALUES ('before')")
                data = await asyncio.to_thread(_inside, cluster.container_name, _STANDBY)
                assert re.fullmatch(r"/tmp/cutover\.[A-Za-z0-9]{8}", data)  # noqa: S108 - validate mktemp output only
                try:
                    await _exercise_cutover(db, principal, data, admin, previous, credentials)
                finally:
                    await asyncio.to_thread(
                        _inside, cluster.container_name, 'pg_ctl -D "$1" -w -m fast stop', data
                    )
        finally:
            admin.execute(
                sql.SQL("REVOKE CONNECT ON DATABASE {} FROM {}").format(
                    sql.Identifier(db.name), role
                )
            )
            admin.execute("DROP TABLE IF EXISTS cutover_rehearsal.probe")
            admin.execute("DROP SCHEMA IF EXISTS cutover_rehearsal")
            admin.execute(sql.SQL("DROP ROLE {}").format(role))


async def _exercise_cutover(
    db: Any, principal: str, data: str, admin: Any, previous: Any, credentials: dict[str, Any]
) -> None:
    import psycopg
    from psycopg import sql

    old = Target(uuid7(), uuid7(), uuid7(), uuid7(), 1, 1, uuid7(), 1)
    target = replace(old, history=uuid7(), epoch=2, generation=2)
    transition = Transition(uuid7(), uuid7(), old, target, uuid7())
    points = {kind: Barrier(kind, uuid7(), uuid7()) for kind in Boundary}
    gate = Cutover(transition, frozenset(points.values()))
    evidence: dict[Boundary, Exclusion] = {}
    end = datetime.now(UTC) + timedelta(minutes=3)

    def acknowledge(kind: Boundary, admission: bool, existing: bool) -> None:
        evidence[kind] = Exclusion(
            transition, points[kind], datetime.now(UTC), end, admission, existing
        )

    def sample() -> Opening:
        decision = Decision(
            target,
            transition.operator,
            Phase.ISOLATED,
            transition.isolation_proof,
            None,
            datetime.now(UTC),
            end,
            REQUIRED[Phase.ISOLATED],
        )
        return Opening(((Release(target, transition.operator, (decision,)), ()),), False)

    def permitted(opening: Opening) -> bool:
        return gate.permits(
            target, opening, tuple(evidence.values()), datetime.now(UTC), Phase.ISOLATED
        )

    async def standby(script: str) -> str:
        return await asyncio.to_thread(
            _inside, db.cluster.container_name, script, data, db.name, principal
        )

    assert old.pool == target.pool
    old_key, new_key = uuid7(), uuid7()
    identities = {old_key: old, new_key: target}
    active: Target | None = old
    attempts: list[Transition] = []

    async def promote(approved: Transition) -> Transition:
        attempts.append(approved)
        assert approved == transition
        assert await standby(_PROMOTE) == "f"
        return approved

    async def transfer(opening: Opening) -> Promotion:
        return await gate.promote(
            lambda: (opening, tuple(evidence.values())), lambda: datetime.now(UTC), promote
        )

    delivered: list[bytes] = []

    async def receiver(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            # Opaque synthetic credentials. Recheck on each frame even if
            # this connection was admitted before the old pool was fenced.
            sender = identities.get(UUID(bytes=await reader.readexactly(16)))
            while marker := await reader.read(1):
                if (
                    active is not None
                    and sender is not None
                    and (
                        (active == old and sender == old)
                        or (
                            active == target
                            and gate.permits(
                                sender,
                                opening,
                                tuple(evidence.values()),
                                datetime.now(UTC),
                                Phase.ISOLATED,
                            )
                        )
                    )
                ):
                    delivered.append(marker)
                    writer.write(b"+")
                else:
                    writer.write(b"-")
                await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    async with await asyncio.start_server(receiver, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]

        async def connect(key: UUID) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(key.bytes)
            return reader, writer

        async def fresh(key: UUID, marker: bytes) -> bool:
            reader, writer = await connect(key)
            try:
                return await _deliver(reader, writer, marker)
            finally:
                writer.close()
                await writer.wait_closed()

        reader, writer = await connect(old_key)
        try:
            assert await _deliver(reader, writer, b"a")
            previous.execute("BEGIN")
            previous.execute("INSERT INTO cutover_rehearsal.probe VALUES ('pending')")
            pid = previous.info.backend_pid
            assert await standby(_STANDBY_STATE) == "t|t|t|before"
            acknowledge(Boundary.REPLICA_ACCESS, True, True)
            assert await transfer(sample()) is Promotion.BLOCKED
            admin.execute(sql.SQL("ALTER ROLE {} NOLOGIN").format(sql.Identifier(principal)))
            with pytest.raises(psycopg.OperationalError, match="not permitted to log in"):
                psycopg.connect(**credentials)
            assert previous.execute("SELECT 1").fetchone() == (1,)
            acknowledge(Boundary.SOURCE_WRITES, True, False)
            active = None
            assert not await fresh(old_key, b"b")
            assert not await _deliver(reader, writer, b"c")
            acknowledge(Boundary.EGRESS, True, True)
            premature = sample()
            assert await transfer(premature) is Promotion.BLOCKED
            assert await standby(_STANDBY_STATE) == "t|t|t|before"

            # Only this test's own disposable connection, database and unique role.
            stopped = admin.execute(
                """SELECT pg_terminate_backend(pid,5000) FROM pg_stat_activity
                WHERE pid=%s AND datname=current_database() AND usename=%s AND state='idle in transaction'""",
                (pid, principal),
            ).fetchone()
            assert stopped == (True,)
            acknowledge(Boundary.SOURCE_WRITES, True, True)
            assert await transfer(premature) is Promotion.BLOCKED
            assert not attempts
            opening = sample()
            assert await transfer(opening) is Promotion.ISOLATED
            assert attempts == [transition]
            assert await standby(_STANDBY_STATE) == "f|t|t|before"
            # A technical verification write, with application traffic still closed.
            assert (
                await standby("""psql -X -U postgres -h "$1" -d "$2" -qAt -v ON_ERROR_STOP=1 <<'SQL'
INSERT INTO cutover_rehearsal.probe VALUES ('replacement') RETURNING marker;
SQL""")
                == "replacement"
            )
            active = target
            with pytest.raises(psycopg.OperationalError):
                previous.execute("COMMIT")
            with pytest.raises(psycopg.OperationalError, match="not permitted to log in"):
                psycopg.connect(**credentials)
            assert not await _deliver(reader, writer, b"d")
            assert not await fresh(old_key, b"e")
            assert await fresh(new_key, b"f")
            assert delivered == [b"a", b"f"]
            assert admin.execute("SELECT marker FROM cutover_rehearsal.probe").fetchall() == [
                ("before",)
            ]
            assert await standby(_STANDBY_STATE) == "f|t|t|before,replacement"
            assert not gate.permits(
                target, opening, tuple(evidence.values()), datetime.now(UTC), Phase.READABLE
            )
            del evidence[Boundary.EGRESS]
            assert not permitted(opening)
            assert not await fresh(new_key, b"g")
            assert delivered == [b"a", b"f"]
        finally:
            writer.close()
            await writer.wait_closed()
