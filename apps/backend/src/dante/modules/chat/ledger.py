"""Short PostgreSQL transactions around a provider call. No network I/O under locks."""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import AbstractContextManager, asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from time import monotonic_ns
from typing import TYPE_CHECKING
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import load_only, undefer

from dante.auth.contracts import Principal
from dante.context.contracts import DanteContext
from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.attempts import Receipt, nano_usd
from dante.modules.intelligence.application.capacity import Schedule
from dante.modules.intelligence.application.context_composition import Projection
from dante.modules.intelligence.application.dialogue import Access
from dante.modules.intelligence.application.interpretation import ProposalError, View
from dante.modules.intelligence.application.interpretation_profiles import CalendarProfile
from dante.modules.intelligence.application.private_read import InteractiveAccess
from dante.modules.intelligence.application.timeline_intent import Frame, extraction
from dante.modules.intelligence.contracts.context import ContextManifest, ExposureState
from dante.modules.intelligence.contracts.model_access import (
    ProviderAcceptanceCertainty,
    ProviderAttemptOutcome,
    ProviderInvocationRequest,
)
from dante.modules.temporal.placement_read import HistoricalPlacementSession
from dante.platform.database.mappings.auth import AccountRow, AuthSessionRow
from dante.platform.database.mappings.billing import ChatBudgetControlRow as Control
from dante.platform.database.mappings.billing import ChatChargeProofRow as Movement
from dante.platform.database.mappings.billing import ChatQuotaPolicyRow as Policy
from dante.platform.database.mappings.chat import ChatAttemptRow as Attempt
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.observability.metrics import AI_STAGE_TELEMETRY, AIStage, AIStageTelemetry
from dante.platform.observability.phases import Axis
from dante.platform.observability.phases import observe as phase_signal

from . import quota
from .access import current_access, require_interactive
from .context import fingerprint, unchanged
from .diagnostics import Checkpoint, Signal, checkpoint, measure, record
from .origin import CommandBasis, Operation

if TYPE_CHECKING:
    from .interpretation import Pending
from .planner import Plan
from .retrieval import BranchCut

Factory = async_sessionmaker[AsyncSession]


@dataclass(frozen=True, slots=True)
class Job:
    owner: Principal
    plan: Plan
    idle: int
    basis: CommandBasis
    dispatch: Access
    interactive: InteractiveAccess | None
    request_version: bytes = field(repr=False)
    extraction: tuple[DanteContext, Frame] | None = None
    interpretation: Pending | None = None

    def matches(self, row: Turn) -> bool:
        # Rebuild before both dispatch and publication from the locked source,
        # including the original local day for relative dates.
        if self.extraction:
            ctx, frame = self.extraction
            day = row.created_at.astimezone(ZoneInfo(ctx.effective_zone_id)).date()
            if extraction(row.question, day) != frame or self.plan.turn.text != frame.payload():
                return False
        # Keep the original request distinct from a masked or structured projection.
        return (
            row.chat_ref == self.basis.conversation
            and row.turn_ref == self.turn
            and row.request_ref == self.plan.turn.key
            and row.request_language == self.plan.language
            and self.request_version == fingerprint(row, current=True)
        )

    @property
    def turn(self) -> UUID:
        return self.plan.turn.work.work_id

    @property
    def key(self) -> UUID:
        return self.plan.turn.scope.conversation


