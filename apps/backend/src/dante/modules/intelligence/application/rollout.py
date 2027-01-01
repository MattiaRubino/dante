"""C26-07. Review a limited cohort without enrolling or dispatching real work."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from threading import Lock
from types import MappingProxyType
from uuid import UUID

from .gateway import ControlCase, Manifest, Observation, ObservationWindow, ProfileReview


class Progress(StrEnum):
    STOP = "stop"
    LIMITED = "limited"
    REVIEW_EXTENSION = "review_extension"


@dataclass(frozen=True, slots=True)
class Pair:
    """One matched comparison. Each side is an indivisible set of related jobs."""

    case: ControlCase
    control: frozenset[UUID] = field(repr=False)
    candidate: frozenset[UUID] = field(repr=False)


@dataclass(frozen=True, slots=True)
class Results:
    """Per-pair measurements from the two owners, never from a model."""

    pair: Pair
    control: Observation
    candidate: Observation
    reference_profile: Manifest
    candidate_profile: Manifest


@dataclass(frozen=True, slots=True)
class Trial:
    review: ProfileReview
    validity: ObservationWindow
    pairs: tuple[Pair, ...]
    coverage: frozenset[tuple[str, UUID, ObservationWindow | None]]
    minimum_pairs: int
    allowed_overrun: int
    _index: Mapping[UUID, tuple[ControlCase, bool]] = field(init=False, repr=False, compare=False)
    _adequate: bool = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if (
            type(self.minimum_pairs) is not int
            or self.minimum_pairs <= 0
            or type(self.allowed_overrun) is not int
            or self.allowed_overrun < 0
            or not isinstance(self.pairs, tuple)
            or not self.pairs
            or self.review.eligible(rollback=False) is None
            or self.review.reference.profile.digest == self.review.candidate.profile.digest
        ):
            raise ValueError("invalid trial policy")
        index: dict[UUID, tuple[ControlCase, bool]] = {}
        scenarios: set[UUID] = set()
        cells: Counter[tuple[str, UUID, ObservationWindow | None]] = Counter()
        # Qualification is historical. The trial has its own predeclared windows,
        # including intervals that may still be in the future.
        classes = {(c.language, c.obligation, c.window is not None) for c in self.review.required}
        if (
            not isinstance(self.coverage, frozenset)
            or {
                (lang, obligation, window is not None) for lang, obligation, window in self.coverage
            }
            != classes
        ):
            raise ValueError("unqualified comparison class")
        for pair in self.pairs:
            case = pair.case
            if (
                not isinstance(case.scenario, UUID)
                or not case.scenario.int
                or case.scenario in scenarios
                or (case.language, case.obligation, case.window) not in self.coverage
                or (
                    case.window is not None
                    and not (
                        self.validity.start
                        <= case.window.start
                        < case.window.end
                        <= self.validity.end
                    )
                )
            ):
                raise ValueError("invalid comparison")
            scenarios.add(case.scenario)
            cells[case.language, case.obligation, case.window] += 1
            for control, group in ((True, pair.control), (False, pair.candidate)):
                if not isinstance(group, frozenset) or not group:
                    raise ValueError("empty or mutable assignment")
                for work in group:
                    if not isinstance(work, UUID) or not work.int or work in index:
                        raise ValueError("invalid or overlapping assignment")
                    index[work] = (case, control)
        if cells.keys() != self.coverage:
            raise ValueError("missing comparison class")
        object.__setattr__(self, "_index", MappingProxyType(index))
        object.__setattr__(self, "_adequate", min(cells.values()) >= self.minimum_pairs)

    def assignment(self, work: UUID, language: str) -> Manifest | None:
        member = self._index.get(work)
        if not member or member[0].language != language:
            return None
        return (self.review.reference if member[1] else self.review.candidate).profile

    def assess(
        self,
        results: tuple[Results, ...],
        *,
        controls_live: bool,
        blocked: bool,
        reconciled: bool,
    ) -> Progress:
        """Incomplete evidence cannot erase a stop later in the same snapshot."""
        now = datetime.now(UTC)
        if (
            controls_live is not True
            or blocked is not False
            or type(reconciled) is not bool
            or not self.validity.start <= now < self.validity.end
            or not isinstance(results, tuple)
        ):
            return Progress.STOP
        pending = {p.case: p for p in self.pairs}
        sufficient = self._adequate and reconciled is True
        for result in results:
            if (
                not isinstance(result, Results)
                or result.reference_profile != self.review.reference.profile
                or result.candidate_profile != self.review.candidate.profile
            ):
                return Progress.STOP
            a, b = result.control, result.candidate
            if any(
                not isinstance(row, Observation)
                or row.preserved is not True
                or type(row.spent) is not int
                or row.spent < 0
                or (row.observed is not None and not isinstance(row.observed, ObservationWindow))
                for row in (a, b)
            ):
                return Progress.STOP
            if (
                a.case != b.case
                or not isinstance(a.case, ControlCase)
                or not isinstance(result.pair, Pair)
                or not isinstance(result.pair.control, frozenset)
                or not isinstance(result.pair.candidate, frozenset)
                or pending.get(a.case) != result.pair
                or b.spent > a.spent + self.allowed_overrun
            ):
                return Progress.STOP
            del pending[a.case]
            if not a.covers_window(now) or not b.covers_window(now):
                sufficient = False
        return Progress.REVIEW_EXTENSION if sufficient and not pending else Progress.LIMITED


@dataclass(frozen=True, slots=True)
class Snapshot:
    """One complete owner observation. Validity is bounded by the enrolled trial."""

    position: int
    validity: ObservationWindow
    results: tuple[Results, ...] = field(repr=False)
    controls_live: bool
    blocked: bool
    reconciled: bool


class TrialControl:
    """Local owner for Home review_assignment. No dispatch or resumption authority.

    Bind a single in-memory trial instance. A new process starts closed and needs
    independent current evidence. No per-job labels are retained in diagnostics.
    """

    def __init__(self, trial: Trial) -> None:
        self._trial = trial
        self._lock = Lock()
        self._latest: Snapshot | None = None
        self._state = Progress.STOP
        self._stopped = False

    def stop(self) -> None:
        with self._lock:
            self._halt()

    def _halt(self) -> Progress:
        self._stopped = True
        self._latest = None
        self._state = Progress.STOP
        return Progress.STOP

    def _current(self, now: datetime) -> bool:
        if self._stopped:
            return False
        if self._latest is not None:
            span = self._latest.validity
            if not span.start <= now < span.end:
                self._halt()
                return False
        return True

    def __call__(self, trial: Trial) -> Progress:
        with self._lock:
            if trial is not self._trial or not self._current(datetime.now(UTC)):
                return Progress.STOP
            return self._state

    def publish(self, trial: Trial, report: object) -> Progress:
        if trial is not self._trial:
            return Progress.STOP
        if not isinstance(report, Snapshot):
            with self._lock:
                return self._halt()
        # The linear scan does not hold the selection lock. A concurrent veto
        # always wins, even if a newer healthy sample finishes evaluating later.
        try:
            result = trial.assess(
                report.results,
                controls_live=report.controls_live,
                blocked=report.blocked,
                reconciled=report.reconciled,
            )
        except ValueError, TypeError:
            result = Progress.STOP
        with self._lock:
            now = datetime.now(UTC)
            if (
                not self._current(now)
                or result is Progress.STOP
                or type(report.position) is not int
                or report.position <= 0
                or not isinstance(report.validity, ObservationWindow)
                or not trial.validity.start
                <= report.validity.start
                <= now
                < report.validity.end
                <= trial.validity.end
            ):
                return self._halt()
            previous = self._latest
            if previous is None or report.position > previous.position:
                if previous is not None and report.validity.start < previous.validity.start:
                    return self._halt()
                self._latest = report
                self._state = result
                return result
            if report.position < previous.position or report is previous:
                return self._state

        # Comparing two separately decoded copies can walk every pair. A
        # conflicting report is still a veto if a newer one arrived meanwhile.
        identical = report == previous
        with self._lock:
            if not identical or not self._current(datetime.now(UTC)):
                return self._halt()
            return self._state
