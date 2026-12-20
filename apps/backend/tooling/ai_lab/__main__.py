"""Run a bounded development probe, offline by default, paid only by explicit authorization."""

import argparse
import asyncio
import json
import sys
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid7

from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatAdapter,
    ChatRequest,
    ChatResponse,
)
from dante.modules.intelligence.application.attempts import SimulationBudget, Tariff
from dante.modules.intelligence.application.dialogue import Access, Dialogue, Limits, Scope, Turn
from dante.modules.intelligence.application.model_access import ModelAccessRuntime
from dante.modules.intelligence.contracts.route_config import RouteConfigSnapshot
from dante.modules.intelligence.contracts.work import WorkContract
from tooling.ai_lab.deep_cases import deep_scripts
from tooling.ai_lab.hardware import BASE, MODELS, WEIGHTS, serve
from tooling.ai_lab.ledger import batch_budget
from tooling.ai_lab.live import CASES, LiveResponses
from tooling.ai_lab.routes import LOCAL, PRICES, candidate, tariff
from tooling.ai_lab.scenarios import scripts
from tooling.ai_lab.transports import LocalChat, OfflineResponses

CONTEXT = 4096
MAX_OUTPUT = 256


def simulated_tariff(name: str) -> Tariff:
    if name not in (*LOCAL, "luna", "terra"):
        raise ValueError("unavailable offline candidate")
    unit = Decimal(0) if name in LOCAL else Decimal("0.000001")
    return Tariff("test-only-v1", unit, unit * 5, unit)


