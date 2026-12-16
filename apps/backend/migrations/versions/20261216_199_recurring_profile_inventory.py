"""Reuse owned inventory instants for following-scope preview and acceptance.

Revision ID: 20261216_199
Revises: 20261216_198

Retain the original signatures, owner, ACL and transaction checks. Neither
the caller nor a previous preview supplies these candidate instants.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261216_199"
down_revision: str | None = "20261216_198"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PREVIEW = "dante.get_self_occurrence_profile_edit_preview(uuid,uuid,text,text)"
_ACCEPT = "dante.accept_self_occurrence_profile_edit(uuid,uuid,text,bigint,uuid,text,text,jsonb)"


def _reuse_instant(definition: str, indent: int) -> str:
    # Each following-scope path validates requested_zone on the selected
    # anchor before iterating its self-scoped inventory. Only generated
    # candidates reach this assignment. Keep the resolver for civil time.
    spaces = " " * indent
    anchor = "anchor:=dante.occurrence_edit_coordinate_instant(actor,selected_ref,requested_zone);"
    resolver = (
        "dante.occurrence_edit_coordinate_instant(\n"
        f"{spaces}    actor,candidate.occurrence_ref,requested_zone\n"
        f"{spaces})"
    )
    old = f"instant:={resolver};"
    inventory = "SELECT * FROM dante.list_self_recurrence_edit_occurrences(actor,selected_ref)"
    guard = "candidate.origin_code<>'recurrence_generated'"
    markers = (anchor, inventory, guard, old)
    offsets = [definition.find(marker) for marker in markers]
    if offsets != sorted(offsets) or any(definition.count(marker) != 1 for marker in markers):
        raise RuntimeError("Unexpected recurring profile candidate lookup")
    return definition.replace(
        old,
        "instant:=COALESCE(candidate.resolved_at,candidate.expected_at,\n"
        f"{spaces}    dante.occurrence_edit_coordinate_instant(\n"
        f"{spaces}        actor,candidate.occurrence_ref,requested_zone\n"
        f"{spaces}    ));",
    )


def upgrade() -> None:
    db = op.get_bind()
    for signature, indent in ((_PREVIEW, 12), (_ACCEPT, 8)):
        definition = db.exec_driver_sql(
            "SELECT pg_get_functiondef(%s::regprocedure)", (signature,)
        ).scalar_one()
        db.exec_driver_sql(_reuse_instant(definition, indent).replace("%", "%%"))


def downgrade() -> None:
    raise RuntimeError("Recurring profile inventory requires a forward migration")
