"""One field per adoption. Time of knowledge never substitutes for effective time."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from itertools import pairwise
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from dante.platform.time import (
    AmbiguousLocalTimeError,
    NonexistentLocalTimeError,
    local_day_utc_bounds,
    resolve_local_time,
)

type SeriesKind = Literal["routine", "event"]
type Dimension = Literal["minutes", "period"]
type Band = Literal["morning", "afternoon", "evening", "night"]
BANDS: dict[Band, tuple[int, int]] = {
    "night": (0, 360),
    "morning": (360, 720),
    "afternoon": (720, 1080),
    "evening": (1080, 1440),
}
type Period = Literal["morning", "afternoon", "evening"]
type Change = Literal["SET", "MASK", "REMOVE_OVERRIDE", "RETIRE_BASE", "CANCEL_PENDING"]
type Level = tuple[bool, str]


def expiry(now: datetime, zone: str) -> datetime:
    local = _instant(now).astimezone(ZoneInfo(zone)).date()
    return local_day_utc_bounds(local + timedelta(days=7 - local.weekday()), zone)[0]


class FieldChange(BaseModel):
    """KEEP is absence in a patch. An explicit null never clears a value."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    dimension: Dimension
    weekly: bool = Field(strict=True)
    operation: Change
    minutes: int | None = Field(default=None, ge=1, le=1440, strict=True)
    period: Period | None = None

    @model_validator(mode="after")
    def validate_change(self) -> FieldChange:
        supplied = self.model_fields_set & {"minutes", "period"}
        if self.operation == "SET":
            if supplied != {self.dimension} or getattr(self, self.dimension) is None:
                raise ValueError("one_typed_value_required")
        elif supplied or self.weekly != (self.operation not in {"RETIRE_BASE", "CANCEL_PENDING"}):
            raise ValueError("invalid_field_operation")
        return self


