"""Isolated Home accounting ingress. No signing material, dispatch or publication."""

import json
from base64 import urlsafe_b64decode
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.auth.jose import verify_compact_jwt
from dante.modules.intelligence.application.attempts import valid_nano_usd
from dante.modules.intelligence.application.exposure import Kind, Proof

from .billing import Channel, DeliveryWindow, ExceptionDecision, VerifiedCharge
from .charge_recovery import (
    Attestation,
    Inventory,
    Quarantine,
    RecoveryError,
    Report,
    reconcile_copy,
)


class Purpose(StrEnum):
    CALLBACK = "callback"
    POLL = "poll"
    EXCEPTION = "exception"
    INVENTORY = "inventory"
    RELEASE = "release"


@dataclass(frozen=True, slots=True, repr=False)
class Grant:
    """A pinned public key, project, operation and receiving generation.

    Source stays stable when another signer or channel reports the same fact.
    No key material or capability is selected from the document.
    """

    issuer: UUID
    audience: UUID
    kid: UUID
    x: str
    y: str
    purpose: Purpose
    source: UUID
    generation: int
    recovery: UUID | None
    start: datetime
    end: datetime
    account: UUID | None
    receive_into: Quarantine | None = None

    def __post_init__(self) -> None:
        if self.purpose in (Purpose.INVENTORY, Purpose.RELEASE):
            if self.account is not None or self.generation == 0:
                raise ValueError("invalid_inventory_scope")
        elif not isinstance(self.account, UUID) or not self.account.int:
            raise ValueError("invalid_account_scope")
        target = self.receive_into
        if target is not None and (
            self.purpose not in (Purpose.CALLBACK, Purpose.POLL)
            or not isinstance(target, Quarantine)
            or not isinstance(target.recovery, UUID)
            or not target.recovery.int
            or type(target.generation) is not int
            or target.generation <= self.generation
            or target.recovery == self.recovery
        ):
            raise ValueError("invalid_receiving_generation")
        if (
            not all(
                isinstance(v, UUID) and v.int
                for v in (self.issuer, self.audience, self.kid, self.source)
            )
            or not isinstance(self.purpose, Purpose)
            or type(self.generation) is not int
            or self.generation < 0
            or (self.generation == 0) != (self.recovery is None)
            or (
                self.recovery is not None
                and (not isinstance(self.recovery, UUID) or not self.recovery.int)
            )
            or self.start.utcoffset() is None
            or self.end.utcoffset() is None
            or self.start >= self.end
            or not all(
                isinstance(c, str) and len(c) == 43 and c.isascii() for c in (self.x, self.y)
            )
        ):
            raise ValueError("invalid_accounting_grant")


type _Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
type _Ref = Annotated[str, Field(pattern=r"^[A-Za-z0-9_:.~-]{1,256}$")]


