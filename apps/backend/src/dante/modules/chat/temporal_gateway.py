"""One request, one authenticated person and one bounded Temporal query."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import (
    PrivateRead,
    Projection,
    ReadDecision,
    ReadOperation,
    contract,
)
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
    profile = contract(operation)
    if profile is None or profile.day_source is None:
        raise ValueError("unsupported day read")
    source = profile.day_source
    need = InformationNeed(
        need_id=uuid7(),
        revision=1,
        requirement=f"{day.isoformat()} {zone}",
        origin=InformationNeedOrigin.USER_EXPLICIT,
        purpose=profile.purpose,
        temporal_scope_ref=operation.value,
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
        permitted_transformations=("occupancy",)
        if profile.projection is Projection.OCCUPANCY
        else (),
        exclusions=(),
        max_refinements=0,
    )
    return SemanticQueryRequest(
        uuid7(), work, 1, need, strategy, f"{source}:v{profile.revision}", need.purpose
    )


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
    now: datetime
    operation: ReadOperation
    access: ReadDecision
    request: SemanticQueryRequest = field(init=False)

    def __post_init__(self) -> None:
        # Construct the capability request once on the server. No user or
        # model-provided strategy is adopted as its own comparison baseline.
        object.__setattr__(
            self,
            "request",
            request_for(
                self.access.request.work, self.day, self.ctx.effective_zone_id, self.operation
            ),
        )

    def _permitted(self) -> bool:
        expected = PrivateRead(
            self.request.work_id,
            self.operation,
            self.ctx.principal.account_ref,
            self.ctx.principal.auth_session_ref,
            self.ctx.self_person_ref,
            self.ctx.self_person_ref,
        )
        return self.access.permits_use(expected, datetime.now(UTC))

    def verified_payload(self, outcome: SemanticQueryOutcome) -> SemanticRecordSet | None:
        """Only release the matching complete owner result while its grant is live."""
        q = self.request
        profile = contract(self.operation)
        if (
            profile is None
            or profile.day_source is None
            or outcome.query_id != q.query_id
            or outcome.status is not SemanticQueryStatus.SUCCEEDED
            or not isinstance(outcome.payload, SemanticRecordSet)
            or outcome.achieved_guarantee is not q.strategy.required_guarantee
            or outcome.currentness is not SourceCurrentness.CURRENT
            or outcome.basis_refs != (q.capability_contract_id, q.information_need.requirement)
            or outcome.coherence_evidence != (EffectDisposition.NO_EFFECT.value,)
            or outcome.source_standing != "canonical_owner_query"
            or outcome.limitations
            or not self._permitted()
        ):
            return None
        bindings: dict[NativeRefBinding, None] = {}
        for row in outcome.payload.records:
            fields = {f.name: f.value for f in row.fields}
            if profile.projection is Projection.OCCUPANCY:
                if fields == {"form": "fold"}:
                    continue
                start, end = fields.get("start"), fields.get("end")
                if (
                    fields.keys() != {"form", "start", "end"}
                    or fields["form"] != "clock"
                    or type(start) is not int
                    or type(end) is not int
                    or not 0 <= start < end <= 1440
                ):
                    return None
                continue
            if fields.get("kind") not in profile.day_kinds or not isinstance(
                fields.get("title"), str
            ):
                return None
            if fields.get("kind") == "session":
                begin, stop = fields.get("start"), fields.get("end")
                if (
                    fields.keys() != {"kind", "title", "ref", "state", "start", "end", "minutes"}
                    or not isinstance(begin, datetime)
                    or not isinstance(stop, datetime)
                    or begin.astimezone(UTC) >= stop.astimezone(UTC)
                    or fields["state"] not in ("running", "paused", "finished")
                    or type(fields["minutes"]) is not int
                    or fields["minutes"] < 0
                ):
                    return None
            else:
                form = fields.get("form")
                keys = {"kind", "title", "ref", "form"}
                if form == "clock":
                    keys.update(("start", "end"))
                    start, end = fields.get("start"), fields.get("end")
                    if (
                        type(start) is not int
                        or type(end) is not int
                        or not 0 <= start < end <= 1440
                    ):
                        return None
                elif form == "fold":
                    keys.add("label")
                    if not isinstance(fields.get("label"), str):
                        return None
                elif form not in ("expected", "day", "morning", "afternoon", "evening"):
                    return None
                if fields.keys() != keys:
                    return None
            ref = fields.get("ref")
            if not isinstance(ref, UUID):
                return None
            bindings[NativeRefBinding(ref)] = None
        return outcome.payload if tuple(bindings) == outcome.source_bindings else None

    async def execute(self, request: SemanticQueryRequest) -> SemanticQueryOutcome:
        # Local port only. A copy, even with matching IDs, cannot replace the
        # registered immutable request or relax its coverage or transformations.
        if request is not self.request or not self._permitted():
            return SemanticQueryOutcome(request.query_id, SemanticQueryStatus.POLICY_BLOCKED)
        sessions = self.operation is ReadOperation.SESSIONS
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
            profile = contract(self.operation)
            if profile is None or not profile.day_kinds:
                raise ValueError("Missing Timeline projection contract")
            projected = []
            for item in result.items:
                source, row = placement(item, self.day, zone, occupancy=False)
                if any(f.name == "kind" and f.value in profile.day_kinds for f in row.fields):
                    projected.append((source, row))
            return projected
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
                        ref=s.session_ref,
                        start=left.astimezone(zone),
                        end=right.astimezone(zone),
                        state=state,
                        minutes=int((right - left - pauses).total_seconds() // 60),
                    ),
                )
            )
        return rows
