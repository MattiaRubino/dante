"""Private service judgements. No default SLO, outbound sender or product authority."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from fractions import Fraction
from uuid import UUID

from .attention import absolute_time
from .service_report import Cohorts, Finding, Obligation, Qualification, Report, Stage, cohorts


class Condition(StrEnum):
    BREACH = "breach"
    CLEAR = "clear"
    UNCERTAIN = "uncertain"


class Fault(StrEnum):
    SERVICE = "service"
    SOURCE = "source"
    NOTIFICATION = "notification"
    ACCESS = "access"
    DUPLICATE = "duplicate"
    STALE_WORKER = "stale_worker"


@dataclass(frozen=True, slots=True)
class Objective:
    stage: Stage
    target: Fraction
    burn_limit: Fraction
    long: timedelta
    short: timedelta
    sparse_below: int
    failure_limit: int
    age_limit: timedelta

    def __post_init__(self) -> None:
        if not (
            isinstance(self.stage, Stage)
            and isinstance(self.target, Fraction)
            and 0 < self.target < 1
            and isinstance(self.burn_limit, Fraction)
            and self.burn_limit > 0
            and timedelta() < self.short < self.long
            and type(self.sparse_below) is int
            and self.sparse_below > 0
            and type(self.failure_limit) is int
            and self.failure_limit > 0
            and self.age_limit > timedelta()
        ):
            raise ValueError("invalid_objective")


type Burn = tuple[Fraction, Fraction]


@dataclass(frozen=True, slots=True)
class Health:
    windows: Cohorts
    long_burn: Burn | None
    short_burn: Burn | None
    service: Condition
    source: Condition
    notification: Condition


def _burn(window: Report, policy: Objective) -> Burn | None:
    if window.bounds is None:
        return None
    low, high = window.bounds
    return (1 - high) / (1 - policy.target), (1 - low) / (1 - policy.target)


def _condition(
    policy: Objective, windows: Cohorts, long: Burn | None, short: Burn | None
) -> Condition:
    total = windows.revised
    if total.status is Qualification.INCOMPLETE or total.check_telemetry:
        return Condition.UNCERTAIN
    if total.due < policy.sparse_below:
        oldest = windows.oldest_unresolved
        if total.missed + total.late >= policy.failure_limit or (
            oldest is not None and total.as_of - oldest >= policy.age_limit
        ):
            return Condition.BREACH
    if long is not None and short is not None:
        if min(long[0], short[0]) >= policy.burn_limit:
            return Condition.BREACH
        if min(long[1], short[1]) >= policy.burn_limit:
            return Condition.UNCERTAIN
    if total.unknown:
        return Condition.UNCERTAIN
    return Condition.CLEAR


def assess(
    obligations: Iterable[Obligation],
    facts: Iterable[Finding],
    *,
    policy: Objective,
    end: datetime,
    as_of: datetime,
    complete: bool,
    heartbeat: bool,
    notification_probe: bool,
) -> Health:
    """Compare two numeric rates only after qualifying their common population."""
    end = absolute_time(end)
    windows = cohorts(
        obligations,
        facts,
        stage=policy.stage,
        start=end - policy.long,
        recent=end - policy.short,
        end=end,
        as_of=as_of,
        complete=complete,
        heartbeat=heartbeat,
    )
    return assess_cohorts(windows, policy=policy, notification_probe=notification_probe)


def assess_cohorts(windows: Cohorts, *, policy: Objective, notification_probe: bool) -> Health:
    """Accept an owner aggregation only at the same cut, stage and resolution."""
    total, recent = windows.revised, windows.recent
    if (
        total.stage is not policy.stage
        or recent.stage is not policy.stage
        or total.end != recent.end
        or total.as_of != recent.as_of
        or total.end - total.start != policy.long
        or recent.end - recent.start != policy.short
        or total.check_telemetry != recent.check_telemetry
        or (total.status is Qualification.INCOMPLETE) != (recent.status is Qualification.INCOMPLETE)
        or recent.timely > total.timely
        or recent.late > total.late
        or recent.missed > total.missed
        or recent.unknown > total.unknown
        or (windows.oldest_unresolved is None) != (total.missed + total.unknown == 0)
        or (
            windows.oldest_unresolved is not None
            and not total.start <= windows.oldest_unresolved < total.end
        )
    ):
        raise ValueError("inconsistent_cohorts")
    long = _burn(windows.revised, policy)
    short = _burn(windows.recent, policy)
    return Health(
        windows,
        long,
        short,
        _condition(policy, windows, long, short),
        Condition.BREACH if total.check_telemetry else Condition.CLEAR,
        Condition.CLEAR if notification_probe is True else Condition.BREACH,
    )


class Environment(StrEnum):
    LOCAL = "local"
    DEV = "dev"
    UAT = "uat"
    PROD = "prod"


@dataclass(frozen=True, slots=True, repr=False)
class Group:
    environment: Environment
    service: UUID
    owner: UUID
    fault: Fault
    synthetic: bool

    def __post_init__(self) -> None:
        if not (
            isinstance(self.environment, Environment)
            and isinstance(self.fault, Fault)
            and isinstance(self.owner, UUID)
            and isinstance(self.service, UUID)
            and type(self.synthetic) is bool
        ):
            raise ValueError("invalid_incident_group")


@dataclass(frozen=True, slots=True)
class Timing:
    escalation: timedelta
    stable: timedelta
    freshness: timedelta

    def __post_init__(self) -> None:
        if min(self.escalation, self.stable, self.freshness) <= timedelta():
            raise ValueError("invalid_timing")


@dataclass(frozen=True, slots=True, repr=False)
class Reading:
    group: Group
    at: datetime
    condition: Condition
    severity: int
    impact: frozenset[UUID]
    reconciled: bool
    inhibited: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "at", absolute_time(self.at))
        if not (
            isinstance(self.group, Group)
            and isinstance(self.condition, Condition)
            and type(self.severity) is int
            and self.severity >= 0
            and isinstance(self.impact, frozenset)
            and all(isinstance(item, UUID) for item in self.impact)
            and type(self.reconciled) is bool
            and type(self.inhibited) is bool
        ):
            raise ValueError("invalid_incident_reading")

    @classmethod
    def from_health(
        cls,
        group: Group,
        health: Health,
        *,
        severity: int,
        impact: frozenset[UUID],
        reconciled: bool,
        inhibited: bool = False,
    ) -> Reading:
        """A retrospective correction is not a fresh observation for incident recovery."""
        report = health.windows.revised
        if group.fault is Fault.SERVICE:
            condition = health.service
            at = report.end
        elif group.fault is Fault.SOURCE:
            condition = health.source
            at = report.as_of
        elif group.fault is Fault.NOTIFICATION:
            condition = health.notification
            at = report.as_of
        else:
            raise ValueError("independent_evidence_required")
        return cls(group, at, condition, severity, impact, reconciled, inhibited)


class Route(StrEnum):
    QUIET = "quiet"
    OPEN = "open"
    UPDATE = "update"
    RESOLVED = "resolved"


@dataclass(frozen=True, slots=True, repr=False)
class Incident:
    latest: Reading
    announced: Reading | None
    stable_since: datetime | None


def route(
    previous: Incident | None,
    reading: Reading,
    *,
    now: datetime,
    timing: Timing,
) -> tuple[Incident | None, Route]:
    """Reduce one group. Persist the returned state before handling the decision."""
    group = reading.group
    now = absolute_time(now)
    if previous is not None:
        last = previous.latest
        if last.group != group:
            raise ValueError("different_incident_group")
        if last.at == reading.at and last != reading:
            raise ValueError("conflicting_reading")
        if reading.at <= last.at:
            return previous, Route.QUIET
    if not timedelta() <= now - reading.at <= timing.freshness:
        return previous, Route.QUIET
    quiet = Incident(reading, None, None)
    if group.environment is not Environment.PROD or group.synthetic:
        return quiet, Route.QUIET
    sent = previous.announced if previous else None
    active = Incident(reading, sent, None)
    if reading.condition is Condition.UNCERTAIN:
        return active, Route.QUIET
    if reading.condition is Condition.CLEAR:
        if sent is None or not reading.reconciled:
            return active, Route.QUIET
        since = reading.at
        if (
            previous
            and previous.stable_since
            and reading.at - previous.latest.at <= timing.freshness
        ):
            since = previous.stable_since
        if reading.at - since >= timing.stable:
            return quiet, Route.RESOLVED
        return Incident(reading, sent, since), Route.QUIET
    if reading.inhibited and group.fault is Fault.SERVICE:
        return active, Route.QUIET
    if sent and (
        reading.severity <= sent.severity
        and reading.impact <= sent.impact
        and reading.at - sent.at < timing.escalation
    ):
        return active, Route.QUIET
    return Incident(reading, reading, None), Route.UPDATE if sent else Route.OPEN
