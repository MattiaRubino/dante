"""C18. Pure eligibility for a fixed composition, independent of provider selection order."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from ..contracts.context import ExposureState
from ..contracts.model_access import ProviderInvocationRequest
from ..contracts.route_config import ProviderBindingState, RouteConfigSnapshot, RouteTargetState
from .attempts import Tariff, nano_usd
from .automation import Budget, History, Rules, assess
from .capacity import Demand, Slots
from .dispatch import Task
from .exposure import Cost, Forecast, Position, Reservation, Unit


@dataclass(frozen=True, slots=True)
class Mandate:
    work: UUID
    revision: int
    purpose: str
    language: str
    data_class: str
    zones: frozenset[str]
    recipients: frozenset[str]
    bindings: frozenset[str]
    deadline: datetime
    max_invocations: int
    ceiling: int
    pinned: str | None = None
    requires_verified_cache: bool = False

    def __post_init__(self) -> None:
        if (
            not isinstance(self.work, UUID)
            or not self.work.int
            or type(self.requires_verified_cache) is not bool
            or any(
                not isinstance(items, frozenset)
                or any(not isinstance(item, str) or not item.strip() for item in items)
                for items in (self.zones, self.recipients, self.bindings)
            )
            or type(self.revision) is not int
            or self.revision < 1
            or self.deadline.utcoffset() is None
            or type(self.max_invocations) is not int
            or not 1 <= self.max_invocations <= 2
            or type(self.ceiling) is not int
            or self.ceiling < 0
        ):
            raise ValueError("invalid_mandate")
        object.__setattr__(self, "deadline", self.deadline.astimezone(UTC))


@dataclass(frozen=True, slots=True)
class Manifest:
    policy: str
    route: RouteConfigSnapshot
    tariff: Tariff
    tasks: frozenset[Task]
    languages: frozenset[str]
    purpose: str
    data_class: str
    instructions: str
    input_bytes: int
    combined_tokens: int
    validator: str
    output_profile: str
    tokenizer: str
    history: str
    audience: str

    @property
    def digest(self) -> str:
        return self.route.identity.content_sha256

    @property
    def model(self) -> str:
        return self.route.document.provider_binding_definitions[0].model

    @property
    def maximum(self) -> int:
        (harness,) = self.route.document.harness_definitions
        return nano_usd(
            self.tariff.ceiling(self.combined_tokens, harness.max_output_tokens), reserve=True
        )

    def allows_retention(self, scope: Mandate) -> bool:
        # No current binding proves provider cache conditions. Disabling
        # response storage cannot satisfy that separate requirement.
        (binding,) = self.route.document.provider_binding_definitions
        return (
            scope.requires_verified_cache is False
            and binding.retention_mode == "store-false"
            and self.data_class == scope.data_class
            and self.data_class in {"home-authorized-branch", "masked-constituents-v1"}
        )

    def eligible(
        self, scope: Mandate, task: Task, now: datetime, *, ordinal: int, spent: int
    ) -> bool:
        """Recheck the destination and mandate independently of wire construction."""
        doc = self.route.document
        (target,) = doc.target_routes
        (binding,) = doc.provider_binding_definitions
        (harness,) = doc.harness_definitions
        return (
            self.audience in binding.security_profiles
            and doc.retry_profiles == ("off",)
            and doc.fallback_profiles == ("off",)
            and not target.fallback_binding_refs
            and not target.challenger_binding_refs
            and target.state is RouteTargetState.ACTIVE
            and binding.state in (ProviderBindingState.DEVELOPMENT, ProviderBindingState.ACTIVE)
            and target.champion_binding_ref == binding.ref
            and target.harness_profile_ref == harness.ref
            and binding.endpoint in scope.recipients
            and binding.data_zone in scope.zones
            and self.digest in scope.bindings
            and (scope.pinned is None or self.digest == scope.pinned)
            and isinstance(task, Task)
            and task in self.tasks
            and scope.language in self.languages
            and scope.purpose == self.purpose
            and self.allows_retention(scope)
            and type(ordinal) is int
            and type(spent) is int
            and 1 <= ordinal <= scope.max_invocations
            and now.utcoffset() is not None
            and now.astimezone(UTC) < scope.deadline
            and 0 <= spent <= scope.ceiling - self.maximum
        )

    def permits(
        self,
        scope: Mandate,
        task: Task,
        now: datetime,
        *,
        ordinal: int,
        spent: int,
        wire_bytes: int,
    ) -> bool:
        return self.fits(wire_bytes) and self.eligible(
            scope, task, now, ordinal=ordinal, spent=spent
        )

    def fits(self, wire_bytes: int) -> bool:
        (harness,) = self.route.document.harness_definitions
        return (
            type(wire_bytes) is int
            and 0 < wire_bytes <= self.input_bytes
            and wire_bytes + harness.max_output_tokens <= self.combined_tokens
        )

    def matches(self, req: ProviderInvocationRequest, scope: Mandate, now: datetime) -> bool:
        (binding,) = self.route.document.provider_binding_definitions
        (harness,) = self.route.document.harness_definitions
        (target,) = self.route.document.target_routes
        return (
            self.allows_retention(scope)
            and req.route_config_identity == self.route.identity
            and req.provider_binding_ref == binding.ref
            and req.provider_model == binding.model
            and req.provider_endpoint == binding.endpoint
            and req.provider_api_revision == binding.api_revision
            and req.provider_service_tier == binding.service_tier
            and req.harness_profile_ref == harness.ref
            and req.reasoning_level == harness.reasoning_level.value
            and req.feature_modes == harness.feature_modes
            and type(req.max_output_tokens) is int
            and req.max_output_tokens == harness.max_output_tokens
            and type(req.work_revision) is int
            and req.model_target_ref == target.target_ref
            and req.rendered_instructions == self.instructions
            and req.structured_output is None
            and bool(req.security_basis_refs)
            and (req.work_id, req.work_revision, req.purpose)
            == (scope.work, scope.revision, scope.purpose)
            and now.utcoffset() is not None
            and now.astimezone(UTC) < req.deadline.astimezone(UTC) <= scope.deadline
        )


@dataclass(frozen=True, slots=True)
class ObservationWindow:
    """Continuous observation on absolute time, including repeated civil hours."""

    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("unbound observation window")
        object.__setattr__(self, "start", self.start.astimezone(UTC))
        object.__setattr__(self, "end", self.end.astimezone(UTC))
        if self.start >= self.end:
            raise ValueError("empty observation window")


@dataclass(frozen=True, slots=True)
class ControlCase:
    """One predeclared clause or whole-work check in a qualification campaign."""

    scenario: UUID
    language: str
    obligation: UUID
    window: ObservationWindow | None = None


@dataclass(frozen=True, slots=True)
class Observation:
    case: ControlCase
    spent: int
    preserved: bool
    observed: ObservationWindow | None = None

    def covers_window(self, now: datetime) -> bool:
        window = self.case.window
        if window is None:
            return self.observed is None
        return (
            isinstance(window, ObservationWindow)
            and isinstance(self.observed, ObservationWindow)
            and self.observed.start <= window.start
            and window.end <= self.observed.end <= now
        )


@dataclass(frozen=True, slots=True)
class Evaluation:
    profile: Manifest
    observations: tuple[Observation, ...]
    authorized: bool

    def covers(self, required: frozenset[ControlCase]) -> bool:
        if (
            self.authorized is not True
            or not isinstance(required, frozenset)
            or not required
            or not isinstance(self.observations, tuple)
            or len(self.observations) != len(required)
        ):
            return False
        now = datetime.now(UTC)
        seen: set[ControlCase] = set()
        for row in self.observations:
            if (
                not isinstance(row, Observation)
                or not isinstance(row.case, ControlCase)
                or not isinstance(row.case.scenario, UUID)
                or not row.case.scenario.int
                or not isinstance(row.case.obligation, UUID)
                or not row.case.obligation.int
                or not row.covers_window(now)
                or row.case not in required
                or row.case in seen
                or type(row.spent) is not int
                or row.spent < 0
                or row.preserved is not True
            ):
                return False
            seen.add(row.case)
        return True


class Interruption(StrEnum):
    AUTHORITY = "authority"
    EFFECT = "effect"
    COST = "cost"
    EVIDENCE = "evidence"


@dataclass(frozen=True, slots=True)
class ParallelReport:
    """A stopped candidate cannot enter profile selection. Retain the accounting boundary."""

    evaluation: Evaluation | None
    stopped: Interruption | None
    exposure: ExposureState
    spent: int

    @property
    def needs_reconciliation(self) -> bool:
        return self.stopped is not None and self.exposure is not ExposureState.NOT_SENT


def observe_parallel(
    profile: Manifest,
    required: frozenset[ControlCase],
    events: Iterable[object],
    *,
    ceiling: int,
    isolated: Callable[[], bool],
    exposure: Callable[[], object],
) -> ParallelReport:
    """Only the host can supply isolation, live authority and exposure evidence.

    The candidate has a data-only output channel. No tool dispatcher, memory
    writer, publisher or fallback exists here, even for an otherwise valid command.
    """
    seen: set[ControlCase] = set()
    rows: list[Observation] = []
    spent = 0

    def close(reason: Interruption | None) -> ParallelReport:
        try:
            state = exposure()
        except OSError:
            state = ExposureState.POSSIBLE
            reason = reason or Interruption.EVIDENCE
        if not isinstance(state, ExposureState):
            state = ExposureState.POSSIBLE
            reason = reason or Interruption.EVIDENCE
        if state is ExposureState.POSSIBLE:
            reason = reason or Interruption.EVIDENCE
        candidate = None if reason else Evaluation(profile, tuple(rows), True)
        if candidate and not candidate.covers(required):
            candidate = None
            reason = Interruption.EVIDENCE
        return ParallelReport(candidate, reason, state, spent)

    if type(ceiling) is not int or ceiling < 0:
        return close(Interruption.COST)
    if not isinstance(required, frozenset) or not required:
        return close(Interruption.EVIDENCE)
    try:
        if isolated() is not True:
            return close(Interruption.AUTHORITY)
        for event in events:
            if type(event) is not Observation:
                return close(Interruption.EFFECT)
            if type(event.spent) is not int or event.spent < 0:
                return close(Interruption.COST)
            spent += event.spent
            if spent > ceiling:
                return close(Interruption.COST)
            if isolated() is not True:
                return close(Interruption.AUTHORITY)
            if (
                type(event.case) is not ControlCase
                or event.case not in required
                or event.case in seen
                or event.preserved is not True
                or not event.covers_window(datetime.now(UTC))
            ):
                return close(Interruption.EVIDENCE)
            seen.add(event.case)
            rows.append(event)
        if isolated() is not True:
            return close(Interruption.AUTHORITY)
    except OSError, ValueError, TypeError:
        return close(Interruption.EVIDENCE)
    return close(None)


@dataclass(frozen=True, slots=True)
class ProfileReview:
    """Owner evidence can veto a change, never authorize deployment or dispatch."""

    task: Task
    required: frozenset[ControlCase]
    reference: Evaluation
    candidate: Evaluation

    def eligible(self, *, rollback: bool) -> Manifest | None:
        if type(rollback) is not bool or not self.reference.covers(self.required):
            return None
        baseline = self.reference.profile
        if (
            self.task not in baseline.tasks
            or {case.language for case in self.required} != baseline.languages
        ):
            return None
        if rollback:
            return baseline
        proposed = self.candidate.profile
        if (
            self.task not in proposed.tasks
            or proposed == baseline
            or proposed.languages != baseline.languages
            or proposed.purpose != baseline.purpose
            or proposed.output_profile != baseline.output_profile
            or proposed.data_class != baseline.data_class
            or proposed.audience != baseline.audience
            or not self.candidate.covers(self.required)
        ):
            return None
        return proposed


@dataclass(frozen=True, slots=True)
class Branch:
    pinned: Rules
    current: Rules
    history: History
    target: str
    fact: str


def rehearse_branch(
    profile: Manifest,
    scope: Mandate,
    task: Task,
    branch: Branch,
    now: datetime,
    demand: Demand,
    slots: Slots,
    book: Forecast,
    *,
    step: UUID,
    invocation: UUID,
    wire_bytes: int,
    scopes: frozenset[str],
) -> Position:
    """Check one synthetic inference against C16/C18/C21/C22. No provider port.

    The root is another limit on this same attempt, never a second charge.
    An automated effect requires its own separate, durable admission.
    """
    if (
        not profile.permits(scope, task, now, ordinal=1, spent=0, wire_bytes=wire_bytes)
        or demand.control
        or not demand.schedule.useful(now)
        or demand.schedule.deadline > min(scope.deadline, branch.history.deadline)
    ):
        raise ValueError("outside_profile")
    # Use the same conservative bound as preflight. Token quota covers
    # input plus all output, without assuming a future cache hit.
    (harness,) = profile.route.document.harness_definitions
    tokens = profile.combined_tokens + harness.max_output_tokens
    if demand.tokens != profile.combined_tokens:
        raise ValueError("wrong_sequence_bound")
    root = str(branch.history.root)
    required_scopes = scopes | {root, str(demand.owner)}
    estimate = Budget(1, 1, 1, 1, 0, 1, 1, profile.maximum, tokens)
    verdict = assess(
        branch.pinned, branch.current, branch.history, branch.target, branch.fact, estimate, now
    )
    if verdict != "ELIGIBLE":
        raise ValueError(verdict)
    reservation = Reservation(
        scope.work,
        scope.revision,
        step,
        1,
        profile.digest,
        profile.tariff.version,
        required_scopes,
        Cost(profile.maximum, tokens, nodes=1),
        demand.schedule.deadline,
    )
    book.require_dimensions(
        root,
        now,
        frozenset({Unit.USD_NANO, Unit.TOKENS, Unit.INVOCATIONS, Unit.ATTEMPTS, Unit.NODES}),
    )
    if not slots.acquire(demand, now):
        raise ValueError("capacity")
    try:
        return book.allocate(reservation, now, invocation, demand.attempt)
    except ValueError:
        slots.release(demand, confirmed=True)
        raise
