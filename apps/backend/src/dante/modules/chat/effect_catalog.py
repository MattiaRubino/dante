"""Closed catalogue for Home's synchronous Temporal changes.

Only the owning native adapter may write. All calls use the authenticated
actor in Home's serializable transaction, with a savepoint for the entire
selection. One admission per part, no outbound delivery and no blind retry.
"""

from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Final, Literal
from uuid import UUID, uuid7

from pydantic import BaseModel, ConfigDict, StrictBool

from dante.modules.intelligence.application.change_intent import Change, Kind
from dante.modules.temporal.personal_plan import ProtectedPlanError


class Producer(StrEnum):
    CALENDAR = "calendar"
    SERIES = "series"
    RECORDING = "recording"
    DEPENDENCY = "dependency"


@dataclass(frozen=True, slots=True)
class Contract:
    producer: Producer
    event_allowed: bool = False
    creates_subject: bool = False


_ITEM = Contract(Producer.CALENDAR, event_allowed=True)
_RECORD = Contract(Producer.RECORDING)
_EDGE = Contract(Producer.DEPENDENCY)
_SERIES = Contract(Producer.SERIES)

# delete_series and delete_occurrence name an event in the operation itself.
# skip resolves the native occurrence's owner, never a caller-provided type.
_CATALOGUE: Final[MappingProxyType[Kind, Contract]] = MappingProxyType(
    {
        "intention": Contract(Producer.CALENDAR, creates_subject=True),
        "create": Contract(Producer.CALENDAR, event_allowed=True, creates_subject=True),
        "schedule": _ITEM,
        "move": _ITEM,
        "resize": _ITEM,
        "rename": _ITEM,
        "remind": _ITEM,
        "silence": _ITEM,
        "remove": _ITEM,
        "delete": _ITEM,
        "routine": Contract(Producer.SERIES, event_allowed=True, creates_subject=True),
        "skip": _SERIES,
        "delete_occurrence": _SERIES,
        "delete_series": _SERIES,
        "pause_series": _SERIES,
        "resume_series": _SERIES,
        "end_series": _SERIES,
        "link": _EDGE,
        "unlink": _EDGE,
        "outcome": _RECORD,
        "start": _RECORD,
        "pause": _RECORD,
        "resume": _RECORD,
        "end": _RECORD,
        "record": _RECORD,
        "correct": _RECORD,
        "erase": _RECORD,
        "missed": _RECORD,
        "reopen": _RECORD,
    }
)


def contract(change: Change) -> Contract:
    policy = _CATALOGUE.get(change.kind)
    if not policy or type(change.event) is not bool or (change.event and not policy.event_allowed):
        raise ProtectedPlanError
    return policy


class Attempt(BaseModel):
    """The operation survives a lost reply. The dispatch identifies this one invocation."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    version: Literal["home-temporal/v1"] = "home-temporal/v1"
    producer: Producer
    kind: Kind
    event: StrictBool
    inverse: StrictBool
    operation: str
    dispatch: UUID

    @classmethod
    def prepare(cls, change: Change, operation: str, *, inverse: bool = False) -> Attempt:
        policy = contract(change)
        if inverse and change.kind not in {"move", "resize", "remove"}:
            raise ProtectedPlanError
        return cls(
            producer=policy.producer,
            kind=change.kind,
            event=change.event,
            inverse=inverse,
            operation=operation,
            dispatch=uuid7(),
        )

    def matches(self, change: Change, operation: str, *, inverse: bool = False) -> bool:
        return (
            self.producer is contract(change).producer
            and self.kind == change.kind
            and self.event is change.event
            and self.inverse is inverse
            and self.operation == operation
        )


class Effect(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    attempt: Attempt
    subject: UUID
