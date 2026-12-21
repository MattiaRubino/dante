"""Revalidate native edit boundaries inside the caller's transaction."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .activity_edit_snapshot_api import (
    ActivityCoreEditCommand,
    EditProfileChange,
    revise_activity_core_in_session,
)
from .personal_plan import ProtectedPlanError


@dataclass(frozen=True)
class Profile:
    title: str
    revision: int
    description: str | None
    location: str | None
    color_code: str | None


async def profile(db: AsyncSession, actor: UUID, ref: UUID) -> Profile:
    row = (
        (
            await db.execute(
                text("SELECT * FROM dante.get_self_activity_profile(:actor,:ref)"),
                {"actor": actor, "ref": ref},
            )
        )
        .mappings()
        .one()
    )
    return Profile(
        row["title"], row["revision"], row["description"], row["location"], row["color_code"]
    )


async def rename(
    db: AsyncSession, actor: UUID, ref: UUID, old: Profile, new: str, operation: str, *, event: bool
) -> None:
    change = EditProfileChange(
        expected_revision=old.revision,
        title=new,
        description=old.description,
        location=old.location,
        color_code=old.color_code,
    )
    if event:
        await db.execute(
            text(
                "SELECT * FROM dante.revise_self_event_profile(:actor,:ref,:operation,:expected_revision,:title,:description,:location,:color_code)"
            ),
            {"actor": actor, "ref": ref, "operation": operation, **change.model_dump()},
        )
    else:
        await revise_activity_core_in_session(
            db,
            actor=actor,
            activity_ref=ref,
            body=ActivityCoreEditCommand(operation_id=operation, profile=change),
        )


async def destruction(
    db: AsyncSession,
    actor: UUID,
    ref: UUID,
    *,
    event: bool,
    expected: str | None = None,
    scope: Literal["event_once", "event_instance", "event_series"] = "event_once",
) -> str:
    args = {"actor": actor, "ref": ref, "scope": scope}
    if expected is not None:
        count = await db.scalar(
            text(
                "SELECT dante.delete_self_temporal_hard(:actor,:ref,:scope,:expected)"
                if event
                else "SELECT dante.delete_self_activity_hard(:actor,:ref,:expected)"
            ),
            {**args, "expected": expected},
        )
        if not count:
            raise ProtectedPlanError
        return expected
    if not event:
        # Standalone activities use the editor's session CAS. The caller also
        # binds profile, placement and configuration revisions. Never cascade
        # to a session the user didn't review.
        from hashlib import sha256

        if await db.scalar(
            text("SELECT EXISTS (SELECT FROM dante.list_self_subject_sessions(:actor,:ref))"), args
        ):
            raise ProtectedPlanError
        return sha256(b"").hexdigest()
    value = await db.scalar(
        text("SELECT dante.get_self_temporal_hard_delete_fingerprint(:actor,:ref,:scope)"), args
    )
    if not value:
        raise ProtectedPlanError
    return str(value)


async def impact(db: AsyncSession, actor: UUID, ref: UUID) -> str:
    stamp = await db.scalar(
        text("SELECT dante.get_self_activity_recording_impact_hash(:actor,:ref)"),
        {"actor": actor, "ref": ref},
    )
    if not stamp:
        raise ProtectedPlanError
    return str(stamp)


async def standalone_event(db: AsyncSession, actor: UUID, ref: UUID, schedule: UUID) -> None:
    if not await db.scalar(
        text("""
        SELECT NOT EXISTS (SELECT FROM dante.get_self_event_recurring_seed(:actor,:ref))
        AND NOT EXISTS (SELECT FROM dante.get_self_event_recurrence(:actor,:ref))
        AND NOT EXISTS (SELECT FROM dante.resolve_self_schedule_movement_policy(:actor,:schedule))
        AND NOT EXISTS (SELECT FROM dante.temporal_constraint c JOIN dante.scoped_current_material_state s
          ON s.scoped_owner_ref=c.constraint_ref AND s.facet_code='temporal_constraint.rule'
          WHERE c.subject_native_ref=:ref)
        AND 1=(SELECT count(*) FROM dante.schedule sc JOIN dante.schedule_current_placement p
          ON p.scoped_owner_ref=sc.schedule_ref WHERE sc.subject_native_ref=:ref)
        """),
        {"actor": actor, "ref": ref, "schedule": schedule},
    ):
        raise ProtectedPlanError
