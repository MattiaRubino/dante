"""Evaluate one isolated PostgreSQL recovery candidate. Never select a fallback or open traffic.

The recovery owner supplies verified backup and archive inventories, a pinned
target and an independent observation of the replay. Only a single, proven
timeline is supported. A fork needs its own validated chain.
"""

import re
from collections import defaultdict, deque
from dataclasses import dataclass
from uuid import UUID


def _positive(value: int, bits: int) -> bool:
    return type(value) is int and 0 < value < 1 << bits


def lsn(value: str) -> int:
    """Canonical integer byte position, including the 4 GiB rollover."""
    if not re.fullmatch(r"[0-9A-Fa-f]{1,8}/[0-9A-Fa-f]{1,8}", value):
        raise ValueError("invalid_lsn")
    high, low = value.split("/")
    return (int(high, 16) << 32) + int(low, 16)


@dataclass(frozen=True, slots=True)
class Backup:
    ref: UUID
    cluster: int
    timeline: int
    end: int
    segment_bytes: int

    def __post_init__(self) -> None:
        size = self.segment_bytes
        if (
            not isinstance(self.ref, UUID)
            or not _positive(self.cluster, 64)
            or not _positive(self.timeline, 32)
            or not _positive(self.end, 64)
            or not _positive(size, 32)
            or not 1 << 20 <= size <= 1 << 30
            or size & (size - 1)
        ):
            raise ValueError("invalid_backup")

    def filename(self, segment: int) -> str:
        high, low = divmod(segment, (1 << 32) // self.segment_bytes)
        return f"{self.timeline:08X}{high:08X}{low:08X}"


@dataclass(frozen=True, slots=True)
class Inventory:
    """Only complete segments validated by the archive owner for this backup."""

    backup: Backup
    verified: bool
    segments: frozenset[str]

    def __post_init__(self) -> None:
        # Membership must compare complete filenames, never substrings or partial files.
        if not isinstance(self.segments, frozenset):
            raise ValueError("invalid_segments")


@dataclass(frozen=True, slots=True)
class Point:
    """End of a named WAL record, on the source timeline before promotion."""

    backup: Backup
    name: str
    end: int

    def __post_init__(self) -> None:
        if (
            type(self.name) is not str
            or not self.name
            or "\0" in self.name
            or len(self.name.encode()) >= 64
            or not _positive(self.end, 64)
            or self.end <= self.backup.end
        ):
            raise ValueError("invalid_target")


def observed_point(
    backup: Backup,
    *,
    cluster: int,
    promoted_timeline: int,
    history: str,
    name: str,
    replay_end: str,
) -> Point:
    """Bind the promoted copy to its immediate parent, never a matching ancestor.

    Read the current timeline's PostgreSQL history file after promotion. Only
    the first two fields are structured. The reason is not an identifier.
    """
    if (
        not _positive(cluster, 64)
        or cluster != backup.cluster
        or not _positive(promoted_timeline, 32)
        or promoted_timeline <= backup.timeline
    ):
        raise ValueError("unrelated_recovery")
    parent, switch, source_start = 0, 0, 0
    for line in history.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split(maxsplit=2)
        if len(fields) < 2 or not re.fullmatch(r"[0-9]{1,10}", fields[0]):
            raise ValueError("invalid_timeline_history")
        timeline, end = int(fields[0]), lsn(fields[1])
        if not parent < timeline < promoted_timeline or end < switch:
            raise ValueError("invalid_timeline_history")
        source_start, parent, switch = switch, timeline, end
    reached = lsn(replay_end)
    if parent != backup.timeline or switch != reached or source_start > backup.end:
        raise ValueError("unproven_recovery_stop")
    return Point(backup, name, reached)


@dataclass(frozen=True, slots=True)
class Build:
    postgres: int
    extensions: frozenset[tuple[str, str]]
    schema: str
    application: str
    catalog: str
    access: str

    def __post_init__(self) -> None:
        if (
            not _positive(self.postgres, 32)
            or any(
                not isinstance(evidence, str) or not re.fullmatch(r"[a-f0-9]{64}", evidence)
                for evidence in (self.catalog, self.access)
            )
            or not isinstance(self.schema, str)
            or not self.schema.strip()
            or not isinstance(self.application, str)
            or not self.application.strip()
            or not isinstance(self.extensions, frozenset)
            or not self.extensions
            or any(
                not isinstance(entry, tuple)
                or len(entry) != 2
                or not all(isinstance(part, str) and part.strip() for part in entry)
                for entry in self.extensions
            )
            or len(dict(self.extensions)) != len(self.extensions)
        ):
            raise ValueError("invalid_build")


@dataclass(frozen=True, slots=True)
class Material:
    """Exact opaque identity of an attachment or a derived representation."""

    owner: UUID
    artifact: UUID
    version: UUID
    representation: UUID
    key_generation: UUID

    def __post_init__(self) -> None:
        if not all(
            isinstance(v, UUID)
            for v in (
                self.owner,
                self.artifact,
                self.version,
                self.representation,
                self.key_generation,
            )
        ):
            raise ValueError("invalid_material")


@dataclass(frozen=True, slots=True)
class Requirement:
    item: Material
    # None means incomplete provenance. An explicit empty set denotes a root.
    sources: frozenset[Material] | None

    def __post_init__(self) -> None:
        if not isinstance(self.item, Material) or (
            self.sources is not None
            and (
                not isinstance(self.sources, frozenset)
                or any(not isinstance(item, Material) for item in self.sources)
            )
        ):
            raise ValueError("invalid_sources")


@dataclass(frozen=True, slots=True)
class Manifest:
    target: Point
    build: Build
    requirements: tuple[Requirement, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.target, Point)
            or not isinstance(self.build, Build)
            or not isinstance(self.requirements, tuple)
            or any(not isinstance(row, Requirement) for row in self.requirements)
        ):
            raise ValueError("invalid_manifest")


