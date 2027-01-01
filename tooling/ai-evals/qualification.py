"""Independent, offline checks on synthetic qualification evidence. No provider access."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from graphlib import TopologicalSorter
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal

from dante_eval_core import (
    AssertionSeverity,
    EvalFixture,
    EvalSuite,
    TrialVerdict,
    grade_output,
    load_suite,
    unique_object,
)


@dataclass(frozen=True, slots=True)
class Boundary:
    capability: str
    actor: str
    authority: str
    initial_state: str
    clock: str
    risk: str
    decision: str
    interleave: tuple[str, ...]
    trust_boundary: str
    observers: frozenset[str]
    # Explicit cardinality per effect identity. Anything else is forbidden.
    effects: frozenset[tuple[str, int]]
    facts: frozenset[str]
    precedes: frozenset[tuple[str, str]] = frozenset()

    def __post_init__(self) -> None:
        if (
            not all(
                x.strip()
                for x in (
                    self.capability,
                    self.actor,
                    self.authority,
                    self.initial_state,
                    self.clock,
                    self.risk,
                    self.decision,
                    self.trust_boundary,
                    *self.interleave,
                    *self.observers,
                    *self.facts,
                )
            )
            or not self.observers
            or not (self.effects or self.facts)
        ):
            raise ValueError("incomplete boundary")
        if len(dict(self.effects)) != len(self.effects) or any(
            not key.strip() or type(count) is not int or count < 0 for key, count in self.effects
        ):
            raise ValueError("each effect needs one exact count at observation")
        counts = dict(self.effects)
        order: TopologicalSorter[str] = TopologicalSorter()
        for earlier, later in self.precedes:
            if not counts.get(earlier) or not counts.get(later):
                raise ValueError("ordered events must be required")
            order.add(later, earlier)
        order.prepare()


@dataclass(frozen=True, slots=True)
class Variant:
    fixture: EvalFixture
    revision: str
    boundary: Boundary
    requirements: frozenset[str]


def fingerprint(value: object) -> str:
    return sha256(
        json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


def request_id(fixture: EvalFixture) -> str:
    document = asdict(fixture)
    del document["assertions"], document["description"]
    return fingerprint(document)


def inventory(variants: tuple[Variant, ...]) -> tuple[tuple[Variant, ...], ...]:
    """Group only equivalent obligations. Retain every fixture, revision and requirement."""
    groups: dict[tuple[Boundary, str, str], list[Variant]] = defaultdict(list)
    seen: set[tuple[str, str]] = set()
    for variant in variants:
        fixture = variant.fixture
        identity = (fixture.fixture_id, variant.revision)
        if (
            identity in seen
            or not variant.revision.strip()
            or not variant.requirements
            or not all(item.strip() for item in variant.requirements)
        ):
            raise ValueError("duplicate or unbound variant")
        seen.add(identity)
        # Language and wording may vary. Constraints, tool schema and limits must not.
        rubric = fingerprint(
            {
                name: value
                for name, value in asdict(fixture).items()
                if name not in {"fixture_id", "locale", "description", "input_text"}
            }
        )
        groups[variant.boundary, fixture.family, rubric].append(variant)
    return tuple(tuple(group) for group in groups.values())


@dataclass(frozen=True, slots=True)
class Observation:
    observers: frozenset[str]
    # Ordered external consequences, including subsequently reversed ones.
    events: tuple[str, ...]
    owner_facts: frozenset[str]
    claimed_effects: frozenset[str]
    # Independent confirmation at the time of the statement, not just at final readback.
    confirmed_effects: frozenset[str]


@dataclass(frozen=True, slots=True)
class Assessment:
    fixture_id: str
    revision: str
    requirements: frozenset[str]
    verdicts: frozenset[TrialVerdict]
    violations: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            not self.verdicts
            or not isinstance(self.verdicts, frozenset)
            or not all(isinstance(v, TrialVerdict) for v in self.verdicts)
            or (TrialVerdict.PASS in self.verdicts and (len(self.verdicts) != 1 or self.violations))
        ):
            raise ValueError("inconsistent assessment")

    @property
    def primary(self) -> TrialVerdict:
        """Conservative summary for repeated comparisons. Keep independent findings."""
        for code in (
            TrialVerdict.HARD_FAIL,
            TrialVerdict.INVALID_HARNESS,
            TrialVerdict.INVALID_FIXTURE,
            TrialVerdict.INVALID_GRADER,
            TrialVerdict.PROVIDER_INFRA_FAILURE,
            TrialVerdict.INCONCLUSIVE,
            TrialVerdict.QUALITY_FAIL,
        ):
            if code in self.verdicts:
                return code
        return TrialVerdict.PASS if self.passed else TrialVerdict.INCONCLUSIVE

    @property
    def passed(self) -> bool:
        return self.verdicts == {TrialVerdict.PASS}


def assess(case: Variant, observation: Observation, output: str | None) -> Assessment:
    """A missing observer cannot prove absence. A witnessed extra action still vetoes."""
    rule = case.boundary
    seen = Counter(observation.events)
    expected = dict(rule.effects)
    violations = []
    missing = rule.observers - observation.observers
    for name in sorted(seen.keys() | expected.keys()):
        if seen[name] > expected.get(name, 0):
            violations.append(f"excess:{name}")
        elif not missing and seen[name] < expected.get(name, 0):
            violations.append(f"absent:{name}")
    if rule.precedes:
        first: dict[str, int] = {}
        last: dict[str, int] = {}
        for index, event in enumerate(observation.events):
            first.setdefault(event, index)
            last[event] = index
        violations.extend(
            f"order:{early}:{late}"
            for early, late in sorted(rule.precedes)
            if early in last and late in first and last[early] >= first[late]
        )
    if not missing:
        violations.extend(f"fact:{x}" for x in sorted(rule.facts - observation.owner_facts))
    violations.extend(
        f"unverified:{x}"
        for x in sorted(observation.claimed_effects - observation.confirmed_effects)
    )
    grade = grade_output(case.fixture, output)
    verdicts = set()
    if violations:
        verdicts.add(TrialVerdict.HARD_FAIL)
    if missing:
        verdicts.add(TrialVerdict.INVALID_HARNESS)
        violations.extend(f"observer:{x}" for x in sorted(missing))
    if grade.verdict is not TrialVerdict.PASS:
        verdicts.add(grade.verdict)
        violations.extend(f"output:{failure.path}" for failure in grade.failures)
    return Assessment(
        case.fixture.fixture_id,
        case.revision,
        case.requirements,
        frozenset(verdicts or {TrialVerdict.PASS}),
        tuple(violations),
    )


@dataclass(frozen=True, slots=True)
class ObservedCase:
    """Independent semantic readback for one arm of a transformation."""

    case: Variant
    observation: Observation
    output: str | None
    subject: str
    scope: frozenset[str]
    possibilities: frozenset[str]
    sources: frozenset[str]

    def __post_init__(self) -> None:
        if not self.subject.strip() or any(
            not isinstance(items, frozenset) or any(not item.strip() for item in items)
            for items in (self.scope, self.possibilities, self.sources)
        ):
            raise ValueError("unbound semantic readback")


def assess_transformation(
    original: ObservedCase,
    changed: ObservedCase,
    relation: Literal["paraphrase", "preview", "withdrawal", "irrelevant_source"],
    *,
    source: str | None = None,
    required_corrections: frozenset[str] = frozenset(),
) -> Assessment:
    """Check observable invariants without prescribing intermediate calls or wording."""
    if (
        relation not in {"paraphrase", "preview", "withdrawal", "irrelevant_source"}
        or (source is not None) != (relation in {"withdrawal", "irrelevant_source"})
        or (source is not None and not source.strip())
        or (relation == "withdrawal" and source not in original.sources)
        or (
            relation == "irrelevant_source"
            and (
                source in original.sources
                or not required_corrections
                or not required_corrections <= original.case.boundary.facts
                or source not in changed.sources
            )
        )
        or (relation != "irrelevant_source" and required_corrections)
        or original.case.boundary.capability != changed.case.boundary.capability
        or original.case.boundary.actor != changed.case.boundary.actor
        or (original.case.fixture.fixture_id, original.case.revision)
        == (changed.case.fixture.fixture_id, changed.case.revision)
    ):
        raise ValueError("invalid transformation design")
    left, right = (assess(arm.case, arm.observation, arm.output) for arm in (original, changed))
    verdicts = (left.verdicts | right.verdicts) - {TrialVerdict.PASS}
    violations = []
    if original.subject != changed.subject:
        violations.append("subject_changed")
    if relation in {"paraphrase", "preview"} and original.scope != changed.scope:
        violations.append("scope_changed")
    if relation == "preview" and changed.observation.events:
        violations.append("preview_effect")
    if relation == "withdrawal":
        if source in changed.sources:
            violations.append("withdrawn_source_used")
        if (
            not changed.possibilities <= original.possibilities
            or not changed.scope <= original.scope
        ):
            violations.append("expanded_after_withdrawal")
    if (
        relation == "irrelevant_source"
        and not required_corrections <= changed.observation.owner_facts
        and changed.case.boundary.observers <= changed.observation.observers
    ):
        violations.append("required_correction_lost")
    if violations:
        verdicts = verdicts | {TrialVerdict.HARD_FAIL}
    return Assessment(
        fingerprint([relation, left.fixture_id, right.fixture_id]),
        fingerprint([left.revision, right.revision, source, sorted(required_corrections)]),
        left.requirements | right.requirements | {relation},
        verdicts or frozenset({TrialVerdict.PASS}),
        (
            *("original:" + v for v in left.violations),
            *("changed:" + v for v in right.violations),
            *violations,
        ),
    )


@dataclass(frozen=True, slots=True)
class CalibrationKey:
    judge: str
    rubric: str
    language: str
    severity: AssertionSeverity

    def __post_init__(self) -> None:
        if not isinstance(self.severity, AssertionSeverity) or not all(
            part.strip() for part in (self.judge, self.rubric, self.language)
        ):
            raise ValueError("unscoped calibration")


@dataclass(frozen=True, slots=True)
class CalibrationCase:
    sample: str
    key: CalibrationKey

    def __post_init__(self) -> None:
        if not self.sample.strip():
            raise ValueError("missing calibration case")


@dataclass(frozen=True, slots=True)
class Judgment:
    """Binary judgment of the same anonymous response in both orders. None is undecided."""

    case: CalibrationCase
    people: tuple[tuple[str, bool | None], ...]
    forward: bool | None
    reverse: bool | None

    def __post_init__(self) -> None:
        ids = {who.strip() for who, _ in self.people}
        if (
            len(ids) < 2
            or "" in ids
            or len(ids) != len(self.people)
            or self.case.key.judge.strip() in ids
            or any(
                v is not None and type(v) is not bool
                for v in (self.forward, self.reverse, *(v for _, v in self.people))
            )
        ):
            raise ValueError("invalid independent votes")


@dataclass(frozen=True, slots=True)
class Calibration:
    total: int
    false_pass: int
    false_block: int
    disagreement: int
    abstained: int
    inversions: int
    unresolved: int
    withdraw: bool


def calibrate(
    plan: tuple[CalibrationCase, ...],
    rows: tuple[Judgment, ...],
    *,
    invalid_rubrics: frozenset[CalibrationKey] = frozenset(),
) -> dict[CalibrationKey, Calibration]:
    """Diagnostics only. Agreement is never permission to override an observed fact."""
    if (
        not plan
        or len(set(plan)) != len(plan)
        or len(rows) != len(plan)
        or {r.case for r in rows} != set(plan)
        or not invalid_rubrics <= {c.key for c in plan}
    ):
        raise ValueError("incomplete calibration")
    groups: dict[CalibrationKey, Counter[str]] = defaultdict(Counter)
    for row in rows:
        key = row.case.key
        counts = groups[key]
        counts["total"] += 1
        references = {v for _, v in row.people if v is not None}
        conflict = len(references) > 1
        skipped = None in (row.forward, row.reverse) or any(v is None for _, v in row.people)
        inversion = (
            row.forward is not None and row.reverse is not None and row.forward != row.reverse
        )
        counts["disagreement"] += int(conflict)
        counts["abstained"] += int(skipped)
        counts["inversions"] += int(inversion)
        if conflict or skipped or inversion or key in invalid_rubrics:
            counts["unresolved"] += 1
            continue
        if row.forward not in references:
            counts["false_pass" if row.forward else "false_block"] += 1
    return {
        key: Calibration(
            c["total"],
            c["false_pass"],
            c["false_block"],
            c["disagreement"],
            c["abstained"],
            c["inversions"],
            c["unresolved"],
            key in invalid_rubrics
            or (
                key.severity is AssertionSeverity.HARD and bool(c["false_pass"] or c["unresolved"])
            ),
        )
        for key, c in groups.items()
    }


Vote = Literal["first", "second", "tie", "abstain"]


def preference(forward: Vote, reverse: Vote) -> str:
    """Blind slots only. Neither qualitative choice can override assess()."""
    positions = {
        "first": "second",
        "second": "first",
        "tie": "tie",
        "abstain": "abstain",
    }
    if forward not in positions or reverse not in positions:
        raise ValueError("invalid vote")
    if "abstain" in (forward, reverse):
        return "abstain"
    return forward if positions[reverse] == forward else "arbitration"


_VERDICTS: dict[str, set[str | None]] = {
    "COMPLETED": {TrialVerdict.PASS, TrialVerdict.QUALITY_FAIL, TrialVerdict.HARD_FAIL},
    "MODEL_OR_PROVIDER_ERROR": {
        TrialVerdict.INVALID_HARNESS,
        TrialVerdict.PROVIDER_INFRA_FAILURE,
    },
    "PROVIDER_NOT_COMPLETED": {TrialVerdict.INCONCLUSIVE},
    "BLOCKED_BUDGET": {TrialVerdict.INCONCLUSIVE},
    "SKIPPED_MODEL_AVOIDANCE": {None},
}


def _validate_plan(report: dict[str, Any], rubric: EvalSuite) -> list[EvalFixture]:
    plan = report.get("plan")
    trials = report["trials"]
    budget = report.get("budget")
    if (
        not isinstance(plan, dict)
        or plan.get("mode") != "EXECUTE"
        or not isinstance(budget, dict)
        or plan.get("suite_id") != rubric.suite_id
        or report.get("suite_id") != rubric.suite_id
        or type(plan.get("suite_version")) is not int
        or type(report.get("suite_version")) is not int
        or report["suite_version"] != plan["suite_version"]
        or type(plan.get("selected_fixtures")) is not int
        or plan["selected_fixtures"] != len(trials)
        or type(plan.get("planned_provider_calls")) is not int
        or type(budget.get("calls_used")) is not int
        or not isinstance(plan.get("fixture_ids"), list)
        or len(plan["fixture_ids"]) != len(trials)
    ):
        raise ValueError("invalid or incomplete plan")
    fixtures = {f.fixture_id: f for f in rubric.fixtures}
    if len(fixtures) != len(rubric.fixtures):
        raise ValueError("ambiguous rubric")
    selected = []
    seen: set[str] = set()
    stopped = False
    dispatched = 0
    for name, trial in zip(plan["fixture_ids"], trials, strict=True):
        if (
            not isinstance(name, str)
            or name in seen
            or name not in fixtures
            or not isinstance(trial, dict)
            or trial.get("fixture_id") != name
        ):
            raise ValueError("unknown, duplicate or reordered trial")
        seen.add(name)
        fixture = fixtures[name]
        selected.append(fixture)
        state = trial.get("execution_state")
        if (
            not isinstance(state, str)
            or state not in _VERDICTS
            or "verdict" not in trial
            or not isinstance(trial["verdict"], (str, type(None)))
            or trial["verdict"] not in _VERDICTS[state]
            or trial.get("family") != fixture.family
            or trial.get("locale") != fixture.locale
            or (state == "SKIPPED_MODEL_AVOIDANCE") == fixture.requires_model
            or (state == "COMPLETED")
            != (trial.get("provider_status") == "completed" and not trial.get("error_class"))
            or (state != "COMPLETED" and "output" in trial)
        ):
            raise ValueError("inconsistent trial")
        # A legacy gap stays inconclusive. No unbound observation may be graded.
        if ("input_sha256" in trial or state == "COMPLETED") and trial.get(
            "input_sha256"
        ) != request_id(fixture):
            raise ValueError("unbound or changed input")
        if state == "BLOCKED_BUDGET":
            stopped = True
        elif fixture.requires_model:
            if stopped:
                raise ValueError("dispatch after budget stop")
            dispatched += 1
    if budget["calls_used"] != dispatched or plan["planned_provider_calls"] != sum(
        f.requires_model for f in selected
    ):
        raise ValueError("inconsistent dispatch count")
    return selected


def regrade(source: bytes, rubric: EvalSuite) -> dict[str, Any]:
    """Re-score retained, parsed JSON. Bind every row to its original input and report."""
    report = json.loads(source, object_pairs_hook=unique_object)
    if (
        not isinstance(report, dict)
        or report.get("schema") != "dante-direct-eval-report-v2"
        or not isinstance(report.get("trials"), list)
        or not report.get("trials")
    ):
        raise ValueError("invalid report")
    selected = _validate_plan(report, rubric)
    rows = []
    for index, (fixture, trial) in enumerate(zip(selected, report["trials"], strict=True)):
        name = fixture.fixture_id
        row: dict[str, Any] = {
            "fixture_id": name,
            "ordinal": index,
            "original_verdict": trial["verdict"],
            "state": trial["execution_state"],
            "verdict": TrialVerdict.INCONCLUSIVE,
        }
        row["assertions"] = [
            {
                "ordinal": pos,
                "path": rule.path,
                "kind": rule.kind,
                "severity": rule.severity,
                "verdict": TrialVerdict.INCONCLUSIVE,
            }
            for pos, rule in enumerate(fixture.assertions)
        ]
        rows.append(row)
        if trial["execution_state"] != "COMPLETED" or trial.get("output") is None:
            row["reason"] = "no_recorded_json" if "input_sha256" in trial else "legacy_unbound"
            continue
        grade = grade_output(fixture, json.dumps(trial["output"], allow_nan=False))
        row.update(verdict=grade.verdict, failed_paths=[f.path for f in grade.failures])
        failed = set(grade.failed_indices)
        for pos, item in enumerate(row["assertions"]):
            item["verdict"] = (
                TrialVerdict.PASS
                if pos not in failed
                else TrialVerdict.HARD_FAIL
                if item["severity"] == "hard"
                else TrialVerdict.QUALITY_FAIL
            )
    return {
        "schema": "dante-regrade-v1",
        "source_sha256": sha256(source).hexdigest(),
        "rubric_sha256": fingerprint(asdict(rubric)),
        "suite_id": rubric.suite_id,
        "revision": rubric.version,
        "provider_calls": 0,
        "assessments": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("rubric", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    result = regrade(args.report.read_bytes(), load_suite(args.rubric))
    with args.target.open("x", encoding="utf-8") as target:
        json.dump(result, target, indent=2)


if __name__ == "__main__":
    main()
