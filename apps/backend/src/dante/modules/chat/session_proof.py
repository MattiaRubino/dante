"""Private session observations for monthly answers and the two residual planners."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import (
    PrivateRead,
    ReadDecision,
    ReadOperation,
)
from dante.modules.intelligence.application.proof_plan import (
    Authority,
    EvidencePlan,
    Form,
    Measure,
    Quotas,
    Source,
    acquire,
)
from dante.modules.intelligence.contracts import context as c
from dante.modules.intelligence.contracts.references import (
    NativeRefBinding,
    ReferenceBindingRequirement,
)
from dante.modules.intelligence.contracts.semantic_query import (
    SemanticAggregate,
    SemanticQueryOutcome,
    SemanticQueryRequest,
    SemanticQueryStatus,
)
from dante.modules.temporal.recorded_total import RecordedTotal, recorded_total

_MEASURES = (
    Measure("active", "microseconds"),
    Measure("completed", "sessions", allow_count=True, form=Form.COUNT),
    Measure("open", "sessions", allow_count=True, form=Form.COUNT),
)
_KIND = "temporal.sessions"
_MICROSECOND = timedelta(microseconds=1)


@dataclass(frozen=True, slots=True, repr=False)
class _Projection:
    """Three checked values from the same authorized, locked read."""

    plan: EvidencePlan
    native: RecordedTotal

    async def execute(self, request: SemanticQueryRequest) -> SemanticQueryOutcome:
        for s, value in zip(
            self.plan.sources,
            (self.native.active // _MICROSECOND, self.native.completed, self.native.open_count),
            strict=True,
        ):
            if s.request == request:
                return SemanticQueryOutcome(
                    request.query_id,
                    SemanticQueryStatus.SUCCEEDED,
                    SemanticAggregate(s.measure.metric, value, s.measure.unit),
                    c.InformationGuarantee.BOUNDED_COMPLETE,
                    (NativeRefBinding(s.source),),
                    c.SourceCurrentness.CURRENT,
                    (str(s.validation),),
                    (str(self.plan.authority.cut),),
                    "canonical_owner_query",
                )
        return SemanticQueryOutcome(request.query_id, SemanticQueryStatus.POLICY_BLOCKED)


def _plan(
    request: PrivateRead, authority: Authority, start: datetime, end: datetime, zone: str
) -> EvidencePlan:
    # Each source handle and validation is local to this read, never a durable
    # version of the Session collection. Reopening the answer rebuilds all three.
    window = f"{start.astimezone(UTC).isoformat()}/{end.astimezone(UTC).isoformat()}@{zone}"
    current = c.RealityScope(c.RealityScopeKind.CANONICAL_CURRENT)
    ids = tuple(uuid7() for _ in _MEASURES)
    work = request.work if request.work.version == 7 else uuid7()
    context = c.ContextPlan(
        uuid7(),
        1,
        work,
        1,
        "recorded_time",
        request.purpose,
        str(request.account),
        current,
        request.destination,
        c.ContextResourceConstraints(len(ids), 2048, 2048, 0),
        ids,
        protected_need_ids=ids,
        actor_binding=str(request.subject),
    )
    sources = []
    source = uuid7()
    for ref, measure in zip(ids, _MEASURES, strict=True):
        need = c.InformationNeed(
            ref,
            1,
            measure.metric,
            c.InformationNeedOrigin.WORK_CONTRACT,
            request.purpose,
            current,
            ReferenceBindingRequirement.UNIQUE_IN_SCOPE,
            c.NeedCriticality.REQUIRED,
            c.CoverageRequirement.BOUNDED_COMPLETE,
            (_KIND,),
            "before_delivery",
            "locked_session_inventory",
            "native_value",
            c.InformationNeedStatus.MISSING,
            subject_bindings=(str(request.subject),),
            temporal_scope_ref=window,
        )
        strategy = c.ContextStrategy(
            uuid7(),
            ref,
            c.ContextStrategyKind.DETERMINISTIC_AGGREGATION,
            request.purpose,
            current,
            c.InformationGuarantee.BOUNDED_COMPLETE,
            (_KIND,),
            (),
            (),
            0,
        )
        query = SemanticQueryRequest(
            uuid7(), work, 1, need, strategy, "temporal.recorded_total", request.purpose
        )
        sources.append(
            Source(
                query,
                source,
                uuid7(),
                authority.cut.bytes,
                c.InformationGuarantee.BOUNDED_COMPLETE,
                measure,
                (),
                256,
                1,
            )
        )
    # Three fixed-width integers. No paid calls, paging, guessing or retry.
    return EvidencePlan(
        context, authority, tuple(sources), Quotas(len(ids), len(ids), 2048, len(ids), 1024)
    )


async def session_total(
    db: AsyncSession,
    ctx: DanteContext,
    start: datetime,
    end: datetime,
    *,
    work: UUID,
    access: ReadDecision,
) -> RecordedTotal | None:
    """Called under private_read, which also rechecks the live session on publication."""
    expected = PrivateRead(
        work,
        ReadOperation.SESSIONS,
        ctx.principal.account_ref,
        ctx.principal.auth_session_ref,
        ctx.self_person_ref,
        ctx.self_person_ref,
    )
    if access.valid_until is None or not access.permits_use(expected, datetime.now(UTC)):
        return None
    auth = Authority(
        expected.account,
        expected.subject,
        expected.session,
        expected.destination,
        uuid7(),
        access.evaluated_at,
        access.valid_until,
    )
    plan = _plan(expected, auth, start, end, ctx.effective_zone_id)
    # Temporal owns all aggregation and holds the roots until commit. Never
    # run the SQL inside a retry or re-sum rows from overlapping sessions.
    native = await recorded_total(db, ctx, start, end)
    if native is None:
        return None

    def current() -> EvidencePlan | None:
        return plan if access.permits_use(expected, datetime.now(UTC)) else None

    result = await acquire(plan, _Projection(plan, native), current)
    if tuple(item.value for item in result.values) != (
        native.active // _MICROSECOND,
        native.completed,
        native.open_count,
    ):
        return None
    return native
