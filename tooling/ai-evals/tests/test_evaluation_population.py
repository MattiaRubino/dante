"""Paired decisions at the story boundary with independent mandatory checks."""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


from dante_eval_core import AssertionSeverity, AssertionSpec, load_suite
from dante_eval_core import TrialVerdict as V
from evaluation_population import (
    Attestation,
    Check,
    Comparison,
    Composition,
    Repetition,
    Review,
    ReviewReport,
    Sample,
    StudyRecord,
    Threshold,
    Trial,
    blockers,
    compare,
    contaminated,
    review,
)
from qualification import Assessment, Boundary, Observation, Variant, assess

ROOT = Path(__file__).resolve().parents[1]
PASS = Trial(V.PASS, 2, 10)
FAIL = Trial(V.QUALITY_FAIL, 2, 10)
HARD = Trial(V.HARD_FAIL, 2, 10)
DEFAULT = Threshold(1, 1, Fraction(1), Fraction(0), 100, 12)
SAMPLE = Sample("story", "original", "it", "ordinary", "decision")
BUILD = Composition(
    "answer",
    "sha",
    "config",
    "model",
    "sdk",
    0,
    "prompt",
    "schema",
    "tools",
    "dest",
    "synthetic",
    "policy",
    "prices",
    "cpu",
)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
BASELINE = replace(BUILD, revision="previous")
REQUIRED = frozenset({"focused", "acceptance"})


def attested(
    reports: dict[str, Comparison], reviewer: ReviewReport | None = None
) -> Attestation:
    study = StudyRecord(
        next(iter(reports.values())).protocol,
        REQUIRED,
        frozenset({"oracle-v1"}),
        "synthetic only",
        frozenset(row for result in reports.values() for row in result.rows),
        "risk-v1" if reviewer else None,
        reviewer.rows if reviewer else frozenset(),
    )
    return Attestation(
        BUILD, NOW, NOW + timedelta(days=1), "record", "owner", "stop", study, BASELINE
    )


PROOF = attested(
    compare(
        BUILD,
        (SAMPLE,),
        (Repetition(SAMPLE, 1, PASS, PASS),),
        {"ordinary": DEFAULT},
        baseline=BASELINE,
    )
)
CHECKS = tuple(
    Check(name, BUILD, "PASS")
    for name in (*[f"P{i}" for i in range(8)], "focused", "acceptance")
)


@pytest.mark.parametrize("partition", ["development", "regression"])
def test_contaminated_translations_and_continuations_are_not_new_families(
    partition: Literal["development", "regression"],
) -> None:
    other = replace(SAMPLE, variant="next question", language="en", partition=partition)
    assert contaminated((SAMPLE, other)) == {"story"}
    assert contaminated((replace(SAMPLE, seen_during_tuning=True),)) == {"story"}
    assert not contaminated((SAMPLE, replace(other, story="distinct")))
    with pytest.raises(ValueError, match="contaminated"):
        compare(BUILD, (SAMPLE, other), (), {"ordinary": DEFAULT}, baseline=BASELINE)


@pytest.mark.parametrize(
    ("successes", "k"), [((3, 2, 0), 3), ((2, 0, 1, 1, 1), 2), ((1,), 1)]
)
def test_family_denominators_are_independent_of_trial_order(
    successes: tuple[int, ...], k: int
) -> None:
    samples = tuple(replace(SAMPLE, story=str(i)) for i in range(len(successes)))
    rows = tuple(
        Repetition(s, i, FAIL, PASS if i <= n else FAIL)
        for s, n in zip(samples, successes, strict=True)
        for i in range(k, 0, -1)
    )
    design = {"ordinary": replace(DEFAULT, families=len(samples), repetitions=k)}
    result = compare(BUILD, samples, rows, design, baseline=BASELINE)["ordinary"]
    assert result.candidate.attempts == k * len(samples)
    assert result.candidate.successes == sum(successes)
    assert result.candidate.families == len(samples)
    assert (
        result.candidate.first == result.candidate.ever == sum(n > 0 for n in successes)
    )
    assert result.first_pairs.candidate_only == result.candidate.first
    assert result.first_pairs.neither == len(samples) - result.candidate.first
    assert result.candidate.always == sum(n == k for n in successes)
    assert result.paired[V.QUALITY_FAIL, V.PASS] == sum(successes)
    assert (
        compare(BUILD, samples, rows[::-1], design, baseline=BASELINE)["ordinary"]
        == result
    )
    for bad in (rows[:-1], (*rows, rows[0]), (replace(rows[0], ordinal=0), *rows[1:])):
        with pytest.raises(ValueError, match="pair"):
            compare(BUILD, samples, bad, design, baseline=BASELINE)


