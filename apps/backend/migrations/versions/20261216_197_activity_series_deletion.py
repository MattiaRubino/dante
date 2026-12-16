"""Traverse independent, unrecorded Activity series once, after the normal CAS.

Revision ID: 20261216_197
Revises: 20261213_196

Keep the existing owner-only graph engine and ACL. Derive the series lookup
from the same selection as instance deletion (including creation receipts).
Never take root IDs or dependency metadata from caller-supplied temp tables.
"""

from collections.abc import Sequence
from textwrap import indent

from alembic import op

revision: str = "20261216_197"
down_revision: str | None = "20261213_196"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_GRAPH = "dante.delete_self_activity_lifecycle_graph(uuid,uuid,text,uuid)"
_DELETE = "dante.delete_self_temporal_hard(uuid,uuid,text,text)"

_SERIES = """
    -- Private series entry. The second argument is the Routine already
    -- owner-checked and locked by delete_self_temporal_hard.
    IF requested_scope='activity_series' THEN
        roots := ARRAY(
{selection}
        );

        -- Only leaf trees in a stable snapshot can share one FK closure.
        -- Even a single decomposition edge or real attempt keeps the entire
        -- ordered series on the original subtree and Session/Actual path.
        IF cardinality(roots)<2
           OR current_setting('transaction_isolation')<>'serializable'
           OR EXISTS (
               SELECT 1 FROM dante.activity_decomposition AS edge
                WHERE edge.parent_activity_ref=ANY(roots)
                   OR edge.child_activity_ref=ANY(roots)
           )
           OR EXISTS (
               SELECT 1 FROM dante.session_execution_subject AS subject
                WHERE subject.subject_native_ref=ANY(roots)
           ) THEN
            FOREACH root_ref IN ARRAY roots LOOP
                deleted_count := deleted_count + dante.delete_self_activity_tree(
                    requested_actor,root_ref
                );
            END LOOP;
            RETURN deleted_count;
        END IF;

        PERFORM 1 FROM dante.activity_intention AS activity
         WHERE activity.activity_ref=ANY(roots)
           AND activity.self_person_ref=requested_actor
           AND activity.retired_at IS NULL
         ORDER BY activity.activity_ref FOR UPDATE;
        GET DIAGNOSTICS added=ROW_COUNT;
        IF added<>cardinality(roots) THEN
            RAISE EXCEPTION USING ERRCODE='23503',
                CONSTRAINT='activity_lifecycle_unavailable';
        END IF;
        PERFORM 1 FROM dante.native_address AS address
         WHERE address.native_ref=ANY(roots)
         ORDER BY address.native_ref FOR UPDATE;
    ELSE
        roots := ARRAY[requested_activity];
"""


def _replace(body: str, old: str, new: str, count: int = 1) -> str:
    if body.count(old) != count:
        raise RuntimeError(f"Unexpected Activity deletion definition at {old!r}")
    return body.replace(old, new)


def _wrap(body: str, start: str, end: str, prefix: str) -> str:
    if body.count(start) != 1 or body.count(end) != 1:
        raise RuntimeError(f"Unexpected lifecycle block at {start!r}")
    original = body[body.index(start) : body.index(end)]
    return _replace(
        body, original, prefix + indent(original.rstrip(), "    ") + "\n    END IF;\n\n"
    )


def _definitions(graph: str, deletion: str) -> tuple[str, str]:
    start = (
        "  IF requested_scope IN ('activity_instance','activity_series') THEN\n"
        "    FOR generated IN\n"
    )
    end = "\n    LOOP\n      -- Reuse the single canonical"
    if deletion.count(start) != 1 or deletion.count(end) != 1:
        raise RuntimeError("Unexpected generated Activity selection")
    selection = deletion.split(start)[1].split(end)[0]
    selection = _replace(
        selection,
        "g.source_native_ref=source\n"
        "               AND (requested_scope='activity_series' OR g.occurrence_ref=occurrence)",
        "g.source_native_ref=series_source",
        2,
    )
    deletion = _replace(
        deletion,
        start,
        """  IF requested_scope='activity_series' THEN
    affected:=affected+dante.delete_self_activity_lifecycle_graph(
        requested_actor,source,'activity_series',NULL
    );
  ELSIF requested_scope='activity_instance' THEN
    FOR generated IN
""",
    )
    graph = _replace(
        graph,
        "    owned record;",
        "    owned record;\n    series_source ALIAS FOR $2;\n    roots uuid[];\n    root_ref uuid;",
    )
    graph = _replace(
        graph,
        "requested_scope NOT IN ('sessions','named','single','activity')",
        "requested_scope NOT IN ('sessions','named','single','activity','activity_series')",
    )
    owned = "    SELECT * INTO owned FROM dante.activity_intention AS activity"
    temp = "    -- The temporary tables are recreated"
    graph = _wrap(graph, owned, temp, _SERIES.format(selection=indent(selection, "      ")))
    graph = _replace(
        graph,
        "IF requested_scope='activity' THEN",
        "IF requested_scope IN ('activity','activity_series') THEN",
        3,
    )
    for predicate in (
        "WHERE address.native_ref=requested_activity\n        ON CONFLICT",
        "WHERE activity.activity_ref=requested_activity\n        ON CONFLICT",
        "objective.subject_native_ref=requested_activity",
        "policy.subject_native_ref=requested_activity",
    ):
        graph = _replace(graph, predicate, predicate.replace("=requested_activity", "=ANY(roots)"))

    sessions = "    -- Session is a NativeRef root"
    objectives = "    -- Some Activity-owned domain records"
    graph = _wrap(graph, sessions, objectives, "    IF requested_scope<>'activity_series' THEN\n")
    return graph, deletion


def upgrade() -> None:
    db = op.get_bind()
    graph, deletion = (
        db.exec_driver_sql("SELECT pg_get_functiondef(%s::regprocedure)", (signature,)).scalar_one()
        for signature in (_GRAPH, _DELETE)
    )
    for definition in _definitions(graph, deletion):
        db.exec_driver_sql(definition.replace("%", "%%"))


def downgrade() -> None:
    raise RuntimeError("Activity series deletion requires a forward migration")
