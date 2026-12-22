"""Home binding, cost and transport invariants. No live credentials or provider calls."""

import asyncio
from decimal import Decimal

import httpx2 as http
import pytest

from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import ChatRequest, Message
from dante.modules.intelligence.contracts.model_access import (
    ProviderUsageEvidence,
    ProviderUsageState,
)


@pytest.mark.parametrize("number", [True, 1.5, Decimal("1")])
def test_non_integer_counts_never_enter_a_tariff(number: int) -> None:
    with pytest.raises(ValueError, match="nonnegative integers"):
        ProviderUsageEvidence(ProviderUsageState.KNOWN, number, 1, 2)


def test_duplicate_wire_fields_fail_before_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    def respond(request: http.Request) -> http.Response:
        return http.Response(
            200,
            content=b'{"model":"other","model":"gpt-6-luna","service_tier":"default","status":"completed","usage":{"input_tokens":88,"input_tokens":1,"output_tokens":1,"total_tokens":2,"input_tokens_details":{"cached_tokens":0},"output_tokens_details":{"reasoning_tokens":0}},"output":[{"type":"message","role":"assistant","content":[{"type":"output_text","text":"ok"}]}]}',
        )

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", "synthetic")), home.OUTPUT
    )
    with pytest.raises(ConnectionError):
        asyncio.run(home.dispatch(packet))


def test_exact_inclusive_usage_and_outward_reservation_rounding() -> None:
    from decimal import localcontext

    from dante.modules.intelligence.application.attempts import nano_usd

    tariff = home.rate("gpt-6.1-terra")
    with localcontext() as ctx:
        ctx.prec = 2
        amount = tariff.cost(
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN, 6000, 800, 6800, 300, 4096, cache_write_tokens=1024
            )
        )
        assert amount == Decimal("0.0063648")
        assert nano_usd(amount) == 6364800
        assert nano_usd(Decimal("0.00000000100000001"), reserve=True) == 2
        with pytest.raises(ValueError, match="inexact_amount"):
            nano_usd(Decimal("0.00000000100000001"))
        for model, cost in zip(home.MODELS, [3264000, 32640000, 65280000], strict=True):
            assert nano_usd(home.rate(model).ceiling(19968, 1536), reserve=True) == cost
    assert (
        tariff.cost(
            ProviderUsageEvidence(ProviderUsageState.KNOWN, 2, 1, 3, 1, 2, cache_write_tokens=1)
        )
        is None
    )
    with pytest.raises(ValueError, match="token bounds"):
        tariff.ceiling(True, 1)