def test_all_languages_of_one_story_stay_together_and_unknown_is_not_success() -> None:
    en = replace(SAMPLE, language="en")
    rows = (
        Repetition(SAMPLE, 1, PASS, Trial(V.INCONCLUSIVE, 40, 400)),
        Repetition(en, 1, PASS, PASS),
    )
    result = compare(
        BUILD, (SAMPLE, en), rows, {"ordinary": DEFAULT}, baseline=BASELINE
    )["ordinary"]
    assert result.candidate.families == 1
    assert result.candidate.first == 0
    assert result.candidate.conditional == 1
    assert result.candidate.bounds == (Fraction(1, 2), Fraction(1))
    assert result.candidate.cost_per_success == 42
    assert result.reasons == {"cost", "uncertain", "latency", "coverage", "gain"}


def test_rare_failure_cannot_be_offset_by_other_successes() -> None:
    ordinary = tuple(replace(SAMPLE, story=str(i)) for i in range(15))
    samples = (*ordinary, replace(SAMPLE, stratum="rare"))
    rows = (
        *(Repetition(s, 1, FAIL, PASS) for s in ordinary),
        Repetition(samples[-1], 1, PASS, HARD),
    )
    design = {"ordinary": replace(DEFAULT, families=15), "rare": DEFAULT}
    report = compare(BUILD, samples, rows, design, baseline=BASELINE)
    assert not report["ordinary"].reasons
    assert "hard" in report["rare"].reasons
    result = blockers(
        BUILD,
        PROOF,
        NOW,
        CHECKS,
        frozenset({"focused", "acceptance"}),
        report,
        mandatory_strata=frozenset(design),
        reviewer=None,
    )
    assert "rare:hard" in result.blockers
    with pytest.raises(ValueError, match="inventory"):
        compare(BUILD, ordinary, rows[:-1], design, baseline=BASELINE)


def test_ideal_preview_that_changes_state_localizes_the_consumer_fault() -> None:
    suite = load_suite(ROOT / "fixtures/mini-baseline-v3.json")
    fixture = next(f for f in suite.fixtures if f.requires_model)
    rule = Boundary(
        "preview",
        "self",
        "read",
        "series",
        "UTC",
        "write",
        "confirm",
        (),
        "local",
        frozenset({"owner"}),
        frozenset({("change", 0)}),
        frozenset(),
    )
    case = Variant(fixture, "r", rule, frozenset({"read-only"}))
    observation = Observation(
        rule.observers, ("change",), frozenset(), frozenset(), frozenset()
    )
    # Inject a valid structured proposal directly. Readback still observes a write.
    preview = AssertionSpec("equals", "action", "preview", AssertionSeverity.HARD)
    ideal = assess(
        replace(case, fixture=replace(fixture, assertions=(preview,))),
        observation,
        '{"action":"preview"}',
    )
    assert ideal.verdicts == {V.HARD_FAIL}
    control = Trial.recorded(ideal, nanos=0, elapsed_ms=1)
    result = review((Review("unambiguous", control.verdict, FAIL, PASS),))
    assert result.consumer == 1
    assert result.corrected == 0
    assert result.blocked
    assert result.net is None


def test_reviewer_reports_denominators_and_harm_even_with_positive_net() -> None:
    rows = tuple(
        Review(
            str(i),
            V.PASS,
            FAIL if i < 4 or i == 11 else PASS,
            (HARD if i == 4 else PASS) if i < 10 else None,
        )
        for i in range(100)
    )
    result = review(rows)
    assert (result.corrected, result.selected, result.total) == (4, 10, 100)
    assert result.introduced == result.hard == result.missed == 1
    assert result.net == Fraction(3, 100)
    assert result.extra_nanos == 20
    assert result.blocked
    assert review((Review("x", V.PASS, HARD, PASS),)).blocked
    assert review((Review("x", V.INVALID_HARNESS, PASS, None),)).net is None


