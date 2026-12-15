"""Profile existing Chromium journeys on a fresh disposable stack."""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "feature/timeline-temporal-operational"
CASES = {
    "move": "Activity card move uses coordinated",
    "OBJ-08": "V2-OBJ-08 ",
    "OBJ-12": "V2-OBJ-12 ",
    "sessions-100": "One hundred real configured parts",
    "P2-A01": "V2-P2-A01 ",
    "P2-E01": "V2-P2-E01 ",
}
SPECS = (
    "schedule-placement-forms",
    "temporal-objective-recording",
    "temporal-session-recording-editor",
    "temporal-stateful-personas",
)
DATABASE_COUNTERS = (
    "calls",
    "executionMs",
    "rows",
    "blocksRead",
    "blocksHit",
    "tempWritten",
)


def command(*args: str) -> str:
    return subprocess.check_output(args, cwd=ROOT, text=True, timeout=30).strip()


def revision() -> dict:
    diff = subprocess.check_output(["git", "diff", "HEAD", "--binary"], cwd=ROOT)
    digest = hashlib.sha256(diff)
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"], cwd=ROOT
    )
    for path in sorted(filter(None, untracked.split(b"\0"))):
        item = ROOT / os.fsdecode(path)
        digest.update(path + b"\0")
        digest.update(hashlib.sha256(item.read_bytes()).digest())
    return {
        "branch": command("git", "branch", "--show-current"),
        "sha": command("git", "rev-parse", "HEAD"),
        "tree": command("git", "rev-parse", "HEAD^{tree}"),
        "localDelta": digest.hexdigest(),
        "clean": not bool(diff or untracked),
    }


def distribution(numbers: list[float]) -> dict:
    values = sorted(numbers)
    if not values:
        return {"n": 0}
    return {
        "n": len(values),
        "median": round(statistics.median(values), 2),
        "p95": round(values[math.ceil(0.95 * len(values)) - 1], 2),
        "max": round(values[-1], 2),
    }


def database_delta(before: dict | None, after: dict | None) -> dict | None:
    if before is None or not after or before.keys() - after.keys():
        return None
    changed = {}
    for query, values in after.items():
        previous = before.get(query, [0] * len(values))
        delta = [round(a - b, 3) for a, b in zip(values, previous, strict=True)]
        if min(delta) < 0:
            return None
        if delta[0]:
            changed[query] = dict(zip(DATABASE_COUNTERS, delta, strict=True))
    if not changed:
        return None
    return {
        "totals": {
            key: round(sum(row[key] for row in changed.values()), 3)
            for key in DATABASE_COUNTERS
        },
        "byQueryId": changed,
    }


def summarize(sample: dict) -> dict:
    routes = defaultdict(list)
    timings = defaultdict(list)
    visits = defaultdict(Counter)
    window_ends = defaultdict(list)
    for req in sample["requests"]:
        key = req["method"] + " " + req["route"]
        routes[key].append(req)
        visits[req["document"]][key] += 1
        if (
            key == "GET timeline/window"
            and req["ms"] is not None
            and not req["failed"]
            and 200 <= (req["status"] or 0) < 300
        ):
            window_ends[req["document"]].append(req["start"] + req["ms"])
    origins = {e["origin"] for e in sample["ui"] if e["name"] == "home-document"}
    first = min(origins, default=None)
    for event in sample["ui"]:
        name = event["name"]
        if name == "home-document":
            continue
        timings[name].append(event["ms"])
        if name in ("timeline-ready", "timeline-ready-frame", "fcp") and origins:
            suffix = "-first" if event["origin"] == first else "-repeat"
            timings[name + suffix].append(event["ms"])
    expected = {
        key.removesuffix("-input"): len(v)
        for key, v in timings.items()
        if key.endswith("-input")
    }
    expected["timeline-ready"] = len(sample["documents"])
    coverage = {
        key: {
            "expected": count,
            "dom": len(timings[key]),
            "frame": len(timings[key + "-frame"]),
        }
        for key, count in expected.items()
    }
    db = database_delta(sample.pop("dbStart"), sample.pop("dbEnd"))
    families = sample.pop("dbFamilies", {})
    if db is not None:
        for query, values in db["byQueryId"].items():
            values["family"] = families.get(query, "other")
    return {
        "coverage": coverage,
        "uiMs": {key: distribution(v) for key, v in timings.items()},
        "temporalHttp": {
            key: {
                "count": len(group),
                "distinctResources": len({r["resource"] for r in group})
                if all("resource" in r for r in group)
                else None,
                "successMs": distribution(
                    [
                        r["ms"]
                        for r in group
                        if r["ms"] is not None
                        and not r["failed"]
                        and 200 <= (r["status"] or 0) < 300
                    ]
                ),
                "unfinishedOrFailed": sum(
                    r["ms"] is None or r["failed"] for r in group
                ),
                "httpErrors": sum((r["status"] or 0) >= 400 for r in group),
                "bodyBytesObserved": sum(r["bytes"] or 0 for r in group),
                "unknownSizes": sum(r["bytes"] is None for r in group),
            }
            for key, group in routes.items()
        },
        "visits": [
            {
                "document": i,
                "navigationMs": start,
                "firstWindowResponseMs": round(min(window_ends[i]) - start, 2)
                if window_ends[i]
                else None,
                "requests": sum(visits[i].values()),
                "paths": visits[i],
            }
            for i, start in enumerate(sample["documents"], 1)
        ],
        "postgres": db,
        "samples": sample,
    }