async def authorized(db: AsyncSession, job: Job) -> bool:
    access = job.dispatch
    if (
        not gateway.enabled()
        or not access.active
        or job.plan.access != access
        or access.scope != job.plan.turn.scope
        or access.scope.account != job.owner.account_ref
        or access.work_id != job.turn
        or job.turn != job.basis.turn
        or job.basis.operation is not Operation.DIALOGUE
        or access.expires <= datetime.now(UTC)
    ):
        return False
    pending = job.interpretation
    if pending:
        if (
            not job.interactive
            or job.extraction
            or pending.ctx.principal != job.owner
            or pending.ctx.self_person_ref != job.interactive.person
            or job.plan.history
            or job.plan.admission.first != pending.digest
            or job.plan.admission.scope.purpose != pending.projection.profile.value
        ):
            return False
    elif job.extraction:
        destination = gateway.qualified(CalendarProfile.TITLE, job.plan.language)
        if (
            not destination
            or job.plan.history
            or job.plan.admission.scope.purpose != CalendarProfile.TITLE
            or job.plan.admission.first != destination.digest
        ):
            return False
    elif job.plan.admission.scope.purpose != "dialogue":
        return False
    if job.interactive is None:
        return job.extraction is None and await session_active(db, job.owner, job.idle)
    if job.extraction:
        ctx, _ = job.extraction
        if ctx.principal != job.owner or ctx.self_person_ref != job.interactive.person:
            return False
    current = await current_access(db, job.owner, job.idle, publishing=True)
    return (
        current is not None
        and current.person == job.interactive.person
        and current.account == job.interactive.account
        and current.session == job.interactive.session
        and current.sources == job.interactive.sources
        and datetime.now(UTC)
        < min(
            access.expires.astimezone(UTC),
            current.valid_until.astimezone(UTC),
            job.interactive.valid_until.astimezone(UTC),
        )
    )


async def session_active(db: AsyncSession, principal: Principal, idle: int) -> bool:
    now = datetime.now(UTC)
    return bool(
        await db.scalar(
            select(AuthSessionRow.auth_session_ref)
            .join(AccountRow, AccountRow.account_ref == AuthSessionRow.account_ref)
            .where(
                AuthSessionRow.auth_session_ref == principal.auth_session_ref,
                AuthSessionRow.account_ref == principal.account_ref,
                AuthSessionRow.revoked_at.is_(None),
                AuthSessionRow.expires_at > now,
                AuthSessionRow.last_user_activity_at > now - timedelta(seconds=idle),
                AccountRow.status_code == "active",
            )
            .with_for_update(read=True, of=AuthSessionRow)
        )
    )


async def lock_budget(db: AsyncSession) -> None:
    await db.execute(text("SELECT pg_advisory_xact_lock(126581, 203)"))


async def affordable(db: AsyncSession, extra: int) -> bool:
    """Only for inspecting the shared amount during recovery."""
    return await quota.project_margin(db, extra)


async def locked_turn(db: AsyncSession, job: Job) -> tuple[Conversation, Turn]:
    result = await db.execute(
        select(Conversation, Turn)
        .options(undefer(Turn.presentation_state))
        .execution_options(populate_existing=True)
        .join(Turn, Turn.chat_ref == Conversation.chat_ref)
        .where(
            Conversation.account_ref == job.owner.account_ref,
            Conversation.client_ref == job.key,
            Turn.turn_ref == job.turn,
        )
        .with_for_update()
    )
    c, row = result.one()
    return c, row


async def attempts(db: AsyncSession, row: Turn) -> list[Attempt]:
    return list(
        await db.scalars(
            select(Attempt)
            .where(Attempt.turn_ref == row.turn_ref)
            .order_by(Attempt.ordinal)
            .execution_options(populate_existing=True)
        )
    )


def unmetered_refusal(entry: Attempt) -> bool:
    """A proved refusal can arrive without any verifiable token counters."""
    return entry.outcome == "refused" and all(
        value is None
        for value in (
            entry.input_tokens,
            entry.output_tokens,
            entry.cached_tokens,
            entry.write_tokens,
            entry.reasoning_tokens,
        )
    )


def aggregate(row: Turn, entries: list[Attempt]) -> None:
    row.charge = sum(a.charge for a in entries)
    if not entries:
        return
    row.reserved = sum(a.reserved for a in entries)
    if all(a.input_tokens is not None for a in entries):
        row.input_tokens = sum(a.input_tokens or 0 for a in entries)
        row.output_tokens = sum(a.output_tokens or 0 for a in entries)
        row.reasoning_tokens = sum(a.reasoning_tokens or 0 for a in entries)
        row.cached_tokens = sum(a.cached_tokens or 0 for a in entries)
    else:
        row.input_tokens = row.output_tokens = row.reasoning_tokens = row.cached_tokens = None