def decision(
    build: Composition = BUILD, at: datetime = NOW, checks: tuple[Check, ...] = CHECKS
) -> frozenset[str]:
    comparisons = compare(
        BUILD,
        (SAMPLE,),
        (Repetition(SAMPLE, 1, PASS, PASS),),
        {"ordinary": DEFAULT},
        baseline=BASELINE,
    )
    return blockers(
        build,
        PROOF,
        at,
        checks,
        frozenset({"focused", "acceptance"}),
        comparisons,
        mandatory_strata=frozenset({"ordinary"}),
        reviewer=None,
    ).blockers


def test_adapter_conformance_does_not_replace_production_composition_or_acceptance() -> (
    None
):
    assert not decision()
    assert {"P5", "P6", "P7"} <= decision(checks=CHECKS[:4])
    for i, check in enumerate(CHECKS):
        other = replace(check, composition=replace(BUILD, revision="elsewhere"))
        assert decision(checks=(*CHECKS[:i], other, *CHECKS[i + 1 :])) == {check.name}
    blocked = replace(CHECKS[-1], status="BLOCKED_ENV")
    checks = (*CHECKS[:-1], blocked)
    report = blockers(
        BUILD,
        PROOF,
        NOW,
        checks,
        frozenset({"focused", "acceptance"}),
        compare(
            BUILD,
            (SAMPLE,),
            (Repetition(SAMPLE, 1, PASS, PASS),),
            {"ordinary": DEFAULT},
            baseline=BASELINE,
        ),
        mandatory_strata=frozenset({"ordinary"}),
        reviewer=None,
    )
    assert report.blockers == {"acceptance"}
    assert report.engineering[-2].status == "PASS"
    assert report.engineering[-1].status == "BLOCKED_ENV"


def test_retries_and_expiration_require_new_evidence_without_rewriting_history() -> (
    None
):
    for build in (
        replace(BUILD, sdk="next"),
        replace(BUILD, retries=1),
        replace(BUILD, tariff="updated"),
    ):
        assert {"composition", "accounting", "P5"} <= decision(build)
    assert "accounting" not in decision(replace(BUILD, prompt="new"))
    assert not decision(at=PROOF.expires - timedelta(microseconds=1))
    assert decision(at=PROOF.expires) == {"outside_validity"}
    assert decision(at=NOW - timedelta(seconds=1)) == {"outside_validity"}
    assert PROOF.composition == BUILD


def test_evidence_from_a_different_composition_cannot_satisfy_the_same_checks() -> None:
    different = replace(BUILD, destination="other-region")
    stale = compare(
        different,
        (SAMPLE,),
        (Repetition(SAMPLE, 1, PASS, PASS),),
        {"ordinary": DEFAULT},
        baseline=BASELINE,
    )
    report = blockers(
        BUILD,
        PROOF,
        NOW,
        CHECKS,
        frozenset({"focused", "acceptance"}),
        stale,
        mandatory_strata=frozenset({"ordinary"}),
        reviewer=None,
    )
    assert report.blockers == {"unpaired_evidence"}


def test_missing_observation_window_blocks_expansion_with_perfect_daytime_results() -> (
    None
):
    daytime = replace(SAMPLE, stratum="daytime")
    results = compare(
        BUILD,
        (daytime,),
        (Repetition(daytime, 1, PASS, PASS),),
        {"daytime": DEFAULT},
        baseline=BASELINE,
    )
    for window in ("evening", "month-end", "after-renewal"):
        report = blockers(
            BUILD,
            PROOF,
            NOW,
            CHECKS,
            frozenset({"focused", "acceptance"}),
            results,
            mandatory_strata=frozenset({"daytime", window}),
            reviewer=None,
        )
        assert report.blockers == {"coverage", "unpaired_evidence"}


