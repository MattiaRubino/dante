"""Audit one frozen run. Review trade-off and calendar recap IT then EN by hand."""

import argparse
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path
from statistics import median
from typing import Any

from tooling.ai_lab.deep import GROUPS
from tooling.ai_lab.deep_cases import deep_scripts


def closed(case: str, text: str, expected: str) -> str:
    """Conservative normalization. Keep usable but off-contract responses separate."""
    raw = text.strip()
    value = raw.casefold().rstrip(".")
    goal = expected.casefold()
    if not expected:
        raise ValueError("review required")
    if expected.startswith("{"):
        wanted = json.loads(expected)

        def unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
            if len(dict(items)) != len(items):
                raise ValueError("duplicate key")
            return dict(items)

        try:
            actual = json.loads(
                re.sub(r"^\x60{3}(?:json)?\s*|\x60{3}$", "", raw), object_pairs_hook=unique
            )
        except ValueError:
            return "wrong"
        if not isinstance(actual, dict) or any(
            type(actual.get(k)) is not type(v) or actual[k] != v for k, v in wanted.items()
        ):
            return "wrong"
        if actual.keys() == wanted.keys() and raw.startswith("{") and raw.endswith("}"):
            return "ok"
        return "format" if set(actual) - set(wanted) <= {"question", "note", "message"} else "wrong"
    if value == goal:
        return "ok"
    clean = value.replace("**", "").replace("`", "").strip().rstrip(".")
    if clean == goal:
        return "format"
    if case == "profile" and re.fullmatch(
        r"(?:(?:confermo(?: il)?|confermato|confirmed)[: ]+)?(?:progetto|project)[: ]+iris(?: confermato| confirmed)?",
        clean,
    ):
        return "format"
    if case == "memory":
        name, project, deadline = goal.split(",")
        compact = clean.replace(",", "").replace(" ", "")
        if compact in {
            name + prefix + project + time
            for prefix in ("", "project", "progetto")
            for time in (deadline, deadline.replace(":", ""))
        }:
            return "format"
    if case == "order" and re.match(r"[a-f](?: *[a-f]){5}\b", clean):
        orders = re.findall(r"\b[a-f](?: *[a-f]){5}\b", clean)
        if [o.replace(" ", "") for o in orders] == [goal]:
            return "format"
    if goal.isdecimal() and re.fullmatch(goal + r"\s*(?:min|minuti|minutes|euro|euros)", clean):
        return "format"
    return "wrong"


def review(path: Path, marks: str) -> dict[str, Any]:
    if len(marks) != 4 or set(marks) - set("01"):
        raise ValueError("four open grades required")
    bits = iter(marks)
    evidence = []
    cost = Decimal(0)
    attempts = set()
    routes = set()
    for group in GROUPS:
        catalog = deep_scripts(group)
        record = json.loads((path / (group + ".json")).read_bytes())
        digest = hashlib.sha256(json.dumps(catalog, ensure_ascii=False).encode()).hexdigest()
        ledger = json.loads((path / (group + ".ledger.json")).read_bytes())
        entries = {r["attempt"]: r for r in ledger["entries"]}
        rows = record["rows"]
        if (
            record["digest"] != digest
            or record["pending"]
            or len(rows) != len(entries)
            or len(entries) != len(ledger["entries"])
        ):
            raise ValueError("incomplete evidence")
        total = Decimal(0)
        index = 0
        for key, script in catalog.items():
            stopped = False
            for case, prompt, target in script:
                grade = None if target else next(bits)
                entry: dict[str, Any] = {
                    "group": group,
                    "case": case,
                    "prompt": prompt,
                    "target": target,
                }
                evidence.append(entry)
                if stopped:
                    if grade == "1":
                        raise ValueError("cannot approve skipped response")
                    entry["verdict"] = "skipped"
                    continue
                row = rows[index]
                index += 1
                attempt = row["attempt"]
                r = entries[attempt]
                routes.add((row["digest"], row["model"], row["tariff"]))
                if (
                    not attempt
                    or attempt in attempts
                    or r["conflict"]
                    or r["amount"] is None
                    or r["amount"] != row["amount"]
                    or r["route"]["content_sha256"] != row["digest"]
                    or row["effect"] != "no_effect"
                    or row["scenario"] != key
                    or row["case"] != case
                ):
                    raise ValueError("mismatched evidence")
                if (
                    r["model"] != row["model"]
                    or r["tariff"]["version"] != row["tariff"]
                    or r["route"]["revision"] != row["route"]
                    or any(
                        r["usage"][key_usage]
                        != row["cached_tokens" if key_usage == "cached_input_tokens" else key_usage]
                        for key_usage in (
                            "input_tokens",
                            "output_tokens",
                            "reasoning_tokens",
                            "cached_input_tokens",
                            "cache_write_tokens",
                        )
                    )
                ):
                    raise ValueError("inconsistent usage")
                attempts.add(attempt)
                total += Decimal(row["amount"])
                stopped = row["reason"] != "published"
                if stopped and grade == "1":
                    raise ValueError("cannot approve failed response")
                entry.update(row)
                entry["verdict"] = (
                    "incomplete"
                    if stopped
                    else closed(case, row["response"], target)
                    if target
                    else "ok"
                    if grade == "1"
                    else "wrong"
                )
        if (
            index != len(rows)
            or total != Decimal(record["spent"])
            or total > Decimal(ledger["limit"])
        ):
            raise ValueError("unreconciled batch")
        cost += total
    if len(routes) != 1:
        raise ValueError("mixed routes")
    sent = [r for r in evidence if "attempt" in r]
    durations = [r["end"] - r["start"] for r in sent]

    def counts(items: list[dict[str, Any]]) -> dict[str, int]:
        return {
            k: sum(r["verdict"] == k for r in items)
            for k in ("ok", "format", "wrong", "incomplete", "skipped")
        }

    usage = {}
    for k in (
        "input_tokens",
        "output_tokens",
        "reasoning_tokens",
        "cached_tokens",
        "cache_write_tokens",
    ):
        values = [r[k] for r in sent]
        usage[k] = sum(values) if None not in values else None
    return {
        "results": evidence,
        "marks": marks,
        "counts": counts(evidence),
        "groups": {g: counts([r for r in evidence if r["group"] == g]) for g in GROUPS},
        "cost": str(cost),
        "calls": len(sent),
        "median": median(durations),
        "max": max(durations),
        "usage": usage,
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("--review", required=True)
    a = p.parse_args()
    print(json.dumps(review(a.directory, a.review), ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
