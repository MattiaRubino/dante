"""Offline assertion-level witnesses. Run only a reviewed catalog selection, never a release gate."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from collections import defaultdict
from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from acceptance_catalog import ROOT, Scenario, analyse, load_sources
from dante_eval_core import unique_object
from qualification import fingerprint

PROJECT = ROOT.parent
MANIFESTS = {
    "AC05": Path(__file__).with_name("ac05_assertions.json"),
    "AC06": Path(__file__).with_name("ac06_assertions.json"),
    "AC07": Path(__file__).with_name("ac07_assertions.json"),
    "AC08": Path(__file__).with_name("ac08_assertions.json"),
    "AC09": Path(__file__).with_name("ac09_assertions.json"),
    "AC10": Path(__file__).with_name("ac10_assertions.json"),
    "AC11": Path(__file__).with_name("ac11_assertions.json"),
    "AC12": Path(__file__).with_name("ac12_assertions.json"),
    "AC13": Path(__file__).with_name("ac13_assertions.json"),
    "AC14": Path(__file__).with_name("ac14_assertions.json"),
    "AC15": Path(__file__).with_name("ac15_assertions.json"),
    "AC16": Path(__file__).with_name("ac16_assertions.json"),
    "AC17": Path(__file__).with_name("ac17_assertions.json"),
    "AC18": Path(__file__).with_name("ac18_assertions.json"),
    "AC19": Path(__file__).with_name("ac19_assertions.json"),
    "AC20": Path(__file__).with_name("ac20_assertions.json"),
    "AC21": Path(__file__).with_name("ac21_assertions.json"),
    "AC22": Path(__file__).with_name("ac22_assertions.json"),
    "AC23": Path(__file__).with_name("ac23_assertions.json"),
    "AC24": Path(__file__).with_name("ac24_assertions.json"),
    "AC25": Path(__file__).with_name("ac25_assertions.json"),
    "AC26": Path(__file__).with_name("ac26_assertions.json"),
}
REGISTRY = ROOT / "development/test-case-registry.json"
GROUPS = {
    "observability": "tooling/observability/tests/",
    "lab": "tooling/ai-evals/tests/",
    "backend": "apps/backend/tests/",
}


@dataclass(frozen=True, slots=True)
class Link:
    scenario: str
    revision: str
    contract: str
    observer: str
    path: str
    function: str
    function_sha256: str
    expression: str
    variants: int
    parameters: tuple[str, ...]
    helper: str | None = None
    applies_to: tuple[str, ...] | None = None

    @property
    def required(self) -> tuple[str, ...]:
        return self.parameters if self.applies_to is None else self.applies_to

    @property
    def catalog(self) -> str:
        return self.scenario.partition("-")[0]

    @property
    def target(self) -> str:
        return f"{self.path}::{self.function}"


@dataclass(frozen=True, slots=True)
class Witness:
    link: Link
    line: int
    source_sha256: str
    suite: str
    owner: str


def declarations(
    prefix: str = "AC25", *, selectors: dict[str, tuple[str, ...]] | None = None
) -> tuple[Link, ...]:
    if prefix not in MANIFESTS:
        raise ValueError("unknown catalog")
    rows = json.loads(MANIFESTS[prefix].read_bytes(), object_pairs_hook=unique_object)
    selected: dict[str, tuple[str, ...]] = {}
    if isinstance(rows, dict):
        if (
            set(rows) != {"links", "selectors"}
            or not isinstance(rows["selectors"], dict)
            or not rows["selectors"]
        ):
            raise ValueError("invalid selectors")
        for target, labels in rows["selectors"].items():
            if (
                not target.startswith(GROUPS["backend"])
                or not isinstance(labels, list)
                or not labels
                or any(
                    not isinstance(s, str)
                    or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", s)
                    or s.startswith("live-")
                    for s in labels
                )
                or sorted(set(labels)) != labels
            ):
                raise ValueError("invalid selector labels")
            selected[target] = tuple(labels)
        rows = rows["links"]
    if not isinstance(rows, list) or any(
        not isinstance(row, dict) or not isinstance(row.get("parameters"), list) for row in rows
    ):
        raise ValueError("invalid catalog parameters")
    for row in rows:
        row["parameters"] = tuple(row["parameters"])
        if "applies_to" in row:
            if not isinstance(row["applies_to"], list):
                raise ValueError("invalid applicability")
            row["applies_to"] = tuple(row["applies_to"])
    links = tuple(Link(**r) for r in rows)
    # A reviewed subset pins the same concrete node IDs as the collected run.
    # Never pass free-form expressions, paid probes or unbound targets to pytest.
    parameters = {link.target: link.parameters for link in links}
    for target, labels in selected.items():
        node = target.removeprefix("apps/backend/")
        pins = tuple(sorted(fingerprint(f"{node}[{label}]") for label in labels))
        if parameters.get(target) != pins:
            raise ValueError("selector differs from pinned parameters")
    if selectors is not None:
        selectors.update(selected)
    return links


Function = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True, slots=True)
class Scope:
    digest: str
    calls: frozenset[str]
    lines: dict[str, list[int]]


def _index_file(path: Path, required: set[str]) -> tuple[str, dict[str, Scope]]:
    """Parse once per file. Index only reviewed callables, without importing their modules."""
    raw = path.read_bytes()
    source = raw.splitlines(keepends=True)
    found: dict[str, Scope] = {}

    def add(node: Function, prefix: str = "") -> None:
        key = prefix + node.name
        if key not in required:
            return
        if key in found:
            raise ValueError("shadowed assertion scope")
        start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
        digest = sha256(b"".join(source[start - 1 : node.end_lineno])).hexdigest()
        lines: dict[str, list[int]] = defaultdict(list)
        calls = set()
        for item in ast.walk(node):
            if isinstance(item, ast.Call) and isinstance(item.func, ast.Name):
                calls.add(item.func.id)
            if isinstance(item, ast.Assert):
                lines[ast.unparse(item.test)].append(item.lineno)
            elif (
                prefix
                and isinstance(item, ast.Expr)
                and isinstance(item.value, ast.Call)
                and isinstance(item.value.func, ast.Attribute)
                and isinstance(item.value.func.value, ast.Name)
                and item.value.func.value.id == "self"
                and item.value.func.attr
                in {
                    "assertEqual",
                    "assertNotEqual",
                    "assertTrue",
                    "assertFalse",
                    "assertIn",
                    "assertNotIn",
                }
            ):
                lines[ast.unparse(item.value)].append(item.lineno)
        found[key] = Scope(digest, frozenset(calls), dict(lines))

    for node in ast.parse(raw).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            add(node)
        elif isinstance(node, ast.ClassDef):
            for method in node.body:
                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    add(method, node.name + "::")
    return sha256(raw).hexdigest(), found


def resolve(
    links: tuple[Link, ...], cases: dict[str, Scenario], registry: list[dict[str, Any]]
) -> tuple[Witness, ...]:
    """Resolve reviewed expressions without importing or executing a test module."""
    owners: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in registry:
        owners[entry["path"]].append(entry)
    seen: set[tuple[str, str, str, str]] = set()
    parameters: dict[str, tuple[str, ...]] = {}
    targets: dict[str, str] = {}
    covered: set[tuple[str, str]] = set()
    required_variants: set[tuple[str, str]] = set()
    required: dict[str, set[str]] = defaultdict(set)
    for link in links:
        if not re.fullmatch(r"(?:[A-Za-z_]\w*::)?test_\w+", link.function):
            raise ValueError("invalid test name")
        required[link.path].add(link.function)
        if link.helper is not None:
            if not isinstance(link.helper, str) or not re.fullmatch(r"_[A-Za-z]\w*", link.helper):
                raise ValueError("invalid helper name")
            required[link.path].add(link.helper)
    files: dict[str, tuple[str, dict[str, Scope]]] = {}
    result = []
    for link in links:
        case = cases.get(link.scenario)
        if not case or case.revision != link.revision or link.contract not in case.contracts:
            raise ValueError("unbound requirement")
        key = (link.scenario, link.contract, link.target, link.expression)
        if (
            key in seen
            or not link.observer.strip()
            or type(link.variants) is not int
            or link.variants < 1
            or not isinstance(link.parameters, tuple)
            or len(link.parameters) != link.variants
            or any(
                not isinstance(p, str) or not re.fullmatch("[0-9a-f]{64}", p)
                for p in link.parameters
            )
            or tuple(sorted(set(link.parameters))) != link.parameters
            or parameters.setdefault(link.target, link.parameters) != link.parameters
            or any(targets.setdefault(p, link.target) != link.target for p in link.parameters)
        ):
            raise ValueError("ambiguous assertion")
        if link.applies_to is not None and (
            not isinstance(link.applies_to, tuple)
            or not link.applies_to
            or not all(isinstance(p, str) for p in link.applies_to)
            or tuple(sorted(set(link.applies_to))) != link.applies_to
            or not set(link.applies_to) < set(link.parameters)
        ):
            raise ValueError("invalid applicability")
        covered.update((link.catalog, p) for p in link.required)
        required_variants.update((link.catalog, p) for p in link.parameters)
        seen.add(key)
        path = PROJECT / link.path
        registered = owners.get(link.path, [])
        if (
            len(registered) != 1
            or registered[0]["status"] != "QUALIFIED"
            or not any(link.path.startswith(prefix) for prefix in GROUPS.values())
            or path.resolve().relative_to(PROJECT).as_posix() != link.path
        ):
            raise ValueError("unqualified test")
        if link.path not in files:
            files[link.path] = _index_file(path, required[link.path])
        digest, index = files[link.path]
        scope = index.get(link.function)
        if scope is None:
            raise ValueError("unknown test function")
        revision = scope.digest
        if link.helper is not None:
            if link.helper not in scope.calls or link.helper not in index:
                raise ValueError("helper not called by selected test")
            scope = index[link.helper]
            revision = fingerprint([revision, scope.digest])
        if revision != link.function_sha256:
            raise ValueError("unreviewed function revision")
        matches = scope.lines.get(link.expression, [])
        if len(matches) != 1:
            raise ValueError("missing or ambiguous assertion")
        result.append(
            Witness(link, matches[0], digest, registered[0]["suite"], registered[0]["contract_id"])
        )
    if covered != required_variants:
        raise ValueError("unobserved parameter")
    return tuple(result)


# Owner-approved exclusions only. A change to the requirement or its disposition
# must stop collection until the corresponding catalog has been reviewed again.
DEFERRED = {
    "AC09-12": (
        "8c41f77b4ad1f6b12c7b90577789c26a04fdaac7aea5c30fd7a4c1cd40a95176",
        "ammissione-turno",
    ),
    "AC10-17": ("7b4cbf7e33cebc745609ab29d60e8ed2aa9946639cb799d96d6643969b1ff14a", "letture-h10"),
    "AC10-18": ("a03ab17809e55b111ac81d52a8759a49cd422d71cf57eb7dd72c5c6f1c6b8830", "letture-h10"),
    "AC10-19": ("0b532d2be64e8792a92666d9ec15dbd7fafcadfb8026706b590fc23f1660f52f", "letture-h10"),
}


def deferred(prefix: str) -> dict[str, str]:
    return {key: rev for key, (rev, _) in DEFERRED.items() if key.startswith(prefix + "-")}


def _scope(prefix: str, cases: dict[str, Scenario]) -> set[tuple[str, str]]:
    selected = {k: c for k, c in cases.items() if k.startswith(prefix + "-")}
    pending = deferred(prefix)
    if {k for k, c in selected.items() if c.status == "TODO"} != pending.keys():
        raise ValueError(f"unreviewed deferrals in {prefix}")
    for key, rev in pending.items():
        case = selected[key]
        if case.revision != rev or DEFERRED[key][1] not in case.evidence:
            raise ValueError(f"unreviewed deferral for {key}")
    return {(key, k) for key, c in selected.items() if key not in pending for k in c.contracts}


def _scope_header(prefix: str) -> dict[str, object]:
    pending = deferred(prefix)
    if not pending:
        return {}
    return {"deferred": pending, "catalog_complete": False}


def inventory(prefix: str = "AC25") -> tuple[Witness, ...]:
    return inventories((prefix,))[prefix]


def inventories(
    prefixes: tuple[str, ...], *, selectors: dict[str, tuple[str, ...]] | None = None
) -> dict[str, tuple[Witness, ...]]:
    """Resolve the union once, with complete requirement and parameter sets per catalog."""
    if not prefixes or len(set(prefixes)) != len(prefixes):
        raise ValueError("expected distinct catalogs")
    return _resolve_catalogs(prefixes, analyse(*load_sources()), selectors)


def _resolve_catalogs(
    prefixes: tuple[str, ...],
    cases: dict[str, Scenario],
    selectors: dict[str, tuple[str, ...]] | None = None,
) -> dict[str, tuple[Witness, ...]]:
    batch: list[Link] = []
    for prefix in prefixes:
        links = declarations(prefix, selectors=selectors)
        expected = _scope(prefix, cases)
        if not expected or {(l.scenario, l.contract) for l in links} != expected:
            raise ValueError(f"incomplete {prefix} inventory")
        batch.extend(links)
    witnesses = resolve(tuple(batch), cases, json.loads(REGISTRY.read_bytes())["tests"])
    groups: dict[str, list[Witness]] = {prefix: [] for prefix in prefixes}
    for witness in witnesses:
        groups[witness.link.catalog].append(witness)
    return {prefix: tuple(group) for prefix, group in groups.items()}


def coverage_index() -> dict[str, object]:
    """Describe the approved inventory, without treating any mapping as an executed trial."""
    cases = analyse(*load_sources())
    prefixes = tuple(sorted({key.partition("-")[0] for key in cases}))
    if set(prefixes) != MANIFESTS.keys():
        raise ValueError("execution catalogs differ from the acceptance catalog")
    groups = _resolve_catalogs(prefixes, cases)
    obligations = {(k, c) for k, case in cases.items() for c in case.contracts}
    pending = {(k, c) for k, c in obligations if k in DEFERRED}
    linked: set[tuple[str, str]] = set()
    # Group only identical traces, never the obligations using them. A parameter
    # fingerprint names a single target, enforced across the union by resolve().
    parameters: set[str] = set()
    points: set[tuple[str, int, str]] = set()
    bindings = 0
    links = 0
    for witnesses in groups.values():
        for w in witnesses:
            link = w.link
            linked.add((link.scenario, link.contract))
            links += 1
            bindings += len(link.required)
            parameters.update(link.required)
            points.update((pin, w.line, link.expression) for pin in link.required)
    if linked != obligations - pending:
        raise ValueError("unaccounted scenario obligations")
    return {
        "schema": "dante-execution-index-v1",
        "scenarios": len(cases),
        "indexed": len({k for k, _ in linked}),
        "obligations": len(obligations),
        "indexed_obligations": len(linked),
        "observer_links": links,
        "parameter_bindings": bindings,
        "distinct_parameters": len(parameters),
        "distinct_assertion_points": len(points),
        "deferred": {key: cases[key].revision for key in sorted(DEFERRED)},
        "in_progress": sorted(key for key, case in cases.items() if case.status == "IN PROGRESS"),
    }


def _timings_valid(values: object) -> bool:
    return (
        isinstance(values, list)
        and len(values) == 3
        and all(type(value) is int and value >= 0 for value in values)
    )


def _sequence(run: str, records: list[dict[str, Any]]) -> str:
    """Bind the runner's phase measurements to parameter identity and execution order."""
    return fingerprint(
        [run, sorted((r["position"], r["parameter_sha256"], r["phase_ns"]) for r in records)]
    )


