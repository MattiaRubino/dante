"""Real PostgreSQL acceptance tests for runtime connectivity and recovery."""

from __future__ import annotations

import asyncio
import time
from base64 import urlsafe_b64encode
from dataclasses import replace
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text

from dante.bootstrap.app import create_app
from dante.bootstrap.capacity import Deployment
from dante.modules.intelligence.application.capacity import Process
from dante.modules.intelligence.application.process_inventory import (
    Inventory,
    Manifest,
    Resources,
    Role,
    Secret,
)
from dante.platform.config.auth import AuthSettings
from dante.platform.config.settings import Environment, Settings
from dante.platform.database.runtime import create_database_runtime

pytestmark = pytest.mark.postgres

_TRUSTED_SEARCH_PATH = "pg_catalog,dante,pg_temp"
_TEST_PEPPER_KEY_ID = "test-v1"
_TEST_OTP_KEY_ID = "test-signup-otp-v1"


def _secret(raw: bytes) -> str:
    return urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _auth_settings() -> AuthSettings:
    return AuthSettings(
        canonical_web_origin="https://dante.test",
        password_current_pepper_key_id=_TEST_PEPPER_KEY_ID,
        password_peppers={_TEST_PEPPER_KEY_ID: SecretStr(_secret(b"p" * 32))},
        csrf_key=SecretStr(_secret(b"c" * 32)),
        signup_otp_current_key_id=_TEST_OTP_KEY_ID,
        signup_otp_keys={_TEST_OTP_KEY_ID: SecretStr(_secret(b"o" * 32))},
        smtp_host="smtp.dante.test",
        smtp_from_address="no-reply@dante.test",
        kdf_max_concurrency=1,
        signin_rate_capacity=100,
        signin_rate_window_seconds=60,
        hibp_base_url="http://127.0.0.1",
    )


@pytest.mark.asyncio
async def test_runtime_connects_as_exact_identity_with_trusted_search_path(
    migrated_database: Any,
) -> None:
    runtime = create_database_runtime(migrated_database.runtime_settings())
    try:
        async with runtime.engine.connect() as connection:
            row = (
                await connection.execute(
                    text("SELECT session_user, current_user, current_setting('search_path')")
                )
            ).one()

        assert row[0:2] == ("dante_runtime", "dante_runtime")
        assert str(row[2]).replace(" ", "") == _TRUSTED_SEARCH_PATH
        assert await runtime.is_ready() is True
    finally:
        await runtime.dispose()


@pytest.mark.asyncio
async def test_pool_pre_ping_recovers_a_stale_returned_connection(
    migrated_database: Any,
) -> None:
    runtime = create_database_runtime(
        migrated_database.runtime_settings(pool_size=1, max_overflow=0)
    )
    try:
        async with runtime.engine.connect() as connection:
            backend_pid = int(await connection.scalar(text("SELECT pg_backend_pid()")))

        admin = await psycopg.AsyncConnection.connect(
            host=migrated_database.cluster.host,
            port=migrated_database.cluster.port,
            dbname=migrated_database.name,
            user=migrated_database.cluster.admin_user,
            password=migrated_database.cluster.admin_password,
            autocommit=True,
        )
        try:
            result = await admin.execute("SELECT pg_terminate_backend(%s)", (backend_pid,))
            assert (await result.fetchone()) == (True,)
        finally:
            await admin.close()

        assert await runtime.is_ready() is True
    finally:
        await runtime.dispose()


def test_liveness_survives_database_outage_and_readiness_recovers_without_app_restart(
    migrated_database: Any,
    postgres_cluster: Any,
) -> None:
    settings = Settings(
        env=Environment.LOCAL,
        release_sha="local",
        build_id="local",
        debug=False,
        database=migrated_database.runtime_settings(
            pool_size=1,
            max_overflow=0,
            pool_timeout_seconds=1.0,
            readiness_timeout_seconds=0.5,
        ),
        auth=_auth_settings(),
    )

    with TestClient(create_app(settings)) as client:
        assert client.get("/health/live").status_code == 200
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json() == {"status": "ready"}

        postgres_cluster.stop()
        try:
            assert client.get("/health/live").status_code == 200
            unavailable = client.get("/health/ready")
            assert unavailable.status_code == 503
            assert unavailable.json() == {"status": "not_ready"}
        finally:
            postgres_cluster.start()

        deadline = time.monotonic() + 10
        recovered = None
        while time.monotonic() < deadline:
            recovered = client.get("/health/ready")
            if recovered.status_code == 200:
                break
            time.sleep(0.1)

        assert recovered is not None
        assert recovered.status_code == 200
        assert recovered.json() == {"status": "ready"}


