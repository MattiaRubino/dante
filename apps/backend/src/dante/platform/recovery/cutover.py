"""Independent isolation evidence for replacement of a primary.

The operator owns the inventory and serializes changes to the fences. Read
the current acknowledgements from that authority, never from the replica.
A positive decision alone does not establish continuity or authorize traffic.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from .reopening import Opening, Phase, Target


class Promotion(StrEnum):
    BLOCKED = "blocked"
    UNCERTAIN = "uncertain"
    CONTAIN = "contain"
    ISOLATED = "isolated"


class Boundary(StrEnum):
    SOURCE_WRITES = "source_writes"
    REPLICA_ACCESS = "replica_access"
    EGRESS = "egress"


@dataclass(frozen=True, slots=True, repr=False)
class Barrier:
    """One independently enforced gate, including already connected clients."""

    boundary: Boundary
    endpoint: UUID
    issuer: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.boundary, Boundary) or not all(
            isinstance(ref, UUID) and ref.int for ref in (self.endpoint, self.issuer)
        ):
            raise ValueError("invalid_barrier")


@dataclass(frozen=True, slots=True, repr=False)
class Transition:
    incident: UUID
    operator: UUID
    predecessor: Target
    successor: Target
    isolation_proof: UUID

    def __post_init__(self) -> None:
        old, new = self.predecessor, self.successor
        if (
            not all(
                isinstance(ref, UUID) and ref.int
                for ref in (self.incident, self.operator, self.isolation_proof)
            )
            or not isinstance(old, Target)
            or not isinstance(new, Target)
            or old.scope != new.scope
            or old.generation >= new.generation
            or old.epoch > new.epoch
            or (old.history != new.history and old.epoch == new.epoch)
        ):
            raise ValueError("invalid_primary_transition")


@dataclass(frozen=True, slots=True, repr=False)
class Exclusion:
    """One trusted observation. A denied reconnect alone is insufficient."""

    transition: Transition
    barrier: Barrier
    observed: datetime
    until: datetime
    admission_blocked: bool
    sessions_fenced: bool

    def __post_init__(self) -> None:
        if (
            not isinstance(self.transition, Transition)
            or not isinstance(self.barrier, Barrier)
            or type(self.admission_blocked) is not bool
            or type(self.sessions_fenced) is not bool
        ):
            raise ValueError("invalid_exclusion")
        for field in ("observed", "until"):
            value = getattr(self, field)
            if not isinstance(value, datetime) or value.utcoffset() is None:
                raise ValueError("invalid_exclusion_time")
            object.__setattr__(self, field, value.astimezone(UTC))
        if self.observed >= self.until:
            raise ValueError("invalid_exclusion_time")


@dataclass(frozen=True, slots=True, repr=False)
class Cutover:
    """Expected perimeter fixed outside the replay before collecting observations."""

    transition: Transition
    required: frozenset[Barrier]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.transition, Transition)
            or not isinstance(self.required, frozenset)
            or any(not isinstance(point, Barrier) for point in self.required)
            or {point.boundary for point in self.required} != set(Boundary)
            or len({(point.boundary, point.endpoint) for point in self.required})
            != len(self.required)
        ):
            raise ValueError("invalid_barrier_inventory")

    def permits(
        self,
        candidate: Target,
        opening: Opening,
        current: tuple[Exclusion, ...] | None,
        at: datetime,
        required: Phase,
    ) -> bool:
        """Check again after every wait. Losing the host snapshot revokes admission."""
        if (
            not isinstance(candidate, Target)
            or candidate != self.transition.successor
            or not isinstance(opening, Opening)
            or not isinstance(current, tuple)
            or len(current) != len(self.required)
            or not isinstance(at, datetime)
            or at.utcoffset() is None
        ):
            return False
        now = at.astimezone(UTC)
        transfer = self.transition
        seen: set[Barrier] = set()
        for proof in current:
            if (
                not isinstance(proof, Exclusion)
                or proof.transition != transfer
                or proof.barrier not in self.required
                or proof.barrier in seen
                or not proof.admission_blocked
                or not proof.sessions_fenced
                or not proof.observed <= now < proof.until
            ):
                return False
            seen.add(proof.barrier)

        target = transfer.successor
        release = next((lane for lane, _ in opening.lanes if lane.target == target), None)
        if not release or not release.decisions:
            return False
        first = release.decisions[0]
        return (
            first.proof == transfer.isolation_proof
            and all(proof.observed <= first.observed for proof in current)
            and opening.permits(target, transfer.operator, now, required)
        )

    async def promote(
        self,
        current: Callable[[], tuple[Opening, tuple[Exclusion, ...]] | None],
        clock: Callable[[], datetime],
        execute: Callable[[Transition], Awaitable[Transition | None]],
    ) -> Promotion:
        """One host-serialized attempt. Never retry a lost reply.

        The operator must pin the physical server and serialize the operation
        against the same transition. Its acknowledgement follows observation
        of the isolated server leaving recovery, not just command submission.
        """
        try:
            initial = current()
        except OSError:
            return Promotion.BLOCKED
        started = clock()
        if initial is None or not self.permits(
            self.transition.successor, *initial, started, Phase.ISOLATED
        ):
            return Promotion.BLOCKED
        try:
            observed = await execute(self.transition)
        except OSError:
            return Promotion.UNCERTAIN
        if observed != self.transition:
            return Promotion.UNCERTAIN
        try:
            latest = current()
        except OSError:
            return Promotion.CONTAIN
        finished = clock()
        if (
            latest is None
            or not self.permits(self.transition.successor, *latest, finished, Phase.ISOLATED)
            or finished.astimezone(UTC) < started.astimezone(UTC)
        ):
            return Promotion.CONTAIN
        return Promotion.ISOLATED