class Observation:
    """Track setup, call and teardown separately for each concrete pytest parameter."""

    def __init__(self, selection: tuple[Witness, ...], *, run: str | None = None) -> None:
        self.selection = selection
        self.run = run or uuid4().hex
        self.phase_ns: dict[str, list[int]] = defaultdict(list)
        self.lookup: dict[str, list[tuple[str, int]]] = defaultdict(list)
        for w in selection:
            identity = fingerprint(asdict(w))
            for parameter in w.link.required:
                self.lookup[parameter].append((identity, w.line))
        self.nodes: dict[str, str] = {}
        self.phases: dict[str, list[tuple[str, str]]] = defaultdict(list)
        self.lines: dict[str, set[int]] = {}
        self.deselected = False

    def pytest_deselected(self, items: list[pytest.Item]) -> None:
        self.deselected |= bool(items)

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        for item in session.items:
            if not isinstance(item, pytest.Function) or item.nodeid in self.nodes:
                raise pytest.UsageError("unexpected test item")
            path = item.path.resolve().relative_to(PROJECT).as_posix()
            prefix = item.cls.__name__ + "::" if item.cls is not None else ""
            self.nodes[item.nodeid] = f"{path}::{prefix}{item.originalname}"
        if not self.complete():
            raise pytest.UsageError("incomplete or unexpected selection")

    def complete(self) -> bool:
        expected = {key: w.link.target for w in self.selection for key in w.link.parameters}
        return (
            bool(expected)
            and not self.deselected
            and len(self.nodes) == len(expected)
            and {fingerprint(node): target for node, target in self.nodes.items()} == expected
        )

    @pytest.hookimpl(wrapper=True)
    def pytest_runtest_call(self, item: pytest.Item) -> Iterator[None]:
        # Only the test body, never setup, import, another parameter or a later teardown.
        from coverage import Coverage

        trace = Coverage(config_file=False, data_file=None, include=[str(item.path)])
        try:
            with trace.collect():
                yield
        finally:
            self.lines[item.nodeid] = set(trace.get_data().lines(str(item.path)) or ())

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self.phase_ns[report.nodeid].append(round(report.duration * 1_000_000_000))
        self.phases[report.nodeid].append(
            (report.when, "xfail" if hasattr(report, "wasxfail") else report.outcome)
        )

    def report(self, exit_code: int) -> dict[str, Any]:
        ok = (
            exit_code == 0
            and self.complete()
            and self.phases.keys() == self.nodes.keys() == self.lines.keys()
        )
        records: list[dict[str, Any]] = []
        # Setup reports arrive in actual execution order, which can differ from collection.
        positions = {node: i for i, node in enumerate(self.phases)}
        ok &= self.phase_ns.keys() == self.phases.keys()
        expected = [(phase, "passed") for phase in ("setup", "call", "teardown")]
        for node in self.nodes:
            parameter = fingerprint(node)
            phases = self.phases.get(node, [])
            executed = self.lines.get(node, set())
            observed = []
            for identity, line in self.lookup[parameter]:
                observed.append({"witness": identity, "reached": line in executed})
                ok &= line in executed
            ok &= bool(observed)
            ok &= phases == expected
            durations = self.phase_ns.get(node, [])
            ok &= _timings_valid(durations)
            records.append(
                {
                    "parameter_sha256": parameter,
                    "phases": phases,
                    "observations": observed,
                    "position": positions.get(node, -1),
                    "phase_ns": durations.copy(),
                }
            )
        return {
            **(_scope_header(self.selection[0].link.catalog) if self.selection else {}),
            "run": self.run,
            "sequence_sha256": _sequence(self.run, records),
            "complete": ok,
            "exit_code": int(exit_code),
            "inventory": [asdict(w) for w in self.selection],
            "attempts": records,
        }

    def reports(self, exit_code: int) -> dict[str, dict[str, Any]]:
        """Share call traces, never witnesses. Any incomplete run invalidates the batch."""
        parts: dict[str, list[Witness]] = defaultdict(list)
        for w in self.selection:
            parts[w.link.catalog].append(w)
        if len(parts) == 1:
            return {next(iter(parts)): self.report(exit_code)}
        reports = {}
        complete = self.complete() and self.phases.keys() == self.nodes.keys() == self.lines.keys()
        for prefix, group in parts.items():
            view = Observation(tuple(group), run=self.run)
            for node, target in self.nodes.items():
                if fingerprint(node) in view.lookup:
                    view.nodes[node] = target
                    if node in self.lines:
                        view.lines[node] = self.lines[node]
            for node, phases in self.phases.items():
                if node in view.nodes:
                    view.phases[node] = phases
                    if node in self.phase_ns:
                        view.phase_ns[node] = self.phase_ns[node]
            reports[prefix] = view.report(exit_code)
            complete &= reports[prefix]["complete"]
        if not complete:
            for report in reports.values():
                report["complete"] = False
        return reports


