"""Private, read-only cross-owner projection for a verified current question.

The caller supplies server authority, never a model-selected reference. Consume
under the same transaction. A different purpose or a later use needs a fresh read.
"""

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from fractions import Fraction
from types import MappingProxyType
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.temporal import series_progress
from dante.modules.temporal.availability_guard import Root, lock_roots, read_root
from dante.modules.temporal.recording_evidence import recorded_window, recordings
from dante.modules.temporal.recurring_series_reconciliation import MAX_SERIES_INVENTORY
from dante.platform.time import covered_duration, local_day_utc_bounds

from . import measurements as m
from .contributions import Purpose as FieldPurpose
from .contributions import Scope, ToolGrant, authorized_scope


class Purpose(Enum):
    SUMMARY = "summary"
    EXPLAIN = "explain"
    PLAN = "plan"


class Kind(Enum):
    ACTIVITY = "activity"
    ROUTINE = "routine"


class Metric(Enum):
    ACTIVE = "execution.active_duration"
    CLOSED = "execution.closed_sessions"
    OPEN = "execution.open_sessions"
    DUE = "schedule.due_occurrences"
    WITH_RECORDING = "schedule.occurrences_with_closed_session"
    MISSED = "schedule.explicitly_missed_occurrences"
    UNRESOLVED = "schedule.unresolved_occurrences"
    SKIPPED = "schedule.skipped_occurrences"
    QUANTITY = "current.objective_quantity"
    ASSESSMENT = "current.objective_assessment"


_CURRENT = frozenset({Metric.QUANTITY, Metric.ASSESSMENT})
_EXECUTION = frozenset({Metric.ACTIVE, Metric.CLOSED, Metric.OPEN})


@dataclass(frozen=True, slots=True, repr=False)
class Objective:
    activity: UUID
    reference: UUID
    unit: m.Unit
    components: bool = False


@dataclass(frozen=True, slots=True, repr=False)
class Question:
    scope: Scope
    session: UUID
    recipient: UUID
    purpose: Purpose
    kind: Kind
    target: UUID
    dimensions: frozenset[Metric]
    first: date
    stop: date
    zone: str
    limit: int
    objective: Objective | None = None
    excluded: frozenset[Metric] = frozenset()
    require_final: bool = True


@dataclass(frozen=True, slots=True, repr=False)
class Permit:
    question: Question
    decision: UUID
    generation: UUID
    expires: datetime
    revisions: frozenset[tuple[Metric, UUID]]
    temporal: Root
    parts: tuple[ToolGrant, m.Snapshot] | None = None


@dataclass(frozen=True, slots=True, repr=False)
class Fact:
    value: int | timedelta | Fraction | str | None
    unit: m.Unit | None = None
    partial: bool = False


@dataclass(frozen=True, slots=True, repr=False)
class View:
    permit: Permit
    as_of: datetime
    facts: Mapping[Metric, Fact] = field(repr=False)


type Authorize = Callable[[], Awaitable[Permit | None]]


async def _check(
    db: AsyncSession, q: Question, allowed: frozenset[Metric], authorize: Authorize
) -> tuple[Permit, datetime]:
    permit = await authorize()
    now: datetime | None = await db.scalar(select(func.clock_timestamp()))
    if (
        not isinstance(permit, Permit)
        or permit.question != q
        or not isinstance(permit.temporal, Root)
        or permit.temporal.person != q.scope.person
        or not now
        or permit.expires.utcoffset() is None
        or permit.expires <= now
        or not isinstance(permit.revisions, frozenset)
        or len(permit.revisions) != len(allowed)
        or {metric for metric, _ in permit.revisions} != allowed
        or not all(
            isinstance(v, UUID) and v.int
            for v in (permit.decision, permit.generation, *(rev for _, rev in permit.revisions))
        )
    ):
        raise PermissionError
    goal = q.objective if allowed & _CURRENT else None
    if bool(goal and goal.components) != (permit.parts is not None):
        raise PermissionError
    if permit.parts is not None:
        if not isinstance(permit.parts, tuple) or len(permit.parts) != 2:
            raise PermissionError
        grant, cut = permit.parts
        if (
            not goal
            or not isinstance(grant, ToolGrant)
            or not isinstance(cut, m.Snapshot)
            or grant.policy.expires <= now
            or grant.scope != q.scope
            or cut.scope != q.scope
            or not grant.active(FieldPurpose.MEASUREMENT)
            or grant.policy.recipient != q.recipient
            or grant.fields != frozenset({cut.definition.field})
            or cut.definition.mode is not m.Mode.COMPONENTS
            or cut.definition.semantic != goal.reference
            or cut.definition.unit.dimension != goal.unit.dimension
            or len(cut.expected) > q.limit
            or (
                Metric.QUANTITY in allowed
                and cut.execution != dict(permit.revisions)[Metric.QUANTITY]
            )
        ):
            raise PermissionError
    return permit, now


