"""One field per adoption. Time of knowledge never substitutes for effective time."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from dante.platform.time import local_day_utc_bounds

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
    local = now.astimezone(ZoneInfo(zone)).date()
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
    if any(t.utcoffset() is None for t in points):
        raise ValueError("unresolved_instant")
    left, right, lower, upper = (t.astimezone(UTC) for t in points)
    if left >= right or lower >= upper:
        raise ValueError("empty_interval")
    return Application(
        lower <= left < upper, left < upper and lower < right, lower <= left and right <= upper
    )


def upcoming(rows: Iterable[Rule], now: datetime) -> list[Rule]:
    """Expose just the latest confirmed version at each future boundary per field."""
    result: dict[tuple[datetime, str], Rule] = {}
    for row in rows:
        if row.weekly or row.disposition != "SET" or not row.confirmed_at <= now < row.since_at:
            continue
        key = (row.since_at, row.dimension)
        if key not in result or row.generation > result[key].generation:
            result[key] = row
    return [result[k] for k in sorted(result)]


def _precedence(row: Rule) -> tuple[datetime, int]:
    # An immediate edit today does not cancel a separately agreed future
    # change. Retrospective corrections retain their time of knowledge.
    return max(row.since_at, row.confirmed_at), row.generation


def layers(rows: Iterable[Rule], at: datetime, known: datetime) -> dict[Level, Rule]:
    """Only for a single authorized target. An expired replacement never restores an old exception."""
    current: dict[Level, Rule] = {}
    for r in rows:
        if r.disposition == "EXCLUDE":
            continue
        key = (r.weekly, r.dimension)
        if (
            r.confirmed_at <= known
            and r.since_at <= at
            and (key not in current or _precedence(r) > _precedence(current[key]))
        ):
            current[key] = r
    return {k: v for k, v in current.items() if v.ends_at is None or at < v.ends_at}


def exclusions(rows: Iterable[Rule], at: datetime, known: datetime) -> dict[Band, Rule]:
    active: dict[Band, Rule] = {}
    for row in rows:
        if row.disposition != "EXCLUDE" or row.confirmed_at > known or row.since_at > at:
            continue
        for band in BANDS:
            if row.period == band and row.dimension == "exclude_" + band:
                active[band] = row
                break
        else:
            raise ValueError("invalid_exclusion")
    return active


def resolve(rows: Iterable[Rule], at: datetime, known: datetime) -> Resolution:
    material = list(rows)
    available = layers(material, at, known)

    def pick(dimension: Dimension) -> Rule | None:
        # A mask is a decision, not a missing value.
        return available.get((True, dimension), available.get((False, dimension)))

    period = pick("period")
    if period and period.period in exclusions(material, at, known):
        period = None
    return Resolution(pick("minutes"), period)


def segments(
    rows: list[Rule], start: datetime, end: datetime, known: datetime
) -> list[tuple[datetime, datetime, Resolution]]:
    if end <= start:
        raise ValueError("empty_interval")
    edges = sorted(
        {start, end}
        | {
            x
            for r in rows
            if r.confirmed_at <= known
            for x in (r.since_at, r.ends_at)
            if x and start < x < end
        }
    )
    result: list[tuple[datetime, datetime, Resolution]] = []
    for left, right in pairwise(edges):
        current = resolve(rows, left, known)
        if result and result[-1][2] == current:
            result[-1] = (result[-1][0], right, current)
        else:
            result.append((left, right, current))
    return result
