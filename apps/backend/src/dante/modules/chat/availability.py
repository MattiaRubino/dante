"""H05. Keep only the authorized historical projection and resolved conditional terms."""

from contextlib import nullcontext
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid7

from pydantic import AwareDatetime, BaseModel, ConfigDict, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.intelligence.application.turn_graph import Intake, prepare
from dante.modules.intelligence.application.turn_policy import Scope, partition, resume_duration
from dante.modules.intelligence.application.turn_results import (
    Access,
    Call,
    Context,
    Observation,
    plan_context,
    reconcile,
    register_read,
)
from dante.modules.intelligence.contracts.context import BasisManifest, ContextResourceConstraints
from dante.modules.intelligence.contracts.references import NativeRefBinding
from dante.modules.temporal.availability import (
    AvailabilityEvidence,
    Basis,
    Question,
    Status,
    assess,
)
from dante.modules.watches import authority
from dante.platform.database.mappings.chat import ChatTurnRow

from .access import private_read, require_interactive
from .contracts import Interval, LimitPart, ReadPart, WatchPart, problem
from .projection import present


class Terms(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    span: Interval
    minutes: int
    deadline: AwareDatetime
    cadence: int


class Historical(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    version: Literal[1] = 1
    reading: ReadPart | LimitPart
    conditional: WatchPart | None
    offer: Terms | None

    @classmethod
    def load(cls, value: str) -> Historical:
        try:
            return cls.model_validate_json(value)
        except ValidationError:
            raise problem("unavailable", 503) from None


def free_windows(evidence: AvailabilityEvidence) -> tuple[tuple[datetime, datetime], ...]:
    """Pass the complete clipped complement. No titles or subject identifiers."""
    basis = evidence.basis
    if not basis:
        return ()
    cursor, end = basis.request.span.start, basis.request.span.end
    free = []
    for block in sorted((b.interval for b in basis.occupied), key=lambda b: b.start):
        if cursor < block.start:
            free.append((cursor, min(block.start, end)))
        cursor = max(cursor, block.end)
        if cursor >= end:
            break
    if cursor < end:
        free.append((cursor, end))
    return tuple(free)


def verified_basis(
    ctx: DanteContext, request: Question, evidence: AvailabilityEvidence
) -> Basis | None:
    """Only reuse evidence for this exact private calendar, session and query."""
    basis = evidence.basis
    if (
        not evidence.complete
        or not basis
        or basis.account != ctx.principal.account_ref
        or basis.session != ctx.principal.auth_session_ref
        or basis.display_zone != ctx.effective_zone_id
        or tuple(r.person for r in basis.roots) != (ctx.self_person_ref,)
        or basis.request != request
    ):
        return None
    return basis


def _calendar_basis(
    ctx: DanteContext, context: Context, call: Call, result: UUID, evidence: AvailabilityEvidence
) -> BasisManifest | None:
    q = call.query
    basis = verified_basis(
        ctx, Question.civil(q.window_start, q.window_end, q.zone, q.duration_minutes), evidence
    )
    if not basis:
        return None
    root = basis.roots[0]
    span = basis.request.span
    return BasisManifest(
        call.basis,
        call.work,
        call.revision,
        (NativeRefBinding(root.person),),
        (
            str(call.attempt),
            str(result),
            basis.policy,
            basis.expansion,
            f"access:{basis.access_revision}",
            f"coverage:{root.membership}:{root.basis}:{root.epoch}:{root.change}",
            f"span:{span.start.isoformat()}/{span.end.isoformat()}/{q.zone}/{q.duration_minutes}",
        ),
        context.plan.reality_scope,
        evidence.observed,
        "complete_personal_calendar_under_root_lock",
        "same_transaction_through_projection",
    )


def pending_duration(parent: ChatTurnRow, reply: Intake, revision: int) -> Intake | None:
    """Reconstruct only a native clarification, never from assistant prose."""
    if (
        parent.chat_ref != reply.branch
        or parent.model != "boundary"
        or parent.status != "completed"
        or not parent.availability_receipt
        or not parent.read_zone
        or parent.request_language not in ("it", "en")
        or parent.source_ref
        or parent.quote_ref
        or parent.timeline_action
    ):
        return None
    receipt = Historical.load(parent.availability_receipt)
    limit = receipt.reading
    if (
        not isinstance(limit, LimitPart)
        or limit.reason != "needs_input"
        or receipt.conditional
        or receipt.offer
    ):
        return None
    original = prepare(
        parent.question,
        request=parent.request_ref,
        owner=reply.owner,
        branch=parent.chat_ref,
        revision=revision,
        accepted=parent.created_at,
        zone=parent.read_zone,
        locale=parent.request_language,
    )
    query = partition(original, Scope()).part("availability")
    if query is None or query.reason != "duration" or query.ref != limit.clause:
        return None
    return original


async def answer(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    intake: Intake,
    *,
    cadence: int | None = None,
    previous: Intake | None = None,
) -> tuple[str, Historical]:
    """A read cannot issue work. Even a complete offer requires a separate command."""
    # Absence of a published cadence may also mean transient unavailability.
    # It cannot establish an access decision for an otherwise independent read.
    scope = Scope(cadence, own_calendar=True, panel=True if cadence is not None else None)
    decision = resume_duration(previous, intake, scope) if previous else partition(intake, scope)
    # A rejected prerequisite has no private read to authorize or count.
    access_scope = (
        nullcontext()
        if decision.alert_unavailable
        else private_read(db, ctx, idle, turn, ReadOperation.AVAILABILITY)
    )
    async with access_scope:
        session = await require_interactive(db, ctx, idle, lock=decision.alert_unavailable)
        context = plan_context(
            decision, turn, ContextResourceConstraints(4096, 262144, 262144, 0), live=True
        )
        proof = uuid7()
        matched = None
        allowed = True
        intent = decision.intent
        if intent:
            call = register_read(context, uuid7(), uuid7(), proof)
            query = Question.civil(
                intent.window_start, intent.window_end, intent.zone, intent.duration_minutes
            )
            evidence = await assess(db, ctx, query, until=session.valid_until)
            allowed = evidence.status != Status.DENIED
            result_ref = uuid7()
            basis = _calendar_basis(ctx, context, call, result_ref, evidence)
            reply = Observation(
                call,
                result_ref,
                evidence.observed,
                session.valid_until,
                evidence.complete,
                free_windows(evidence) if basis else (),
                basis,
            )
            (matched,) = reconcile((call,), (reply,))
        access = Access(
            turn, intake.revision, session.account, intake.branch, proof, True, allowed, True
        )
        result = present(context, access, await authority.now(db), matched)
        if result is None:
            raise problem("unavailable", 503)
        reading = result.parts[0]
        if not isinstance(reading, ReadPart | LimitPart):
            raise problem("unavailable", 503)
        watch = next((p for p in result.parts if isinstance(p, WatchPart)), None)
        offer = None
        if (
            intent
            and intent.conditional_request
            and cadence
            and watch
            and watch.admission == "UNRESOLVED"
            and isinstance(reading, ReadPart)
            and reading.result == "NO_WINDOW"
        ):
            offer = Terms(
                span=Interval(start=intent.window_start, end=intent.window_end, zone=intent.zone),
                minutes=intent.duration_minutes,
                deadline=intent.conditional_request.publish_before,
                cadence=cadence,
            )
        return result.text, Historical(reading=reading, conditional=watch, offer=offer)