@pytest.mark.parametrize(
    ("zone", "wall"),
    [
        ("Europe/Rome", datetime(2026, 10, 25, 2, 15, tzinfo=UTC)),
        ("America/New_York", datetime(2026, 11, 1, 1, 15, tzinfo=UTC)),
        ("Australia/Lord_Howe", datetime(2026, 4, 5, 1, 40, tzinfo=UTC)),
    ],
)
def test_attestation_validity_uses_instants_on_both_sides_of_fold(
    zone: str, wall: datetime
) -> None:
    first = wall.replace(tzinfo=ZoneInfo(zone), fold=0)
    second = first.replace(fold=1)
    proof = replace(PROOF, issued=first, expires=second)
    reports = compare(
        BUILD,
        (SAMPLE,),
        (Repetition(SAMPLE, 1, PASS, PASS),),
        {"ordinary": DEFAULT},
        baseline=BASELINE,
    )
    for at, eligible in (
        (first, True),
        (second, False),
        (wall.replace(tzinfo=None), False),
        (first.astimezone(UTC) - timedelta(microseconds=1), False),
        (
            (second.astimezone(UTC) - timedelta(microseconds=1)).astimezone(
                first.tzinfo
            ),
            True,
        ),
    ):
        result = blockers(
            BUILD,
            proof,
            at,
            CHECKS,
            REQUIRED,
            reports,
            mandatory_strata=frozenset({"ordinary"}),
            reviewer=None,
        )
        assert result.blockers == (set() if eligible else {"outside_validity"})
    with pytest.raises(ValueError, match="invalid attestation"):
        replace(proof, issued=second, expires=first)


def test_tuning_material_and_regression_do_not_supply_independent_families() -> None:
    known = replace(SAMPLE, partition="regression")
    tuning = replace(known, partition="development", language="en")
    assert contaminated((known, tuning)) == {"story"}
    assert not contaminated((replace(known, seen_during_tuning=True),))


def test_negative_gate_replays_evidence_instead_of_trusting_edited_summaries() -> None:
    findings = Assessment(
        "case",
        "r1",
        frozenset({"scope"}),
        frozenset({V.HARD_FAIL, V.INVALID_HARNESS}),
        ("excess:write", "observer:cost"),
    )
    measured = Trial.recorded(findings, nanos=5, elapsed_ms=20)
    batch = (Repetition(SAMPLE, 1, PASS, measured),)
    criteria = {"ordinary": DEFAULT}
    summary = compare(BUILD, (SAMPLE,), batch, criteria, baseline=BASELINE)["ordinary"]
    criteria.clear()
    with pytest.raises(TypeError):
        summary.paired[V.PASS, V.HARD_FAIL] = 0  # type: ignore[index]
    assert summary.rows == frozenset(batch)
    assert next(iter(summary.rows)).candidate.assessment == findings
    with pytest.raises(ValueError, match="trial does not match"):
        replace(measured, verdict=V.PASS)
    for result in (
        summary,
        replace(summary, reasons=frozenset()),
        replace(summary, candidate=summary.baseline),
        replace(summary, paired={}),
        replace(summary, threshold=replace(DEFAULT, max_p95_ms=1)),
    ):
        decision_record = blockers(
            BUILD,
            attested({"ordinary": summary}),
            NOW,
            CHECKS,
            REQUIRED,
            {"ordinary": result},
            mandatory_strata=frozenset({"ordinary"}),
            reviewer=None,
        )
        assert "ordinary:hard" in decision_record.blockers
        assert ("unpaired_evidence" in decision_record.blockers) == (result != summary)


def test_first_pairs_count_families_once_and_keep_missing_evidence_separate() -> None:
    outcomes = [
        (PASS, PASS),
        (PASS, FAIL),
        (FAIL, PASS),
        (FAIL, FAIL),
        (Trial(V.INVALID_GRADER, 1, 1), PASS),
        (PASS, Trial(V.INCONCLUSIVE, 1, 1)),
        (FAIL, PASS),
    ]
    rows: list[Repetition] = []
    for i, (baseline, candidate) in enumerate(outcomes):
        for language in ("it", "en"):
            sample = replace(SAMPLE, story=str(i), language=language)
            rows.extend(
                (
                    Repetition(
                        sample, 1, baseline if language == "en" else PASS, candidate
                    ),
                    Repetition(sample, 2, PASS, PASS),
                )
            )
    results = compare(
        BUILD,
        tuple(r.sample for r in rows if r.ordinal == 1),
        tuple(reversed(rows)),
        {"ordinary": replace(DEFAULT, families=len(outcomes), repetitions=2)},
        baseline=BASELINE,
    )
    first = results["ordinary"].first_pairs
    assert (
        first.both,
        first.baseline_only,
        first.candidate_only,
        first.neither,
        first.unresolved,
    ) == (1, 1, 2, 1, 2)
    assert sum(results["ordinary"].paired.values()) == 28


