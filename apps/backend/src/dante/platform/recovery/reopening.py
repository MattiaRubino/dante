"""Ordered, revocable opening decisions from a trusted independent host.

This consumes a current, complete attestation. It never issues evidence,
clears an isolated database, or authorizes an individual business command.
"""

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import IntEnum, StrEnum
from uuid import UUID


class Phase(IntEnum):
    CLOSED = 0
    ISOLATED = 1
    PROTECTED = 2
    READABLE = 3
    NATIVE = 4
    RECONCILING = 5
    OPERATIONAL = 6


class Fact(StrEnum):
    EXCLUSIVE = "exclusive"
    COMPATIBLE = "compatible"
    IDENTITY = "identity"
    WITHDRAWALS = "withdrawals"
    SECRETS = "secrets"
    STOP = "stop"
    VERSIONS = "versions"
    PROVENANCE = "provenance"
    COVERAGE = "coverage"
    INVARIANTS = "invariants"
    RECEIPTS = "receipts"
    CONCURRENCY = "concurrency"
    CHANGES = "changes"
    VERIFY_ONLY = "verify_only"
    RESERVED = "reserved"
    CLASSIFIED = "classified"
    LIMITS = "limits"
    DEADLINES = "deadlines"
    CHANNEL = "channel"


REQUIRED = {
    Phase.ISOLATED: frozenset({Fact.EXCLUSIVE, Fact.COMPATIBLE}),
    Phase.PROTECTED: frozenset({Fact.IDENTITY, Fact.WITHDRAWALS, Fact.SECRETS, Fact.STOP}),
    Phase.READABLE: frozenset({Fact.VERSIONS, Fact.PROVENANCE, Fact.COVERAGE}),
    Phase.NATIVE: frozenset({Fact.INVARIANTS, Fact.RECEIPTS, Fact.CONCURRENCY, Fact.CHANGES}),
    Phase.RECONCILING: frozenset({Fact.VERIFY_ONLY, Fact.RESERVED}),
    Phase.OPERATIONAL: frozenset({Fact.CLASSIFIED, Fact.LIMITS, Fact.DEADLINES, Fact.CHANNEL}),
}


@dataclass(frozen=True, slots=True, repr=False)
class Target:
    capability: UUID
    account: UUID
    person: UUID
    history: UUID
    epoch: int
    generation: int
    pool: UUID
    revision: int

    def __post_init__(self) -> None:
        if not all(
            isinstance(x, UUID)
            for x in (self.capability, self.account, self.person, self.history, self.pool)
        ) or any(
            type(n) is not int or n <= 0 for n in (self.epoch, self.generation, self.revision)
        ):
            raise ValueError("invalid_opening_scope")


@dataclass(frozen=True, slots=True, repr=False)
class Decision:
    target: Target
    authority: UUID
    phase: Phase
    proof: UUID
    previous: UUID | None
    observed: datetime
    until: datetime
    verified: frozenset[Fact]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.phase, Phase)
            or self.phase is Phase.CLOSED
            or not isinstance(self.proof, UUID)
            or not isinstance(self.authority, UUID)
            or not isinstance(self.target, Target)
            or (self.previous is not None and not isinstance(self.previous, UUID))
            or not isinstance(self.verified, frozenset)
            or any(not isinstance(fact, Fact) for fact in self.verified)
        ):
            raise ValueError("invalid_opening_evidence")
        for field in ("observed", "until"):
            at = getattr(self, field)
            if not isinstance(at, datetime) or at.utcoffset() is None:
                raise ValueError("invalid_opening_time")
            object.__setattr__(self, field, at.astimezone(UTC))
        if self.until <= self.observed:
            raise ValueError("invalid_opening_time")