def main() -> int:
    before = revision()
    if before["branch"] != BRANCH:
        raise SystemExit("Expected " + BRANCH)
    for exe in ("docker", "pnpm", "uv", "node"):
        if not shutil.which(exe):
            raise SystemExit("Missing " + exe)
    docker = command("docker", "info", "--format", "{{.ServerVersion}}")
    image = "dante-postgres-local:18.6"
    if subprocess.run(
        ["docker", "image", "inspect", image],
        cwd=ROOT,
        capture_output=True,
        check=False,
    ).returncode:
        subprocess.run(
            [
                "docker",
                "compose",
                "-f",
                "infra/compose/local.yaml",
                "build",
                "postgres",
            ],
            cwd=ROOT,
            check=True,
        )
    root = ROOT / "temp"
    root.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="timeline-baseline.", dir=root))
    print("OUTPUT", out, flush=True)
    print("CANDIDATE", before, flush=True)
    env = os.environ.copy()
    env.pop("DANTE_E2E_PREBUILT_WEB", None)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env.update(
        DANTE_E2E_CONTROL_ID=str(uuid.uuid4()),
        DANTE_E2E_WEB_PORT=str(port),
        DANTE_TIMELINE_BASELINE=str(out),
        DANTE_E2E_PER_STACK_WORKERS="1",
    )
    args = [
        "pnpm",
        "--filter",
        "@dante/web",
        "exec",
        "playwright",
        "test",
        "--config",
        "playwright.auth.config.ts",
        "--project",
        "chromium",
        "--workers",
        "1",
        "--retries",
        "0",
        "--trace",
        "off",
        "--output",
        str(out / "local-results"),
        *("e2e/auth/" + f + ".spec.ts" for f in SPECS),
        "--grep",
        "|".join(CASES.values()),
    ]
    inventory = subprocess.check_output(
        [*args, "--list"], cwd=ROOT, env=env, text=True, timeout=90
    )
    print(inventory, flush=True)
    if inventory.count("[chromium]") != len(CASES) or any(
        inventory.count(title) != 1 for title in CASES.values()
    ):
        raise SystemExit(
            "Review changed Chromium inventory before collecting a comparison."
        )
    report = {
        "schema": 2,
        "started": datetime.now(timezone.utc).isoformat(),
        "before": before,
        "system": platform.system(),
        "kernel": platform.release(),
        "arch": platform.machine(),
        "logicalCpus": os.cpu_count(),
        "memoryBytes": os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"),
        "node": command("node", "-v"),
        "pnpm": command("pnpm", "-v"),
        "docker": docker,
        "postgresImage": command(
            "docker", "image", "inspect", image, "--format", "{{.Id}}"
        ),
        "playwright": command(
            "pnpm", "--filter", "@dante/web", "exec", "playwright", "--version"
        ),
        "build": "vite production",
        "timezone": "Europe/Rome",
        "workers": 1,
        "cases": {},
    }
    start = time.monotonic()
    with (
        (out / "local-console.log").open("w") as log,
        subprocess.Popen(
            args,
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        ) as process,
    ):
        assert process.stdout is not None
        for line in process.stdout:
            if "full-stack ready" in line:
                report["stackReadySeconds"] = round(time.monotonic() - start, 2)
            log.write(line)
            log.flush()
            print(line, end="", flush=True)
        code = process.wait()
    report.update(
        exitCode=code, totalSeconds=round(time.monotonic() - start, 2), after=revision()
    )
    gaps = []
    for case in CASES:
        path = out / (case + ".json")
        if not path.exists():
            gaps.append(case + " missing")
            continue
        data = summarize(json.loads(path.read_text()))
        report["cases"][case] = data
        if data["postgres"] is None:
            gaps.append(case + " PostgreSQL unavailable")
        if not data["temporalHttp"]:
            gaps.append(case + " missing Temporal HTTP measurements")
        if not data["uiMs"].get("timeline-ready-first", {}).get("n"):
            gaps.append(case + " missing first Home measurement")
        if not data["uiMs"].get("timeline-ready-repeat", {}).get("n"):
            gaps.append(case + " missing repeat Home measurement")
        for action, counts in data["coverage"].items():
            if (
                counts["dom"] != counts["expected"]
                or counts["frame"] != counts["expected"]
            ):
                print("COVERAGE", case, action, counts)
        if case == "move" and not data["uiMs"].get("move", {}).get("n"):
            gaps.append("Missing card move before reload")
        if case == "OBJ-12":
            for action, count in (
                ("objective", 6),
                ("objective-correction", 1),
                ("inspector-rail", 3),
            ):
                if data["uiMs"].get(action, {}).get("n", 0) < count:
                    gaps.append(case + " incomplete " + action)
        if case == "move" and data["uiMs"].get("day-select", {}).get("n", 0) < 4:
            gaps.append("Incomplete day navigation")
        if not data["samples"]["final"]:
            gaps.append(case + " missing browser counters")
        print(
            case,
            "Home ms",
            data["uiMs"].get("timeline-ready"),
            "requests",
            len(data["samples"]["requests"]),
        )
    if before != report["after"] or not before["clean"]:
        gaps.append("Mixed or modified sources")
    report["gaps"] = gaps
    target = out / "TIMELINE_BASELINE.json"
    target.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for gap in gaps:
        print("CHECK", gap)
    print("REPORT", target, flush=True)
    return code or (2 if gaps else 0)


if __name__ == "__main__":
    sys.exit(main())
