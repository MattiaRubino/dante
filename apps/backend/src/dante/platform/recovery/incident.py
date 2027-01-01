"""Incident classification and offline recovery measurements. Never an opening grant."""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Literal
from uuid import UUID

from .reopening import Opening, Phase, Target
from .restore_manifest import Assessment, Point


def _utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("invalid_incident_time")
    return value.astimezone(UTC)


class FailureKind(StrEnum):
    PROCESS = "process"
    DEPENDENCY = "dependency"
    DIVERGENCE = "divergence"
    COMPROMISE = "compromise"


@dataclass(frozen=True, slots=True, repr=False)
class Failure:
    """One sourced observation. Apply concurrent reports cumulatively to the host inventory.

    Trust covers control identity, origins and keys. Continuity covers committed data,
    withdrawals and objects. A restored copy never counts as a process restart.
    None preserves an unknown fact, including an unbounded affected population.
    """

    signal: UUID
    source: UUID
    detected: datetime
    first_anomaly: datetime
    last_healthy: datetime | None
    onset_known: bool
    affected: frozenset[Target] | None
    trusted: bool | None
    exclusive: bool | None
    continuous: bool | None
    restored: bool | None
    dependency: bool | None
    possible_output: bool | None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.signal, UUID)
            or not isinstance(self.source, UUID)
            or type(self.onset_known) is not bool
            or any(
                v is not None and type(v) is not bool
                for v in (
                    self.trusted,
                    self.exclusive,
                    self.continuous,
                    self.restored,
                    self.dependency,
                    self.possible_output,
                )
            )
            or (
                self.affected is not None
                and (
                    not isinstance(self.affected, frozenset)
                    or not self.affected
                    or any(not isinstance(t, Target) for t in self.affected)
                )
            )
        ):
            raise ValueError("invalid_failure_evidence")
        object.__setattr__(self, "detected", _utc(self.detected))
        object.__setattr__(self, "first_anomaly", _utc(self.first_anomaly))
        if self.last_healthy is not None:
            object.__setattr__(self, "last_healthy", _utc(self.last_healthy))
        if self.first_anomaly > self.detected or (
            self.last_healthy is not None and self.last_healthy > self.first_anomaly
        ):
            raise ValueError("invalid_impact_interval")

    @property
    def earliest_impact(self) -> datetime | None:
        return self.first_anomaly if self.onset_known else self.last_healthy

    @property
    def kind(self) -> FailureKind:
        if self.trusted is not True:
            return FailureKind.COMPROMISE
        if self.exclusive is not True or self.continuous is not True or self.restored is not False:
            return FailureKind.DIVERGENCE
        if self.dependency is not False:
            return FailureKind.DEPENDENCY
        return FailureKind.PROCESS

    def contain(self, opening: Opening) -> Opening:
        """Only shorten existing grants. The host supplies the entire enclosing scope."""
        affected = self.affected
        if (
            not affected
            or not opening.separation_proven
            or not affected.issubset({release.target for release, _ in opening.lanes})
        ):
            # Missing or outdated membership must not isolate the wrong generation.
            affected = None
        kind = self.kind
        if affected is None or kind in (FailureKind.COMPROMISE, FailureKind.DIVERGENCE):
            ceiling = Phase.CLOSED
        elif kind is FailureKind.DEPENDENCY or self.possible_output is not False:
            ceiling = Phase.RECONCILING
        else:
            # Work leases and receipts remain mandatory even with intact history.
            return opening
        # Removing only one competing claim would make its peer appear
        # exclusive again without a new attestation from the host.
        closed = (
            {target.scope for target in affected} if affected and ceiling is Phase.CLOSED else set()
        )
        return Opening(
            tuple(
                (
                    replace(release, decisions=release.decisions[:ceiling])
                    if affected is None
                    or release.target in affected
                    or release.target.scope in closed
                    else release,
                    edges,
                )
                for release, edges in opening.lanes
            ),
            opening.separation_proven,
        )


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
    lost: frozenset[UUID]
    unresolved: frozenset[UUID]
    inventory_complete: bool
    source_cuts: frozenset[tuple[UUID, datetime]]
    assessment: Assessment

    @property
    def lost_count(self) -> int:
        return len(self.lost)

    @property
    def unresolved_count(self) -> int:
        return len(self.unresolved)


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
    cuts = {ref: _utc(value) for ref, value in last_intact.items()}
    if not isinstance(sources, frozenset) or not sources or not sources.issuperset(cuts):
        raise ValueError("invalid_recovery_sources")
    if (
        type(inventory_complete) is not bool
        or not isinstance(lost, frozenset)
        or not isinstance(unresolved, frozenset)
        or not lost.isdisjoint(unresolved)
        or any(not isinstance(ref, UUID) for group in (sources, lost, unresolved) for ref in group)
    ):
        raise ValueError("invalid_operation_inventory")
    missing = sources.difference(cuts)
    if timeline.reconciled is not None and (
        missing or not inventory_complete or unresolved or assessment.blocked
    ):
        raise ValueError("incomplete_reconciliation")
    # Use the earliest intact source and the latest possible impact. Never
    # infer operation counts from elapsed time or bytes of unverified WAL.
    oldest: datetime | None = None
    for cut in cuts.values():
        if timeline.reconciled is not None and cut > timeline.reconciled:
            raise ValueError("incomplete_reconciliation")
        if oldest is None or cut < oldest:
            oldest = cut
    gap = None
    if not missing and oldest is not None and assessment.database_matched:
        gap = max(timedelta(), timeline.latest_impact - oldest)
    return Report(
        timeline,
        gap,
        missing,
        lost,
        unresolved,
        inventory_complete,
        frozenset(cuts.items()),
        assessment,
    )