type Habit = Literal["lunch", "rise", "wake", "breakfast", "dinner", "bedtime"]
type Weekday = Literal["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
type Situation = Literal["office", "home", Weekday, "usual"]


class DeclarationControl(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    operation: Literal[
        "CORRECT",
        "REMOVE",
        "REJECT",
        "ALLOW_INFERENCE",
        "BLOCK_HABITS",
        "UNBLOCK_HABITS",
        "BLOCK_PERIODS",
        "UNBLOCK_PERIODS",
        "REJECT_PERIODS",
        "ALLOW_PERIODS",
        "BLOCK_PURCHASE",
        "UNBLOCK_PURCHASE",
    ]
    situation: Situation | None = None
    habit: Habit | None = None
    minute: int | None = Field(default=None, ge=0, lt=1440, strict=True)

    @model_validator(mode="after")
    def validate_subject(self) -> DeclarationControl:
        if self.habit is not None and self.operation not in {
            "CORRECT",
            "REMOVE",
        }:
            raise ValueError("invalid_habit_scope")
        if (self.operation in {"CORRECT", "REMOVE"}) != (self.situation is not None) or (
            self.operation == "CORRECT"
        ) != (self.minute is not None):
            raise ValueError("invalid_declaration_control")
        return self


class MemoryChange(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    request: UUID
    expected: UUID | None
    action: Literal[
        "EDIT",
        "PAUSE",
        "RESUME",
        "FORGET",
        "FORGET_ALL",
        "SUMMARIES_ON",
        "SUMMARIES_OFF",
        "DECLARATION",
    ]
    control: DeclarationControl | None = None
    release: Band | None = None
    inference: UUID | None = None
    confirm_erasure: bool = Field(default=False, strict=True)
    target: UUID | None = None
    series: SeriesKind | None = Field(default=None, exclude_if=lambda value: value is None)
    changes: tuple[FieldChange, ...] = Field(default=(), max_length=4)
    zone: str = Field(min_length=1, max_length=255)
    # The origin week shown to the user. Revalidate it at adoption.
    week_end: datetime | None = None
    effective_from: datetime | None = None
    # Distinct from a retrospective correction. A delayed request must not
    # turn into an immediate edit or a retrospective erasure at the boundary.
    scheduled_for: datetime | None = None
    current_since: datetime | None = None

    @model_validator(mode="after")
    def validate_scope(self) -> MemoryChange:
        if (self.action == "DECLARATION") != (self.control is not None):
            raise ValueError("invalid_control")
        if self.inference is not None and (
            self.action != "EDIT"
            or len(self.changes) != 1
            or self.changes[0].weekly
            or self.changes[0].period is None
            or self.effective_from is not None
        ):
            raise ValueError("invalid_inference")
        erases = (
            (
                self.control is not None
                and self.control.operation
                in {
                    "REMOVE",
                    "BLOCK_HABITS",
                    "UNBLOCK_HABITS",
                    "BLOCK_PERIODS",
                    "UNBLOCK_PERIODS",
                    "ALLOW_PERIODS",
                    "ALLOW_INFERENCE",
                    "UNBLOCK_PURCHASE",
                }
            )
            or self.release is not None
            or self.action in {"FORGET", "FORGET_ALL"}
            or any(
                c.operation in {"REMOVE_OVERRIDE", "RETIRE_BASE", "CANCEL_PENDING"}
                for c in self.changes
            )
        )
        if erases != self.confirm_erasure:
            raise ValueError("confirm_exact_erasure")
        if (self.action in ("EDIT", "FORGET")) != (self.target is not None):
            raise ValueError("invalid_target")
        if self.series and (not self.target or self.release or self.inference):
            raise ValueError("invalid_series_scope")
        if self.release and (
            self.action != "EDIT" or self.changes or self.effective_from is not None
        ):
            raise ValueError("isolated_release_only")
        if (self.action == "EDIT") != bool(self.changes or self.release):
            raise ValueError("invalid_scope")
        if len({(c.weekly, c.dimension) for c in self.changes}) != len(self.changes):
            raise ValueError("duplicate_field")
        if any(c.weekly for c in self.changes) != (self.week_end is not None):
            raise ValueError("week_required")
        if any(
            t is not None and t.utcoffset() is None for t in (self.week_end, self.effective_from)
        ):
            raise ValueError("naive_time")
        if self.current_since is not None and (
            self.current_since.utcoffset() is None
            or self.scheduled_for is not None
            or self.effective_from is not None
            or len(self.changes) != 1
            or self.inference is not None
        ):
            raise ValueError("invalid_field_basis")
        if self.scheduled_for is not None:
            if (
                self.scheduled_for.utcoffset() is None
                or not self.changes
                or self.effective_from is not None
                or self.inference is not None
                or any(
                    c.weekly or c.operation not in {"SET", "CANCEL_PENDING"} for c in self.changes
                )
                or len({c.operation for c in self.changes}) != 1
            ):
                raise ValueError("invalid_scheduled_change")
        elif any(c.operation == "CANCEL_PENDING" for c in self.changes):
            raise ValueError("missing_scheduled_date")
        if self.effective_from is not None and (
            not self.changes or any(c.weekly or c.operation != "SET" for c in self.changes)
        ):
            raise ValueError("base_correction_only")
        return self


@dataclass(frozen=True)
class Resolution:
    minutes: Rule | None
    period: Rule | None

    @property
    def values(self) -> tuple[int | None, str | None]:
        return (
            self.minutes.minutes if self.minutes else None,
            self.period.period if self.period else None,
        )


@dataclass(frozen=True, slots=True)
class Application:
    starts_inside: bool
    overlaps: bool
    fully_covered: bool


def application(
    start: datetime, end: datetime, valid_from: datetime, valid_until: datetime
) -> Application:
    """Compare half-open instants, including both folds of a repeated civil hour."""
    points = (start, end, valid_from, valid_until)
    left, right, lower, upper = map(_instant, points)
    if left >= right or lower >= upper:
        raise ValueError("empty_interval")
    return Application(
        lower <= left < upper, left < upper and lower < right, lower <= left and right <= upper
    )


def _instant(value: datetime) -> datetime:
    if value.tzinfo is UTC:
        return value
    if value.utcoffset() is None:
        raise ValueError("unresolved_instant")
    return value.astimezone(UTC)


def upcoming(rows: Iterable[Rule], now: datetime) -> list[Rule]:
    """Expose just the latest confirmed version at each future boundary per field."""
    now = _instant(now)
    result: dict[tuple[datetime, str], Rule] = {}
    for row in rows:
        if row.weekly or row.disposition != "SET":
            continue
        since = _instant(row.since_at)
        if not _instant(row.confirmed_at) <= now < since:
            continue
        key = (since, row.dimension)
        if key not in result or row.generation > result[key].generation:
            result[key] = row
    return [result[k] for k in sorted(result)]


def _precedence(row: Rule) -> tuple[datetime, int]:
    # An immediate edit today does not cancel a separately agreed future
    # change. Retrospective corrections retain their time of knowledge.
    return max(_instant(row.since_at), _instant(row.confirmed_at)), row.generation


def _apply(row: Rule, current: dict[Level, Rule], bans: dict[Band, Rule]) -> None:
    if row.disposition == "EXCLUDE":
        for band in BANDS:
            if row.period == band and row.dimension == "exclude_" + band:
                if band not in bans or _precedence(row) > _precedence(bans[band]):
                    bans[band] = row
                return
        raise ValueError("invalid_exclusion")
    key = (row.weekly, row.dimension)
    if key not in current or _precedence(row) > _precedence(current[key]):
        current[key] = row


def _state(
    rows: Iterable[Rule], at: datetime, known: datetime
) -> tuple[dict[Level, Rule], dict[Band, Rule]]:
    at, known = _instant(at), _instant(known)
    current: dict[Level, Rule] = {}
    bans: dict[Band, Rule] = {}
    for r in rows:
        if _instant(r.confirmed_at) <= known and _instant(r.since_at) <= at:
            _apply(r, current, bans)
    return current, bans


def _active(row: Rule | None, at: datetime) -> bool:
    return row is not None and (row.ends_at is None or at < _instant(row.ends_at))


def layers(rows: Iterable[Rule], at: datetime, known: datetime) -> dict[Level, Rule]:
    """Only for a single authorized target. An expired replacement never restores an old exception."""
    at = _instant(at)
    current, _ = _state(rows, at, known)
    return {k: v for k, v in current.items() if _active(v, at)}


def overlaps_exclusion(
    start: datetime, stop: datetime, forbidden: frozenset[Band], zone: str
) -> bool:
    """Check civil half-open bands, including the portion after midnight."""
    start, stop = _instant(start), _instant(stop)
    if start >= stop:
        raise ValueError("empty_interval")
    if not forbidden:
        return False
    tz = ZoneInfo(zone)
    first = start.astimezone(tz).date()
    last = (stop - timedelta(microseconds=1)).astimezone(tz).date()
    if (last - first).days not in (0, 1):
        # A complete intervening day contains every band. A reversed
        # calendar or an unresolved boundary cannot qualify a tie-break.
        return True
    for day in {first, last}:
        midnight = datetime.combine(day, time.min)
        for key in forbidden:
            try:
                begin, end = (
                    resolve_local_time(midnight + timedelta(minutes=m), zone) for m in BANDS[key]
                )
            except AmbiguousLocalTimeError, NonexistentLocalTimeError, OverflowError:
                return True
            if start < end and begin < stop:
                return True
    return False


def period_decided(rows: Iterable[Rule], starts: Iterable[datetime], known: datetime) -> bool:
    """One sweep of all proposed starts. A mask precludes an inferred tie-break."""
    points = sorted({_instant(at) for at in starts})
    if not points:
        return False
    if len(points) == 1:
        return any(field == "period" for _, field in layers(rows, points[0], known))
    cutoff = _instant(known)
    pending = sorted(
        (
            r
            for r in rows
            if r.dimension == "period"
            and _instant(r.confirmed_at) <= cutoff
            and _instant(r.since_at) <= points[-1]
        ),
        key=lambda r: _instant(r.since_at),
        reverse=True,
    )
    current: dict[Level, Rule] = {}
    for at in points:
        while pending and _instant(pending[-1].since_at) <= at:
            _apply(pending.pop(), current, {})
        if any(_active(row, at) for row in current.values()):
            return True
    return False


def exclusions(rows: Iterable[Rule], at: datetime, known: datetime) -> dict[Band, Rule]:
    at = _instant(at)
    _, bans = _state(rows, at, known)
    return {k: v for k, v in bans.items() if _active(v, at)}


def _resolution(at: datetime, current: dict[Level, Rule], bans: dict[Band, Rule]) -> Resolution:
    def pick(dimension: Dimension) -> Rule | None:
        # A mask is a decision, not a missing value.
        for weekly in (True, False):
            row = current.get((weekly, dimension))
            if _active(row, at):
                return row
        return None

    period = pick("period")
    if period and any(period.period == band and _active(row, at) for band, row in bans.items()):
        period = None
    return Resolution(pick("minutes"), period)


def resolve(rows: Iterable[Rule], at: datetime, known: datetime) -> Resolution:
    at = _instant(at)
    return _resolution(at, *_state(rows, at, known))


@dataclass(frozen=True, slots=True)
class Snapshot:
    fields: tuple[Rule, ...]
    effective: Resolution
    excluded: dict[Band, Rule]


def snapshot(rows: list[Rule], now: datetime) -> Snapshot:
    """One authorized subject. Reuse the same winners for display, decisions and limits."""
    at = _instant(now)
    current, bans = _state(rows, at, at)
    effective = _resolution(at, current, bans)
    excluded = {k: v for k, v in bans.items() if _active(v, at)}
    # Stable within each dimension. Future changes retain civil boundary order.
    visible = [row for row in current.values() if _active(row, at)]
    visible.extend(upcoming(rows, at))
    visible.sort(
        key=lambda r: (
            r.dimension,
            _instant(r.since_at) > at,
            r is not effective.minutes and r is not effective.period,
            r.weekly,
        )
    )
    return Snapshot(tuple(visible), effective, excluded)


def segments(
    rows: list[Rule], start: datetime, end: datetime, known: datetime
) -> list[tuple[datetime, datetime, Resolution]]:
    """One sweep of the effective-time boundaries at a fixed knowledge cut."""
    start, end, known = _instant(start), _instant(end), _instant(known)
    if end <= start:
        raise ValueError("empty_interval")
    changes: dict[datetime, list[Rule]] = {start: [], end: []}
    for row in rows:
        if _instant(row.confirmed_at) > known:
            continue
        since = _instant(row.since_at)
        if since >= end:
            continue
        changes.setdefault(max(since, start), []).append(row)
        if row.ends_at is not None:
            until = _instant(row.ends_at)
            if start < until < end:
                changes.setdefault(until, [])
    current: dict[Level, Rule] = {}
    bans: dict[Band, Rule] = {}
    result: list[tuple[datetime, datetime, Resolution]] = []
    for left, right in pairwise(sorted(changes)):
        for row in changes[left]:
            _apply(row, current, bans)
        value = _resolution(left, current, bans)
        if result and result[-1][2] == value:
            result[-1] = (result[-1][0], right, value)
        else:
            result.append((left, right, value))
    return result