def review_reports(
    reports: list[dict[str, Any]],
    catalog: str,
    witnesses: tuple[Witness, ...],
    source: tuple[str, bool],
) -> bool:
    """Reconstruct every required hit from the reviewed inputs, independent of collection order."""
    commit, dirty = source
    if (
        dirty
        or not witnesses
        or catalog not in MANIFESTS
        or any(not w.link.scenario.startswith(catalog + "-") for w in witnesses)
    ):
        return False
    remaining = {
        group: [w for w in witnesses if w.link.path.startswith(prefix)]
        for group, prefix in GROUPS.items()
    }
    if sum(map(len, remaining.values())) != len(witnesses):
        return False
    for report in reports:
        if not isinstance(report, dict) or not isinstance(report.get("group"), str):
            return False
        group = report["group"]
        selected = remaining.pop(group, None)
        if not selected:
            return False
        by_parameter: dict[str, list[dict[str, object]]] = defaultdict(list)
        for w in selected:
            key = fingerprint(asdict(w))
            for parameter in w.link.required:
                by_parameter[parameter].append({"witness": key, "reached": True})
        if by_parameter.keys() != {p for w in selected for p in w.link.parameters}:
            return False
        attempts = report.get("attempts")
        if not isinstance(attempts, list) or len(attempts) != len(by_parameter):
            return False
        run = report.get("run")
        if not isinstance(run, str) or not re.fullmatch(r"[a-f0-9]{32}", run):
            return False
        remaining_positions = set(range(len(attempts)))
        for attempt in attempts:
            if not isinstance(attempt, dict) or not isinstance(
                attempt.get("parameter_sha256"), str
            ):
                return False
            position = attempt.get("position")
            if (
                type(position) is not int
                or position not in remaining_positions
                or not _timings_valid(attempt.get("phase_ns"))
            ):
                return False
            remaining_positions.remove(position)
            parameter = attempt["parameter_sha256"]
            hits = by_parameter.pop(parameter, None)
            if not hits or fingerprint(attempt) != fingerprint(
                {
                    "parameter_sha256": parameter,
                    "position": position,
                    "phase_ns": attempt["phase_ns"],
                    "phases": [[phase, "passed"] for phase in ("setup", "call", "teardown")],
                    "observations": hits,
                }
            ):
                return False
        header = {k: v for k, v in report.items() if k != "attempts"}
        if fingerprint(header) != fingerprint(
            {
                "group": group,
                "run": run,
                "sequence_sha256": _sequence(run, attempts),
                **_scope_header(catalog),
                "catalog": catalog,
                "dirty": False,
                "revision": commit,
                "python": sys.version,
                "pytest": pytest.__version__,
                "complete": True,
                "exit_code": 0,
                "inventory": [asdict(w) for w in selected],
            }
        ):
            return False
    return not any(remaining.values())