class Ledger:
    def __init__(self, factory: Factory, job: Job):
        self.factory = factory
        self.job = job
        self.claimed: list[UUID] = []
        self.stale = False
        self._allocation: quota.Allocation | None = None
        self._completed: UUID | None = None
        telemetry = (factory.kw.get("info") or {}).get(AI_STAGE_TELEMETRY)
        self.telemetry = telemetry if isinstance(telemetry, AIStageTelemetry) else None
        self.interpretation_view: View | None = None
        self.projections: dict[UUID, Projection] = {}
        self.manifests: dict[UUID, ContextManifest] = {}

    def publication_proof(self, row: Turn, attempt: Attempt) -> AnswerProof | None:
        """Only for the verified dialogue publication. No text or model reasoning."""
        plan = self.job.plan
        if (
            row.turn_ref != self.job.turn
            or attempt.turn_ref != row.turn_ref
            or row.status != "completed"
            or not row.answer
            or self.job.interpretation
            or self.job.extraction
            or attempt.outcome != "completed"
            or not self.publishable(attempt.attempt_ref)
            or attempt.route != self.projections[attempt.attempt_ref].context.consumer_id
            or not plan.bundle.valid
        ):
            return None
        return AnswerProof(
            row.turn_ref,
            attempt.attempt_ref,
            attempt.route,
            self.job.owner.auth_session_ref,
            self.job.dispatch.expires,
            self.job.interactive,
            fingerprint(row, current=True),
            plan.stamps,
            plan.cut,
            AnswerBasis(
                bool(plan.turn.source_refs),
                plan.quoted,
                bool(plan.bundle.counter),
                plan.selection.trimmed,
            ),
        )

    def measure_transport(self) -> AbstractContextManager[None]:
        return measure(AIStage.TRANSPORT, self.telemetry)

    def publishable(self, attempt: UUID | None) -> bool:
        if (
            not attempt
            or attempt != self._completed
            or not self.claimed
            or attempt != self.claimed[-1]
        ):
            return False
        now = datetime.now(UTC)
        if now >= self.job.dispatch.expires or (
            self.job.interactive and now >= self.job.interactive.valid_until
        ):
            return False
        view = self.projections.get(attempt)
        receipt = self.manifests.get(attempt)
        return (
            view is not None
            and receipt is not None
            and view.composition == self.job.plan.composition
            and view.context.consumer_id in self.job.plan.access.allowed_routes
            and view.confirms(attempt, receipt, now)
        )

    async def claim(self, request: ProviderInvocationRequest) -> bool:
        """Only one worker can cross the dispatch boundary per ordinal."""
        # No unqualified latency guarantee: Home has an exclusive upper
        # deadline, not a reserved lower bound for provider service.
        timing = Schedule(
            min(request.deadline.astimezone(UTC), self.job.dispatch.expires.astimezone(UTC)),
            timedelta(),
            timedelta(),
            timedelta(),
        )
        started = datetime.now(UTC)
        remaining = timing.wait_seconds(started)
        if remaining <= 0:
            return False
        phase_signal(Axis.AUTHORITY, "waiting")
        # The same remaining time bounds pool, monetary lock and row acquisition.
        accepted = current = False
        try:
            with measure(AIStage.ACQUIRE, self.telemetry):
                async with asyncio.timeout(remaining):
                    accepted = await self._claim(request)
                    if accepted:
                        current = await self._handoff_current(request)
        except TimeoutError:
            phase_signal(Axis.CAPACITY, "timeout")
        except SQLAlchemyError:
            if not accepted:
                raise
            # The reservation committed, but no bytes reached the transport.
            current = False
        if accepted:
            # Commit and pool release can suspend. Revalidate the exact grant
            # after that last await, without redirecting the old payload.
            admission = self.job.plan.admission
            if (
                current
                and gateway.enabled()
                and started <= datetime.now(UTC) < min(request.deadline, self.job.dispatch.expires)
                and admission.resolve(
                    request.route_config_identity.content_sha256,
                    previous=admission.first if len(self.claimed) == 2 else None,
                )
                is not None
            ):
                phase_signal(Axis.CAPACITY, "admitted")
                phase_signal(
                    Axis.CALL,
                    "interpretation"
                    if self.job.interpretation
                    else "extraction"
                    if self.job.extraction
                    else "dialogue",
                )
                record(Signal.POSSIBLE)
                return True
            self.stale = True
            attempt = request.provider_attempt_id
            self.manifests[attempt] = self.projections[attempt].receipt(
                attempt, ExposureState.NOT_SENT, datetime.now(UTC)
            )
            record(Signal.STALE)
        record(Signal.UNDISPATCHED)
        return False

    async def _current_turn(
        self, db: AsyncSession, c: Conversation, row: Turn, deadline: datetime
    ) -> bool:
        job = self.job
        return (
            job.matches(row)
            and row.status == "running"
            and not c.deleted
            and c.head_ref == job.turn
            and deadline > datetime.now(UTC)
            and await authorized(db, job)
            and (
                job.interpretation is None
                or await job.interpretation.current(db, c, row, publish=False) is not None
            )
            and await unchanged(db, c.chat_ref, job.plan.stamps, job.plan.cut)
        )

    async def _handoff_current(self, request: ProviderInvocationRequest) -> bool:
        """Recheck the committed attempt without reserving twice or holding SQL over I/O."""
        grant = self._allocation
        if not grant or not self.claimed or self.claimed[-1] != request.provider_attempt_id:
            return False
        async with self.factory.begin() as db:
            c, row = await locked_turn(db, self.job)
            if not await self._current_turn(db, c, row, request.deadline):
                return False
            # The attempt is already charged. Only re-read its binding and the
            # two control versions, never scan or increment the usage window.
            return (
                await db.scalar(
                    select(Attempt.attempt_ref)
                    .join(Control, Control.scope == "HOME")
                    .where(
                        Attempt.attempt_ref == request.provider_attempt_id,
                        Attempt.turn_ref == row.turn_ref,
                        Attempt.invocation_ref == request.model_invocation_id,
                        Attempt.ordinal == len(self.claimed),
                        Attempt.route == request.route_config_identity.content_sha256,
                        Attempt.model == request.provider_model,
                        Attempt.outcome == "dispatching",
                        Attempt.quota_revision == grant.revision,
                        Attempt.quota_at == grant.at,
                        Attempt.tariff == grant.tariff,
                        Attempt.quota_tokens == grant.tokens,
                        Attempt.quota_ceiling == grant.ceiling,
                        func.current_setting("transaction_isolation") == "read committed",
                        Control.generation == grant.generation,
                        Control.isolated.is_(False),
                        select(func.max(Policy.revision)).scalar_subquery() == grant.revision,
                        func.statement_timestamp() >= grant.at,
                    )
                )
                is not None
            )

    async def _claim(self, request: ProviderInvocationRequest) -> bool:
        job = self.job
        if (
            not job.plan.verified()
            or request.work_id != job.turn
            or request.rendered_input != job.plan.turn.text
            or request.history != job.plan.history
            or type(request.work_revision) is not int
            or request.work_revision != job.plan.turn.work.revision
            or job.plan.admission.scope.deadline.astimezone(UTC)
            != job.plan.access.expires.astimezone(UTC)
            or job.plan.admission.task.value != job.plan.strategy
            or request.route_config_identity.content_sha256 not in job.plan.access.allowed_routes
        ):
            record(Signal.STALE)
            return False
        sent = None
        if job.interpretation:
            if (
                self.claimed
                or job.interpretation.digest != request.route_config_identity.content_sha256
            ):
                return False
            try:
                payload, sent = job.interpretation.projection.expose(
                    request.provider_attempt_id, job.interpretation.digest
                )
            except ProposalError:
                return False
            if payload != request.rendered_input or payload != job.plan.turn.text:
                return False
        async with self.factory.begin() as db:
            await lock_budget(db)
            c, row = await locked_turn(db, job)
            if not await self._current_turn(db, c, row, request.deadline):
                self.stale = True
                record(Signal.STALE)
                return False
            entries = await attempts(db, row)
            if len(entries) >= 2 or [a.attempt_ref for a in entries] != self.claimed:
                return False
            measured = job.plan.admission.dispatch(
                request,
                previous=entries[0].route if entries else None,
                spent=row.charge if entries else 0,
            )
            if measured is None or not gateway.enabled():
                return False
            profile = measured.profile
            projection = job.plan.composition.project(
                profile, measured.wire_bytes, datetime.now(UTC)
            )
            if projection is None:
                record(Signal.STALE)
                return False
            # A disputed or over-ceiling charge isolates only this composition.
            if await db.scalar(
                select(Attempt.attempt_ref)
                .where(
                    Attempt.route == profile.digest,
                    (Attempt.outcome == "conflict")
                    | select(Movement.ordinal)
                    .where(
                        Movement.attempt_ref == Attempt.attempt_ref,
                        Movement.confirmed > Attempt.reserved,
                    )
                    .exists(),
                )
                .limit(1)
            ):
                return False
            maximum = profile.maximum
            if (not entries and row.model != request.provider_model) or (
                entries and entries[0].outcome not in {"completed", "incomplete"}
            ):
                return False
            allocation = await quota.allocate(
                db, job.owner.account_ref, profile, turn=row, review=bool(entries)
            )
            if allocation is None:
                phase_signal(Axis.CAPACITY, "budget")
                return False
            if request.deadline <= datetime.now(UTC) or not gateway.enabled():
                return False
            if entries:
                row.reserved += maximum
                row.charge += maximum
            db.add(
                Attempt(
                    attempt_ref=request.provider_attempt_id,
                    turn_ref=job.turn,
                    invocation_ref=request.model_invocation_id,
                    ordinal=len(entries) + 1,
                    policy=profile.policy,
                    strategy=job.plan.strategy,
                    route=request.route_config_identity.content_sha256,
                    model=request.provider_model,
                    tariff=profile.tariff.version,
                    reserved=maximum,
                    charge=maximum,
                    outcome="dispatching",
                    created_at=allocation.at,
                    quota_at=allocation.at,
                    quota_revision=allocation.revision,
                    quota_ceiling=allocation.ceiling,
                    quota_tokens=allocation.tokens,
                )
            )
        # A committed handoff may have reached the transport even if its
        # response is lost. A refusal by a provider is not proof of no send.
        attempt = request.provider_attempt_id
        phase_signal(Axis.EXPOSURE, "reserved")
        record(Signal.REDUCED if self.job.plan.selection.trimmed else Signal.FULL)
        checkpoint(
            Checkpoint.DISPATCH,
            policy=profile.policy,
            parts=projection.volume.fragments,
            allowed_ms=max(0, int((request.deadline - datetime.now(UTC)).total_seconds() * 1000)),
            reserved_nano=maximum,
        )
        self.interpretation_view = sent
        self.projections[attempt] = projection
        self.manifests[attempt] = projection.receipt(
            attempt, ExposureState.POSSIBLE, datetime.now(UTC)
        )
        self._allocation = allocation
        self.claimed.append(attempt)
        return True

    async def settle(self, receipt: Receipt, outcome: ProviderAttemptOutcome) -> None:
        if receipt.attempt not in self.claimed:
            return
        async with self.factory.begin() as db:
            await lock_budget(db)
            _, row = await locked_turn(db, self.job)
            entries = await attempts(db, row)
            entry = next(a for a in entries if a.attempt_ref == receipt.attempt)
            if (
                entry.invocation_ref != receipt.invocation
                or entry.route != receipt.route.content_sha256
                or entry.tariff != receipt.tariff.version
                or receipt.work != self.job.turn
                or type(receipt.revision) is not int
                or receipt.revision != self.job.plan.turn.work.revision
                or entry.model != receipt.model
                or entry.reserved != nano_usd(receipt.reserved, reserve=True)
            ):
                raise ValueError("unmatched dispatch receipt")
            profile = gateway.historical_profile(
                entry.policy, entry.route, entry.model, entry.tariff
            )
            if not profile or profile.tariff != receipt.tariff or receipt.route != profile.identity:
                raise ValueError("unmatched billing profile")
            usage = receipt.usage
            denied = receipt.acceptance is ProviderAcceptanceCertainty.NOT_ACCEPTED
            measured = receipt.tariff.cost(usage) if usage else None
            if not receipt.conflict and (
                (denied and (receipt.amount != 0 or measured is not None))
                or (not denied and measured != receipt.amount)
            ):
                raise ValueError("unverified settlement")
            # A post-timeout monetary chain has its own proof identities and
            # predecessor order. A stale worker cannot overwrite or reopen it.
            if await db.scalar(
                select(Movement.ordinal).where(Movement.attempt_ref == entry.attempt_ref).limit(1)
            ):
                return
            refused = (
                outcome is ProviderAttemptOutcome.REFUSED
                and receipt.acceptance is ProviderAcceptanceCertainty.ESTABLISHED
            )
            # A later usage report can price a refusal, never convert it into output.
            pending_refusal = unmetered_refusal(entry)
            if entry.outcome not in {"dispatching", "unknown"} and not (
                pending_refusal and refused
            ):
                if receipt.amount is None and not receipt.conflict:
                    return
                same_usage = (denied and entry.outcome in {"rejected", "not_sent"}) or (
                    not denied
                    and usage is not None
                    and (
                        entry.input_tokens,
                        entry.output_tokens,
                        entry.cached_tokens,
                        entry.write_tokens,
                        entry.reasoning_tokens,
                    )
                    == (
                        usage.input_tokens,
                        usage.output_tokens,
                        usage.cached_input_tokens or 0,
                        usage.cache_write_tokens or 0,
                        usage.reasoning_tokens or 0,
                    )
                )
                held = nano_usd(receipt.held, reserve=receipt.conflict)
                if (
                    receipt.conflict
                    or not same_usage
                    or entry.charge != held
                    or (entry.outcome == "refused") != refused
                ):
                    # An ordinary duplicate can neither silently replace the
                    # original fact nor release exposure on disputed counters.
                    self._completed = None
                    entry.outcome = "conflict"
                    entry.charge = max(entry.reserved, entry.charge, held)
                    aggregate(row, entries)
                return
            if (
                ((entry.outcome == "unknown" and not refused) or pending_refusal)
                and receipt.amount is None
                and not receipt.conflict
            ):
                return
            entry.finished_at = datetime.now(UTC)
            entry.charge = nano_usd(
                receipt.held, reserve=receipt.amount is None or receipt.conflict
            )
            if receipt.conflict or entry.charge > entry.reserved:
                entry.outcome = "conflict"
            elif receipt.amount is None:
                entry.outcome = "refused" if refused else "unknown"
            elif receipt.acceptance is ProviderAcceptanceCertainty.NOT_ACCEPTED:
                # A rejection reported by the remote peer can consume quota.
                # Only the local gate knows it never handed off the payload.
                manifest = self.manifests.get(receipt.attempt)
                unsent = (
                    manifest is not None
                    and manifest.exposure_state is ExposureState.NOT_SENT
                    and manifest.work_id == receipt.work
                    and manifest.work_revision == receipt.revision
                    and entry.outcome == "dispatching"
                )
                entry.outcome = "not_sent" if unsent else "rejected"
            else:
                entry.outcome = (
                    outcome.value
                    if outcome
                    in {
                        ProviderAttemptOutcome.COMPLETED,
                        ProviderAttemptOutcome.INCOMPLETE,
                        ProviderAttemptOutcome.REFUSED,
                    }
                    else "invalid"
                )
                if usage:
                    entry.input_tokens = usage.input_tokens
                    entry.output_tokens = usage.output_tokens
                    entry.cached_tokens = usage.cached_input_tokens or 0
                    entry.reasoning_tokens = usage.reasoning_tokens or 0
                    entry.write_tokens = usage.cache_write_tokens or 0
            checkpoint(
                Checkpoint.ESTIMATE,
                policy=entry.policy,
                estimated=self.projections[receipt.attempt].volume.tokens,
                observed=usage.input_tokens
                if usage is not None and entry.outcome not in {"conflict", "unknown"}
                else None,
            )
            aggregate(row, entries)
            settled = entry.outcome
        # A receipt is evidence only once the monetary transaction commits.
        phase_signal(Axis.TERMINAL, outcome.value)
        phase_signal(Axis.ACCEPTANCE, receipt.acceptance.value)
        phase_signal(Axis.EXPOSURE, settled)
        if settled == "conflict":
            measurement = "conflict"
        elif settled in {"rejected", "not_sent"}:
            measurement = "not_accepted"
        elif usage is not None:
            measurement = "known" if receipt.amount is not None else "partial"
        else:
            measurement = "unknown"
        phase_signal(Axis.MEASUREMENT, measurement)
        if (
            not receipt.conflict
            and receipt.acceptance is ProviderAcceptanceCertainty.ESTABLISHED
            and settled not in {"conflict", "unknown"}
        ):
            if settled == "completed":
                self._completed = receipt.attempt
            record(Signal.ESTABLISHED)
            self.manifests[receipt.attempt] = self.projections[receipt.attempt].receipt(
                receipt.attempt, ExposureState.ESTABLISHED, datetime.now(UTC)
            )


