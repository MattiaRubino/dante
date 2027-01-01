"""Read-only C26 rehearsal. Compare independent, trusted snapshots, never authorize deployment."""

import argparse
import json
import sys
import time
from graphlib import TopologicalSorter
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from dante.modules.intelligence.contracts.bounded_json import Bounds, decode

LIMITS = Bounds(1_048_576, 12, 65536, 19)
Ref = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Position = Annotated[int, Field(gt=0)]
FAMILIES = frozenset(
    {
        "producers",
        "consumers",
        "active",
        "suspended",
        "errors",
        "uncertain",
        "claims",
        "mandates",
        "dormant_clients",
        "callbacks",
        "copies",
        "recovery",
    }
)


class Record(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, hide_input_in_errors=True)


class Cut(Record):
    owner: Ref
    release: Ref
    generation: Position
    frontier: Position
    observed_at: Position
    expires_at: Position
    previous_reader: Position


class Dependency(Record):
    identity: Ref
    minimum_reader: Position


class Outcome(Dependency):
    state: Literal["pending", "drained", "transferred", "isolated", "denied"]
    proof: Ref | None = None
    target: Ref | None = None
    reader: Position | None = None
    recovery: Ref | None = None

    def settled(self) -> bool:
        if self.proof is None or self.state == "pending":
            return False
        if self.state == "transferred":
            return (
                self.target is not None
                and self.target != self.identity
                and self.reader is not None
                and self.reader >= self.minimum_reader
            )
        if self.target is not None:
            return False
        if self.state == "isolated":
            return (
                self.reader is not None
                and self.reader >= self.minimum_reader
                and self.recovery is not None
            )
        return self.reader is None and (self.state == "drained" or self.recovery is not None)


class Snapshot(Record):
    cut: Cut
    first_incompatible_write: Position | None


class Link(Record):
    # Every version of a producer and reader has a distinct identity.
    producer: Ref
    consumer: Ref
    contract: Ref


class Compatibility(Link):
    proof: Ref
    meaning_preserved: bool
    conditions_preserved: bool
    cardinality_preserved: bool
    round_trip_preserved: bool


class Commitment(Record):
    family: Literal["active", "suspended", "errors", "uncertain", "claims"]
    identity: Ref
    phase: Literal["draft", "presented", "confirmed", "possible", "follow_up", "closed"]
    binding: Ref
    receipt_partition: Ref | None = None


class Continuation(Commitment):
    proof: Ref
    action: Literal[
        "recompute", "recheck", "resume", "suspend", "reconcile", "follow_up_only", "history"
    ]


ALLOWED = {
    "draft": {"recompute", "suspend"},
    "presented": {"recheck", "suspend"},
    "confirmed": {"resume", "suspend"},
    "possible": {"reconcile"},
    "follow_up": {"follow_up_only", "suspend"},
    "closed": {"history"},
}


class Interface(Record):
    """One reachable format and trust scope, independent of the tested links."""

    contract: Ref
    producers: list[Ref] = Field(min_length=1)
    consumers: list[Ref] = Field(min_length=1)


class Partition(Record):
    partition: Ref
    manifest: Ref
    pending_digest: Ref | None = None
    count: Annotated[int, Field(ge=0)]
    minimum_reader: Position


class Readback(Partition):
    verified_at: Position
    proof: Ref


class Inventory(Snapshot):
    interfaces: list[Interface] = Field(default_factory=list)
    partitions: list[Partition] = Field(default_factory=list)
    expected: dict[str, list[Dependency]]
    links: list[Link] = Field(default_factory=list)
    commitments: list[Commitment] = Field(default_factory=list)


class Evidence(Snapshot):
    partitions: list[Readback] = Field(default_factory=list)
    actual: dict[str, list[Outcome]]
    compatibility: list[Compatibility] = Field(default_factory=list)
    continuations: list[Continuation] = Field(default_factory=list)
    actions_fenced: Position | None
    writers_drained: Position | None
    credentials_retired: Position | None
    destinations_closed: Position | None
    previous_constraints_preserved: bool
    recovery_proof: Ref | None


def _index(
    groups: dict[str, list[Dependency]] | dict[str, list[Outcome]],
) -> dict[tuple[str, str], int]:
    if groups.keys() != FAMILIES:
        raise ValueError("coverage")
    index: dict[tuple[str, str], int] = {}
    for family, rows in groups.items():
        for row in rows:
            key = family, row.identity
            if key in index:
                raise ValueError("duplicate")
            index[key] = row.minimum_reader
    return index


def _transfers(rows: list[Outcome]) -> bool:
    """A transfer must have an exit. Carry the highest required reader through joins."""
    order: TopologicalSorter[str] = TopologicalSorter()
    index = {row.identity: row for row in rows}
    required = {key: row.minimum_reader for key, row in index.items()}
    for row in rows:
        if row.state == "transferred" and row.target in index:
            order.add(row.target, row.identity)
    # A cycle raises CycleError (ValueError), handled by the review boundary.
    for key in order.static_order():
        current = index[key]
        if current.reader is not None and current.reader < required[key]:
            return False
        if current.state == "transferred" and current.target in required:
            target = current.target
            required[target] = max(required[target], required[key])
    return True