async def probe(
    snapshot: RouteConfigSnapshot,
    transport: Callable[[ChatRequest], Awaitable[ChatResponse]],
    budget: SimulationBudget,
    *,
    turns: int = 3,
    scenario: str | None = None,
    pause: float = 0,
    deep_group: str | None = None,
) -> list[dict[str, object]]:
    (binding,) = snapshot.document.provider_binding_definitions
    local = binding.provider == "llama.cpp"
    live = isinstance(transport, LiveResponses)
    if turns not in ((1, 12) if deep_group else (1, 2, 3)):
        raise ValueError("invalid turn count")
    if not (
        (
            isinstance(transport, LiveResponses)
            and transport.budget is budget
            and transport.deep_group == deep_group
            and candidate(transport.name, live=True, extended=transport.extended).identity
            == snapshot.identity
        )
        or (local and isinstance(transport, LocalChat))
        or (binding.provider == "openai-mock" and isinstance(transport, OfflineResponses))
    ):
        raise ValueError("transport outside lab")
    scope = Scope(uuid7(), uuid7())
    principal = str(scope.account)
    runtime = ModelAccessRuntime(
        snapshot, {binding.ref: ChatAdapter(transport, laboratory=snapshot)}
    )
    cases = (deep_scripts(deep_group) if deep_group else scripts())[scenario] if scenario else CASES
    if deep_group and (not scenario or turns != len(cases)):
        raise ValueError("invalid deep script")
    expected: dict[str, str] = {q: a for _, q, a in cases}
    captured: list[str] = []

    def verify(turn: Turn, text: str) -> bool:
        target = expected[turn.text]
        captured.append(text)
        if not target or deep_group:
            return bool(text.strip())
        if target.startswith("{"):
            try:
                return bool(json.loads(text) == json.loads(target))
            except ValueError:
                return False
        return text.strip().casefold().rstrip(".") == target.casefold()

    chat = Dialogue(
        runtime,
        budget,
        Limits(
            CONTEXT,
            transport.output_limit if isinstance(transport, LiveResponses) else MAX_OUTPUT,
            8192,
            budget.limit,
        ),
        lambda t: Access(
            scope,
            t.work.work_id,
            1,
            t.work.execution_deadline,
            1,
            frozenset(range(1, t.position)),
            frozenset({snapshot.identity.content_sha256}),
        ),
        verify,
        lab_route_digest=snapshot.identity.content_sha256,
    )
    results: list[dict[str, object]] = []
    for position, (level, prompt, _) in enumerate(cases[:turns], 1):
        work = WorkContract(
            uuid7(),
            1,
            "smoke",
            "dialogue",
            principal,
            principal,
            "synthetic-chat",
            ("dialogue",),
            datetime.now(UTC) + timedelta(seconds=65),
        )
        turn = Turn(
            scope,
            uuid7(),
            position,
            work,
            prompt,
            local_only=local,
            required_position=1 if position == 2 or (deep_group and position > 1) else None,
        )
        captured.clear()
        start = time.time()
        answer = await chat.run(turn)
        end = time.time()
        receipt = next((r for r in budget.receipts if r.attempt == answer.attempt), None)
        usage = receipt.usage if receipt else None
        results.append(
            {
                "case": level,
                **(
                    {
                        "scenario": scenario,
                        "response": captured[0] if captured else None,
                        "start": start,
                        "end": end,
                        "first_ms": None,
                    }
                    if scenario
                    else {}
                ),
                "route": snapshot.identity.revision,
                "digest": snapshot.identity.content_sha256,
                "model": binding.model,
                "mode": "local" if local else "live-responses" if live else "offline-sdk",
                "reason": answer.reason,
                "effect": answer.effect.value,
                "input_tokens": usage.input_tokens if usage else None,
                "output_tokens": usage.output_tokens if usage else None,
                "reasoning_tokens": usage.reasoning_tokens if usage else None,
                "cached_tokens": usage.cached_input_tokens if usage else None,
                "cache_write_tokens": usage.cache_write_tokens if usage else None,
                "attempt": str(receipt.attempt) if receipt else None,
                "tariff": budget.tariff.version,
                "reserved": str(receipt.reserved) if receipt else None,
                "amount": str(receipt.amount) if receipt and receipt.amount is not None else None,
                "available": str(budget.available),
                "provider": dict(transport.metrics)
                if isinstance(transport, LiveResponses) and receipt
                else {},
                "timings_ns": dict(answer.timings_ns),
                "engine": dict(transport.timings) if isinstance(transport, LocalChat) else {},
            }
        )
        if answer.text is None:
            break
        if pause:
            await asyncio.sleep(pause)
    return results


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", choices=(*LOCAL, *PRICES))
    parser.add_argument("--models", type=Path, default=MODELS)
    parser.add_argument("--runtime", type=Path, default=BASE)
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--turns", type=int, choices=(1, 2, 3), default=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--start-local", action="store_true")
    mode.add_argument("--live-openai", action="store_true")
    mode.add_argument(
        "--inspect", action="store_true", help="Reopen receipts only. Never dispatch."
    )
    parser.add_argument("--credit-checked", action="store_true")
    parser.add_argument("--approve-usd", type=Decimal)
    args = parser.parse_args()
    name = args.candidate
    live = args.live_openai or (args.inspect and args.approve_usd is not None)
    if live and (
        name not in PRICES
        or args.approve_usd is None
        or not args.approve_usd.is_finite()
        or not 0 < args.approve_usd <= 1
        or not (args.inspect or args.credit_checked)
    ):
        parser.error("live requires verified credit and explicit batch ceiling up to 1 USD")
    if not live and (
        args.approve_usd is not None or args.credit_checked or name in ("sol", "astra")
    ):
        parser.error("paid options require explicit live mode")
    if not args.inspect and (name in LOCAL) != args.start_local:
        parser.error("use --start-local only for a local model")
    snapshot = candidate(name, live=live)
    rate = tariff(name) if live else simulated_tariff(name)
    cap = args.approve_usd if live else Decimal("0.02")
    with batch_budget(args.batch, snapshot.identity, rate, cap, create=not args.inspect) as budget:
        if args.inspect:
            sys.stdout.write(
                json.dumps(
                    {
                        "available": str(budget.available),
                        "attempts": len(budget.receipts),
                        "pending": [
                            str(r.attempt)
                            for r in budget.receipts
                            if r.amount is None or r.conflict
                        ],
                    }
                )
            )
            return
        if live:
            transport = LiveResponses(
                name, budget, credit_checked=args.credit_checked, approved_usd=cap
            )
            results = await probe(snapshot, transport, budget, turns=args.turns)
        elif name in LOCAL:
            weight = WEIGHTS[name]
            stats: dict[str, object] = {}
            with serve(
                weight,
                CONTEXT,
                "auto" if name in ("reason8", "oss20") else "off",
                stats,
                args.models,
                args.runtime,
            ) as server:
                results = await probe(
                    snapshot,
                    LocalChat(server.sock, weight.model, CONTEXT),
                    budget,
                    turns=args.turns,
                )
                server.sample()
            results[0]["hardware"] = stats
        else:
            mock = OfflineResponses(PRICES[name][0], tuple(answer for _, _, answer in CASES))
            results = await probe(snapshot, mock, budget, turns=args.turns)
    sys.stdout.write(json.dumps(results, indent=2) + "\n")
    if len(results) != args.turns or any(row["reason"] != "published" for row in results):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
