from __future__ import annotations

import importlib.util
import os
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from uuid import UUID, uuid7

import psycopg
from psycopg import sql

from dante.auth.email import normalize_email
from dante.modules.intelligence.application.attention import Opportunity, Origin
from dante.modules.intelligence.application.automation import Cause
from dante.modules.temporal.availability import Window
from dante.modules.temporal.course_plan import Problem
from dante.modules.watches.authority import Fence, Owner
from dante.modules.watches.availability import Profile
from dante.modules.watches.commands import Mandate, intent
from dante.modules.watches.opportunities import (
    INTERESTS,
    Catalog,
    Coordinator,
    Course,
    Interest,
    Snapshot,
)
from dante.modules.watches.runtime import WatchRuntime
from dante.modules.watches.suggestions import Suggestions
from dante.platform.config.settings import Settings

_CORE_PATH = Path(__file__).with_name("serve-access-auth-stack.py")
_REQUIRED_EXTENSIONS: tuple[tuple[str, str | None], ...] = (
    ("postgis", "3.6.4"),
    ("vector", "0.8.6"),
    ("pg_trgm", None),
    ("unaccent", None),
    ("pg_stat_statements", None),
)
_E2E_RATE_CAPACITY_ENV = "DANTE_E2E_SIGNIN_RATE_CAPACITY"
_E2E_BROWSER_WORKERS_ENV = "DANTE_E2E_PER_STACK_WORKERS"
_E2E_CONTROL_ID_ENV = "DANTE_E2E_CONTROL_ID"
_E2E_CONTROL_LABEL = "dante.e2e.control_id"
# 1-101: auth/lifecycle; 102-401: v2 matrix; 402-407: runtime guards;
# 408-410: converted-first-Event duplicate regression, isolated per browser.
# 411-431: Draft Vault lifecycle, seven accounts per browser.
# 432-470: Session recording/review expansion, thirteen accounts per browser.
# 471-530: Objective journeys, twenty accounts per browser.
# 531-542: Home read consistency, four isolated accounts per browser.
# 543-545: cross-tab Access and mounted Home, one per browser.
# 546-548: lost series response and replay, one per browser.
# 549-551: continuous Timeline and Day, one per browser.
# 552-553: one-off Event deletion and rescheduling in WebKit.
# 554-565: Life Area and default row names, four isolated users per browser.
# 566-586: all-day and renewal scenarios, seven accounts per browser.
# 587-595: runtime foundation, three accounts per browser.
# 596-616: original Session editor and review journeys, seven per browser.
# 617-622: daily series smoke, separate from the frequency matrix in each browser.
# 623-625: fresh Home chat accounts, one per browser. Never share with auth journeys.
# 626-628: dedicated synthetic calendar monitoring grants, one per browser.
# 629-631: isolated personal memory, no watch grants.
# 632-634: Per te only, one isolated catalog per browser.
# 635-640: branch withdrawal and lost receipt, separate per path and browser.
# 641-658: six independent world scenarios per browser.
_E2E_ACCOUNT_COUNT = 658


