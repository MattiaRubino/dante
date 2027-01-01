"""One possible exposure per command. Poll and callback converge on the same row."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Literal, Protocol, Self, runtime_checkable
from uuid import UUID, uuid5, uuid7

from pydantic import (
    AwareDatetime,
    Field,
    PositiveInt,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from dante.modules.intelligence.application.connector_boundary import (
    MissingCapabilityError,
    NeedsReconnectError,
    NotPermittedError,
)
from dante.modules.intelligence.application.delegation import DelegationDeniedError
from dante.modules.intelligence.contracts.connector import (
    Attempt,
    CancelAttempt,
    CancelReceipt,
    CancelRequest,
    Change,
    Command,
    Creation,
    CreationAttempt,
    Grant,
    Profile,
    Proof,
    Record,
    UnknownStatus,
    Window,
)
from dante.modules.intelligence.ports.connector import (
    CancellationAdapter,
    CreationAdapter,
    PermanentFormatError,
    StatusDeferredError,
)
from dante.modules.watches.authority import Fence, WorkError, current_at

from . import delegation
from .journal import Hub, Transaction, decode, guard_busy_sources
from .mirror import Mirror, load_mirror, save_mirror, source_mirror


def _private_patch(hub: Hub, tx: Transaction) -> Profile:
    # Single-object concurrency control does not preclude notifying attendees.
    return hub.outbound("patch", tx.at, "if_match", "single_object", "no_invitations")


class VerificationBasis(Record):
    """Local only. The adapter receives the attempt, never this snapshot."""

    sync: Profile
    status: Profile

    @classmethod
    def capture(cls, tx: Transaction, hub: Hub) -> VerificationBasis:
        return cls(
            sync=hub.outbound("sync", tx.at, "checkpoint", "predecessor", "correlation"),
            status=hub.outbound("status", tx.at, "operation_proof"),
        )


@runtime_checkable
class LifecyclePolicy(Protocol):
    def approved_operation(
        self, fence: Fence, grant: Grant, command: Creation | CancelRequest
    ) -> UUID | None: ...


class Cancellation(Record):
    attempt: CancelAttempt
    received: bool = False


class CheckWindow(Record):
    """Original operation-specific read allowance, independent of write authority."""

    deadline: AwareDatetime
    maximum: PositiveInt

    @classmethod
    def capture(cls, started: datetime, profile: Profile) -> Self:
        return cls(
            deadline=started + timedelta(seconds=profile.lifetime_seconds),
            maximum=profile.max_checks,
        )


class Effect(Record):
    format: Literal[1] = 1
    attempt: Attempt | CreationAttempt
    mandate: UUID | None = Field(default=None, exclude_if=lambda value: value is None)
    cancellation: Cancellation | None = Field(default=None, exclude_if=lambda value: value is None)
    # Earlier receipts remain readable, but cannot prove today's route.
    verification: VerificationBasis | None = None
    state: Literal["possible", "accepted", "applied", "conflict", "rejected"] = "possible"
    operation: UUID | None = None
    revision: UUID | None = None
    observed: Window | None = None
    delivered: bool | None = None
    delivery_disputed: bool = Field(default=False, exclude_if=lambda value: not value)
    group_error: bool = Field(default=False, exclude_if=lambda value: not value)
    checks: int = Field(default=0, ge=0)
    window: CheckWindow | None = Field(default=None, exclude_if=lambda value: value is None)
    checking: bool = Field(default=False, exclude_if=lambda value: not value)
    retry_at: AwareDatetime | None = Field(default=None, exclude_if=lambda value: value is None)
    quarantined: bool = False
    format_failure: Literal["patch", "status", "create"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    stopped: bool = False
    not_sent: bool = Field(default=False, exclude_if=lambda value: not value)

    @model_validator(mode="after")
    def check_attempt_scope(self) -> Self:
        original = self.attempt
        if self.compound and "no_invitations" in original.profile.guarantees:
            raise ValueError("inconsistent_consequences")
        if self.delivered is not None or self.delivery_disputed or self.group_error:
            if (
                not self.compound
                or not self.operation
                or self.state not in {"applied", "rejected", "conflict"}
            ):
                raise ValueError("invalid_group_evidence")
            if (self.delivered is not None or self.delivery_disputed) and (
                self.state != "applied"
                or not self.revision
                or (self.delivery_disputed and self.delivered is not None)
            ):
                raise ValueError("invalid_delivery_evidence")
        if self.window and (
            self.window.deadline <= original.started or self.checks > self.window.maximum
        ):
            raise ValueError("invalid_verification_limit")
        if (self.checking or self.retry_at is not None) and (
            self.checks == 0
            or self.window is None
            or self.resolved
            or self.quarantined
            or (self.checking and self.retry_at is not None)
        ):
            raise ValueError("invalid_verification_state")
        if self.not_sent and (
            not self.stopped
            or self.state != "rejected"
            or self.operation is not None
            or self.mandate is None
        ):
            raise ValueError("invalid_local_refusal")
        expected = "create" if isinstance(original, CreationAttempt) else "patch"
        if original.profile.verb != expected:
            raise ValueError("invalid_attempt_profile")
        if self.cancellation is not None:
            a = self.cancellation.attempt
            c = a.command
            if (
                not self.stopped
                or a.profile.verb != "cancel"
                or a.grant != original.grant
                or a.admission == original.admission
                or a.correlation == original.correlation
                or (a.profile.recipient, a.profile.purpose)
                != (original.profile.recipient, original.profile.purpose)
                or c.original != original.command.ref
                or c.target != original.command.target
                or c.operation != self.operation
                or c.ref != uuid5(c.original, f"cancel/v1:{c.operation}")
            ):
                raise ValueError("invalid_cancellation_scope")
        return self

    @property
    def compound(self) -> bool:
        return isinstance(self.attempt, Attempt) and self.attempt.command.invitation

    @property
    def resolved(self) -> bool:
        """Resolution of the write only. Never infer receipt by a person."""
        return not self.quarantined and self.state in {"applied", "conflict", "rejected"}

    @property
    def wait_exceeds_window(self) -> bool:
        return (
            self.retry_at is not None
            and self.window is not None
            and (self.retry_at >= self.window.deadline or self.checks >= self.window.maximum)
        )

    def require_exposure(self, proof: Proof | UnknownStatus) -> None:
        a = self.attempt
        if (proof.target, proof.command, proof.correlation) != (
            a.command.target,
            a.command.ref,
            a.correlation,
        ):
            raise WorkError("uncorrelated")
        if self.not_sent:
            raise WorkError("no_exposure")

    def merge(self, proof: Proof) -> Effect:
        self.require_exposure(proof)
        if self.quarantined:
            # Only a malformed response can be superseded by a terminal
            # callback. Contradictory terminal proofs stay quarantined.
            if (
                self.format_failure is not None
                and self.state in {"possible", "accepted"}
                and proof.result in {"applied", "rejected", "conflict"}
                and (self.operation is None or self.operation == proof.operation)
                and (self.compound or (proof.delivered is None and not proof.group_error))
            ):
                return self.model_copy(update={"quarantined": False}).merge(proof)
            return self
        if (self.operation is not None and proof.operation != self.operation) or (
            not self.compound and (proof.delivered is not None or proof.group_error)
        ):
            return self.model_copy(update={"quarantined": True})
        if proof.result == "observed":
            # An observation is neither causal proof nor an operation identifier.
            return self.model_copy(update={"observed": proof.observed})
        if proof.result == "accepted" and self.resolved:
            return self
        if self.resolved and (self.state, self.revision) != (proof.result, proof.revision):
            return self.model_copy(update={"quarantined": True})
        # A dispute about delivery cannot undo a separately proven write.
        # Neither an older callback nor a missing field can clear the dispute.
        disputed = self.delivery_disputed or (
            self.delivered is not None
            and proof.delivered is not None
            and proof.delivered != self.delivered
        )
        delivered = self.delivered if proof.delivered is None else proof.delivered
        return self.model_copy(
            update={
                "state": proof.result,
                "operation": proof.operation,
                "revision": proof.revision,
                "delivered": None if disputed else delivered,
                "delivery_disputed": disputed,
                "group_error": self.group_error or proof.group_error,
            }
        )


class TechnicalEvidence(Record):
    """Ephemeral evidence of one verified route, never an action grant."""

    command: UUID
    connection_generation: int
    profile_version: int
    protocol: int
    translator: int
    revision: UUID


def _verified(tx: Transaction, hub: Hub, effect: Effect, key: UUID) -> TechnicalEvidence | None:
    attempt = effect.attempt
    if (
        not isinstance(attempt, Attempt)
        or effect.compound
        or not effect.resolved
        or effect.state != "applied"
        or not effect.revision
        or not effect.operation
        or attempt.grant != hub.grant.ref
        or attempt.command.target.scope != hub.scope
        or attempt.command.ref != key
        or tx.at < attempt.started
        or tx.at >= attempt.deduplicate_until
    ):
        return None
    try:
        profile = _private_patch(hub, tx)
        verification = VerificationBasis.capture(tx, hub)
    except NotPermittedError, MissingCapabilityError, NeedsReconnectError:
        return None
    if (
        profile != attempt.profile
        or effect.verification != verification
        or tx.at >= attempt.started + timedelta(seconds=verification.status.lifetime_seconds)
    ):
        return None
    return TechnicalEvidence(
        command=key,
        connection_generation=hub.scope.link.generation,
        profile_version=profile.version,
        protocol=profile.protocol,
        translator=profile.translator,
        revision=effect.revision,
    )


async def verified_path(hub: Hub, key: UUID) -> TechnicalEvidence | None:
    """Reconstruct only from the authenticated service journal at the current cut."""
    evidence: TechnicalEvidence | None = None
    async with hub.transaction("status") as tx:
        effect = await _load(tx, hub, key)
        # Keep the causal evidence for echo suppression, but do not promote
        # a stopped operation as a verified path for subsequent work.
        if effect.stopped or _verified(tx, hub, effect, key) is None:
            return None

        def release(at: datetime) -> None:
            nonlocal evidence
            if at >= tx.at:
                evidence = _verified(replace(tx, at=at), hub, effect, key)

        tx.protect(release)
    return evidence


async def correlated(tx: Transaction, change: Change, hub: Hub) -> bool:
    if change.command is None:
        return False
    row = await tx.get("EFFECT", change.command)
    if row is None:
        return False
    effect = decode(row, Effect)
    a = effect.attempt
    key = change.command
    if (
        a.correlation != change.correlation
        or a.command.target != change.target
        or effect.revision != change.revision
        or change.slot != a.command.desired
        or _verified(tx, hub, effect, key) is None
    ):
        return False

    def protect(at: datetime) -> None:
        if at < tx.at or _verified(replace(tx, at=at), hub, effect, key) is None:
            raise WorkError("stale_attribution")

    tx.protect(protect)
    return True


async def _load(tx: Transaction, hub: Hub, key: UUID, *, control: bool = False) -> Effect:
    row = await tx.get("EFFECT", key)
    if row is None:
        raise WorkError("missing_attempt")
    effect = _bound(hub, key, decode(row, Effect))
    if effect.compound and not control:

        def require_receipts(at: datetime) -> None:
            hub.resolve("status", at, "operation_proof", "compound_receipts")

        require_receipts(tx.at)
        tx.protect(require_receipts)
    return effect


def _bound(hub: Hub, key: UUID, effect: Effect) -> Effect:
    a = effect.attempt
    if (a.grant, a.command.target.scope, a.command.ref, a.profile.recipient, a.profile.purpose) != (
        hub.grant.ref,
        hub.scope,
        key,
        hub.grant.recipient,
        hub.grant.purpose,
    ):
        raise WorkError("stale_attempt")
    return effect


async def inspect_effect(hub: Hub, key: UUID) -> Effect:
    async with hub.transaction("status") as tx:
        return await _load(tx, hub, key)


Delivery = Literal["not_requested", "unknown", "delivered", "not_delivered", "disputed"]


class Consequences(Record):
    """Owner projection only. No operation identifier, times, invitees or authority to retry."""

    write: Literal["possible", "accepted", "applied", "conflict", "rejected", "unverified"]
    delivery: Delivery
    group_error: bool
    observation_matched: bool | None
    stopped: bool


async def consequences(hub: Hub, key: UUID) -> Consequences:
    """Read the recorded observation, not a fresh calendar or an acknowledgment by a person."""
    async with hub.transaction("status") as tx:
        hub.resolve("status", tx.at, "operation_proof")
        effect = await _load(tx, hub, key)
        verified = (
            not effect.quarantined
            and (effect.state == "possible" or effect.not_sent or effect.operation is not None)
            and ((effect.state == "applied") == (effect.revision is not None))
        )
        delivery: Delivery
        if not effect.compound:
            delivery = "not_requested"
        elif not verified:
            delivery = "unknown"
        elif effect.delivery_disputed:
            delivery = "disputed"
        elif effect.delivered is None:
            delivery = "unknown"
        else:
            delivery = "delivered" if effect.delivered else "not_delivered"
        return Consequences(
            write=effect.state if verified else "unverified",
            delivery=delivery,
            group_error=effect.group_error,
            observation_matched=(
                effect.observed == effect.attempt.command.desired
                if verified and effect.observed is not None
                else None
            ),
            stopped=effect.stopped,
        )


@runtime_checkable
class StopPolicy(Protocol):
    def can_stop(self, fence: Fence, grant: Grant, key: UUID) -> bool:
        """Local control of one command, independent of status and remote cancellation."""
        ...


async def stop(hub: Hub, key: UUID) -> None:
    def require_control(at: datetime) -> None:
        if (
            at >= hub.fence.valid_until
            or hub.fence.owner.key != hub.grant.owner
            or not isinstance(hub.policy, StopPolicy)
            or hub.policy.can_stop(hub.fence, hub.grant, key) is not True
        ):
            raise NotPermittedError("control_required")

    async with hub.transaction(None) as tx:
        require_control(tx.at)
        tx.protect(require_control)
        effect = await _load(tx, hub, key, control=True)
        if not effect.stopped:
            tx.save(
                await tx.get("EFFECT", key),
                "EFFECT",
                key,
                effect.model_copy(update={"stopped": True}),
            )


_callback: TypeAdapter[Proof | UnknownStatus] = TypeAdapter(Proof | UnknownStatus)


async def receive(
    hub: Hub, proof: Proof | UnknownStatus | dict[str, object], *, expected: UUID | None = None
) -> Effect:
    """Accept normalized callbacks only. Authenticate before touching the attempt."""
    callback = _callback.validate_python(proof, strict=True)
    return await _receive(hub, callback, expected, callback=True)


async def _receive(
    hub: Hub,
    proof: Proof | UnknownStatus,
    expected: UUID | None,
    *,
    check: int | None = None,
    callback: bool = False,
) -> Effect:
    try:
        return await _record_proof(hub, proof, expected, check=check, callback=callback)
    except WorkError as exc:
        if exc.args not in {("stale_generation",), ("unproven_history",)}:
            raise
        # The worker may have lost its lease during I/O. Only the current
        # authority may reconcile the evidence. Never give it to the old caller.
        old = hub.fence
        current = hub.policy.current(old.owner, old.epoch)
        if (
            current is not None
            and current.generation > old.generation
            and (current.history, current.owner, current.epoch, current.version)
            == (old.history, old.owner, old.epoch, old.version)
        ):
            await _record_proof(
                replace(hub, fence=current),
                proof,
                expected,
                late=True,
                check=check,
                callback=callback,
            )
        raise


async def _record_proof(
    hub: Hub,
    proof: Proof | UnknownStatus,
    expected: UUID | None,
    *,
    late: bool = False,
    check: int | None = None,
    callback: bool,
) -> Effect:
    if hub.adapter.authentic(proof) is not True or (
        expected is not None and expected != proof.command
    ):
        raise WorkError("invalid_proof")
    async with hub.transaction("status") as tx:
        hub.resolve("status", tx.at, "operation_proof")
        if callback:
            hub.protect_callback(tx, "status")
        prior = await _load(tx, hub, proof.command)

        def require_producer(_: datetime) -> None:
            if hub.adapter.authentic(proof) is not True:
                raise WorkError("invalid_proof")

        tx.protect(require_producer)
        if isinstance(proof, UnknownStatus):
            prior.require_exposure(proof)
            if prior.operation is not None and prior.operation != proof.operation:
                raise WorkError("uncorrelated")
            return await _isolate(tx, prior, "status")
        result = prior.merge(proof)
        if result.resolved or result.quarantined or (check is not None and prior.checks == check):
            result = result.model_copy(update={"checking": False, "retry_at": None})
        # Historical success survives a profile change. A later rollback
        # must not turn it into evidence for a different verification route.
        if (
            not prior.resolved
            and result.resolved
            and result.state == "applied"
            and (late or _verified(tx, hub, result, proof.command) is None)
        ):
            result = result.model_copy(update={"verification": None})
        if result != prior:
            if prior.mandate and not prior.resolved and result.resolved:
                await delegation.reconcile(
                    tx,
                    prior.mandate,
                    proof.command,
                    proof.correlation,
                    applied=result.state == "applied",
                )
            if result.quarantined or (
                result.state in {"applied", "conflict"}
                and (result.state != prior.state or result.observed != prior.observed)
            ):
                mirror = await load_mirror(hub, tx)
                if mirror.view:
                    await save_mirror(tx, mirror.model_copy(update={"signal": mirror.signal + 1}))
            tx.save(await tx.get("EFFECT", proof.command), "EFFECT", proof.command, result)
        return result


async def _format_failure(
    hub: Hub, attempt: Attempt | CreationAttempt, phase: Literal["patch", "status", "create"]
) -> Effect:
    """Isolate an undecodable response, preserving any racing terminal evidence."""
    key = attempt.command.ref
    async with hub.transaction("status") as tx:
        prior = await _load(tx, hub, key)
        if prior.attempt != attempt:
            raise WorkError("stale_attempt")
        return await _isolate(tx, prior, phase)


async def _isolate(
    tx: Transaction, prior: Effect, phase: Literal["patch", "status", "create"]
) -> Effect:
    key = prior.attempt.command.ref
    if prior.resolved or prior.quarantined:
        return prior
    result = prior.model_copy(
        update={
            "quarantined": True,
            "format_failure": phase,
            "verification": None,
            "checking": False,
            "retry_at": None,
        }
    )
    tx.save(await tx.get("EFFECT", key), "EFFECT", key, result)
    return result


def _window(hub: Hub, effect: Effect, profile: Profile) -> CheckWindow:
    original = effect.window
    if original is None:
        # A legacy write profile cannot establish a status allowance.
        if effect.verification is None:
            raise WorkError("verification_limit")
        original = CheckWindow.capture(effect.attempt.started, effect.verification.status)
    live = CheckWindow.capture(effect.attempt.started, profile)
    return CheckWindow(
        deadline=min(original.deadline, live.deadline, hub.grant.expires),
        # A reduced allowance cannot erase checks already spent.
        maximum=max(effect.checks, min(original.maximum, live.maximum)),
    )


async def _unanswered(hub: Hub, pending: Effect, retry_at: datetime | None) -> Effect:
    """Only the admitted check can report delay. A racing callback takes precedence."""
    key = pending.attempt.command.ref
    async with hub.transaction("status") as tx:
        prior = await _load(tx, hub, key)
        if prior.attempt != pending.attempt:
            raise WorkError("stale_attempt")
        if not prior.checking or prior.checks != pending.checks:
            return prior
        result = prior.model_copy(update={"checking": False, "retry_at": retry_at})
        tx.save(await tx.get("EFFECT", key), "EFFECT", key, result)
        return result


async def poll(hub: Hub, key: UUID) -> Effect:
    """One explicit, serialized status read. No command replay or automatic retry."""
    clock = asyncio.get_running_loop().time
    started = clock()
    async with hub.transaction("status") as tx:
        profile = hub.resolve("status", tx.at, "operation_proof")
        effect = await _load(tx, hub, key)
        # A historical group is receipt-only, even for an accepted operation.
        if effect.compound or effect.resolved or effect.quarantined:
            return effect
        window = _window(hub, effect, profile)
        if not effect.attempt.started <= tx.at < window.deadline:
            raise WorkError("verification_limit")
        if effect.checking or (effect.retry_at is not None and tx.at < effect.retry_at):
            if effect.window != window:
                effect = effect.model_copy(update={"window": window})
                tx.save(await tx.get("EFFECT", key), "EFFECT", key, effect)
            return effect
        if effect.checks >= window.maximum:
            raise WorkError("verification_limit")

        def protect(at: datetime) -> None:
            if (
                not tx.at <= at < window.deadline
                or hub.resolve("status", at, "operation_proof") != profile
            ):
                raise WorkError("verification_limit")

        tx.protect(protect)
        pending = effect.model_copy(
            update={
                "window": window,
                "checking": True,
                "checks": effect.checks + 1,
                "retry_at": None,
            }
        )
        tx.save(await tx.get("EFFECT", key), "EFFECT", key, pending)
        # A monotonic guard may shorten the database allowance, never extend it.
        cutoff = started + (min(window.deadline, hub.fence.valid_until) - tx.at).total_seconds()
        verify = hub.dispatch_guard(tx, profile)
    if clock() >= cutoff:
        return await _unanswered(hub, pending, window.deadline)
    verify()
    try:
        proof = Proof.model_validate(
            await hub.adapter.status(effect.attempt.correlation, effect.operation)
        )
    except StatusDeferredError as delay:
        return await _unanswered(hub, pending, delay.retry_at)
    except PermanentFormatError, ValidationError:
        return await _format_failure(hub, effect.attempt, "status")
    except TimeoutError, ConnectionError:
        return await _unanswered(hub, pending, None)
    return await _receive(hub, proof, key, check=pending.checks)


class Comparison(Record):
    approved: Command
    before: Window
    revision: UUID
    now: Window | None


async def compare_conflict(hub: Hub, key: UUID) -> Comparison | None:
    """Compare only after a new terminal synchronization. Never silently rebase consent."""
    async with hub.transaction("sync") as tx:
        hub.resolve("status", tx.at, "operation_proof")
        effect = await _load(tx, hub, key)
        if (
            effect.state != "conflict"
            or effect.quarantined
            or not isinstance(effect.attempt, Attempt)
        ):
            raise WorkError("no_conflict")
        mirror = await source_mirror(hub, tx)
        if mirror.due(tx.at) or not mirror.view:
            return None
        tx.protect(mirror.require_fresh)
        command = effect.attempt.command
        for item in mirror.view.items:
            if item.target == command.target and item.revision != command.basis:
                return Comparison(
                    approved=command,
                    before=effect.attempt.before,
                    revision=item.revision,
                    now=item.slot,
                )
        return None


async def _basis(hub: Hub, tx: Transaction, command: Command) -> tuple[Mirror, Window]:
    mirror = await source_mirror(hub, tx)
    if mirror.view and not mirror.due(tx.at):
        for item in mirror.view.items:
            if item.target == command.target and item.revision == command.basis and item.slot:
                return mirror, item.slot
    raise WorkError("reread_required")


def check_patch_scope(hub: Hub, command: Command) -> None:
    if command.invitation or command.replace_all:
        raise MissingCapabilityError("unprotected_consequence")
    window = hub.scope.window
    if (
        command.target.scope != hub.scope
        or command.desired.start < window.start
        or command.desired.end > window.end
    ):
        raise NotPermittedError("wrong_scope")


async def review_private_patch(hub: Hub, command: Command) -> Command:
    """Never offer a method before checking all consequences. Does not confer authority."""
    command = Command.model_validate(command)
    check_patch_scope(hub, command)
    if command.require_free:
        raise MissingCapabilityError("unprotected_consequence")
    async with hub.transaction("patch") as tx:
        profile = _private_patch(hub, tx)
        verification = VerificationBasis.capture(tx, hub)
        if tx.at >= command.expires:
            raise NotPermittedError("expired_command")
        if await tx.get("EFFECT", command.ref):
            raise WorkError("already_admitted")
        mirror, _ = await _basis(hub, tx, command)
        tx.protect(lambda at: _check_review(hub, tx, at, command, mirror, profile, verification))
        return command


def _check_review(
    hub: Hub,
    tx: Transaction,
    at: datetime,
    command: Command,
    mirror: Mirror,
    profile: Profile,
    verification: VerificationBasis,
) -> None:
    current = replace(tx, at=at)
    if (
        at >= command.expires
        or mirror.due(at)
        or _private_patch(hub, current) != profile
        or VerificationBasis.capture(current, hub) != verification
    ):
        raise NotPermittedError("stale_review")


def _live_patch(
    hub: Hub,
    tx: Transaction,
    at: datetime,
    attempt: Attempt,
    mirror: Mirror,
    verification: VerificationBasis,
) -> None:
    _check_review(hub, tx, at, attempt.command, mirror, attempt.profile, verification)
    if (
        at < attempt.started
        or at >= attempt.deduplicate_until
        or _approval(hub, attempt.command) != attempt.admission
    ):
        raise NotPermittedError("stopped")


def _unexposed(pending: Effect, original: Effect, at: datetime) -> None:
    # Even a poll or callback that left the state "possible" has altered the
    # evidence. Only the exact pristine journal entry can authorize the first send.
    if (
        pending != original
        or not original.attempt.started <= at < original.attempt.deduplicate_until
    ):
        raise NotPermittedError("stopped")


@asynccontextmanager
async def _before_send(hub: Hub, original: Effect) -> AsyncIterator[Transaction]:
    """Only this execution knows it has not yet invoked the adapter.

    Never infer that fact on restart. A lost commit, cancellation, or even
    a racing observation requires conservative reconciliation instead.
    """
    attempt = original.attempt
    command = attempt.command
    try:
        async with hub.transaction(attempt.profile.verb) as tx:
            _unexposed(await _load(tx, hub, command.ref), original, tx.at)
            await delegation.reserve(hub, tx, command, attempt.correlation, initial=False)
            yield tx
            verify = hub.dispatch_guard(tx, attempt.profile)
        verify()
    except (
        NotPermittedError,
        MissingCapabilityError,
        NeedsReconnectError,
        DelegationDeniedError,
        WorkError,
    ):
        if original.mandate is not None:
            async with hub.transaction(None) as local:
                current = await _load(local, hub, command.ref)
                if current.model_copy(update={"stopped": False}) == original:
                    await delegation.reconcile(
                        local, original.mandate, command.ref, attempt.correlation, applied=False
                    )
                    refused = current.model_copy(
                        update={"stopped": True, "not_sent": True, "state": "rejected"}
                    )
                    local.save(
                        await local.get("EFFECT", command.ref), "EFFECT", command.ref, refused
                    )
        raise


async def submit(hub: Hub, command: Command | Creation) -> Effect:
    """Recover an existing decision with read authority, or admit once under the same lock."""
    if isinstance(command, Command):
        return await _dispatch(hub, command, recover=True)
    return await _create(hub, command, recover=True)


async def _previous(
    hub: Hub, tx: Transaction, command: Command | Creation, recover: bool
) -> Effect | None:
    row = await tx.get("EFFECT", command.ref)
    if row is None:
        return None
    if not recover:
        raise WorkError("already_admitted")
    prior = _bound(hub, command.ref, decode(row, Effect))
    if prior.attempt.command != command:
        raise WorkError("command_conflict")
    return prior


async def dispatch(hub: Hub, command: Command) -> Effect:
    """Low-level admission only. A second admission is always an error."""
    return await _dispatch(hub, command, recover=False)


async def _dispatch(hub: Hub, command: Command, *, recover: bool) -> Effect:
    command = Command.model_validate(command)
    check_patch_scope(hub, command)
    if command.require_free:
        raise MissingCapabilityError("unprotected_consequence")
    async with hub.transaction("status" if recover else "patch") as tx:
        if prior := await _previous(hub, tx, command, recover):
            return prior
        if recover:
            await hub.ensure_open(tx, "patch")
        p = _private_patch(hub, tx)
        verification = VerificationBasis.capture(tx, hub)
        admission = _approval(hub, command)
        if tx.at >= command.expires:
            raise NotPermittedError("approval_required")
        mirror, before = await _basis(hub, tx, command)
        attempt = Attempt(
            command=command,
            before=before,
            grant=hub.grant.ref,
            profile=p,
            started=tx.at,
            correlation=uuid7(),
            admission=admission,
            deduplicate_until=tx.at + timedelta(seconds=p.lifetime_seconds),
        )
        await delegation.reserve(hub, tx, command, attempt.correlation, initial=True)
        original = Effect(
            attempt=attempt,
            mandate=hub.grant.mandate,
            verification=verification,
            window=CheckWindow.capture(tx.at, verification.status),
        )
        tx.save(None, "EFFECT", command.ref, original)
        tx.protect(lambda at: _live_patch(hub, tx, at, attempt, mirror, verification))

    async with _before_send(hub, original) as tx:
        mirror, current = await _basis(hub, tx, command)
        if current != attempt.before:
            raise WorkError("reread_required")
        _live_patch(hub, tx, tx.at, attempt, mirror, verification)
        tx.protect(lambda at: _live_patch(hub, tx, at, attempt, mirror, verification))
        await save_mirror(tx, mirror.model_copy(update={"signal": mirror.signal + 1}))
    try:
        proof = Proof.model_validate(await hub.adapter.patch(attempt))
    except PermanentFormatError, ValidationError:
        return await _format_failure(hub, attempt, "patch")
    except TimeoutError, ConnectionError:
        return await inspect_effect(hub, command.ref)
    return await _receive(hub, proof, command.ref)


def _approval(hub: Hub, command: Command | Creation | CancelRequest) -> UUID:
    decision = None
    if isinstance(command, Command):
        decision = hub.policy.approved(hub.fence, hub.grant, command)
    elif isinstance(hub.policy, LifecyclePolicy):
        decision = hub.policy.approved_operation(hub.fence, hub.grant, command)
    if isinstance(decision, UUID) and decision.int:
        return decision
    raise NotPermittedError("approval_required")


def _creation(hub: Hub, tx: Transaction, command: Creation) -> tuple[Profile, Profile, UUID]:
    profile = hub.outbound("create", tx.at, "create_only", "stable_identity", "no_invitations")
    status = hub.outbound("status", tx.at, "operation_proof")
    if tx.at >= command.expires:
        raise NotPermittedError("expired_command")
    return profile, status, _approval(hub, command)


async def create(hub: Hub, command: Creation) -> Effect:
    """Opt-in, synthetic create-only contract. Never PATCH or infer a free slot."""
    return await _create(hub, command, recover=False)


async def _create(hub: Hub, command: Creation, *, recover: bool) -> Effect:
    command = Creation.model_validate(command)
    scope = hub.scope
    if (
        command.target.scope != scope
        or command.target.original_start is not None
        or command.desired.start < scope.window.start
        or command.desired.end > scope.window.end
    ):
        raise NotPermittedError("wrong_scope")
    async with hub.transaction("status" if recover else "create") as tx:
        if prior := await _previous(hub, tx, command, recover):
            return prior
        if recover:
            await hub.ensure_open(tx, "create")
        adapter = hub.adapter
        if not isinstance(adapter, CreationAdapter):
            raise MissingCapabilityError("no_create")
        profile, status, approval = _creation(hub, tx, command)
        attempt = CreationAttempt(
            command=command,
            correlation=uuid7(),
            grant=hub.grant.ref,
            admission=approval,
            profile=profile,
            started=tx.at,
            deduplicate_until=tx.at + timedelta(seconds=profile.lifetime_seconds),
        )
        await delegation.reserve(hub, tx, command, attempt.correlation, initial=True)
        original = Effect(
            attempt=attempt,
            mandate=hub.grant.mandate,
            window=CheckWindow.capture(tx.at, status),
        )
        tx.save(None, "EFFECT", command.ref, original)

        def check(at: datetime) -> None:
            if not attempt.started <= at < attempt.deduplicate_until or _creation(
                hub, replace(tx, at=at), command
            ) != (profile, status, approval):
                raise NotPermittedError("stopped")

        tx.protect(check)
    async with _before_send(hub, original) as tx:
        check(tx.at)
        tx.protect(check)
        mirror = await load_mirror(hub, tx)
        await save_mirror(tx, mirror.model_copy(update={"signal": mirror.signal + 1}))
    try:
        proof = Proof.model_validate(await adapter.create(attempt))
    except PermanentFormatError, ValidationError:
        return await _format_failure(hub, attempt, "create")
    except TimeoutError, ConnectionError:
        return await inspect_effect(hub, command.ref)
    return await _receive(hub, proof, command.ref)


def _cancel_basis(
    hub: Hub, tx: Transaction, prior: Effect, request: CancelRequest
) -> tuple[Profile, UUID]:
    profile = hub.outbound("cancel", tx.at, "single_operation", "receipt_only")
    hub.resolve("status", tx.at, "operation_proof")
    if (
        not prior.stopped
        or prior.state != "accepted"
        or prior.quarantined
        or prior.operation != request.operation
        or prior.attempt.command.target != request.target
        or prior.attempt.command.ref != request.original
    ):
        raise WorkError("not_pending_stop")
    approval = _approval(hub, request)
    if approval == prior.attempt.admission:
        raise NotPermittedError("approval_required")
    return profile, approval


async def cancel_pending(hub: Hub, key: UUID) -> Effect:
    """An independently approved request for one operation, never an undo."""
    adapter = hub.adapter
    if not isinstance(adapter, CancellationAdapter):
        raise MissingCapabilityError("no_cancel")
    async with hub.transaction("cancel") as tx:
        hub.resolve("status", tx.at, "operation_proof")
        prior = await _load(tx, hub, key)
        if prior.compound:
            raise MissingCapabilityError("unprotected_consequence")
        if prior.cancellation:
            return prior
        if prior.operation is None:
            raise WorkError("not_pending_stop")
        command = CancelRequest(
            ref=uuid5(key, f"cancel/v1:{prior.operation}"),
            original=key,
            operation=prior.operation,
            target=prior.attempt.command.target,
        )
        profile, approval = _cancel_basis(hub, tx, prior, command)
        attempt = CancelAttempt(
            command=command,
            correlation=uuid7(),
            grant=hub.grant.ref,
            admission=approval,
            profile=profile,
            started=tx.at,
            deduplicate_until=tx.at + timedelta(seconds=profile.lifetime_seconds),
        )
        cancel = Cancellation(attempt=attempt)
        tx.save(
            await tx.get("EFFECT", key),
            "EFFECT",
            key,
            prior.model_copy(update={"cancellation": cancel}),
        )

        def check(at: datetime) -> None:
            if not attempt.started <= at < attempt.deduplicate_until or _cancel_basis(
                hub, replace(tx, at=at), prior, command
            ) != (profile, approval):
                raise NotPermittedError("stale_cancellation")

        tx.protect(check)
    async with hub.transaction("cancel") as tx:
        pending = await _load(tx, hub, key)
        if pending != prior.model_copy(update={"cancellation": cancel}):
            raise NotPermittedError("stale_cancellation")
        check(tx.at)
        tx.protect(check)
        verify = hub.dispatch_guard(tx, profile)
    verify()
    try:
        receipt = CancelReceipt.model_validate(await adapter.cancel(attempt))
    except TimeoutError, ConnectionError, PermanentFormatError, ValidationError:
        return await inspect_effect(hub, key)
    if adapter.authentic_receipt(receipt) is not True or (
        receipt.command,
        receipt.operation,
        receipt.correlation,
    ) != (command.ref, command.operation, attempt.correlation):
        raise WorkError("invalid_proof")
    async with hub.transaction("status") as tx:
        hub.resolve("status", tx.at, "operation_proof")
        current = await _load(tx, hub, key)

        def authentic(_: datetime) -> None:
            if adapter.authentic_receipt(receipt) is not True:
                raise WorkError("invalid_proof")

        tx.protect(authentic)
        if current.cancellation != cancel or current.operation != command.operation:
            raise WorkError("stale_attempt")
        updated = current.model_copy(
            update={"cancellation": cancel.model_copy(update={"received": True})}
        )
        tx.save(await tx.get("EFFECT", key), "EFFECT", key, updated)
        return updated


async def return_basis(
    hub: Hub, key: UUID, *, sources: tuple[Hub, ...], deadline: datetime
) -> tuple[UUID, Window]:
    """Resolve the old interval only while the applied placement is still current."""
    async with hub.transaction("status") as tx:
        hub.resolve("status", tx.at, "operation_proof")
        hub.resolve("sync", tx.at, "checkpoint", "predecessor")
        prior = await _load(tx, hub, key)
        attempt = prior.attempt
        if not (
            isinstance(attempt, Attempt)
            and not prior.compound
            and prior.resolved
            and prior.state == "applied"
            and prior.operation
            and prior.revision
        ):
            raise WorkError("no_proven_placement")
        mirror = await source_mirror(hub, tx)
        if not mirror.view or mirror.due(tx.at):
            raise WorkError("reread_required")
        matching = [item for item in mirror.view.items if item.target == attempt.command.target]
        if (
            len(matching) != 1
            or matching[0].revision != prior.revision
            or matching[0].slot != attempt.command.desired
        ):
            raise WorkError("reread_required")
        if any(source.factory is not hub.factory for source in sources):
            raise WorkError("foreign_record")
        if any(source is hub for source in sources):
            await hub.ensure_open(tx, "busy")
        await guard_busy_sources(tx, tuple(source for source in sources if source is not hub))

        def protect(at: datetime) -> None:
            if at >= deadline:
                raise WorkError("expired_plan")
            for source in sources:
                if (
                    current_at(source.policy, source.fence.owner, source.fence.epoch, at)
                    != source.fence
                ):
                    raise WorkError("unproven_history")
                source.resolve("busy", at, "observed_busy", "bounded_free_if_complete")
            hub.resolve("sync", at, "checkpoint", "predecessor")
            hub.resolve("status", at, "operation_proof")
            if mirror.due(at) or at >= min(attempt.before.start, attempt.command.desired.start):
                raise WorkError("reread_required")

        tx.protect(protect)
        return prior.revision, attempt.before
