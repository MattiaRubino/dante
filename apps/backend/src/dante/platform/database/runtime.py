"""Process-scoped SQLAlchemy runtime and bounded readiness probing."""

from asyncio import timeout
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from time import perf_counter

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from dante.platform.config.database import DatabaseSettings
from dante.platform.observability.database import instrument_database_engine
from dante.platform.observability.metrics import DatabaseTelemetry

_RUNTIME_IDENTITY = "dante_runtime"
_TRUSTED_SEARCH_PATH = "pg_catalog,dante,pg_temp"


def runtime_identity(session_user: str, current_user: str, search_path: str) -> bool:
    """Compare the effective identity and namespace on the sampled connection."""
    return (
        session_user == _RUNTIME_IDENTITY
        and current_user == _RUNTIME_IDENTITY
        and search_path.replace(" ", "") == _TRUSTED_SEARCH_PATH
    )


async def writable_primary(session: AsyncSession) -> bool:
    """Check the very transaction used to resolve an uncertain commit."""
    return (
        await session.scalar(
            text(
                "SELECT NOT pg_catalog.pg_is_in_recovery() "
                "AND pg_catalog.current_setting('transaction_read_only') = 'off'"
            )
        )
        is True
    )


def commit_outcome_unknown(error: DBAPIError) -> bool:
    """For failures at transaction exit only. Never grants permission to retry a write."""
    return error.connection_invalidated or getattr(error.orig, "sqlstate", None) in {
        "08007",  # transaction_resolution_unknown
        "40003",  # statement_completion_unknown
    }


@dataclass(frozen=True, slots=True)
class DatabaseRuntime:
    """Long-lived engine/session factory owned by one backend process."""

    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    readiness_timeout_seconds: float
    telemetry: DatabaseTelemetry | None = None
    detach_telemetry: Callable[[], None] | None = None
    pool_limits: tuple[int, int] | None = None

    async def is_ready(self) -> bool:
        """Check reachability plus the fail-closed runtime DB identity contract."""
        started = perf_counter()
        ready = False
        try:
            async with timeout(self.readiness_timeout_seconds):
                async with self.engine.connect() as connection:
                    row = (
                        await connection.execute(
                            text(
                                "SELECT session_user, current_user, current_setting('search_path')"
                            )
                        )
                    ).one()
                    ready = runtime_identity(row[0], row[1], row[2])
                    return ready
        except OSError, SQLAlchemyError, TimeoutError:
            return False
        finally:
            if self.telemetry is not None:
                with suppress(Exception):
                    self.telemetry.record_readiness(
                        ready=ready,
                        duration=perf_counter() - started,
                    )

    async def dispose(self) -> None:
        """Release all pooled connections owned by this process."""
        if self.detach_telemetry is not None:
            with suppress(Exception):
                self.detach_telemetry()
        await self.engine.dispose()


def create_database_runtime(
    settings: DatabaseSettings,
    *,
    telemetry: DatabaseTelemetry | None = None,
    session_info: dict[str, object] | None = None,
) -> DatabaseRuntime:
    """Create the lazy process-scoped async PostgreSQL runtime."""
    engine = create_async_engine(
        settings.sqlalchemy_url(),
        connect_args={
            "connect_timeout": settings.connect_timeout_seconds,
            "application_name": "dante-backend",
            "options": "-c search_path=pg_catalog,dante,pg_temp",
        },
        pool_pre_ping=True,
        pool_size=settings.pool_size,
        max_overflow=settings.max_overflow,
        pool_timeout=settings.pool_timeout_seconds,
        hide_parameters=True,
        echo=False,
        echo_pool=False,
    )
    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=True,
        autobegin=False,
        info=session_info,
    )
    detach_telemetry = (
        instrument_database_engine(engine, telemetry) if telemetry is not None else None
    )
    return DatabaseRuntime(
        engine=engine,
        session_factory=session_factory,
        readiness_timeout_seconds=settings.readiness_timeout_seconds,
        telemetry=telemetry,
        detach_telemetry=detach_telemetry,
        pool_limits=(settings.pool_size, settings.max_overflow),
    )