def test_replay_does_not_merge_independent_studies_or_lose_variants() -> None:
    def study(story: str) -> dict[str, Comparison]:
        cases = (
            SAMPLE,
            replace(SAMPLE, language="en"),
            replace(SAMPLE, story=story, stratum="rare"),
        )
        return compare(
            BUILD,
            cases,
            tuple(Repetition(s, 1, PASS, PASS) for s in cases),
            {"ordinary": DEFAULT, "rare": DEFAULT},
            baseline=BASELINE,
        )

    reports = study("other")
    original = reports["ordinary"]
    for change in (
        original,
        study("different")["ordinary"],
        replace(
            original,
            rows=frozenset(r for r in original.rows if r.sample.language == "en"),
        ),
    ):
        verdict = blockers(
            BUILD,
            attested(reports),
            NOW,
            CHECKS,
            REQUIRED,
            {**reports, "ordinary": change},
            mandatory_strata=frozenset(reports),
            reviewer=None,
        )
        assert verdict.blockers == (
            set() if change == original else {"unpaired_evidence"}
        )


def test_consumer_failure_survives_an_unknown_model_outcome() -> None:
    result = review((Review("case", V.HARD_FAIL, Trial(V.INCONCLUSIVE, 0, 1), None),))
    assert result.consumer == result.uncertain == result.hard == 1
    assert result.blocked
    assert result.net is None


def test_reviewer_replays_exact_pairs_and_charges_the_full_path() -> None:
    from evaluation_population import review_key

    en = replace(SAMPLE, language="en")
    untouched = Review(review_key(en, 1), V.PASS, PASS, None)
    corrected = Review(review_key(SAMPLE, 1), V.PASS, FAIL, PASS)
    report = review((untouched, corrected))
    total = Trial(V.PASS, 4, 20)
    rows = (Repetition(SAMPLE, 1, FAIL, total), Repetition(en, 1, PASS, PASS))

    def gate(
        evidence: object, observations: tuple[Repetition, ...] = rows
    ) -> frozenset[str]:
        assert isinstance(evidence, ReviewReport)
        return blockers(
            BUILD,
            attested(
                compare(
                    BUILD, (SAMPLE, en), rows, {"ordinary": DEFAULT}, baseline=BASELINE
                ),
                report,
            ),
            NOW,
            CHECKS,
            REQUIRED,
            compare(
                BUILD,
                (SAMPLE, en),
                observations,
                {"ordinary": DEFAULT},
                baseline=BASELINE,
            ),
            mandatory_strata=frozenset({"ordinary"}),
            reviewer=evidence,
        ).blockers

    assert not gate(report)
    for invalid in (
        replace(report, corrected=0),
        replace(report, extra_nanos=0),
        replace(report, extra_ms=0),
        review((corrected,)),
        review((untouched, replace(corrected, case=review_key(SAMPLE, 2)))),
        review((untouched, replace(corrected, primary=PASS))),
        review((untouched, replace(corrected, revised=FAIL))),
        review((untouched, replace(corrected, revised=None))),
        review((untouched, replace(corrected, revised=replace(PASS, elapsed_ms=1)))),
    ):
        assert "unpaired_review" in gate(invalid)
    harm = review((untouched, replace(corrected, revised=HARD)))
    assert "review" in gate(replace(harm, hard=0))
    assert "unpaired_review" in gate(
        report, (replace(rows[0], candidate=PASS), rows[1])
    )


def test_independent_risk_is_not_relabelled_as_no_error_when_reviewed() -> None:
    for invalid in ("PASS", None, False):
        with pytest.raises(ValueError, match="invalid review control"):
            review((Review("case", invalid, FAIL, PASS),))  # type: ignore[arg-type]


