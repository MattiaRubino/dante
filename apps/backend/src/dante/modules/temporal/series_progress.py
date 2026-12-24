"""Owner-only routine report. Reading never creates dates, Activities or Sessions."""

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext

from .availability_guard import lock_roots
from .home_read_plan import prepare_home_read
from .occurrence import (
    CalendarCoordinate,
    OccurrenceCandidate,
    _history_entry,
    evaluate_open_calendar_allowance,
    evaluate_recurrence_history,
)
from .occurrence_edit_inventory import OccurrenceEditInventoryApplication
from .recording_evidence import TimeSlice, measure, recordings
from .recurrence import CalendarRecurrence
from .recurring_series_reconciliation import MAX_SERIES_INVENTORY


@dataclass(frozen=True)
class Progress:
    due: int
    with_recording: int
    missed: int
    unresolved: int
    skipped: int
    missing_instance: int
    partial_marks: int
    time: TimeSlice
    open_series: bool


async def identify(
    db: AsyncSession, ctx: DanteContext, *, title: str | None = None, source: UUID | None = None
) -> tuple[UUID, int, UUID] | None:
    """Bind the unambiguous active source, not a homonymous Activity."""
    await lock_roots(db, ctx.self_person_ref)
    await prepare_home_read(db)
    rows = (
        await db.execute(
            text("""
        WITH owned AS MATERIALIZED (SELECT * FROM dante.list_self_routines(:actor))
        SELECT r.routine_ref,r.source_revision,h.material_state_ref,r.lifecycle_state
        FROM owned r
        LEFT JOIN dante.routine_recurrence_current_history h ON h.routine_ref=r.routine_ref AND h.current_until_at IS NULL
        WHERE lower(r.title)=lower(coalesce(CAST(:title AS text),
            (SELECT title FROM owned WHERE routine_ref=CAST(:source AS uuid))))
        LIMIT 2
    """),
            {"actor": ctx.self_person_ref, "title": title, "source": source},
        )
    ).all()
    if len(rows) != 1:
        return None
    r = rows[0]
    if (
        r.lifecycle_state != "active"
        or not r.material_state_ref
        or (source and r.routine_ref != source)
    ):
        return None
    return r.routine_ref, r.source_revision, r.material_state_ref


