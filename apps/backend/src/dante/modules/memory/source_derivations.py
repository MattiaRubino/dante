"""K06/K21/K22: read-only projection of an owner-certified dependency cut."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import Enum
from uuid import UUID

from dante.modules.intelligence.application.automation import Cause
from dante.modules.intelligence.application.interpretation import Candidate
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.turn_graph import Intake, Mode

from .dependencies import dependencies
from .source_identity import Cut


class Role(Enum):
    ORIGINAL = "original"
    LINK = "link"
    DERIVED = "derived"


@dataclass(frozen=True, slots=True, repr=False)
class Ref:
    record: UUID
    version: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.record, UUID) or not isinstance(self.version, UUID):
            raise ValueError("invalid reference")


@dataclass(frozen=True, slots=True, repr=False)
class Observation:
    """Owner-attested independent opportunity and dimension, never a delivery ID."""

    episode: UUID
    slot: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.episode, UUID) or not isinstance(self.slot, UUID):
            raise ValueError("unverified occurrence")


@dataclass(frozen=True, slots=True, repr=False)
class LocalMeaning:
    """An opaque, versioned meaning in one producer's namespace."""

    family: UUID
    revision: UUID
    native: UUID

    def __post_init__(self) -> None:
        if not all(isinstance(k, UUID) for k in (self.family, self.revision, self.native)):
            raise ValueError("unverified local meaning")


# The owner certifies exact equivalence in the current cut. An absent,
# ambiguous or unqualified correspondence has no canonical ID.
Resolver = Callable[[Cut, UUID, LocalMeaning], UUID | None]


@dataclass(frozen=True, slots=True, repr=False)
class Entry:
    cut: Cut
    producer: UUID
    ref: Ref
    role: Role
    requires: frozenset[Ref] = frozenset()
    # Semantic IDs are resolved by the owner, never labels, index or model IDs.
    inference: UUID | LocalMeaning | None = None
    observation: Observation | None = None

    def __post_init__(self) -> None:
        if (
            (
                self.inference is not None
                and (
                    not isinstance(self.inference, (UUID, LocalMeaning))
                    or self.role is not Role.DERIVED
                )
            )
            or (
                self.observation is not None
                and (
                    self.role is not Role.ORIGINAL or not isinstance(self.observation, Observation)
                )
            )
            or not isinstance(self.role, Role)
            or not isinstance(self.producer, UUID)
            or not isinstance(self.requires, frozenset)
            or not isinstance(self.ref, Ref)
            or not all(isinstance(dep, Ref) for dep in self.requires)
            or (self.role is Role.ORIGINAL) != (not self.requires)
            or (self.role is Role.LINK and len(self.requires) != 1)
        ):
            raise ValueError("invalid dependency")


@dataclass(frozen=True, slots=True, repr=False)
class Removal:
    """Different native commands. Dropping projections does not delete their inputs."""

    cut: Cut
    producer: UUID
    originals: frozenset[Ref]
    unlink: frozenset[Ref]
    discard: frozenset[Ref]


@dataclass(frozen=True, slots=True, repr=False)
class EvidenceSummary:
    """Request-local projection. Neither a source record nor permission to start work."""

    roots: frozenset[Ref]
    observations: frozenset[Observation]

    @property
    def cause(self) -> Cause:
        return Cause.DERIVED if self.roots else Cause.UNKNOWN


