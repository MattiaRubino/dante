"""HTTP/process bootstrap tests for the DANTE FastAPI application factory."""

import importlib
from base64 import urlsafe_b64encode
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid7

import pytest
from fastapi import routing
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.exc import DBAPIError
from starlette.routing import BaseRoute

from dante.auth.sessions import WEB_CLIENT_HEADER_NAME, WEB_CLIENT_HEADER_VALUE
from dante.bootstrap.app import create_app
from dante.platform.config.auth import AuthSettings
from dante.platform.config.database import DatabaseSettings
from dante.platform.config.settings import Environment, Settings

_lifespan_module = importlib.import_module("dante.bootstrap.lifespan")
_auth_service_module = importlib.import_module("dante.auth.service")
_TEST_PEPPER_KEY_ID = "test-password-v1"
_TEST_OTP_KEY_ID = "test-signup-otp-v1"
_CANONICAL_ORIGIN = "https://dante.test"


def _secret(raw: bytes) -> str:
    return urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


class _FakeDatabaseRuntime:
    def __init__(self, *, ready: bool) -> None:
        self.ready: bool = ready
        self.disposed: bool = False
        self.session_factory = object()

    async def is_ready(self) -> bool:
        return self.ready

    async def dispose(self) -> None:
        self.disposed = True


class _FakeAuthRuntime:
    def __init__(self) -> None:
        self.closed: bool = False
        self.service = object()

    async def aclose(self) -> None:
        self.closed = True


class _FakeAuthLifecycleRuntime:
    def __init__(self) -> None:
        self.closed: bool = False
        self.service = object()

    async def aclose(self) -> None:
        self.closed = True


def _database_settings() -> DatabaseSettings:
    return DatabaseSettings(
        host="127.0.0.1",
        port=5432,
        name="dante",
        user="dante_runtime",
        password=SecretStr("test-runtime-secret"),
    )


def _auth_settings() -> AuthSettings:
    return AuthSettings(
        canonical_web_origin=_CANONICAL_ORIGIN,
        password_current_pepper_key_id=_TEST_PEPPER_KEY_ID,
        password_peppers={_TEST_PEPPER_KEY_ID: SecretStr(_secret(b"p" * 32))},
        csrf_key=SecretStr(_secret(b"c" * 32)),
        signup_otp_current_key_id=_TEST_OTP_KEY_ID,
        signup_otp_keys={_TEST_OTP_KEY_ID: SecretStr(_secret(b"o" * 32))},
        smtp_host="smtp.dante.test",
        smtp_from_address="no-reply@dante.test",
        kdf_max_concurrency=1,
        kdf_max_queue_depth=1,
        signin_rate_capacity=10,
        signin_rate_window_seconds=60,
    )


def _settings(env: Environment = Environment.LOCAL, *, debug: bool = False) -> Settings:
    local_environment = env is Environment.LOCAL
    return Settings(
        env=env,
        release_sha="local" if local_environment else "abcdef123456",
        build_id="local" if local_environment else "build-42",
        debug=debug,
        database=_database_settings(),
        auth=_auth_settings(),
    )


def _install_fake_runtimes(
    monkeypatch: pytest.MonkeyPatch,
    *,
    ready: bool,
) -> tuple[_FakeDatabaseRuntime, _FakeAuthRuntime, _FakeAuthLifecycleRuntime]:
    database_runtime = _FakeDatabaseRuntime(ready=ready)
    auth_runtime = _FakeAuthRuntime()
    lifecycle_runtime = _FakeAuthLifecycleRuntime()

    monkeypatch.setattr(
        _lifespan_module,
        "create_database_runtime",
        lambda _settings, **_kwargs: database_runtime,
    )

    async def create_fake_auth_runtime(**_kwargs: object) -> _FakeAuthRuntime:
        return auth_runtime

    async def create_fake_lifecycle_runtime(**_kwargs: object) -> _FakeAuthLifecycleRuntime:
        return lifecycle_runtime

    monkeypatch.setattr(
        _lifespan_module,
        "create_auth_runtime",
        create_fake_auth_runtime,
    )
    monkeypatch.setattr(
        _lifespan_module,
        "create_auth_lifecycle_runtime",
        create_fake_lifecycle_runtime,
    )
    return database_runtime, auth_runtime, lifecycle_runtime


