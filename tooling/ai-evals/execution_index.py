"""Offline assertion-level witnesses. Run only a reviewed catalog selection, never a release gate."""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest
from acceptance_catalog import ROOT, Scenario, analyse, load_sources
from dante_eval_core import unique_object
from qualification import fingerprint

PROJECT = ROOT.parent
MANIFESTS = {
    "AC25": Path(__file__).with_name("ac25_assertions.json"),
    "AC26": Path(__file__).with_name("ac26_assertions.json"),
}
REGISTRY = ROOT / "development/test-case-registry.json"
GROUPS = {"lab": "tooling/ai-evals/tests/", "backend": "apps/backend/tests/"}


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


def declarations(prefix: str = "AC25") -> tuple[Link, ...]:
    if prefix not in MANIFESTS:
        raise ValueError("unknown catalog")
    return tuple(
        Link(**r)
        for r in json.loads(MANIFESTS[prefix].read_bytes(), object_pairs_hook=unique_object)
    )


def resolve(
    links: tuple[Link, ...], cases: dict[str, Scenario], registry: list[dict[str, Any]]
) -> tuple[Witness, ...]:
    """Resolve reviewed expressions without importing or executing a test module."""
    owners: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in registry:
        owners[entry["path"]].append(entry)
    seen: set[tuple[str, str, str, str]] = set()
    sizes: dict[str, int] = {}
    revisions: dict[str, str] = {}
    files: dict[str, tuple[str, dict[tuple[str, str], list[int]]]] = {}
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
            or sizes.setdefault(link.target, link.variants) != link.variants
        ):
            raise ValueError("ambiguous assertion")
        seen.add(key)
        path = PROJECT / link.path
        registered = owners.get(link.path, [])
        if (
            len(registered) != 1
            or registered[0]["status"] != "QUALIFIED"
            or not any(link.path.startswith(prefix) for prefix in GROUPS.values())
            or path.resolve().relative_to(PROJECT).as_posix() != link.path
            or not link.function.startswith("test_")
        ):
            raise ValueError("unqualified test")
        if link.path not in files:
            raw = path.read_bytes()
            source = raw.splitlines(keepends=True)
            lines: dict[tuple[str, str], list[int]] = defaultdict(list)
            functions: set[str] = set()
            for node in ast.parse(raw).body:
                if isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef)
                ) and node.name.startswith("test_"):
                    if node.name in functions:
                        raise ValueError("shadowed test")
                    functions.add(node.name)
                    start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                    revisions[f"{link.path}::{node.name}"] = sha256(
                        b"".join(source[start - 1 : node.end_lineno])
                    ).hexdigest()
                    for item in ast.walk(node):
                        if isinstance(item, ast.Assert):
                            lines[node.name, ast.unparse(item.test)].append(item.lineno)
            files[link.path] = (sha256(raw).hexdigest(), lines)
        digest, index = files[link.path]
        if revisions.get(link.target) != link.function_sha256:
            raise ValueError("unreviewed function revision")
        matches = index.get((link.function, link.expression), [])
        if len(matches) != 1:
            raise ValueError("missing or ambiguous assertion")
        result.append(
            Witness(link, matches[0], digest, registered[0]["suite"], registered[0]["contract_id"])
        )
    return tuple(result)


def inventory(prefix: str = "AC25") -> tuple[Witness, ...]:
    cases = analyse(*load_sources())
    links = declarations(prefix)
    expected = {
        (c.identity, k)
        for c in cases.values()
        if c.identity.startswith(prefix + "-")
        for k in c.contracts
    }
    if not expected or {(l.scenario, l.contract) for l in links} != expected:
        raise ValueError(f"incomplete {prefix} inventory")
    return resolve(links, cases, json.loads(REGISTRY.read_bytes())["tests"])


class Observation:
    """Track setup, call and teardown separately for each concrete pytest parameter."""

    def __init__(self, selection: tuple[Witness, ...]) -> None:
        self.selection = selection
        self.lookup: dict[str, list[Witness]] = defaultdict(list)
        for w in selection:
            self.lookup[w.link.target].append(w)
        self.nodes: dict[str, str] = {}
        self.phases: dict[str, list[tuple[str, str]]] = defaultdict(list)
        self.lines: dict[str, set[int]] = {}
        self.deselected = False

    def pytest_deselected(self, items: list[pytest.Item]) -> None:
        self.deselected |= bool(items)

    def pytest_collection_finish(self, session: pytest.Session) -> None:
        for item in session.items:
            if (
                not isinstance(item, pytest.Function)
                or item.nodeid in self.nodes
                or item.cls is not None
            ):
                raise pytest.UsageError("unexpected test item")
            path = item.path.resolve().relative_to(PROJECT).as_posix()
            self.nodes[item.nodeid] = f"{path}::{item.originalname}"
        if not self.complete():
            raise pytest.UsageError("incomplete or unexpected selection")

    def complete(self) -> bool:
        expected = {w.link.target: w.link.variants for w in self.selection}
        return bool(expected) and not self.deselected and Counter(self.nodes.values()) == expected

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
        self.phases[report.nodeid].append(
            (report.when, "xfail" if hasattr(report, "wasxfail") else report.outcome)
        )

    def report(self, exit_code: int) -> dict[str, Any]:
        ok = (
            exit_code == 0
            and self.complete()
            and self.phases.keys() == self.nodes.keys() == self.lines.keys()
        )
        records = []
        expected = [(phase, "passed") for phase in ("setup", "call", "teardown")]
        for node, target in self.nodes.items():
            phases = self.phases.get(node, [])
            executed = self.lines.get(node, set())
            observed = []
            for w in self.lookup[target]:
                observed.append({"witness": fingerprint(asdict(w)), "reached": w.line in executed})
                ok &= w.line in executed
            ok &= phases == expected
            records.append(
                {"parameter_sha256": fingerprint(node), "phases": phases, "observations": observed}
            )
        return {
            "complete": ok,
            "exit_code": int(exit_code),
            "inventory": [asdict(w) for w in self.selection],
            "attempts": records,
        }


def revision() -> tuple[str, bool]:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=PROJECT, text=True).strip()

    return git("rev-parse", "HEAD"), bool(git("status", "--porcelain"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--catalog", choices=MANIFESTS, default="AC25")
    args = parser.parse_args()
    before = revision()
    witnesses = inventory(args.catalog)
    selected = tuple(w for w in witnesses if w.link.path.startswith(GROUPS[args.group]))
    targets = sorted({str(PROJECT / w.link.path) + "::" + w.link.function for w in selected})
    if not targets:
        raise ValueError("empty selection")
    probe = Observation(selected)
    with args.output.open("x", encoding="utf-8") as file:
        code = pytest.main(["--no-cov", "-q", "--tb=short", *targets], plugins=[probe])
        report = probe.report(code)
        report.update(
            group=args.group,
            catalog=args.catalog,
            revision=before[0],
            dirty=before[1],
            python=sys.version,
            pytest=pytest.__version__,
        )
        if inventory(args.catalog) != witnesses or before != revision():
            report.update(complete=False, changed=True)
        json.dump(report, file, indent=2, sort_keys=True)
    return 0 if report["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
