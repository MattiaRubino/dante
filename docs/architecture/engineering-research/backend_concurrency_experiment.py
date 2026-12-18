"""EXP-02: synthetic asyncio capacity models; no DANTE/DB/network access."""
from __future__ import annotations

import asyncio
import json
import platform
import statistics
import sys
import tracemalloc
from pathlib import Path
from time import perf_counter


async def pool_model(capacity: int, gates: int) -> dict:
    """All gate holders request one nested slot at once; sample before release."""
    assert 0 < gates <= capacity
    pool = asyncio.BoundedSemaphore(capacity)
    gates_ready = asyncio.Event()
    start_nested = asyncio.Event()
    release = asyncio.Event()
    nested_attempted = asyncio.Event()
    outer = inner = attempted = 0

    async def source() -> None:
        nonlocal outer, inner, attempted
        async with pool:
            outer += 1
            if outer == gates:
                gates_ready.set()
            await start_nested.wait()
            attempted += 1
            if attempted == gates:
                nested_attempted.set()
            async with pool:
                inner += 1
                await release.wait()
                inner -= 1
            outer -= 1

    tasks = [asyncio.create_task(source()) for _ in range(gates)]
    try:
        await asyncio.wait_for(gates_ready.wait(), timeout=2)
        start_nested.set()
        await asyncio.wait_for(nested_attempted.wait(), timeout=2)
        snapshot = {"capacity": capacity, "outer_holders": outer,
                    "inner_acquired_first_wave": inner,
                    "inner_waiting": attempted - inner,
                    "no_progress_without_release_or_cancellation": inner == 0}
        if inner:
            release.set()
            await asyncio.wait_for(asyncio.gather(*tasks), timeout=2)
            snapshot["completed_without_cancellation"] = True
        else:
            snapshot["completed_without_cancellation"] = False
        return snapshot
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def fanout(n: int, k: int, mode: str) -> dict:
    """Compare task-per-item with fixed workers; trivial synthetic yield-only work."""
    active = peak_active = completed = created = 0
    async def job() -> None:
        nonlocal active, peak_active, completed
        active += 1
        peak_active = max(peak_active, active)
        await asyncio.sleep(0)
        active -= 1
        completed += 1

    tracemalloc.start()
    started = perf_counter()
    try:
        async with asyncio.TaskGroup() as tg:
            if mode == "task_per_item":
                slots = asyncio.Semaphore(k)
                async def guarded() -> None:
                    async with slots:
                        await job()
                for _ in range(n):
                    tg.create_task(guarded())
                    created += 1
            else:
                items = iter(range(n))
                async def worker() -> None:
                    for _ in items:
                        await job()
                for _ in range(min(n, k)):
                    tg.create_task(worker())
                    created += 1
        elapsed = perf_counter() - started
        _, peak = tracemalloc.get_traced_memory()
        assert completed == n and peak_active <= k
        return {"mode": mode, "tasks_created": created, "jobs_completed": completed,
                "peak_active_jobs": peak_active, "peak_traced_bytes": peak,
                "elapsed_with_tracemalloc_ms": round(elapsed * 1000, 3)}
    finally:
        tracemalloc.stop()


async def main() -> None:
    modes = ("task_per_item", "fixed_workers")
    runs = {mode: [] for mode in modes}
    for _ in range(3):
        for mode in modes:
            runs[mode].append(await fanout(10_000, 8, mode))
    result = {"experiment": "EXP-02", "scope": "synthetic asyncio only, not a DANTE benchmark",
              "python": sys.version, "platform": platform.platform(),
              "pool": [await pool_model(15, n) for n in (1, 4, 7, 8, 14, 15)],
              "fanout": runs,
              "median_peak_traced_bytes": {mode: statistics.median(r["peak_traced_bytes"] for r in rows)
                                           for mode, rows in runs.items()}}
    assert result["pool"][-1]["no_progress_without_release_or_cancellation"]
    assert all(r["completed_without_cancellation"] for r in result["pool"][:-1])
    output = Path(__file__).with_name("backend_concurrency_experiment_results.json")
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
