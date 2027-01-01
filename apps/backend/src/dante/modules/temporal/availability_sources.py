"""Private Temporal inputs. Never pass titles, search filters or UI pagination."""

from collections.abc import AsyncIterator, Iterable
from datetime import date, timedelta
from itertools import batched
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.temporal.occurrence import (
    MAX_CHECKPOINT_DAYS,
    MAX_CHECKPOINT_OCCURRENCES,
    CalendarCoordinate,
    OccurrenceCandidate,
    RecurrenceHistoryEntry,
    _history_entry,
    _occurrence,
    evaluate_recurrence_history,
)
from dante.modules.temporal.recurrence import CalendarRecurrence


class IncompleteError(ValueError):
    """The native projection cannot witness the entire problem."""


# Use current placements, not generated dates, to find moved exceptions.
# Project every occupied interval (not just one Schedule per Occurrence).
# The role suppression rule is the native Activity envelope/interval rule.
_PLACEMENTS = text("""
WITH activities AS MATERIALIZED (
    SELECT activity_ref, dante.get_self_materialized_activity_occurrence(
        :actor,activity_ref) AS occurrence_ref
      FROM dante.activity_intention
     WHERE self_person_ref=:actor AND retired_at IS NULL
), roles AS MATERIALIZED (
    SELECT r.schedule_ref, r.role_code, s.subject_native_ref
      FROM dante.get_self_activity_schedule_roles(
        :actor, ARRAY(SELECT activity_ref FROM activities)) r
      JOIN dante.schedule s USING(schedule_ref)
), owned AS (
    SELECT a.activity_ref AS subject, a.occurrence_ref
      FROM activities a
    UNION ALL
    -- A first Event has at most one source and that source at most one
    -- first Occurrence. Bound each function separately so their default
    -- row estimates do not multiply across Events. Keep unlinked Events.
    SELECT e.event_ref, first_link.first_occurrence_ref
      FROM dante.event_expectation e
      LEFT JOIN LATERAL (
          SELECT seed.first_occurrence_ref
            FROM (
                SELECT source_event_ref
                  FROM dante.get_self_event_recurring_seed(:actor,e.event_ref)
                 LIMIT 1
            ) binding
            CROSS JOIN LATERAL dante.get_self_event_recurring_first_by_source(
                :actor,binding.source_event_ref) seed
           LIMIT 1
      ) first_link ON true
     WHERE e.self_person_ref=:actor
    UNION ALL
    SELECT o.occurrence_ref,o.occurrence_ref
      FROM dante.list_self_scheduled_occurrences(:actor) o
)
SELECT s.schedule_ref, c.material_state_ref, o.subject, o.occurrence_ref, r.role_code,
       p.temporal_form_code AS form,
       lower(d.date_span) AS first_day, upper(d.date_span) AS after_day,
       l.starts_local_at AS floating_start, l.ends_local_at AS floating_end,
       n.zone_id, n.end_zone_id, n.starts_local_at, n.ends_local_at,
       n.resolved_start_at, n.resolved_end_at, a.starts_at, a.ends_at,
       coarse.local_date
  FROM owned o
  JOIN dante.schedule s ON s.subject_native_ref=o.subject
  JOIN dante.schedule_current_placement c ON c.scoped_owner_ref=s.schedule_ref
  JOIN dante.schedule_placement_state p USING(material_state_ref)
  LEFT JOIN roles r ON r.schedule_ref=s.schedule_ref
  LEFT JOIN dante.schedule_placement_date_state d USING(material_state_ref)
  LEFT JOIN dante.schedule_placement_floating_local_state l USING(material_state_ref)
  LEFT JOIN dante.schedule_placement_named_zone_state n USING(material_state_ref)
  LEFT JOIN dante.schedule_placement_absolute_state a USING(material_state_ref)
  LEFT JOIN dante.schedule_placement_coarse_local_period_state coarse USING(material_state_ref)
 WHERE (o.occurrence_ref IS NULL OR o.subject=o.occurrence_ref OR NOT dante.is_self_recurring_occurrence_superseded(
         :actor,o.occurrence_ref))
   AND (r.role_code IS DISTINCT FROM 'envelope'
        OR NOT EXISTS (SELECT FROM roles child
            WHERE child.subject_native_ref=o.subject AND child.role_code='interval'))
 ORDER BY s.schedule_ref LIMIT :bound
""")

_SOURCES = text("""
    SELECT 'event' AS family,e.event_ref AS source
      FROM dante.event_expectation e
      JOIN dante.event_recurrence_current_history h USING(event_ref)
     WHERE e.self_person_ref=:actor AND h.current_until_at IS NULL
    UNION ALL
    SELECT 'routine',r.routine_ref FROM dante.list_self_routines(:actor) r
      JOIN dante.routine_recurrence_current_history h USING(routine_ref)
     WHERE r.lifecycle_state='active' AND h.current_until_at IS NULL
    ORDER BY source LIMIT :bound
""")


# Keep each result set bounded in number of sources. The native evaluator
# orders each history by its own effective timestamp and material state.
_HISTORY_BATCH = 64
_HISTORIES = text("""
    SELECT x.source, h.* FROM unnest(CAST(:events AS uuid[])) AS x(source)
    CROSS JOIN LATERAL dante.list_self_event_recurrence_history(:actor,x.source) h
    UNION ALL
    SELECT x.source, h.* FROM unnest(CAST(:routines AS uuid[])) AS x(source)
    CROSS JOIN LATERAL dante.list_self_routine_recurrence_history(:actor,x.source) h
""")


