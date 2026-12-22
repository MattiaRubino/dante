"""One request, one authenticated person and one bounded Temporal query."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.intelligence.contracts.context import (
    ContextStrategy,
    ContextStrategyKind,
    CoverageRequirement,
    InformationGuarantee,
    InformationNeed,
    InformationNeedOrigin,
    InformationNeedStatus,
    NeedCriticality,
    RealityScope,
    RealityScopeKind,
    SourceCurrentness,
)
from dante.modules.intelligence.contracts.effects import EffectDisposition
from dante.modules.intelligence.contracts.references import (
    NativeRefBinding,
    ReferenceBindingRequirement,
)
from dante.modules.intelligence.contracts.semantic_query import (
    SemanticField,
    SemanticQueryOutcome,
    SemanticQueryRequest,
    SemanticQueryStatus,
    SemanticRecord,
    SemanticRecordSet,
    SemanticScalar,
)
from dante.modules.temporal import application as temporal
from dante.modules.temporal import availability, schedule
from dante.modules.temporal.contracts import TimelineWindowQuery
from dante.modules.temporal.execution_window import recorded_sessions
from dante.platform.time import local_day_utc_bounds


def request_for(work: UUID, day: date, zone: str, operation: ReadOperation) -> SemanticQueryRequest:
    source = "temporal.sessions" if operation is ReadOperation.SESSIONS else "temporal.window"
    need = InformationNeed(
        need_id=uuid7(),
        revision=1,
        requirement=f"{day.isoformat()} {zone}",
        origin=InformationNeedOrigin.USER_EXPLICIT,
        purpose="ask_dante",
        reality_scope=RealityScope(kind=RealityScopeKind.CANONICAL_CURRENT),
        reference_requirement=ReferenceBindingRequirement.UNIQUE_IN_SCOPE,
        criticality=NeedCriticality.REQUIRED,
        coverage_requirement=CoverageRequirement.BOUNDED_COMPLETE,
        acceptable_source_semantics=(source,),
        freshness_requirement="current_at_query",
        coherence_requirement="self_local_day",
        fidelity_requirement="native_view",
        status=InformationNeedStatus.MISSING,
    )
    strategy = ContextStrategy(
        strategy_id=uuid7(),
        need_id=need.need_id,
        kind=ContextStrategyKind.STRUCTURED_CURRENT_QUERY,
        purpose=need.purpose,
        reality_scope=need.reality_scope,
        required_guarantee=InformationGuarantee.BOUNDED_COMPLETE,
        source_classes=(source,),
        permitted_transformations=("occupancy",) if operation is ReadOperation.AVAILABILITY else (),
        exclusions=(),
        max_refinements=0,
    )
    return SemanticQueryRequest(uuid7(), work, 1, need, strategy, source + ":v1", need.purpose)


def record(**values: SemanticScalar) -> SemanticRecord:
    return SemanticRecord(tuple(SemanticField(k, v) for k, v in values.items()))


def placement(
    item: temporal.TimelineItem, day: date, zone: ZoneInfo, *, occupancy: bool
) -> tuple[UUID, SemanticRecord]:
    source: UUID
    if isinstance(
        item, (temporal.TimelineExpectedOccurrenceItem, temporal.TimelineScheduledOccurrenceItem)
    ):
        kind = "event" if item.source_kind == "event" else "routine"
        source = item.occurrence_ref
    elif hasattr(item, "activity_ref"):
        kind = "activity"
        source = item.activity_ref
    else:
        kind = "event"
        source = item.event_ref
    fields: dict[str, SemanticScalar] = (
        {} if occupancy else {"title": item.title, "kind": kind, "ref": source}
    )
    if isinstance(item, temporal.TimelineExpectedOccurrenceItem):
        return source, record(**fields, form="expected")
    p = item.placement if isinstance(item, temporal.TimelineScheduledOccurrenceItem) else item
    if isinstance(
        p,
        (
            schedule.DateSpanPlacement,
            temporal.TimelineDateSpanActivityItem,
            temporal.TimelineDateSpanEventItem,
        ),
    ):
        return source, record(**fields, form="day")
    if isinstance(
        p,
        (
            schedule.CoarseLocalPeriodPlacement,
            temporal.TimelineCoarseLocalPeriodActivityItem,
            temporal.TimelineCoarseLocalPeriodEventItem,
        ),
    ):
        return source, record(**fields, form=p.period)
    if isinstance(
        p,
        (
            schedule.FloatingLocalIntervalPlacement,
            temporal.TimelineFloatingLocalActivityItem,
            temporal.TimelineFloatingLocalEventItem,
        ),
    ):
        start, end = p.starts_local_at, p.ends_local_at
    else:
        if not isinstance(
            item,
            (
                temporal.TimelineNamedZoneLocalActivityItem,
                temporal.TimelineNamedZoneLocalEventItem,
                temporal.TimelineAbsoluteActivityItem,
                temporal.TimelineAbsoluteEventItem,
                temporal.TimelineScheduledOccurrenceItem,
            ),
        ):
            raise ValueError("Invalid clock geometry")
        if item.display_starts_local_at is None or item.display_ends_local_at is None:
            raise ValueError("Missing Timeline projection")
        start, end = item.display_starts_local_at, item.display_ends_local_at
    lower = datetime.combine(day, time.min)
    upper = lower + timedelta(days=1)
    left = max(lower, start.replace(tzinfo=None))
    right = min(upper, end.replace(tzinfo=None))
    # Preserve the repeated hour. No clock-gap inference from a folded interval.
    if right <= left:
        if occupancy:
            return source, record(form="fold")
        return source, record(**fields, form="fold", label=f"{left:%H:%M}-{right:%H:%M} {zone.key}")
    return source, record(
        **fields,
        form="clock",
        start=int((left - lower).total_seconds() // 60),
        end=int(((right - lower).total_seconds() + 59.999999) // 60),
    )


@dataclass(frozen=True)
class TemporalGateway:
    db: AsyncSession
    ctx: DanteContext
    day: date
    request: SemanticQueryRequest
    now: datetime
    operation: ReadOperation

    async def execute(self, request: SemanticQueryRequest) -> SemanticQueryOutcome:
        if request != self.request:
            return SemanticQueryOutcome(request.query_id, SemanticQueryStatus.POLICY_BLOCKED)
        sessions = request.capability_contract_id == "temporal.sessions:v1"
        expected = request_for(
            request.work_id, self.day, self.ctx.effective_zone_id, self.operation
        )
        if (
            request.capability_contract_id != expected.capability_contract_id
            or request.strategy.kind != expected.strategy.kind
            or request.strategy.permitted_transformations
            != expected.strategy.permitted_transformations
            or request.purpose != expected.purpose
            or request.information_need.requirement != expected.information_need.requirement
        ):
            return SemanticQueryOutcome(request.query_id, SemanticQueryStatus.UNSUPPORTED)
        try:
            async with self.db.begin_nested():
                rows = await self._read(sessions)
        except (
            SQLAlchemyError,
            temporal.TimelinePersistenceError,
            KeyError,
            ValueError,
            OverflowError,
        ):
            return SemanticQueryOutcome(request.query_id, SemanticQueryStatus.SOURCE_UNAVAILABLE)
        return SemanticQueryOutcome(
            request.query_id,
            SemanticQueryStatus.SUCCEEDED,
            payload=SemanticRecordSet(tuple(r for _, r in rows)),
            achieved_guarantee=InformationGuarantee.BOUNDED_COMPLETE,
            source_bindings=()
            if self.operation is ReadOperation.AVAILABILITY
            else tuple(dict.fromkeys(NativeRefBinding(ref) for ref, _ in rows)),
            currentness=SourceCurrentness.CURRENT,
            basis_refs=(request.capability_contract_id, request.information_need.requirement),
            coherence_evidence=(EffectDisposition.NO_EFFECT.value,),
            source_standing="canonical_owner_query",
        )

    async def _read(self, sessions: bool) -> list[tuple[UUID, SemanticRecord]]:
        zone = ZoneInfo(self.ctx.effective_zone_id)
        if self.operation is ReadOperation.AVAILABILITY:
            # The existing Home presentation only supports ordinary civil days.
            # Never render an incomplete inventory as an empty calendar.
            proof = await availability.personal_day(self.db, self.ctx, self.day)
            if proof is None:
                raise ValueError("Incomplete coverage")
            span = proof.request.span
            if span.end - span.start != timedelta(days=1):
                return [(self.request.query_id, record(form="fold"))]
            minute = timedelta(minutes=1)
            return [
                (
                    self.request.query_id,
                    record(
                        form="clock",
                        start=(max(block.interval.start, span.start) - span.start) // minute,
                        end=-((span.start - min(block.interval.end, span.end)) // minute),
                    ),
                )
                for block in proof.occupied
            ]
        if not sessions:
            # Join this request's transaction without leasing a second pool slot.
            factory = async_sessionmaker(
                await self.db.connection(), join_transaction_mode="create_savepoint"
            )
            result = await temporal.TemporalTimelineApplication(factory).read_window(
                query=TimelineWindowQuery(self.day, self.day + timedelta(days=1)), context=self.ctx
            )
            if (
                result.self_person_ref,
                result.effective_zone_id,
                result.start_date,
                result.end_date_exclusive,
            ) != (self.ctx.self_person_ref, zone.key, self.day, self.day + timedelta(days=1)):
                raise ValueError("Incoherent projection")
            return [placement(x, self.day, zone, occupancy=False) for x in result.items]
        start, end = local_day_utc_bounds(self.day, zone.key)
        rows = []
        for title, s in await recorded_sessions(self.db, self.ctx, start, end):
            left = max(s.started_at, start).astimezone(UTC)
            right = min(s.ended_at or self.now, end, self.now).astimezone(UTC)
            if left >= right:
                continue
            pauses = sum(
                (
                    max(timedelta(), min(right, p.ended_at or right) - max(left, p.started_at))
                    for p in s.pause_ranges
                ),
                timedelta(),
            )
            state = (
                "finished"
                if s.ended_at
                else "paused"
                if any(p.ended_at is None for p in s.pause_ranges)
                else "running"
            )
            rows.append(
                (
                    s.session_ref,
                    record(
                        title=title,
                        kind="session",
                        start=left.astimezone(zone),
                        end=right.astimezone(zone),
                        state=state,
                        minutes=int((right - left - pauses).total_seconds() // 60),
                    ),
                )
            )
        return rows