def _web_headers() -> dict[str, str]:
    return {
        "Origin": _CANONICAL_ORIGIN,
        "Sec-Fetch-Site": "same-origin",
        WEB_CLIENT_HEADER_NAME: WEB_CLIENT_HEADER_VALUE,
        "Content-Type": "application/json",
    }


def test_application_factory_accepts_explicit_valid_settings() -> None:
    app = create_app(_settings())

    assert app.title == "DANTE Backend"
    assert app.debug is False


def test_startup_prepares_included_routes_before_the_first_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)
    app = create_app(_settings(Environment.PROD))
    prepared: list[str] = []
    iterate = routing.iter_route_contexts

    def observe(
        routes: Sequence[BaseRoute | routing.RouteContext],
    ) -> Iterator[routing.RouteContext]:
        for context in iterate(routes):
            if isinstance(context.route, routing.APIRoute):
                prepared.append(context.route.path)
            yield context

    collections: list[int] = []
    monkeypatch.setattr(routing, "iter_route_contexts", observe)
    # Keep the spy local to the application, never replace the process collector.
    monkeypatch.setattr(
        _lifespan_module,
        "gc",
        SimpleNamespace(collect=lambda: collections.append(len(prepared))),
    )
    with TestClient(app) as client:
        assert "/api/v1/temporal/session-panel" in prepared
        projection = app.state.observability_runtime.projection
        assert "/api/v1/temporal/session-panel" in projection.routes
        assert "unmatched" in projection.routes
        assert projection.check_event("chat.authority.context", {"outcome": "allowed"})
        assert not projection.check_event("chat.authority.context", {"outcome": "foreign"})
        assert prepared.count("/health/ready") == 1
        assert collections == [len(prepared)]
        assert app.openapi_schema is None
        assert client.get("/health/ready").status_code == 200
        assert prepared.count("/health/ready") == 1
        assert collections == [len(prepared)]


def test_liveness_probe_uses_real_http_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)

    with TestClient(create_app(_settings())) as client:
        response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_probe_uses_real_http_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)

    with TestClient(create_app(_settings())) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_reports_dependency_unavailable_without_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=False)

    with TestClient(create_app(_settings())) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "not_ready"}


def test_lifespan_disposes_process_resources_in_reverse_ownership_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_runtime, auth_runtime, lifecycle_runtime = _install_fake_runtimes(
        monkeypatch,
        ready=True,
    )

    with TestClient(create_app(_settings())):
        assert (database_runtime.disposed, auth_runtime.closed, lifecycle_runtime.closed) == (
            False,
            False,
            False,
        )

    assert (database_runtime.disposed, auth_runtime.closed, lifecycle_runtime.closed) == (
        True,
        True,
        True,
    )


