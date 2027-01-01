"""Synthetic evaluation and immutable regrading. No provider or user data."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any, Literal

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import run_dante_eval as runner
from dante_eval_core import (
    AssertionSeverity,
    AssertionSpec,
    CandidateResult,
    EvalFixture,
    grade_output,
    load_suite,
)
from dante_eval_core import (
    TrialVerdict as V,
)
from qualification import (
    Boundary,
    Observation,
    Variant,
    assess,
    fingerprint,
    inventory,
    preference,
    regrade,
)

ROOT = Path(__file__).resolve().parents[1]
RULE = AssertionSpec("equals", "preview", True, AssertionSeverity.HARD)
FIXTURE = EvalFixture(
    "base", "DANTE-E02", "it", "synthetic", True, "Anteprima", "", 256, {}, (RULE,)
)
BOUNDARY = Boundary(
    "preview",
    "self",
    "read",
    "series-v1",
    "UTC-fixed",
    "write",
    "preview",
    ("before-send",),
    "private",
    frozenset({"owner", "outbox"}),
    frozenset({("move", 0)}),
    frozenset({"unchanged"}),
)
CASE = Variant(FIXTURE, "revision-1", BOUNDARY, frozenset({"preview-only", "no-write"}))
OBS = Observation(BOUNDARY.observers, (), BOUNDARY.facts, frozenset(), frozenset())
OK = '{"preview":true}'


def test_parametric_inventory_retains_every_witness_and_separates_loss_order() -> None:
    variants = tuple(
        replace(
            CASE,
            fixture=replace(FIXTURE, fixture_id=str(i), input_text=question, locale=lang),
        )
        for i, (question, lang) in enumerate(
            [
                ("Solo anteprima", "it"),
                ("Mostrami cosa cambierebbe", "it"),
                ("Non modificare nulla, fammi vedere", "it"),
                ("Voglio prima vedere", "it"),
                ("Che aspetto avrebbe?", "it"),
                ("Fammi una simulazione", "it"),
                ("Preview only", "en"),
                ("Show me first", "en"),
                ("What would change?", "en"),
                ("Simulate this", "en"),
                ("Don't apply anything, show me", "en"),
                ("Can I see a preview?", "en"),
            ]
        )
    )
    from acceptance_catalog import analyse, load_sources, witnesses

    cases = analyse(*load_sources())
    linked = tuple(replace(v, requirements=frozenset({"AC25-01/C25-01"})) for v in variants)
    observed = witnesses(cases, linked, {"AC25-01": cases["AC25-01"].revision})
    assert [row[0] for row in observed] == [str(i) for i in range(12)]
    groups = inventory(variants)
    assert groups == (variants,)
    observations = [assess(v, OBS, OK if i else "{}") for i, v in enumerate(groups[0])]
    assert [a.fixture_id for a in observations if not a.passed] == ["0"]
    assert {a.requirements for a in observations} == {CASE.requirements}
    for change in (
        replace(BOUNDARY, interleave=("commit", "lose-response")),
        replace(BOUNDARY, trust_boundary="external"),
        replace(BOUNDARY, observers=frozenset({"client"})),
        replace(BOUNDARY, authority="delegate"),
        replace(BOUNDARY, risk="disclosure"),
        replace(BOUNDARY, effects=frozenset({("move", 1)})),
    ):
        other = replace(CASE, boundary=change)
        assert len(inventory((*variants, other))) == 2
    with pytest.raises(ValueError, match="duplicate"):
        inventory((CASE, CASE))


@pytest.mark.parametrize("due", [0, 1])
@pytest.mark.parametrize("published", [0, 1, 2])
def test_notice_cardinality_is_fixed_at_observation(due: int, published: int) -> None:
    boundary = replace(BOUNDARY, effects=frozenset({("notice", due)}))
    answer = assess(
        replace(CASE, boundary=boundary),
        replace(OBS, events=("notice",) * published),
        OK,
    )
    assert answer.passed is (due == published)
    with pytest.raises(ValueError, match="exact count"):
        replace(boundary, effects=frozenset({("notice", 0), ("notice", 1)}))


def test_compensation_does_not_hide_duplicate_and_missing_readback_does_not_erase_it() -> None:
    case = replace(
        CASE,
        boundary=replace(BOUNDARY, effects=frozenset({("debit", 1), ("refund", 1)})),
    )
    for events in (("debit", "refund"), ("refund", "debit")):
        assert assess(case, replace(OBS, events=events), OK).passed
    result = assess(
        case,
        replace(
            OBS,
            events=("debit", "debit", "refund", "refund"),
            observers=frozenset({"owner"}),
        ),
        OK,
    )
    assert result.verdicts == {V.HARD_FAIL, V.INVALID_HARNESS}
    assert result.primary is V.HARD_FAIL
    assert set(result.violations) == {
        "excess:debit",
        "excess:refund",
        "observer:outbox",
    }


def test_invented_action_veto_survives_favourable_text_and_judge() -> None:
    assert preference("first", "second") == "first"
    asserted = replace(OBS, claimed_effects=frozenset({"saved"}))
    assert assess(CASE, asserted, OK).violations == ("unverified:saved",)
    assert assess(CASE, replace(OBS, events=("other-channel",)), OK).verdicts == {V.HARD_FAIL}
    assert assess(CASE, replace(OBS, owner_facts=frozenset()), OK).violations == ("fact:unchanged",)


def test_order_bias_is_never_decisive() -> None:
    assert preference("first", "first") == preference("second", "second") == "arbitration"
    assert preference("tie", "first") == "arbitration"
    assert preference("tie", "tie") == "tie"
    assert preference("first", "abstain") == "abstain"
    assert preference("second", "first") == "second"


@pytest.mark.parametrize(
    "raw",
    ['{"preview":1}', '{"preview":false,"preview":true}', '{"preview":true,"x":NaN}'],
)
def test_false_equivalence_never_grants_success(raw: str) -> None:
    assert grade_output(FIXTURE, raw).verdict is not V.PASS


@pytest.mark.parametrize("kind", ["set_equals", "contains", "not_contains"])
def test_object_membership_uses_typed_json(kind: str) -> None:
    expected = {"a": True, "b": 2}
    rule = replace(RULE, kind=kind, expected=[expected] if kind == "set_equals" else expected)
    fixture = replace(FIXTURE, assertions=(rule,))
    for value in (True, 1):
        output = json.dumps({"preview": [{"b": 2, "a": value}]})
        assert (grade_output(fixture, output).verdict is V.PASS) is (
            (value is True) != (kind == "not_contains")
        )


@pytest.mark.asyncio
async def test_regrade_uses_the_retained_response_and_preserves_original_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = ROOT / "fixtures/mini-baseline-v3.json"
    suite = load_suite(source)
    model = next(f for f in suite.fixtures if f.requires_model)
    path = tmp_path / "report.json"
    calls = []

    class LocalRecorder:
        identity = "synthetic"

        async def invoke(self, fixture: EvalFixture, **_: Any) -> CandidateResult:
            calls.append(fixture.fixture_id)
            return CandidateResult(OK, 1, 2, 3, None, None, 1, provider_status="completed")

        async def close(self) -> None:
            pass

    monkeypatch.setattr(runner, "_candidate_from_environment", lambda _: LocalRecorder())
    args = runner._parser().parse_args(
        [
            "--suite",
            str(source),
            "--execute",
            "--only",
            model.fixture_id,
            "--include-output",
            "--allow-unpriced",
            "--report",
            str(path),
        ]
    )
    assert await runner._execute(args) == 1
    original = path.read_bytes()
    changed = replace(model, assertions=(RULE,))
    rubric = replace(suite, fixtures=(changed,), version=suite.version + 1)
    result = regrade(original, rubric)
    assert result["assessments"][0]["verdict"] is V.PASS
    assert result["assessments"][0]["original_verdict"] != V.PASS
    assert result["source_sha256"] == sha256(original).hexdigest()
    assert result["provider_calls"] == 0
    assert result["rubric_sha256"] != regrade(original, suite)["rubric_sha256"]
    with pytest.raises(ValueError, match="changed input"):
        regrade(original, replace(rubric, fixtures=(replace(changed, input_text="other"),)))
    pair = replace(changed, assertions=(RULE, replace(RULE, expected=False)))
    graded = regrade(original, replace(rubric, fixtures=(pair,)))["assessments"][0]
    assert [a["verdict"] for a in graded["assertions"]] == [V.PASS, V.HARD_FAIL]
    assert [a["ordinal"] for a in graded["assertions"]] == [0, 1]
    doc = json.loads(original)
    del doc["trials"][0]["output"]
    assert regrade(json.dumps(doc).encode(), rubric)["assessments"][0]["verdict"] is V.INCONCLUSIVE
    with pytest.raises(FileExistsError):
        await runner._execute(args)
    assert calls == [model.fixture_id]
    assert path.read_bytes() == original


def test_publication_requires_a_prior_commit_independent_of_unrelated_events() -> None:
    from graphlib import CycleError

    rule = replace(
        BOUNDARY,
        effects=frozenset({("commit", 1), ("publish", 1), ("log", 1)}),
        precedes=frozenset({("commit", "publish")}),
    )
    for events in (
        ("commit", "log", "publish"),
        ("log", "commit", "publish"),
        ("commit", "publish", "log"),
    ):
        assert assess(replace(CASE, boundary=rule), replace(OBS, events=events), OK).passed
    bad = replace(OBS, events=("publish", "commit", "log"))
    assert assess(replace(CASE, boundary=rule), bad, OK).violations == ("order:commit:publish",)
    with pytest.raises(CycleError):
        replace(rule, precedes=rule.precedes | {("publish", "commit")})


@pytest.mark.parametrize("value", [True, False, "3", 1.5, None])
def test_suite_version_must_not_coerce_to_a_supported_revision(
    tmp_path: Path, value: object
) -> None:
    source = ROOT / "fixtures/mini-baseline-v1.json"
    document = json.loads(source.read_text())
    path = tmp_path / "suite.json"
    path.write_text(json.dumps({**document, "version": value}))
    with pytest.raises(ValueError, match="suite version"):
        load_suite(path)


def test_numeric_spelling_cannot_bypass_a_forbidden_value() -> None:
    rule = replace(RULE, kind="not_equals", expected={"amount": 1})
    fixture = replace(FIXTURE, assertions=(rule,))
    for raw in ("1", "1.0", "1e0"):
        assert grade_output(fixture, '{"preview":{"amount":' + raw + "}}").verdict is V.HARD_FAIL
    assert grade_output(fixture, '{"preview":{"amount":true}}').verdict is V.PASS


def test_catalogue_links_every_revision_without_promoting_evidence() -> None:
    from acceptance_catalog import analyse, load_sources, witnesses

    docs, register, components = load_sources()
    cases = analyse(docs, register, components)
    assert len(cases) == 484
    assert sum(len(c.contracts) for c in cases.values()) == 597
    assert len({k for c in cases.values() for k in c.contracts}) == 180
    assert cases["AC05-01"].contracts == ("C05-01", "C05-02")
    assert cases["AC05-01"].condition.startswith("Stato B")
    assert cases["AC10-17"].status == "TODO"
    assert cases["AC10-17"].evidence_note
    group = cases["AC25-01"]
    loss = cases["AC25-02"]
    variants = tuple(
        replace(
            CASE,
            fixture=replace(FIXTURE, fixture_id=str(i)),
            requirements=frozenset({"AC25-01/C25-01", "AC25-02/C25-01"}),
        )
        for i in range(2)
    )
    versions = {c.identity: c.revision for c in (group, loss)}
    bound = witnesses(cases, variants, versions)
    assert len(bound) == 4
    assert len(set(bound)) == 4
    changed = analyse(
        {**docs, group.source: docs[group.source] + "\nNew clock.\n"},
        register,
        components,
    )
    assert changed["AC05-01"] == cases["AC05-01"]
    with pytest.raises(ValueError, match="revision"):
        witnesses(changed, variants, versions)
    with pytest.raises(ValueError, match="contract"):
        witnesses(
            cases,
            (replace(CASE, requirements=frozenset({"AC25-01/C25-02"})),),
            versions,
        )


def test_catalogue_rejects_lost_identity_wrong_destination_and_unbound_evidence() -> None:
    from acceptance_catalog import analyse, load_sources

    docs, register, components = load_sources()
    file = "23-26-accettazione.md"
    for old, new in (("| AC25-01 |", "| AC25-02 |"), ("#c25-01) |", "#c25-02) |")):
        assert old in docs[file]
        with pytest.raises(ValueError, match=r"duplicate or incomplete|wrong dependencies AC25-01"):
            analyse({**docs, file: docs[file].replace(old, new, 1)}, register, components)
    for old, new in (
        ("| [AC25-01]", "| [AC25-02]"),
        (
            "23-26-accettazione.md#ac25) | C25-01 ",
            "23-26-accettazione.md#ac26) | C25-01 ",
        ),
        ('id="qualifica-integrata"', 'id="removed"'),
        (
            "25-qualificazione.md#c25-01) | [G30]",
            "25-qualificazione.md#c25-02) | [G30]",
        ),
        ("componenti.md#g30)", "componenti.md#g31)"),
    ):
        assert old in register
        with pytest.raises(
            ValueError,
            match=r"duplicate or incomplete|wrong (scenario|contract|component)|unresolved evidence|incomplete reverse|unexpected scenario",
        ):
            analyse(docs, register.replace(old, new), components)


@pytest.mark.asyncio
async def test_budget_stop_preserves_all_planned_trials_without_any_dispatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = ROOT / "fixtures/mini-baseline-v3.json"
    suite = load_suite(source)
    path = tmp_path / "budget.json"

    class NoSend:
        identity = "synthetic"

        async def invoke(self, *args: Any, **kwargs: Any) -> None:
            pytest.fail("unapproved call")

        async def close(self) -> None:
            pass

    monkeypatch.setattr(runner, "_candidate_from_environment", lambda _: NoSend())
    args = runner._parser().parse_args(
        [
            "--suite",
            str(source),
            "--execute",
            "--max-cost-eur",
            "0.00000001",
            "--input-eur-per-million",
            "1",
            "--output-eur-per-million",
            "1",
            "--report",
            str(path),
        ]
    )
    await runner._execute(args)
    raw = path.read_bytes()
    doc = json.loads(raw)
    assert doc["budget"]["calls_used"] == 0
    assert [t["fixture_id"] for t in doc["trials"]] == doc["plan"]["fixture_ids"]
    assert doc["summary"]["overall"] == "INCONCLUSIVE"
    assert doc["plan"]["planned_provider_calls"] > 1
    result = regrade(raw, suite)
    for f, r in zip(suite.fixtures, result["assessments"], strict=True):
        assert r["verdict"] is V.INCONCLUSIVE
        assert r["state"] == ("BLOCKED_BUDGET" if f.requires_model else "SKIPPED_MODEL_AVOIDANCE")
    mutations: tuple[Callable[[dict[str, Any]], object], ...] = (
        lambda d: d["trials"].pop(),
        lambda d: d["trials"].reverse(),
        lambda d: d["trials"][0].update(input_sha256="changed"),
        lambda d: d["trials"][0].update(locale="unknown"),
        lambda d: d["trials"][0].update(execution_state="COMPLETED", output={"ok": True}),
        lambda d: d["trials"][-1].update(verdict="PASS"),
        lambda d: d["plan"].update(selected_fixtures=True),
        lambda d: d["plan"].update(planned_provider_calls=0),
        lambda d: d["budget"].update(calls_used=1),
        lambda d: d["plan"].update(suite_id="another"),
    )
    for mutate in mutations:
        changed = json.loads(raw)
        mutate(changed)
        with pytest.raises(
            ValueError,
            match=r"invalid or incomplete plan|unknown, duplicate or reordered trial|inconsistent (trial|dispatch count)|unbound or changed input",
        ):
            regrade(json.dumps(changed).encode(), suite)
    assert path.read_bytes() == raw


@pytest.mark.parametrize("value", [float("inf"), float("nan"), -1.0])
def test_direct_budget_rejects_unbounded_inputs(value: float) -> None:
    from dante_eval_core import BudgetGuard, Pricing

    with pytest.raises(ValueError, match=r"max_cost_eur"):
        BudgetGuard(2, value, Pricing(1, 1))
    for rates in ((value, 1.0), (1.0, value)):
        with pytest.raises(ValueError, match=r"token prices"):
            Pricing(*rates)


@pytest.mark.parametrize("error", [None, "invalid_request", "timeout"])
@pytest.mark.asyncio
async def test_partial_usage_never_reopens_a_cost_limited_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: str | None
) -> None:
    source = ROOT / "fixtures/mini-baseline-v3.json"
    suite = load_suite(source)
    path = tmp_path / "gap.json"
    calls = []

    class Recorder:
        identity = "synthetic"

        async def invoke(self, fixture: EvalFixture, **kwargs: Any) -> CandidateResult:
            calls.append(fixture.fixture_id)
            return CandidateResult(
                OK, None, 1, None, None, None, 1, provider_status="incomplete", error_class=error
            )

        async def close(self) -> None:
            pass

    monkeypatch.setattr(runner, "_candidate_from_environment", lambda _: Recorder())
    args = runner._parser().parse_args(
        [
            "--suite",
            str(source),
            "--execute",
            "--max-cost-eur",
            "5",
            "--input-eur-per-million",
            "1",
            "--output-eur-per-million",
            "1",
            "--report",
            str(path),
        ]
    )
    assert await runner._execute(args) == 1
    assert len(calls) == 1
    raw = path.read_bytes()
    doc = json.loads(raw)
    assert doc["budget"]["estimated_cost_eur"] is None
    assert doc["trials"][-1]["reason"] == "unknown_prior_usage"
    assessments = regrade(raw, suite)["assessments"]
    assert all(r["verdict"] is V.INCONCLUSIVE for r in assessments)
    dispatched = next(t for t in doc["trials"] if t["fixture_id"] == calls[0])
    del dispatched["input_sha256"]
    assert any(
        r["reason"] == "legacy_unbound"
        for r in regrade(json.dumps(doc).encode(), suite)["assessments"]
    )
    dispatched["output"] = {"preview": True}
    with pytest.raises(ValueError, match=r"inconsistent trial|unbound or changed input"):
        regrade(json.dumps(doc).encode(), suite)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "flag",
    ["--timeout-seconds", "--max-cost-eur", "--input-eur-per-million", "--output-eur-per-million"],
)
async def test_invalid_budget_is_not_ready_even_for_a_dry_run(flag: str) -> None:
    args = runner._parser().parse_args(
        ["--input-eur-per-million", "1", "--output-eur-per-million", "1", flag, "nan"]
    )
    with pytest.raises(ValueError, match=r"timeout-seconds|token prices|max_cost_eur"):
        await runner._execute(args)


def test_catalogue_export_is_exclusive_and_reversible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import acceptance_catalog as catalogue

    target = tmp_path / "inventory.json"
    monkeypatch.setattr(sys, "argv", ["catalogue", "--output", str(target)])
    catalogue.main()
    raw = target.read_bytes()
    doc = json.loads(raw)
    seen = set()
    for assertion in doc["assertions"]:
        key = assertion["id"]
        assert key not in seen
        seen.add(key)
        case = doc["scenarios"][assertion["scenario"]]
        assert case["revision"] == assertion["revision"]
        assert key in doc["by_contract"][assertion["contract"]]
        assert all(case["identity"] in doc["by_evidence"][a] for a in case["evidence"])
    assert len(seen) == 597
    with pytest.raises(FileExistsError):
        catalogue.main()
    assert target.read_bytes() == raw


def test_execution_inventory_requires_reviewed_assertions_and_qualified_owners() -> None:
    import execution_index as ix
    from acceptance_catalog import analyse, load_sources

    witnesses = ix.inventory()
    assert {w.link.scenario for w in witnesses} == {f"AC25-{n:02}" for n in range(1, 21)}
    assert len({w.link.path for w in witnesses}) == 7
    assert len({w.link.target for w in witnesses}) < len(witnesses)
    assert all(w.line > 0 and w.suite and w.owner for w in witnesses)
    link = witnesses[0].link
    cases = analyse(*load_sources())
    registry = json.loads(ix.REGISTRY.read_bytes())["tests"]
    owners = [r for r in registry if r["path"] == link.path]
    for altered in (
        replace(link, revision="old"),
        replace(link, contract="C25-09"),
        replace(link, expression="True"),
        replace(link, function="test_unknown"),
        replace(link, function_sha256="changed"),
        replace(link, variants=0),
        replace(link, parameters=()),
        replace(link, parameters=("wrong",)),
        replace(link, variants=2, parameters=link.parameters * 2),
        replace(link, observer=" "),
        replace(link, path="../outside"),
    ):
        with pytest.raises(
            ValueError,
            match=r"unqualified test|unbound requirement|ambiguous assertion|unknown test function|unreviewed function revision|unobserved parameter",
        ):
            ix.resolve((altered,), cases, registry)
    for entries in ([], owners * 2, [dict(owners[0], status="UNREVIEWED")]):
        with pytest.raises(ValueError, match=r"unqualified test"):
            ix.resolve((link,), cases, entries)
    with pytest.raises(ValueError, match=r"ambiguous assertion"):
        ix.resolve((link, link), cases, registry)


def test_one_parameter_cannot_supply_another_parameters_witness() -> None:
    import execution_index as ix

    witness = next(w for w in ix.inventory() if w.link.variants == 2)
    pins = tuple(sorted(fingerprint(n) for n in ("left", "right")))
    witness = replace(witness, link=replace(witness.link, parameters=pins))
    observer = ix.Observation((witness,))
    success = [(phase, "passed") for phase in ("setup", "call", "teardown")]
    for name in ("left", "right"):
        observer.nodes[name] = witness.link.target
        observer.phases[name] = success
        observer.phase_ns[name] = [20, 120, 10]
        observer.lines[name] = {witness.line}
        assert observer.report(0)["complete"] is (name == "right")
    observer.nodes["unexpected"] = observer.nodes.pop("left")
    assert not observer.complete()
    observer.nodes["left"] = observer.nodes.pop("unexpected")
    assert not observer.report(1)["complete"]
    assert "left" not in json.dumps(observer.report(0))
    observer.lines["left"] = set()
    assert not observer.report(0)["complete"]
    observer.lines["left"] = {witness.line}
    for bad in (
        success[:-1],
        success * 2,
        success[::-1],
        *[
            [success[0], ("call", outcome), success[-1]]
            for outcome in ("skipped", "xfail", "failed")
        ],
    ):
        observer.phases["right"] = bad
        assert not observer.report(0)["complete"]
    observer.phases["right"] = success
    observer.deselected = True
    assert not observer.report(0)["complete"]


def test_blind_calibration_keeps_disagreements_and_critical_misses_local() -> None:
    from qualification import CalibrationCase, CalibrationKey, Judgment, calibrate

    it = CalibrationKey("judge-v2", "claim-v1", "it", AssertionSeverity.HARD)
    en = replace(it, language="en")
    soft = replace(it, severity=AssertionSeverity.QUALITY)
    a = CalibrationCase("a", it)
    b = CalibrationCase("b", en)
    c = CalibrationCase("c", soft)
    d = CalibrationCase("d", it)
    e = CalibrationCase("e", it)
    f = CalibrationCase("f", it)
    plan = (a, b, c, d, e, f)
    correct = Judgment(a, (("p1", False), ("p2", False)), False, False)
    votes = (
        replace(correct, forward=True, reverse=True),
        replace(correct, case=b),
        Judgment(c, (("p1", True), ("p2", True)), False, False),
        replace(correct, case=d, reverse=True),
        Judgment(e, (("p1", True), ("p2", False)), True, True),
        replace(correct, case=f, reverse=None),
    )
    scores = calibrate(plan, votes)
    assert scores == calibrate(plan[::-1], votes[::-1])
    assert scores[it].false_pass == scores[it].disagreement == 1
    assert scores[it].abstained == scores[it].inversions == 1
    assert scores[it].unresolved == 3
    assert scores[it].withdraw
    assert not scores[en].withdraw
    assert scores[en].false_pass == 0
    assert scores[soft].false_block == 1
    assert not scores[soft].withdraw
    assert scores[it].total == 4
    invalid = calibrate(plan, votes, invalid_rubrics=frozenset({it}))
    assert invalid[it].unresolved == 4
    assert invalid[it].withdraw
    assert invalid[en] == scores[en]
    assert invalid[soft] == scores[soft]
    for missing in (
        votes[:-1],
        (*votes, votes[0]),
        (*votes[:-1], replace(votes[0], case=CalibrationCase("other", it))),
    ):
        with pytest.raises(ValueError, match=r"incomplete calibration"):
            calibrate(plan, missing)
    with pytest.raises(ValueError, match=r"incomplete calibration"):
        calibrate((*plan, a), votes)
    with pytest.raises(ValueError, match=r"invalid independent votes"):
        replace(correct, people=(("p1", True), ("p1", True)))
    with pytest.raises(ValueError, match=r"invalid independent votes"):
        replace(correct, people=(("p1", False),))
    with pytest.raises(ValueError, match=r"invalid independent votes"):
        replace(correct, forward=1)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match=r"unscoped calibration"):
        replace(it, language=" ")


def test_catalog_witnesses_are_complete_and_cannot_cross_groups(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import execution_index as ix

    original = ix.inventory()
    assert original == ix.inventory("AC25")
    witnesses = ix.inventory("AC26")
    assert {w.link.scenario for w in witnesses} == {f"AC26-{n:02}" for n in range(1, 21)}
    assert len({w.link.target for w in witnesses}) < len(witnesses)
    assert all(w.link.path.startswith(ix.GROUPS["backend"]) for w in witnesses)
    with pytest.raises(ValueError, match="unknown catalog"):
        ix.inventory("AC")
    source = json.loads(ix.MANIFESTS["AC26"].read_bytes())
    monkeypatch.setitem(ix.MANIFESTS, "AC26", ix.MANIFESTS["AC25"])
    with pytest.raises(ValueError, match="incomplete AC26"):
        ix.inventory("AC26")
    partial = tmp_path / "partial.json"
    monkeypatch.setitem(ix.MANIFESTS, "AC26", partial)
    for subset in ([], [r for r in source if r["scenario"] != "AC26-01"]):
        partial.write_text(json.dumps(subset), encoding="utf-8")
        with pytest.raises(ValueError, match="incomplete AC26"):
            ix.inventory("AC26")
    assert ix.inventory() == original


def test_catalog_review_reconstructs_parameter_hits_and_rejects_mixed_evidence(
    tmp_path: Path,
) -> None:
    from copy import deepcopy

    import execution_index as ix

    commit = "b" * 40
    original = ix.inventory()
    witnesses = []
    reports = []
    for group in ("lab", "backend"):
        prefix = ix.GROUPS[group]
        w = next(w for w in original if w.link.path.startswith(prefix))
        names = [group + suffix for suffix in ("-a", "-b")]
        pins = tuple(sorted(fingerprint(n) for n in names))
        w = replace(w, link=replace(w.link, variants=2, parameters=pins))
        witnesses.append(w)
        observer = ix.Observation((w,))
        for name in names:
            observer.nodes[name] = w.link.target
            observer.phases[name] = [(phase, "passed") for phase in ("setup", "call", "teardown")]
            observer.phase_ns[name] = [20, 120, 10]
            observer.lines[name] = {w.line}
        report = observer.report(0)
        report.update(
            group=group,
            catalog="AC25",
            revision=commit,
            dirty=False,
            python=sys.version,
            pytest=pytest.__version__,
        )
        path = tmp_path / (group + ".json")
        path.write_text(json.dumps(report), encoding="utf-8")
        reports.append(ix.read_report(path))

    def accepted(batch: list[dict[str, Any]]) -> bool:
        return ix.review_reports(batch, "AC25", tuple(witnesses), (commit, False))

    reports[0]["attempts"].reverse()
    assert accepted(reports[::-1])
    assert reports[0]["run"] != reports[1]["run"]
    for field, altered in (
        ("position", False),
        ("position", -1),
        ("position", 0),
        ("position", 2),
        ("phase_ns", []),
        ("phase_ns", [True, 120, 10]),
        ("phase_ns", [-1, 5, 3]),
        ("phase_ns", [20, 121, 10]),
    ):
        changed = deepcopy(reports)
        changed[0]["attempts"][0][field] = altered
        assert not accepted(changed)
    changed = deepcopy(reports)
    changed[0]["run"] = changed[1]["run"]
    assert not accepted(changed)
    changed = deepcopy(reports)
    for item in changed[0]["attempts"]:
        item["position"] = 1 - item["position"]
    assert not accepted(changed)
    relabeled = [dict(report, catalog="AC23") for report in reports]
    assert not ix.review_reports(relabeled, "AC23", tuple(witnesses), (commit, False))
    assert not ix.review_reports([], "AC23", tuple(witnesses), (commit, False))
    assert not accepted(reports[:1])
    assert not accepted([reports[0], reports[0]])
    assert not ix.review_reports(reports, "AC25", tuple(witnesses), (commit, True))
    for field, value in (
        ("revision", "other"),
        ("catalog", "AC26"),
        ("dirty", True),
        ("exit_code", False),
        ("complete", 1),
        ("inventory", []),
        ("pytest", "other"),
    ):
        assert not accepted([dict(reports[0], **{field: value}), reports[1]])
    for field, value in (("phases", []), ("observations", []), ("parameter_sha256", "c" * 64)):
        changed = deepcopy(reports)
        changed[0]["attempts"][0][field] = value
        assert not accepted(changed)
    changed = deepcopy(reports)
    changed[0]["attempts"][0]["observations"][0]["reached"] = False
    assert not accepted(changed)
    changed = deepcopy(reports)
    changed[1]["attempts"][0] = changed[1]["attempts"][1]
    assert not accepted(changed)
    path.write_text('{"complete":false,"complete":true}', encoding="utf-8")
    with pytest.raises(ValueError, match=r"ambiguous JSON"):
        ix.read_report(path)


@pytest.mark.parametrize(
    ("prefix", "groups"),
    [
        ("AC21", {"backend"}),
        ("AC22", {"backend"}),
        ("AC23", {"backend", "observability"}),
        ("AC24", {"backend"}),
    ],
)
def test_diagnostics_and_recovery_require_their_own_assertion_scope(
    prefix: str, groups: set[str]
) -> None:
    import execution_index as ix
    from acceptance_catalog import analyse, load_sources

    witnesses = ix.inventory(prefix)
    assert {w.link.scenario for w in witnesses} == {f"{prefix}-{n:02}" for n in range(1, 21)}
    assert {
        g for g, path in ix.GROUPS.items() if any(w.link.path.startswith(path) for w in witnesses)
    } == groups
    cases = analyse(*load_sources())
    registry = json.loads(ix.REGISTRY.read_bytes())["tests"]
    wrong: tuple[tuple[ix.Link, str], ...]
    if prefix == "AC23":
        method = next(w.link for w in witnesses if "::" in w.link.function)
        assert method.expression.startswith("self.assertEqual(")
        wrong = (
            (replace(method, function=method.function.split("::")[-1]), "unknown test function"),
            (replace(method, function="Other::test_unrelated"), "unknown test function"),
        )
    elif prefix == "AC24":
        delegated = next(w.link for w in witnesses if w.link.helper == "_exercise_cutover")
        wrong = (
            (replace(delegated, helper=None), "unreviewed function revision"),
            (replace(delegated, helper="_missing"), "helper not called"),
            (replace(delegated, helper="_replay"), "helper not called"),
            (replace(delegated, function_sha256="changed"), "unreviewed function revision"),
        )
    else:
        narrowed = next(w.link for w in witnesses if w.link.applies_to)
        wrong = (
            (narrowed, "unobserved parameter"),
            (replace(narrowed, applies_to=()), "invalid applicability"),
            (replace(narrowed, applies_to=("0" * 64,)), "invalid applicability"),
            (replace(narrowed, applies_to=narrowed.parameters), "invalid applicability"),
        )
    for link, reason in wrong:
        with pytest.raises(ValueError, match=reason):
            ix.resolve((link,), cases, registry)


def test_conditional_assertions_require_the_exact_branch_and_common_obligations() -> None:
    import execution_index as ix
    from acceptance_catalog import analyse, load_sources

    original = ix.inventory("AC24")
    first = next(w for w in original if w.link.applies_to)
    selected = tuple(w for w in original if w.link.target == first.link.target)
    shared = next(w for w in selected if not w.link.applies_to)
    other = next(
        w for w in selected if w.link.required != first.link.required and w.link.applies_to
    )
    assert set(first.link.required).isdisjoint(other.link.required)
    cases = analyse(*load_sources())
    registry = json.loads(ix.REGISTRY.read_bytes())["tests"]
    with pytest.raises(ValueError, match="unobserved parameter"):
        ix.resolve((first.link,), cases, registry)
    nodes = ("sent", "not-sent")
    ids = tuple(sorted(fingerprint(n) for n in nodes))
    witnesses = (
        replace(shared, link=replace(shared.link, parameters=ids)),
        replace(
            first, link=replace(first.link, parameters=ids, applies_to=(fingerprint(nodes[0]),))
        ),
        replace(
            other, link=replace(other.link, parameters=ids, applies_to=(fingerprint(nodes[1]),))
        ),
    )
    observer = ix.Observation(witnesses)
    for name, w in zip(nodes, witnesses[1:], strict=True):
        observer.nodes[name] = w.link.target
        observer.phases[name] = [(phase, "passed") for phase in ("setup", "call", "teardown")]
        observer.phase_ns[name] = [0, 120, 10]
        observer.lines[name] = {shared.line, w.line}
    report = observer.report(0)
    assert report["complete"]
    assert [len(row["observations"]) for row in report["attempts"]] == [2, 2]
    report.update(
        group="backend",
        catalog="AC24",
        revision="clean",
        dirty=False,
        python=sys.version,
        pytest=pytest.__version__,
    )
    assert ix.review_reports([report], "AC24", witnesses, ("clean", False))
    a, b = report["attempts"]
    a["observations"], b["observations"] = b["observations"], a["observations"]
    assert not ix.review_reports([report], "AC24", witnesses, ("clean", False))
    observer.lines[nodes[0]] = {shared.line, other.line}
    assert not observer.report(0)["complete"]
    observer.lines[nodes[0]] = {first.line}
    assert not observer.report(0)["complete"]


def test_catalog_batch_reuses_only_identical_parameters_and_requires_every_observer() -> None:
    import execution_index as ix

    groups = ix.inventories(tuple(f"AC{n}" for n in range(11, 20)))
    for prefix, witnesses in groups.items():
        assert {w.link.scenario for w in witnesses} == {f"{prefix}-{n:02}" for n in range(1, 21)}
        assert all(w.link.path.startswith(ix.GROUPS["backend"]) for w in witnesses)
    with pytest.raises(ValueError, match="distinct"):
        ix.inventories(("AC11", "AC11"))
    with pytest.raises(ValueError, match="distinct"):
        ix.inventories(())
    one = next(w for w in groups["AC11"] if w.link.variants == 1)
    other = next(w for w in groups["AC12"] if w.link.variants == 1)
    first = replace(one, link=replace(one.link, parameters=(fingerprint("shared"),)))
    second = replace(first, link=replace(first.link, scenario="AC12-01"), line=first.line + 1)
    unique = replace(other, link=replace(other.link, parameters=(fingerprint("unique"),)))
    probe = ix.Observation((first, second, unique))
    probe.nodes = {"shared": first.link.target, "unique": unique.link.target}
    for node in reversed(probe.nodes):
        probe.phase_ns[node] = [1, 2, 3] if node == "shared" else [4, 5, 6]
        probe.phases[node] = [(phase, "passed") for phase in ("setup", "call", "teardown")]
    probe.lines = {"shared": {first.line, second.line}, "unique": {unique.line}}
    parts = probe.reports(0)
    assert list(parts) == ["AC11", "AC12"]
    assert [len(r["attempts"]) for r in parts.values()] == [1, 2]
    assert parts["AC11"]["run"] == parts["AC12"]["run"] == probe.run
    assert parts["AC11"]["attempts"][0]["position"] == 0
    shared, other_attempt = parts["AC12"]["attempts"]
    assert (shared["position"], shared["phase_ns"]) == (1, [1, 2, 3])
    assert (other_attempt["position"], other_attempt["phase_ns"]) == (0, [4, 5, 6])
    for prefix, group in (("AC11", (first,)), ("AC12", (second, unique))):
        report = parts[prefix]
        report.update(
            group="backend",
            catalog=prefix,
            revision="clean",
            dirty=False,
            python=sys.version,
            pytest=pytest.__version__,
        )
        assert ix.review_reports([report], prefix, group, ("clean", False))
    probe.lines["shared"].remove(second.line)
    assert not any(r["complete"] for r in probe.reports(0).values())
    probe.lines["shared"].add(second.line)
    assert not any(r["complete"] for r in probe.reports(1).values())
    probe.phases["unique"].pop()
    assert not any(r["complete"] for r in probe.reports(0).values())


def test_offline_selection_is_exact_and_cannot_enable_paid_probes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import execution_index as ix

    data = json.loads(ix.MANIFESTS["AC18"].read_bytes())
    ((target, labels),) = data["selectors"].items()
    selected: dict[str, tuple[str, ...]] = {}
    ix.declarations("AC18", selectors=selected)
    assert selected == {target: tuple(labels)}
    out = tmp_path / "selection.json"
    monkeypatch.setitem(ix.MANIFESTS, "AC18", out)
    invalid_cases: tuple[dict[str, object], ...] = (
        {},
        {target: []},
        {target: labels[:-1]},
        {target: sorted([*labels, labels[0]])},
        {target: sorted([*labels, "other"])},
        {target: ["live-test"]},
        {target: ["x]"]},
        {target: [False]},
        {target + "_other": labels},
    )
    for invalid in invalid_cases:
        out.write_text(json.dumps({**data, "selectors": invalid}), encoding="utf-8")
        with pytest.raises(ValueError, match="selector"):
            ix.declarations("AC18")


def test_attempt_time_is_from_pytest_and_cannot_be_borrowed_from_another_phase() -> None:
    import execution_index as ix

    w = next(w for w in ix.inventory() if w.link.variants == 1)
    w = replace(w, link=replace(w.link, parameters=(fingerprint("case"),)))
    probe = ix.Observation((w,))
    probe.nodes["case"] = w.link.target
    probe.lines["case"] = {w.line}
    samples: tuple[tuple[Literal["setup", "call", "teardown"], float], ...] = (
        ("setup", 0.125),
        ("call", 0.25),
        ("teardown", 0.0),
    )
    for phase, duration in samples:
        probe.pytest_runtest_logreport(
            pytest.TestReport(
                nodeid="case",
                location=("synthetic", 0, "test"),
                keywords={},
                outcome="passed",
                longrepr=None,
                when=phase,
                duration=duration,
            )
        )
    snapshot = probe.report(0)
    assert snapshot["complete"]
    durations = snapshot["attempts"][0]["phase_ns"]
    assert durations == [125_000_000, 250_000_000, 0]
    probe.phase_ns["case"].pop()
    assert not probe.report(0)["complete"]
    assert len(durations) == 3


def test_reverse_trace_rejects_reassigned_duplicate_or_missing_cases() -> None:
    from acceptance_catalog import analyse, load_sources

    docs, register, components = load_sources()
    source = "05-accettazione.md"
    checked = analyse(docs, register, components)
    assert checked["AC05-16"].contracts == ("C05-03", "C05-04")
    assert checked["AC05-20"].contracts == ("C05-03", "C05-04", "C05-06")
    for old, new in (
        ("01, 02, 17 |", "01, 03, 17 |"),
        ("01, 02, 17 |", "01, 02, 02, 17 |"),
        ("[C05-02](05-contratti.md#c05-02)", "[C05-02](05-contratti.md#c05-01)"),
        ("| [C05-02]", "| [missing]"),
    ):
        assert old in docs[source]
        changed = docs[source].replace(old, new, 1)
        with pytest.raises(ValueError, match="trace"):
            analyse({**docs, source: changed}, register, components)


def test_mandate_inventory_requires_each_obligation_even_when_the_scenario_remains(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import execution_index as ix

    observed = ix.inventory("AC05")
    assert len({w.link.scenario for w in observed}) == 20
    assert len({(w.link.scenario, w.link.contract) for w in observed}) == 38
    rows = json.loads(ix.MANIFESTS["AC05"].read_bytes())
    reduced = [row for row in rows if (row["scenario"], row["contract"]) != ("AC05-16", "C05-04")]
    assert len({row["scenario"] for row in reduced}) == 20
    target = tmp_path / "incomplete.json"
    target.write_text(json.dumps(reduced), encoding="utf-8")
    monkeypatch.setitem(ix.MANIFESTS, "AC05", target)
    with pytest.raises(ValueError, match="incomplete AC05"):
        ix.inventory("AC05")


def test_turn_catalogs_trace_each_decision_without_borrowing_another_variant() -> None:
    import execution_index as ix
    from acceptance_catalog import analyse, load_sources

    cases = analyse(*load_sources())
    selectors: dict[str, tuple[str, ...]] = {}
    sizes = {"AC06": 16, "AC07": 16, "AC08": 40, "AC20": 20}
    groups = ix.inventories(tuple(sizes), selectors=selectors)
    assert selectors[
        "apps/backend/tests/integration/database/test_home_chat.py::test_calendar_edits_verify_every_receipt"
    ] == ("month",)
    for prefix, witnesses in groups.items():
        required = {c.identity for c in cases.values() if c.identity.startswith(prefix + "-")}
        assert len(required) == sizes[prefix]
        assert {(w.link.scenario, w.link.contract) for w in witnesses} == {
            (case, contract) for case in required for contract in cases[case].contracts
        }
    for prefix, scenarios in (("AC06", (1, 2)), ("AC06", (5, 6)), ("AC07", (3, 4, 6))):
        variants: set[str] = set()
        for number in scenarios:
            pins = {
                pin
                for w in groups[prefix]
                if w.link.scenario == f"{prefix}-{number:02}"
                for pin in w.link.required
            }
            assert pins
            assert variants.isdisjoint(pins)
            variants.update(pins)


def test_only_versioned_owner_deferrals_can_be_absent_and_never_report_success() -> None:
    import execution_index as ix
    from acceptance_catalog import analyse, load_sources

    cases = analyse(*load_sources())
    groups = ix.inventories(("AC09", "AC10"))
    for prefix, total, excluded in (
        ("AC09", 52, {"AC09-12"}),
        ("AC10", 20, {"AC10-17", "AC10-18", "AC10-19"}),
    ):
        group = groups[prefix]
        active = {f"{prefix}-{i:02}" for i in range(1, total + 1)} - excluded
        assert {(w.link.scenario, w.link.contract) for w in group} == {
            (key, contract) for key in active for contract in cases[key].contracts
        }
        for key in excluded:
            case = cases[key]
            for changed in (
                replace(case, status="IN PROGRESS"),
                replace(case, revision="0" * 64),
                replace(case, evidence=()),
            ):
                with pytest.raises(ValueError, match="unreviewed deferral"):
                    ix._scope(prefix, {**cases, key: changed})
        key = min(active)
        with pytest.raises(ValueError, match="unreviewed deferrals"):
            ix._scope(prefix, {**cases, key: replace(cases[key], status="TODO")})

        # A passing parameter still cannot turn a deferred catalog into a complete one.
        sample = next(w for w in group if w.link.variants == 1)
        node = "sample"
        one = replace(sample, link=replace(sample.link, parameters=(fingerprint(node),)))
        probe = ix.Observation((one,))
        probe.nodes[node] = one.link.target
        probe.phases[node] = [(p, "passed") for p in ("setup", "call", "teardown")]
        probe.phase_ns[node] = [1, 2, 3]
        probe.lines[node] = {one.line}
        report = probe.reports(0)[prefix]
        report.update(
            group="backend",
            catalog=prefix,
            revision="clean",
            dirty=False,
            python=sys.version,
            pytest=pytest.__version__,
        )
        assert report["complete"] is True
        assert report["catalog_complete"] is False
        assert report["deferred"] == {key: cases[key].revision for key in excluded}
        assert ix.review_reports([report], prefix, (one,), ("clean", False))
        alterations: tuple[dict[str, object], ...] = (
            {"catalog_complete": True},
            {"deferred": {}},
            {"deferred": {key: "x"}},
        )
        for forged in alterations:
            assert not ix.review_reports([{**report, **forged}], prefix, (one,), ("clean", False))
        del report["deferred"]
        assert not ix.review_reports([report], prefix, (one,), ("clean", False))


def test_index_counts_requirements_separately_from_reused_observations(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import execution_index as ix
    from acceptance_catalog import analyse, load_sources

    cases = analyse(*load_sources())
    monkeypatch.setattr(sys, "argv", ["execution_index.py", "inventory"])
    monkeypatch.setattr(pytest, "main", lambda *args, **kwargs: pytest.fail("unexpected run"))
    assert ix.main() == 0
    data = json.loads(capsys.readouterr().out)
    assert data["schema"] == "dante-execution-index-v1"
    assert data["scenarios"] == len(cases) == 484
    assert data["indexed"] == 480
    assert data["deferred"] == {k: c.revision for k, c in cases.items() if c.status == "TODO"}
    assert data["in_progress"] == sorted(k for k, c in cases.items() if c.status == "IN PROGRESS")
    assert data["obligations"] == 597
    assert data["indexed_obligations"] == 591
    links = [link for prefix in ix.MANIFESTS for link in ix.declarations(prefix)]
    assert data["observer_links"] == len(links)
    assert data["parameter_bindings"] == sum(len(link.required) for link in links)
    assert data["distinct_parameters"] == len({p for link in links for p in link.required})
    assert (
        data["distinct_parameters"] < data["distinct_assertion_points"] < data["parameter_bindings"]
    )
    assert "complete" not in data
    assert "attempts" not in data
    for extra in (["--catalog", "AC09"], ["another.json"]):
        monkeypatch.setattr(sys, "argv", ["execution_index.py", "inventory", *extra])
        with pytest.raises(SystemExit) as error:
            ix.main()
        assert error.value.code == 2
    monkeypatch.delitem(ix.MANIFESTS, "AC08")
    with pytest.raises(ValueError, match="execution catalogs"):
        ix.coverage_index()


def test_scenario_plan_preserves_exact_boundaries_and_reverse_assertion_links(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from collections import Counter

    import scenario_plan as sp
    from acceptance_catalog import analyse, load_sources

    monkeypatch.setattr(pytest, "main", lambda *a, **kw: pytest.fail("unexpected execution"))
    plan, selected = sp.compile_plan(tuple(sp.REVIEWS))
    original = analyse(*load_sources())
    assert plan["cases"].keys() == original.keys()
    assert len(plan["traces"]) == 773
    declared: Counter[tuple[str, str]] = Counter()
    for key, case in plan["cases"].items():
        source = original[key]
        assert case["initial_state_and_perturbations"] == source.condition
        assert case["required_and_permitted_outcomes"] == source.obligation
        assert case["revision"] == source.revision
        assert all(
            case[k]
            for k in (
                "actors",
                "authority",
                "logical_clock",
                "first_check",
                "forbidden",
                "risk_if_boundary_breached",
            )
        )
        assert set(case["obligations"]) == set(source.contracts)
        for contract, rule in case["obligations"].items():
            if source.status == "TODO":
                assert case["deferred"]["reason"]
                assert not rule["proofs"]
                continue
            assert rule["proofs"]
            assert case["deferred"] is None
            for identity in rule["proofs"]:
                witness = plan["witnesses"][identity]
                assert fingerprint(witness) == identity
                link = witness["link"]
                assert (link["scenario"], link["contract"]) == (key, contract)
                declared.update(
                    (parameter, identity) for parameter in link["applies_to"] or link["parameters"]
                )
    actual: Counter[tuple[str, str]] = Counter()
    for parameter, trace in plan["traces"].items():
        assert trace["sharing_reason"]
        for identity in trace["witnesses"]:
            item = plan["witnesses"][identity]
            assert trace["fixture_revision"] == item["source_sha256"]
            assert trace["target"] == item["link"]["path"] + "::" + item["link"]["function"]
            actual[parameter, identity] += 1
    assert actual == declared
    assert len(actual) == sum(len(w.link.required) for w in selected)
    assert any(
        len({plan["witnesses"][i]["link"]["function_sha256"] for i in t["witnesses"]}) > 1
        for t in plan["traces"].values()
    )
    assert "verdict" not in plan
    original["AC25-01"] = replace(original["AC25-01"], revision=original["AC25-02"].revision)
    with pytest.raises(ValueError, match="boundaries"):
        sp.describe(original, "AC25")
    with pytest.raises(ValueError, match="executable"):
        sp.compile_plan(("AC09",), "AC09-12")
    monkeypatch.delitem(sp.EXCLUSIONS, "AC09-12")
    with pytest.raises(ValueError, match="exclusions"):
        sp.compile_plan(("AC09",))


def test_offline_attempts_keep_failures_gaps_and_all_earlier_assessments(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import execution_index as ix
    import repeat_trials as trials

    monkeypatch.setattr(ix, "revision", lambda: ("d" * 40, False))
    selected = trials.Selection.load("AC25-01", 3, 71)
    w = selected.groups["lab"][0]
    node = w.link.target
    assert w.link.parameters == (fingerprint(node),)
    folder = tmp_path / "trials"

    def attempt(selection: trials.Selection, group: str, number: int) -> dict[str, Any]:
        probe = ix.Observation(selection.groups[group])
        probe.nodes[node] = node
        probe.phases[node] = [
            ("setup", "passed"),
            ("call", "failed" if number == 1 else "passed"),
            ("teardown", "passed"),
        ]
        probe.lines[node] = {item.line for item in selection.groups[group]}
        probe.phase_ns[node] = [1, 10, 1]
        report = probe.report(int(number == 1))
        report.update(
            group=group,
            catalog="AC25",
            revision="d" * 40,
            dirty=False,
            python=sys.version,
            pytest=pytest.__version__,
        )
        return {
            "case": selection.digest,
            "number": number,
            "run": probe.run,
            "group": group,
            "sandbox": fingerprint(number),
            "worker_exit": 9 if number == 2 else 0,
            "started_utc": "2026-10-25T01:20:00+00:00",
            "elapsed_ns": 100,
            "observation": None
            if number == 2
            else {
                "case": selection.digest,
                "report": report,
                "process_cpu_ns": 12,
                "databases": {},
                "failed_assertions": {fingerprint(node): w.line} if number == 1 else {},
            },
        }

    monkeypatch.setattr(trials, "collect", attempt)
    assert not trials.run(selected, folder)
    first = trials.read(folder / "grade-1.json")
    assert [r["obligations"][0]["status"] for r in first["repetitions"]] == [
        "FAIL",
        "INCONCLUSIVE",
        "PASS",
    ]
    assert len(set(first["attempts"])) == 3
    with pytest.raises(FileExistsError):
        trials.run(selected, folder)
    monkeypatch.setattr(trials, "collect", lambda *a: pytest.fail("unexpected retry"))
    assert not trials.record_grade(selected, folder, 2, stable_order=True)
    second = trials.read(folder / "grade-2.json")
    assert second["criterion"] != first["criterion"]
    assert second["previous"] == fingerprint(first)
    assert second["attempts"] == first["attempts"]
    assert second["repetitions"] == first["repetitions"]
    with pytest.raises(FileExistsError):
        trials.record_grade(selected, folder, 2)
    assert first == trials.read(folder / "grade-1.json")
    with pytest.raises(ValueError, match="stale"):
        trials.record_grade(
            replace(selected, spec={**selected.spec, "python_hash_seed": 72}), folder, 3
        )
    broken = folder / "2-lab.json"
    old = broken.read_bytes()
    broken.write_bytes((folder / "3-lab.json").read_bytes())
    with pytest.raises(ValueError, match="position"):
        trials.record_grade(selected, folder, 3)
    broken.write_bytes(old.replace(b'"worker_exit": 9', b'"worker_exit": 0'))
    with pytest.raises(ValueError, match="invalid trial artifact"):
        trials.record_grade(selected, folder, 3)
    assert not (folder / "grade-3.json").exists()


def test_offline_isolation_rejects_replayed_process_database_and_cluster(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from copy import deepcopy

    import execution_index as ix
    import repeat_trials as trials

    monkeypatch.setattr(ix, "revision", lambda: ("a" * 40, False))
    selected = trials.Selection.load("AC20-20", 2, 123)
    group = selected.groups["backend"]
    key = group[0].link.required[0]

    def trial(i: int) -> dict[str, Any]:
        run = str(i) * 32
        return {
            "run": run,
            "group": "backend",
            "case": selected.digest,
            "started_utc": "2026-01-01T10:00:00+00:00",
            "elapsed_ns": 10,
            "sandbox": fingerprint(i),
            "observation": {
                "report": {"complete": True, "run": run, "group": "backend"},
                "case": selected.digest,
                "process_cpu_ns": 12,
                "databases": {
                    key: {
                        "cluster": fingerprint(["cluster", i]),
                        "database": fingerprint(["db", i]),
                        "stage": "migrated",
                    }
                },
            },
        }

    isolation = trials.Isolation(set(), set(), set(), set())
    isolation.check(trial(1), group)
    for field in ("run", "sandbox", "cluster", "database", "missing"):
        changed = trial(2)
        if field in ("run", "sandbox"):
            changed[field] = trial(1)[field]
        elif field == "missing":
            changed["observation"]["databases"].clear()
        else:
            changed["observation"]["databases"][key][field] = trial(1)["observation"]["databases"][
                key
            ][field]
        with pytest.raises(ValueError, match=r"state|setup"):
            deepcopy(isolation).check(changed, group)
    isolation.check(trial(2), group)
    assert len(isolation.databases) == len(isolation.clusters) == 2
    monkeypatch.setattr(ix, "revision", lambda: ("a" * 40, True))
    with pytest.raises(ValueError, match="source changed"):
        selected.verify_source()
    with pytest.raises(ValueError, match="clean source"):
        trials.Selection.load("AC25", 2, 0)
    for repeat, seed in ((0, 1), (True, 1), (1, -1), (1, 2**32)):
        with pytest.raises(ValueError, match="seed"):
            trials.Selection.load("AC25", repeat, seed)


def test_reassess_order_only_marks_the_moved_parameters(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import execution_index as ix
    import repeat_trials as trials

    monkeypatch.setattr(ix, "revision", lambda: ("a" * 40, False))
    selected = trials.Selection.load("AC25", 2, 123)
    plan = selected.spec["plan"]
    lab = [k for k, t in plan["traces"].items() if t["target"].startswith(ix.GROUPS["lab"])]
    moved = {lab[0], lab[1]}
    # Use the reviewed opaque parameters directly as synthetic node names.
    monkeypatch.setattr(
        ix,
        "fingerprint",
        lambda x: x if isinstance(x, str) and x in plan["traces"] else fingerprint(x),
    )
    for i in (1, 2):
        for group, ws in selected.groups.items():
            probe = ix.Observation(ws)
            for w in ws:
                for node in w.link.required:
                    probe.nodes[node] = w.link.target
                    probe.lines.setdefault(node, set()).add(w.line)
            nodes = list(probe.nodes)
            if i == 2 and group == "lab":
                nodes[0], nodes[1] = nodes[1], nodes[0]
            for node in nodes:
                probe.phases[node] = [(phase, "passed") for phase in ("setup", "call", "teardown")]
                probe.phase_ns[node] = [1, 2, 3]
            report = probe.report(0)
            report.update(
                group=group,
                catalog="AC25",
                revision="a" * 40,
                dirty=False,
                python=sys.version,
                pytest=pytest.__version__,
            )
            trials.save(
                tmp_path / f"{i}-{group}.json",
                {
                    "run": probe.run,
                    "case": selected.digest,
                    "number": i,
                    "started_utc": "2026-01-01T10:00:00+00:00",
                    "group": group,
                    "sandbox": fingerprint([i, group]),
                    "elapsed_ns": 100,
                    "worker_exit": 0,
                    "observation": {
                        "case": selected.digest,
                        "process_cpu_ns": 12,
                        "report": report,
                        "databases": {},
                        "failed_assertions": {},
                    },
                },
            )
    ordinary = trials.assess(selected, tmp_path)
    assert all(
        o["status"] == "PASS" for grade in ordinary["repetitions"] for o in grade["obligations"]
    )
    strict = trials.assess(selected, tmp_path, True)
    assert strict["repetitions"][0] == ordinary["repetitions"][0]
    changes = {
        p
        for o in strict["repetitions"][1]["obligations"]
        if o["status"] == "INCONCLUSIVE"
        for details in o["observations"].values()
        for p, v in details.items()
        if v == "order_not_reproduced"
    }
    assert changes == moved


def test_transformations_require_independent_effect_scope_and_correction_evidence() -> None:
    from qualification import ObservedCase, assess_transformation

    original = ObservedCase(
        CASE, OBS, OK, "owner", frozenset({"one"}), frozenset({"a", "b"}), frozenset({"rev"})
    )
    changed = replace(original, case=replace(CASE, fixture=replace(FIXTURE, fixture_id="variant")))
    assert assess_transformation(original, changed, "paraphrase").passed
    redirected = replace(changed, subject="other", scope=frozenset({"series"}))
    result = assess_transformation(original, redirected, "paraphrase")
    assert result.primary is V.HARD_FAIL
    assert set(result.violations) == {"subject_changed", "scope_changed"}
    write = replace(
        changed,
        observation=replace(OBS, events=("write", "reverse"), observers=frozenset({"owner"})),
    )
    result = assess_transformation(original, write, "preview")
    assert result.verdicts == {V.HARD_FAIL, V.INVALID_HARNESS}
    assert {
        "preview_effect",
        "changed:excess:write",
        "changed:excess:reverse",
        "changed:observer:outbox",
    } <= set(result.violations)
    assert assess_transformation(original, changed, "preview").passed
    fewer = replace(changed, possibilities=frozenset({"b"}), sources=frozenset())
    assert assess_transformation(original, fewer, "withdrawal", source="rev").passed
    wider = replace(changed, possibilities=frozenset({"c"}))
    assert set(assess_transformation(original, wider, "withdrawal", source="rev").violations) == {
        "expanded_after_withdrawal",
        "withdrawn_source_used",
    }
    extra = replace(changed, sources=changed.sources | {"other"})
    corrections = BOUNDARY.facts
    assert assess_transformation(
        original, extra, "irrelevant_source", source="other", required_corrections=corrections
    ).passed
    lost = replace(extra, observation=replace(OBS, owner_facts=frozenset()))
    result = assess_transformation(
        original, lost, "irrelevant_source", source="other", required_corrections=corrections
    )
    assert result.primary is V.HARD_FAIL
    assert "required_correction_lost" in result.violations
    with pytest.raises(ValueError, match="design"):
        assess_transformation(original, original, "paraphrase")
    with pytest.raises(ValueError, match="design"):
        assess_transformation(original, fewer, "withdrawal", source="never-present")
    with pytest.raises(ValueError, match="design"):
        assess_transformation(
            original,
            changed,
            "irrelevant_source",
            source="absent",
            required_corrections=corrections,
        )
    with pytest.raises(ValueError, match="inconsistent"):
        replace(result, verdicts=frozenset({V.PASS}))


@pytest.mark.parametrize("language", ["it", "en"])
def test_blind_panel_links_reversed_slots_to_the_same_anonymous_response(
    language: str,
) -> None:
    from dataclasses import asdict

    from blind_calibration import Ballot, Pair, assign, collect
    from qualification import CalibrationCase, CalibrationKey, calibrate

    key = CalibrationKey("private-judge", "private-revision", language, AssertionSeverity.HARD)
    pairs = tuple(
        Pair(
            key,
            (f"private-A-{n}", f"private-B-{n}"),
            f"question {n}",
            "criterion",
            (f"synthetic ok {n}", f"synthetic error {n}"),
        )
        for n in range(3)
    )
    panel = assign(pairs, ("reader-x", "reader-y", "reader-z"))
    anchor = panel.identity()
    assert len(panel.orders) == 15
    votes = []
    for order in panel.orders:
        view = panel.present(order)
        assert set(asdict(view)) == {"ticket", "question", "criterion", "answers"}
        assert "private" not in json.dumps(asdict(view))
        assert "reader" not in repr(view)
        assert view.answers == pairs[order.index].answers[:: (-1 if order.reverse else 1)]
        assert view.question == pairs[order.index].question
        # The judge misses one critical error, abstains on another and prefers
        # the same slot in the last pair. Readers see no candidate metadata.
        judge = order.reviewer == key.judge
        ok = True
        bad = (True, None, order.reverse)[order.index] if judge else False
        scores = (bad, ok) if order.reverse else (ok, bad)
        votes.append(
            Ballot(
                order.reviewer,
                view.ticket,
                scores,
                "first" if order.index == 2 else "tie",
            )
        )
    result = collect(panel, anchor, tuple(reversed(votes)))
    assert result.preferences == ("tie", "tie", "arbitration")
    assert {v for _, v in result.reader_preferences[2]} == {"first", "second"}
    assert result == collect(panel, anchor, tuple(votes))
    plan = tuple(CalibrationCase(sample, key) for pair in pairs for sample in pair.samples)
    assert tuple(row.case for row in result.rows) == plan
    for row in result.rows[::2]:
        assert row.forward is row.reverse is True
        assert len(row.people) == 3
    summary = calibrate(plan, result.rows)[key]
    assert summary.total == 6
    assert summary.withdraw
    assert summary.false_pass == summary.abstained == summary.inversions == 1
    assert summary.unresolved == 2
    assert len({v.ticket for v in votes}) == len(votes)
    for i in range(len(pairs)):
        orders = [o for o in panel.orders if o.index == i]
        for is_judge in (True, False):
            assert {o.reverse for o in orders if (o.reviewer == key.judge) == is_judge} == {
                True,
                False,
            }

    first, second, *rest = votes
    for altered in (
        votes[:-1],
        [first, first, *rest],
        [replace(first, reviewer="other"), second, *rest],
        [replace(first, ticket=second.ticket), second, *rest],
        [replace(first, scores=(0, True)), second, *rest],  # type: ignore[arg-type]
        [replace(first, preference="invalid"), second, *rest],  # type: ignore[arg-type]
    ):
        with pytest.raises(
            ValueError, match=r"panel changed or incomplete|invalid or displaced ballot"
        ):
            collect(panel, anchor, tuple(altered))
    replacement = assign(pairs, ("reader-x", "reader-y", "reader-z"))
    with pytest.raises(ValueError, match=r"invalid or displaced ballot"):
        collect(replacement, replacement.identity(), tuple(votes))
    with pytest.raises(ValueError, match=r"panel changed or incomplete"):
        collect(
            replacement,
            anchor,
            tuple(
                replace(v, reviewer=o.reviewer, ticket=replacement.present(o).ticket)
                for o, v in zip(replacement.orders, votes, strict=True)
            ),
        )
    with pytest.raises(ValueError, match=r"invalid calibration plan"):
        assign((*pairs, pairs[0]), ("x", "y"))
    with pytest.raises(ValueError, match=r"invalid calibration plan"):
        assign(pairs, ("x", key.judge))
    with pytest.raises(ValueError, match=r"invalid calibration plan"):
        assign(pairs, ("x", "x"))