class SyntheticAuthority:
    """Independent fixture for disposable browser accounts only."""

    def __init__(self) -> None:
        self.grants: dict[Owner, Fence] = {}
        self.catalogs: dict[Fence, Catalog] = {}
        self.courses: dict[Fence, Course] = {}
        self.interests: dict[Fence, Snapshot] = {}

    def seed_course(self, f: Fence, now: datetime) -> None:
        source = uuid7()
        self.catalogs[f] = Catalog(
            uuid7(), f.valid_until, frozenset({source}), frozenset(Origin), 2, 2, 1
        )
        slots = tuple(
            Window(t, t + timedelta(minutes=70))
            for t in (
                now.replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=i)
                for i in (1, 2)
            )
        )
        problem = Problem(
            uuid7(),
            f.owner.person,
            uuid7(),
            uuid7(),
            "Europe/Rome",
            slots,
            120,
            30,
            60,
            10,
            2,
            complete=True,
        )
        self.interests[f] = Snapshot(
            source,
            tuple(
                Interest(
                    Opportunity(
                        f.owner.person,
                        f.owner.person,
                        INTERESTS,
                        uuid7(),
                        uuid7(),
                        uuid7(),
                        Origin.DISCOVERY,
                        Cause.EXTERNAL_CHANGE,
                        uuid7(),
                        slots[i].start,
                        1,
                    ),
                    title,
                    detail,
                )
                for i, (title, detail) in enumerate(
                    (
                        ("Concerto in piazza", "Musica dal vivo in centro."),
                        (
                            "Mostra di fotografia",
                            "Un percorso tra le immagini della città.",
                        ),
                    )
                )
            ),
        )
        self.courses[f] = Course(
            uuid7(),
            uuid7(),
            problem,
            slots[0].start,
            Origin.VISIT,
            Cause.USER_COMMAND,
            uuid7(),
        )

    def ideas(self, f: Fence, source: UUID, origins: frozenset[Origin]) -> Snapshot | None:
        snapshot = self.interests.get(f)
        if not snapshot or snapshot.source != source:
            return None
        return snapshot if Origin.DISCOVERY in origins else Snapshot(source, ())

    def snapshot(self, f: Fence, source: UUID, origins: frozenset[Origin]) -> Snapshot | None:
        catalog = self.catalogs.get(f)
        if not catalog or source not in catalog.sources:
            return None
        return Snapshot(source, (self.courses[f],) if Origin.VISIT in origins else ())

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.grants.get(owner) if epoch == 1 else None

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        if self.grants.get(fence.owner) != fence:
            return Profile(15, 0)
        return Profile(
            15,
            192,
            controls=True,
            admit=True,
            check=True,
            publish=True,
            expose=True,
            source="AVAILABLE",
        )


def _load_core() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dante_access_auth_stack_core", _CORE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the Access/Auth full-stack harness core.")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _control_id() -> str:
    value = os.environ.get(_E2E_CONTROL_ID_ENV)
    if value is None or not value or value.strip() != value:
        raise RuntimeError(f"{_E2E_CONTROL_ID_ENV} must be a non-blank trimmed value.")
    return value


def _docker_with_control_label(
    original: Callable[..., object], control_id: str
) -> Callable[..., object]:
    def run(*args: str, **kwargs: object) -> object:
        if args and args[0] == "run":
            return original(
                "run",
                "--label",
                f"{_E2E_CONTROL_LABEL}={control_id}",
                *args[1:],
                **kwargs,
            )
        return original(*args, **kwargs)

    return run


def _extension_guard(database_name: str) -> Callable[..., None]:
    def ensure_extensions(*, port: int, password: str) -> None:
        with psycopg.connect(
            host="127.0.0.1",
            port=port,
            dbname=database_name,
            user="postgres",
            password=password,
            autocommit=True,
        ) as connection:
            for extension_name, expected_version in _REQUIRED_EXTENSIONS:
                statement = sql.SQL("CREATE EXTENSION IF NOT EXISTS {}").format(
                    sql.Identifier(extension_name)
                )
                if expected_version is not None:
                    statement += sql.SQL(" VERSION {}").format(sql.Literal(expected_version))
                connection.execute(statement)

                row = connection.execute(
                    "SELECT extversion FROM pg_extension WHERE extname = %s",
                    (extension_name,),
                ).fetchone()
                if row is None:
                    raise RuntimeError(
                        f"Required PostgreSQL extension is unavailable: {extension_name}"
                    )
                if expected_version is not None and row[0] != expected_version:
                    raise RuntimeError(
                        "PostgreSQL extension version mismatch: "
                        f"{extension_name} expected {expected_version}, got {row[0]}"
                    )

    return ensure_extensions


