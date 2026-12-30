"""Current self-owned placement only. Existence never proves a historical command."""

from datetime import UTC
from typing import Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.platform.time import resolve_local_time, validate_iana_timezone


class HistoricalPlacementSession(AsyncSession):
    """Dedicated host-side diagnosis of an isolated copy with an unverified suffix."""


class PlacementWindow(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    start: AwareDatetime
    end: AwareDatetime
    zone: str

    @model_validator(mode="after")
    def ordered(self) -> Self:
        validate_iana_timezone(self.zone)
        if self.start.astimezone(UTC) >= self.end.astimezone(UTC):
            raise ValueError("Invalid placement interval")
        return self


# Resolve by stable Schedule in one snapshot, never by title, date or equality of clocks.
_CURRENT = text("""
    SELECT a.starts_at, a.ends_at, n.resolved_start_at, n.resolved_end_at, n.zone_id,
           f.starts_local_at, f.ends_local_at
      FROM dante.schedule s
      JOIN dante.activity_intention i ON i.activity_ref=s.subject_native_ref
      JOIN dante.schedule_current_placement c ON c.scoped_owner_ref=s.schedule_ref
      JOIN dante.schedule_placement_state p ON p.schedule_ref=s.schedule_ref
           AND p.material_state_ref=c.material_state_ref
      LEFT JOIN dante.schedule_placement_absolute_state a ON a.material_state_ref=p.material_state_ref
      LEFT JOIN dante.schedule_placement_named_zone_state n ON n.material_state_ref=p.material_state_ref
      LEFT JOIN dante.schedule_placement_floating_local_state f ON f.material_state_ref=p.material_state_ref
     WHERE s.schedule_ref=:schedule AND i.self_person_ref=:person
       AND (CAST(:occurrence AS uuid) IS NULL OR
            dante.get_self_materialized_activity_occurrence(:person,i.activity_ref)=:occurrence)
""")


async def current_placement(
    db: AsyncSession,
    person: UUID,
    schedule: UUID,
    *,
    occurrence: UUID | None = None,
    viewer_zone: str | None = None,
) -> PlacementWindow | None:
    if isinstance(db, HistoricalPlacementSession):
        return None
    row = (
        await db.execute(
            _CURRENT, {"person": person, "schedule": schedule, "occurrence": occurrence}
        )
    ).one_or_none()
    if row is None:
        return None
    try:
        if row.starts_at is not None and row.ends_at is not None:
            return PlacementWindow(start=row.starts_at, end=row.ends_at, zone=viewer_zone or "UTC")
        if row.resolved_start_at is not None and row.resolved_end_at is not None:
            return PlacementWindow(
                start=row.resolved_start_at, end=row.resolved_end_at, zone=row.zone_id
            )
        if viewer_zone and row.starts_local_at is not None and row.ends_local_at is not None:
            return PlacementWindow(
                start=resolve_local_time(row.starts_local_at, viewer_zone),
                end=resolve_local_time(row.ends_local_at, viewer_zone),
                zone=viewer_zone,
            )
    except ValueError:
        # A floating hour in a gap or fold has no uniquely justified instant.
        return None
    return None
