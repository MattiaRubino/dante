"""H05. Keep only the authorized historical projection and resolved conditional terms."""

from contextlib import nullcontext
from datetime import datetime
from hashlib import sha256
from typing import Literal
from uuid import UUID, uuid7

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.availability_language import (
    clock_choice,
    replacement_clock,
    reply_minutes,
)
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.interpretation_routes import build
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.modules.intelligence.application.turn_graph import Intake, prepare
from dante.modules.intelligence.application.turn_policy import (
    Decision,
    Scope,
    partition,
    resume_availability,
)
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
from dante.platform.database.mappings.watches import WatchEpochRow as Epoch

from .access import private_read, require_interactive
from .contracts import Interval, LimitPart, ReadPart, WatchPart, problem
from .projection import present


class Terms(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    span: Interval
    minutes: int
    deadline: AwareDatetime
    cadence: int


class OfferIngress(BaseModel):
    """Server-side identity of the offer, never a grant or a client parameter."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    history: UUID
    epoch: int
    generation: int
    version: int

    def matches(self, fence: authority.Fence) -> bool:
        return (self.history, self.epoch, self.generation, self.version) == (
            fence.history,
            fence.epoch,
            fence.generation,
            fence.version,
        )


class Historical(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    version: Literal[1] = 1
    reading: ReadPart | LimitPart
    conditional: WatchPart | None
    offer: Terms | None
    ingress: OfferIngress | None = Field(default=None, exclude_if=lambda value: value is None)

    origin: str | None = Field(default=None, exclude_if=lambda value: value is None)
    offer_basis: str | None = Field(default=None, exclude_if=lambda value: value is None)

    def stamp(self, chat: UUID, turn: UUID, request: UUID) -> str:
        # The historical observation survives retirement of the ingress fence.
        wire = self.model_dump_json(exclude={"origin", "ingress", "offer_basis"}).encode()
        return sha256(
            b"home-availability/v1" + chat.bytes + turn.bytes + request.bytes + wire
        ).hexdigest()

    def bind(self, chat: UUID, turn: UUID, request: UUID) -> Historical:
        origin = self.stamp(chat, turn, request)
        return self.model_copy(
            update={"origin": origin, "offer_basis": self._ingress_stamp(origin)}
        )

    def _ingress_stamp(self, origin: str) -> str | None:
        if not self.ingress:
            return None
        return sha256(origin.encode() + self.ingress.model_dump_json().encode()).hexdigest()

    def matches(self, chat: UUID, turn: UUID, request: UUID) -> bool:
        return bool(self.origin and self.origin == self.stamp(chat, turn, request))

    def check_history(self, row: ChatTurnRow) -> None:
        # Older observations remain readable. Losing the issuance fence retires
        # an offer, without losing the historical calendar observation.
        if self.origin and not self.matches(row.chat_ref, row.turn_ref, row.request_ref):
            raise problem("unavailable", 503)

    def can_issue(self, fence: authority.Fence) -> bool:
        return bool(
            self.offer
            and self.origin
            and self.ingress
            and self.offer_basis == self._ingress_stamp(self.origin)
            and self.ingress.matches(fence)
        )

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
    ctx: DanteContext,
    request: Question,
    evidence: AvailabilityEvidence,
    *,
    until: datetime | None = None,
) -> Basis | None:
    """Only reuse evidence for this exact private calendar, session and query."""
    return evidence.basis if evidence.supports(ctx, request, until=until) else None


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


def _prompted(record: Historical, decision: Decision) -> bool:
    """Match the question actually presented, including a conditional deadline."""
    reading = record.reading
    query = decision.part("availability")
    if query is None or query.ref != reading.clause or record.offer:
        return False
    if isinstance(reading, LimitPart):
        return (
            reading.reason == "needs_input"
            and record.conditional is None
            and query.reason in {"duration", "missing_time", "repeated_time"}
        )
    watch = decision.part("watch")
    return bool(
        reading.result == "NO_WINDOW"
        and decision.condition_known
        and record.conditional
        and record.conditional.admission == "UNRESOLVED"
        and record.conditional.current is None
        and watch
        and record.conditional.clause == watch.ref
        and watch.reason in {"missing_time", "repeated_time"}
    )


async def pending_input(
    db: AsyncSession, parent: ChatTurnRow, reply: Intake, revision: int, cadence: int | None
) -> tuple[Intake, ...] | None:
    """Follow only parent edges with a matching clarification receipt.

    One request may lack a duration, an endpoint and an alert deadline.
    Each intermediate answer must resolve its own field, in order.
    """
    scope = Scope(cadence, own_calendar=True, panel=True if cadence is not None else None)
    chain: list[tuple[Intake, Historical]] = []
    for depth in range(3):
        if (
            parent.chat_ref != reply.branch
            or parent.status != "completed"
            or not parent.availability_receipt
            or not parent.read_zone
            or revision <= depth
            or parent.request_language not in ("it", "en")
            or parent.source_ref
            or parent.quote_ref
            or parent.timeline_action
        ):
            return None
        record = Historical.load(parent.availability_receipt)
        record.check_history(parent)
        if record.offer or (
            isinstance(record.reading, ReadPart)
            and (
                record.reading.result != "NO_WINDOW"
                or not record.conditional
                or record.conditional.admission != "UNRESOLVED"
            )
        ):
            return None
        source = prepare(
            parent.question,
            request=parent.request_ref,
            owner=reply.owner,
            branch=parent.chat_ref,
            revision=revision - depth,
            accepted=parent.created_at,
            zone=parent.read_zone,
            locale=parent.request_language,
        )
        if parent.model != "boundary":
            # Only a successfully adopted masked read has a receipt. Rebuild
            # its original local projection, without asking the provider again.
            projected = build(source)
            if not projected or projected.profile is not Profile.AVAILABILITY:
                return None
            source = projected.native_intake()
        initial = partition(source, scope)
        if _prompted(record, initial):
            history: tuple[Intake, ...] = (source,)
            for answer, receipt in reversed(chain):
                if not _prompted(receipt, resume_availability(history, answer, scope)):
                    return None
                history = (*history, answer)
            return history
        if (
            depth == 2
            or not parent.parent_ref
            or parent.parent_ref != parent.expected_head
            or parent.model != "boundary"
            or (
                reply_minutes(source.text) is None
                and clock_choice(source.text) is None
                and not replacement_clock(source.text)
            )
        ):
            return None
        chain.append((source, record))
        prior = await db.scalar(
            select(ChatTurnRow)
            .execution_options(populate_existing=True)
            .where(
                ChatTurnRow.chat_ref == reply.branch,
                ChatTurnRow.turn_ref == parent.parent_ref,
                ChatTurnRow.status == "completed",
                ChatTurnRow.availability_receipt.is_not(None),
            )
        )
        if not prior:
            return None
        parent = prior
    return None


async def answer(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    turn: UUID,
    intake: Intake,
    *,
    cadence: int | None = None,
    previous: tuple[Intake, ...] | None = None,
) -> tuple[str, Historical]:
    """A read cannot issue work. Even a complete offer requires a separate command."""
    # Absence of a published cadence may also mean transient unavailability.
    # It cannot establish an access decision for an otherwise independent read.
    scope = Scope(cadence, own_calendar=True, panel=True if cadence is not None else None)
    decision = (
        resume_availability(previous, intake, scope) if previous else partition(intake, scope)
    )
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
        ingress = None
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
            # Snapshot only. Issuance rechecks the owner and live fence under
            # lock. A stale offer can never acquire the next epoch's authority.
            current = (
                await db.execute(
                    select(
                        Epoch.history_ref, Epoch.epoch, Epoch.generation, Epoch.format_version
                    ).where(
                        Epoch.account_ref == session.account,
                        Epoch.self_person_ref == ctx.self_person_ref,
                        Epoch.state == "OPEN",
                    )
                )
            ).one_or_none()
            if current is not None:
                ingress = OfferIngress(
                    history=current.history_ref,
                    epoch=current.epoch,
                    generation=current.generation,
                    version=current.format_version,
                )
        return result.text, Historical(
            reading=reading, conditional=watch, offer=offer, ingress=ingress
        )