def test_readiness_response_never_exposes_database_details(migrated_database: Any) -> None:
    settings = Settings(
        env=Environment.LOCAL,
        release_sha="local",
        build_id="local",
        debug=False,
        database=migrated_database.runtime_settings(readiness_timeout_seconds=0.25),
        auth=_auth_settings(),
    )

    with TestClient(create_app(settings)) as client:
        migrated_database.cluster.stop()
        try:
            response = client.get("/health/ready")
        finally:
            migrated_database.cluster.start()

    assert response.status_code == 503
    payload = response.text
    assert migrated_database.cluster.runtime_password not in payload
    assert migrated_database.name not in payload
    assert migrated_database.cluster.host not in payload


@pytest.mark.asyncio
async def test_engine_dispose_is_safe_after_real_use(migrated_database: Any) -> None:
    runtime = create_database_runtime(migrated_database.runtime_settings())
    async with runtime.engine.connect() as connection:
        assert await connection.scalar(text("SELECT 1")) == 1

    await runtime.dispose()


def _configured(database: Any) -> tuple[Settings, Deployment]:
    settings = Settings(
        env=Environment.LOCAL,
        release_sha="local",
        build_id="local",
        database=database.runtime_settings(pool_size=1, max_overflow=0),
        auth=_auth_settings(),
    )
    api = Manifest(
        Process("web", 1, 1, ((1, 0), (1, 0))),
        Role.API,
        "local",
        "local",
        Resources(1000, 2048, 2, 0),
        frozenset({Secret.DATABASE, Secret.ACCOUNT}),
        frozenset(),
        http_connections=4,
        in_flight=4,
        waiting=8,
        timeout_ms=1000,
        drain_ms=3000,
        telemetry="local",
    )
    inventory = Inventory(1, "local", (api,), Resources(2000, 4096, 4, 0), 12, 4, 2, 2, frozenset())
    return settings, Deployment(inventory, "web", True)


