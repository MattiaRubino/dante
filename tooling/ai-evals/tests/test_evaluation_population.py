"""Paired decisions at the story boundary with independent mandatory checks."""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from pathlib import Path
from typing import Literal

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


from dante_eval_core import AssertionSeverity, AssertionSpec, load_suite
from dante_eval_core import TrialVerdict as V
from evaluation_population import (
    Attestation,
    Check,
    Composition,
    Repetition,
    Review,
    Sample,
    Threshold,
    Trial,
    blockers,
    compare,
    contaminated,
    review,
)
from qualification import Boundary, Observation, Variant, assess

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
PROOF = Attestation(BUILD, NOW, NOW + timedelta(days=1), "record", "owner", "stop")
CHECKS = tuple(
    Check(name, BUILD, "PASS") for name in (*[f"P{i}" for i in range(8)], "focused", "acceptance")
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
        compare(BUILD, (SAMPLE, other), (), {"ordinary": DEFAULT})


@pytest.mark.parametrize("successes,k", [((3, 2, 0), 3), ((2, 0, 1, 1, 1), 2), ((1,), 1)])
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
    result = compare(BUILD, samples, rows, design)["ordinary"]
    assert result.candidate.attempts == k * len(samples)
    assert result.candidate.successes == sum(successes)
    assert result.candidate.families == len(samples)
    assert result.candidate.first == result.candidate.ever == sum(n > 0 for n in successes)
    assert result.candidate.always == sum(n == k for n in successes)
    assert result.paired[V.QUALITY_FAIL, V.PASS] == sum(successes)
    assert compare(BUILD, samples, rows[::-1], design)["ordinary"] == result
    for bad in (rows[:-1], (*rows, rows[0]), (replace(rows[0], ordinal=0), *rows[1:])):
        with pytest.raises(ValueError, match="pair"):
            compare(BUILD, samples, bad, design)


def test_all_languages_of_one_story_stay_together_and_unknown_is_not_success() -> None:
    en = replace(SAMPLE, language="en")
    rows = (
        Repetition(SAMPLE, 1, PASS, Trial(V.INCONCLUSIVE, 40, 400)),
        Repetition(en, 1, PASS, PASS),
    )
    result = compare(BUILD, (SAMPLE, en), rows, {"ordinary": DEFAULT})["ordinary"]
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
    report = compare(BUILD, samples, rows, design)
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
        compare(BUILD, ordinary, rows[:-1], design)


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
    observation = Observation(rule.observers, ("change",), frozenset(), frozenset(), frozenset())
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
        BUILD, (SAMPLE,), (Repetition(SAMPLE, 1, PASS, PASS),), {"ordinary": DEFAULT}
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


def test_adapter_conformance_does_not_replace_production_composition_or_acceptance() -> None:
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
        compare(BUILD, (SAMPLE,), (Repetition(SAMPLE, 1, PASS, PASS),), {"ordinary": DEFAULT}),
        mandatory_strata=frozenset({"ordinary"}),
        reviewer=None,
    )
    assert report.blockers == {"acceptance"}
    assert report.engineering[-2].status == "PASS"
    assert report.engineering[-1].status == "BLOCKED_ENV"


def test_retries_and_expiration_require_new_evidence_without_rewriting_history() -> None:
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
        different, (SAMPLE,), (Repetition(SAMPLE, 1, PASS, PASS),), {"ordinary": DEFAULT}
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


def test_missing_observation_window_blocks_expansion_with_perfect_daytime_results() -> None:
    daytime = replace(SAMPLE, stratum="daytime")
    results = compare(
        BUILD, (daytime,), (Repetition(daytime, 1, PASS, PASS),), {"daytime": DEFAULT}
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
        assert report.blockers == {"coverage"}
