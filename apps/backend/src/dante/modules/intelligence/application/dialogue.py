"""Internal read-only conversation composition. Isolated synthetic sessions and request-local Home execution."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import Decimal
from time import monotonic_ns
from typing import Literal
from uuid import UUID, uuid7

from dante.modules.intelligence.application.attempts import AttemptBudget, Receipt
from dante.modules.intelligence.application.dispatch import (
    Check,
    Policy,
    Request,
    Resolution,
    Step,
    local_treatment,
)
from dante.modules.intelligence.contracts.context import (
    BasisManifest,
    RealityScope,
    RealityScopeKind,
)
from dante.modules.intelligence.contracts.effects import EffectDisposition
from dante.modules.intelligence.contracts.model_access import (
    ConversationExchange,
    ModelInvocationOutcome,
    ModelInvocationRequest,
    ModelTarget,
    ProviderAttemptOutcome,
    ProviderInvocationRequest,
)
from dante.modules.intelligence.contracts.publication import PublicationResultStatus
from dante.modules.intelligence.contracts.verification import VerificationResult, VerificationStatus
from dante.modules.intelligence.contracts.work import WorkContract
from dante.modules.intelligence.ports.model_access import (
    AdmittedModelAccessPort,
    CancellationSignal,
)

_INSTRUCTIONS = (
    "Use only this dialogue. Do not claim access to external data or completion of actions."
)
_MODES = (
    "streaming:off",
    "background:off",
    "provider_native_tools:off",
    "provider_storage:off",
    "provider_continuation:off",
)


@dataclass(frozen=True, slots=True)
class Scope:
    account: UUID
    conversation: UUID


@dataclass(frozen=True, slots=True)
class Turn:
    scope: Scope
    key: UUID
    position: int
    work: WorkContract
    text: str = field(repr=False)
    local_only: bool = False
    required_position: int | None = None
    operation: Literal["dialogue", "history_count"] = "dialogue"
    source_refs: tuple[UUID, ...] = ()
    summary_refs: tuple[UUID, ...] = ()
    history_partial: bool = False

    def __post_init__(self) -> None:
        if type(self.local_only) is not bool or self.position < 1 or not self.text.strip():
            raise ValueError("invalid turn")
        if self.required_position is not None and not 0 < self.required_position < self.position:
            raise ValueError("invalid dependency")
        if self.operation not in ("dialogue", "history_count"):
            raise ValueError("unsupported operation")


@dataclass(frozen=True, slots=True)
class Access:
    """Immutable snapshot from the server. Change epoch on any material revocation."""

    scope: Scope
    work_id: UUID
    epoch: int
    expires: datetime
    revision: int
    allowed_positions: frozenset[int]
    allowed_routes: frozenset[str]
    active: bool = True
    # Owner-supplied, revision-specific evidence references, never labels or text.
    proof_sources: frozenset[UUID] = frozenset()
    policy_revision: int = 1


@dataclass(frozen=True, slots=True)
class Limits:
    context_tokens: int
    output_tokens: int
    input_bytes: int
    turn_usd: Decimal

    def __post_init__(self) -> None:
        if (
            min(self.context_tokens, self.output_tokens, self.input_bytes) < 1
            or not self.turn_usd.is_finite()
            or self.turn_usd < 0
        ):
            raise ValueError("invalid limits")


@dataclass(frozen=True, slots=True)
class Answer:
    reason: str
    text: str | None = field(default=None, repr=False)
    invocation: UUID | None = None
    attempt: UUID | None = None
    basis: BasisManifest | None = None
    verification: VerificationResult | None = None
    timings_ns: tuple[tuple[str, int], ...] = ()
    policy_revision: str | None = None
    strategy: str | None = None
    steps: tuple[Step, ...] = ()
    effect: EffectDisposition = field(default=EffectDisposition.NO_EFFECT, init=False)

    @property
    def publication(self) -> PublicationResultStatus:
        return (
            PublicationResultStatus.PUBLISHED
            if self.text is not None
            else PublicationResultStatus.WITHHELD
        )


@dataclass(frozen=True, slots=True)
class Window:
    pairs: tuple[ConversationExchange, ...]
    tokens: int
    trimmed: bool


def project(
    turn: Turn,
    pairs: tuple[ConversationExchange, ...],
    limits: Limits,
    instructions: str = _INSTRUCTIONS,
    framing: int = 4,
) -> Window | None:
    """Bound input conservatively in UTF-8 bytes with an explicit role allowance."""
    size = len(instructions.encode()) + len(turn.text.encode())
    tokens = size + 2 * framing
    if size > limits.input_bytes or tokens + limits.output_tokens > limits.context_tokens:
        return None
    selected = []
    # The Home may require the branch root plus the most recent contiguous tail.
    # Reserve its space before packing; other callers require a full suffix.
    root = (
        pairs[0]
        if pairs
        and turn.required_position == pairs[0].position
        and turn.work.surface == "home-chat"
        else None
    )
    if root:
        extra = len(root.user.encode()) + len(root.assistant.encode())
        size += extra
        tokens += extra + 2 * framing
        if size > limits.input_bytes or tokens + limits.output_tokens > limits.context_tokens:
            return None
    for pair in reversed(pairs[1:] if root else pairs):
        extra = len(pair.user.encode()) + len(pair.assistant.encode())
        if (
            size + extra > limits.input_bytes
            or tokens + extra + 2 * framing + limits.output_tokens > limits.context_tokens
        ):
            break
        size += extra
        tokens += extra + 2 * framing
        selected.append(pair)
    if root:
        selected.append(root)
    if turn.required_position is not None and not any(
        p.position == turn.required_position for p in selected
    ):
        return None
    return Window(tuple(reversed(selected)), tokens, len(selected) < len(pairs))


@dataclass(frozen=True, slots=True, repr=False)
class _Composition:
    policy: Policy | None
    validator: Callable[[Turn, str], bool]
    template: str
    generation: str | None
    routes: tuple[str, ...]
    limits: Limits


@dataclass(slots=True)
class _Execution:
    turn: Turn
    access: Access
    composition: _Composition


@dataclass(slots=True)
class _Record(_Execution):
    result: asyncio.Future[Answer]


class Dialogue:
    """One synthetic session or one authorized Home projection with external receipts."""

    def __init__(
        self,
        runtime: AdmittedModelAccessPort,
        budget: AttemptBudget,
        limits: Limits,
        access: Callable[[Turn], Access | None],
        verify: Callable[[Turn, str], bool],
        *,
        lab_route_digest: str | None = None,
        policy: Policy | None = None,
        home_instructions: str | None = None,
        settle: Callable[[Receipt, ProviderAttemptOutcome], Awaitable[None]] | None = None,
    ) -> None:
        self.home = home_instructions is not None
        if self.home != (settle is not None) or (
            self.home
            and (not policy or not policy.options or not all(o.home_only for o in policy.options))
        ):
            raise ValueError("incomplete Home execution")
        self.instructions = home_instructions or _INSTRUCTIONS
        self.settle = settle
        self.lab_route_digest = lab_route_digest
        self.policy = policy
        self._local_positions: set[tuple[Scope, int]] = set()
        self.runtime = runtime
        self.budget = budget
        self.limits = limits
        self.access = access
        self.verify = verify
        self._records: dict[tuple[Scope, UUID], _Record] = {}
        self._history: dict[Scope, tuple[ConversationExchange, ...]] = {}
        self._busy = False

    def _composition(self, policy: Policy | None) -> _Composition:
        routes = (
            tuple(option.runtime.route_config.identity.content_sha256 for option in policy.options)
            if policy
            else (self.runtime.route_config.identity.content_sha256,)
        )
        return _Composition(
            policy, self.verify, self.instructions, self.lab_route_digest, routes, self.limits
        )

    def _current(self, record: _Execution, access: Access | None, *, replay: bool = False) -> bool:
        # A policy switch selects future work. Waiters share an already admitted
        # operation under its pinned route, still subject to current authority.
        pinned = record.composition.policy
        policy = self.policy if replay or pinned is None else pinned
        return (
            access == record.access
            and self._allowed(record.turn, access)
            and record.composition == self._composition(policy)
        )

    def _allowed(self, turn: Turn, access: Access | None) -> bool:
        return (
            access is not None
            and type(access.epoch) is int
            and type(access.policy_revision) is int
            and access.policy_revision > 0
            and type(access.proof_sources) is frozenset
            and all(isinstance(source, UUID) for source in access.proof_sources)
            and access.scope == turn.scope
            and access.work_id == turn.work.work_id
            and access.active is True
            and access.expires > datetime.now(UTC)
            and access.revision == turn.work.revision
            and turn.work.principal_binding == str(turn.scope.account)
            and turn.work.recipient == str(turn.scope.account)
            and turn.work.surface == ("home-chat" if self.home else "synthetic-chat")
            and turn.work.requested_capabilities == (turn.operation,)
        )

    async def run_projected(
        self,
        turn: Turn,
        history: tuple[ConversationExchange, ...],
        cancellation: CancellationSignal | None = None,
    ) -> Answer:
        """The caller owns serialization, admission, authorized ancestry and publication."""
        access = self.access(turn)
        if (
            not self.home
            or not self.policy
            or not access
            or not self._allowed(turn, access)
            or turn.operation != "dialogue"
            or turn.position != len(history) + 1
            or any(
                p.position != n or n not in access.allowed_positions
                for n, p in enumerate(history, 1)
            )
        ):
            return Answer("access_denied")
        return await self._route(
            self.policy,
            _Execution(turn, access, self._composition(self.policy)),
            history,
            cancellation,
            monotonic_ns(),
            turn.local_only,
        )

    async def run(self, turn: Turn, cancellation: CancellationSignal | None = None) -> Answer:
        if self.home:
            return Answer("access_denied")
        start = monotonic_ns()
        access = self.access(turn)
        if access is None or not self._allowed(turn, access):
            return Answer("access_denied", timings_ns=(("admission", monotonic_ns() - start),))
        key = (turn.scope, turn.key)
        record = self._records.get(key)
        if record:
            if record.turn != turn:
                return Answer(
                    "idempotency_conflict", timings_ns=(("admission", monotonic_ns() - start),)
                )
            replay = record.result.done()
            if not self._current(record, access, replay=replay):
                return Answer("access_changed")
            answer = await asyncio.shield(record.result)
            if not self._current(record, self.access(turn), replay=replay):
                return Answer("access_changed")
            policy = record.composition.policy
            if (
                answer.text is not None
                and turn.operation == "dialogue"
                and policy
                and policy.coverage is not None
            ):
                # The completed turn and later exchanges cannot justify their own replay.
                prior = tuple(
                    p
                    for p in self._history.get(turn.scope, ())[: turn.position - 1]
                    if p.position in record.access.allowed_positions
                )
                if answer.steps:
                    changed = policy.prerequisite(turn, prior) is not None
                else:
                    # Re-evaluate the read-only disposition, never execute a new task.
                    changed = policy.decide(turn, prior) != Resolution("native", answer.text)
                if changed:
                    return Answer("access_changed")
            return answer

        history = self._history.get(turn.scope, ())
        if turn.position != len(history) + 1:
            return Answer("position_conflict", timings_ns=(("admission", monotonic_ns() - start),))
        if self._busy:
            return Answer("saturated", timings_ns=(("admission", monotonic_ns() - start),))
        self._busy = True
        record = _Record(
            turn, access, self._composition(self.policy), asyncio.get_running_loop().create_future()
        )
        self._records[key] = record
        try:
            visible = tuple(p for p in history if p.position in access.allowed_positions)
            local = turn.local_only or any(
                (turn.scope, p.position) in self._local_positions for p in visible
            )
            if self.policy and turn.operation == "dialogue":
                result = await self._route(self.policy, record, visible, cancellation, start, local)
            else:
                result = await self._execute(
                    record,
                    visible,
                    cancellation,
                    start,
                    self.runtime,
                    self.budget,
                    self.limits,
                    self.lab_route_digest,
                    local,
                    None,
                )
            # No suspension between final checks, append and completion of the shared result.
            if result.text is not None:
                if local:
                    self._local_positions.add((turn.scope, turn.position))
                self._history[turn.scope] = (
                    *history,
                    ConversationExchange(turn.position, turn.text, result.text),
                )
            record.result.set_result(result)
            return result
        finally:
            if not record.result.done():
                record.result.set_result(Answer("interrupted"))
            self._busy = False

    async def _route(
        self,
        policy: Policy,
        record: _Execution,
        history: tuple[ConversationExchange, ...],
        cancellation: CancellationSignal | None,
        start: int,
        local: bool,
    ) -> Answer:
        turn = record.turn

        def stop() -> str | None:
            if cancellation is not None and cancellation.cancelled:
                return "cancelled"
            if datetime.now(UTC) >= turn.work.execution_deadline:
                return "expired"
            current = self.access(turn)
            if not self._current(record, current):
                return "access_changed"
            if turn.required_position is not None and not any(
                p.position == turn.required_position for p in history
            ):
                return "missing_context"
            return None

        reason = stop()
        if reason:
            return Answer(reason)
        decision = policy.decide(turn, history)
        reason = stop()
        if reason:
            return Answer(reason)
        if isinstance(decision, Resolution):
            return Answer(
                decision.reason,
                decision.text,
                policy_revision=policy.revision,
                timings_ns=(("native", monotonic_ns() - start),),
            )
        remaining = self.limits.turn_usd
        steps: list[Step] = []
        result = Answer(
            "no_eligible_route", policy_revision=policy.revision, strategy=decision.task.value
        )
        for _ in range(2):
            if any(
                r.conflict or r.amount is None for o in policy.options for r in o.budget.receipts
            ):
                return replace(result, reason="unresolved_spend", text=None)
            option = policy.select(
                decision,
                allowed=record.access.allowed_routes,
                local=local,
                remaining=remaining,
                context=self.limits.context_tokens,
                output=self.limits.output_tokens,
                previous=steps[-1].route if steps else None,
            )
            if option is None:
                break
            before = monotonic_ns()
            limits = replace(self.limits, turn_usd=remaining)
            answer = await self._execute(
                record,
                history,
                cancellation,
                before,
                option.runtime,
                option.budget,
                limits,
                option.digest,
                local,
                decision,
            )
            receipt = next((x for x in option.budget.receipts if x.attempt == answer.attempt), None)
            held = receipt.held if receipt else Decimal(0)
            steps.append(
                Step(
                    option.digest,
                    answer.invocation,
                    answer.attempt,
                    answer.reason,
                    held,
                    monotonic_ns() - before,
                )
            )
            result = replace(
                answer,
                policy_revision=policy.revision,
                strategy=decision.task.value,
                steps=tuple(steps),
            )
            if receipt is None:
                break
            if (
                receipt.conflict
                or receipt.amount is None
                or held > remaining
                or held > receipt.reserved
            ):
                return replace(result, text=None, reason="unresolved_spend")
            remaining -= held
            if answer.reason not in {"repair_required", "incomplete"} or stop():
                break
        return result

    async def _execute(
        self,
        record: _Execution,
        history: tuple[ConversationExchange, ...],
        cancellation: CancellationSignal | None,
        start: int,
        runtime: AdmittedModelAccessPort,
        budget: AttemptBudget,
        bounds: Limits,
        lab_digest: str | None,
        local: bool,
        decision: Request | None,
    ) -> Answer:
        turn = record.turn
        work = turn.work
        intervals: list[tuple[str, int]] = []
        last = start

        def mark(stage: str) -> None:
            nonlocal last
            now = monotonic_ns()
            intervals.append((stage, now - last))
            last = now

        def blocked() -> str | None:
            if cancellation is not None and cancellation.cancelled:
                return "cancelled"
            if datetime.now(UTC) >= work.execution_deadline:
                return "expired"
            current = self.access(turn)
            if not self._current(record, current):
                return "access_changed"
            # After selection a new disposition can only veto this attempt.
            # Do not publish a replacement native answer or silently change task.
            policy = record.composition.policy
            if (
                decision is not None
                and policy is not None
                and policy.prerequisite(turn, history) is not None
            ):
                return "access_changed"
            return None

        mark("admission")
        reason = blocked()
        if reason:
            return Answer(reason, timings_ns=tuple(intervals))
        if turn.operation == "history_count":
            return Answer("native", str(len(history)), timings_ns=tuple(intervals))

        snapshot = runtime.route_config
        if snapshot.identity.content_sha256 not in record.access.allowed_routes:
            return Answer("route_denied", timings_ns=tuple(intervals))
        route = next(
            (
                r
                for r in snapshot.document.target_routes
                if r.target_ref == ModelTarget.GENERAL_REASONING.value
            ),
            None,
        )
        binding = next(
            (
                b
                for b in snapshot.document.provider_binding_definitions
                if route and b.ref == route.champion_binding_ref
            ),
            None,
        )
        lab = lab_digest == snapshot.identity.content_sha256
        profiles = (
            {"openai-home"}
            if self.home
            else {"llama.cpp", "openai-mock", "openai-lab"}
            if lab
            else {"synthetic"}
        )
        if (
            binding is None
            or binding.provider not in profiles
            or ("home-uat-only" if self.home else "synthetic-only") not in binding.security_profiles
            or (local and not local_treatment(binding))
        ):
            return Answer("no_eligible_route", timings_ns=tuple(intervals))
        harness = next(
            h
            for h in snapshot.document.harness_definitions
            if route and h.ref == route.harness_profile_ref
        )
        limits = replace(bounds, output_tokens=min(bounds.output_tokens, harness.max_output_tokens))
        window = project(turn, history, limits, self.instructions, 32 if self.home else 4)
        mark("context")
        if window is None or (self.home and window.pairs != history):
            return Answer("missing_context", timings_ns=tuple(intervals))
        basis = BasisManifest(
            uuid7(),
            work.work_id,
            work.revision,
            (),
            (
                "prompt:v1",
                "selection:branch-v2" if self.home else "selection:suffix-v1",
                *(f"source:{ref}" for ref in turn.source_refs),
                *(f"extract:{ref}" for ref in turn.summary_refs),
                "projection:utf8-v1" if lab or self.home else "tokenizer:synthetic-v1",
                f"epoch:{record.access.epoch}",
                f"position:{turn.position}",
                f"route:{snapshot.identity.content_sha256}",
                *(f"pair:{p.position}" for p in window.pairs),
            ),
            RealityScope(RealityScopeKind.OPEN_WORLD_ASSERTION)
            if self.home
            else RealityScope(RealityScopeKind.SCENARIO, scenario_ref="synthetic-dialogue"),
            datetime.now(UTC),
            "one-authorized-window",
            "same-epoch-and-revision",
            ("window_trimmed",) if window.trimmed or turn.history_partial else (),
        )
        invocation = ModelInvocationRequest(
            uuid7(),
            work.work_id,
            work.revision,
            ModelTarget.GENERAL_REASONING,
            work.purpose,
            turn.text,
            work.execution_deadline,
            limits.output_tokens,
            instructions=self.instructions,
            history=window.pairs,
            required_route_config_identity=snapshot.identity,
            required_capabilities=("text", "dialogue"),
            required_feature_modes=_MODES,
            security_basis_refs=(f"basis:{basis.basis_id}",),
        )
        answer = Answer("withheld", invocation=invocation.model_invocation_id, basis=basis)
        attempt: UUID | None = None

        def admit(request: ProviderInvocationRequest) -> str | None:
            nonlocal attempt
            error = blocked()
            if error is None and (
                request.route_config_identity != snapshot.identity
                or request.provider_binding_ref != binding.ref
                or request.provider_model != binding.model
                or request.model_invocation_id != invocation.model_invocation_id
                or request.work_id != work.work_id
                or request.work_revision != work.revision
                or request.history != window.pairs
                or request.rendered_input != turn.text
                or request.rendered_instructions != self.instructions
                or request.max_output_tokens > limits.output_tokens
            ):
                error = "projection_mismatch"
            if error is None:
                # The UTF-8 projection omits provider framing. Reserve the entire
                # admitted input envelope for a live, fixed synthetic fixture.
                inputs = (
                    limits.context_tokens
                    if binding.provider in {"openai-lab", "openai-home"}
                    else window.tokens
                )
                error = budget.admit(request, inputs, limits.turn_usd)
            mark("dispatch_admission")
            if error is None:
                attempt = request.provider_attempt_id
            return error

        result = await runtime.invoke(invocation, cancellation, admit=admit)
        mark("model" if attempt else "preflight")
        answer = replace(answer, attempt=attempt, timings_ns=tuple(intervals))
        if attempt is None:
            return replace(answer, reason=result.error_code or "not_dispatched")
        if len(result.attempts) != 1 or result.attempts[0].provider_attempt_id != attempt:
            return replace(answer, reason="unmatched_attempt")
        receipt = budget.reconcile(attempt, result.attempts[0].acceptance, result.usage)
        if self.settle:
            await self.settle(receipt, result.attempts[0].outcome)
        if receipt.conflict:
            return replace(answer, reason="usage_conflict")
        if self.home and (
            receipt.amount is None
            or (result.usage.output_tokens or 0) > invocation.max_output_tokens
            or (result.usage.input_tokens or 0) + invocation.max_output_tokens
            > limits.context_tokens
        ):
            return replace(answer, reason="usage_invalid")
        # A truncated answer can trigger another dispatch. Recheck even without
        # output, after settlement so a lost prerequisite cannot erase spend.
        reason = blocked()
        if reason:
            return replace(answer, reason=reason)
        if result.outcome is not ModelInvocationOutcome.COMPLETED or not result.output_text:
            return replace(answer, reason=result.outcome.value)
        text = result.output_text
        valid = (
            (
                (
                    result.usage.output_tokens is not None
                    and result.usage.output_tokens <= invocation.max_output_tokens
                    and result.usage.input_tokens is not None
                    and result.usage.input_tokens + invocation.max_output_tokens
                    <= limits.context_tokens
                )
                if lab or self.home
                else len(text.encode()) <= invocation.max_output_tokens
            )
            and result.structured_output_json is None
            and self.verify(turn, text)
        )
        check = decision.check(text) if valid and decision else Check.ACCEPT
        valid = valid and check is Check.ACCEPT
        verification = VerificationResult(
            uuid7(),
            work.work_id,
            work.revision,
            f"answer:{invocation.model_invocation_id}",
            basis.basis_id,
            VerificationStatus.VERIFIED if valid else VerificationStatus.REJECTED,
            datetime.now(UTC),
            evidence_refs=(
                "home-dialogue:v1"
                if self.home
                else "laboratory-oracle:v1"
                if lab
                else "synthetic-oracle:v1",
            ),
        )
        reason = blocked() or (
            None if valid else "repair_required" if check is Check.REPAIR else "verification_failed"
        )
        mark("verification_publication")
        return replace(
            answer,
            reason=reason or "published",
            text=None if reason else text,
            verification=verification,
            timings_ns=tuple(intervals),
        )