@dataclass(frozen=True, slots=True, repr=False)
class AnswerBasis:
    """Context supplied to the model, never a claim about its private reasoning."""

    history: bool
    quotation: bool
    counterevidence: bool
    reduced: bool


@dataclass(frozen=True, slots=True)
class AnswerEvidence:
    # None means the original basis is unavailable, not that there were no sources.
    basis: AnswerBasis | None = None


@dataclass(frozen=True, slots=True, repr=False)
class AnswerProof:
    """Trusted, in-process output of one release. Never accept from a client or serialize."""

    turn: UUID
    attempt: UUID
    route: str
    session: UUID
    expires: datetime
    access: InteractiveAccess | None
    version: bytes
    stamps: tuple[tuple[UUID, bytes], ...]
    cut: BranchCut | None
    basis: AnswerBasis


async def explain_answer(
    db: AsyncSession, ctx: DanteContext, idle: int, turn: UUID, *, proof: AnswerProof | None = None
) -> AnswerEvidence | None:
    """Consult only the current owner's published dialogue. Never reconstruct lost manifests."""
    if isinstance(db, HistoricalPlacementSession):
        return None
    await require_interactive(db, ctx, idle)
    query = (
        select(Turn)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .where(
            Conversation.account_ref == ctx.principal.account_ref,
            ~Conversation.deleted,
            ~Conversation.archived,
            Turn.turn_ref == turn,
            Turn.status == "completed",
            Turn.answer.is_not(None),
            Turn.read_zone.is_(None),
            Turn.timeline_action.is_(None),
            select(Attempt.attempt_ref)
            .where(Attempt.turn_ref == Turn.turn_ref, Attempt.outcome == "completed")
            .exists(),
        )
        .execution_options(populate_existing=True)
        .with_for_update(read=True, of=(Conversation, Turn))
    )
    if (
        proof is None
        or proof.turn != turn
        or proof.session != ctx.principal.auth_session_ref
        or proof.expires <= datetime.now(UTC)
    ):
        # Without the original publication there is no reason to reload private text.
        visible = await db.scalar(query.with_only_columns(Turn.turn_ref))
        await require_interactive(db, ctx, idle, lock=True)
        return AnswerEvidence() if visible else None
    row = await db.scalar(query.options(undefer(Turn.presentation_state)))
    if row is None:
        return None
    latest = (
        await db.execute(
            select(Attempt.attempt_ref, Attempt.route, Attempt.outcome)
            .where(Attempt.turn_ref == turn)
            .order_by(Attempt.ordinal.desc())
            .limit(1)
            .with_for_update(read=True)
        )
    ).one_or_none()
    available = (
        latest == (proof.attempt, proof.route, "completed")
        and proof.version == fingerprint(row, current=True)
        and await unchanged(db, row.chat_ref, proof.stamps, proof.cut)
    )
    current = await require_interactive(db, ctx, idle, lock=True)
    now = datetime.now(UTC)
    if (
        not available
        or proof.expires <= now
        or (
            proof.access
            and (
                proof.access.person != current.person
                or proof.access.sources != current.sources
                or proof.access.valid_until <= now
            )
        )
    ):
        return AnswerEvidence()
    return AnswerEvidence(proof.basis)


