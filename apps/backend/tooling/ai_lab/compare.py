"""Paired synthetic dialogue and economic evidence. Explicit opt-in only."""

import argparse
import asyncio
import json
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from tooling.ai_lab.__main__ import probe, simulated_tariff
from tooling.ai_lab.hardware import WEIGHTS, serve
from tooling.ai_lab.ledger import batch_budget
from tooling.ai_lab.live import LiveResponses
from tooling.ai_lab.routes import LOCAL, PRICES, candidate, tariff
from tooling.ai_lab.scenarios import scripts
from tooling.ai_lab.transports import LocalChat

CAP = {"luna": "0.01", "terra": "0.09", "sol": "0.18", "astra": "0.72"}


@contextmanager
def observe(directory: Path) -> Iterator[None]:
    path = directory / "gpu.csv"
    with path.open("x") as file:
        p = subprocess.Popen(
            [
                "/usr/lib/wsl/lib/nvidia-smi",
                "-i",
                "0",
                "--query-gpu=timestamp,utilization.gpu,power.draw,temperature.gpu",
                "--format=csv,noheader,nounits",
                "-lms",
                "200",
            ],
            stdout=file,
        )
        try:
            time.sleep(3)
            yield
        finally:
            time.sleep(5)
            p.terminate()
            try:
                p.wait(4)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()


def gpu_stats(path: Path, start: float, end: float) -> dict[str, Any]:
    rows = []
    for line in path.read_text().splitlines():
        try:
            ts, g, w, c = line.split(",")
            rows.append(
                (
                    datetime.strptime(ts, "%Y/%m/%d %H:%M:%S.%f").astimezone().timestamp(),
                    float(g),
                    float(w),
                    float(c),
                )
            )
        except ValueError:
            continue
    active = [r for r in rows if start <= r[0] <= end]
    idle = [r[1] for r in rows if r[0] > end + 2]
    if not active or not idle:
        return {"samples": len(active)}
    run = peak = 0.0
    prev = 0.0
    for t, busy, _, _ in active:
        run = (run + t - prev if t - prev < 0.5 else 0) if busy >= 95 else 0
        peak = max(run, peak)
        prev = t if busy >= 95 else 0.0
    return {
        "samples": len(active),
        "mean": sum(r[1] for r in active) / len(active),
        "p95": sorted(r[1] for r in active)[int(len(active) * 0.95)],
        "busy_fraction": sum(r[1] >= 95 for r in active) / len(active),
        "busy_seconds": round(peak, 3),
        "idle": sum(idle) / len(idle),
        "max_c": max(r[3] for r in active),
        "watts": sum(r[2] for r in active) / len(active),
    }


async def run(name: str, directory: Path, *, paid: bool) -> None:
    await asyncio.to_thread(directory.mkdir)
    route = candidate(name, live=paid)
    rate = tariff(name) if paid else simulated_tariff(name)
    cap = Decimal(CAP[name]) if paid else Decimal("0.02")
    stats: dict[str, Any] = {}
    rows: list[dict[str, object]] = []
    with batch_budget(directory / "ledger.json", route.identity, rate, cap, create=True) as budget:

        async def test(transport: LocalChat | LiveResponses) -> None:
            for key, script in scripts().items():
                if isinstance(transport, LiveResponses):
                    transport.begin_scenario(key)
                batch = await probe(
                    route,
                    transport,
                    budget,
                    turns=len(script),
                    scenario=key,
                    pause=0 if paid else 1,
                )
                rows.extend(batch)
                (directory / "turns.json").write_text(
                    json.dumps(rows, ensure_ascii=False, indent=2)
                )
                if any(r.conflict or r.amount is None for r in budget.receipts) or any(
                    row["attempt"] is None for row in batch
                ):
                    break

        if paid:
            await test(LiveResponses(name, budget, credit_checked=True, approved_usd=cap))
        else:
            w = WEIGHTS[name]
            with serve(w, 4096, "auto" if name in {"oss20", "reason8"} else "off", stats) as server:
                with observe(directory):
                    await test(LocalChat(server.sock, w.model))
                    start, end = rows[0]["start"], rows[-1]["end"]
                    if not isinstance(start, float) or not isinstance(end, float):
                        raise ValueError("missing trial timestamps")
                    stats["sample_window"] = [start, end]
                    server.sample()
                stats["load_profile"] = gpu_stats(directory / "gpu.csv", start, end)
        stats["spent"] = str(cap - budget.available)
        stats["pending"] = sum(r.amount is None or r.conflict for r in budget.receipts)
        (directory / "stats.json").write_text(json.dumps(stats, indent=2))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("models", nargs="+", choices=(*LOCAL, *PRICES))
    p.add_argument("--out", type=Path, required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--start-local", action="store_true")
    mode.add_argument("--live-openai", action="store_true")
    p.add_argument("--credit-checked", action="store_true")
    p.add_argument("--approve-usd", type=Decimal)
    a = p.parse_args()
    if len(set(a.models)) != len(a.models) or any((n in PRICES) != a.live_openai for n in a.models):
        p.error("choose unique models of one kind")
    if a.live_openai and (
        not a.credit_checked or a.approve_usd != sum(Decimal(CAP[n]) for n in a.models)
    ):
        p.error("confirm credit and exact batch cap")
    a.out.mkdir(exist_ok=False)
    for n in a.models:
        print(n, flush=True)  # noqa: T201
        asyncio.run(run(n, a.out / n, paid=a.live_openai))
        if a.live_openai and json.loads((a.out / n / "stats.json").read_text())["pending"]:
            break


if __name__ == "__main__":
    main()