class PendingDigest:
    """Ordered projection of open notices only. Includes the explicit empty case."""

    def __init__(self, partition: str) -> None:
        self._digest = sha256(b"pending-notices/v1\0" + bytes.fromhex(partition))
        self.count = 0

    def add(self, identity: str, binding: str, minimum_reader: int) -> None:
        self._digest.update(bytes.fromhex(identity))
        self._digest.update(bytes.fromhex(binding))
        self._digest.update(f"{minimum_reader}\n".encode("ascii"))
        self.count += 1

    def value(self) -> str:
        return self._digest.hexdigest()


def _pending(baseline: Inventory, live: Evidence, receipts: bool) -> bool:
    """Bind the owner inventory to each independently collected PostgreSQL projection."""
    partitions = {p.partition: p for p in baseline.partitions if p.pending_digest is not None}
    if receipts and len(partitions) != len(baseline.partitions):
        return False
    digests = {key: PendingDigest(key) for key in partitions}
    outcomes = {r.identity: r for r in live.actual["active"]}
    actions = {r.identity: r.action for r in live.continuations if r.family == "active"}
    # Only the original order in each source partition matters. The destination
    # can list its observations in a different order.
    for work in baseline.commitments:
        ref = work.receipt_partition
        if ref is None:
            if receipts and work.phase == "follow_up":
                return False
            continue
        if ref not in partitions or work.phase != "follow_up" or work.family != "active":
            return False
        row = outcomes[work.identity]
        if row.minimum_reader > partitions[ref].minimum_reader:
            return False
        # The receipt is still pending at the cut. Draining the original write
        # is not evidence that the separate publication has been discharged.
        if actions[work.identity] == "follow_up_only":
            if row.state != "transferred" or row.target in outcomes:
                return False
        elif row.state not in {"isolated", "denied"}:
            return False
        digests[ref].add(row.identity, work.binding, row.minimum_reader)
    return all(
        digests[key].count <= part.count and digests[key].value() == part.pending_digest
        for key, part in partitions.items()
    )


def _cutover(baseline: Inventory, live: Evidence, receipts: bool) -> bool:
    """Verify coverage without expanding the Cartesian product of endpoints."""
    if not baseline.interfaces or not baseline.partitions or live.writers_drained is None:
        return False
    formats: dict[str, tuple[set[str], set[str]]] = {}
    total = 0
    for interface in baseline.interfaces:
        writers, readers = set(interface.producers), set(interface.consumers)
        if (
            interface.contract in formats
            or len(writers) != len(interface.producers)
            or len(readers) != len(interface.consumers)
        ):
            return False
        formats[interface.contract] = writers, readers
        total += len(writers) * len(readers)
    # _continuity checked uniqueness of links, endpoint inventory and each proof.
    if len(baseline.links) != total:
        return False
    for edge in baseline.links:
        endpoints = formats.get(edge.contract)
        if not endpoints or edge.producer not in endpoints[0] or edge.consumer not in endpoints[1]:
            return False

    original = {entry.partition: entry for entry in baseline.partitions}
    if len(original) != len(baseline.partitions):
        return False
    for readback in live.partitions:
        source = original.pop(readback.partition, None)
        if (
            source is None
            or source.manifest != readback.manifest
            or source.pending_digest != readback.pending_digest
            or source.count != readback.count
            or source.minimum_reader != readback.minimum_reader
            or not live.writers_drained < readback.verified_at <= baseline.cut.frontier
        ):
            return False
    return not original and _pending(baseline, live, receipts)


def _continuity(baseline: Inventory, live: Evidence) -> bool:
    """Compare explicit edges, not the Cartesian product of unrelated formats."""
    groups = baseline.expected
    producers = {row.identity for row in groups["producers"]}
    consumers = {row.identity for row in groups["consumers"]}
    if not producers or not consumers:
        # Legacy single-sided retirement inventories have no format transition.
        return not (
            baseline.links or baseline.commitments or live.compatibility or live.continuations
        )

    links = set(baseline.links)
    if (
        len(links) != len(baseline.links)
        or {edge.producer for edge in links} != producers
        or {edge.consumer for edge in links} != consumers
    ):
        return False
    for report in live.compatibility:
        edge = Link(producer=report.producer, consumer=report.consumer, contract=report.contract)
        if not (
            edge in links
            and report.meaning_preserved
            and report.conditions_preserved
            and report.cardinality_preserved
            and report.round_trip_preserved
        ):
            return False
        links.remove(edge)
    if links:
        return False

    work = {
        (family, row.identity)
        for family in ("active", "suspended", "errors", "uncertain", "claims")
        for row in groups[family]
    }
    pending = {(item.family, item.identity): item for item in baseline.commitments}
    if pending.keys() != work or len(pending) != len(baseline.commitments):
        return False
    for observed in live.continuations:
        original = pending.pop((observed.family, observed.identity), None)
        if (
            original is None
            or original.phase != observed.phase
            or original.binding != observed.binding
            or original.receipt_partition != observed.receipt_partition
            or (original.family == "uncertain" and original.phase != "possible")
            or observed.action not in ALLOWED[original.phase]
        ):
            return False
    return not pending