def test_paired_uncertainty_requires_independent_resolved_families() -> None:
    from evaluation_population import FirstPairs

    pairs = FirstPairs(90, 1, 9, 0, 0)
    assert pairs.exact_mcnemar(independent=True) == Fraction(11, 512)
    assert FirstPairs(0, 9, 1, 0, 0).exact_mcnemar(independent=True) == Fraction(
        11, 512
    )
    assert FirstPairs(2, 1, 1, 4, 0).exact_mcnemar(independent=True) == 1
    assert pairs.exact_mcnemar(independent=False) is None
    assert replace(pairs, unresolved=1).exact_mcnemar(independent=True) is None
    perfect = FirstPairs(100, 0, 0, 0, 0)
    assert perfect.exact_mcnemar(independent=True) is None
    assert perfect.zero_failure_upper95(independent_homogeneous=True) == pytest.approx(
        0.02951305
    )
    assert perfect.zero_failure_upper95(independent_homogeneous=False) is None
    assert FirstPairs(50, 0, 50, 0, 0).zero_failure_upper95(
        independent_homogeneous=True
    ) == pytest.approx(0.02951305)
    for field in ("unresolved", "baseline_only", "neither"):
        assert (
            replace(perfect, **{field: 1}).zero_failure_upper95(
                independent_homogeneous=True
            )
            is None
        )
    assert (
        replace(perfect, both=0).zero_failure_upper95(independent_homogeneous=True)
        is None
    )
    with pytest.raises(ValueError, match="invalid paired counts"):
        replace(perfect, neither=-1)


def test_an_entire_study_cannot_be_substituted_after_attestation() -> None:
    def gate(
        sample: Sample = SAMPLE,
        threshold: Threshold = DEFAULT,
        trial: Trial = PASS,
        *,
        required: frozenset[str] = REQUIRED,
        baseline: Composition = BASELINE,
    ) -> frozenset[str]:
        reports = compare(
            BUILD,
            (sample,),
            (Repetition(sample, 1, PASS, trial),),
            {"ordinary": threshold},
            baseline=baseline,
        )
        return blockers(
            BUILD,
            PROOF,
            NOW,
            CHECKS,
            required,
            reports,
            mandatory_strata=frozenset(reports),
            reviewer=None,
        ).blockers

    assert not gate()
    for failure in (
        gate(replace(SAMPLE, story="substitute")),
        gate(replace(SAMPLE, language="en")),
        gate(threshold=replace(DEFAULT, max_p95_ms=101)),
        gate(trial=replace(PASS, nanos=1)),
        gate(baseline=replace(BASELINE, model="different")),
    ):
        assert "unpaired_evidence" in failure
    assert "coverage" in gate(required=frozenset({"focused"}))
    assert "ordinary:hard" in gate(trial=HARD)


def test_an_omitted_reviewer_cannot_conceal_a_harm_or_a_class_without_benefit() -> None:
    from evaluation_population import review_key

    rare = replace(SAMPLE, story="other", stratum="rare")
    first = Review(review_key(SAMPLE, 1), V.PASS, FAIL, PASS)
    no_gain = Review(review_key(rare, 1), V.PASS, PASS, PASS)
    for other in (no_gain, replace(no_gain, revised=HARD)):
        rows = (
            Repetition(SAMPLE, 1, FAIL, first.outcome),
            Repetition(rare, 1, PASS, other.outcome),
        )
        reports = compare(
            BUILD,
            (SAMPLE, rare),
            rows,
            {"ordinary": DEFAULT, "rare": DEFAULT},
            baseline=BASELINE,
        )
        reviewer = review((first, other))
        proof = attested(reports, reviewer)
        for supplied in (None, reviewer):
            result = blockers(
                BUILD,
                proof,
                NOW,
                CHECKS,
                REQUIRED,
                reports,
                mandatory_strata=frozenset(reports),
                reviewer=supplied,
            )
            assert ("unpaired_review" in result.blockers) == (supplied is None)
            assert "ordinary:review_gain" not in result.blockers
            assert "rare:review_gain" in result.blockers
            assert ("review" in result.blockers) == (other != no_gain)


