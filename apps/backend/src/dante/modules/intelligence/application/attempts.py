"""Single-event-loop admission and settlement for bounded dialogue turns. Durable storage belongs to the caller."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal, localcontext
from uuid import UUID

from dante.modules.intelligence.contracts.model_access import (
    ProviderAcceptanceCertainty as Acceptance,
)
from dante.modules.intelligence.contracts.model_access import (
    ProviderInvocationRequest,
    ProviderUsageEvidence,
    ProviderUsageState,
)
from dante.modules.intelligence.contracts.route_config import RouteConfigIdentity

NANO = 1_000_000_000
MAX_NANO_USD = (1 << 63) - 1
# Exact even when the caller uses a low-precision Decimal context.
_MAX_USD = Decimal(f"{MAX_NANO_USD}e-9")


def valid_nano_usd(value: int) -> bool:
    """One Home ledger field. Project totals may span several such fields."""
    return type(value) is int and 0 <= value <= MAX_NANO_USD


def nano_usd(amount: Decimal, *, reserve: bool = False) -> int:
    """Exact USD conversion. Only a ceiling may round up, never truncate a fact."""
    if (
        type(reserve) is not bool
        or not isinstance(amount, Decimal)
        or not amount.is_finite()
        or amount < 0
    ):
        raise ValueError("invalid_amount")
    if amount > _MAX_USD:
        raise ValueError("amount_overflow")
    if amount.is_zero():
        return 0
    # Bound both exponent extremes before materializing a power of ten.
    if amount.adjusted() < -9:
        if reserve:
            return 1
        raise ValueError("inexact_amount")
    numerator, denominator = amount.as_integer_ratio()
    units, remainder = divmod(numerator * NANO, denominator)
    if remainder and not reserve:
        raise ValueError("inexact_amount")
    return units + bool(remainder)


@dataclass(frozen=True, slots=True)
class Tariff:
    version: str
    input_usd: Decimal
    output_usd: Decimal
    cached_usd: Decimal
    write_usd: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if not self.version or any(
            not v.is_finite() or v < 0
            for v in (self.input_usd, self.output_usd, self.cached_usd, self.write_usd)
        ):
            raise ValueError("invalid tariff")

    def ceiling(self, inputs: int, outputs: int) -> Decimal:
        if type(inputs) is not int or type(outputs) is not int or inputs < 0 or outputs < 1:
            raise ValueError("invalid token bounds")
        return self._total(
            (
                (inputs, max(self.input_usd, self.cached_usd, self.write_usd)),
                (outputs, self.output_usd),
            )
        )

    @staticmethod
    def _total(items: tuple[tuple[int, Decimal], ...]) -> Decimal:
        # Keep conversion independent of the ambient precision, including
        # unusually small unit prices and a long tail of billed tokens.
        with localcontext() as ctx:
            ctx.prec = max(
                1,
                max(price.adjusted() + len(str(count)) for count, price in items)
                - min(int(price.as_tuple().exponent) for _, price in items)
                + len(str(len(items)))
                + 2,
            )
            return sum((count * price for count, price in items), Decimal(0))

    def cost(self, usage: ProviderUsageEvidence) -> Decimal | None:
        if usage.state is not ProviderUsageState.KNOWN:
            return None
        inputs, outputs = usage.input_tokens, usage.output_tokens
        cached = usage.cached_input_tokens or 0
        written = usage.cache_write_tokens or 0
        if (
            inputs is None
            or outputs is None
            or cached + written > inputs
            or (written and not self.write_usd)
            or usage.tool_use_tokens
            or (usage.reasoning_tokens or 0) > outputs
            or usage.total_tokens != inputs + outputs
        ):
            return None
        return self._total(
            (
                (inputs - cached - written, self.input_usd),
                (written, self.write_usd),
                (cached, self.cached_usd),
                (outputs, self.output_usd),
            )
        )


@dataclass(frozen=True, slots=True)
class Receipt:
    attempt: UUID
    invocation: UUID
    work: UUID
    revision: int
    route: RouteConfigIdentity
    model: str
    tariff: Tariff
    reserved: Decimal
    admitted_at: datetime
    acceptance: Acceptance = Acceptance.POSSIBLE
    usage: ProviderUsageEvidence | None = None
    amount: Decimal | None = None
    conflict: bool = False
    updated_at: datetime | None = None
    disputed: Decimal = Decimal(0)

    @property
    def held(self) -> Decimal:
        if self.amount is None or self.conflict:
            return max(self.reserved, self.amount or Decimal(0), self.disputed)
        return self.amount


class AttemptBudget:
    """Atomic within one event loop. Missing outcomes keep their full reservation."""

    def __init__(
        self,
        limit: Decimal,
        tariff: Tariff,
        *,
        recovered: tuple[Receipt, ...] = (),
        checkpoint: Callable[[tuple[Receipt, ...]], None] | None = None,
    ) -> None:
        if not limit.is_finite() or limit < 0:
            raise ValueError("invalid simulation budget")
        self.limit = limit
        self.tariff = tariff
        self._entries = {r.attempt: r for r in recovered}
        self._invocations = {r.invocation for r in recovered}
        if len(self._entries) != len(recovered) or len(self._invocations) != len(recovered):
            raise ValueError("duplicate attempt or invocation")
        self._checkpoint = checkpoint
        self._held = (
            Tariff._total(tuple((1, r.held) for r in recovered)) if recovered else Decimal(0)
        )
        self._unsettled = sum(r.amount is None for r in recovered)
        self._conflict = any(r.conflict for r in recovered)

    @property
    def receipts(self) -> tuple[Receipt, ...]:
        return tuple(self._entries.values())

    @property
    def available(self) -> Decimal:
        # The limit may change between admissions. Cache only the committed holds.
        return Tariff._total(((1, self.limit), (-1, self._held)))

    def admit(
        self, request: ProviderInvocationRequest, inputs: int, turn_limit: Decimal
    ) -> str | None:
        attempt = request.provider_attempt_id
        if attempt in self._entries or request.model_invocation_id in self._invocations:
            return "duplicate_dispatch"
        maximum = self.tariff.ceiling(inputs, request.max_output_tokens)
        if self.tariff.write_usd and self._unsettled:
            return "unsettled_attempt"
        if self._conflict:
            return "receipt_conflict"
        if maximum > min(self.available, turn_limit):
            return "budget"
        entry = Receipt(
            attempt,
            request.model_invocation_id,
            request.work_id,
            request.work_revision,
            request.route_config_identity,
            request.provider_model,
            self.tariff,
            maximum,
            datetime.now(UTC),
        )
        held = Tariff._total(((1, self._held), (1, maximum)))
        if self._checkpoint is not None:
            self._checkpoint((*self.receipts, entry))
        self._entries[attempt] = entry
        self._invocations.add(request.model_invocation_id)
        self._held = held
        self._unsettled += 1
        return None

    def reconcile(
        self, attempt: UUID, acceptance: Acceptance, usage: ProviderUsageEvidence
    ) -> Receipt:
        """Trusted receipts only. Unknown or repeated reports cannot erase settled usage."""
        entry = self._entries[attempt]
        cost = entry.tariff.cost(usage)
        invalid = usage.state is ProviderUsageState.KNOWN and cost is None
        if acceptance is Acceptance.NOT_ACCEPTED:
            invalid |= usage.state is not ProviderUsageState.UNKNOWN
            if not invalid:
                cost = Decimal(0)
        disputed = max(entry.disputed, cost or Decimal(0))
        if entry.conflict and disputed <= entry.held:
            return entry
        if (
            entry.conflict
            or invalid
            or (
                entry.acceptance is not Acceptance.POSSIBLE
                and acceptance not in (entry.acceptance, Acceptance.POSSIBLE)
            )
            or (
                entry.amount is not None
                and cost is not None
                and (cost != entry.amount or usage != entry.usage)
            )
        ):
            entry = replace(entry, conflict=True, disputed=disputed, updated_at=datetime.now(UTC))
        else:
            certainty = entry.acceptance if acceptance is Acceptance.POSSIBLE else acceptance
            if entry.amount is not None and certainty == entry.acceptance:
                return entry
            if (
                cost is None
                and entry.usage is not None
                and certainty == entry.acceptance
                and usage == entry.usage
            ):
                return entry
            entry = replace(
                entry,
                acceptance=certainty,
                usage=usage if entry.amount is None else entry.usage,
                amount=cost if entry.amount is None else entry.amount,
                conflict=cost is not None and cost > entry.reserved,
                updated_at=datetime.now(UTC),
            )
        previous = self._entries[attempt]
        held = Tariff._total(((1, self._held), (-1, previous.held), (1, entry.held)))
        if self._checkpoint is not None:
            self._checkpoint(tuple(entry if r.attempt == attempt else r for r in self.receipts))
        self._entries[attempt] = entry
        self._held = held
        self._conflict |= entry.conflict
        if previous.amount is None and entry.amount is not None:
            self._unsettled -= 1
        return entry


# Original public name used by the synthetic campaigns.
SimulationBudget = AttemptBudget
