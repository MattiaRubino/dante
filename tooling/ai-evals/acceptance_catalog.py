"""Trace the approved 43 acceptance tables into 44 without inferring test success."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from qualification import Variant, fingerprint, inventory

ROOT = Path(__file__).resolve().parents[2] / "docs"
PREFIX = "../../architecture/ai/43-low-level-design/"
# Approved scope in C25-01. A new range requires a deliberate catalogue revision.
RANGES = ("05", "06-07", "08", "09", "10-14", "15-18", "19-22", "23-26")
CONTRACT_COUNTS = (6, 5, 8, 13, 17, 7, 6, 6, 7, 7, 7, 7, 8, 9, 9, 8, 8, 9, 7, 9, 9, 8)
CASE_COUNTS = (20, 16, 16, 40, 52) + (20,) * 17


@dataclass(frozen=True, slots=True)
class Scenario:
    identity: str
    revision: str
    source: str
    anchor: str
    label: str
    condition: str
    obligation: str
    contracts: tuple[str, ...]
    components: tuple[tuple[str, ...], ...]
    dependencies: tuple[str, ...]
    evidence: tuple[str, ...]
    status: str
    evidence_note: str


def load_sources() -> tuple[dict[str, str], str, str]:
    design = ROOT / "architecture/ai/43-low-level-design"
    plan = ROOT / "workstreams/44-implementation-plan"
    return (
        {file.name: file.read_text(encoding="utf-8") for file in design.glob("[0-9][0-9]-*.md")},
        (plan / "registro.md").read_text(encoding="utf-8"),
        (plan / "componenti.md").read_text(encoding="utf-8"),
    )


def _expected(prefix: str, counts: tuple[int, ...]) -> set[str]:
    return {
        f"{prefix}{chapter:02}-{number:02}"
        for chapter, count in enumerate(counts, 5)
        for number in range(1, count + 1)
    }


def _anchors(source: str) -> Counter[str]:
    return Counter(re.findall(r'\bid="([^"]+)"', source))


def _rows(text: str, pattern: str) -> dict[str, list[str]]:
    index: dict[str, list[str]] = {}
    for match in re.finditer(r"^\| " + pattern + r".*$", text, re.MULTILINE):
        key = match[1]
        cells = [part.strip() for part in match[0].rstrip().split("|")[1:-1]]
        if key in index or not all(cells) or not match[0].rstrip().endswith("|"):
            raise ValueError(f"duplicate or incomplete row {key}")
        index[key] = cells
    return index


def _check_reverse(
    text: str, chapter: str, cases: dict[str, Scenario], links: dict[str, str]
) -> None:
    """Check all scenario memberships, including exchanges that preserve counts."""
    inverse = _rows(text, r"\[(C\d\d-\d\d)\]")
    required: dict[str, set[str]] = {}
    for case in cases.values():
        if case.identity.startswith(f"AC{chapter}-"):
            for contract in case.contracts:
                required.setdefault(contract, set()).add(case.identity[-2:])
    if inverse.keys() != required.keys():
        raise ValueError(f"incomplete trace table for AC{chapter}")
    for contract, row in inverse.items():
        if len(row) != 3 or row[0] != f"[{contract}]({links[contract]})":
            raise ValueError(f"wrong trace destination for {contract}")
        labels = row[1].split(", ")
        if len(set(labels)) != len(labels) or set(labels) != required[contract]:
            raise ValueError(f"wrong trace cases for {contract}")


def analyse(docs: dict[str, str], register: str, components: str) -> dict[str, Scenario]:
    mappings = _rows(register, r"\[(AC\d\d-\d\d)\]")
    contracts = _rows(register, r"\[(C\d\d-\d\d) · ")
    if mappings.keys() != _expected("AC", CASE_COUNTS) or contracts.keys() != _expected(
        "C", CONTRACT_COUNTS
    ):
        raise ValueError("register scope changed")
    anchors = {name: _anchors(doc) for name, doc in docs.items()}
    digests = {name: fingerprint(doc) for name, doc in docs.items()}
    owners = _anchors(components)
    notes = _anchors(register)
    links: dict[str, str] = {}
    groups: dict[str, tuple[str, ...]] = {}
    for key, (contract_ref, owner, _, _) in contracts.items():
        dest = contract_ref.partition("](" + PREFIX)[2].removesuffix(")")
        name, _, fragment = dest.partition("#")
        expected = "concorrenza" if key == "C05-06" else key.lower()
        if (
            not name.startswith(key[1:3] + "-")
            or fragment != expected
            or name not in anchors
            or anchors[name][fragment] != 1
        ):
            raise ValueError(f"wrong contract destination {key}")
        links[key] = dest
        group = []
        for item in owner.split(" · "):
            label = item[1:4]
            if (
                item != f"[{label}](componenti.md#{label.lower()})"
                or owners[label.lower()] != 1
                or label in group
            ):
                raise ValueError(f"wrong component for {key}")
            group.append(label)
        groups[key] = tuple(group)

    result: dict[str, Scenario] = {}
    covered: set[str] = set()
    for span in RANGES:
        source = span + "-accettazione.md"
        if source not in docs:
            raise ValueError(f"missing {source}")
        limits = span.split("-")
        for key, row in _rows(docs[source], r"(AC\d\d-\d\d)").items():
            chapter = key[2:4]
            anchor = "casi" if len(limits) == 1 else key[:4].lower()
            if key not in mappings or key in result or not limits[0] <= chapter <= limits[-1]:
                raise ValueError(f"unexpected scenario {key}")
            ref, targets, status, note = mappings[key]
            if (
                ref != f"[{key}]({PREFIX}{source}#{anchor})"
                or anchors[source][anchor] != 1
                or len(row) != (4 if chapter >= "10" else 3)
                or row[0].split(" · ")[0] != key
            ):
                raise ValueError(f"wrong scenario source {key}")
            ids = tuple(targets.split(", "))
            if (
                len(set(ids)) != len(ids)
                or any(t not in links or t[:3] != key[1:4] for t in ids)
                or len(row) == 4
                and (len(ids) != 1 or row[1] != f"[{ids[0]}]({links[ids[0]]})")
            ):
                raise ValueError(f"wrong dependencies {key}")
            evidence = tuple(re.findall(r"\]\(#([^)]+)\)", note))
            if status not in {"VERIFIED", "IN PROGRESS", "TODO", "BLOCKED", "IMPLEMENTED"}:
                raise ValueError(f"unknown status {key}")
            if not evidence or any(notes[fragment] != 1 for fragment in evidence):
                raise ValueError(f"unresolved evidence {key}")
            # Include shared setup, forbidden effects and clocks outside the table.
            # Register status and evidence can evolve without changing the requirement.
            deps = tuple(links[t] for t in ids)
            parts = tuple(groups[t] for t in ids)
            revision = fingerprint(
                (
                    key,
                    digests[source],
                    row,
                    ids,
                    parts,
                    deps,
                    [digests[d.partition("#")[0]] for d in deps],
                )
            )
            result[key] = Scenario(
                key,
                revision,
                source,
                anchor,
                row[0],
                row[-2],
                row[-1],
                ids,
                parts,
                deps,
                evidence,
                status,
                note,
            )
            covered.update(ids)
    if result.keys() != mappings.keys() or covered != contracts.keys():
        raise ValueError("incomplete reverse coverage")
    _check_reverse(docs["05-accettazione.md"], "05", result, links)
    return result


def witnesses(
    cases: dict[str, Scenario], variants: tuple[Variant, ...], versions: dict[str, str]
) -> tuple[tuple[str, str, str, str], ...]:
    """Bind each explicit scenario/contract to its own fixture and revision, never a group verdict."""
    rows = []
    for group in inventory(variants):
        for variant in group:
            for requirement in sorted(variant.requirements):
                key, _, contract = requirement.partition("/")
                case = cases.get(key)
                if case is None or contract not in case.contracts:
                    raise ValueError("unbound contract")
                if versions.get(key) != case.revision:
                    raise ValueError("stale requirement revision")
                rows.append(
                    (
                        variant.fixture.fixture_id,
                        variant.revision,
                        requirement,
                        case.revision,
                    )
                )
    return tuple(rows)


def matrix(cases: dict[str, Scenario]) -> dict[str, object]:
    """Preserve each normative assertion in full, even for shared evidence and deferred cases."""
    by_contract: dict[str, list[str]] = {}
    by_evidence: dict[str, list[str]] = {}
    assertions = []
    for case in cases.values():
        for contract, source, groups in zip(
            case.contracts, case.dependencies, case.components, strict=True
        ):
            key = f"{case.identity}/{contract}"
            by_contract.setdefault(contract, []).append(key)
            assertions.append(
                {
                    "id": key,
                    "scenario": case.identity,
                    "revision": case.revision,
                    "contract": contract,
                    "source": source,
                    "components": groups,
                }
            )
        # A note may refer to several contracts collectively. Do not assign each
        # cited piece of evidence to every individual contract.
        for anchor in dict.fromkeys(case.evidence):
            by_evidence.setdefault(anchor, []).append(case.identity)
    return {
        "schema": "dante-acceptance-v1",
        "scenarios": {key: asdict(c) for key, c in cases.items()},
        "assertions": assertions,
        "by_contract": by_contract,
        "by_evidence": by_evidence,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases = analyse(*load_sources())
    if args.output:
        with args.output.open("x", encoding="utf-8") as file:
            json.dump(
                matrix(cases),
                file,
                ensure_ascii=False,
                indent=2,
            )
            file.write("\n")
    print(
        json.dumps(
            {
                "scenarios": len(cases),
                "links": sum(len(c.contracts) for c in cases.values()),
                "contracts": len({k for c in cases.values() for k in c.contracts}),
                "registered_status": Counter(c.status for c in cases.values()),
            }
        )
    )


if __name__ == "__main__":
    main()
