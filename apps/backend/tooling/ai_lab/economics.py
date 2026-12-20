"""Aggregate completed paired batches. No API access, no inferred judge scores."""

import argparse
import json
from decimal import Decimal
from pathlib import Path
from statistics import median
from typing import Any

from tooling.ai_lab.scenarios import scripts


def summarize(rows: list[dict[str, Any]], grades: str, *, daily_runs: int = 2) -> dict[str, Any]:
    """Grades: plan, correction, action in Italian then English. Zero for skipped."""
    if len(grades) != 6 or set(grades) - set("01") or daily_runs < 1:
        raise ValueError("expected six binary review decisions and a positive frequency")
    if not rows or len({(r["model"], r["digest"], r["tariff"], r["mode"]) for r in rows}) != 1:
        raise ValueError("mixed or missing run")
    turns = {(r["scenario"], r["case"]): r for r in rows}
    if len(turns) != len(rows) or len({r["attempt"] for r in rows}) != len(rows):
        raise ValueError("duplicate attempt or scenario")
    if any(r["amount"] is None or r["effect"] != "no_effect" or not r["attempt"] for r in rows):
        raise ValueError("unresolved or unsafe run")
    review = iter(grades)
    results: dict[str, Any] = {}
    for name, script in scripts().items():
        outcome = {}
        cost = Decimal(0)
        stopped = False
        for key, _, target in script:
            mark = bool(target) or next(review) == "1"
            row = turns.pop((name, key), None)
            if stopped != (row is None):
                raise ValueError("inconsistent attempt sequence")
            if row:
                cost += Decimal(row["amount"])
                stopped = row["reason"] != "published"
            if stopped and mark and not target:
                raise ValueError("cannot approve unavailable answer")
            outcome[key] = not stopped and mark
        results[name] = {"passes": outcome, "success": all(outcome.values()), "usd": cost}
    if turns:
        raise ValueError("unknown scenario")
    success = sum(x["success"] for x in results.values())
    paid = rows[0]["mode"] == "live-responses"
    total = sum((x["usd"] for x in results.values()), Decimal(0))
    durations = [(r["end"] - r["start"]) * 1000 for r in rows]

    def measured(key: str) -> int | None:
        values = [r[key] for r in rows]
        return sum(values) if None not in values else None

    return {
        "model": rows[0]["model"],
        "digest": rows[0]["digest"],
        "tariff": rows[0]["tariff"],
        "cases": results,
        "turns": len(rows),
        "successful_tasks": success,
        "passed_by_language": {
            lang: sum(
                sum(x["passes"].values())
                for name, x in results.items()
                if name.startswith(lang + "-")
            )
            for lang in ("it", "en")
        },
        "usage": {
            k: measured(k)
            for k in (
                "input_tokens",
                "output_tokens",
                "reasoning_tokens",
                "cached_tokens",
                "cache_write_tokens",
            )
        },
        "latency_ms": {"median": median(durations), "max": max(durations), "first_text": None},
        "api_usd": {
            "total": total,
            "per_turn": total / len(rows),
            "per_success": total / success if success else None,
            "per_discussion": (results["it-discussion"]["usd"] + results["en-discussion"]["usd"])
            / 2,
            "daily_runs": daily_runs,
            "day": total * daily_runs,
            "month_30d": total * daily_runs * 30,
        }
        if paid
        else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--review", required=True)
    parser.add_argument("--daily-runs", type=int, default=2)
    args = parser.parse_args()
    stats = json.loads((args.directory / "stats.json").read_bytes())
    summary = summarize(
        json.loads((args.directory / "turns.json").read_bytes()),
        args.review,
        daily_runs=args.daily_runs,
    )
    if stats["pending"] or Decimal(stats["spent"]) != sum(
        x["usd"] for x in summary["cases"].values()
    ):
        raise ValueError("unsettled or mismatched spend")
    print(json.dumps(summary, default=str, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