@pytest.mark.asyncio
async def test_auth_runtime_partial_startup_closes_already_owned_kdf(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lifecycle = {"started": False, "closed": False}

    class FakePasswordKdf:
        def __init__(self, **_kwargs: object) -> None:
            pass

        async def start(self) -> None:
            lifecycle["started"] = True

        async def aclose(self) -> None:
            lifecycle["closed"] = True

    def fail_http_client(**_kwargs: object) -> object:
        raise RuntimeError("synthetic http client construction failure")

    monkeypatch.setattr(_auth_service_module, "PasswordKdf", FakePasswordKdf)
    monkeypatch.setattr(_auth_service_module.httpx2, "AsyncClient", fail_http_client)

    with pytest.raises(RuntimeError, match="synthetic http client construction failure"):
        await _auth_service_module.create_auth_runtime(
            settings=_auth_settings(),
            database_runtime=cast(Any, _FakeDatabaseRuntime(ready=True)),
            release_sha="test-release",
        )

    assert lifecycle == {"started": True, "closed": True}


@pytest.mark.asyncio
async def test_ambiguous_commit_closes_original_session_before_reconciliation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = datetime.now(UTC)
    account_ref = uuid7()
    email_identity_ref = uuid7()
    credential_ref = uuid7()

    account = SimpleNamespace(status_code="active")
    email_identity = SimpleNamespace(verified_at=now)
    credential = SimpleNamespace(
        password_credential_ref=credential_ref,
        verifier="$argon2id$v=19$synthetic",
        pepper_key_id=_TEST_PEPPER_KEY_ID,
        updated_at=now,
    )

    class FakeSession:
        def __init__(self) -> None:
            self.closed = False
            self._scalar_values = iter((account, email_identity, credential))

        async def begin(self) -> None:
            return None

        async def execute(self, _statement: object) -> None:
            return None

        async def scalar(self, _statement: object) -> object:
            return next(self._scalar_values)

        def add(self, _row: object) -> None:
            return None

        async def commit(self) -> None:
            raise DBAPIError(
                statement=None,
                params=None,
                orig=RuntimeError("synthetic ambiguous commit"),
                connection_invalidated=True,
            )

        async def rollback(self) -> None:
            return None

        def in_transaction(self) -> bool:
            return True

        async def close(self) -> None:
            self.closed = True

    database_session = FakeSession()

    def session_factory() -> FakeSession:
        return database_session

    service = _auth_service_module.AuthService(
        session_factory=cast(Any, session_factory),
        settings=_auth_settings(),
        password_kdf=cast(Any, object()),
        breach_checker=cast(Any, object()),
        signin_limiter=cast(Any, object()),
    )
    snapshot = SimpleNamespace(
        account_ref=account_ref,
        email_identity_ref=email_identity_ref,
        password_credential_ref=credential_ref,
        verifier=credential.verifier,
        pepper_key_id=credential.pepper_key_id,
        credential_updated_at=credential.updated_at,
    )
    sentinel = object()
    reconciled = {"called": False}

    async def reconcile(**_kwargs: object) -> object:
        assert database_session.closed is True
        reconciled["called"] = True
        return sentinel

    monkeypatch.setattr(service, "_reconcile_ambiguous_session", reconcile)

    result = await service._finalize_signin(
        snapshot=cast(Any, snapshot),
        expected_comparison_key="person@example.com",
        replacement_verifier=None,
    )

    assert result is sentinel
    assert reconciled == {"called": True}


@pytest.mark.parametrize("env", [Environment.LOCAL, Environment.DEV, Environment.UAT])
def test_non_production_environments_expose_docs_and_openapi(
    env: Environment,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)

    with TestClient(create_app(_settings(env))) as client:
        docs_response = client.get("/docs")
        openapi_response = client.get("/openapi.json")
        redoc_response = client.get("/redoc")

    assert docs_response.status_code == 200
    assert openapi_response.status_code == 200
    assert redoc_response.status_code == 404

    schema = openapi_response.json()
    assert "/health/live" not in schema["paths"]
    assert "/health/ready" not in schema["paths"]
    expected_operations = {
        ("/api/v1/auth/signin", "post"): "auth_sign_in",
        ("/api/v1/auth/signup", "post"): "auth_begin_signup",
        ("/api/v1/auth/signup/verify", "post"): "auth_verify_signup",
        ("/api/v1/auth/signup/resend", "post"): "auth_resend_signup_verification",
        ("/api/v1/auth/recovery", "post"): "auth_request_password_recovery",
        ("/api/v1/auth/recovery/validate", "post"): "auth_validate_password_recovery",
        ("/api/v1/auth/reset-password", "post"): "auth_reset_password",
        ("/api/v1/auth/reauthenticate", "post"): "auth_reauthenticate",
        ("/api/v1/auth/session", "get"): "auth_get_session",
        ("/api/v1/auth/session", "delete"): "auth_log_out",
    }
    for (path, method), operation_id in expected_operations.items():
        assert schema["paths"][path][method]["operationId"] == operation_id


def test_production_disables_interactive_docs_and_openapi(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)

    with TestClient(create_app(_settings(Environment.PROD))) as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == 200


def test_fastapi_debug_reflects_validated_settings() -> None:
    app = create_app(_settings(debug=True))

    assert app.debug is True


def test_malformed_json_is_400_not_field_validation_422(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)

    with TestClient(create_app(_settings()), base_url=_CANONICAL_ORIGIN) as client:
        response = client.post(
            "/api/v1/auth/signin",
            content=b'{"email":',
            headers=_web_headers(),
        )

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "request.malformed"


def test_valid_json_field_failure_is_422(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)

    with TestClient(create_app(_settings()), base_url=_CANONICAL_ORIGIN) as client:
        response = client.post(
            "/api/v1/auth/signin",
            content=b'{"email":"person@example.com"}',
            headers=_web_headers(),
        )

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "request.validation_failed"
    assert body["errors"][0]["pointer"] == "/password"


def test_duplicate_origin_fails_closed_before_body_parsing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)
    headers = [
        ("Origin", _CANONICAL_ORIGIN),
        ("Origin", "https://evil.example"),
        ("Sec-Fetch-Site", "same-origin"),
        (WEB_CLIENT_HEADER_NAME, WEB_CLIENT_HEADER_VALUE),
        ("Content-Type", "application/json"),
    ]

    with TestClient(create_app(_settings()), base_url=_CANONICAL_ORIGIN) as client:
        response = client.post(
            "/api/v1/auth/signin",
            content=b'{"email":',
            headers=headers,
        )

    assert response.status_code == 403
    assert response.json()["code"] == "security.csrf_failed"


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/auth/signup",
        "/api/v1/auth/signup/verify",
        "/api/v1/auth/signup/resend",
        "/api/v1/auth/recovery",
        "/api/v1/auth/recovery/validate",
        "/api/v1/auth/reset-password",
        "/api/v1/auth/reauthenticate",
    ],
)
def test_m4_mutations_fail_closed_before_body_parsing_without_browser_origin(
    path: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)
    headers = {
        "Sec-Fetch-Site": "same-origin",
        WEB_CLIENT_HEADER_NAME: WEB_CLIENT_HEADER_VALUE,
        "Content-Type": "application/json",
    }

    with TestClient(create_app(_settings()), base_url=_CANONICAL_ORIGIN) as client:
        response = client.post(path, content=b'{"malformed":', headers=headers)

    assert response.status_code == 403
    assert response.json()["code"] == "security.csrf_failed"