def _auth_settings_override(
    original: Callable[[str, int], object],
) -> Callable[[str, int], object]:
    def build(hibp_base_url: str, smtp_port: int) -> object:
        settings = original(hibp_base_url, smtp_port)
        raw_capacity = os.environ.get(_E2E_RATE_CAPACITY_ENV)
        if raw_capacity is None:
            return settings

        try:
            capacity = int(raw_capacity)
        except ValueError as exc:
            raise RuntimeError(f"{_E2E_RATE_CAPACITY_ENV} must be a positive integer.") from exc
        if capacity < 1:
            raise RuntimeError(f"{_E2E_RATE_CAPACITY_ENV} must be at least 1.")

        model_copy = getattr(settings, "model_copy", None)
        if not callable(model_copy):
            raise TypeError("Auth settings do not support bounded E2E overrides.")
        return model_copy(update={"signin_rate_capacity": capacity})

    return build


def _runtime_database_pool_override(
    original: Callable[..., Settings],
) -> Callable[..., Settings]:
    """Give the disposable E2E API room for overlapping Timeline checkpoints.

    Even one browser worker can issue more than ten overlapping API reads
    and materializations. Production database settings are unaffected.
    """

    def build(*, port: int, runtime_password: str, auth_settings: object) -> Settings:
        settings = original(
            port=port, runtime_password=runtime_password, auth_settings=auth_settings
        )
        workers = os.environ.get(_E2E_BROWSER_WORKERS_ENV, "1")
        if workers not in {"1", "2"}:
            raise RuntimeError(f"{_E2E_BROWSER_WORKERS_ENV} must be 1 or 2.")
        return settings.model_copy(
            update={
                "database": settings.database.model_copy(
                    update={
                        "pool_size": 10,
                        "max_overflow": 10,
                        "pool_timeout_seconds": 15.0,
                    }
                )
            }
        )

    return build


def _seed_due_check(connection: psycopg.Connection, owner: Owner, now: datetime) -> None:
    """An earlier confirmed watch survived chat deletion. Only the real worker can publish."""
    chat, turn, envelope, watch, check = (uuid7() for _ in range(5))
    anchor = now - timedelta(minutes=15)
    target = Mandate(
        now + timedelta(hours=2),
        now + timedelta(hours=3),
        1800,
        "UTC",
        now + timedelta(hours=1),
        900,
        8,
        8,
        8,
    )
    connection.execute(
        """
        INSERT INTO dante.chat_conversation
        (chat_ref, account_ref, client_ref, title, pinned, archived, deleted, revision, updated_at)
        VALUES (%s,%s,%s,'',false,false,true,2,%s)
        """,
        (chat, owner.account, uuid7(), now),
    )
    connection.execute(
        """
        INSERT INTO dante.chat_turn
        (turn_ref,chat_ref,request_ref,question,status,model,reserved,charge,created_at,finished_at,request_language)
        VALUES (%s,%s,%s,'','deleted','synthetic',0,0,%s,%s,'it')
        """,
        (turn, chat, uuid7(), anchor, anchor),
    )
    connection.execute(
        """
        INSERT INTO dante.watch_command
        (account_ref,self_person_ref,envelope_ref,epoch,kind,request_ref,clause_ref,turn_ref,intent,issued_at,expires_at)
        VALUES (%s,%s,%s,1,'CREATE',%s,%s,%s,%s,%s,%s)
        """,
        (
            *owner.key,
            envelope,
            uuid7(),
            uuid7(),
            turn,
            intent(target),
            anchor,
            anchor + timedelta(minutes=1),
        ),
    )
    connection.execute(
        """
        INSERT INTO dante.private_watch
        (account_ref,self_person_ref,watch_ref,epoch,envelope_ref,revision,state,starts_at,ends_at,duration_seconds,
        zone,anchor_at,cadence_seconds,deadline,node_limit,unit_limit,exam_limit,nodes,units,exams)
        VALUES (%s,%s,%s,1,%s,1,'ACTIVE',%s,%s,%s,%s,%s,%s,%s,8,8,8,1,1,1)
        """,
        (
            *owner.key,
            watch,
            envelope,
            target.starts,
            target.ends,
            target.seconds,
            target.zone,
            anchor,
            target.cadence,
            target.deadline,
        ),
    )
    connection.execute(
        """
        INSERT INTO dante.watch_revision
        (account_ref,self_person_ref,watch_ref,revision,envelope_ref,decision,recorded_at,deadline)
        VALUES (%s,%s,%s,1,%s,'ACCEPTED',%s,%s)
        """,
        (*owner.key, watch, envelope, anchor, target.deadline),
    )
    connection.execute(
        """
        INSERT INTO dante.watch_check
        (account_ref,self_person_ref,watch_ref,check_ref,revision,slot,due_at,units,state,generation)
        VALUES (%s,%s,%s,%s,1,1,%s,1,'DUE',0)
        """,
        (*owner.key, watch, check, now),
    )
    connection.execute(
        """
        INSERT INTO dante.watch_consumption
        (account_ref,self_person_ref,watch_ref,cause_ref,revision,slot,units,decision,check_ref)
        VALUES (%s,%s,%s,%s,1,1,1,'RESERVED',%s)
        """,
        (*owner.key, watch, envelope, check),
    )


