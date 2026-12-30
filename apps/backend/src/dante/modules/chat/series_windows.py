"""Bounded Home previews and native receipts for a single finite calendar series."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from itertools import groupby
from uuid import UUID
from zoneinfo import ZoneInfo

from dante.modules.intelligence.application.change_intent import Change
from dante.modules.temporal.occurrence import (
    MAX_CHECKPOINT_DAYS,
    CalendarCoordinate,
    OccurrenceApplication,
    RecurrenceHistoryEntry,
    counted_calendar_preview,
    evaluate_recurrence_history,
)
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.modules.temporal.recurrence import CalendarRecurrence
from dante.modules.temporal.recurrence import _validate as validate_recurrence
from dante.modules.temporal.recurring_authoring import RecurringAuthoringResult
from dante.modules.temporal.recurring_series_reconciliation import (
    MAX_SERIES_INVENTORY,
    MAX_SERIES_SCAN_DAYS,
)

from .change_basis import Run, Step, basis_stamp, require
from .timeline_checks import RefusalError


@dataclass(frozen=True)
class Window:
    start: date
    end: date
    coordinates: tuple[CalendarCoordinate, ...]


def rule(c: Change, zone: str) -> CalendarRecurrence:
    """Convert the explicit count, anniversary or civil stop without a booked duration."""
    require(c.kind == "routine")
    if not c.day or c.minute is None or c.minutes is not None:
        raise ProtectedPlanError
    require(
        sum(
            value is not None for value in (c.occurrence_count, c.until_exclusive, c.calendar_years)
        )
        == 1
    )
    until = c.until_exclusive
    if c.calendar_years:
        try:
            until = c.day.replace(year=c.day.year + c.calendar_years)
        except ValueError as exc:
            raise RefusalError(
                "La data di anniversario non esiste. Quale data finale devo escludere?",
                "That anniversary does not exist. What end date should I exclude?",
            ) from exc
    start = datetime.combine(c.day, time.min) + timedelta(minutes=c.minute)
    daily = c.value.lower() in ("ogni giorno", "daily")
    return CalendarRecurrence(
        family_code="calendar_wall_clock",
        range_kind="until_boundary" if until else "expected_count",
        expected_occurrence_count=c.occurrence_count,
        effective_from=c.day,
        effective_until=until,
        pattern_code="daily" if daily else "weekly_weekdays",
        interval_count=1,
        clock_basis_code="named_zone",
        zone_id=zone,
        pattern_anchor_date=None,
        wall_times=(start.time(),),
        weekdays=() if daily else (c.day.isoweekday(),),
        month_days=(),
        ordinal_weekdays=(),
        year_month_days=(),
        nonexistent_local_time_policy="skip_civil_candidate",
        ambiguous_local_time_policy="earlier",
    )


def preview(spec: CalendarRecurrence, now: datetime, zone: str) -> tuple[Window, ...]:
    """Evaluate the same policy the producer will use. No speculative writes."""
    validate_recurrence(spec)
    history = (RecurrenceHistoryEntry(UUID(int=0), now, None, spec),)
    stop = spec.effective_until
    count = spec.expected_occurrence_count
    require((stop is None) != (count is None))
    start = spec.effective_from
    windows: list[Window] = []
    total = 0
    # Each committed checkpoint still revalidates the full prefix. Retain
    # its cumulative work limit, but avoid recomputing rank during preview.
    projected = (
        counted_calendar_preview(spec)
        if count and spec.clock_basis_code == "named_zone" and spec.zone_id == zone
        else ()
    )
    scanned = 0
    while scanned < MAX_SERIES_SCAN_DAYS:
        if start.year >= 9999:
            break
        end = start + timedelta(days=MAX_CHECKPOINT_DAYS)
        if stop:
            end = min(end, stop)
        if end <= start or end.year >= 9999:
            break
        scanned += (end - (spec.effective_from if count else start)).days + 4
        if scanned > MAX_SERIES_SCAN_DAYS:
            break
        if projected:
            last = total
            while last < len(projected) and projected[last].generated_date < end:
                last += 1
            coords = projected[total:last]
        else:
            candidates = evaluate_recurrence_history(
                history, start_date=start, end_date_exclusive=end, effective_zone_id=zone
            )
            coords = tuple(
                item.coordinate
                for item in candidates
                if isinstance(item.coordinate, CalendarCoordinate)
            )
            require(len(coords) == len(candidates))
        require(len(set(coords)) == len(coords))
        if any(c.resolved_at is None or c.resolved_at <= now for c in coords):
            raise RefusalError(
                "Posso intervenire solo su impegni futuri.", "Only future entries are supported."
            )
        total += len(coords)
        if total > MAX_SERIES_INVENTORY:
            break
        if count and total == count:
            end = coords[-1].generated_date + timedelta(days=1)
        windows.append(Window(start, end, coords))
        if (count and total == count) or (stop and end == stop):
            require(total > 0)
            return tuple(windows)
        start = end
    raise RefusalError(
        "La serie supera il limite verificabile in chat.",
        "The series exceeds the range I can verify in chat.",
    )


def zone_comparison(step: Step, created: datetime, source: str, target: ZoneInfo) -> list[str]:
    """Recover the offered coordinates, including the owner's DST policy."""
    spec = rule(step.change, source)
    windows = preview(spec, created, source)
    require(basis_stamp((spec, windows)) == step.stamp)
    origin = ZoneInfo(source)
    pairs = []
    for window in windows:
        for coordinate in window.coordinates:
            instant = coordinate.resolved_at
            if instant is None:
                raise ProtectedPlanError
            pairs.append((instant.astimezone(origin), instant.astimezone(target)))

    # Equal start and end offsets do not imply a constant offset between
    # them. Keep adjacent runs only, including the two dates of each run.
    lines = []
    for _, run in groupby(pairs, key=lambda pair: (pair[0].utcoffset(), pair[1].utcoffset())):
        block = list(run)
        left, right = block[0]
        if len(block) == 1:
            lines.append(
                f"{left:%Y-%m-%d %H:%M %z} ({source}) → {right:%Y-%m-%d %H:%M %z} ({target})"
            )
        else:
            last_left, last_right = block[-1]
            lines.append(
                f"{left:%Y-%m-%d %H:%M} … {last_left:%Y-%m-%d %H:%M %z} ({source}) → "
                f"{right:%Y-%m-%d %H:%M} … {last_right:%Y-%m-%d %H:%M %z} ({target}) \u00d7 {len(block)}"
            )
    return lines


