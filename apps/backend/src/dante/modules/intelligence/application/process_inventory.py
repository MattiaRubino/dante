"""Operator-supplied process inventory. No credential material or dispatch authority."""

from dataclasses import dataclass
from enum import StrEnum

from .capacity import Connections, Process
from .exposure import count


class Role(StrEnum):
    API = "api"
    WORKER = "worker"
    SCHEDULER = "scheduler"
    SOLVER = "solver"
    GATEWAY = "gateway"
    INFERENCE = "inference"
    CONNECTOR = "connector"
    MAIL = "mail"
    MIGRATION = "migration"
    DIAGNOSTICS = "diagnostics"
    ONE_SHOT = "one_shot"


class Secret(StrEnum):
    DATABASE = "database"
    ACCOUNT = "account"
    PROVIDER = "provider"
    CONNECTOR = "connector"
    EMAIL = "email"
    MIGRATION = "migration"


_ALLOWED = {
    Role.API: {Secret.DATABASE, Secret.ACCOUNT, Secret.EMAIL},
    Role.WORKER: {Secret.DATABASE},
    Role.SCHEDULER: {Secret.DATABASE},
    Role.SOLVER: set(),
    Role.GATEWAY: {Secret.DATABASE, Secret.PROVIDER},
    Role.INFERENCE: set(),
    Role.CONNECTOR: {Secret.DATABASE, Secret.CONNECTOR},
    Role.MAIL: {Secret.DATABASE, Secret.EMAIL},
    Role.MIGRATION: {Secret.MIGRATION},
    Role.DIAGNOSTICS: {Secret.DATABASE},
    Role.ONE_SHOT: {Secret.DATABASE},
}


def _label(value: str) -> bool:
    return type(value) is str and bool(value) and value == value.strip()


@dataclass(frozen=True, slots=True)
class Resources:
    cpu_millis: int
    ram_bytes: int
    threads: int
    temporary_bytes: int

    def __post_init__(self) -> None:
        if not all(count(n) for n in (self.cpu_millis, self.ram_bytes, self.threads)):
            raise ValueError("invalid_process_resources")
        count(self.temporary_bytes)


@dataclass(frozen=True, slots=True)
class Inference:
    device: str
    model_revision: str
    runtime: str
    file_format: str
    precision: str
    template: str
    tokenizer: str
    cache_policy: str
    context_tokens: int

    def __post_init__(self) -> None:
        if not count(self.context_tokens) or not all(
            _label(x)
            for x in (
                self.device,
                self.model_revision,
                self.runtime,
                self.file_format,
                self.precision,
                self.template,
                self.tokenizer,
                self.cache_policy,
            )
        ):
            raise ValueError("invalid_inference_profile")


@dataclass(frozen=True, slots=True)
class Format:
    """The reader must handle the work and its result as one pair."""

    family: str
    work: int
    result: int

    def __post_init__(self) -> None:
        if not _label(self.family) or not count(self.work) or not count(self.result):
            raise ValueError("invalid_process_format")


@dataclass(frozen=True, slots=True)
class Manifest:
    process: Process
    role: Role
    release: str
    build: str
    resources: Resources
    secrets: frozenset[Secret]
    formats: frozenset[Format]
    http_connections: int
    in_flight: int
    waiting: int
    timeout_ms: int
    drain_ms: int
    telemetry: str
    optional: frozenset[str] = frozenset()
    inference: Inference | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.process, Process) or not isinstance(self.resources, Resources):
            raise ValueError("invalid_process")
        self.process.peak(updating=True)
        if not all(
            _label(t) for t in (self.process.role, self.release, self.build, self.telemetry)
        ):
            raise ValueError("invalid_process_identity")
        if (
            not isinstance(self.role, Role)
            or not isinstance(self.secrets, frozenset)
            or any(not isinstance(s, Secret) or s not in _ALLOWED[self.role] for s in self.secrets)
        ):
            raise ValueError("unexpected_credential")
        if bool(self.process.engines) != bool(self.secrets & {Secret.DATABASE, Secret.MIGRATION}):
            raise ValueError("unaccounted_engine")
        if (self.role is Role.INFERENCE) != (self.inference is not None) or (
            self.inference is not None and not isinstance(self.inference, Inference)
        ):
            raise ValueError("invalid_inference_profile")
        if not isinstance(self.formats, frozenset) or any(
            not isinstance(f, Format) for f in self.formats
        ):
            raise ValueError("invalid_process_formats")
        if not isinstance(self.optional, frozenset) or not all(_label(t) for t in self.optional):
            raise ValueError("invalid_degraded_routes")
        count(self.http_connections)
        count(self.waiting)
        if not all(count(value) for value in (self.in_flight, self.timeout_ms, self.drain_ms)):
            raise ValueError("invalid_process_limit")


