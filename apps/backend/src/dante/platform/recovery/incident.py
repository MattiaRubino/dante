"""Offline measurements for one recovery target and capability. Never an opening grant."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from .restore_manifest import Assessment, Point


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("invalid_incident_time")
    return value.astimezone(UTC)


@dataclass(frozen=True, slots=True)
class Elapsed:
    minimum: timedelta
    maximum: timedelta


@dataclass(frozen=True, slots=True, repr=False)
class Timeline:
    """Owner-attested observations. Each milestone is independent of later ones."""

    target: Point
    capability: UUID
    earliest_impact: datetime
    latest_impact: datetime
    detected: datetime
    contained: datetime | None = None
    database_ready: datetime | None = None
    first_read: datetime | None = None
    first_write: datetime | None = None
    outputs_open: datetime | None = None
    reconciled: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.capability, UUID) or not isinstance(self.target, Point):
            raise ValueError("invalid_incident_scope")
        for name in (
            "earliest_impact",
            "latest_impact",
            "detected",
            "contained",
            "database_ready",
            "first_read",
            "first_write",
            "outputs_open",
            "reconciled",
        ):
            value = getattr(self, name)
            if value is not None or name in ("earliest_impact", "latest_impact", "detected"):
                object.__setattr__(self, name, _utc(value))
        if not self.earliest_impact <= self.latest_impact <= self.detected:
            raise ValueError("invalid_impact_interval")
        # A database can start in isolation before containment is confirmed.
        for at in (self.database_ready, self.contained):
            if at is not None and at < self.detected:
                raise ValueError("invalid_recovery_order")
        if self.first_read is not None and (
            self.contained is None
            or self.database_ready is None
            or self.first_read < max(self.contained, self.database_ready)
        ):
            raise ValueError("unverified_read")
        if self.first_write is not None and (
            self.first_read is None or self.first_write < self.first_read
        ):
            raise ValueError("unverified_write")
        # Reconciliation can precede opening outputs or continue afterwards.
        for at in (self.outputs_open, self.reconciled):
            if at is not None and (self.first_read is None or at < self.first_read):
                raise ValueError("unverified_recovery")

    def elapsed(
        self,
        milestone: Literal[
            "detected",
            "contained",
            "database_ready",
            "first_read",
            "first_write",
            "outputs_open",
            "reconciled",
        ],
    ) -> Elapsed | None:
        at: datetime | None = getattr(self, milestone)
        if at is None:
            return None
        return Elapsed(at - self.latest_impact, at - self.earliest_impact)


@dataclass(frozen=True, slots=True, repr=False)
class Report:
    timeline: Timeline
    worst_gap: timedelta | None
    missing_sources: frozenset[UUID]
    lost_count: int
    unresolved_count: int
    inventory_complete: bool


def measure(
    assessment: Assessment,
    timeline: Timeline,
    *,
    sources: frozenset[UUID],
    last_intact: Mapping[UUID, datetime],
    lost: frozenset[UUID],
    unresolved: frozenset[UUID],
    inventory_complete: bool,
) -> Report:
    """Measure verified cuts only. A partial inventory gives lower bounds on counts."""
    if assessment.target != timeline.target:
        raise ValueError("wrong_recovery_point")
    if timeline.database_ready is not None and not assessment.database_matched:
        raise ValueError("unverified_database")
    if not sources or not sources.issuperset(last_intact):
        raise ValueError("invalid_recovery_sources")
    if (
        type(inventory_complete) is not bool
        or not lost.isdisjoint(unresolved)
        or any(not isinstance(ref, UUID) for group in (sources, lost, unresolved) for ref in group)
    ):
        raise ValueError("invalid_operation_inventory")
    missing = sources.difference(last_intact)
    if timeline.reconciled is not None and (
        missing or not inventory_complete or unresolved or assessment.blocked
    ):
        raise ValueError("incomplete_reconciliation")
    # Use the earliest intact source and the latest possible impact. Never
    # infer operation counts from elapsed time or bytes of unverified WAL.
    oldest = min((_utc(at) for at in last_intact.values()), default=None)
    gap = None
    if not missing and oldest is not None and assessment.database_matched:
        gap = max(timedelta(), timeline.latest_impact - oldest)
    return Report(timeline, gap, missing, len(lost), len(unresolved), inventory_complete)