async def recover(db: AsyncSession, owner: UUID | None = None) -> int:
    """No replay. An interrupted, unclaimed request never consumed provider credit."""
    now = datetime.now(UTC)
    stale = now - timedelta(seconds=90)
    outstanding = select(Attempt.turn_ref).where(Attempt.outcome == "dispatching")
    unclaimed = (
        Turn.request_language.is_not(None)
        & Turn.status.in_(("stopped", "deleted"))
        & (Turn.charge > 0)
        & ~select(Attempt.attempt_ref).where(Attempt.turn_ref == Turn.turn_ref).exists()
    )
    query = (
        select(Conversation, Turn)
        .options(
            load_only(Conversation.chat_ref, Conversation.revision),
            load_only(Turn.turn_ref, Turn.status, Turn.request_language),
        )
        .execution_options(populate_existing=True)
        .join(Turn, Turn.chat_ref == Conversation.chat_ref)
        .where(
            Turn.created_at < stale,
            (Turn.status == "running") | Turn.turn_ref.in_(outstanding) | unclaimed,
        )
    )
    if owner:
        query = query.where(Conversation.account_ref == owner)
    batch = (
        await db.execute(
            query.order_by(Turn.created_at, Turn.turn_ref)
            .limit(100)
            .with_for_update(skip_locked=True)
        )
    ).all()
    if not batch:
        return 0
    # Dispatch and settlement take the same turn lock. Read only the
    # billing fields for those turns, never prompts or answer bodies.
    grouped: dict[UUID, list[Attempt]] = {row.turn_ref: [] for _, row in batch}
    for entry in await db.scalars(
        select(Attempt)
        .where(Attempt.turn_ref.in_(tuple(grouped)))
        .options(
            load_only(
                Attempt.turn_ref,
                Attempt.outcome,
                Attempt.charge,
                Attempt.reserved,
                Attempt.input_tokens,
                Attempt.output_tokens,
                Attempt.reasoning_tokens,
                Attempt.cached_tokens,
            )
        )
        .execution_options(populate_existing=True)
    ):
        grouped[entry.turn_ref].append(entry)
    for c, row in batch:
        entries = grouped[row.turn_ref]
        for a in entries:
            if a.outcome == "dispatching":
                a.outcome = "unknown"
                a.finished_at = now
        if entries or row.request_language is not None:
            aggregate(row, entries)
        if row.status == "running":
            row.status = (
                "unknown"
                if row.request_language is None
                or any(a.outcome in {"unknown", "conflict"} for a in entries)
                else "failed"
            )
            row.finished_at = now
            c.revision += 1
    return len(batch)


