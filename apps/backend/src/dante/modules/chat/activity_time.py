"""One owned Activity, never a topic, series, or sum of namesakes."""

import re
from datetime import date, datetime, timedelta
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.estimates import Span, minutes
from dante.modules.temporal.availability_guard import lock_roots
from dante.modules.temporal.recording_evidence import recordings
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.time import local_day_utc_bounds

from .facts import month_number


class Scope(BaseModel):
    """Server-only purpose and version references. Never a cached duration or title."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    month: date
    targets: tuple[UUID, ...]
    basis: str
    chosen: UUID | None


def clarification(it: bool) -> str:
    return (
        "Quale attività intendi? Puoi specificare il giorno e l'orario."
        if it
        else "Which activity do you mean? You can specify the day and time."
    )


def unavailable(it: bool) -> str:
    return (
        "Non posso verificare il tempo registrato per questa attività."
        if it
        else "I can't verify the recorded time for this activity."
    )


def choice(text_value: str) -> str | None:
    value = " ".join(text_value.lower().split()).rstrip(".?!")
    if value in ("quella", "questa", "that one", "this one"):
        return "ambiguous"
    written = re.fullmatch(
        r"(?:(?:quella del|il|del) )?(\d{1,2}) ([a-z]+)(?: (\d{4}))?(?: alle (\d{1,2})(?::(\d\d))?)?",
        value,
    )
    if written and (month := month_number(written[2])):
        suffix = f"{month:02d}-{int(written[1]):02d}"
        if written[3]:
            suffix = f"{written[3]}-{suffix}"
        if written[4]:
            suffix += f" · {int(written[4]):02d}:{written[5] or '00'}"
        return suffix
    match = re.fullmatch(
        r"(?:(?:quella del|il|on) )?(\d{4}-\d\d-\d\d)(?:(?: alle | at | · | )(\d\d:\d\d))?[.?!]?",
        value,
    )
    if match:
        return match[1] + (" · " + match[2] if match[2] else "")
    return None


async def options(
    db: AsyncSession, ctx: DanteContext, refs: tuple[UUID, ...]
) -> tuple[str, dict[UUID, str]] | None:
    """A primary placement is a disambiguator only. Revalidate it at every use."""
    if len(refs) not in (1, 2) or len(set(refs)) != len(refs):
        return None
    rows = (
        await db.execute(
            text("""
        SELECT a.activity_ref,a.profile_revision,a.title,c.material_state_ref,
          coalesce(z.resolved_start_at,b.starts_at) AS instant, f.starts_local_at AS civil
        FROM dante.activity_intention a
        LEFT JOIN dante.schedule s ON s.subject_native_ref=a.activity_ref
        LEFT JOIN dante.schedule_current_placement c ON c.scoped_owner_ref=s.schedule_ref
        LEFT JOIN dante.schedule_placement_named_zone_state z USING(material_state_ref)
        LEFT JOIN dante.schedule_placement_absolute_state b USING(material_state_ref)
        LEFT JOIN dante.schedule_placement_floating_local_state f USING(material_state_ref)
        LEFT JOIN dante.get_self_activity_schedule_roles(:actor,CAST(:refs AS uuid[])) r
          ON r.schedule_ref=s.schedule_ref
        WHERE a.activity_ref=ANY(CAST(:refs AS uuid[])) AND a.retired_at IS NULL
          AND a.self_person_ref=:actor AND (r.role_code='envelope' OR r.role_code IS NULL)
        ORDER BY a.activity_ref LIMIT 3
    """),
            {"actor": ctx.self_person_ref, "refs": list(refs)},
        )
    ).all()
    if (
        tuple(row.activity_ref for row in rows) != refs
        or len({row.title.casefold() for row in rows}) != 1
    ):
        return None
    zone = ZoneInfo(ctx.effective_zone_id)
    labels = {}
    for row in rows:
        local = row.instant.astimezone(zone) if row.instant else row.civil
        if local:
            labels[row.activity_ref] = f"{local:%Y-%m-%d} · {local:%H:%M}"
    if await matching(db, ctx, rows[0].title) != refs:
        return None
    if len(refs) > 1 and len(set(labels.values())) != len(refs):
        return None
    basis = sha256(
        repr(
            (
                ctx.self_person_ref,
                ctx.effective_zone_id,
                [(r.activity_ref, r.profile_revision, r.material_state_ref) for r in rows],
                labels,
            )
        ).encode()
    ).hexdigest()
    return basis, labels


async def matching(db: AsyncSession, ctx: DanteContext, title: str) -> tuple[UUID, ...]:
    return tuple(
        await db.scalars(
            select(Activity.activity_ref)
            .where(
                Activity.self_person_ref == ctx.self_person_ref,
                Activity.retired_at.is_(None),
                func.lower(Activity.title) == func.lower(title),
            )
            .order_by(Activity.activity_ref)
            .limit(3)
        )
    )


async def resolve(db: AsyncSession, ctx: DanteContext, month: date, title: str) -> Scope | None:
    await lock_roots(db, ctx.self_person_ref)
    if title in {"quella", "quello", "that", "that one", "questa", "this one"}:
        return None
    refs = await matching(db, ctx, title)
    fresh = await options(db, ctx, refs)
    if not fresh:
        return None
    return Scope(
        month=month, targets=refs, basis=fresh[0], chosen=refs[0] if len(refs) == 1 else None
    )


async def select_option(
    db: AsyncSession, ctx: DanteContext, scope: Scope, token: str
) -> Scope | None:
    await lock_roots(db, ctx.self_person_ref)
    fresh = await options(db, ctx, scope.targets)
    if scope.chosen or not fresh or fresh[0] != scope.basis:
        return None
    candidates = [
        ref
        for ref, label in fresh[1].items()
        if token in {label, label[:10], label[5:], label[5:10]}
    ]
    if len(candidates) != 1:
        return None
    return scope.model_copy(update={"chosen": candidates[0]})


async def project(
    db: AsyncSession, ctx: DanteContext, scope: Scope, it: bool, now: datetime
) -> tuple[str, list[str] | None]:
    await lock_roots(db, ctx.self_person_ref)
    fresh = await options(db, ctx, scope.targets)
    if not fresh or fresh[0] != scope.basis:
        return unavailable(it), None
    if not scope.chosen:
        if len(fresh[1]) != 2:
            return clarification(it), None
        return clarification(it), sorted(fresh[1].values())
    if scope.chosen not in scope.targets:
        return unavailable(it), None
    zone = ctx.effective_zone_id
    month = scope.month
    start, _ = local_day_utc_bounds(month, zone)
    end, _ = local_day_utc_bounds((month.replace(day=28) + timedelta(days=4)).replace(day=1), zone)
    end = min(end, now)
    if start >= end:
        return unavailable(it), None
    try:
        cut = await recordings(db, ctx, frozenset({scope.chosen}))
    except PermissionError, ValueError:
        return unavailable(it), None
    attempts = cut.attempts[scope.chosen]
    active: list[Span] = []
    opened = 0
    completed = set()
    for attempt in attempts:
        if attempt.start >= end or (attempt.end and attempt.end <= start):
            continue
        if not attempt.end:
            opened += 1
            continue
        if attempt.end <= attempt.start:
            return unavailable(it), None
        completed.add(attempt.session)
        active.extend(
            Span(max(left, start), min(right, end))
            for left, right in attempt.active
            if left < end and right > start
        )
    total, seconds = divmod(int(minutes(tuple(active)) * 60), 60)
    period = f"{month:%Y-%m} · {zone}"
    if not completed:
        message = "Nessuna sessione conclusa registrata" if it else "No completed sessions recorded"
    elif it:
        message = f"{total} min {seconds} s di tempo attivo registrato per questa attività, escluse le pause e senza contare due volte le sovrapposizioni"
    else:
        message = f"{total} min {seconds} s of active time recorded for this activity, excluding pauses and counting overlaps once"
    return f"{period} · {message}. " + (
        f"Sessioni aperte escluse {opened}." if it else f"Open sessions excluded {opened}."
    ), None
