"""PostgreSQL authority, receipt and recovery boundaries for private work."""

from typing import Any

import psycopg
import pytest

pytestmark = pytest.mark.postgres


def test_runtime_cannot_open_an_epoch_or_rewrite_a_receipt(migrated_database: Any) -> None:
    db = migrated_database
    with psycopg.connect(
        **db.connection_kwargs("dante_runtime", db.cluster.runtime_password)
    ) as conn:
        assert conn.execute(
            """SELECT
               has_table_privilege('dante.watch_epoch','INSERT'),
               has_column_privilege('dante.watch_epoch','generation','UPDATE'),
               has_column_privilege('dante.watch_epoch','state','UPDATE'),
               has_column_privilege('dante.watch_epoch','guard','UPDATE'),
               has_table_privilege('dante.watch_revision','DELETE'),
               has_any_column_privilege('dante.watch_revision','UPDATE'),
               has_any_column_privilege('dante.watch_publication','UPDATE'),
               has_any_column_privilege('dante.watch_consumption','UPDATE'),
               has_column_privilege('dante.watch_check','units','UPDATE'),
               has_column_privilege('dante.watch_check','generation','UPDATE')"""
        ).fetchone() == (False, False, False, True, False, False, False, False, False, True)
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE dante.watch_epoch SET state='OPEN'")
        conn.rollback()
