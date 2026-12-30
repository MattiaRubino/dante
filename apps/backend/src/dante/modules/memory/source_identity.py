"""One authorized, versioned view of referents. No identity creation or durable merges."""

from collections import deque
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from heapq import nsmallest
from unicodedata import category, normalize
from uuid import UUID

from dante.modules.intelligence.application.estimates import utc
from dante.platform.titles import title_key

from .contributions import Scope


class Kind(StrEnum):
    PERSON = "person"
    MODEL = "model"
    ITEM = "item"
    WORK = "work"
    ACTIVITY = "activity"
    EVENT = "event"
    SESSION = "session"


@dataclass(frozen=True, slots=True, order=True, repr=False)
class Key:
    """The producer supplies an incarnation even when it guarantees permanent IDs."""

    kind: Kind
    producer: UUID
    native: UUID
    incarnation: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.kind, Kind) or not all(
            isinstance(ref, UUID) for ref in (self.producer, self.native, self.incarnation)
        ):
            raise ValueError("unverified reference")


@dataclass(frozen=True, slots=True, repr=False)
class Cut:
    # The revision covers current access, records, accepted edges and supporting evidence.
    scope: Scope
    revision: UUID
    purpose: UUID
    complete: bool

    def __post_init__(self) -> None:
        if (
            type(self.complete) is not bool
            or not isinstance(self.revision, UUID)
            or not isinstance(self.purpose, UUID)
        ):
            raise ValueError("unverified population")


@dataclass(frozen=True, slots=True, repr=False)
class Card:
    cut: Cut
    key: Key
    revision: UUID
    labels: tuple[str, ...]
    # Explicit, directed relationships for this purpose only.
    owner: Key | None = None
    accessible_to: frozenset[Key] = frozenset()
    model: Key | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.revision, UUID)
            or not isinstance(self.labels, tuple)
            or not isinstance(self.accessible_to, frozenset)
            or (self.owner and self.owner.kind is not Kind.PERSON)
            or any(p.kind is not Kind.PERSON for p in self.accessible_to)
            or (
                self.model and (self.model.kind is not Kind.MODEL or self.key.kind is not Kind.ITEM)
            )
        ):
            raise ValueError("incompatible role")


@dataclass(frozen=True, slots=True, repr=False)
class Link:
    cut: Cut
    decision: UUID
    left: Key
    right: Key
    same: bool
    proofs: frozenset[UUID]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.decision, UUID)
            or not isinstance(self.proofs, frozenset)
            or any(not isinstance(proof, UUID) for proof in self.proofs)
        ):
            raise ValueError("invalid proof")


@dataclass(frozen=True, slots=True, repr=False)
class Candidates:
    cut: Cut
    keys: tuple[Key, ...]
    complete: bool


@dataclass(frozen=True, slots=True, repr=False)
class Episode:
    cut: Cut
    originals: frozenset[Key]
    ref: UUID


@dataclass(frozen=True, slots=True, repr=False)
class Selection:
    """A server-verified gesture for one mention. Never an alias."""

    cut: Cut
    mention: UUID
    key: Key
    revision: UUID


def _loose(text: str) -> str:
    return "".join(c for c in normalize("NFD", title_key(text)) if category(c) != "Mn")


class Outcome(StrEnum):
    DIRECT = "direct"
    RECONCILED = "reconciled"
    TURN = "turn"
    AMBIGUOUS = "ambiguous"
    UNKNOWN = "unknown"
    INCOMPATIBLE = "incompatible"


@dataclass(frozen=True, slots=True, repr=False)
class Inquiry:
    """Server-bound subject, intended use and mention. Not a public selector."""

    cut: Cut
    mention: UUID
    role: UUID
    at: datetime
    kinds: frozenset[Kind]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.mention, UUID)
            or not isinstance(self.role, UUID)
            or not isinstance(self.kinds, frozenset)
            or not self.kinds
            or not all(isinstance(k, Kind) for k in self.kinds)
        ):
            raise ValueError("unverified inquiry")
        object.__setattr__(self, "at", utc(self.at))


@dataclass(frozen=True, slots=True, repr=False)
class Eligibility:
    """A positive role attestation from the producer for one validity slice."""

    cut: Cut
    key: Key
    revision: UUID
    person: UUID
    role: UUID
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "start", utc(self.start))
        object.__setattr__(self, "end", utc(self.end))
        if self.start >= self.end or not all(
            isinstance(v, UUID) for v in (self.revision, self.person, self.role)
        ):
            raise ValueError("unverified role")


