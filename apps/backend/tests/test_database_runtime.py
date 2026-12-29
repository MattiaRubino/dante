"""Fast contract tests for the CP3 SQLAlchemy runtime boundary."""

import pytest
from pydantic import SecretStr
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.pool import AsyncAdaptedQueuePool

from dante.platform.config.database import DatabaseSettings
from dante.platform.database.runtime import commit_outcome_unknown, create_database_runtime


def _settings() -> DatabaseSettings:
    return DatabaseSettings(
        host="db.internal",
        port=5432,
        name="dante",
        user="dante_runtime",
        password=SecretStr("p@ss:/word"),
        connect_timeout_seconds=7,
        pool_size=3,
        max_overflow=4,
        pool_timeout_seconds=11.5,
        readiness_timeout_seconds=1.25,
    )


def test_database_url_is_structured_and_redacts_password() -> None:
    settings = _settings()

    url = settings.sqlalchemy_url()

    assert url.drivername == "postgresql+psycopg"
    assert url.username == "dante_runtime"
    assert url.host == "db.internal"
    assert url.port == 5432
    assert url.database == "dante"
    assert "p@ss:/word" not in str(url)
    assert "***" in str(url)
    assert "%40" in url.render_as_string(hide_password=False)


def test_runtime_uses_bounded_async_pool_and_explicit_session_semantics() -> None:
    runtime = create_database_runtime(_settings())
    try:
        assert isinstance(runtime.engine.sync_engine.pool, AsyncAdaptedQueuePool)
        assert runtime.engine.sync_engine.pool.size() == 3
        assert runtime.engine.sync_engine.pool.timeout() == 11.5
        assert runtime.readiness_timeout_seconds == 1.25

        session = runtime.session_factory()
        assert isinstance(session, AsyncSession)
        assert session.sync_session.autobegin is False
        assert session.sync_session.expire_on_commit is False
        assert session.autoflush is True
    finally:
        runtime.engine.sync_engine.dispose()


def test_runtime_engine_never_enables_sql_parameter_echo() -> None:
    runtime = create_database_runtime(_settings())
    try:
        assert runtime.engine.echo is False
        assert runtime.engine.sync_engine.hide_parameters is True
    finally:
        runtime.engine.sync_engine.dispose()


def test_process_services_are_local_to_each_session() -> None:
    service = object()
    runtime = create_database_runtime(_settings(), session_info={"service": service})
    try:
        first = runtime.session_factory()
        assert first.info.pop("service") is service
        assert runtime.session_factory().info["service"] is service
    finally:
        runtime.engine.sync_engine.dispose()


@pytest.mark.parametrize(
    ("state", "invalidated", "unknown"),
    [
        ("08007", False, True),
        ("40003", False, True),
        (None, True, True),
        (None, False, False),
        ("23505", False, False),
        ("40001", False, False),
        ("40P01", False, False),
        ("42501", False, False),
    ],
)
def test_commit_reconciliation_requires_an_unresolved_outcome(
    state: str | None, invalidated: bool, unknown: bool
) -> None:
    class DriverError(Exception):
        sqlstate = state

    error = DBAPIError(None, None, DriverError(), connection_invalidated=invalidated)
    assert commit_outcome_unknown(error) is unknown