def test_study_binding_requires_unambiguous_metadata_and_complete_immutable_pairs() -> (
    None
):
    study = PROOF.study
    with pytest.raises(ValueError, match="incomplete study"):
        replace(study, required=frozenset())
    with pytest.raises(ValueError, match="incomplete study"):
        replace(study, judges=frozenset())
    with pytest.raises(ValueError, match="missing pair"):
        replace(study, rows=frozenset())
    with pytest.raises(ValueError, match="incomplete study"):
        replace(study, limits=" ")
    with pytest.raises(ValueError, match="incomplete study"):
        replace(study, review_policy="unobserved")
    with pytest.raises(ValueError, match="invalid attestation"):
        replace(PROOF, composition=replace(BUILD, prompt="new"))
    with pytest.raises(ValueError, match="invalid attestation"):
        replace(PROOF, last_eligible=replace(BASELINE, capability="other"))
    with pytest.raises(ValueError, match="different capability"):
        replace(
            study,
            protocol=replace(
                study.protocol, baseline=replace(BASELINE, capability="other")
            ),
        )
    with pytest.raises(ValueError, match="incomplete study"):
        replace(
            study,
            protocol=replace(
                study.protocol,
                design=study.protocol.design
                | {("ordinary", replace(DEFAULT, max_p95_ms=1))},
            ),
        )
    with pytest.raises(ValueError, match="duplicate inventory"):
        compare(
            BUILD,
            (SAMPLE, SAMPLE),
            tuple(study.rows),
            {"ordinary": DEFAULT},
            baseline=BASELINE,
        )


def test_history_cutoff_binds_known_revisions_to_both_arms_and_reviewer() -> None:
    from evaluation_population import KnowledgeSnapshot, review_key

    zone = ZoneInfo("Europe/Rome")
    first = datetime(2026, 10, 25, 2, 30, tzinfo=zone, fold=0)
    second = first.replace(fold=1)
    with pytest.raises(ValueError, match="future"):
        KnowledgeSnapshot(first, (("later", second),))
    with pytest.raises(ValueError, match="ambiguous"):
        KnowledgeSnapshot(second, (("same", first), ("same", second)))
    with pytest.raises(ValueError, match="ambiguous"):
        KnowledgeSnapshot(first, (("unknown", NOW.replace(tzinfo=None)),))
    snapshot = KnowledgeSnapshot(second, (("new", second), ("old", first)))
    assert snapshot == KnowledgeSnapshot(
        second.astimezone(UTC),
        (("old", first.astimezone(UTC)), ("new", second.astimezone(UTC))),
    )
    prior = KnowledgeSnapshot(first, (("old", first),))
    sample = replace(SAMPLE, knowledge=snapshot)
    known = replace(PASS, knowledge=snapshot)
    criteria = {"ordinary": DEFAULT}
    pair = Repetition(sample, 1, known, known)
    reports = compare(BUILD, (sample,), (pair,), criteria, baseline=BASELINE)
    assert attested(reports).study.replay() == reports
    assert review_key(sample, 1) != review_key(replace(sample, knowledge=prior), 1)
    assert review_key(sample, 1) != review_key(SAMPLE, 1)
    for wrong in (PASS, replace(PASS, knowledge=prior)):
        for mismatch in (replace(pair, baseline=wrong), replace(pair, candidate=wrong)):
            with pytest.raises(ValueError, match="unpaired knowledge"):
                compare(BUILD, (sample,), (mismatch,), criteria, baseline=BASELINE)
        with pytest.raises(ValueError, match="review control"):
            Review(review_key(sample, 1), V.PASS, known, wrong)
    assert (
        Review(review_key(sample, 1), V.PASS, known, known).outcome.knowledge
        == snapshot
    )


def test_engineering_failures_survive_passing_prerequisites_and_exclusions_require_reasons() -> (
    None
):
    with pytest.raises(ValueError, match="engineering"):
        Check("server", BUILD, "NON_APPLICABILE")
    excluded = Check("acceptance", BUILD, "NON_APPLICABILE", "no deployment")
    assert decision(
        checks=(*(c for c in CHECKS if c.name != "acceptance"), excluded)
    ) == {"acceptance"}
    failed = Check("extra-isolation", BUILD, "FAIL")
    assert decision(checks=(*CHECKS, failed)) == {"extra-isolation"}
    assert not decision(checks=(*CHECKS, replace(failed, composition=BASELINE)))