@dataclass(frozen=True, slots=True, repr=False)
class Release:
    target: Target
    authority: UUID
    decisions: tuple[Decision, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.target, Target)
            or not isinstance(self.authority, UUID)
            or not isinstance(self.decisions, tuple)
            or len(self.decisions) > len(REQUIRED)
        ):
            raise ValueError("invalid_opening")
        previous = None
        seen: set[UUID] = set()
        for i, d in enumerate(self.decisions, 1):
            if (
                not isinstance(d, Decision)
                or d.target != self.target
                or d.authority != self.authority
                or d.phase.value != i
                or d.proof in seen
                or d.previous != (previous.proof if previous else None)
                or (previous and previous.observed > d.observed)
            ):
                raise ValueError("invalid_opening_chain")
            seen.add(d.proof)
            previous = d

    def phase(self, at: datetime) -> Phase:
        if at.utcoffset() is None:
            raise ValueError("invalid_opening_time")
        now = at.astimezone(UTC)
        allowed = Phase.CLOSED
        for d in self.decisions:
            if not d.observed <= now < d.until or not REQUIRED[d.phase] <= d.verified:
                break
            allowed = d.phase
        return allowed


@dataclass(frozen=True, slots=True, repr=False)
class Dependency:
    target: Target
    required: Phase
    before: Phase

    def __post_init__(self) -> None:
        if not isinstance(self.target, Target) or any(
            not isinstance(p, Phase) or p is Phase.CLOSED for p in (self.required, self.before)
        ):
            raise ValueError("invalid_opening_dependency")


def assess(
    releases: tuple[Release, ...],
    dependencies: dict[Target, tuple[Dependency, ...]],
    at: datetime,
    *,
    separation_proven: bool,
) -> dict[Target, Phase]:
    """A missing dependency inventory blocks a target. Cycles cannot prove
    their own readiness. Without proven separation use the common floor.
    """
    by_target = {r.target: r for r in releases}
    if len(by_target) != len(releases):
        raise ValueError("duplicate_opening")
    dependents: dict[Target, list[Target]] = defaultdict(list)
    targets = set(by_target) | set(dependencies)
    for target, edges in dependencies.items():
        for edge in edges:
            targets.add(edge.target)
            dependents[edge.target].append(target)
    result = dict.fromkeys(targets, Phase.CLOSED)
    remaining = {target: len(dependencies.get(target, ())) for target in targets}
    ready = deque(target for target in targets if not remaining[target])
    while ready:
        target = ready.popleft()
        if target in by_target and target in dependencies:
            allowed = by_target[target].phase(at)
            for edge in dependencies[target]:
                if result[edge.target] < edge.required:
                    allowed = min(allowed, Phase(edge.before.value - 1))
            result[target] = allowed
        for child in dependents[target]:
            remaining[child] -= 1
            if remaining[child] == 0:
                ready.append(child)
    if separation_proven is not True:
        floor = min(result.values(), default=Phase.CLOSED)
        return dict.fromkeys(result, floor)
    return result


@dataclass(frozen=True, slots=True, repr=False)
class Opening:
    """One host snapshot. Each release explicitly declares all its inputs."""

    lanes: tuple[tuple[Release, tuple[Dependency, ...]], ...]
    separation_proven: bool

    def __post_init__(self) -> None:
        if (
            type(self.separation_proven) is not bool
            or not isinstance(self.lanes, tuple)
            or not self.lanes
        ):
            raise ValueError("invalid_opening")
        seen: set[Target] = set()
        for lane in self.lanes:
            if not isinstance(lane, tuple) or len(lane) != 2:
                raise ValueError("invalid_opening")
            release, edges = lane
            if (
                not isinstance(release, Release)
                or release.target in seen
                or not isinstance(edges, tuple)
                or any(not isinstance(e, Dependency) for e in edges)
            ):
                raise ValueError("invalid_opening")
            seen.add(release.target)

    def permits(self, target: Target, authority: UUID, at: datetime, required: Phase) -> bool:
        if not isinstance(required, Phase) or required is Phase.CLOSED:
            return False
        releases = tuple(r for r, _ in self.lanes)
        if not any(r.target == target and r.authority == authority for r in releases):
            return False
        if len(releases) == 1 and not self.lanes[0][1]:
            return releases[0].phase(at) >= required
        status = assess(
            releases,
            {r.target: deps for r, deps in self.lanes},
            at,
            separation_proven=self.separation_proven,
        )
        return status[target] >= required
