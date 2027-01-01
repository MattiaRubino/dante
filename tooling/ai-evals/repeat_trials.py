"""Repeat a reviewed offline selection in clean processes and append independent grades."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import distributions, version
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from uuid import uuid4
from zoneinfo import TZPATH

import execution_index as ix
import pytest
from qualification import fingerprint
from scenario_plan import compile_plan

Document = dict[str, Any]


def save(path: Path, payload: Document) -> str:
    """Exclusive creation. The next stage also checks the digest and the source."""
    digest = fingerprint(payload)
    with path.open("x", encoding="utf-8") as file:
        json.dump({"sha256": digest, "payload": payload}, file, sort_keys=True, allow_nan=False)
    return digest


def read(path: Path) -> Document:
    data = ix.read_report(path)
    if (
        set(data) != {"sha256", "payload"}
        or not isinstance(data["payload"], dict)
        or data["sha256"] != fingerprint(data["payload"])
    ):
        raise ValueError("invalid trial artifact")
    return data["payload"]


def runtime() -> Document:
    rules = next((path for root in TZPATH if (path := Path(root) / "tzdata.zi").is_file()), None)
    return {
        "python": sys.version,
        "pytest": pytest.__version__,
        "coverage": version("coverage"),
        "platform": sys.platform,
        "dependencies": fingerprint(sorted((d.name, d.version) for d in distributions())),
        "zone": "UTC",
        "zone_rules": sha256(rules.read_bytes()).hexdigest() if rules else version("tzdata"),
    }


@dataclass(frozen=True)
class Selection:
    spec: Document
    groups: dict[str, tuple[ix.Witness, ...]]

    @classmethod
    def load(cls, scope: str, repetitions: int, seed: int) -> Selection:
        if (
            type(repetitions) is not int
            or repetitions < 1
            or type(seed) is not int
            or not 0 <= seed < 2**32
        ):
            raise ValueError("invalid repetition count or hash seed")
        prefix, sep, _ = scope.partition("-")
        plan, selected = compile_plan((prefix,), scope if sep else None)
        groups = {
            g: tuple(w for w in selected if w.link.path.startswith(folder))
            for g, folder in ix.GROUPS.items()
        }
        groups = {g: ws for g, ws in groups.items() if ws}
        commit, dirty = ix.revision()
        if dirty or not groups:
            raise ValueError("expected a clean source with executable obligations")
        spec = {
            "schema": "dante-offline-case-v1",
            "scope": scope,
            "commit": commit,
            "repetitions": repetitions,
            "python_hash_seed": seed,
            "runtime": runtime(),
            "groups": list(groups),
            "plan": plan,
        }
        return cls(spec, groups)

    @property
    def digest(self) -> str:
        return fingerprint(self.spec)

    def verify_source(self) -> None:
        if ix.revision() != (self.spec["commit"], False):
            raise ValueError("source changed during trial")


class State:
    """Capture only opaque disposable identities, never fixture objects, DSNs or exception text."""

    def __init__(self) -> None:
        self.databases: dict[str, dict[str, str]] = {}
        self.failures: dict[str, int] = {}

    @pytest.hookimpl(trylast=True)
    def pytest_runtest_setup(self, item: pytest.Item) -> None:
        if not isinstance(item, pytest.Function):
            return
        db: Any = item.funcargs.get("provisioned_database")
        if db is not None:
            self.databases[fingerprint(item.nodeid)] = {
                "cluster": fingerprint(db.cluster.container_name),
                "database": fingerprint(db.name),
                "stage": "migrated" if "migrated_database" in item.funcargs else "provisioned",
            }

    def pytest_runtest_makereport(self, item: pytest.Item, call: pytest.CallInfo[Any]) -> None:
        if (
            call.when == "call"
            and call.excinfo is not None
            and call.excinfo.errisinstance(AssertionError)
        ):
            frame = call.excinfo.traceback[-1]
            if Path(str(frame.path)).resolve() == item.path.resolve():
                self.failures[fingerprint(item.nodeid)] = frame.lineno + 1


def worker(selection: Selection, group: str, run: str, path: Path) -> None:
    """One pytest interpreter and fixture lifetime per group per repetition."""
    inputs = selection.spec
    if os.getenv("PYTHONHASHSEED") != str(inputs["python_hash_seed"]) or os.getenv("TZ") != "UTC":
        raise ValueError("unexpected worker environment")
    prefix = inputs["scope"].partition("-")[0]
    selectors = {
        t["target"]: t["selectors"] for t in inputs["plan"]["traces"].values() if t["selectors"]
    }
    state = State()
    probe = ix.Observation(selection.groups[group], run=run)
    start_cpu = time.process_time_ns()
    report = ix.execute_group(group, selectors, probe, state)[prefix]
    cpu_ns = time.process_time_ns() - start_cpu
    commit, dirty = ix.revision()
    report.update(
        group=group,
        catalog=prefix,
        revision=commit,
        dirty=dirty,
        python=sys.version,
        pytest=pytest.__version__,
    )
    save(
        path,
        {
            "case": selection.digest,
            "report": report,
            "databases": state.databases,
            "process_cpu_ns": cpu_ns,
            "failed_assertions": state.failures,
        },
    )


def collect(selection: Selection, group: str, number: int) -> Document:
    inputs = selection.spec
    run = uuid4().hex
    with TemporaryDirectory(prefix="dante-trial-") as directory:
        root = Path(directory)
        path = root / "observed.json"
        # Do not inherit pytest selectors or reuse caches from another repetition.
        env = dict(
            os.environ,
            TZ="UTC",
            PYTHONHASHSEED=str(inputs["python_hash_seed"]),
            TMPDIR=directory,
            PYTEST_ADDOPTS=f"-o cache_dir={root / 'cache'}",
        )
        env.pop("PYTEST_PLUGINS", None)
        args = [
            sys.executable,
            str(Path(__file__).resolve()),
            "worker",
            inputs["scope"],
            str(inputs["repetitions"]),
            str(inputs["python_hash_seed"]),
            selection.digest,
            group,
            run,
            str(path),
        ]
        cwd = ix.PROJECT / "apps/backend" if group == "backend" else ix.PROJECT
        started = datetime.now(UTC).isoformat()
        begin = time.monotonic_ns()
        try:
            code = subprocess.run(args, cwd=cwd, env=env, check=False).returncode
        except OSError:
            code = None
        elapsed = time.monotonic_ns() - begin
        try:
            observation = read(path)
        except (ValueError, TypeError, OSError, RecursionError):
            observation = None
        return {
            "case": selection.digest,
            "number": number,
            "group": group,
            "run": run,
            "started_utc": started,
            "elapsed_ns": elapsed,
            "worker_exit": code,
            "sandbox": fingerprint(directory),
            "observation": observation,
        }


def token(value: object, length: int = 64) -> bool:
    return (
        isinstance(value, str)
        and len(value) == length
        and re.fullmatch("[0-9a-f]+", value) is not None
    )


@dataclass
class Isolation:
    runs: set[str]
    sandboxes: set[str]
    clusters: set[str]
    databases: set[str]

    def check(self, attempt: Document, selected: tuple[ix.Witness, ...]) -> None:
        run = attempt["run"]
        root = attempt["sandbox"]
        elapsed = attempt["elapsed_ns"]
        started = datetime.fromisoformat(attempt["started_utc"])
        if (
            not token(run, 32)
            or run in self.runs
            or not token(root)
            or root in self.sandboxes
            or type(elapsed) is not int
            or elapsed < 0
            or started.tzinfo != UTC
        ):
            raise ValueError("invalid or reused process state")
        self.runs.add(run)
        self.sandboxes.add(root)
        result = attempt["observation"]
        if result is None:
            return
        if (
            result["case"] != attempt["case"]
            or result["report"]["run"] != run
            or result["report"]["group"] != attempt["group"]
        ):
            raise ValueError("wrong worker binding")
        if type(result["process_cpu_ns"]) is not int or result["process_cpu_ns"] < 0:
            raise ValueError("invalid process consumption")
        states = result["databases"]
        by_id = {p: w.link.path for w in selected for p in w.link.required}
        clusters = set()
        for parameter, state in states.items():
            db = state["database"]
            cluster = state["cluster"]
            if (
                parameter not in by_id
                or not token(cluster)
                or cluster in self.clusters
                or not token(db)
                or db in self.databases
                or state["stage"] not in ("migrated", "provisioned")
            ):
                raise ValueError("invalid or reused PostgreSQL state")
            clusters.add(cluster)
            self.databases.add(db)
        self.clusters.update(clusters)
        if result["report"]["complete"] and any(
            "/integration/" in path and p not in states for p, path in by_id.items()
        ):
            raise ValueError("missing PostgreSQL setup evidence")


def assess_group(selection: Selection, attempt: Document) -> Document:
    """Only independent, successful observations count. Failures are not product diagnoses."""
    group = attempt["group"]
    selected = selection.groups[group]
    result = attempt["observation"]
    prefix = selection.spec["scope"].partition("-")[0]
    passed = False
    failed: dict[str, int] = {}
    observations: dict[str, set[str]] = {}
    if result is not None:
        report = result["report"]
        failed = result["failed_assertions"]
        passed = (
            type(attempt["worker_exit"]) is int
            and attempt["worker_exit"] == 0
            and not failed
            and ix.review_reports([report], prefix, selected, (selection.spec["commit"], False))
        )
        for record in report["attempts"]:
            observations[record["parameter_sha256"]] = {
                o["witness"] for o in record["observations"] if o["reached"] is True
            }
    facts: Document = {}
    for parameter, trace in selection.spec["plan"]["traces"].items():
        if not trace["target"].startswith(ix.GROUPS[group]):
            continue
        for identity in trace["witnesses"]:
            line = selection.spec["plan"]["witnesses"][identity]["line"]
            reached = identity in observations.get(parameter, set())
            if reached and failed.get(parameter) == line:
                reason = "assertion_failed"
            elif not reached:
                reason = "missing_observation"
            elif not passed:
                reason = "incomplete_group"
            else:
                reason = "observed_and_passed"
            facts.setdefault(identity, {})[parameter] = reason
    return facts


def assess(selection: Selection, folder: Path, stable_order: bool = False) -> Document:
    spec = selection.spec
    case = selection.digest
    isolation = Isolation(set(), set(), set(), set())
    if stable_order and spec["repetitions"] < 2:
        raise ValueError("order comparison requires repetitions")
    baseline: dict[str, dict[str, int]] = {}
    grades = []
    attempts = []
    for number in range(1, spec["repetitions"] + 1):
        facts: Document = {}
        for group in selection.groups:
            attempt = read(folder / f"{number}-{group}.json")
            if (
                attempt["case"] != case
                or attempt["group"] != group
                or type(attempt["number"]) is not int
                or attempt["number"] != number
            ):
                raise ValueError("attempt outside scheduled position")
            isolation.check(attempt, selection.groups[group])
            attempts.append(fingerprint(attempt))
            current = assess_group(selection, attempt)
            if stable_order:
                result = attempt["observation"]
                positions = (
                    {}
                    if not result
                    else {
                        a["parameter_sha256"]: a["position"] for a in result["report"]["attempts"]
                    }
                )
                first = baseline.setdefault(group, positions)
                for outcomes_by_parameter in current.values():
                    for pin, reason in outcomes_by_parameter.items():
                        if reason == "observed_and_passed" and first.get(pin) != positions[pin]:
                            outcomes_by_parameter[pin] = "order_not_reproduced"
            facts.update(current)
        obligations = []
        for key, row in spec["plan"]["cases"].items():
            for contract, rule in row["obligations"].items():
                outcomes = {proof: facts[proof] for proof in rule["proofs"]}
                reasons = {v for items in outcomes.values() for v in items.values()}
                if row["deferred"]:
                    status = "NOT_RUN"
                elif "assertion_failed" in reasons:
                    status = "FAIL"
                elif reasons == {"observed_and_passed"}:
                    status = "PASS"
                else:
                    status = "INCONCLUSIVE"
                obligations.append(
                    {
                        "scenario": key,
                        "contract": contract,
                        "status": status,
                        "observations": outcomes,
                        "deferred": row["deferred"],
                    }
                )
        grades.append({"number": number, "obligations": obligations})
    return {
        "schema": "dante-offline-assessment-v1",
        "case": case,
        "attempts": attempts,
        "criterion": "all-required-assertions-stable-order-v1"
        if stable_order
        else "all-required-assertions-v1",
        "criterion_source": spec["commit"],
        "repetitions": grades,
    }


def record_grade(
    selection: Selection, folder: Path, number: int, *, stable_order: bool = False
) -> bool:
    """Bind the whole ordered sample to its predecessor. Never replace a grade or an attempt."""
    if number < 1:
        raise ValueError("invalid assessment number")
    if fingerprint(read(folder / "case.json")) != selection.digest:
        raise ValueError("stale plan or environment")
    current = assess(selection, folder, stable_order)
    previous = None
    for i in range(1, number):
        past = read(folder / f"grade-{i}.json")
        if (
            past["previous"] != previous
            or past["number"] != i
            or past["case"] != selection.digest
            or current["attempts"] != past["attempts"]
        ):
            raise ValueError("broken assessment history")
        previous = fingerprint(past)
    selection.verify_source()
    current.update(previous=previous, number=number)
    digest = save(folder / f"grade-{number}.json", current)
    counts: dict[str, int] = {}
    for grade in current["repetitions"]:
        for obligation in grade["obligations"]:
            key = obligation["status"]
            counts[key] = counts.get(key, 0) + 1
    print(json.dumps({"assessment": digest, "obligation_trials": counts}, sort_keys=True))
    return bool(counts.get("PASS")) and set(counts) <= {"PASS", "NOT_RUN"}


def run(selection: Selection, folder: Path) -> bool:
    folder.mkdir(mode=0o700)
    save(folder / "case.json", selection.spec)
    for i in range(1, selection.spec["repetitions"] + 1):
        for group in selection.groups:
            selection.verify_source()
            attempt = collect(selection, group, i)
            save(folder / f"{i}-{group}.json", attempt)
    return record_grade(selection, folder, 1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    start = commands.add_parser("run")
    start.add_argument("scope", help="one reviewed catalog or executable scenario")
    start.add_argument("folder", type=Path)
    start.add_argument("--repeat", type=int, required=True)
    start.add_argument(
        "--seed", type=int, default=0, help="Python hash seed, not provider determinism"
    )
    grade = commands.add_parser("regrade")
    grade.add_argument("folder", type=Path)
    grade.add_argument("number", type=int)
    grade.add_argument(
        "--stable-order",
        action="store_true",
        help="also require each parameter to keep its original execution position",
    )
    child = commands.add_parser("worker")
    child.add_argument("scope")
    child.add_argument("repeat", type=int)
    child.add_argument("seed", type=int)
    child.add_argument("digest")
    child.add_argument("group", choices=ix.GROUPS)
    child.add_argument("run")
    child.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.action == "regrade":
        spec = read(args.folder / "case.json")
        selection = Selection.load(spec["scope"], spec["repetitions"], spec["python_hash_seed"])
        return (
            0
            if record_grade(selection, args.folder, args.number, stable_order=args.stable_order)
            else 1
        )
    selection = Selection.load(args.scope, args.repeat, args.seed)
    if args.action == "worker":
        if selection.digest != args.digest or not token(args.run, 32):
            parser.error("unexpected plan or run")
        worker(selection, args.group, args.run, args.path)
        return 0
    return 0 if run(selection, args.folder) else 1


if __name__ == "__main__":
    raise SystemExit(main())