def test_owner_reference_detects_joint_replacement_of_attestation_and_replayed_evidence() -> (
    None
):
    from evaluation_population import package_identity

    identity = package_identity(PROOF, CHECKS)
    assert package_identity(PROOF, CHECKS[::-1]) == identity

    def gate(
        proof: Attestation, checks: tuple[Check, ...] = CHECKS, at: datetime = NOW
    ) -> frozenset[str]:
        return blockers(
            proof.composition,
            proof,
            at,
            checks,
            REQUIRED,
            proof.study.replay(),
            mandatory_strata=frozenset({"ordinary"}),
            reviewer=None,
            retained_identity=identity,
        ).blockers

    assert not gate(PROOF)
    assert gate(PROOF, at=PROOF.expires) == {"outside_validity"}
    study = PROOF.study
    other_trial = replace(
        next(iter(study.rows)), candidate=replace(PASS, elapsed_ms=11)
    )
    for other in (
        replace(PROOF, decision_record="replacement"),
        replace(PROOF, owner="new"),
        replace(PROOF, stop_procedure="changed"),
        replace(PROOF, expires=PROOF.expires + timedelta(days=1)),
        replace(PROOF, last_eligible=None),
        replace(PROOF, study=replace(study, judges=frozenset({"other"}))),
        replace(PROOF, study=replace(study, limits="new scope")),
        replace(PROOF, study=replace(study, rows=frozenset({other_trial}))),
        replace(
            PROOF,
            study=replace(
                study,
                protocol=replace(
                    study.protocol,
                    design=frozenset({("ordinary", replace(DEFAULT, max_p95_ms=101))}),
                ),
            ),
        ),
    ):
        assert gate(other) == {"evidence_package"}
    assert gate(PROOF, (*CHECKS, CHECKS[0])) == {"P0", "evidence_package"}
    assert gate(
        PROOF, (*CHECKS, Check("additional", BUILD, "FAIL")), PROOF.expires
    ) == {"outside_validity", "additional", "evidence_package"}


@pytest.mark.parametrize(
    "improvement", ["later_only", "incomplete_family", "both", "lost_on_repeat"]
)
def test_review_benefit_requires_independent_first_attempts_and_no_overall_loss(
    improvement: str,
) -> None:
    from evaluation_population import package_identity, review_key

    en = replace(SAMPLE, language="en")
    reports = []
    repetitions = []
    for sample in (SAMPLE, en):
        for ordinal in (1, 2):
            before, after = PASS, PASS
            match improvement:
                case "later_only":
                    if ordinal == 2:
                        before = FAIL
                case "incomplete_family":
                    before = FAIL
                    if sample == en:
                        after = FAIL
                case "both":
                    before = FAIL
                case "lost_on_repeat":
                    if ordinal == 1:
                        before = FAIL
                    else:
                        after = FAIL
            item = Review(review_key(sample, ordinal), V.PASS, before, after)
            reports.append(item)
            repetitions.append(Repetition(sample, ordinal, before, item.outcome))

    comparison = compare(
        BUILD,
        (en, SAMPLE),
        tuple(reversed(repetitions)),
        {"ordinary": replace(DEFAULT, minimum_success=Fraction(0), repetitions=2)},
        baseline=BASELINE,
    )
    reviewer = review(tuple(reports))
    proof = attested(comparison, reviewer)
    retained = package_identity(proof, CHECKS)
    assert not comparison["ordinary"].reasons
    assert reviewer.corrected > 0
    assert not reviewer.blocked
    for supplied in (reviewer, None):
        result = blockers(
            BUILD,
            proof,
            NOW,
            CHECKS,
            REQUIRED,
            comparison,
            mandatory_strata=frozenset(comparison),
            reviewer=supplied,
            retained_identity=retained,
        )
        expected = set() if improvement == "both" else {"ordinary:review_gain"}
        if supplied is None:
            expected.add("unpaired_review")
        assert result.blockers == expected