@pytest.mark.asyncio
async def test_background_saturation_preserves_owner_stop_and_releases_both_pools(
    migrated_database: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from uuid import UUID

    from tests.integration.database.watch_support import owner_scene

    from dante.bootstrap.capacity import PRIVATE_WATCH
    from dante.modules.watches.authority import Fence, Owner, Profile
    from dante.modules.watches.commands import Control, apply
    from dante.modules.watches.runtime import WatchRuntime

    settings, launch = _configured(migrated_database)
    async with owner_scene(migrated_database, monkeypatch) as s:

        class Issuer:
            def current(self, owner: Owner, epoch: int) -> Fence | None:
                return s.current(owner, epoch)

            def profile(self, fence: Fence, watch: UUID | None) -> Profile:
                return Profile(
                    15,
                    8,
                    controls=True,
                    admit=True,
                    check=True,
                    expose=True,
                    publish=True,
                    source="AVAILABLE",
                )

        reader = WatchRuntime(Issuer(), (s.fence,))
        (api,) = launch.inventory.members
        with pytest.raises(ValueError, match="unexpected_reader_format"):
            create_app(settings, deployment=launch, watches=reader)

        def select_result(result: int) -> Deployment:
            manifest = replace(api, formats=frozenset({replace(PRIVATE_WATCH, result=result)}))
            return replace(launch, inventory=replace(launch.inventory, members=(manifest,)))

        with pytest.raises(ValueError, match="unexpected_reader_format"):
            create_app(settings, deployment=select_result(2), watches=reader)
        with pytest.raises(ValueError, match="unexpected_reader_format"):
            create_app(settings, deployment=select_result(1))
        app = create_app(settings, deployment=select_result(1), watches=reader)
        watch = await s.submit(await s.envelope())
        stop = Control(watch.watch, 1)
        key = await s.envelope(stop)
        async with app.router.lifespan_context(app):
            assert reader.profile(s.fence, None).ready
            assert app.state.connection_headroom == 0
            front = app.state.database_runtime
            back = app.state.background_runtime
            assert front.engine is not back.engine
            old = (front.engine.pool, back.engine.pool)
            async with back.engine.connect() as busy:
                occupied = await busy.scalar(text("SELECT pg_backend_pid()"))
                async with asyncio.timeout(2), front.session_factory.begin() as db:
                    assert await db.scalar(text("SELECT pg_backend_pid()")) != occupied
                    receipt = await apply(db, s.ctx, 3600, reader, s.fence, key, stop)
                    assert receipt.current == "STOPPED"
                assert await front.is_ready()
        assert not reader.profile(s.fence, None).ready
        assert old[0] is not front.engine.pool
        assert old[1] is not back.engine.pool
        async with s.factory.begin() as db:
            assert (
                await db.scalar(
                    text("SELECT state FROM dante.private_watch WHERE watch_ref=:ref"),
                    {"ref": watch.watch},
                )
                == "STOPPED"
            )


@pytest.mark.asyncio
async def test_real_postgres_caps_override_optimistic_inventory_before_consumers(
    migrated_database: Any,
) -> None:
    settings, launch = _configured(migrated_database)
    base = launch.inventory
    (api,) = base.members
    surge = replace(api, process=replace(api.process, extra_during_update=1_000_000))
    optimistic = replace(
        base,
        connections=3_000_000,
        resources=Resources(10**12, 10**12, 10**12, 0),
        members=(surge,),
    )
    app = create_app(settings, deployment=replace(launch, inventory=optimistic))
    with pytest.raises(ValueError, match="connection_budget"):
        async with app.router.lifespan_context(app):
            pytest.fail("overcommitted instance started")
    assert not hasattr(app.state, "auth_runtime")
    assert not hasattr(app.state, "connection_headroom")


@pytest.mark.asyncio
async def test_identity_change_on_live_engine_prevents_launch(migrated_database: Any) -> None:
    from dante.bootstrap.capacity import verify_database

    settings, launch = _configured(migrated_database)
    runtime = create_database_runtime(settings.database)
    service = create_database_runtime(settings.database)
    try:
        for engines in [(runtime,), (runtime, runtime)]:
            with pytest.raises(ValueError, match="unexpected_process_engines"):
                await verify_database(launch, *engines)
        async with service.engine.begin() as conn:
            await conn.execute(text("SET search_path = pg_catalog"))
        with pytest.raises(RuntimeError, match="database_identity_unavailable"):
            await verify_database(launch, runtime, service)
    finally:
        await service.dispose()
        await runtime.dispose()


def test_process_binding_rejects_different_identity_and_incomplete_engines(
    provisioned_database: Any,
) -> None:
    settings, launch = _configured(provisioned_database)
    (member,) = launch.inventory.members
    assert launch.bind(settings) == member
    for changes in (
        {"release_sha": "different"},
        {"build_id": "other"},
        {"database": provisioned_database.runtime_settings(pool_size=1, max_overflow=1)},
    ):
        with pytest.raises(ValueError, match="unexpected_process"):
            create_app(settings.model_copy(update=changes), deployment=launch)
    for wrong in (
        replace(member, process=replace(member.process, engines=((1, 0),))),
        replace(member, process=replace(member.process, replicas=0, extra_during_update=0)),
        replace(member, role=Role.MAIL, secrets=frozenset({Secret.DATABASE})),
    ):
        with pytest.raises(ValueError, match="unexpected_process"):
            create_app(
                settings,
                deployment=replace(launch, inventory=replace(launch.inventory, members=(wrong,))),
            )


def test_expected_reader_shape_blocks_old_schema_before_auth_and_recovers_after_upgrade(
    provisioned_database: Any,
    alembic_config: Any,
) -> None:
    from alembic import command

    settings, launch = _configured(provisioned_database)
    command.upgrade(alembic_config, "20270107_247")
    stale = create_app(settings, deployment=launch)
    with pytest.raises(RuntimeError, match="database_admission_unavailable"), TestClient(stale):
        pytest.fail("reader opened before the calendar columns existed")
    assert not hasattr(stale.state, "auth_runtime")
    command.upgrade(alembic_config, "head")
    with TestClient(create_app(settings, deployment=launch)) as client:
        assert client.get("/health/ready").json() == {"status": "ready"}


@pytest.mark.asyncio
async def test_occupied_pool_consumes_one_short_launch_budget_without_opening_more_connections(
    migrated_database: Any,
) -> None:
    from dante.bootstrap.capacity import verify_database

    settings, launch = _configured(migrated_database)
    first = create_database_runtime(settings.database)
    second = create_database_runtime(settings.database)
    try:
        # Warm both connections before isolating checkout from connection startup.
        assert await verify_database(launch, first, second) == 0
        async with second.engine.connect() as busy:
            pid = await busy.scalar(text("SELECT pg_backend_pid()"))
            async with asyncio.timeout(2):
                with pytest.raises(RuntimeError, match="database_admission_unavailable"):
                    await verify_database(
                        launch, first, replace(second, readiness_timeout_seconds=0.1)
                    )
            assert await busy.scalar(text("SELECT pg_backend_pid()")) == pid
        assert await verify_database(launch, first, second) == 0
    finally:
        await second.dispose()
        await first.dispose()
