"""Verify the composition supplied by the launcher before starting any consumer."""

import asyncio
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from dante.modules.intelligence.application.process_inventory import (
    Cluster,
    Format,
    Inventory,
    Manifest,
    Role,
    Secret,
)
from dante.platform.config.database import DatabaseSettings
from dante.platform.config.settings import Environment, Settings
from dante.platform.database.runtime import DatabaseRuntime, runtime_identity

# The private reader and its receipts use the same epoch format.
PRIVATE_WATCH = Format("private-watch", 1, 1)


@dataclass(frozen=True, slots=True)
class Deployment:
    inventory: Inventory
    member: str
    updating: bool

    def bind(self, settings: Settings, *, reader: bool = False) -> Manifest:
        """Check steady state and, for rolling deployments, the simultaneous peak."""
        if not isinstance(self.inventory, Inventory) or type(self.updating) is not bool:
            raise ValueError("invalid_rollout")
        spec = next((m for m in self.inventory.members if m.process.role == self.member), None)
        if (
            spec is None
            or spec.role is not Role.API
            or not (spec.process.replicas or (self.updating and spec.process.extra_during_update))
            or (self.inventory.environment, spec.release, spec.build)
            != (settings.env.value, settings.release_sha, settings.build_id)
        ):
            raise ValueError("unexpected_process")
        advertised = {f for f in spec.formats if f.family == PRIVATE_WATCH.family}
        supported = {PRIVATE_WATCH} if reader and settings.env is not Environment.PROD else set()
        if advertised != supported:
            raise ValueError("unexpected_reader_format")
        required = {Secret.DATABASE, Secret.ACCOUNT}
        if settings.auth.email_platform_enabled:
            required.add(Secret.EMAIL)
        if required != spec.secrets:
            raise ValueError("unexpected_process_credentials")
        db = settings.database
        expected = 1 if settings.env is Environment.PROD else 2
        if len(spec.process.engines) != expected or spec.process.engines[0] != (
            db.pool_size,
            db.max_overflow,
        ):
            raise ValueError("unexpected_process_engines")
        self.inventory.verify(updating=False)
        if self.updating:
            self.inventory.verify(updating=True)
        return spec


def background_settings(settings: DatabaseSettings, spec: Manifest) -> DatabaseSettings:
    """A distinct bounded pool, using the same login, never a new endpoint."""
    size, overflow = spec.process.engines[1]
    return DatabaseSettings(
        host=settings.host,
        port=settings.port,
        name=settings.name,
        user=settings.user,
        password=settings.password,
        pool_size=size,
        max_overflow=overflow,
        connect_timeout_seconds=settings.connect_timeout_seconds,
        pool_timeout_seconds=min(settings.pool_timeout_seconds, spec.timeout_ms / 1000),
        readiness_timeout_seconds=settings.readiness_timeout_seconds,
    )


# No read of the owner's migration ledger. Resolve the actual required columns
# and SELECT privileges with zero source rows, in the same bounded probe.
_LIMITS = text("""
    SELECT session_user, current_user, current_setting('search_path'), current_database(),
           current_setting('max_connections')::integer,
           current_setting('superuser_reserved_connections')::integer
             + current_setting('reserved_connections')::integer,
           d.datconnlimit, r.rolconnlimit,
           NOT pg_is_in_recovery() AND current_setting('transaction_read_only') = 'off'
    FROM pg_catalog.pg_database d CROSS JOIN pg_catalog.pg_roles r
    WHERE d.datname=current_database() AND r.rolname=current_user
""")
_SHAPE = text("""
    SELECT t.turn_ref, w.execution_scope, w.execution_revision, w.reserved_us,
           p.scope, p.revision, q.owner_ref, q.ticket
    FROM dante.chat_turn t, dante.private_watch w, dante.execution_pool p, dante.watch_rotation q
    LIMIT 0
""")


async def verify_database(deployment: Deployment, *runtimes: DatabaseRuntime) -> int:
    """Recheck the live ceilings, including database and login restrictions."""
    inventory = deployment.inventory
    member = next((m for m in inventory.members if m.process.role == deployment.member), None)
    if (
        member is None
        or member.role is not Role.API
        or not runtimes
        or len({id(rt.engine.pool) for rt in runtimes}) != len(runtimes)
        or tuple(rt.pool_limits for rt in runtimes) != member.process.engines
    ):
        raise ValueError("unexpected_process_engines")
    try:
        # One deadline across identity, pool checkout and catalog checks.
        async with asyncio.timeout(min(rt.readiness_timeout_seconds for rt in runtimes)):
            limits = None
            for runtime in runtimes:
                async with runtime.engine.connect() as conn:
                    session, user, path, name, maximum, privileged, database, login, writable = (
                        await conn.execute(_LIMITS)
                    ).one()
                    if (
                        not runtime_identity(session, user, path)
                        or name != runtime.engine.url.database
                    ):
                        raise RuntimeError("database_identity_unavailable")
                    if writable is not True:
                        raise RuntimeError("writable_database_required")
                    current = Cluster(maximum, privileged, database, login)
                    if limits is not None and current != limits:
                        raise RuntimeError("database_limits_changed")
                    limits = current
                    await conn.execute(_SHAPE)
            return inventory.verify(updating=deployment.updating, cluster=limits)
    except TimeoutError, OSError, SQLAlchemyError:
        raise RuntimeError("database_admission_unavailable") from None
