"""Internal Home proposals. No provider output or client-supplied plan is executable."""

from datetime import date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.temporal import application as temporal
from dante.modules.temporal import availability, personal_plan
from dante.modules.temporal.activity_window import window as window
from dante.modules.temporal.schedule import NamedZoneLocalIntervalPlacement
from dante.platform.time import local_day_utc_bounds, resolve_local_time

from .temporal_gateway import placement


class RefusalError(Exception):
    def __init__(self, it: str, en: str):
        self.it = it
        self.en = en


def busy(
    rows: list[temporal.TimelineItem], day: date, zone: str, skip: UUID | None
) -> list[tuple[int, int]]:
    intervals = []
    for row in rows:
        if skip and getattr(row, "schedule_ref", None) == skip:
            continue
        _, record = placement(row, day, ZoneInfo(zone), occupancy=True)
        fields = {f.name: f.value for f in record.fields}
        start = fields.get("start")
        end = fields.get("end")
        if fields["form"] != "clock" or not isinstance(start, int) or not isinstance(end, int):
            raise RefusalError(
                "Ci sono impegni senza orario preciso. Verifica la disponibilità nella Timeline.",
                "Some entries have no precise time. Check availability in the Timeline.",
            )
        intervals.append((start, end))
    return sorted(intervals)


def validate_clock(
    start: datetime, end: datetime, zone: str, now: datetime
) -> NamedZoneLocalIntervalPlacement:
    left, right = local_day_utc_bounds(start.date(), zone)
    if start.date() != end.date() or right - left != timedelta(days=1):
        raise RefusalError(
            "Per intervalli tra due giorni o con cambio d\u2019ora usa la Timeline.",
            "Use the Timeline for overnight or clock-change intervals.",
        )
    slot = NamedZoneLocalIntervalPlacement(start, end, zone)
    if not slot.resolved_start_at or slot.resolved_start_at <= now:
        raise RefusalError(
            "Posso intervenire solo su impegni futuri.", "Only future entries are supported."
        )
    return slot


async def protect_slot(
    db: AsyncSession, ctx: DanteContext, start: datetime, end: datetime, skip: UUID | None
) -> None:
    """Extra proof after the existing Home shape and native movement checks."""
    proof = await availability.personal_day(db, ctx, start.date())
    if proof is None:
        raise personal_plan.ProtectedPlanError
    check_coverage(proof, ctx, start, end, skip)


def check_coverage(
    proof: availability.Basis, ctx: DanteContext, start: datetime, end: datetime, skip: UUID | None
) -> None:
    """Check one placement against the authorized, locked calendar slice."""
    zone = ctx.effective_zone_id
    if (
        proof.account != ctx.principal.account_ref
        or proof.session != ctx.principal.auth_session_ref
        or proof.display_zone != zone
        or proof.request.zone != zone
        or len(proof.roots) != 1
        or proof.roots[0].person != ctx.self_person_ref
    ):
        raise personal_plan.ProtectedPlanError
    left = resolve_local_time(start, zone)
    right = resolve_local_time(end, zone)
    if not proof.request.span.start <= left < right <= proof.request.span.end:
        raise personal_plan.ProtectedPlanError
    if any(
        b.schedule != skip and left < b.interval.end and right > b.interval.start
        for b in proof.occupied
    ):
        raise personal_plan.ProtectedPlanError