class _Envelope(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_id: Literal["home-accounting-v1"]
    iss: UUID
    aud: UUID
    source: UUID
    purpose: Purpose
    generation: int
    recovery: UUID | None
    iat: int
    exp: int


class _Receipt(_Envelope):
    account: UUID
    invocation: UUID
    attempt: UUID
    profile: _Digest
    ref: _Ref
    kind: Kind
    unit: Literal["usd_nano"]
    amount: int
    previous: _Ref | None

    def charge(self, window: DeliveryWindow) -> VerifiedCharge:
        if (
            self.ref.startswith("decision:")
            or not (self.account.int and self.invocation.int and self.attempt.int)
            or not valid_nano_usd(self.amount)
        ):
            raise ValueError("invalid_monetary_proof")
        proof = Proof(
            str(self.source),
            str(self.account),
            self.ref,
            self.attempt,
            self.kind,
            self.amount,
            self.previous,
        )
        return VerifiedCharge(
            self.account,
            self.invocation,
            self.profile,
            proof,
            datetime.fromtimestamp(self.exp, UTC),
            window,
        )


class _Decision(_Receipt):
    responsible: UUID
    reason: UUID
    evidence: UUID
    deadline: int
    head: _Digest | None


class _Coverage(_Envelope):
    inventory: Literal["home-charges:v5:usd_nano"]
    digest: _Digest
    exhaustive: bool
    prior_workers_fenced: bool
    release_approved: bool


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    values: dict[str, object] = {}
    for key, value in pairs:
        if key in values:
            raise ValueError("ambiguous_claim")
        values[key] = value
    return values


@dataclass(frozen=True, slots=True, repr=False)
class AccountingAuthority:
    """The host supplies a current, immutable grant via a local, nonblocking lookup."""

    current: Callable[[], Grant | None]

    def _read[T: _Envelope](
        self, payload: bytes, purpose: Purpose, schema: type[T]
    ) -> tuple[T, DeliveryWindow]:
        grant = self.current()
        if (
            grant is None
            or grant.purpose is not purpose
            or type(payload) is not bytes
            or not 0 < len(payload) <= 8192
        ):
            raise ValueError("unverified_delivery")
        kid = str(grant.kid)
        verified = verify_compact_jwt(
            payload.decode("ascii"),
            trusted_jwks={
                "keys": [
                    {
                        "kty": "EC",
                        "crv": "P-256",
                        "x": grant.x,
                        "y": grant.y,
                        "kid": kid,
                        "alg": "ES256",
                        "use": "sig",
                    }
                ]
            },
            allowed_algorithms=("ES256",),
            max_token_bytes=8192,
            max_header_bytes=256,
        )
        if verified.header != {"alg": "ES256", "typ": "JWT", "kid": kid}:
            raise ValueError("unverified_delivery")
        segment = payload.split(b".")[1]
        raw = urlsafe_b64decode(segment + b"=" * (-len(segment) % 4))
        if json.loads(raw, object_pairs_hook=_unique) != verified.claims:
            raise ValueError("ambiguous_claim")
        body = schema.model_validate_json(raw)
        start = datetime.fromtimestamp(body.iat, UTC)
        end = datetime.fromtimestamp(body.exp, UTC)
        if (
            body.iss != grant.issuer
            or body.aud != grant.audience
            or body.source != grant.source
            or body.purpose is not purpose
            or (isinstance(body, _Receipt) and body.account != grant.account)
            or body.generation != grant.generation
            or body.recovery != grant.recovery
            or not grant.start <= start < end <= grant.end
        ):
            raise ValueError("unverified_delivery")
        target = grant.receive_into
        return body, DeliveryWindow(
            start,
            target.generation if target else grant.generation,
            target.recovery if target else grant.recovery,
            lambda: self.current() == grant,
            target is not None,
        )

    def verify(self, channel: Channel, payload: bytes) -> VerifiedCharge | None:
        try:
            body, window = self._read(payload, Purpose(channel.value), _Receipt)
            return body.charge(window)
        except ValueError, OverflowError, OSError, RecursionError:
            return None

    def verify_exception(self, payload: bytes) -> ExceptionDecision | None:
        try:
            body, window = self._read(payload, Purpose.EXCEPTION, _Decision)
            if body.kind is not Kind.FINAL or body.deadline > body.iat:
                return None
            return ExceptionDecision(
                body.charge(window),
                body.responsible,
                body.reason,
                body.evidence,
                datetime.fromtimestamp(body.deadline, UTC),
                body.head,
            )
        except ValueError, OverflowError, OSError, RecursionError:
            return None

    async def compare(
        self,
        factory: async_sessionmaker[AsyncSession],
        final: Inventory,
        payload: bytes,
        *,
        release: bool = False,
    ) -> Report:
        """A review receipt cannot be turned into approval by its caller."""
        try:
            body, window = self._read(
                payload, Purpose.RELEASE if release else Purpose.INVENTORY, _Coverage
            )
            if body.recovery is None or body.release_approved is not release:
                raise ValueError("invalid_approval")
            proof = Attestation(
                Quarantine(body.recovery, body.generation),
                body.digest,
                datetime.fromtimestamp(body.exp, UTC),
                body.exhaustive,
                body.prior_workers_fenced,
                body.release_approved,
            )
        except ValueError, OverflowError, OSError, RecursionError:
            raise RecoveryError("unverified_inventory") from None
        async with factory.begin() as db:
            started = await db.scalar(select(func.clock_timestamp()))
            if started is None or not window.permits(started):
                raise RecoveryError("unverified_inventory")
            result = await reconcile_copy(db, final, proof, release=release)
            finished = await db.scalar(select(func.clock_timestamp()))
            if (
                finished is None
                or not started <= finished < proof.valid_until
                or not window.permits(finished)
            ):
                raise RecoveryError("unverified_inventory")
        return result
