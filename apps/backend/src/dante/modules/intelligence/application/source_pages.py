"""Bounded read-only synchronization. No credentials, writes, or enabled remote routes."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from dante.modules.intelligence.contracts.context import InformationGuarantee as Guarantee

from .context_composition import AcquisitionBudget
from .evidence import Fact, Gap, Need, Reading, SourceSlice


class Origin(StrEnum):
    INDEPENDENT = "independent"
    ECHO = "echo"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Interpretation:
    """Owner-attested versions for interpreted data. Native facts use neither."""

    definition: UUID
    parser: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.definition, UUID) or not isinstance(self.parser, UUID):
            raise ValueError("missing interpretation revision")


@dataclass(frozen=True, slots=True)
class Scope:
    need: Need
    connection: UUID
    collection: UUID
    generation: int
    policy: int
    snapshot: bytes = field(repr=False)
    filters: tuple[str, ...] = ()
    order: str = "stable_id"
    guarantee: Guarantee = Guarantee.BOUNDED_COMPLETE
    count: bool = False
    interpretation: Interpretation | None = None
    edition: UUID | None = None

    def valid(self) -> bool:
        return (
            isinstance(self.need, Need)
            and isinstance(self.connection, UUID)
            and isinstance(self.filters, tuple)
            and all(isinstance(value, str) and value.strip() for value in self.filters)
            and isinstance(self.order, str)
            and bool(self.order.strip())
            and isinstance(self.collection, UUID)
            and self.collection in self.need.sources
            and self.need.accepts(self.collection, self.edition)
            and type(self.generation) is int
            and self.generation > 0
            and type(self.policy) is int
            and self.policy > 0
            and isinstance(self.snapshot, bytes)
            and bool(self.snapshot)
            and type(self.count) is bool
            and isinstance(self.guarantee, Guarantee)
            and (self.interpretation is None or isinstance(self.interpretation, Interpretation))
        )

    def acquisition_key(self) -> tuple[object, ...]:
        """Stable within one acquisition budget. Never a cache or an access grant."""
        need = self.need
        adoption = need.adoption(self.collection)
        # Reordering the same page or rotating a grant supplies no new proof.
        # The collection, snapshot and cursor are bound separately by reserve.
        return (
            need.owner,
            need.subject,
            need.purpose,
            need.predicate,
            need.at,
            need.known,
            self.filters,
            self.interpretation,
            self.edition,
            adoption.required if adoption else None,
        )

    def matches(self, other: Scope | None) -> bool:
        # Dataclass equality alone aliases True to 1 and enum values to raw strings.
        return isinstance(other, Scope) and other.valid() and other == self


@dataclass(frozen=True, slots=True)
class Change:
    fact: Fact
    origin: Origin
    revision: int
    withdrawn: bool = False
    interpretation: Interpretation | None = None


@dataclass(frozen=True, slots=True)
class Page:
    scope: Scope
    cursor: str | None = field(repr=False)
    more: str | None = field(repr=False)
    changes: tuple[Change, ...] = field(repr=False)
    partial: bool = False


@dataclass(frozen=True, slots=True)
class Snapshot:
    reading: Reading
    independent: frozenset[UUID]


def _valid_change(value: object) -> bool:
    return isinstance(value, Change) and isinstance(value.fact, Fact)


def scan(
    scope: Scope,
    fetch: Callable[[str | None], Page | None],
    current: Callable[[], Scope | None],
    *,
    max_pages: int,
    max_changes: int,
    budget: AcquisitionBudget | None = None,
) -> Snapshot:
    """Stage a single source. Publish only after terminal page and live validation.

    A token alone is never authorization. Changes retain their own origin even
    when a page mixes our echo, an independent edit and unattributed data.
    """

    def blocked(reason: Gap) -> Snapshot:
        source = SourceSlice(
            scope.collection,
            b"",
            scope.guarantee,
            Guarantee.BEST_EFFORT,
            False,
            frozenset({reason}),
            edition=scope.edition,
        )
        return Snapshot(Reading(scope.need, source, ()), frozenset())

    def recheck() -> Gap | None:
        try:
            return None if scope.matches(current()) else Gap.STALE
        except TimeoutError, ConnectionError:
            return Gap.UNAVAILABLE

    if not scope.valid():
        return blocked(Gap.UNAVAILABLE)
    if (
        type(max_pages) is not int
        or type(max_changes) is not int
        or max_pages < 1
        or max_changes < 0
    ):
        return blocked(Gap.BUDGET)
    question = scope.acquisition_key()
    visited: set[str | None] = set()
    cursor = None
    staged: dict[UUID, Change] = {}
    # A newer version must not mask two different deliveries of an older one.
    # This map lives only for the scan and is bounded by the same change budget.
    seen: dict[tuple[UUID, int], Change] = {}
    remaining = max_changes
    for _ in range(max_pages):
        if reason := recheck():
            return blocked(reason)
        if cursor in visited:
            return blocked(Gap.CYCLE)
        # Reserve the full bounded result once and a page on each read.
        # Sibling readers cannot spend the same headroom while I/O is pending.
        if budget and not budget.reserve(
            question,
            scope.collection,
            scope.snapshot,
            cursor,
            items=max_changes if cursor is None else 0,
            now=datetime.now(UTC),
        ):
            return blocked(Gap.BUDGET)
        visited.add(cursor)
        try:
            page = fetch(cursor)
        except TimeoutError, ConnectionError:
            return blocked(Gap.UNAVAILABLE)
        if budget and not budget.live(datetime.now(UTC)):
            return blocked(Gap.BUDGET)
        if (
            not isinstance(page, Page)
            or page.partial is not False
            or not isinstance(page.changes, tuple)
        ):
            return blocked(Gap.INCOMPLETE)
        if not scope.matches(page.scope) or page.cursor != cursor:
            return blocked(Gap.STALE)
        remaining -= len(page.changes)
        if remaining < 0:
            return blocked(Gap.BUDGET)
        for item in page.changes:
            if not _valid_change(item):
                return blocked(Gap.INCOMPLETE)
            ref = item.fact.ref
            previous = staged.get(ref)
            if item.interpretation != scope.interpretation:
                return blocked(Gap.STALE)
            if (
                type(item.revision) is not int
                or item.revision < 1
                or type(item.withdrawn) is not bool
                or not isinstance(item.origin, Origin)
                or seen.setdefault((ref, item.revision), item) != item
            ):
                return blocked(Gap.CONFLICT)
            if previous is None or item.revision > previous.revision:
                staged[ref] = item
        cursor = page.more
        if cursor is None:
            if reason := recheck():
                return blocked(reason)
            live = [item for item in staged.values() if not item.withdrawn]
            source = SourceSlice(
                scope.collection,
                scope.snapshot,
                scope.guarantee,
                scope.guarantee,
                True,
                allow_count=scope.count,
                edition=scope.edition,
            )
            reading = Reading(scope.need, source, tuple(item.fact for item in live))
            adoption = scope.need.adoption(scope.collection)
            if adoption and not reading.covers_adoption(adoption):
                return blocked(Gap.CHALLENGE)
            independent = frozenset(
                item.fact.root for item in live if item.origin == Origin.INDEPENDENT
            )
            if budget and not budget.live(datetime.now(UTC)):
                return blocked(Gap.BUDGET)
            return Snapshot(reading, independent)
        if not isinstance(cursor, str) or not cursor.strip():
            return blocked(Gap.INCOMPLETE)
    return blocked(Gap.BUDGET)
