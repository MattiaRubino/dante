"""Private, non-bearer evidence for a connector's technical access.

The adapter owns the material and resolves only an approved reference. An
issued reference cannot independently authorize a read or a calendar effect.
"""

import json
from datetime import datetime
from hashlib import sha256
from typing import Literal, Protocol, Self, runtime_checkable
from uuid import UUID

from pydantic import AwareDatetime, NonNegativeInt, PositiveInt, model_validator

from dante.modules.intelligence.contracts.connector import Grant, Record, Verb
from dante.modules.watches.authority import WorkError

Outcome = Literal["ready", "temporary", "revoked", "scope_changed", "reconnect", "pending"]
TERMINAL = frozenset({"revoked", "scope_changed", "reconnect"})


def binding(grant: Grant) -> str:
    """Bind the whole approved scope without persisting the grant or its fields."""
    data = Grant.model_validate(grant).model_dump(mode="json")
    for field in ("operations", "fields"):
        data[field] = sorted(data[field])
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Claim(Record):
    ref: UUID
    connection: UUID
    generation: PositiveInt
    history: UUID
    epoch: PositiveInt
    execution_generation: PositiveInt
    credential_ref: UUID
    recipient: UUID
    grant: UUID
    verb: Verb
    max_checks: PositiveInt
    scope_digest: str
    started: AwareDatetime
    deadline: AwareDatetime

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.deadline <= self.started:
            raise ValueError("invalid_access_window")
        return self

    def matches(self, grant: Grant) -> bool:
        return (
            self.connection == grant.scope.link.connection
            and self.generation == grant.scope.link.generation
            and self.grant == grant.ref
            and self.recipient == grant.recipient
            and self.credential_ref == grant.credential_ref
            and self.scope_digest == binding(grant)
        )


class Access(Record):
    claim: Claim
    state: Outcome
    expires: AwareDatetime | None = None

    @model_validator(mode="after")
    def bounded(self) -> Self:
        if (self.state == "ready") != (self.expires is not None) or (
            self.expires is not None and self.expires <= self.claim.started
        ):
            raise ValueError("invalid_access_receipt")
        return self


class Rotation(Record):
    format: Literal[1] = 1
    access: Access
    checks: NonNegativeInt = 0


@runtime_checkable
class ManagedAdapter(Protocol):
    """Stage results privately by exact claim. No automatic retry or token return."""

    async def renew(self, request: Claim) -> Access: ...
    async def renewal_status(self, request: Claim) -> Access: ...
    def usable(self, access: Access, verb: Verb, at: datetime) -> bool:
        """Local check only. Require this binding and expiry also at transport handoff."""
        ...


def manager(adapter: object) -> ManagedAdapter:
    if not isinstance(adapter, ManagedAdapter):
        raise WorkError("access_manager_required")
    return adapter


def check_live(adapter: ManagedAdapter, access: Access, verb: Verb, at: datetime) -> None:
    if access.state != "ready":
        raise WorkError("access_" + access.state)
    if access.expires is None or not access.claim.started <= at < access.expires:
        raise WorkError("access_expired")
    if adapter.usable(access, verb, at) is not True:
        raise WorkError("access_unavailable")
