"""Keep one Activity and one Routine distinct. Never total namesakes."""

import re
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.estimates import Span, minutes
from dante.modules.intelligence.application.private_read import (
    PrivateRead,
    ReadDecision,
    ReadOperation,
)
from dante.modules.temporal import series_progress
from dante.modules.temporal.availability_guard import Root, lock_roots
from dante.modules.temporal.occurrence import (
    OccurrenceCheckpointLimitError,
    OccurrencePersistenceError,
    OccurrenceSourceNotFoundError,
)
from dante.modules.temporal.recording_evidence import RecordedWindow, recorded_window, recordings
from dante.modules.temporal.recurring_series_reconciliation import MAX_SERIES_INVENTORY
from dante.platform.database.mappings.activity import ActivityIntentionRow as Activity
from dante.platform.database.titles import title_expression
from dante.platform.time import local_day_utc_bounds
from dante.platform.titles import title_key

from .facts import month_number

_UNRESOLVED = {"quella", "quello", "that", "that one", "questa", "this one"}


class Identity(BaseModel):
    """Server-only purpose and version references. Never a cached duration or title."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    targets: tuple[UUID, ...]
    basis: str
    chosen: UUID | None
    routine: bool = False


class Scope(Identity):
    month: date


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
        or len({title_key(row.title) for row in rows}) != 1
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
                title_expression(Activity.title) == title_expression(title),
            )
            .order_by(Activity.activity_ref)
            .limit(3)
        )
    )


async def routine_options(
    db: AsyncSession, ctx: DanteContext, *, title: str | None = None, source: UUID | None = None
) -> tuple[str, dict[UUID, str]] | None:
    # Admission and clarification must not keep an aborted transaction
    # or consult another source when a read grant has been withdrawn.
    try:
        async with db.begin_nested():
            return await _routine_options(db, ctx, title=title, source=source)
    except DBAPIError as exc:
        if exc.connection_invalidated or getattr(exc.orig, "sqlstate", None) != "42501":
            raise
        return None


async def _routine_options(
    db: AsyncSession, ctx: DanteContext, *, title: str | None = None, source: UUID | None = None
) -> tuple[str, dict[UUID, str]] | None:
    identities = await series_progress.identities(db, ctx, title=title, source=source)
    if not identities:
        return None
    if len(identities) == 1:
        # Keep existing single-source presentation states valid.
        return sha256(repr(identities[0]).encode()).hexdigest(), {identities[0][0]: ""}
    starts = await series_progress.starts(db, ctx, identities)
    if not starts:
        return None
    zone = ZoneInfo(ctx.effective_zone_id)
    labels = {}
    for ref, instant in starts.items():
        local = instant.astimezone(zone)
        labels[ref] = f"{local.date().isoformat()} · {local:%H:%M}"
    if len(set(labels.values())) != 2:
        return None
    basis = sha256(
        repr((ctx.self_person_ref, ctx.effective_zone_id, identities, starts, labels)).encode()
    ).hexdigest()
    return basis, labels


async def resolve(
    db: AsyncSession, ctx: DanteContext, month: date, title: str, *, routine: bool = False
) -> Scope | None:
    if routine:
        if title in _UNRESOLVED:
            return None
        await lock_roots(db, ctx.self_person_ref)
        offered = await routine_options(db, ctx, title=title)
        if not offered:
            return None
        basis, labels = offered
        refs = tuple(labels)
        return Scope(
            month=month,
            targets=refs,
            chosen=refs[0] if len(refs) == 1 else None,
            basis=basis,
            routine=True,
        )
    identity = await bind_activity(db, ctx, title)
    return Scope(month=month, **identity.model_dump()) if identity else None


async def bind_activity(db: AsyncSession, ctx: DanteContext, title: str | None) -> Identity | None:
    """Bind the title once, under the same root as the placement options."""
    if not title or title in _UNRESOLVED:
        return None
    await lock_roots(db, ctx.self_person_ref)
    refs = await matching(db, ctx, title)
    fresh = await options(db, ctx, refs)
    if not fresh:
        return None
    return Identity(targets=refs, basis=fresh[0], chosen=refs[0] if len(refs) == 1 else None)


async def select_option[T: Identity](
    db: AsyncSession, ctx: DanteContext, scope: T, token: str
) -> T | None:
    await lock_roots(db, ctx.self_person_ref)
    if scope.chosen or not scope.targets:
        return None
    if scope.routine:
        fresh = await routine_options(db, ctx, source=scope.targets[0])
        if not fresh or tuple(fresh[1]) != scope.targets:
            return None
    else:
        fresh = await options(db, ctx, scope.targets)
    if not fresh or fresh[0] != scope.basis:
        return None
    candidates = [
        ref
        for ref, label in fresh[1].items()
        if token in {label, label[:10], label[5:], label[5:10]}
    ]
    if len(candidates) != 1:
        return None
    return scope.model_copy(update={"chosen": candidates[0]})


async def measure(
    db: AsyncSession,
    ctx: DanteContext,
    chosen: UUID,
    root: Root,
    start: datetime,
    end: datetime,
    now: datetime,
) -> RecordedWindow | None:
    """One authorized activity in one locked inventory, independent of civil period."""
    try:
        cut = await recordings(db, ctx, frozenset({chosen}), max_attempts=MAX_SERIES_INVENTORY)
        if cut.root != root or cut.attempts.keys() != {chosen}:
            return None
        return recorded_window(cut, start, end, now)
    except PermissionError, ValueError:
        return None


async def project(
    db: AsyncSession,
    ctx: DanteContext,
    scope: Scope,
    it: bool,
    now: datetime,
    *,
    work: UUID,
    access: ReadDecision,
) -> tuple[str, list[str] | None]:
    # The outer private_read performs the live publication check. Bind this
    # individual use before even resolving the title or the number of matches.
    expected = PrivateRead(
        work,
        ReadOperation.SESSIONS,
        ctx.principal.account_ref,
        ctx.principal.auth_session_ref,
        ctx.self_person_ref,
        ctx.self_person_ref,
    )
    # Historical or simulated query clocks do not grant current access.
    if not access.permits_use(expected, datetime.now(UTC)):
        return unavailable(it), None
    (root,) = await lock_roots(db, ctx.self_person_ref)
    zone = ctx.effective_zone_id
    month = scope.month
    start, _ = local_day_utc_bounds(month, zone)
    stop = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    end, _ = local_day_utc_bounds(stop, zone)
    end = min(end, now)
    if start >= end:
        return unavailable(it), None
    if scope.routine:
        if not scope.targets:
            return unavailable(it), None
        try:
            async with db.begin_nested():
                current = await _routine_options(db, ctx, source=scope.targets[0])
                if not current or current[0] != scope.basis or tuple(current[1]) != scope.targets:
                    return unavailable(it), None
                if not scope.chosen and len(scope.targets) == 2:
                    return clarification(it), sorted(current[1].values())
                if not scope.chosen or scope.chosen not in scope.targets:
                    return unavailable(it), None
                report = await series_progress.report(
                    db,
                    ctx,
                    scope.chosen,
                    month,
                    stop,
                    start,
                    end,
                    now,
                )
        except DBAPIError as exc:
            # Only a withdrawn read capability is an unavailable projection.
            # Connection loss, transaction aborts and programming errors still
            # belong to the transaction owner.
            if exc.connection_invalidated or getattr(exc.orig, "sqlstate", None) != "42501":
                raise
        except (
            PermissionError,
            ValueError,
            OccurrencePersistenceError,
            OccurrenceSourceNotFoundError,
            OccurrenceCheckpointLimitError,
        ):
            pass
        else:
            return progress_text(report, month, zone, it), None
        return (
            "Non posso verificare tutte le date della routine."
            if it
            else "I can't verify every date of the routine."
        ), None
    fresh = await options(db, ctx, scope.targets)
    if not fresh or fresh[0] != scope.basis:
        return unavailable(it), None
    if not scope.chosen:
        if len(fresh[1]) != 2:
            return clarification(it), None
        return clarification(it), sorted(fresh[1].values())
    if scope.chosen not in scope.targets:
        return unavailable(it), None
    measured = await measure(db, ctx, scope.chosen, root, start, end, now)
    if measured is None:
        return unavailable(it), None
    opened = measured.opened
    completed = measured.closed
    total, seconds = divmod(measured.active // timedelta(seconds=1), 60)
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


def elapsed(intervals: tuple[tuple[datetime, datetime], ...]) -> tuple[int, int]:
    return divmod(int(minutes(tuple(Span(a, b) for a, b in intervals)) * 60), 60)


def progress_text(report: series_progress.Progress, month: date, zone: str, it: bool) -> str:
    total, seconds = elapsed(report.time.intervals)
    duration = f"{total} min" + (f" {seconds} s" if seconds else "")

    def say(italian: str, english: str) -> str:
        return italian if it else english

    heading = f"{month:%Y-%m} · {zone}"
    if report.open_series:
        heading += say(
            " · Serie aperta, totale finale sconosciuto", " · Open series, final count unknown"
        )
    if report.due:
        dates = say(
            f"Per data originaria, {report.with_recording} su {report.due} occorrenze con almeno una sessione conclusa, {report.missed} non svolte e {report.unresolved} da verificare.",
            f"By original date, {report.with_recording} of {report.due} occurrences with a completed session, {report.missed} marked not performed and {report.unresolved} unverified.",
        )
    else:
        dates = say("Nessuna data dovuta nel periodo.", "No occurrences due in this period.")
    if report.missing_instance:
        dates += say(
            f" Tra quelle da verificare, {report.missing_instance} senza attività collegata.",
            f" Of those, {report.missing_instance} without a linked activity.",
        )
    if report.skipped:
        dates += say(
            f" Date saltate escluse dal conteggio · {report.skipped}.",
            f" Skipped dates excluded · {report.skipped}.",
        )
    if report.partial_marks:
        dates += say(
            f" Occorrenze con singole parti segnate come non svolte · {report.partial_marks}.",
            f" Occurrences with individual parts marked not performed · {report.partial_marks}.",
        )
    n = report.time.closed
    if n:
        label = (
            say("1 sessione conclusa", "1 completed session")
            if n == 1
            else say(f"{n} sessioni concluse", f"{n} completed sessions")
        )
        actual = say(
            f"Nel mese hai registrato **{duration}** di tempo attivo in {label}, al netto di pause e sovrapposizioni.",
            f"This month you recorded **{duration}** of active time in {label}, excluding pauses and overlaps.",
        )
    else:
        actual = say(
            "Nessuna sessione conclusa registrata nel mese.",
            "No completed sessions recorded this month.",
        )
    if report.time.opened:
        actual += say(
            f" Sessioni aperte escluse · {report.time.opened}.",
            f" Open sessions excluded · {report.time.opened}.",
        )
    return f"{heading}\n\n{actual}\n\n{dates}"