def read_report(path: Path) -> dict[str, Any]:
    with path.open("rb") as stream:
        limit = 8 * 1024 * 1024
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("execution report exceeds review bound")
    value = json.loads(data, object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        raise TypeError("expected execution report")
    return value


def revision() -> tuple[str, bool]:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=PROJECT, text=True).strip()

    return git("rev-parse", "HEAD"), bool(git("status", "--porcelain"))


def execute_group(
    group: str, selectors: dict[str, tuple[str, ...]], probe: Observation, *observers: object
) -> dict[str, dict[str, Any]]:
    """Use exactly the reviewed collection and the same call tracer in either runner."""
    selected = probe.selection
    if not selected or any(not w.link.path.startswith(GROUPS[group]) for w in selected):
        raise ValueError("unexpected group selection")
    targets = sorted(
        {
            str(PROJECT / target) + (f"[{label}]" if label else "")
            for target in {w.link.target for w in selected}
            for label in selectors.get(target, ("",))
        }
    )
    if group == "observability":
        # The platform suite imports tooling.observability from the repository root.
        sys.path.insert(0, str(PROJECT))
    code = pytest.main(["--no-cov", "-q", "--tb=short", *targets], plugins=[probe, *observers])
    return probe.reports(code)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=[*GROUPS, "review", "inventory"])
    parser.add_argument(
        "paths", type=Path, nargs="*", help="new output file, or all reports for review"
    )
    parser.add_argument("--catalog", choices=MANIFESTS, action="append")
    args = parser.parse_args()
    if args.group == "inventory":
        if args.catalog or args.paths:
            parser.error("inventory covers every catalog and does not accept paths")
        print(json.dumps(coverage_index(), sort_keys=True))
        return 0
    if not args.paths:
        parser.error("expected report paths")
    before = revision()
    prefixes = tuple(args.catalog or ["AC25"])
    selectors: dict[str, tuple[str, ...]] = {}
    batches = inventories(prefixes, selectors=selectors)
    if args.group == "review":
        if len(prefixes) != 1:
            parser.error("review one catalog at a time")
        args.catalog = prefixes[0]
        witnesses = batches[args.catalog]
        try:
            ok = review_reports(
                [read_report(p) for p in args.paths], args.catalog, witnesses, before
            )
        except (ValueError, TypeError, OSError, RecursionError):
            ok = False
        if not ok or before != revision() or inventory(args.catalog) != witnesses:
            return 1
        pending = deferred(args.catalog)
        if pending:
            count = len({w.link.scenario for w in witnesses})
            print(
                f"{args.catalog} {count}/{count + len(pending)} observed, deferred {', '.join(pending)}"
            )
        print(f"{args.catalog}: {len(witnesses)} observed links on {before[0]}")
        return 0
    if len(args.paths) != len(prefixes) or len({p.resolve() for p in args.paths}) != len(prefixes):
        parser.error("provide a distinct unused output path for each catalog in order")
    selected = tuple(
        w for group in batches.values() for w in group if w.link.path.startswith(GROUPS[args.group])
    )
    if {w.link.catalog for w in selected} != set(prefixes):
        parser.error("every catalog must have tests in the selected group")
    probe = Observation(selected)
    if any(path.exists() for path in args.paths):
        parser.error("output already exists")
    with ExitStack() as stack:
        files = [stack.enter_context(path.open("x", encoding="utf-8")) for path in args.paths]
        reports = execute_group(args.group, selectors, probe)
        changed = inventories(prefixes) != batches or before != revision()
        for prefix, file in zip(prefixes, files, strict=True):
            report = reports[prefix]
            report.update(
                group=args.group,
                catalog=prefix,
                revision=before[0],
                dirty=before[1],
                python=sys.version,
                pytest=pytest.__version__,
            )
            if changed:
                report.update(complete=False, changed=True)
            json.dump(report, file, indent=2, sort_keys=True)
    return 0 if all(r["complete"] for r in reports.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