def test_duplicate_content_type_is_malformed_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake_runtimes(monkeypatch, ready=True)
    headers = [
        ("Origin", _CANONICAL_ORIGIN),
        ("Sec-Fetch-Site", "same-origin"),
        (WEB_CLIENT_HEADER_NAME, WEB_CLIENT_HEADER_VALUE),
        ("Content-Type", "application/json"),
        ("Content-Type", "text/plain"),
    ]

    with TestClient(create_app(_settings()), base_url=_CANONICAL_ORIGIN) as client:
        response = client.post(
            "/api/v1/auth/signin",
            content=b"{}",
            headers=headers,
        )

    assert response.status_code == 400
    assert response.json()["code"] == "request.malformed"


def test_copy_cleanup_receives_configured_receipt_keys_before_serving(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from collections.abc import AsyncIterator
    from contextlib import asynccontextmanager

    from sqlalchemy.ext.asyncio import async_sessionmaker

    from dante.platform.config.receipts import RECEIPT_KEYS

    runtime, _, _ = _install_fake_runtimes(monkeypatch, ready=True)
    factory = async_sessionmaker(autobegin=False)
    runtime.session_factory = factory
    states: list[str] = []
    config = SecretStr(f"000000002:{_secret(b'x' * 32)},000000001:{_secret(b'y' * 32)}")
    settings = _settings(Environment.DEV).model_copy(update={"memory_receipt_keys": config})

    @asynccontextmanager
    async def observe(received: object, *, consumers: dict[object, object]) -> AsyncIterator[None]:
        assert received is factory
        async with factory() as db:
            ring = db.info[RECEIPT_KEYS]
            assert ring.active == "000000002"
            assert ring.keys == {"000000002": b"x" * 32, "000000001": b"y" * 32}
        states.append("started")
        yield
        assert not runtime.disposed
        states.append("stopped")

    monkeypatch.setattr(_lifespan_module.cleanup, "running", observe)
    with TestClient(create_app(settings)):
        assert states == ["started"]
    assert states == ["started", "stopped"]
    assert runtime.disposed


def test_failed_auth_bootstrap_cannot_start_background_consumers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from collections.abc import AsyncIterator
    from contextlib import asynccontextmanager

    database, _, _ = _install_fake_runtimes(monkeypatch, ready=True)
    starts = []

    @asynccontextmanager
    async def background(*args: object, **kwargs: object) -> AsyncIterator[None]:
        starts.append(True)
        yield

    async def unavailable(**kwargs: object) -> None:
        raise RuntimeError("auth_unavailable")

    monkeypatch.setattr(_lifespan_module, "recovery_worker", background)
    for service in ("cleanup", "presentation_retention", "period_work"):
        monkeypatch.setattr(getattr(_lifespan_module, service), "running", background)
    monkeypatch.setattr(_lifespan_module, "create_auth_runtime", unavailable)
    with pytest.raises(RuntimeError, match="auth_unavailable"), TestClient(create_app(_settings())):
        pytest.fail("invalid startup reached HTTP admission")
    assert database.disposed
    assert starts == []