def _seed_timeline_worlds(
    connection: psycopg.Connection, account: UUID, scenario: int
) -> None:
    row = connection.execute(
        "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
        (account, uuid7()),
    ).fetchone()
    if not row:
        raise RuntimeError("Missing world owner")
    owner = (account, row[0])
    count = 100 if scenario == 5 else 4
    for index in range(count):
        ref, page = uuid7(), uuid7()
        name = (
            [
                "Corsa",
                "Inglese",
                "Palestra",
                "Viaggio in Giappone e fotografia di paesaggio al tramonto",
            ][index]
            if index < 4
            else f"Percorso {index:03d}"
        )
        connection.execute(
            """
            INSERT INTO dante.world
                (account_ref,self_person_ref,world_ref,name,search_key,icon_key,color_key,
                 revision,initial_page_ref,created_at,changed_at)
            VALUES (%s,%s,%s,%s,%s,'run','#57e0d2',1,%s,now(),now())
        """,
            (*owner, ref, name, name.casefold(), page),
        )
        connection.execute(
            """
            INSERT INTO dante.world_page
                (account_ref,self_person_ref,world_ref,page_ref,page_position,format_version)
            VALUES (%s,%s,%s,%s,0,1)
        """,
            (*owner, ref, page),
        )
        connection.execute(
            """
            INSERT INTO dante.world_personal_state
                (account_ref,self_person_ref,world_ref,favorite,favorite_revision)
            VALUES (%s,%s,%s,false,1)
        """,
            (*owner, ref),
        )
    connection.execute(
        "INSERT INTO dante.world_catalog_generation (account_ref,self_person_ref,generation) VALUES (%s,%s,%s)",
        (*owner, count),
    )