@dataclass(frozen=True, slots=True)
class Cluster:
    """Measured PostgreSQL limits for the exact database and login."""

    maximum: int
    privileged: int
    database: int
    login: int

    def available(self) -> int:
        ceilings = [count(self.maximum) - count(self.privileged)]
        ceilings.extend(
            count(limit)
            for limit in (self.database, self.login)
            if type(limit) is not int or limit != -1
        )
        return min(ceilings)


@dataclass(frozen=True, slots=True)
class Inventory:
    revision: int
    environment: str
    members: tuple[Manifest, ...]
    resources: Resources
    connections: int
    privileged: int
    other_clients: int
    emergency: int
    pending: frozenset[Format]

    def __post_init__(self) -> None:
        if (
            not count(self.revision)
            or not _label(self.environment)
            or not isinstance(self.resources, Resources)
        ):
            raise ValueError("invalid_inventory")
        if (
            not isinstance(self.members, tuple)
            or not self.members
            or any(not isinstance(m, Manifest) for m in self.members)
            or len({m.process.role for m in self.members}) != len(self.members)
        ):
            raise ValueError("ambiguous_inventory")
        if not isinstance(self.pending, frozenset) or any(
            not isinstance(f, Format) for f in self.pending
        ):
            raise ValueError("invalid_pending_formats")
        if not count(self.connections):
            raise ValueError("invalid_connection_limit")
        for value in (self.privileged, self.other_clients, self.emergency):
            count(value)

    def verify(self, *, updating: bool, cluster: Cluster | None = None) -> int:
        """One host allocation and one cluster. Residual connections are not free slots."""
        if type(updating) is not bool:
            raise ValueError("invalid_rollout")
        maximum = self.connections
        privileged = self.privileged
        if cluster is not None:
            # Respect stricter operator caps, actual PostgreSQL reserves, and
            # per-login/database ceilings. Never subtract privileged slots twice.
            privileged = max(privileged, cluster.privileged)
            maximum = min(maximum, cluster.maximum, cluster.available() + privileged)
        budget = Connections(
            str(self.revision),
            maximum,
            privileged,
            self.other_clients,
            self.emergency,
            tuple(m.process for m in self.members),
        )
        headroom = budget.headroom(updating=updating)
        if headroom < 0:
            raise ValueError("connection_budget")
        cpu = ram = threads = temporary = 0
        covered: set[Format] = set()
        for m in self.members:
            n = m.process.replicas + (m.process.extra_during_update if updating else 0)
            if not n:
                continue
            covered.update(m.formats)
            cpu += n * m.resources.cpu_millis
            ram += n * m.resources.ram_bytes
            threads += n * m.resources.threads
            temporary += n * m.resources.temporary_bytes
        if not self.pending <= covered:
            raise ValueError("unserved_work_format")
        if (
            cpu > self.resources.cpu_millis
            or ram > self.resources.ram_bytes
            or threads > self.resources.threads
            or temporary > self.resources.temporary_bytes
        ):
            raise ValueError("host_budget")
        return headroom
