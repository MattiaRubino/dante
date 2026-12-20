"""Second, fixed development run. No selection policy, no domain tools."""

import argparse
import asyncio
import hashlib
import json
from contextlib import nullcontext
from decimal import Decimal
from pathlib import Path
from typing import Any

from tooling.ai_lab.__main__ import probe, simulated_tariff
from tooling.ai_lab.compare import gpu_stats, observe
from tooling.ai_lab.deep_cases import deep_scripts
from tooling.ai_lab.hardware import WEIGHTS, serve
from tooling.ai_lab.ledger import batch_budget
from tooling.ai_lab.live import LiveResponses
from tooling.ai_lab.routes import LOCAL, PRICES, candidate, tariff
from tooling.ai_lab.transports import LocalChat

GROUPS = ("it-day", "en-day", "it-hard", "en-hard")
CAP = {
    k: Decimal(v)
    for k, v in zip(
        ("luna", "terra", "sol", "astra"), ("0.01", "0.08", "0.16", "0.62"), strict=True
    )
}


EXTENDED = {"luna": Decimal("0.011"), "terra": Decimal("0.11"), "sol": Decimal("0.22")}


def run(name: str, root: Path, *, paid: bool, extended: bool = False) -> bool:
    path = root / name
    path.mkdir()
    stats: dict[str, Any] = {}
    route = candidate(name, live=paid, extended=extended)
    rate = tariff(name) if paid else simulated_tariff(name)
    cap = (EXTENDED if extended else CAP)[name] if paid else Decimal("0.02")
    start = end = 0.0
    local = (
        nullcontext(None)
        if paid
        else serve(WEIGHTS[name], 4096, "auto" if name in {"oss20", "reason8"} else "off", stats)
    )
    with local as server, observe(path) if server else nullcontext():
        for group in GROUPS:
            cases = deep_scripts(group)
            digest = hashlib.sha256(json.dumps(cases, ensure_ascii=False).encode()).hexdigest()
            with batch_budget(
                path / (group + ".ledger.json"), route.identity, rate, cap, create=True
            ) as budget:
                transport = (
                    LocalChat(server.sock, WEIGHTS[name].model)
                    if server
                    else LiveResponses(
                        name,
                        budget,
                        credit_checked=True,
                        approved_usd=cap,
                        deep_group=group,
                        extended=extended,
                    )
                )
                rows: list[dict[str, Any]] = []
                for key, script in cases.items():
                    if isinstance(transport, LiveResponses):
                        transport.begin_scenario(key)
                    batch = asyncio.run(
                        probe(
                            route,
                            transport,
                            budget,
                            scenario=key,
                            deep_group=group,
                            turns=len(script),
                            pause=1 if server else 0,
                        )
                    )
                    rows.extend(batch)
                    if not start:
                        start = rows[0]["start"]
                    end = rows[-1]["end"]
                    pending = any(r.conflict or r.amount is None for r in budget.receipts)
                    result = {
                        "digest": digest,
                        "rows": rows,
                        "spent": str(cap - budget.available),
                        "pending": pending,
                    }
                    (path / (group + ".json")).write_text(
                        json.dumps(result, ensure_ascii=False, indent=2)
                    )
                    if paid and (pending or not rows[-1]["attempt"]):
                        return False
                print(name, group, len(rows), result["spent"], flush=True)  # noqa: T201
            if server:
                server.sample()
    if not paid:
        stats["profile"] = gpu_stats(path / "gpu.csv", start, end)
    (path / "summary.json").write_text(json.dumps(stats, indent=2))
    return True


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("models", nargs="+", choices=(*LOCAL, *PRICES))
    p.add_argument("--out", type=Path, required=True)
    opt = p.add_mutually_exclusive_group(required=True)
    opt.add_argument("--start-local", action="store_true")
    opt.add_argument("--live-openai", action="store_true")
    p.add_argument("--credit-checked", action="store_true")
    p.add_argument("--extended", action="store_true")
    p.add_argument("--approve-usd", type=Decimal)
    a = p.parse_args()
    if len(set(a.models)) != len(a.models) or any((n in PRICES) != a.live_openai for n in a.models):
        p.error("unique models from one channel required")
    if a.extended and (not a.live_openai or any(n not in EXTENDED for n in a.models)):
        p.error("extended profile unavailable")
    caps = EXTENDED if a.extended else CAP
    if a.live_openai and (
        not a.credit_checked or a.approve_usd != sum(caps[n] * len(GROUPS) for n in a.models)
    ):
        p.error("confirm credit and exact ceiling")
    a.out.mkdir()
    for name in a.models:
        if not run(name, a.out, paid=a.live_openai, extended=a.extended):
            raise SystemExit("inspect before any further dispatch")


if __name__ == "__main__":
    main()