def _seed_account_with_e2e_accounts(
    original: Callable[..., None],
    *,
    database_name: str,
    primary_email: str,
    authority: SyntheticAuthority,
) -> Callable[..., None]:
    def seed(
        *,
        port: int,
        migrator_password: str,
        auth_settings: object,
    ) -> None:
        original(
            port=port,
            migrator_password=migrator_password,
            auth_settings=auth_settings,
        )
        if os.environ.get(_E2E_RATE_CAPACITY_ENV) is None:
            return

        primary_comparison_key = normalize_email(primary_email).comparison_key
        now = datetime.now(UTC)
        with psycopg.connect(
            host="127.0.0.1",
            port=port,
            dbname=database_name,
            user="dante_migrator",
            password=migrator_password,
            connect_timeout=2,
        ) as connection:
            connection.execute("SET ROLE dante_owner")
            connection.execute("SET search_path TO pg_catalog,dante,pg_temp")
            credential = connection.execute(
                """
                SELECT credential.verifier, credential.pepper_key_id
                FROM dante.email_identity AS identity
                JOIN dante.password_credential AS credential
                  ON credential.account_ref = identity.account_ref
                WHERE identity.comparison_key = %s
                """,
                (primary_comparison_key,),
            ).fetchone()
            if credential is None:
                raise RuntimeError("Synthetic Access/Auth E2E credential was not seeded.")
            verifier, pepper_key_id = credential

            for index in range(1, _E2E_ACCOUNT_COUNT + 1):
                normalized = normalize_email(f"synthetic.user+e2e-{index:02d}@example.com")
                account_ref = uuid7()
                connection.execute(
                    """
                    INSERT INTO dante.account(
                        account_ref, status_code, created_at, disabled_at
                    )
                    VALUES (%s, 'active', %s, NULL)
                    """,
                    (account_ref, now),
                )
                connection.execute(
                    """
                    INSERT INTO dante.email_identity(
                        email_identity_ref,
                        account_ref,
                        address,
                        comparison_key,
                        created_at,
                        verified_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        uuid7(),
                        account_ref,
                        normalized.address,
                        normalized.comparison_key,
                        now,
                        now,
                    ),
                )
                connection.execute(
                    """
                    INSERT INTO dante.password_credential(
                        password_credential_ref,
                        account_ref,
                        verifier,
                        pepper_key_id,
                        created_at,
                        updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        uuid7(),
                        account_ref,
                        verifier,
                        pepper_key_id,
                        now,
                        now,
                    ),
                )
                # Temporal scenarios start after the first Home offer. Keep the
                # profile empty, as if the user closed the prompt without saving.
                if 641 <= index <= 658:
                    _seed_timeline_worlds(connection, account_ref, (index - 641) % 6)
                if 626 <= index <= 628 or 632 <= index <= 634:
                    result = connection.execute(
                        "SELECT self_person_ref FROM dante.ensure_account_application_context(%s,%s)",
                        (account_ref, uuid7()),
                    ).fetchone()
                    if not result:
                        raise RuntimeError("Missing calendar owner")
                    owner = Owner(account_ref, result[0])
                    end = now + timedelta(days=3)
                    fence = Fence(owner, uuid7(), 1, 1, end)
                    connection.execute(
                        """INSERT INTO dante.watch_epoch VALUES (%s,%s,1,%s,1,'OPEN',%s,%s,1,1)""",
                        (*owner.key, fence.history, now - timedelta(hours=1), end),
                    )
                    if index >= 632:
                        authority.seed_course(fence, now)
                    else:
                        _seed_due_check(connection, owner, now)
                    authority.grants[owner] = fence
                if 61 <= index <= 622 or 626 <= index <= _E2E_ACCOUNT_COUNT:
                    connection.execute(
                        """
                        INSERT INTO dante.account_profile(account_ref, offered_at, revision)
                        VALUES (%s, %s, 0)
                        """,
                        (account_ref, now),
                    )
            connection.commit()

    return seed


def main() -> None:
    core = _load_core()
    database_name = getattr(core, "_DATABASE_NAME", None)
    primary_email = getattr(core, "_EMAIL", None)
    if not isinstance(database_name, str) or not database_name:
        raise RuntimeError("Access/Auth harness core does not expose its database name.")
    if not isinstance(primary_email, str) or not primary_email:
        raise RuntimeError("Access/Auth harness core does not expose its synthetic email.")

    os.environ["VITE_DANTE_APPLE_ENABLED"] = "true"
    os.environ["VITE_DANTE_PASSKEY_ENABLED"] = "true"

    control_id = _control_id()
    core._docker = _docker_with_control_label(core._docker, control_id)
    core._create_extensions = _extension_guard(database_name)
    core._auth_settings = _auth_settings_override(core._auth_settings)
    core._runtime_settings = _runtime_database_pool_override(core._runtime_settings)
    authority = SyntheticAuthority()
    create = core.create_app

    def create_with_watches(settings: Settings) -> object:
        return create(
            settings,
            watches=WatchRuntime(
                authority,
                tuple(authority.grants.values()),
                Suggestions(Coordinator(authority.catalogs.get, authority.snapshot)),
                Suggestions(Coordinator(authority.catalogs.get, authority.ideas, topic=INTERESTS)),
            ),
        )

    core.create_app = create_with_watches
    core._seed_account = _seed_account_with_e2e_accounts(
        core._seed_account,
        database_name=database_name,
        primary_email=primary_email,
        authority=authority,
    )
    core.main()


if __name__ == "__main__":
    main()