class Review(Record):
    response: Literal["contain", "forward_only", "rollback_review"]
    retirement: Literal["hold", "reader_review"] = "hold"


HOLD = Review(response="contain")


def inventory_identity(inventory: bytes) -> str:
    """Fingerprint a *separately collected* owner document before the transfer.

    Object ordering and whitespace are irrelevant. Preserve array ordering,
    including notice order, explicit nulls and absent optional sections.
    """
    raw = decode(inventory, LIMITS)
    Inventory.model_validate(raw)
    return _identity(raw)


def _identity(raw: object) -> str:
    canonical = json.dumps(raw, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(b"transition-inventory/v1\0" + canonical.encode("ascii")).hexdigest()


def read_inventory(inventory: bytes, retained_identity: str | None) -> Inventory:
    raw = decode(inventory, LIMITS)
    baseline = Inventory.model_validate(raw)
    if retained_identity is not None and _identity(raw) != retained_identity:
        raise ValueError("inventory mismatch")
    return baseline


def review(
    inventory: bytes,
    evidence: bytes,
    *,
    now: int,
    cutover: bool = False,
    receipts: bool = False,
    retained_identity: str | None = None,
) -> Review:
    """Positions share a single ordered owner log. No inference from elapsed inactivity."""
    try:
        baseline = read_inventory(inventory, retained_identity)
    except ValueError:
        return HOLD
    return review_inventory(baseline, evidence, now=now, cutover=cutover, receipts=receipts)


def review_inventory(
    baseline: Inventory, evidence: bytes, *, now: int, cutover: bool, receipts: bool
) -> Review:
    """Reuse the validated owner inventory for evidence and direct database checks."""
    try:
        live = Evidence.model_validate(decode(evidence, LIMITS))
        cut = baseline.cut
        # A caller requesting a transition must not silently get a legacy
        # retirement check if both extracts lose their transition sections.
        strict = (
            cutover
            or receipts
            or any(work.receipt_partition is not None for work in baseline.commitments)
            or bool({"interfaces", "partitions"} & baseline.model_fields_set)
            or "partitions" in live.model_fields_set
        )
        if (
            type(cutover) is not bool
            or type(receipts) is not bool
            or type(now) is not int
            or live.cut != cut
            or not cut.observed_at <= now < cut.expires_at
            or _index(baseline.expected) != _index(live.actual)
            or not _continuity(baseline, live)
            or (strict and not _cutover(baseline, live, receipts))
            or not all(_transfers(rows) for rows in live.actual.values())
        ):
            return HOLD
    except ValueError:
        return HOLD

    first = live.first_incompatible_write
    if (
        (
            baseline.first_incompatible_write is not None
            and baseline.first_incompatible_write != first
        )
        or (first is not None and first > cut.frontier)
        or live.actions_fenced is None
        or live.writers_drained is None
        or (first is not None and first >= live.writers_drained)
        or not live.actions_fenced < live.writers_drained <= cut.frontier
    ):
        return HOLD

    resolved = all(row.settled() for rows in live.actual.values() for row in rows)
    # Binary rollback and removal of historical readers are independent decisions.
    readable = (
        first is None
        and live.previous_constraints_preserved
        and all(part.minimum_reader <= cut.previous_reader for part in live.partitions)
        and all(
            row.minimum_reader <= cut.previous_reader
            for rows in live.actual.values()
            for row in rows
        )
    )
    retired = (
        live.credentials_retired is not None
        and live.destinations_closed is not None
        and live.writers_drained < live.credentials_retired <= cut.frontier
        and live.writers_drained < live.destinations_closed <= cut.frontier
    )
    if not resolved or not live.recovery_proof:
        return HOLD if readable else Review(response="forward_only")
    return Review(
        response="rollback_review" if readable else "forward_only",
        retirement="reader_review" if retired else "hold",
    )


def _read(path: Path) -> bytes:
    if not path.is_file():
        raise ValueError("regular_file_required")
    with path.open("rb") as source:
        return source.read(LIMITS.size + 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument(
        "--cutover",
        action="store_true",
        help="Require a complete format matrix and post-drain partition readback.",
    )
    parser.add_argument(
        "--receipts",
        action="store_true",
        help="Require PostgreSQL follow-up evidence on every partition, including empty ones. Implies --cutover.",
    )
    parser.add_argument(
        "--retained-identity",
        help="Inventory fingerprint held separately by the owner before comparison.",
    )
    args = parser.parse_args(argv)
    try:
        result = review(
            _read(args.inventory),
            _read(args.evidence),
            now=int(time.time()),
            cutover=args.cutover,
            receipts=args.receipts,
            retained_identity=args.retained_identity,
        )
    except OSError, ValueError:
        result = HOLD
    sys.stdout.write(json.dumps(result.model_dump()) + "\n")
    return 0 if result.retirement == "reader_review" and result.response == "rollback_review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
