"""Paired development comparison via the same Dialogue. No API without explicit opt-in."""

import argparse
import asyncio
import json
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from time import monotonic
from typing import Any
from uuid import uuid7

from dante.modules.intelligence.adapters.outbound.model.chat import ChatAdapter
from dante.modules.intelligence.application.attempts import SimulationBudget
from dante.modules.intelligence.application.dialogue import Access, Dialogue, Limits, Scope, Turn
from dante.modules.intelligence.application.dispatch import Coverage, Option, Policy, Task
from dante.modules.intelligence.application.model_access import ModelAccessRuntime
from dante.modules.intelligence.application.strategy import dialogue_policy, interpret
from dante.modules.intelligence.contracts.work import WorkContract
from tooling.ai_lab.__main__ import simulated_tariff
from tooling.ai_lab.dispatch_cases import groups
from tooling.ai_lab.hardware import WEIGHTS, serve
from tooling.ai_lab.ledger import batch_budget
from tooling.ai_lab.live import LiveResponses, Replay
from tooling.ai_lab.routes import candidate, tariff
from tooling.ai_lab.transports import LocalChat

# Independent durable envelopes. The sum for all arms is exactly one dollar.
CAP = {
    "luna": {"luna": "0.05"},
    "terra": {"terra": "0.17"},
    "sol": {"sol": "0.28"},
    "auto": {"luna": "0.05", "terra": "0.17", "sol": "0.28"},
}
EXTRA = {
    "adaptive": {"luna": "0.02", "terra": "0.05", "sol": "0.08"},
    "fresh-auto": {"luna": "0.02", "terra": "0.05", "sol": "0.08"},
    "fresh-adaptive": {"luna": "0.02", "terra": "0.05", "sol": "0.08"},
    "fresh-sol": {"sol": "0.15"},
    "fresh-terra": {"terra": "0.15"},
    "fresh-luna": {"luna": "0.05"},
}
ADAPTIVE = "synthetic-bilingual-2"
REVISION = "synthetic-bilingual-1"


def strategy(options: dict[str, Option], auto: bool, adaptive: bool = False) -> Policy:
    if auto:
        return dialogue_policy(
            revision=ADAPTIVE if adaptive else REVISION,
            standard=options["luna"],
            analysis=options["terra"],
            constraints=options["sol"],
            coverage=lambda *_: Coverage.DIALOGUE,
            contextual_routing=adaptive,
        )
    return Policy(REVISION, lambda t, _: interpret(t.text), tuple(options.values()))


def arm(
    name: str, folder: Path, *, approved: Decimal | None, local_sock: Path | None = None
) -> list[dict[str, Any]]:
    folder.mkdir()
    replay = Replay(transfer=name.startswith("fresh-"))
    batch = EXTRA if name in EXTRA else CAP
    options: dict[str, Option] = {}
    with ExitStack() as stack:
        for model, cap in ({"qwen": "0"} if local_sock else batch[name]).items():
            live = local_sock is None
            extended = live and model == "luna"
            snap = candidate(model, live=live, extended=extended)
            transport: LocalChat | LiveResponses
            budget: SimulationBudget
            if local_sock:
                budget = SimulationBudget(Decimal(0), simulated_tariff(model))
                transport = LocalChat(local_sock, WEIGHTS[model].model)
            else:
                if (
                    approved != (Decimal("0.80") if batch is EXTRA else Decimal(1))
                    or sum(Decimal(c) for caps in batch.values() for c in caps.values()) != approved
                ):
                    raise ValueError("unapproved campaign")
                durable = stack.enter_context(
                    batch_budget(
                        folder / (model + ".ledger.json"),
                        snap.identity,
                        tariff(model),
                        Decimal(cap),
                        create=True,
                    )
                )
                budget = durable
                transport = LiveResponses(
                    model,
                    durable,
                    credit_checked=True,
                    approved_usd=Decimal(cap),
                    extended=extended,
                    replay=replay,
                )
            runtime = ModelAccessRuntime(
                snap,
                {
                    snap.document.provider_binding_definitions[0].ref: ChatAdapter(
                        transport, laboratory=snap
                    )
                },
            )
            options[model] = Option(runtime, budget, frozenset(Task))
        policy = strategy(options, name.endswith(("auto", "adaptive")), name.endswith("adaptive"))
        return asyncio.run(exercise(policy, options, folder, replay if live else None))


