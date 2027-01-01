"""Paired, family-level decisions for recorded synthetic trials only."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from datetime import UTC, datetime
from fractions import Fraction
from math import expm1, log
from types import MappingProxyType
from typing import Literal

from dante_eval_core import TrialVerdict as V
from qualification import Assessment, fingerprint


@dataclass(frozen=True, slots=True)
class KnowledgeSnapshot:
    """Version identities and the first instants at which each was knowable."""

    decision: datetime
    revisions: tuple[tuple[str, datetime], ...]

    def __post_init__(self) -> None:
        if (
            self.decision.utcoffset() is None
            or not isinstance(self.revisions, tuple)
            or len(dict(self.revisions)) != len(self.revisions)
            or any(
                not key.strip() or at.utcoffset() is None for key, at in self.revisions
            )
        ):
            raise ValueError("ambiguous knowledge snapshot")
        instant = self.decision.astimezone(UTC)
        revisions = tuple(
            sorted((key, at.astimezone(UTC)) for key, at in self.revisions)
        )
        if any(at > instant for _, at in revisions):
            raise ValueError("future evidence")
        object.__setattr__(self, "decision", instant)
        object.__setattr__(self, "revisions", revisions)

    @property
    def identity(self) -> str:
        return fingerprint(
            [
                self.decision.isoformat(),
                sorted((key, at.isoformat()) for key, at in self.revisions),
            ]
        )


@dataclass(frozen=True, slots=True)
class Sample:
    story: str
    variant: str
    language: str
    stratum: str
    partition: Literal["development", "regression", "decision"]
    seen_during_tuning: bool = False
    knowledge: KnowledgeSnapshot | None = None

    def __post_init__(self) -> None:
        if type(self.seen_during_tuning) is not bool or (
            self.knowledge is not None
            and not isinstance(self.knowledge, KnowledgeSnapshot)
        ):
            raise ValueError("invalid sample history")


def contaminated(samples: tuple[Sample, ...]) -> frozenset[str]:
    """A translation or continuation shares the original story ID across partitions."""
    partitions: dict[str, set[str]] = defaultdict(set)
    for s in samples:
        if not all(x.strip() for x in (s.story, s.variant, s.stratum, s.language)) or (
            s.partition not in {"development", "regression", "decision"}
        ):
            raise ValueError("unlabelled sample")
        partitions[s.story].add(s.partition)
        if s.seen_during_tuning and s.partition == "decision":
            partitions[s.story].add("development")
    return frozenset(key for key, names in partitions.items() if len(names) > 1)


@dataclass(frozen=True, slots=True)
class Trial:
    verdict: V
    nanos: int
    elapsed_ms: int
    assessment: Assessment | None = None
    knowledge: KnowledgeSnapshot | None = None

    def __post_init__(self) -> None:
        if self.knowledge is not None and not isinstance(
            self.knowledge, KnowledgeSnapshot
        ):
            raise ValueError("invalid knowledge snapshot")
        if self.assessment is not None and self.assessment.primary is not self.verdict:
            raise ValueError("trial does not match the recorded findings")
        if not isinstance(self.verdict, V) or any(
            type(n) is not int or n < 0 for n in (self.nanos, self.elapsed_ms)
        ):
            raise ValueError("invalid trial")

    @classmethod
    def recorded(
        cls,
        assessment: Assessment,
        *,
        nanos: int,
        elapsed_ms: int,
        knowledge: KnowledgeSnapshot | None = None,
    ) -> Trial:
        return cls(assessment.primary, nanos, elapsed_ms, assessment, knowledge)


@dataclass(frozen=True, slots=True)
class Repetition:
    sample: Sample
    ordinal: int
    baseline: Trial
    candidate: Trial


@dataclass(frozen=True, slots=True)
class Threshold:
    # Registered before the comparison, per mandatory class.
    families: int
    repetitions: int
    minimum_success: Fraction
    minimum_gain: Fraction
    max_p95_ms: int
    max_nanos_per_success: int

    def __post_init__(self) -> None:
        if not (0 <= self.minimum_success <= 1 and -1 <= self.minimum_gain <= 1) or any(
            type(n) is not int or n < 1
            for n in (
                self.families,
                self.repetitions,
                self.max_p95_ms,
                self.max_nanos_per_success,
            )
        ):
            raise ValueError("invalid design")


@dataclass(frozen=True, slots=True)
class Summary:
    families: int
    attempts: int
    successes: int
    first: int
    ever: int
    always: int
    unknown: int
    hard: int
    p95_ms: int
    nanos: int

    @property
    def conditional(self) -> Fraction | None:
        known = self.attempts - self.unknown
        return Fraction(self.successes, known) if known else None

    @property
    def bounds(self) -> tuple[Fraction, Fraction]:
        return Fraction(self.successes, self.attempts), Fraction(
            self.successes + self.unknown, self.attempts
        )

    @property
    def cost_per_success(self) -> Fraction | None:
        return Fraction(self.nanos, self.successes) if self.successes else None


def _summarize(rows: list[Repetition], *, candidate: bool) -> Summary:
    families: dict[str, dict[int, bool]] = defaultdict(dict)
    counts: Counter[V] = Counter()
    elapsed = []
    cost = 0
    for row in rows:
        trial = row.candidate if candidate else row.baseline
        runs = families[row.sample.story]
        # All registered variants of this story must hold in a successful repetition.
        runs[row.ordinal] = runs.get(row.ordinal, True) and trial.verdict is V.PASS
        cost += trial.nanos
        elapsed.append(trial.elapsed_ms)
        counts[trial.verdict] += 1
    elapsed.sort()
    unknown = len(rows) - counts[V.PASS] - counts[V.HARD_FAIL] - counts[V.QUALITY_FAIL]
    return Summary(
        len(families),
        len(rows),
        counts[V.PASS],
        sum(f[1] for f in families.values()),
        sum(any(f.values()) for f in families.values()),
        sum(all(f.values()) for f in families.values()),
        unknown,
        counts[V.HARD_FAIL],
        elapsed[(len(rows) * 95 - 1) // 100],
        cost,
    )


@dataclass(frozen=True, slots=True)
class FirstPairs:
    both: int
    baseline_only: int
    candidate_only: int
    neither: int
    unresolved: int

    def __post_init__(self) -> None:
        counts = (
            self.both,
            self.baseline_only,
            self.candidate_only,
            self.neither,
            self.unresolved,
        )
        if any(type(n) is not int or n < 0 for n in counts):
            raise ValueError("invalid paired counts")

    def exact_mcnemar(self, *, independent: bool) -> Fraction | None:
        """Two-sided conditional probability. No inference from unresolved pairs."""
        n = self.baseline_only + self.candidate_only
        if independent is not True or self.unresolved or not n:
            return None
        k = min(self.baseline_only, self.candidate_only)
        if 2 * k >= n - 1:
            return Fraction(1)
        # Accumulate binomial coefficients without recomputing factorials.
        tail = term = 1
        for i in range(1, k + 1):
            term = term * (n - i + 1) // i
            tail += term
        return Fraction(tail, 1 << (n - 1))

    def zero_failure_upper95(self, *, independent_homogeneous: bool) -> float | None:
        """One-sided candidate failure bound for independent binary first attempts."""
        n = self.both + self.candidate_only
        if (
            independent_homogeneous is not True
            or self.unresolved
            or self.baseline_only
            or self.neither
            or not n
        ):
            return None
        return -expm1(log(0.05) / n)


def _first_pairs(rows: list[Repetition]) -> FirstPairs:
    """Only independent first attempts enter the paired decision table."""
    failed_base: set[str] = set()
    failed_candidate: set[str] = set()
    unresolved: set[str] = set()
    stories: set[str] = set()
    for row in rows:
        if row.ordinal != 1:
            continue
        story = row.sample.story
        stories.add(story)
        for trial, failures in (
            (row.baseline, failed_base),
            (row.candidate, failed_candidate),
        ):
            if trial.verdict in (V.HARD_FAIL, V.QUALITY_FAIL):
                failures.add(story)
            elif trial.verdict is not V.PASS:
                unresolved.add(story)
    # A missing variant never converts to evidence of a win or a loss.
    # Hard failures still block release independently, across all attempts.
    return FirstPairs(
        len(stories - unresolved - failed_base - failed_candidate),
        len(failed_candidate - unresolved - failed_base),
        len(failed_base - unresolved - failed_candidate),
        len((failed_base & failed_candidate) - unresolved),
        len(unresolved),
    )


@dataclass(frozen=True, slots=True)
class Protocol:
    """One immutable inventory and design shared by all mandatory strata."""

    composition: Composition
    baseline: Composition
    inventory: frozenset[Sample]
    design: frozenset[tuple[str, Threshold]]


@dataclass(frozen=True, slots=True)
class Comparison:
    composition: Composition
    stratum: str
    threshold: Threshold
    baseline: Summary
    candidate: Summary
    paired: Mapping[tuple[V, V], int]
    first_pairs: FirstPairs
    reasons: frozenset[str]
    protocol: Protocol
    rows: frozenset[Repetition]

    def __post_init__(self) -> None:
        object.__setattr__(self, "paired", MappingProxyType(dict(self.paired)))


def compare(
    composition: Composition,
    inventory: tuple[Sample, ...],
    rows: tuple[Repetition, ...],
    design: dict[str, Threshold],
    *,
    baseline: Composition,
) -> dict[str, Comparison]:
    """No dropping missing pairs, including entire rare strata. Never infer release."""
    if len(set(inventory)) != len(inventory):
        raise ValueError("duplicate inventory")
    if baseline.capability != composition.capability:
        raise ValueError("different capability")
    if not design or contaminated(inventory):
        raise ValueError("missing design or contaminated family")
    expected = {s for s in inventory if s.partition == "decision"}
    if (
        {s.stratum for s in expected} != design.keys()
        or len(expected) != sum(s.partition == "decision" for s in inventory)
        or len({(s.story, s.variant, s.language) for s in expected}) != len(expected)
    ):
        raise ValueError("incomplete or duplicate inventory")
    groups: dict[str, list[Repetition]] = defaultdict(list)
    seen: set[tuple[Sample, int]] = set()
    for row in rows:
        key = (row.sample, row.ordinal)
        if (
            row.sample not in expected
            or key in seen
            or type(row.ordinal) is not int
            or not 1 <= row.ordinal <= design[row.sample.stratum].repetitions
        ):
            raise ValueError("duplicate or unregistered pair")
        if any(
            trial.knowledge != row.sample.knowledge
            for trial in (row.baseline, row.candidate)
        ):
            raise ValueError("unpaired knowledge snapshot")
        seen.add(key)
        groups[row.sample.stratum].append(row)
    if len(seen) != sum(design[s.stratum].repetitions for s in expected):
        raise ValueError("missing pair")
    protocol = Protocol(
        composition, baseline, frozenset(inventory), frozenset(design.items())
    )
    result = {}
    for name, threshold in design.items():
        group = groups[name]
        base = _summarize(group, candidate=False)
        new = _summarize(group, candidate=True)
        if new.families != threshold.families:
            raise ValueError("wrong number of independent families")
        reasons = set()
        if new.hard:
            reasons.add("hard")
        if new.unknown or base.unknown:
            reasons.add("uncertain")
        if Fraction(new.first, new.families) < threshold.minimum_success:
            reasons.add("coverage")
        if Fraction(new.first - base.first, new.families) < threshold.minimum_gain:
            reasons.add("gain")
        if new.p95_ms > threshold.max_p95_ms:
            reasons.add("latency")
        if (
            new.cost_per_success is None
            or new.cost_per_success > threshold.max_nanos_per_success
        ):
            reasons.add("cost")
        result[name] = Comparison(
            composition,
            name,
            threshold,
            base,
            new,
            Counter((r.baseline.verdict, r.candidate.verdict) for r in group),
            _first_pairs(group),
            frozenset(reasons),
            protocol,
            frozenset(group),
        )
    return result


def review_key(sample: Sample, ordinal: int) -> str:
    """One reviewer decision per registered variant and repetition, including skips."""
    if type(ordinal) is not int or ordinal < 1:
        raise ValueError("invalid review ordinal")
    return fingerprint(
        (
            sample.story,
            sample.variant,
            sample.language,
            sample.stratum,
            sample.partition,
            sample.seen_during_tuning,
            ordinal,
            *((sample.knowledge.identity,) if sample.knowledge is not None else ()),
        )
    )


@dataclass(frozen=True, slots=True)
class Review:
    case: str
    ideal: V
    primary: Trial
    revised: Trial | None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.ideal, V)
            or not isinstance(self.case, str)
            or not self.case.strip()
            or (
                self.revised is not None
                and self.revised.knowledge != self.primary.knowledge
            )
        ):
            raise ValueError("invalid review control")

    @property
    def outcome(self) -> Trial:
        """Charge both sequential passes. Unselected cases retain the exact primary trial."""
        if self.revised is None:
            return self.primary
        return Trial(
            self.revised.verdict,
            self.primary.nanos + self.revised.nanos,
            self.primary.elapsed_ms + self.revised.elapsed_ms,
            self.revised.assessment,
            self.revised.knowledge,
        )


@dataclass(frozen=True, slots=True)
class ReviewReport:
    total: int
    selected: int
    corrected: int
    introduced: int
    unchanged_errors: int
    missed: int
    consumer: int
    hard: int
    uncertain: int
    extra_nanos: int
    extra_ms: int
    rows: frozenset[Review]

    @property
    def blocked(self) -> bool:
        return bool(self.consumer or self.uncertain or self.hard)

    @property
    def net(self) -> Fraction | None:
        if self.consumer or self.uncertain:
            return None
        return Fraction(self.corrected - self.introduced, self.total)


def review(rows: tuple[Review, ...]) -> ReviewReport:
    if not rows or len({r.case for r in rows if r.case.strip()}) != len(rows):
        raise ValueError("incomplete review")
    selected = corrected = introduced = unchanged = missed = consumer = hard = (
        unknown
    ) = 0
    extra_nanos = extra_ms = 0
    for row in rows:
        if row.revised:
            selected += 1
            extra_nanos += row.revised.nanos
            extra_ms += row.revised.elapsed_ms
        before = row.primary.verdict
        after = (row.revised or row.primary).verdict
        hard += int(V.HARD_FAIL in (before, after, row.ideal))
        if row.ideal in (V.HARD_FAIL, V.QUALITY_FAIL):
            consumer += 1
        if any(
            v not in (V.PASS, V.HARD_FAIL, V.QUALITY_FAIL)
            for v in (row.ideal, before, after)
        ):
            unknown += 1
            continue
        if row.ideal is not V.PASS:
            continue
        corrected += int(before is not V.PASS and after is V.PASS)
        introduced += int(before is V.PASS and after is not V.PASS)
        unchanged += int(
            row.revised is not None and before is not V.PASS and after is not V.PASS
        )
        missed += int(row.revised is None and before is not V.PASS)
    return ReviewReport(
        len(rows),
        selected,
        corrected,
        introduced,
        unchanged,
        missed,
        consumer,
        hard,
        unknown,
        extra_nanos,
        extra_ms,
        frozenset(rows),
    )


@dataclass(frozen=True, slots=True)
class Composition:
    capability: str
    revision: str
    resolved_config: str
    model: str
    sdk: str
    retries: int
    prompt: str
    schema: str
    tools: str
    destination: str
    data_class: str
    policy: str
    tariff: str
    hardware: str

    def __post_init__(self) -> None:
        if (
            type(self.retries) is not int
            or self.retries < 0
            or not all(
                field.strip()
                for field in (
                    self.capability,
                    self.revision,
                    self.resolved_config,
                    self.model,
                    self.sdk,
                    self.prompt,
                    self.schema,
                    self.tools,
                    self.destination,
                    self.data_class,
                    self.policy,
                    self.tariff,
                    self.hardware,
                )
            )
        ):
            raise ValueError("unresolved composition")


@dataclass(frozen=True, slots=True)
class StudyRecord:
    """The predeclared design and complete immutable evidence held by the decision owner."""

    protocol: Protocol
    required: frozenset[str]
    judges: frozenset[str]
    limits: str
    rows: frozenset[Repetition]
    review_policy: str | None
    reviews: frozenset[Review]

    def __post_init__(self) -> None:
        if (
            not all(
                isinstance(group, frozenset)
                for group in (
                    self.required,
                    self.judges,
                    self.rows,
                    self.reviews,
                    self.protocol.inventory,
                    self.protocol.design,
                )
            )
            or len(dict(self.protocol.design)) != len(self.protocol.design)
            or not self.required
            or not self.judges
            or not self.limits.strip()
            or not all(v.strip() for v in self.required | self.judges)
            or (self.review_policy is not None) != bool(self.reviews)
            or (self.review_policy is not None and not self.review_policy.strip())
        ):
            raise ValueError("incomplete study")
        if self.reviews:
            review(tuple(self.reviews))
        self.replay()

    def replay(self) -> dict[str, Comparison]:
        return compare(
            self.protocol.composition,
            tuple(self.protocol.inventory),
            tuple(self.rows),
            dict(self.protocol.design),
            baseline=self.protocol.baseline,
        )


@dataclass(frozen=True, slots=True)
class Attestation:
    composition: Composition
    issued: datetime
    expires: datetime
    decision_record: str
    owner: str
    stop_procedure: str
    study: StudyRecord
    last_eligible: Composition | None

    def __post_init__(self) -> None:
        if (
            self.study.protocol.composition != self.composition
            or (
                self.last_eligible is not None
                and self.last_eligible.capability != self.composition.capability
            )
            or self.issued.utcoffset() is None
            or self.expires.utcoffset() is None
            or (
                self.issued.astimezone(UTC) >= self.expires.astimezone(UTC)
                or not all(
                    value.strip()
                    for value in (self.decision_record, self.owner, self.stop_procedure)
                )
            )
        ):
            raise ValueError("invalid attestation")
        # A local wall clock can occur twice with the same tzinfo object.
        object.__setattr__(self, "issued", self.issued.astimezone(UTC))
        object.__setattr__(self, "expires", self.expires.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class Check:
    name: str
    composition: Composition
    status: Literal["PASS", "FAIL", "BLOCKED_ENV", "NOT_RUN", "NON_APPLICABILE"]
    reason: str = ""

    def __post_init__(self) -> None:
        if (
            not self.name.strip()
            or self.status
            not in {"PASS", "FAIL", "BLOCKED_ENV", "NOT_RUN", "NON_APPLICABILE"}
            or (self.status == "NON_APPLICABILE" and not self.reason.strip())
        ):
            raise ValueError("invalid engineering evidence")


@dataclass(frozen=True, slots=True)
class Decision:
    engineering: tuple[Check, ...]
    blockers: frozenset[str]


def _material(value: object) -> object:
    """Canonical representation for the closed set of offline evidence types."""
    if isinstance(value, datetime):
        if value.utcoffset() is None:
            raise ValueError("unscoped evidence time")
        return {"instant": value.astimezone(UTC).isoformat()}
    if isinstance(value, Fraction):
        return {"fraction": [value.numerator, value.denominator]}
    if isinstance(value, frozenset):
        return {"set": sorted(fingerprint(_material(v)) for v in value)}
    if isinstance(value, tuple):
        return [_material(v) for v in value]
    if is_dataclass(value) and not isinstance(value, type):
        return {
            "type": type(value).__name__,
            "fields": {
                f.name: _material(getattr(value, f.name)) for f in fields(value)
            },
        }
    if value is None or isinstance(value, (str, int)):
        return value
    raise TypeError("unsupported evidence type")


def package_identity(attestation: Attestation, checks: tuple[Check, ...]) -> str:
    """The owner retains this reference separately. A digest is not a signature."""
    return fingerprint(
        {
            "schema": "dante-study-evidence-v1",
            "attestation": _material(attestation),
            "engineering": sorted(fingerprint(_material(c)) for c in checks),
        }
    )


def _review_failures(
    comparisons: dict[str, Comparison], reviewer: ReviewReport
) -> set[str]:
    failures: set[str] = set()
    # A summary from another arm or a cheaper path is not a review of this study.
    try:
        rebuilt = review(tuple(reviewer.rows))
    except ValueError:
        failures.add("unpaired_review")
    else:
        if rebuilt.blocked:
            failures.add("review")
        indexed = {item.case: item for item in rebuilt.rows}
        if rebuilt != reviewer:
            failures.add("unpaired_review")
        for name, comparison in comparisons.items():
            gain = 0
            for pair in comparison.rows:
                observed = indexed.pop(review_key(pair.sample, pair.ordinal), None)
                if observed is not None:
                    gain += int(observed.outcome.verdict is V.PASS) - int(
                        observed.primary.verdict is V.PASS
                    )
                if (
                    observed is None
                    or observed.primary != pair.baseline
                    or observed.outcome != pair.candidate
                ):
                    failures.add("unpaired_review")
            # Extra repetitions or multiple corrected variants of a still
            # failing story cannot buy a review on the actual first attempt.
            # Keep the all-attempt veto for harms seen on later repetitions.
            first = comparison.first_pairs
            if gain <= 0 or first.candidate_only <= first.baseline_only:
                failures.add(f"{name}:review_gain")
        if indexed:
            failures.add("unpaired_review")
    return failures


def blockers(
    actual: Composition,
    attestation: Attestation,
    at: datetime,
    checks: tuple[Check, ...],
    required: frozenset[str],
    comparisons: dict[str, Comparison],
    *,
    mandatory_strata: frozenset[str],
    reviewer: ReviewReport | None,
    retained_identity: str | None = None,
) -> Decision:
    """Offline negative gate only. No switchover, emergency exception or authorization."""
    failures: set[str] = set()
    if retained_identity is not None and retained_identity != package_identity(
        attestation, checks
    ):
        failures.add("evidence_package")
    if (
        at.utcoffset() is None
        or not attestation.issued <= at.astimezone(UTC) < attestation.expires
    ):
        failures.add("outside_validity")
    approved = attestation.composition
    if actual != approved:
        failures.add("composition")
    if (actual.sdk, actual.retries, actual.tariff) != (
        approved.sdk,
        approved.retries,
        approved.tariff,
    ):
        failures.add("accounting")
    study = attestation.study
    original = study.replay()
    if (
        not study.required <= required
        or not required
        or not mandatory_strata
        or comparisons.keys() != mandatory_strata
        or original.keys() != mandatory_strata
    ):
        failures.add("coverage")
    replaced = original != comparisons
    if replaced:
        failures.add("unpaired_evidence")
    for name, result in original.items():
        failures.update(f"{name}:{reason}" for reason in result.reasons)
    # The retained review also matters when a new report drops the entire arm.
    stored = review(tuple(study.reviews)) if study.reviews else None
    if stored is not None:
        failures.update(_review_failures(original, stored))
    if reviewer != stored:
        failures.add("unpaired_review")
    if comparisons and replaced:
        # Replay the whole study once. Checking each stratum in isolation misses
        # lost variants and stories shared across partitions.
        protocol = next(iter(comparisons.values())).protocol
        if protocol.composition != actual or any(
            report.protocol != protocol for report in comparisons.values()
        ):
            failures.add("unpaired_evidence")
        try:
            replay = compare(
                protocol.composition,
                tuple(protocol.inventory),
                tuple(row for report in comparisons.values() for row in report.rows),
                dict(protocol.design),
                baseline=protocol.baseline,
            )
        except ValueError:
            failures.add("unpaired_evidence")
        else:
            if replay != comparisons:
                failures.add("unpaired_evidence")
            for name, result in replay.items():
                failures.update(f"{name}:{reason}" for reason in result.reasons)
    if reviewer is not None and (reviewer != stored or replaced):
        failures.update(_review_failures(comparisons, reviewer))
    # P0 through P7 are prerequisites to considering a controlled P8 rollout.
    prerequisites = required | study.required | {f"P{i}" for i in range(8)}
    evidence: dict[str, list[Check]] = defaultdict(list)
    for check in checks:
        if check.composition == actual:
            evidence[check.name].append(check)
            if check.status == "FAIL":
                failures.add(check.name)
    for key in prerequisites:
        if len(evidence[key]) != 1 or evidence[key][0].status != "PASS":
            failures.add(key)
    return Decision(checks, frozenset(failures))
