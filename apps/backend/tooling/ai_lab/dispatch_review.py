"""Reconcile synthetic candidate evidence before grading. No answer key at dispatch."""

import argparse
import json
from collections import Counter
from decimal import Decimal
from math import ceil
from pathlib import Path
from statistics import median
from typing import Any

from dante.modules.intelligence.application.dispatch import Task
from dante.modules.intelligence.application.strategy import contextual, interpret
from tooling.ai_lab.deep_review import closed
from tooling.ai_lab.dispatch import ADAPTIVE, CAP, EXTRA, REVISION
from tooling.ai_lab.dispatch_cases import groups
from tooling.ai_lab.ledger import Batch
from tooling.ai_lab.routes import candidate, tariff


def review(folder: Path, marks: str) -> dict[str, Any]:
    transfer = folder.name.startswith("fresh-")
    policy = ADAPTIVE if folder.name.endswith("adaptive") else REVISION
    if len(marks) != (0 if transfer else 6) or set(marks) - set("01"):
        raise ValueError("review six open answers in IT then EN")
    grades = iter(marks)
    rows = json.loads((folder / "results.json").read_bytes())
    receipts = {}
    for model, cap in (CAP | EXTRA).get(folder.name, {}).items():
        batch = Batch.model_validate_json(
            (folder / (model + ".ledger.json")).read_bytes(), strict=True
        )
        route = candidate(model, live=True, extended=model == "luna").identity
        rate = tariff(model)
        if (
            batch.limit != Decimal(cap)
            or batch.route != route
            or batch.tariff != rate
            or sum(r.held for r in batch.entries) > batch.limit
        ):
            raise ValueError("invalid batch")
        for r in batch.entries:
            if (
                r.conflict
                or r.amount is None
                or r.amount > r.reserved
                or r.usage is None
                or r.route != route
                or r.tariff != rate
                or r.amount != rate.cost(r.usage)
                or str(r.attempt) in receipts
            ):
                raise ValueError("invalid receipt")
            receipts[str(r.attempt)] = r
    if folder.name not in (*CAP, *EXTRA, "qwen"):
        raise ValueError("unknown arm")
    refs = [
        (lang, key, c)
        for lang in ("it", "en")
        for key, seq in groups(lang, transfer=transfer).items()
        for c in seq
    ]
    spent = Decimal(0)
    routes: Counter[str] = Counter()
    elapsed = []
    ids = set()
    steps = []
    blocked = False
    previous: list[str] = []
    for row, (lang, key, case) in zip(rows, refs, strict=True):
        if (row["lang"], row["group"], row["case"]) != (lang, key, case.key):
            raise ValueError("unexpected case")
        if case == groups(lang, transfer=transfer)[key][0]:
            blocked = False
            previous.clear()
        attempts = row["steps"]
        if blocked != (row["state"] == "skipped") or len(attempts) > (
            2 if folder.name.endswith(("auto", "adaptive")) else 1
        ):
            raise ValueError("invalid continuation")
        if not blocked:
            if (
                row["revision"] != policy
                or row["elapsed"] < 0
                or not attempts
                or attempts[-1]["reason"] != row["state"]
            ):
                raise ValueError("invalid outcome")
            request = (
                contextual(case.prompt, tuple(previous))
                if policy == ADAPTIVE
                else interpret(case.prompt)
            )
            preferred = (
                "terra"
                if request.task == Task.ANALYSIS
                else "sol"
                if request.task == Task.CONSTRAINTS
                else "luna"
            )
            first = (
                preferred
                if folder.name.endswith(("auto", "adaptive"))
                else folder.name.removeprefix("fresh-")
            )
            if row["strategy"] != request.task.value or attempts[0]["model"] != first:
                raise ValueError("routing drift")
            previous.append(case.prompt)
            elapsed.append(row["elapsed"])
        elif attempts:
            raise ValueError("unexpected dispatch after interruption")
        if len(attempts) == 2 and (
            attempts[0]["reason"] not in ("incomplete", "repair_required")
            or [a["model"] for a in attempts] not in (["luna", "terra"], ["terra", "sol"])
        ):
            raise ValueError("invalid switch")
        for s in attempts:
            model = s["model"]
            amount = Decimal(s["cost"])
            if s["attempt"] in ids or s["invocation"] in ids:
                raise ValueError("duplicate attempt")
            ids.update([s["attempt"], s["invocation"]])
            if folder.name == "qwen":
                if (
                    model != "qwen"
                    or amount
                    or s["digest"] != candidate("qwen").identity.content_sha256
                ):
                    raise ValueError("unexpected local evidence")
            else:
                r = receipts.pop(s["attempt"])
                if (
                    r.usage is None
                    or r.amount != amount
                    or str(r.invocation) != s["invocation"]
                    or r.tariff != tariff(model)
                    or r.route.content_sha256 != s["digest"]
                    or (
                        r.usage.input_tokens,
                        r.usage.output_tokens,
                        r.usage.reasoning_tokens,
                        r.usage.cached_input_tokens,
                    )
                    != (s["input"], s["output"], s["reasoning"], s["cached"])
                ):
                    raise ValueError("inconsistent evidence")
            routes[model] += 1
            spent += amount
            steps.append(s)
        grade = next(grades) if not case.expected else None
        blocked = row["state"] != "published"
        if blocked:
            if grade == "1" or row.get("text") is not None:
                raise ValueError("cannot credit unpublished text")
            verdict = row["state"]
        elif grade is None:
            verdict = closed(case.key, row["text"], case.expected)
            if (
                case.key in {"capacity", "resources"}
                and row["text"].replace(" ", "").upper() == case.expected
                and verdict == "wrong"
            ):
                verdict = "format"
        else:
            verdict = "ok" if grade == "1" else "wrong"
            if grade == "1" and len(row["text"].split()) > (55 if case.key == "explain" else 45):
                verdict = "format"
        row.update(verdict=verdict, prompt=case.prompt, target=case.expected)
    if receipts:
        raise ValueError("unaccounted attempts")
    useful = [r for r in rows if r["verdict"] in ("ok", "format")]
    counts = Counter(r["verdict"] for r in rows)

    def usage(field: str) -> int | None:
        return None if any(s[field] is None for s in steps) else sum(s[field] for s in steps)

    return {
        "arm": folder.name,
        "marks": marks,
        "counts": counts,
        "routes": routes,
        "cost": str(spent),
        "cost_per_useful": str(spent / len(useful)) if useful else None,
        "useful": len(useful),
        "chat": sum(r["group"] in ("course", "launch", "train") for r in useful),
        "it": sum(r["lang"] == "it" for r in useful),
        "p50": median(elapsed),
        "p95": sorted(elapsed)[ceil(len(elapsed) * 0.95) - 1],
        "usage": {f: usage(f) for f in ("input", "output", "reasoning", "cached")},
        "rows": rows,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--review", required=True)
    a = p.parse_args()
    print(json.dumps(review(a.folder, a.review), ensure_ascii=False, indent=2))  # noqa: T201