async def _histories(
    db: AsyncSession, actor: UUID, sources: Iterable[tuple[str, UUID]]
) -> AsyncIterator[tuple[UUID, tuple[RecurrenceHistoryEntry, ...]]]:
    for group in batched(sources, _HISTORY_BATCH, strict=False):
        events = [source for family, source in group if family == "event"]
        routines = [source for family, source in group if family == "routine"]
        entries: dict[UUID, list[RecurrenceHistoryEntry]] = {source: [] for _, source in group}
        if len(entries) != len(group) or len(events) + len(routines) != len(group):
            raise IncompleteError("source")
        result = await db.execute(
            _HISTORIES, {"actor": actor, "events": events, "routines": routines}
        )
        for row in result.mappings():
            entries[row["source"]].append(_history_entry(row))
        for source, history in entries.items():
            yield source, tuple(history)


async def placements(db: AsyncSession, actor: UUID) -> list[RowMapping]:
    params = {"actor": actor, "bound": MAX_CHECKPOINT_OCCURRENCES + 1}
    rows = (await db.execute(_PLACEMENTS, params)).mappings().all()
    if len(rows) > MAX_CHECKPOINT_OCCURRENCES:
        raise IncompleteError("inventory_limit")
    return list(rows)


async def verify_expansion(
    db: AsyncSession,
    actor: UUID,
    zone: str,
    end: date,
    placed: set[UUID],
) -> None:
    """Prove coverage without checkpointing or extending the user's agenda.

    Re-evaluate the whole bounded prefix, including possible carry-in. A
    scheduled exception can originate outside even that prefix. An absent
    coordinate, unsupported family or truncated history is never free time.
    """
    sources = (
        await db.execute(_SOURCES, {"actor": actor, "bound": MAX_CHECKPOINT_OCCURRENCES + 1})
    ).all()
    if not sources:
        return
    if len(sources) > MAX_CHECKPOINT_OCCURRENCES:
        raise IncompleteError("inventory_limit")
    materialized: dict[UUID, set[OccurrenceCandidate]] = {}
    if placed:
        result = await db.execute(
            text("""
            SELECT o.* FROM unnest(CAST(:ids AS uuid[])) AS x(id)
            CROSS JOIN LATERAL dante.get_self_occurrence(:actor,x.id) o
        """),
            {"actor": actor, "ids": list(placed)},
        )
        seen = set()
        for row in result.mappings():
            item = _occurrence(row)
            seen.add(item.occurrence_ref)
            if item.skipped:
                raise IncompleteError("skipped_placement")
            if (
                item.governing_recurrence_state_ref
                and item.coordinate
                and item.origin_code == "recurrence_generated"
            ):
                materialized.setdefault(item.source_native_ref, set()).add(
                    OccurrenceCandidate(item.governing_recurrence_state_ref, item.coordinate)
                )
        if seen != placed:
            raise IncompleteError("occurrence_binding")
    missing: set[tuple[UUID, OccurrenceCandidate]] = set()
    budget = MAX_CHECKPOINT_OCCURRENCES
    async for source, history in _histories(
        db, actor, ((family, source) for family, source in sources)
    ):
        scheduled = materialized.get(source, set())
        starts = []
        for entry in history:
            spec = entry.recurrence
            if not isinstance(spec, CalendarRecurrence):
                raise IncompleteError("recurrence_family")
            starts.append(spec.effective_from)
        if not starts:
            raise IncompleteError("history")
        day = min(starts) - timedelta(days=2)
        while day < end:
            right = min(end, day + timedelta(days=MAX_CHECKPOINT_DAYS))
            budget -= 1
            if budget < 0:
                raise IncompleteError("expansion_limit")
            required = evaluate_recurrence_history(
                history, start_date=day, end_date_exclusive=right, effective_zone_id=zone
            )
            budget -= len(required)
            if budget < 0:
                raise IncompleteError("unproven_expansion")
            missing.update((source, item) for item in required if item not in scheduled)
            day = right
    if missing:
        await _verify_skips(db, actor, missing)


async def _verify_skips(
    db: AsyncSession, actor: UUID, missing: set[tuple[UUID, OccurrenceCandidate]]
) -> None:
    """Only explicit skips can close unplaced coordinates. Never subtract busy intervals."""
    days: list[date] = []
    sources: set[UUID] = set()
    for source, item in missing:
        if not isinstance(item.coordinate, CalendarCoordinate):
            raise IncompleteError("recurrence_family")
        days.append(item.coordinate.generated_date)
        sources.add(source)
    rows = (
        await db.execute(
            text("""
            SELECT * FROM dante.list_self_skipped_calendar_coordinates(
                :actor, CAST(:sources AS uuid[]), :first, :stop)
        """),
            {
                "actor": actor,
                "sources": list(sources),
                "first": min(days),
                "stop": max(days) + timedelta(days=1),
            },
        )
    ).all()
    if len(rows) > MAX_CHECKPOINT_OCCURRENCES:
        raise IncompleteError("inventory_limit")
    for row in rows:
        coordinate = CalendarCoordinate(
            "calendar_wall_clock",
            row.generated_date,
            row.generated_wall_time,
            row.clock_basis_code,
            row.zone_id,
            row.resolved_at,
        )
        missing.discard(
            (
                row.source_native_ref,
                OccurrenceCandidate(row.governing_recurrence_state_ref, coordinate),
            )
        )
    if missing:
        raise IncompleteError("unproven_expansion")