async def report(
    db: AsyncSession,
    ctx: DanteContext,
    source: UUID,
    first: date,
    stop: date,
    start: datetime,
    end: datetime,
    now: datetime,
) -> Progress:
    actor = ctx.self_person_ref
    (root,) = await lock_roots(db, actor)
    args = {"actor": actor, "source": source}
    history = tuple(
        _history_entry(row)
        for row in (
            await db.execute(
                text("""
      SELECT * FROM dante.list_self_routine_recurrence_history(:actor,:source)
    """),
                args,
            )
        ).mappings()
    )
    if not history or any(not isinstance(h.recurrence, CalendarRecurrence) for h in history):
        raise ValueError("unverified policy horizon")
    expected = set(
        evaluate_recurrence_history(
            history,
            start_date=first,
            end_date_exclusive=stop,
            effective_zone_id=ctx.effective_zone_id,
        )
    )
    allowance = await db.scalar(
        text(
            "SELECT allowed_count FROM dante.get_self_open_recurrence_allowance(:actor,'routine',:source)"
        ),
        args,
    )
    if (history[-1].recurrence.range_kind == "open") != (allowance is not None):
        raise ValueError("unverified allowance")
    if allowance is not None:
        admitted, _ = evaluate_open_calendar_allowance(
            history,
            start_date=first,
            end_date_exclusive=stop,
            effective_zone_id=ctx.effective_zone_id,
            allowed_count=allowance,
        )
        if set(admitted) != expected:
            raise ValueError("unverified open horizon")
    # Resolve a seed without invoking Timeline materialization. The complete
    # inventory also contains unscheduled dates and dates moved outside this month.
    seed = await db.scalar(
        text("""
      SELECT o.occurrence_ref FROM dante.activity_intention a
      CROSS JOIN LATERAL dante.get_self_occurrence(:actor,
          dante.get_self_materialized_activity_occurrence(:actor,a.activity_ref)) o
      WHERE a.self_person_ref=:actor AND o.source_native_ref=:source
        AND NOT dante.is_self_recurring_occurrence_superseded(:actor,o.occurrence_ref)
      LIMIT 1
    """),
        args,
    )
    if not seed:
        seed = await db.scalar(
            text("""
            SELECT occurrence_ref FROM dante.list_self_expected_occurrences_in_window(
                :actor,:start,:stop,:zone) WHERE source_native_ref=:source LIMIT 1
        """),
            dict(args, start=first, stop=stop, zone=ctx.effective_zone_id),
        )
    if not seed:
        raise ValueError("no verified inventory")
    inventory = await OccurrenceEditInventoryApplication(
        async_sessionmaker(await db.connection(), join_transaction_mode="create_savepoint")
    ).read_in_session(db, self_person_ref=actor, selected_occurrence_ref=seed)
    if inventory.source_native_ref != source:
        raise PermissionError
    coordinates: set[OccurrenceCandidate] = set()
    due: set[UUID] = set()
    skipped = 0
    identifiers = set()
    for item in inventory.occurrences:
        coord = item.coordinate
        if (
            not isinstance(coord, CalendarCoordinate)
            or not item.governing_recurrence_state_ref
            or not coord.resolved_at
            or item.origin_code != "recurrence_generated"
        ):
            raise ValueError("unverified occurrence")
        key = OccurrenceCandidate(item.governing_recurrence_state_ref, coord)
        if key in coordinates or item.occurrence_ref in identifiers:
            raise ValueError("duplicate coordinate")
        coordinates.add(key)
        identifiers.add(item.occurrence_ref)
        if start <= coord.resolved_at < end:
            if key not in expected:
                raise ValueError("unverified revision")
            if item.skipped:
                skipped += 1
            else:
                due.add(item.occurrence_ref)
    if not expected.issubset(coordinates):
        raise ValueError("incomplete materialization")
    bindings = (
        await db.execute(
            text("""
      SELECT occurrence_ref,activity_ref FROM dante.list_self_routine_occurrence_activities(
          :actor,CAST(:ids AS uuid[]))
    """),
            {"actor": actor, "ids": sorted(identifiers)},
        )
    ).all()
    by_id = {r.occurrence_ref: r.activity_ref for r in bindings}
    refs = frozenset(by_id.values())
    if len(bindings) != len(by_id) or len(refs) != len(by_id) or not identifiers.issuperset(by_id):
        raise ValueError("ambiguous binding")
    if not refs:
        return Progress(
            len(due),
            0,
            0,
            len(due),
            skipped,
            len(due),
            0,
            TimeSlice((), 0, 0),
            allowance is not None,
        )
    cut = await recordings(db, ctx, refs, max_attempts=MAX_SERIES_INVENTORY)
    if root != cut.root:
        raise ValueError("unverified cut")
    recorded = {
        ref
        for ref, attempts in cut.attempts.items()
        if any(a.end and a.end <= now for a in attempts)
    }
    scheduled_marks = set(
        await db.scalars(
            text("""
        SELECT DISTINCT activity_ref FROM dante.list_self_session_not_performed(:actor)
        WHERE activity_ref=ANY(CAST(:refs AS uuid[])) AND planned_schedule_ref IS NOT NULL
    """),
            {"actor": actor, "refs": list(refs)},
        )
    )
    cohort = {by_id[x] for x in due if x in by_id}
    if cut.skipped & recorded:
        raise ValueError("contradictory status")
    closed = len(cohort & recorded)
    missed = len(cohort & cut.skipped)
    return Progress(
        len(due),
        closed,
        missed,
        len(due) - closed - missed,
        skipped,
        len(due) - len(cohort),
        len(cohort & (scheduled_marks - cut.skipped)),
        measure(cut, start, end, now),
        allowance is not None,
    )
