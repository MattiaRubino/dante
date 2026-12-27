"""Immutable watch instructions and the versioned identity shared by issue and recovery."""

from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from typing import Literal
from uuid import UUID

from dante.platform.time import validate_iana_timezone

from .authority import WorkError


@dataclass(frozen=True, slots=True)
class Mandate:
    starts: datetime
    ends: datetime
    seconds: int
    zone: str
    deadline: datetime
    cadence: int
    nodes: int
    units: int
    exams: int

    def __post_init__(self) -> None:
        validate_iana_timezone(self.zone)
        if any(t.utcoffset() is None for t in (self.starts, self.ends, self.deadline)) or any(
            type(n) is not int or not 0 < n < 2**63
            for n in (self.seconds, self.cadence, self.nodes, self.units, self.exams)
        ):
            raise WorkError("invalid_mandate")
        if (
            self.deadline.astimezone(UTC) > self.starts.astimezone(UTC)
            or (self.ends.astimezone(UTC) - self.starts.astimezone(UTC)).total_seconds()
            < self.seconds
        ):
            raise WorkError("invalid_window")


@dataclass(frozen=True, slots=True)
class Control:
    watch: UUID
    expected: int
    deadline: datetime | None = None

    def __post_init__(self) -> None:
        if (
            type(self.expected) is not int
            or self.expected <= 0
            or (self.deadline is not None and self.deadline.utcoffset() is None)
        ):
            raise WorkError("invalid_control")


def kind(action: Mandate | Control) -> Literal["CREATE", "STOP", "REVISE"]:
    if isinstance(action, Mandate):
        return "CREATE"
    return "STOP" if action.deadline is None else "REVISE"


def intent(action: Mandate | Control) -> str:
    def instant(t: datetime) -> str:
        return t.astimezone(UTC).isoformat(timespec="microseconds")

    fields: tuple[str, ...]
    if isinstance(action, Mandate):
        fields = (
            instant(action.starts),
            instant(action.ends),
            str(action.seconds),
            action.zone,
            instant(action.deadline),
            str(action.cadence),
            str(action.nodes),
            str(action.units),
            str(action.exams),
        )
    else:
        fields = (
            str(action.watch),
            str(action.expected),
            instant(action.deadline) if action.deadline else "",
        )
    return sha256("\0".join(("watch-v1", kind(action), *fields)).encode()).hexdigest()
