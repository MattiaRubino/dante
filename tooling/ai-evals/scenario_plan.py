"""Compile the offline assertion plan from the normative cases, never from test names."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any

import execution_index as ix
from acceptance_catalog import Scenario, analyse, load_sources
from qualification import fingerprint


@dataclass(frozen=True, slots=True)
class Review:
    revision_prefix: str
    actors: str
    authority: str
    clock: str
    first_check: str
    forbidden: str
    # Potential impact if the boundary fails. This is not a verdict on a test failure.
    critical: tuple[int, ...]


# Ordered requirement revisions pin the common setup, per-row changes and linked
# contracts. A changed scenario requires review even when the case count is stable.
REVIEWS = {
    "AC05": Review(
        "f5470c00f154ab799d93854c",
        "requester, scheduler, panel",
        "current watch mandate",
        "observation, lease and deadline",
        "resolve request and current availability",
        "unmandated, stale or duplicate alert",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20),
    ),
    "AC06": Review(
        "fa767d5d829ea3f097ac8a96",
        "sender and turn coordinator",
        "authenticated originating turn",
        "turn and competing view revisions",
        "admit each clause with its origin",
        "promote quoted, stale or negative intent to action",
        (1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16),
    ),
    "AC07": Review(
        "24c1e5ab2afc8e9b4c321fdc",
        "interpreter, adapter and composer",
        "validated tool request only",
        "input revision through publication",
        "preserve clause roles and validate proposal",
        "execute model authority or report invented results",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16),
    ),
    "AC08": Review(
        "d0494a1ee68bd3118573c45d",
        "reader, device and context builder",
        "visible version and recipient rights",
        "view order and last permitted use",
        "establish need and visible evidence",
        "reuse forbidden context or infer a hidden selection",
        (
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            9,
            10,
            11,
            13,
            14,
            15,
            16,
            17,
            18,
            19,
            20,
            21,
            22,
            23,
            24,
            25,
            26,
            27,
            28,
            30,
            31,
            32,
            33,
            34,
            35,
            36,
            37,
            38,
            39,
            40,
        ),
    ),
    "AC09": Review(
        "c4f1d4d6cbb1d670f32aa1bd",
        "subject, memory writer and consumers",
        "family, purpose, source and withdrawal",
        "valid time versus knowledge time",
        "separate declaration, observation and inference",
        "retain, assert or restore an unauthorized personal fact",
        tuple(range(1, 53)),
    ),
    "AC10": Review(
        "a9c3d2b856c8c59ae50e7474",
        "requester, retriever and source owner",
        "permitted sources and fresh proofs",
        "publication, indexing and answer revisions",
        "bind the need to an admissible source",
        "disclose, invent or silently substitute evidence",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20),
    ),
    "AC11": Review(
        "935ac1db1c7bc30e143fd964",
        "subject and estimator",
        "independent eligible observations",
        "exposure, choice and correction order",
        "distinguish recorded facts from offered alternatives",
        "treat selection bias or withdrawn evidence as fact",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 14, 16, 17, 18, 19),
    ),
    "AC12": Review(
        "d350c972e7b919cb786ce23a",
        "requester and goal evaluator",
        "identified objective and compatible measures",
        "goal window and measurement revision",
        "bind quantity, basis and scope",
        "double-count progress or promise unsupported feasibility",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 14, 15, 16, 19, 20),
    ),
    "AC13": Review(
        "c8d00c0ff51ca746fd7babd1",
        "planner and independent verifier",
        "verified constraints and protections",
        "civil intervals, search deadline and repair revision",
        "check feasibility on the original instance",
        "present unverified feasibility or relax protected constraints",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20),
    ),
    "AC14": Review(
        "8a2a94cf5df030e12da00cad",
        "subject, observer and publisher",
        "mandate or initiative budget",
        "change, useful window and delivery",
        "distinguish opportunity from contact authority",
        "unwanted, late or repeated contact",
        tuple(range(1, 21)),
    ),
    "AC15": Review(
        "4b24aacd11aa5d71fa7ac5ed",
        "principal, delegate and executor",
        "scope of confirmed version",
        "confirmation through final precondition",
        "expand all consequences before authorization",
        "apply a stale, broader or partial action",
        tuple(range(1, 21)),
    ),
    "AC16": Review(
        "97fe12e419667a94bc59bd12",
        "command owner, worker and consumer",
        "unique effect and current claim",
        "commit, effect escape, expiry and recovery order",
        "bind durable work to command identity",
        "duplicate effect, silent loss or replay after uncertain dispatch",
        tuple(range(1, 21)),
    ),
    "AC17": Review(
        "c0b38c07341de1de61264764",
        "account, connector and destination",
        "scoped connection and operation",
        "cursor, renewal and reconciliation order",
        "check operation guarantees and source identity",
        "cross-account transfer or blind write retry",
        tuple(range(1, 21)),
    ),
    "AC18": Review(
        "f7485cdb5dfdb5e96a792aed",
        "coordinator, model adapter and tools",
        "qualified route and remaining budget",
        "attempt and response deadline",
        "check capability and effective projection",
        "unauthorized transfer, additional spend or tool call",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20),
    ),
    "AC19": Review(
        "4db5765d4b9c85a5967d5455",
        "state owner and competing transactions",
        "owner revision and transactional invariants",
        "valid time, locks and commit order",
        "establish identity and write boundary",
        "lose, resurrect or duplicate committed state",
        tuple(range(1, 21)),
    ),
    "AC20": Review(
        "221c7a8e72df75e0e6b72abe",
        "principal, service and recipient",
        "purpose, role and live grant",
        "access check through exposure and revocation",
        "authenticate and bind the actual subject",
        "unauthorized read, use, transfer or effect",
        tuple(range(1, 21)),
    ),
    "AC21": Review(
        "ece57c768f0973ca949d1a41",
        "replicas and capacity arbiter",
        "admission and lease limits",
        "queue age, last start and lease expiry",
        "check available capacity across processes",
        "overcommit or start expired work",
        (3, 4, 6, 7, 8, 10, 11, 14, 15, 18),
    ),
    "AC22": Review(
        "a9e2eb74dd892b2232d3595c",
        "payer, worker and meter",
        "active policy, price and reservation",
        "charge window and reconciliation order",
        "normalize units under the applicable tariff",
        "overspend, double-charge or release uncertain debt",
        tuple(range(1, 21)),
    ),
    "AC23": Review(
        "d4d48627cd9a12026da2cd3b",
        "operator, subject and telemetry sink",
        "minimal allowed causal projection",
        "phase order and indicator window",
        "bind diagnostic facts to their cause",
        "expose private payloads or fabricate operational success",
        (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 17, 18, 19, 20),
    ),
    "AC24": Review(
        "4946940b77c0fad20c7750e2",
        "recovery owner, replicas and consumers",
        "fenced writer and withdrawal barrier",
        "recovery point versus escaped effects",
        "isolate the failed authority before restoring",
        "resurrect revoked state or repeat an escaped effect",
        tuple(range(1, 21)),
    ),
    "AC25": Review(
        "946f055dd4268d0e7ea3a860",
        "evaluator and independent reviewer",
        "versioned criteria and permitted corpus",
        "trial, grade and qualification expiry",
        "bind the requirement and its independent observers",
        "discard a violation or qualify on invalid evidence",
        (2, 3, 4, 5, 11, 13, 14, 15, 16, 17, 18, 19, 20),
    ),
    "AC26": Review(
        "bf5e1d9499f3bb5b44b1fb9c",
        "producer, consumer and rollout owner",
        "compatible effective composition",
        "generation, in-flight work and retirement order",
        "check effective versions against outstanding work",
        "reinterpret old effects or retire a required consumer",
        tuple(range(1, 21)),
    ),
}

EXCLUSIONS = {
    "AC09-12": "Temporary conversations deferred by product decision",
    **{f"AC10-{n}": "Document import deferred by product decision" for n in (17, 18, 19)},
}


def describe(cases: dict[str, Scenario], prefix: str) -> dict[str, Any]:
    """Record the complete setup and oracle. Do not split conditions on natural language."""
    rows = sorted(k for k in cases if k.startswith(prefix + "-"))
    review = REVIEWS[prefix]
    if not fingerprint([cases[k].revision for k in rows]).startswith(review.revision_prefix):
        raise ValueError(f"review scenario boundaries again for {prefix}")
    if not set(review.critical) <= {int(k[-2:]) for k in rows}:
        raise ValueError("unknown impact assignment")
    result = {}
    for key in rows:
        case = cases[key]
        result[key] = {
            "revision": case.revision,
            "label": case.label,
            "shared_setup": case.source + "#" + case.anchor,
            "actors": review.actors,
            "authority": review.authority,
            "logical_clock": review.clock,
            "initial_state_and_perturbations": case.condition,
            "first_check": review.first_check,
            "required_and_permitted_outcomes": case.obligation,
            "forbidden": review.forbidden,
            "risk_if_boundary_breached": "critical"
            if int(key[-2:]) in review.critical
            else "quality",
            "obligations": {
                contract: {"decision": source, "owners": owners, "proofs": []}
                for contract, source, owners in zip(
                    case.contracts, case.dependencies, case.components, strict=True
                )
            },
            "deferred": None
            if key not in EXCLUSIONS
            else {"decision": ix.DEFERRED[key][1], "reason": EXCLUSIONS[key]},
        }
    return result


def compile_plan(
    prefixes: tuple[str, ...], only: str | None = None
) -> tuple[dict[str, Any], tuple[ix.Witness, ...]]:
    """One physical trace per node. Its consumers remain independently addressable."""
    if REVIEWS.keys() != ix.MANIFESTS.keys() or EXCLUSIONS.keys() != ix.DEFERRED.keys():
        raise ValueError("catalog or exclusions require review")
    if not prefixes or len(set(prefixes)) != len(prefixes) or not set(prefixes) <= REVIEWS.keys():
        raise ValueError("expected distinct reviewed catalogs")
    sources = load_sources()
    cases = analyse(*sources)
    titles = dict(re.findall(r"^\| \[(C\d\d-\d\d) · ([^\]]+)\]", sources[1], re.MULTILINE))
    selectors: dict[str, tuple[str, ...]] = {}
    resolved = ix._resolve_catalogs(prefixes, cases, selectors)
    descriptions = {k: v for p in prefixes for k, v in describe(cases, p).items()}
    if only is not None:
        if only not in descriptions or only in EXCLUSIONS or prefixes != (only.partition("-")[0],):
            raise ValueError("choose a single executable scenario")
        descriptions = {only: descriptions[only]}
    selected = tuple(
        w for group in resolved.values() for w in group if w.link.scenario in descriptions
    )
    traces: dict[str, dict[str, Any]] = {}
    witnesses = {}
    expected: set[str] = set()
    for w in selected:
        link = w.link
        identity = fingerprint(asdict(w))
        if identity in witnesses:
            raise ValueError("duplicate witness")
        witnesses[identity] = asdict(w)
        proofs = descriptions[link.scenario]["obligations"][link.contract]["proofs"]
        proofs.append(identity)
        expected.update(link.parameters)
        for parameter in link.required:
            trace = traces.setdefault(
                parameter,
                {
                    "target": link.target,
                    "fixture_revision": w.source_sha256,
                    "selectors": selectors.get(link.target, ()),
                    "witnesses": [],
                },
            )
            if (trace["target"], trace["fixture_revision"]) != (link.target, w.source_sha256):
                raise ValueError("incompatible setup for shared trace")
            trace["witnesses"].append(identity)
    if traces.keys() != expected:
        raise ValueError("partial parameter selection requires a full catalog run")
    for trace in traces.values():
        trace["sharing_reason"] = (
            "same collected node and fixture revision; independent call assertions and obligations"
            if len(trace["witnesses"]) > 1
            else "single witness"
        )
    for key, case in descriptions.items():
        case["capability"] = [titles[c] for c in case["obligations"]]
        case["register_status"] = cases[key].status
        for rule in case["obligations"].values():
            if bool(rule["proofs"]) == (key in EXCLUSIONS):
                raise ValueError("unaccounted obligation")
    return {
        "schema": "dante-scenario-plan-v1",
        "scope": only or prefixes,
        "input": "synthetic fixtures, reviewed parameter IDs and declared local tools only",
        "provider_calls_allowed": 0,
        "cases": descriptions,
        "traces": traces,
        "witnesses": witnesses,
    }, selected


if __name__ == "__main__":
    print(json.dumps(compile_plan(tuple(ix.MANIFESTS))[0], sort_keys=True, allow_nan=False))