@dataclass(frozen=True, slots=True, repr=False)
class Match:
    inquiry: Inquiry
    outcome: Outcome
    complete: bool
    target: tuple[Key, UUID] | None = None
    options: tuple[tuple[Key, UUID], ...] = ()
    basis: frozenset[Key] = frozenset()


@dataclass(frozen=True, slots=True, repr=False)
class Choice:
    """The trusted caller retains the offer. A label is never a gesture."""

    offer: Match
    key: Key


class References:
    """Rebuild from the owner's complete accepted decisions, never from display order.

    This is a read projection, not the concurrent writer. An incomplete population
    can supply suggestions only. The owner fences every read by the same purpose
    and generation, including the last read before delivery.
    """

    def __init__(
        self,
        cut: Cut,
        cards: Iterable[Card],
        links: Iterable[Link],
        *,
        evidence: frozenset[UUID],
        current: Callable[[Cut], bool],
        limit: int,
    ) -> None:
        self.cut = cut
        self._current = current
        self._check()
        if type(limit) is not int or limit <= 0:
            raise ValueError("reference budget")
        self._cards: dict[Key, Card] = {}
        for card in cards:
            if card.cut != cut:
                continue
            limit -= 1
            if limit < 0:
                raise ValueError("reference budget")
            if self._cards.setdefault(card.key, card) != card:
                raise ValueError("conflicting record")
        self._edges: dict[Key, set[Key]] = {k: set() for k in self._cards}
        vetoes: list[tuple[Key, Key]] = []
        seen: dict[UUID, Link] = {}
        for link in links:
            if link.cut != cut:
                continue
            limit -= 1
            if limit < 0:
                raise ValueError("reference budget")
            if seen.setdefault(link.decision, link) != link:
                raise ValueError("conflicting decision")
            a, b = link.left, link.right
            if a == b or a.kind != b.kind or type(link.same) is not bool:
                raise ValueError("incompatible reference")
            if not link.proofs or not link.proofs <= evidence:
                # Missing evidence cannot silently remove a separation veto.
                if not link.same:
                    raise ValueError("unverified veto")
                continue
            if not cut.complete or a not in self._cards or b not in self._cards:
                raise ValueError("incomplete component")
            if link.same:
                self._edges[a].add(b)
                self._edges[b].add(a)
            else:
                vetoes.append((a, b))
        self._groups: dict[Key, frozenset[Key]] = {}
        for key in self._cards:
            if key in self._groups:
                continue
            nodes = {key}
            todo = [key]
            while todo:
                for neighbor in self._edges[todo.pop()]:
                    if neighbor not in nodes:
                        nodes.add(neighbor)
                        todo.append(neighbor)
            group = frozenset(nodes)
            for node in group:
                self._groups[node] = group
        if any(self._groups[a] is self._groups[b] for a, b in vetoes):
            raise ValueError("transitive veto")
        self._check()

    def _check(self) -> None:
        if self._current(self.cut) is not True:
            raise PermissionError("reference no longer available")

    def _rank(self, keys: Iterable[Key], label: str, limit: int) -> Candidates:
        if type(limit) is not int or limit <= 0:
            raise ValueError("reference budget")
        exact, loose = title_key(label), _loose(label)

        def ranked() -> Iterator[tuple[int, Key]]:
            for key in keys:
                labels = self._cards[key].labels
                if exact and any(title_key(name) == exact for name in labels):
                    yield 0, key
                elif loose and any(_loose(name) == loose for name in labels):
                    yield 1, key

        ranks = nsmallest(limit + 1, ranked())
        self._check()
        return Candidates(
            self.cut, tuple(k for _, k in ranks[:limit]), self.cut.complete and len(ranks) <= limit
        )

    def candidates(self, kind: Kind, label: str, *, limit: int) -> Candidates:
        self._check()
        return self._rank((key for key in self._cards if key.kind is kind), label, limit)

    def resolve(
        self,
        request: Inquiry,
        grants: tuple[Eligibility, ...],
        *,
        limit: int,
        direct: frozenset[Key] = frozenset(),
        label: str = "",
        choice: Choice | None = None,
    ) -> Match:
        """Filter before matching. Never traverse a denied intermediary or fall back from an ID."""
        self._check()
        if request.cut != self.cut:
            raise PermissionError("reference no longer available")
        if type(limit) is not int or limit <= 0:
            raise ValueError("reference budget")
        allowed = {
            g.key
            for g in grants
            if g.cut == self.cut
            and g.person == self.cut.scope.person
            and g.role == request.role
            and g.key.kind in request.kinds
            and g.start <= request.at < g.end
            and g.key in self._cards
            and self._cards[g.key].revision == g.revision
        }

        def finish(result: Match) -> Match:
            self._check()
            return result

        unknown = Match(request, Outcome.UNKNOWN, self.cut.complete)
        if direct:
            if not self.cut.complete or choice or not direct <= allowed:
                return finish(unknown)
            # Check only accepted paths inside the authorized subgraph.
            first = min(direct)
            seen = {first}
            todo = [first]
            remaining = set(direct)
            remaining.remove(first)
            while todo and remaining:
                for peer in self._edges[todo.pop()]:
                    if peer in allowed and peer not in seen:
                        seen.add(peer)
                        remaining.discard(peer)
                        todo.append(peer)
            if remaining:
                return finish(Match(request, Outcome.INCOMPATIBLE, True))
            if len(direct) > 1:
                return finish(Match(request, Outcome.RECONCILED, True, basis=direct))
            return finish(
                Match(
                    request,
                    Outcome.DIRECT,
                    True,
                    (first, self._cards[first].revision),
                    basis=direct,
                )
            )
        ranked = self._rank(allowed, label, limit)
        if not ranked.keys:
            return finish(unknown)
        options = tuple((key, self._cards[key].revision) for key in ranked.keys)
        offer = Match(request, Outcome.AMBIGUOUS, ranked.complete, options=options)
        if choice is None:
            return finish(offer)
        if not offer.complete or choice.offer != offer or choice.key not in ranked.keys:
            return finish(unknown)
        return finish(
            Match(
                request,
                Outcome.TURN,
                True,
                (choice.key, self._cards[choice.key].revision),
                basis=frozenset({choice.key}),
            )
        )

    def selected(self, mention: UUID, gesture: Selection) -> Key | None:
        self._check()
        if gesture.cut != self.cut or gesture.mention != mention:
            return None
        card = self._cards.get(gesture.key)
        if (
            card is None
            or card.revision != gesture.revision
            or not self.bind(frozenset({gesture.key}))
        ):
            return None
        return gesture.key

    def bind(self, original: frozenset[Key]) -> frozenset[Key] | None:
        """A joint-view attribution survives only while every possible original agrees."""
        self._check()
        if not self.cut.complete or not original:
            return None
        group = self._groups.get(next(iter(original)))
        resolved = group if group and original <= group else None
        self._check()
        return resolved

    def episode_count(self, target: Key, records: Iterable[Episode], *, limit: int) -> int | None:
        """A duplicated view has the same episode. Unresolved attribution withholds the total."""
        group = self.bind(frozenset({target}))
        if group is None:
            return None
        episodes: set[UUID] = set()
        elsewhere: set[UUID] = set()
        if type(limit) is not int or limit <= 0:
            raise ValueError("reference budget")
        for record in records:
            if record.cut != self.cut:
                if record.cut.scope == self.cut.scope and record.cut.purpose == self.cut.purpose:
                    return None
                continue
            originals, episode = record.originals, record.ref
            limit -= 1
            if limit < 0:
                raise ValueError("reference budget")
            if (
                not originals
                or not isinstance(episode, UUID)
                or not originals <= self._cards.keys()
            ):
                return None
            # Copies can arrive as separate rows with different native targets.
            # Once their component splits, a single episode cannot count on
            # both sides. A conflict outside the requested group is irrelevant.
            if group.isdisjoint(originals):
                if episode in episodes:
                    return None
                elsewhere.add(episode)
            elif episode in elsewhere or not originals <= group:
                return None
            else:
                episodes.add(episode)
        self._check()
        return len(episodes)

    def holdings(self, person: Key, *, ownership: bool) -> tuple[Key, ...]:
        """Ownership and access never imply one another or transfer to a model."""
        if person.kind is not Kind.PERSON or not (people := self.bind(frozenset({person}))):
            return ()
        result = tuple(
            sorted(
                key
                for key, c in self._cards.items()
                if key.kind is Kind.ITEM
                and (c.owner in people if ownership else not people.isdisjoint(c.accessible_to))
            )
        )
        self._check()
        return result

    def path(self, left: Key, right: Key) -> tuple[Key, ...]:
        """Minimal surviving explanation after removal. Never invent or delete an edge."""
        if not self.bind(frozenset({left, right})):
            return ()
        queue = deque([left])
        parents: dict[Key, Key] = {left: left}
        while queue:
            node = queue.popleft()
            if node == right:
                answer = [node]
                while answer[-1] != left:
                    answer.append(parents[answer[-1]])
                self._check()
                return tuple(reversed(answer))
            for peer in sorted(self._edges[node]):
                if peer not in parents:
                    parents[peer] = node
                    queue.append(peer)
        return ()