async def exercise(
    policy: Policy, options: dict[str, Option], folder: Path, replay: Replay | None
) -> list[dict[str, Any]]:
    first = policy.options[0]
    by_route = {o.digest: k for k, o in options.items()}
    rows: list[dict[str, Any]] = []
    for lang in ("it", "en"):
        for key, script in groups(lang, transfer=bool(replay and replay.transfer)).items():
            if replay:
                replay.begin(lang, key)
            scope = Scope(uuid7(), uuid7())
            principal = str(scope.account)
            chat = Dialogue(
                first.runtime,
                first.budget,
                Limits(4096, 768, 8192, Decimal("0.03")),
                lambda t: Access(
                    t.scope,
                    t.work.work_id,
                    1,
                    t.work.execution_deadline,
                    1,
                    frozenset(range(1, t.position)),
                    frozenset(by_route),
                ),
                lambda _, text: bool(text.strip()),
                policy=policy,
            )
            stopped = False
            for i, case in enumerate(script):
                row: dict[str, Any] = {
                    "lang": lang,
                    "group": key,
                    "case": case.key,
                    "state": "skipped",
                    "steps": [],
                }
                rows.append(row)
                if stopped:
                    continue
                work = WorkContract(
                    uuid7(),
                    1,
                    "compare",
                    "dialogue",
                    principal,
                    principal,
                    "synthetic-chat",
                    ("dialogue",),
                    datetime.now(UTC) + timedelta(seconds=65),
                )
                start = monotonic()
                result = await chat.run(
                    Turn(
                        scope,
                        uuid7(),
                        i + 1,
                        work,
                        case.prompt,
                        local_only=replay is None,
                        required_position=1 if i else None,
                    )
                )
                row.update(
                    state=result.reason,
                    elapsed=monotonic() - start,
                    text=result.text,
                    strategy=result.strategy,
                    revision=result.policy_revision,
                )
                for step in result.steps:
                    model = by_route[step.route]
                    r = next(
                        (x for x in options[model].budget.receipts if x.attempt == step.attempt),
                        None,
                    )
                    if (
                        r is None
                        or r.amount is None
                        or r.conflict
                        or r.usage is None
                        or r.amount > r.reserved
                        or r.invocation != step.invocation
                        or r.work != work.work_id
                    ):
                        raise ValueError(f"unresolved attempt {model} {step.reason}")
                    row["steps"].append(
                        {
                            "model": model,
                            "digest": step.route,
                            "attempt": str(step.attempt),
                            "invocation": str(step.invocation),
                            "reason": step.reason,
                            "cost": str(r.amount),
                            "elapsed_ns": step.elapsed_ns,
                            "input": r.usage.input_tokens,
                            "output": r.usage.output_tokens,
                            "reasoning": r.usage.reasoning_tokens,
                            "cached": r.usage.cached_input_tokens,
                        }
                    )
                if result.reason not in {
                    "published",
                    "incomplete",
                    "repair_required",
                    "verification_failed",
                    "invalid_response",
                    "missing_context",
                }:
                    raise ValueError(f"inspect before continuing {result.reason}")
                if result.text is None:
                    stopped = True
                elif replay:
                    replay.publish(result.text)
                else:
                    await asyncio.sleep(1)
            (folder / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    if len(rows) != (32 if replay and replay.transfer else 48) or len(
        {s["attempt"] for r in rows for s in r["steps"]}
    ) != sum(len(o.budget.receipts) for o in options.values()):
        raise ValueError("incomplete evidence")
    return rows


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    opt = p.add_mutually_exclusive_group(required=True)
    opt.add_argument("--start-local", action="store_true")
    opt.add_argument("--live-openai", action="store_true")
    p.add_argument("--credit-checked", action="store_true")
    p.add_argument("--approve-usd", type=Decimal)
    p.add_argument("--challenge", action="store_true")
    args = p.parse_args()
    if args.challenge and args.start_local:
        p.error("challenge compares remote policies")
    args.out.mkdir()
    if args.start_local:
        hw: dict[str, Any] = {}
        with serve(WEIGHTS["qwen"], 4096, "off", hw) as server:
            arm("qwen", args.out / "qwen", approved=None, local_sock=server.sock)
        (args.out / "hardware.json").write_text(json.dumps(hw))
    else:
        if not args.credit_checked or args.approve_usd != (
            Decimal("0.80") if args.challenge else Decimal(1)
        ):
            p.error("verify credit and approve the exact maximum")
        for name in EXTRA if args.challenge else CAP:
            rows = arm(name, args.out / name, approved=args.approve_usd)
            print(name, sum(Decimal(s["cost"]) for r in rows for s in r["steps"]), flush=True)  # noqa: T201


if __name__ == "__main__":
    main()
