"""Owner-only routine report. Reading never creates dates, Activities or Sessions."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext

from .availability_guard import lock_roots
from .home_read_plan import prepare_home_read
from .occurrence import (
    MAX_CHECKPOINT_DAYS,
    CalendarCoordinate,
    OccurrenceCandidate,
    OccurrenceCheckpointLimitError,
    OccurrenceInputError,
    RecurrenceHistoryEntry,
    _history_entry,
    evaluate_open_calendar_allowance,
    evaluate_recurrence_history,
)
from .occurrence_edit_inventory import OccurrenceEditInventoryApplication
from .recording_evidence import TimeSlice, measure, recordings
from .recurrence import CalendarRecurrence
from .recurring_series_reconciliation import MAX_SERIES_INVENTORY, MAX_SERIES_SCAN_DAYS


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


type Identity = tuple[UUID, int, UUID]


async def identities(
    db: AsyncSession, ctx: DanteContext, *, title: str | None = None, source: UUID | None = None
) -> tuple[Identity, ...]:
    """Resolve the complete one- or two-source set. Never truncate namesakes."""
    await lock_roots(db, ctx.self_person_ref)
    await prepare_home_read(db)
    rows = (
        await db.execute(
            text("""
        WITH owned AS MATERIALIZED (SELECT * FROM dante.list_self_routines(:actor))
        SELECT r.routine_ref,r.source_revision,h.material_state_ref,r.lifecycle_state
        FROM owned r
        LEFT JOIN dante.routine_recurrence_current_history h ON h.routine_ref=r.routine_ref AND h.current_until_at IS NULL
        WHERE normalize(casefold(normalize(r.title) COLLATE "pg_unicode_fast"))=normalize(casefold(normalize(coalesce(CAST(:title AS text),
            (SELECT title FROM owned WHERE routine_ref=CAST(:source AS uuid)))) COLLATE "pg_unicode_fast"))
        ORDER BY r.routine_ref LIMIT 3
    """),
            {"actor": ctx.self_person_ref, "title": title, "source": source},
        )
    ).all()
    if not 1 <= len(rows) <= 2 or any(
        r.lifecycle_state != "active" or not r.material_state_ref for r in rows
    ):
        return ()
    if source and all(r.routine_ref != source for r in rows):
        return ()
    return tuple((r.routine_ref, r.source_revision, r.material_state_ref) for r in rows)


def _first_start(history: tuple[RecurrenceHistoryEntry, ...], zone: str) -> datetime | None:
    """Find the first scheduled instant, not the rule boundary or first visible placement."""
    dates: list[date] = []
    last_stop = None
    for entry in history:
        spec = entry.recurrence
        if not isinstance(spec, CalendarRecurrence):
            return None
        dates.append(spec.effective_from)
        # Later states replace the old suffix from their effective date.
        last_stop = spec.effective_until
    # A fully replaced bootstrap may have no wall time. Check actual
    # candidates after the native evaluator has removed superseded ones.
    if not dates or (min(dates) - date.min).days < 4:
        return None
    cursor = min(dates) - timedelta(days=2)
    budget = MAX_SERIES_SCAN_DAYS
    while budget > 0:
        if (date.max - cursor).days <= MAX_CHECKPOINT_DAYS + 2:
            return None
        if last_stop and (cursor - last_stop).days >= 2:
            return None
        stop = cursor + timedelta(days=MAX_CHECKPOINT_DAYS)
        for day, entry in zip(dates, history, strict=True):
            left = day if entry.recurrence.range_kind == "expected_count" else max(day, cursor)
            budget -= max(1, (stop - left).days + 4)
        if budget < 0:
            return None
        candidates = evaluate_recurrence_history(
            history, start_date=cursor, end_date_exclusive=stop, effective_zone_id=zone
        )
        if candidates:
            starts = []
            for item in candidates:
                if (
                    not isinstance(item.coordinate, CalendarCoordinate)
                    or not item.coordinate.resolved_at
                ):
                    return None
                starts.append(item.coordinate.resolved_at)
            return min(starts)
        cursor = stop
    return None


async def starts(
    db: AsyncSession, ctx: DanteContext, choices: tuple[Identity, ...]
) -> dict[UUID, datetime] | None:
    """Read both rule histories together, under the same lock as identities()."""
    histories: dict[UUID, list[RecurrenceHistoryEntry]] = {ref: [] for ref, _, _ in choices}
    rows = (
        (
            await db.execute(
                text("""
        SELECT x.ref, h.* FROM unnest(CAST(:refs AS uuid[])) AS x(ref)
        CROSS JOIN LATERAL dante.list_self_routine_recurrence_history(:actor,x.ref) AS h
        ORDER BY x.ref,h.current_from_at,h.material_state_ref LIMIT :bound
    """),
                {
                    "actor": ctx.self_person_ref,
                    "refs": list(histories),
                    "bound": MAX_SERIES_INVENTORY + 1,
                },
            )
        )
        .mappings()
        .all()
    )
    if len(rows) > MAX_SERIES_INVENTORY:
        return None
    for row in rows:
        histories[row["ref"]].append(_history_entry(row))
    result = {}
    for ref, _, state in choices:
        history = histories[ref]
        if not history or history[-1].material_state_ref != state:
            return None
        try:
            first = _first_start(tuple(history), ctx.effective_zone_id)
        except OccurrenceCheckpointLimitError, OccurrenceInputError, OverflowError:
            return None
        if not first:
            return None
        result[ref] = first
    return result


async def report(
    db: AsyncSession,
    ctx: DanteContext,
    source: UUID,
    first: date,
    stop: date,
    start: datetime,
    end: datetime,
    now: datetime,
    *,
    required_activity: UUID | None = None,
    limit: int = MAX_SERIES_INVENTORY,
) -> Progress:
    if type(limit) is not int or not 1 <= limit <= MAX_SERIES_INVENTORY:
        raise ValueError("invalid inventory budget")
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
    if len(expected) > limit:
        raise ValueError("occurrence budget exceeded")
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
    # Anchor by source. Neither a visible date nor a linked Activity is
    # required, even if the whole month was skipped or moved elsewhere.
    seed = await db.scalar(
        text("SELECT dante.get_self_routine_inventory_seed(:actor,:source)"), args
    )
    if not seed:
        raise ValueError("no verified inventory")
    inventory = await OccurrenceEditInventoryApplication(
        async_sessionmaker(await db.connection(), join_transaction_mode="create_savepoint")
    ).read_in_session(db, self_person_ref=actor, selected_occurrence_ref=seed)
    if inventory.source_native_ref != source:
        raise PermissionError
    if len(inventory.occurrences) > limit:
        raise ValueError("inventory budget exceeded")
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
    if required_activity is not None and not any(
        by_id.get(key) == required_activity for key in due
    ):
        raise PermissionError("activity outside requested series cohort")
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
    cut = await recordings(db, ctx, refs, max_attempts=limit, include_parts=True)
    if root != cut.root:
        raise ValueError("unverified cut")
    recorded = {
        ref
        for ref, attempts in cut.attempts.items()
        if any(a.end and a.end <= now for a in attempts)
    }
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
        len(cohort & cut.partial_marks),
        measure(cut, start, end, now),
        allowance is not None,
    )
