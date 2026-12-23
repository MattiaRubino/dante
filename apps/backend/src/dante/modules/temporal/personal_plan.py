"""One future placement. No authority to edit adjacent schedules or recordings."""

from datetime import datetime
from hashlib import sha256
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext

from .activity_replan_api import (
    ActivityReplanCommand,
    ReplanRow,
    _read,
    _validated_plan,
    apply_activity_replan_in_session,
)
from .authoring import TemporalAuthoringApplication
from .reality_objective_api import validate_session_sources
from .schedule import NamedZoneLocalIntervalPlacement


class ProtectedPlanError(ValueError):
    """The operation requires the native editor."""


class Source(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    activity: UUID
    schedule: UUID
    state: UUID
    occurrence: UUID | None = None
    revision: str
    start: datetime
    end: datetime

    def command(self, start: datetime, end: datetime, operation: UUID) -> ActivityReplanCommand:
        return ActivityReplanCommand(
            operation_id=f"chat:{operation}",
            envelope=ReplanRow(
                schedule_ref=self.schedule,
                expected_material_state_ref=self.state,
                starts_local_at=start,
                ends_local_at=end,
            ),
        )


# The editor may support more operations than the assistant. Abort on any
# active policy or structure outside this narrowly reviewed set.
_SIMPLE = text("""
SELECT p.revision FROM dante.get_self_activity_profile(:actor,:activity) p
WHERE p.title=:title
AND dante.get_self_materialized_activity_occurrence(:actor,:activity) IS NOT DISTINCT FROM CAST(:occurrence AS uuid)
AND NOT EXISTS (SELECT 1 FROM dante.list_self_subject_sessions(:actor,:activity))
AND CASE WHEN CAST(:occurrence AS uuid) IS NULL THEN true ELSE NOT EXISTS (
    SELECT 1 FROM dante.list_self_subject_sessions(:actor,CAST(:occurrence AS uuid))) END
AND NOT EXISTS (SELECT 1 FROM dante.get_self_activity_responsibility(:actor,:activity)
    WHERE responsible_person_ref IS DISTINCT FROM :actor)
AND NOT EXISTS (SELECT 1 FROM dante.list_self_plan_work(:actor) w
    CROSS JOIN LATERAL dante.list_self_plan_dependencies(:actor,w.plan_ref) dep
    WHERE dep.active AND :activity IN (dep.prerequisite_activity_ref,dep.dependent_activity_ref))
AND NOT EXISTS (SELECT 1 FROM dante.get_self_activity_decomposition(:actor,:activity))
AND NOT EXISTS (SELECT 1 FROM dante.resolve_self_schedule_movement_policy(:actor,:schedule))
AND NOT EXISTS (SELECT 1 FROM dante.temporal_constraint c JOIN dante.scoped_current_material_state s
    ON s.scoped_owner_ref=c.constraint_ref AND s.facet_code='temporal_constraint.rule'
    WHERE c.subject_native_ref=:activity)
""")


async def inspect_materialized_source(
    db: AsyncSession, ctx: DanteContext, activity: UUID, title: str
) -> Source:
    """Identify a candidate without holding a calendar lock during optimization.

    The occurrence owner must verify the rule and policy before adoption.
    """
    occurrence = await db.scalar(
        text("SELECT dante.get_self_materialized_activity_occurrence(:actor,:activity)"),
        {"actor": ctx.self_person_ref, "activity": activity},
    )
    if occurrence is None:
        raise ProtectedPlanError
    return await inspect_source(db, ctx, activity, title, occurrence=occurrence)


async def inspect_source(
    db: AsyncSession,
    ctx: DanteContext,
    activity: UUID,
    title: str,
    *,
    allow_reminder: bool = False,
    occurrence: UUID | None = None,
) -> Source:
    actor = ctx.self_person_ref
    snap = await _read(db, actor, activity)
    if (
        len(snap.schedules) != 1
        or snap.not_performed
        or snap.objectives
        or (not allow_reminder and snap.reminder and snap.reminder.enabled)
        or (snap.placement_lock and snap.placement_lock.locked)
    ):
        raise ProtectedPlanError
    row = snap.schedules[0]
    if (
        row.role_code != "envelope"
        or row.temporal_form not in {"named_zone_local", "floating_local"}
        or row.end_zone_id
        or (row.zone_id and row.zone_id != ctx.effective_zone_id)
        or not row.placement_material_state_ref
        or not row.starts_local_at
        or not row.ends_local_at
        or row.starts_local_at.date() != row.ends_local_at.date()
        or any(x.second or x.microsecond for x in (row.starts_local_at, row.ends_local_at))
    ):
        raise ProtectedPlanError
    revision = await db.scalar(
        _SIMPLE,
        {
            "actor": actor,
            "activity": activity,
            "title": title,
            "schedule": row.schedule_ref,
            "occurrence": occurrence,
        },
    )
    if revision is None:
        raise ProtectedPlanError
    return Source(
        activity=activity,
        occurrence=occurrence,
        schedule=row.schedule_ref,
        state=row.placement_material_state_ref,
        start=row.starts_local_at,
        end=row.ends_local_at,
        revision=sha256(f"{revision}:{snap.model_dump_json()}".encode()).hexdigest(),
    )


async def preflight(
    db: AsyncSession,
    ctx: DanteContext,
    source: Source,
    start: datetime,
    end: datetime,
    operation: UUID,
) -> None:
    changes, placements = _validated_plan(
        await _read(db, ctx.self_person_ref, source.activity), source.command(start, end, operation)
    )
    if len(changes) != 1 or len(placements) != 1 or changes[0].schedule_ref != source.schedule:
        raise ProtectedPlanError


async def move(
    db: AsyncSession,
    ctx: DanteContext,
    source: Source,
    title: str,
    start: datetime,
    end: datetime,
    operation: UUID,
) -> Source:
    if (
        await inspect_source(db, ctx, source.activity, title, occurrence=source.occurrence)
        != source
    ):
        raise ProtectedPlanError
    await apply_activity_replan_in_session(
        db,
        actor=ctx.self_person_ref,
        activity_ref=source.activity,
        body=source.command(start, end, operation),
    )
    await validate_session_sources(db, ctx.self_person_ref, source.activity)
    current = await inspect_source(db, ctx, source.activity, title, occurrence=source.occurrence)
    if (
        current.state == source.state
        or current.schedule != source.schedule
        or (current.start, current.end) != (start, end)
    ):
        raise ProtectedPlanError
    return current


async def create(
    db: AsyncSession,
    ctx: DanteContext,
    title: str,
    placement: NamedZoneLocalIntervalPlacement,
    operation: UUID,
    *,
    event: bool,
) -> UUID:
    factory = async_sessionmaker(await db.connection(), join_transaction_mode="create_savepoint")
    author = TemporalAuthoringApplication(factory)
    key = f"chat:{operation}"
    if event:
        result = await author.create_event(
            self_person_ref=ctx.self_person_ref, operation_id=key, title=title, placement=placement
        )
    else:
        result = await author.create_activity(
            self_person_ref=ctx.self_person_ref, operation_id=key, title=title, placement=placement
        )
    if not result.schedule or result.item.title != title or result.replayed:
        raise ProtectedPlanError
    return result.item.subject_native_ref