async def _sessions(
    db: AsyncSession, ctx: DanteContext, q: Question, goal: Objective | None, now: datetime
) -> dict[Metric, Fact]:
    start = local_day_utc_bounds(q.first, q.zone)[0]
    end = local_day_utc_bounds(q.stop, q.zone)[0]
    if not start < end <= now:
        raise ValueError("incomplete reporting window")
    facts = {}
    if q.kind is Kind.ROUTINE:
        report = await series_progress.report(
            db,
            ctx,
            q.target,
            q.first,
            q.stop,
            start,
            end,
            now,
            limit=q.limit,
            required_activity=goal.activity if goal else None,
        )
        facts = {
            Metric.DUE: Fact(report.due),
            Metric.WITH_RECORDING: Fact(report.with_recording),
            Metric.MISSED: Fact(report.missed),
            Metric.UNRESOLVED: Fact(report.unresolved),
            Metric.SKIPPED: Fact(report.skipped),
        }
        active = covered_duration(report.time.intervals)
        closed, opened = report.time.closed, report.time.opened
    else:
        cut = await recordings(
            db, ctx, frozenset({q.target}), max_attempts=q.limit, include_parts=True
        )
        if not cut.covers_targets():
            raise ValueError("unverified recording coverage")
        sample = recorded_window(cut, start, end, now)
        active, closed, opened = sample.active, sample.closed, sample.opened
    facts[Metric.ACTIVE] = Fact(
        None if opened and q.require_final else active, partial=bool(opened)
    )
    facts[Metric.CLOSED] = Fact(closed)
    facts[Metric.OPEN] = Fact(opened)
    return facts


async def read(
    db: AsyncSession,
    ctx: DanteContext,
    q: Question,
    *,
    idle: int,
    authorize: Authorize,
    parts: Callable[[int], m.Reader] | None = None,
) -> View:
    """Across owners only. Single-source callers retain their native reader."""
    allowed = q.dimensions - q.excluded
    goal = q.objective if allowed & _CURRENT else None
    if (
        not isinstance(q.purpose, Purpose)
        or not isinstance(q.kind, Kind)
        or not isinstance(q.dimensions, frozenset)
        or not isinstance(q.excluded, frozenset)
        or not q.excluded <= q.dimensions
        or not q.dimensions <= frozenset(Metric)
        or not (allowed - _CURRENT)
        or not isinstance(q.recipient, UUID)
        or not q.recipient.int
        or q.recipient != q.scope.person
        or q.session != ctx.principal.auth_session_ref
        or q.zone != ctx.effective_zone_id
        or type(q.limit) is not int
        or not 1 <= q.limit <= MAX_SERIES_INVENTORY
        or type(q.require_final) is not bool
        or bool(q.dimensions & _CURRENT) != (q.objective is not None)
        or (parts is not None) != bool(goal and goal.components)
        or (
            q.kind is Kind.ACTIVITY
            and (not allowed <= _EXECUTION | _CURRENT or (goal and goal.activity != q.target))
        )
    ):
        raise PermissionError
    async with authorized_scope(db, ctx, q.scope, idle=idle, require_enabled=True):
        permit, now = await _check(db, q, allowed, authorize)
        if (await lock_roots(db, q.scope.person)) != (permit.temporal,):
            raise PermissionError
        facts = await _sessions(db, ctx, q, goal, now)
        reader = None
        value = None
        if goal:
            if parts and permit.parts:
                reader = parts(q.limit)
                try:
                    reader.verify_source(*permit.parts)
                except BaseException:
                    reader.close()
                    raise
            value = await m.objective_quantity(
                db,
                ctx,
                q.scope,
                "activity",
                goal.activity,
                goal.reference,
                goal.unit,
                idle=idle,
                parts=reader,
            )
            if value:
                versions = dict(permit.revisions)
                if (
                    Metric.QUANTITY in allowed and versions[Metric.QUANTITY] != value.observation
                ) or (
                    Metric.ASSESSMENT in allowed and versions[Metric.ASSESSMENT] != value.evaluation
                ):
                    raise PermissionError("obsolete result version")
            if value and value.components and len(value.components.basis) > q.limit:
                raise ValueError("component budget exceeded")
            complete = value is not None and value.complete
            facts[Metric.QUANTITY] = Fact(
                value.amount if value and complete else None, goal.unit, not complete
            )
            facts[Metric.ASSESSMENT] = Fact(
                value.assessment if value and complete else None,
                partial=not complete or not value or value.assessment is None,
            )
    # Logout may win during the read. Check the deadline and producer cut
    # only after the final interactive fence, including its lock wait.
    # Admission validated the entire immutable grant. Reject a replacement
    # before querying any dependent source, then time delivery once below.
    if await authorize() != permit:
        raise PermissionError
    if await read_root(db, q.scope.person) != permit.temporal:
        raise PermissionError
    if goal:
        await m.verify_activity_quantity(
            db, q.scope, goal.activity, goal.reference, goal.unit, value
        )
    delivered: datetime | None = await db.scalar(select(func.clock_timestamp()))
    if (
        delivered is None
        or delivered >= permit.expires
        or (permit.parts and delivered >= permit.parts[0].policy.expires)
    ):
        raise PermissionError
    if reader and permit.parts:
        reader.verify_source(*permit.parts)
    return View(permit, now, MappingProxyType({key: facts[key] for key in allowed}))