class Lineage:
    def __init__(
        self,
        cut: Cut,
        entries: Iterable[Entry],
        *,
        current: Callable[[Cut], bool],
        limit: int,
        refused: Callable[[Cut, UUID], bool] | None = None,
        resolve: Resolver | None = None,
    ) -> None:
        self.cut = cut
        self._current = current
        self._refused = refused
        self._resolve = resolve
        self._bindings: dict[tuple[UUID, LocalMeaning], UUID] = {}
        self._permissions: frozenset[UUID] = frozenset()
        self.ensure_current()
        if type(limit) is not int or limit < 1:
            raise ValueError("lineage budget")
        self._rows: dict[Ref, Entry] = {}
        versions: dict[UUID, UUID] = {}
        for entry in entries:
            limit -= 1 + len(entry.requires)
            if limit < 0:
                raise ValueError("lineage budget")
            if entry.cut != cut:
                raise PermissionError("foreign source")
            ref = entry.ref
            if (
                versions.setdefault(ref.record, ref.version) != ref.version
                or self._rows.setdefault(ref, entry) != entry
            ):
                raise ValueError("conflicting source")
        live: set[Ref] = set()
        decisions: dict[UUID, bool] = {}
        resolved: dict[tuple[UUID, LocalMeaning], UUID | None] = {}
        for ref in dependencies({k: r.requires for k, r in self._rows.items()}):
            row = self._rows[ref]
            if not row.requires <= live:
                continue
            semantic = row.inference
            if isinstance(semantic, LocalMeaning):
                if resolve is None or refused is None:
                    continue
                key = (row.producer, semantic)
                if key not in resolved:
                    resolved[key] = resolve(cut, *key)
                semantic = resolved[key]
                if not isinstance(semantic, UUID):
                    continue
            if semantic is not None:
                if semantic not in decisions:
                    decisions[semantic] = refused is not None and refused(cut, semantic) is False
                if not decisions[semantic]:
                    continue
                if isinstance(row.inference, LocalMeaning):
                    self._bindings[row.producer, row.inference] = semantic
            live.add(ref)
        self._live = frozenset(live)
        self._permissions = frozenset(key for key, allowed in decisions.items() if allowed)
        self.ensure_current()

    def ensure_current(self) -> None:
        # A semantic refusal can change independently of the source version.
        # Rebuild a stale view rather than silently retaining any of its descendants.
        if not self.cut.complete or self._current(self.cut) is not True:
            raise PermissionError("stale lineage")
        if self._resolve is not None and any(
            self._resolve(self.cut, *key) != canonical for key, canonical in self._bindings.items()
        ):
            raise PermissionError("stale meaning")
        if self._refused is not None and any(
            self._refused(self.cut, key) is not False for key in self._permissions
        ):
            raise PermissionError("stale inference")

    def admits(self, ref: Ref) -> bool:
        """Recheck permissions before looking up the precomputed dependency closure."""
        self.ensure_current()
        return ref in self._live

    def admitted(self, refs: Iterable[Ref]) -> frozenset[Ref]:
        """One permission pass per boundary, independent of the number of copies."""
        self.ensure_current()
        live = frozenset(ref for ref in refs if ref in self._live)
        self.ensure_current()
        return live

    def roots(self, ref: Ref) -> frozenset[Ref]:
        """A missing or revised prerequisite invalidates the entire dependent chain."""
        self.ensure_current()
        if ref not in self._live:
            return frozenset()
        return self._roots([ref])

    def _roots(self, pending: list[Ref]) -> frozenset[Ref]:
        visited: set[Ref] = set()
        result: set[Ref] = set()
        while pending:
            node = pending.pop()
            if node in visited:
                continue
            visited.add(node)
            row = self._rows[node]
            if row.role is Role.ORIGINAL:
                result.add(node)
            else:
                pending.extend(row.requires)
        self.ensure_current()
        return frozenset(result)

    def _supported(self, alternatives: tuple[tuple[Ref, frozenset[Ref]], ...]) -> frozenset[Ref]:
        """Resolve the union once. A shared subtree does not cost one traversal per copy."""
        self.ensure_current()
        pending = {
            source
            for source, necessary in alternatives
            if source in self._live and necessary <= self._live
        }
        return self._roots(list(pending))

    def supports(self, alternatives: tuple[tuple[Ref, frozenset[Ref]], ...]) -> frozenset[UUID]:
        return frozenset(r.record for r in self._supported(alternatives))

    def summarize(self, alternatives: tuple[tuple[Ref, frozenset[Ref]], ...]) -> EvidenceSummary:
        """Resolve indexed copies to their current roots and count only attested slots."""
        roots = self._supported(alternatives)
        observations = frozenset(
            obs for r in roots if (obs := self._rows[r].observation) is not None
        )
        self.ensure_current()
        return EvidenceSummary(roots, observations)

    def observations(
        self, alternatives: tuple[tuple[Ref, frozenset[Ref]], ...]
    ) -> frozenset[Observation]:
        return self.summarize(alternatives).observations

    def feedback(self, ref: Ref) -> Cause:
        """A read cannot mint a new user gesture, including a rendering of an original."""
        self.ensure_current()
        return Cause.DERIVED if ref in self._live else Cause.UNKNOWN

    def removal(self, producer: UUID, *, link: Ref | None = None) -> Removal:
        self.ensure_current()
        if link is not None:
            row = self._rows.get(link)
            if row is None or row.producer != producer or row.role is not Role.LINK:
                raise PermissionError("foreign link")
            return Removal(self.cut, producer, frozenset(), frozenset({link}), frozenset())
        owned = {kind: set[Ref]() for kind in Role}
        for row in self._rows.values():
            if row.producer == producer:
                owned[row.role].add(row.ref)
        self.ensure_current()
        return Removal(
            self.cut,
            producer,
            *(frozenset(owned[k]) for k in (Role.ORIGINAL, Role.LINK, Role.DERIVED)),
        )


@dataclass(frozen=True, slots=True, repr=False)
class Refusal:
    """A verified semantic decision. Independent of chat, model, text or index."""

    account: UUID
    person: UUID
    semantic: UUID

    def applies(self, cut: Cut, semantic: UUID) -> bool:
        return (self.account, self.person, self.semantic) == (
            cut.scope.account,
            cut.scope.person,
            semantic,
        )


def reject(
    cut: Cut,
    proposal: Entry,
    reply: Candidate,
    *,
    current: Callable[[Cut, Ref, UUID, Intake], bool],
    resolve: Resolver | None = None,
) -> Refusal:
    """The owner verifies the displayed proposal and explicit gesture, not a generic 'no'."""
    turn = reply.intake
    semantic = proposal.inference
    if (
        proposal.cut != cut
        or not cut.complete
        or semantic is None
        or turn.owner != cut.scope.account
        or reply.profile != Profile.MEMORY
        or len(reply.claims) != 1
        or reply.relations
        or reply.claims[0][1:] != ("control", "restrict")
        or not reply.anchors
        or any(a.scope != reply.claims[0][0] for a in reply.anchors)
        or not any(a.role == "directive" for a in reply.anchors)
        or any(s.mode is not Mode.DIRECT or s.revision != turn.revision for s in turn.segments)
    ):
        raise PermissionError("unverified refusal")
    if isinstance(semantic, LocalMeaning):
        semantic = resolve(cut, proposal.producer, semantic) if resolve is not None else None
    if not isinstance(semantic, UUID) or current(cut, proposal.ref, semantic, turn) is not True:
        raise PermissionError("unverified refusal")
    return Refusal(turn.owner, cut.scope.person, semantic)
