"""Recovery review for a single capability. No authorization or dispatch.

Use only independently authenticated, current evidence from the incident
owner. A follow-up assignment is a responsibility, never a new mandate.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from .incident import Report, _utc, measure
from .reopening import Target
from .restore_manifest import Manifest


class Duty(StrEnum):
    OPERATIONS = "operations"
    INTEGRITY = "integrity"
    ACCESS = "access"


class Status(StrEnum):
    BLOCKED = "blocked"
    SUPERVISED = "supervised"
    RECONCILED = "reconciled"


@dataclass(frozen=True, slots=True, repr=False)
class Reviewer:
    duty: Duty
    authority: UUID

    def __post_init__(self) -> None:
        if (
            not isinstance(self.duty, Duty)
            or not isinstance(self.authority, UUID)
            or not self.authority.int
        ):
            raise ValueError("invalid_reviewer")


@dataclass(frozen=True, slots=True, repr=False)
class FollowUp:
    operation: UUID
    isolation: UUID
    responsible: UUID
    review_at: datetime

    def __post_init__(self) -> None:
        if not all(
            isinstance(v, UUID) and v.int
            for v in (self.operation, self.isolation, self.responsible)
        ):
            raise ValueError("invalid_follow_up")
        object.__setattr__(self, "review_at", _utc(self.review_at))


@dataclass(frozen=True, slots=True, repr=False)
class Dossier:
    incident: UUID
    target: Target
    report: Report
    pending: frozenset[FollowUp]


@dataclass(frozen=True, slots=True, repr=False)
class Endorsement:
    """A positive attestation covering this exact dossier for one duty."""

    reviewer: Reviewer
    dossier: Dossier
    observed: datetime
    until: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.reviewer, Reviewer) or not isinstance(self.dossier, Dossier):
            raise ValueError("invalid_endorsement")
        object.__setattr__(self, "observed", _utc(self.observed))
        object.__setattr__(self, "until", _utc(self.until))
        if self.observed >= self.until:
            raise ValueError("invalid_endorsement")


@dataclass(frozen=True, slots=True, repr=False)
class Review:
    """Scope fixed independently of the submitted report and its signatories."""

    incident: UUID
    target: Target
    manifest: Manifest
    sources: frozenset[UUID]
    required: frozenset[Reviewer]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.incident, UUID)
            or not self.incident.int
            or not isinstance(self.target, Target)
            or not isinstance(self.manifest, Manifest)
            or not isinstance(self.sources, frozenset)
            or not self.sources
            or not all(isinstance(s, UUID) and s.int for s in self.sources)
            or not isinstance(self.required, frozenset)
            or not all(isinstance(r, Reviewer) for r in self.required)
            or {r.duty for r in self.required} != set(Duty)
        ):
            raise ValueError("invalid_recovery_review")

    def status(
        self, dossier: Dossier, current: tuple[Endorsement, ...] | None, at: datetime
    ) -> Status:
        """A missing, stale or contradictory record never ends the emergency."""
        now = _utc(at)
        if (
            not isinstance(dossier, Dossier)
            or dossier.incident != self.incident
            or dossier.target != self.target
            or not isinstance(dossier.report, Report)
            or not isinstance(dossier.pending, frozenset)
            or not isinstance(current, tuple)
            or len(current) != len(self.required)
        ):
            return Status.BLOCKED
        report = dossier.report
        timeline = report.timeline
        if (
            timeline.capability != self.target.capability
            or timeline.target != self.manifest.target
            or report.assessment.manifest != self.manifest
            or report.assessment.first_missing is not None
            or report.assessment.uncovered_bytes != 0
            or len(report.assessment.usable) != len(self.manifest.requirements)
            or any(req.item not in report.assessment.usable for req in self.manifest.requirements)
            or report.assessment.database_matched is not True
            or report.assessment.blocked
            or timeline.first_read is None
            or report.inventory_complete is not True
            or report.missing_sources
            or report.worst_gap is None
            or len(report.source_cuts) != len(self.sources)
            or {ref for ref, _ in report.source_cuts} != self.sources
            or report.lost & report.unresolved
            or len(dossier.pending) != len(report.unresolved)
        ):
            return Status.BLOCKED
        # Re-evaluate the exact verified inputs. Equal totals are insufficient,
        # and a previously issued diagnosis cannot certify a later source cut.
        try:
            checked = measure(
                report.assessment,
                timeline,
                sources=self.sources,
                last_intact=dict(report.source_cuts),
                lost=report.lost,
                unresolved=report.unresolved,
                inventory_complete=report.inventory_complete,
            )
        except ValueError:
            return Status.BLOCKED
        if report != checked:
            return Status.BLOCKED
        assigned: set[UUID] = set()
        for item in dossier.pending:
            if (
                not isinstance(item, FollowUp)
                or item.operation not in report.unresolved
                or item.operation in assigned
                or item.review_at <= now
            ):
                return Status.BLOCKED
            assigned.add(item.operation)
        latest = max(
            timeline.first_read,
            timeline.first_write or timeline.first_read,
            timeline.outputs_open or timeline.first_read,
            timeline.reconciled or timeline.first_read,
            max(cut for _, cut in report.source_cuts),
        )
        seen: set[Reviewer] = set()
        for approval in current:
            if (
                not isinstance(approval, Endorsement)
                or approval.reviewer not in self.required
                or approval.reviewer in seen
                or approval.dossier != dossier
                or not latest <= approval.observed <= now < approval.until
            ):
                return Status.BLOCKED
            seen.add(approval.reviewer)
        if report.unresolved and timeline.reconciled is None:
            return Status.SUPERVISED
        if not report.unresolved and timeline.reconciled is not None:
            return Status.RECONCILED
        return Status.BLOCKED
