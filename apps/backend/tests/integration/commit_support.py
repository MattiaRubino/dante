"""Interrupt the real psycopg commit of one selected integration-test transaction."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
import pytest
from sqlalchemy import Connection, event
from sqlalchemy.ext.asyncio import AsyncEngine


@contextmanager
def lost_commit(
    engine: AsyncEngine, statement_part: str, *, committed: bool, stale_snapshot: str | None = None
) -> Iterator[None]:
    """Disconnect on either side of COMMIT. Never disrupt receipt-only probes."""
    armed = False
    interrupted = False
    routed = False

    def route_recovery(conn: Connection) -> None:
        nonlocal routed
        if interrupted and stale_snapshot is not None:
            assert not routed, "Recovery must not loop on a stale connection"
            snapshot = psycopg.sql.Literal(stale_snapshot).as_string()
            conn.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            conn.exec_driver_sql("SET TRANSACTION SNAPSHOT " + snapshot)
            routed = True

    def observe(
        conn: Connection, cursor: Any, statement: str, parameters: Any, ctx: Any, many: bool
    ) -> None:
        nonlocal armed
        if statement_part not in statement:
            return
        if ctx.compiled_parameters[0].get("replay_only"):
            return
        assert not armed, "A second mutation was attempted during recovery"
        armed = True
        driver = conn.connection.driver_connection
        assert isinstance(driver, psycopg.AsyncConnection)
        commit = driver.commit

        async def disconnect() -> None:
            nonlocal interrupted
            if committed:
                await commit()
            await driver.close()
            interrupted = True
            raise psycopg.OperationalError("Lost PostgreSQL commit acknowledgement")

        patch.setattr(driver, "commit", disconnect)

    with pytest.MonkeyPatch.context() as patch:
        event.listen(engine.sync_engine, "begin", route_recovery)
        event.listen(engine.sync_engine, "before_cursor_execute", observe)
        try:
            yield
            assert interrupted, "The selected transaction never reached commit"
            assert routed == (stale_snapshot is not None)
        finally:
            event.remove(engine.sync_engine, "before_cursor_execute", observe)
            event.remove(engine.sync_engine, "begin", route_recovery)