@dataclass(slots=True)
class SweepCounts:
    """Process-local aggregate observations only. Never identify an owner or a turn."""

    probes: int = 0
    contended: int = 0
    scans: int = 0
    rows: int = 0
    failures: int = 0
    elapsed_ns: int = 0


SWEEP_COUNTS = SweepCounts()


async def recovery_sweep(factory: Factory, counts: SweepCounts) -> None:
    """Elect one overlapping scanner per database without holding an idle connection."""
    counts.probes += 1
    started = monotonic_ns()
    try:
        async with factory.begin() as db:
            if await db.scalar(text("SELECT pg_try_advisory_xact_lock(126581, 204)")) is not True:
                counts.contended += 1
                return
            size = await recover(db)
        counts.scans += 1
        counts.rows += size
    except SQLAlchemyError:
        counts.failures += 1
        raise
    finally:
        counts.elapsed_ns += monotonic_ns() - started


@asynccontextmanager
async def recovery_worker(
    factory: Factory, *, counts: SweepCounts | None = None
) -> AsyncIterator[None]:
    """Bounded, multi-worker-safe sweep independent of user traffic."""

    observations = counts if counts is not None else SWEEP_COUNTS

    async def sweep() -> None:
        while True:
            try:
                await recovery_sweep(factory, observations)
            except SQLAlchemyError:
                # DB diagnostics can contain user identifiers or SQL parameters.
                logging.getLogger(__name__).warning("chat.recovery_failed")
            await asyncio.sleep(30)

    task = asyncio.create_task(sweep(), name="chat-recovery")
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