async def materialize(
    run: Run, operation: str, receipt: RecurringAuthoringResult, windows: tuple[Window, ...]
) -> None:
    service = OccurrenceApplication(run.factory)
    seen: set[UUID] = set()
    for window in windows:
        key = f"{operation}:occ:{receipt.recurrence_material_state_ref}:{window.start}:{window.end}"
        result = await service.checkpoint(
            owner=receipt.owner_kind,
            self_person_ref=run.actor,
            source_ref=receipt.source_ref,
            operation_id=key,
            start_date=window.start,
            end_date_exclusive=window.end,
            effective_zone_id=run.zone,
        )
        require(
            (
                result.source_native_ref,
                result.start_date,
                result.end_date_exclusive,
                result.effective_zone_id,
            )
            == (receipt.source_ref, window.start, window.end, run.zone)
        )
        require(len(result.occurrences) == len(window.coordinates))
        require({item.coordinate for item in result.occurrences} == set(window.coordinates))
        for item in result.occurrences:
            require(
                item.occurrence_ref not in seen
                and item.origin_code == "recurrence_generated"
                and not item.skipped
                and item.source_native_ref == receipt.source_ref
                and item.governing_recurrence_state_ref == receipt.recurrence_material_state_ref
            )
            seen.add(item.occurrence_ref)
