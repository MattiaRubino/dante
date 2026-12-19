"""Single-event-loop admission and settlement for synthetic turns, never real money."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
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


@dataclass(frozen=True, slots=True)
class Tariff:
    version: str
    input_usd: Decimal
    output_usd: Decimal
    cached_usd: Decimal

    def __post_init__(self) -> None:
        if not self.version or any(
            not v.is_finite() or v < 0 for v in (self.input_usd, self.output_usd, self.cached_usd)
        ):
            raise ValueError("invalid tariff")

    def ceiling(self, inputs: int, outputs: int) -> Decimal:
        if inputs < 0 or outputs < 1:
            raise ValueError("invalid token bounds")
        return inputs * max(self.input_usd, self.cached_usd) + outputs * self.output_usd

    def cost(self, usage: ProviderUsageEvidence) -> Decimal | None:
        if usage.state is not ProviderUsageState.KNOWN:
            return None
        inputs, outputs = usage.input_tokens, usage.output_tokens
        cached = usage.cached_input_tokens or 0
        # The synthetic transport includes reasoning in output and cache in input.
        if (
            inputs is None
            or outputs is None
            or cached > inputs
            or usage.tool_use_tokens
            or (usage.reasoning_tokens or 0) > outputs
            or usage.total_tokens != inputs + outputs
        ):
            return None
        return (
            (inputs - cached) * self.input_usd
            + cached * self.cached_usd
            + outputs * self.output_usd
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

    @property
    def held(self) -> Decimal:
        if self.amount is None or self.conflict:
            return max(self.reserved, self.amount or Decimal(0))
        return self.amount


class SimulationBudget:
    """Atomic within one event loop. Missing outcomes keep their full reservation."""

    def __init__(self, limit: Decimal, tariff: Tariff) -> None:
        if not limit.is_finite() or limit < 0:
            raise ValueError("invalid simulation budget")
        self.limit = limit
        self.tariff = tariff
        self._entries: dict[UUID, Receipt] = {}
        self._invocations: set[UUID] = set()

    @property
    def receipts(self) -> tuple[Receipt, ...]:
        return tuple(self._entries.values())

    @property
    def available(self) -> Decimal:
        return self.limit - sum((r.held for r in self.receipts), Decimal(0))

    def admit(
        self, request: ProviderInvocationRequest, inputs: int, turn_limit: Decimal
    ) -> str | None:
        attempt = request.provider_attempt_id
        if attempt in self._entries or request.model_invocation_id in self._invocations:
            return "duplicate_dispatch"
        maximum = self.tariff.ceiling(inputs, request.max_output_tokens)
        if any(r.conflict for r in self.receipts):
            return "receipt_conflict"
        if maximum > min(self.available, turn_limit):
            return "budget"
        self._entries[attempt] = Receipt(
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
        self._invocations.add(request.model_invocation_id)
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
            cost = Decimal(0)
        if entry.conflict:
            return entry
        if (
            invalid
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
            entry = replace(entry, conflict=True, updated_at=datetime.now(UTC))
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
        self._entries[attempt] = entry
        return entry