@dataclass(frozen=True, slots=True)
class Replay:
    reached: Point
    build: Build
    # Exact versions checked by the object owner, with integrity and access verified.
    available: frozenset[Material]
    keys: frozenset[tuple[UUID, UUID]]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.reached, Point)
            or not isinstance(self.build, Build)
            or not isinstance(self.available, frozenset)
            or any(not isinstance(item, Material) for item in self.available)
            or not isinstance(self.keys, frozenset)
            or any(
                not isinstance(pair, tuple)
                or len(pair) != 2
                or not all(isinstance(ref, UUID) for ref in pair)
                for pair in self.keys
            )
        ):
            raise ValueError("invalid_replay")


@dataclass(frozen=True, slots=True)
class Assessment:
    manifest: Manifest
    first_missing: str | None
    # Unproven WAL suffix in bytes. Never a count of lost transactions.
    uncovered_bytes: int
    database_matched: bool
    usable: frozenset[Material]
    blocked: frozenset[Material]

    @property
    def target(self) -> Point:
        return self.manifest.target


def _usable(required: tuple[Requirement, ...], replay: Replay) -> frozenset[Material]:
    """Resolve the dependency graph in linear time. Cycles never prove their own inputs."""
    dependents: dict[Material, list[Material]] = defaultdict(list)
    remaining: dict[Material, int] = {}
    ready: deque[Material] = deque()
    for entry in required:
        item, sources = entry.item, entry.sources
        if (
            item not in replay.available
            or (item.owner, item.key_generation) not in replay.keys
            or sources is None
            or any(source.owner != item.owner for source in sources)
        ):
            continue
        remaining[item] = len(sources)
        if not sources:
            ready.append(item)
        for source in sources:
            dependents[source].append(item)
    usable = set()
    while ready:
        source = ready.popleft()
        usable.add(source)
        for item in dependents[source]:
            remaining[item] -= 1
            if not remaining[item]:
                ready.append(item)
    return frozenset(usable)


def assess(manifest: Manifest, archive: Inventory, replay: Replay | None) -> Assessment:
    """Recompute for each candidate, without trusting the last present segment."""
    target = manifest.target
    base = target.backup
    required = frozenset(row.item for row in manifest.requirements)
    if len(required) != len(manifest.requirements):
        raise ValueError("ambiguous_provenance")
    if archive.backup != base or archive.verified is not True:
        raise ValueError("unverified_inventory")
    size = base.segment_bytes
    # The verified base covers [start, end). Beyond it require the full segment
    # containing the next byte. A target exactly on a boundary needs no later file.
    for number in range(base.end // size, (target.end - 1) // size + 1):
        segment = base.filename(number)
        if segment not in archive.segments:
            return Assessment(
                manifest,
                segment,
                target.end - max(number * size, base.end),
                False,
                frozenset(),
                required,
            )
    if replay is None or replay.reached != target or replay.build != manifest.build:
        return Assessment(manifest, None, 0, False, frozenset(), required)
    usable = _usable(manifest.requirements, replay)
    return Assessment(manifest, None, 0, True, usable, required - usable)
