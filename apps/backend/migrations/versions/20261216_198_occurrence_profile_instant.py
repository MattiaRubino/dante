"""Reuse resolved instants while reading accepted recurring profile edits.

Revision ID: 20261216_198
Revises: 20261216_197

The write path and coordinate resolver keep their complete zone validation.
CREATE OR REPLACE preserves the existing function owner and grants.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20261216_198"
down_revision: str | None = "20261216_197"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_PROFILE_PATCH = r"""
CREATE OR REPLACE FUNCTION dante.get_self_occurrence_profile_patch(
    actor uuid, requested_occurrence uuid
) RETURNS jsonb
LANGUAGE plpgsql SECURITY DEFINER STABLE PARALLEL RESTRICTED
SET search_path=pg_catalog,dante,pg_temp AS $$
#variable_conflict error
DECLARE bound_source uuid; combined jsonb; stored_instant timestamptz;
BEGIN
    -- The edit already carries its accepted effective zone. Reuse only
    -- an instant from this owned occurrence, never one supplied by a caller.
    -- The civil-day comparison below still uses each edit's own zone.
    SELECT o.source_native_ref,
           CASE WHEN o.origin_code <> 'explicit_extra'
                THEN COALESCE(o.resolved_at, o.expected_at) END
      INTO bound_source, stored_instant
      FROM dante.get_self_occurrence(actor,requested_occurrence) o;
    IF NOT FOUND THEN
        RAISE EXCEPTION USING ERRCODE='23503',
            CONSTRAINT='occurrence_edit_unavailable',
            MESSAGE='Occurrence outside self scope';
    END IF;

    SELECT jsonb_object_agg(field.key,field.value ORDER BY edits.revision)
      INTO combined
      FROM dante.occurrence_profile_edit edits
      CROSS JOIN LATERAL jsonb_each(edits.profile_patch) field
     WHERE edits.self_person_ref=actor
       AND edits.source_native_ref=bound_source
       AND CASE
           WHEN edits.selected_occurrence_ref=requested_occurrence
                AND edits.scope_code<>'from_next' THEN TRUE
           WHEN edits.scope_code='this_and_following'
                AND NOT requested_occurrence=ANY(edits.excluded_occurrence_refs) THEN
               (
                   COALESCE(stored_instant, dante.occurrence_edit_coordinate_instant(
                       actor,requested_occurrence,edits.effective_zone_id)) > GREATEST(edits.anchor_at,edits.accepted_at)
                   OR (
                       COALESCE(stored_instant, dante.occurrence_edit_coordinate_instant(
                       actor,requested_occurrence,edits.effective_zone_id)) AT TIME ZONE edits.effective_zone_id
                   )::date = (
                       edits.anchor_at AT TIME ZONE edits.effective_zone_id
                   )::date
               )
           WHEN edits.scope_code='from_next'
                AND NOT requested_occurrence=ANY(edits.excluded_occurrence_refs) THEN
               COALESCE(stored_instant, dante.occurrence_edit_coordinate_instant(
                       actor,requested_occurrence,edits.effective_zone_id)) > GREATEST(edits.anchor_at,edits.accepted_at)
           ELSE FALSE
       END;

    RETURN COALESCE(combined,'{}'::jsonb);
END;
$$;
"""


def upgrade() -> None:
    op.get_bind().exec_driver_sql(_PROFILE_PATCH)


def downgrade() -> None:
    raise RuntimeError("Recurring profile projection requires a forward migration")
