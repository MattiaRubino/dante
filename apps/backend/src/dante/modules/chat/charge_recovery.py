"""Private Home recovery. Inputs are accounting evidence, never dispatch requests.

The operator fences old workers and obtains a complete, independently covered
project snapshot outside this transaction. No credential, prompt or provider
payload belongs to this interface. The runtime has SELECT only on the control.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from json import dumps
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.modules.intelligence import home_gateway
from dante.modules.intelligence.application.exposure import Balance
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Context,
)
from dante.platform.database.mappings.billing import (
    ChatBudgetControlRow as Control,
)
from dante.platform.database.mappings.billing import (
    ChatChargeProofRow as Movement,
)
from dante.platform.database.mappings.billing import ChatQuotaPolicyRow as Policy
from dante.platform.database.mappings.chat import (
    ChatAttemptRow as Attempt,
)
from dante.platform.database.mappings.chat import (
    ChatConversationRow as Conversation,
)
from dante.platform.database.mappings.chat import (
    ChatTurnRow as Turn,
)

from .balance import _detail
from .ledger import lock_budget, unmetered_refusal


class RecoveryError(ValueError):
    """The affected project remains isolated until evidence can be reconciled."""


def _digest(*fields: object) -> str:
    return sha256(dumps(fields, separators=(",", ":"), default=str).encode()).hexdigest()


class Quarantine(NamedTuple):
    recovery: UUID
    generation: int


class Debit(NamedTuple):
    account: UUID
    turn: UUID
    attempt: UUID | None
    invocation: UUID | None
    ordinal: int
    binding: str
    profile: str | None
    maximum: int
    state: str
    amount: Balance
    chain: tuple[str, ...]
    disputed: bool

    def follows(self, prior: Debit) -> bool:
        if self == prior:
            return True
        if (
            self[:8] != prior[:8]
            or self.chain[: len(prior.chain)] != prior.chain
            or prior.attempt is None
        ):
            return False
        if prior.chain:
            return len(self.chain) > len(prior.chain)
        return prior.state in {"dispatching", "unknown"} and self.state != "dispatching"


@dataclass(frozen=True, slots=True)
class Inventory:
    debits: tuple[Debit, ...]
    busy: bool
    quota_digest: str

    @property
    def digest(self) -> str:
        value = sha256(b"home-charges:v5:usd_nano")
        value.update(bytes.fromhex(self.quota_digest))
        value.update(bytes([self.busy]))
        for row in self.debits:
            value.update(
                bytes.fromhex(
                    _digest(
                        *row[:-3],
                        row.amount.opening,
                        row.amount.reserved,
                        row.amount.exposed,
                        row.amount.confirmed,
                        row.chain,
                        row.disputed,
                    )
                )
            )
        return value.hexdigest()


@dataclass(frozen=True, slots=True)
class Attestation:
    """Trusted recovery authority only. Never parsed from a user or the restored DB."""

    quarantine: Quarantine
    digest: str
    valid_until: datetime
    exhaustive: bool
    prior_workers_fenced: bool
    release_approved: bool = False


@dataclass(frozen=True, slots=True)
class Report:
    balance: Balance
    missing: tuple[UUID, ...]
    pending: tuple[UUID, ...]
    disputed: tuple[UUID, ...]
    aligned: bool
    unreadable: tuple[UUID, ...]


async def _control(db: AsyncSession) -> Control:
    await lock_budget(db)
    control = await db.get(Control, "HOME", with_for_update=True, populate_existing=True)
    if control is None:
        raise RecoveryError("missing_control")
    return control


async def isolate(db: AsyncSession, recovery: UUID, *, expected: int) -> Quarantine:
    """Commit this transaction before inspecting a restored database."""
    # The next generation must still fit PostgreSQL bigint.
    if (
        not isinstance(recovery, UUID)
        or not recovery.int
        or type(expected) is not int
        or not 0 <= expected < 2**63 - 1
    ):
        raise RecoveryError("stale_generation")
    control = await _control(db)
    if control.recovery_ref == recovery and control.isolated and control.generation == expected + 1:
        return Quarantine(recovery, control.generation)
    if control.generation != expected or control.recovery_ref == recovery:
        raise RecoveryError("stale_generation")
    control.generation += 1
    control.recovery_ref = recovery
    control.isolated = True
    control.verified = None
    await db.flush()
    return Quarantine(recovery, control.generation)


def _debit(account: UUID, a: Attempt, chain: tuple[str, ...], last: Movement | None) -> Debit:
    binding = _digest(
        account,
        a.turn_ref,
        a.attempt_ref,
        a.invocation_ref,
        a.ordinal,
        a.policy,
        a.strategy,
        a.route,
        a.model,
        a.tariff,
        a.reserved,
    )
    amount: Balance | None
    # Recovery compares monetary states. The attempt keeps its independent refusal.
    state = "unknown" if unmetered_refusal(a) else a.outcome
    if last:
        amount = Balance(confirmed=last.confirmed, exposed=last.held - last.confirmed)
        expected = (
            "conflict"
            if last.held > a.reserved
            else "unknown"
            if last.kind == "partial"
            else "settled"
        )
        if unmetered_refusal(a) and expected != "conflict":
            state = expected
        if last.held != a.charge or expected != state:
            raise RecoveryError("inconsistent_proof")
    else:
        amount = _detail(a)
    disputed = amount is None or a.outcome == "conflict" or a.charge > a.reserved
    return Debit(
        account,
        a.turn_ref,
        a.attempt_ref,
        a.invocation_ref,
        a.ordinal,
        binding,
        home_gateway.recovery_reference(a.policy, a.route, a.model, a.tariff),
        a.reserved,
        state,
        amount or Balance(exposed=max(a.reserved, a.charge)),
        chain,
        disputed,
    )


def _verify_movement(
    account: UUID, person: UUID | None, a: Attempt, m: Movement, previous: Movement | None
) -> str:
    """Validate the entire cumulative chain, including corrections before the last receipt."""
    if (m.account_ref, m.self_person_ref) != (account, person) or m.ordinal != (
        previous.ordinal + 1 if previous else 1
    ):
        raise RecoveryError("inconsistent_proof")
    if previous is None or previous.kind == "partial":
        if m.kind not in {"partial", "final"} or (previous and m.amount < previous.confirmed):
            raise RecoveryError("inconsistent_proof")
    elif m.kind not in {"increment", "substitute"}:
        raise RecoveryError("inconsistent_proof")
    confirmed = m.amount + (previous.confirmed if previous and m.kind == "increment" else 0)
    held = max(a.reserved, confirmed) if m.kind == "partial" else confirmed
    if (confirmed, held) != (m.confirmed, m.held):
        raise RecoveryError("inconsistent_proof")
    return _digest(
        m.identity, m.ordinal, m.kind, confirmed, held, m.amount, m.recorded_at.astimezone(UTC)
    )


async def inventory(db: AsyncSession) -> Inventory:
    """Fence policy changes and include technical usage even at zero charge."""
    await lock_budget(db)
    limits = sha256(b"home-quotas:v3")
    policies = (await db.execute(select(Policy.__table__).order_by(Policy.revision))).all()
    if not policies:
        raise RecoveryError("missing_quota_policy")
    for policy in policies:
        limits.update(bytes.fromhex(_digest(*policy)))
    q = (
        select(
            Conversation.account_ref,
            Context.self_person_ref,
            Turn.turn_ref,
            Turn.status,
            Turn.request_language.is_(None),
            Turn.charge,
            Turn.reserved,
            Turn.quota_revision,
            Turn.quota_ceiling,
            Turn.quota_tokens,
            Turn.quota_tariff,
            func.coalesce(Turn.quota_at, Turn.created_at),
            Attempt,
            Movement,
        )
        .select_from(Turn)
        .join(Conversation, Conversation.chat_ref == Turn.chat_ref)
        .outerjoin(Context, Context.account_ref == Conversation.account_ref)
        .outerjoin(Attempt, Attempt.turn_ref == Turn.turn_ref)
        .outerjoin(Movement, Movement.attempt_ref == Attempt.attempt_ref)
        .where(
            (Turn.reserved > 0)
            | (Turn.charge > 0)
            | (Turn.status == "running")
            | Attempt.attempt_ref.is_not(None)
        )
        .order_by(Turn.turn_ref, Attempt.ordinal, Movement.ordinal)
        .execution_options(yield_per=128, populate_existing=True)
    )
    result: list[Debit] = []
    busy = False
    last: Movement | None = None
    chain: list[str] = []
    prior: Attempt | None = None
    owner: UUID | None = None
    charged = 0
    reserved = 0
    rows = await db.stream(q)
    try:
        async for (
            account,
            person,
            turn,
            state,
            legacy,
            charge,
            maximum,
            revision,
            ceiling,
            tokens,
            tariff,
            at,
            entry,
            move,
        ) in rows:
            busy |= state == "running"
            # Hash each allocation once, regardless of the number of receipts.
            if entry is None or prior is None or entry.turn_ref != prior.turn_ref:
                limits.update(
                    bytes.fromhex(
                        _digest(
                            account,
                            person,
                            turn,
                            revision,
                            ceiling,
                            tokens,
                            tariff,
                            at.astimezone(UTC),
                        )
                    )
                )
            if prior and owner and (entry is None or prior.attempt_ref != entry.attempt_ref):
                if (entry is None or entry.turn_ref != prior.turn_ref) and (charged or reserved):
                    raise RecoveryError("inconsistent_turn")
                result.append(_debit(owner, prior, tuple(chain), last))
                last = None
                chain.clear()
            if entry is None:
                if charge:
                    if legacy:
                        amount = (
                            Balance(exposed=charge)
                            if state in {"unknown", "running"}
                            else Balance(opening=charge)
                        )
                    else:
                        amount = Balance(reserved=charge)
                    result.append(
                        Debit(
                            account,
                            turn,
                            None,
                            None,
                            0,
                            _digest(account, turn, legacy, maximum),
                            None,
                            maximum,
                            state,
                            amount,
                            (),
                            not legacy and state not in {"running", "stopped", "deleted"},
                        )
                    )
                prior = None
                continue
            if prior is None or entry.attempt_ref != prior.attempt_ref:
                if not prior or entry.turn_ref != prior.turn_ref:
                    charged, reserved = charge, maximum
                    expected = 1
                else:
                    expected = prior.ordinal + 1
                if entry.ordinal != expected:
                    raise RecoveryError("inconsistent_turn")
                limits.update(
                    bytes.fromhex(
                        _digest(
                            entry.attempt_ref,
                            # A monetary settlement may normalize a refusal.
                            # The original decision and its deadline basis
                            # remain independently significant at recovery.
                            entry.outcome,
                            entry.created_at.astimezone(UTC),
                            entry.finished_at.astimezone(UTC) if entry.finished_at else None,
                            entry.quota_revision,
                            entry.quota_ceiling,
                            entry.quota_tokens,
                            (entry.quota_at or entry.created_at).astimezone(UTC),
                            entry.input_tokens,
                            entry.output_tokens,
                            # Null evidence differs from an observed zero, even
                            # when a later invoice confirms the same amount.
                            entry.cached_tokens,
                            entry.write_tokens,
                            entry.reasoning_tokens,
                        )
                    )
                )
                charged -= entry.charge
                reserved -= entry.reserved
                prior, owner = entry, account
                busy |= entry.outcome == "dispatching"
            if move:
                chain.append(_verify_movement(account, person, entry, move, last))
                last = move
            if charged < 0 or reserved < 0:
                raise RecoveryError("inconsistent_turn")
        if prior and owner:
            if charged or reserved:
                raise RecoveryError("inconsistent_turn")
            result.append(_debit(owner, prior, tuple(chain), last))
    finally:
        await rows.close()
    return Inventory(tuple(result), busy, limits.hexdigest())


def _compare(copy: Inventory, final: Inventory) -> Report:
    current = {(d.turn, d.ordinal): d for d in final.debits}
    if len(current) != len(final.debits):
        raise RecoveryError("divergent_history")
    old = {(d.turn, d.ordinal): d for d in copy.debits}
    for key, earlier in old.items():
        later = current.get(key)
        if later is None and earlier.ordinal == 0 and earlier.amount.reserved:
            # A pre-dispatch reservation may have become the first attempt,
            # or have been released before any transmission.
            first = current.get((earlier.turn, 1))
            if not first or (earlier.account, earlier.maximum) == (first.account, first.maximum):
                continue
        if not later or not later.follows(earlier):
            raise RecoveryError("divergent_history")
    attempts: set[UUID] = set()
    invocations: set[UUID] = set()
    missing, pending, disputed, unreadable = [], [], [], []
    total = Balance()
    for key, d in current.items():
        if d.attempt is None:
            if d.invocation is not None or d.ordinal != 0 or d.chain or d.profile is not None:
                raise RecoveryError("divergent_history")
        else:
            if (
                d.attempt in attempts
                or d.invocation is None
                or d.invocation in invocations
                or d.ordinal not in (1, 2)
                or (d.turn, 0) in current
                or (
                    d.ordinal == 2
                    and ((d.turn, 1) not in current or current[d.turn, 1].account != d.account)
                )
            ):
                raise RecoveryError("divergent_history")
            # Evaluate the attested inventory against this reader, including
            # attempts absent from the copy and already paid by a late proof.
            if not home_gateway.reads_reservation(d.profile, d.maximum):
                unreadable.append(d.attempt)
            attempts.add(d.attempt)
            invocations.add(d.invocation)
        ref = d.attempt or d.turn
        if key not in old:
            missing.append(ref)
        if d.amount.exposed or d.state in {"dispatching", "unknown", "conflict"}:
            pending.append(ref)
        if d.disputed:
            disputed.append(ref)
        total += d.amount
    return Report(
        total, tuple(missing), tuple(pending), tuple(disputed), copy == final, tuple(unreadable)
    )


async def reconcile_copy(
    db: AsyncSession, final: Inventory, proof: Attestation | None, *, release: bool = False
) -> Report:
    """Compare with independent coverage. No repair, command replay or automatic reopening."""
    control = await _control(db)
    if not control.isolated:
        raise RecoveryError("isolation_required")
    if (
        not isinstance(proof, Attestation)
        or type(release) is not bool
        or not isinstance(proof.quarantine, Quarantine)
        or type(proof.quarantine.generation) is not int
        or not isinstance(proof.quarantine.recovery, UUID)
        or not proof.quarantine.recovery.int
        or not isinstance(proof.valid_until, datetime)
        or proof.quarantine != (control.recovery_ref, control.generation)
        or proof.exhaustive is not True
        or proof.prior_workers_fenced is not True
        or proof.valid_until.utcoffset() is None
    ):
        raise RecoveryError("unproven_history")
    checked_at = await db.scalar(select(func.clock_timestamp()))
    if checked_at is None or checked_at >= proof.valid_until:
        raise RecoveryError("unproven_history")
    digest = final.digest
    if proof.digest != digest:
        raise RecoveryError("unproven_history")
    copy = await inventory(db)
    report = _compare(copy, final)
    if release and (
        proof.release_approved is not True
        or not report.aligned
        or final.busy
        or report.disputed
        or report.pending
        or report.unreadable
        or report.balance.reserved
    ):
        raise RecoveryError("not_reconciled")
    # Keep the denial durable even if an operator catches expiry after a blocked flush.
    async with db.begin_nested():
        if release:
            control.isolated = False
            control.verified = digest
            await db.flush()
        now = await db.scalar(select(func.clock_timestamp()))
        if now is None or now < checked_at or now >= proof.valid_until:
            raise RecoveryError("unproven_history")
    return report
