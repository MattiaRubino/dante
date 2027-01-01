"""Verify independent recovery endorsements. Never grant access or open traffic."""

import json
from collections.abc import Callable
from dataclasses import dataclass, fields, is_dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from hashlib import sha256
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from dante.auth.jose import verify_attestation

from .handover import Dossier, Endorsement, Review, Reviewer, Status
from .incident import _utc


def _wire(value: object) -> object:
    """Canonical JSON values for the closed, immutable recovery dataclasses."""
    if value is None or type(value) in (str, int, bool):
        return value
    if isinstance(value, StrEnum):
        return value.value
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return _utc(value).isoformat(timespec="microseconds")
    if isinstance(value, timedelta):
        return value // timedelta.resolution
    if isinstance(value, tuple):
        return [_wire(item) for item in value]
    if isinstance(value, frozenset):
        return sorted((_wire(item) for item in value), key=_json)
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _wire(getattr(value, field.name)) for field in fields(value)}
    raise ValueError("unsupported_recovery_evidence")


def _json(value: object) -> str:
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def commitment(review: Review, dossier: Dossier) -> str:
    """Opaque commitment only. No raw cases or administrative details in the receipt."""
    if (
        dossier.report.assessment.manifest != review.manifest
        or dossier.target != review.target
        or dossier.incident != review.incident
    ):
        raise ValueError("wrong_recovery_dossier")
    return sha256(
        _json(["dante.recovery-review.v1", _wire(review), _wire(dossier)]).encode("ascii")
    ).hexdigest()


@dataclass(frozen=True, slots=True, repr=False)
class Signer:
    reviewer: Reviewer
    kid: UUID
    x: str
    y: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.reviewer, Reviewer)
            or not isinstance(self.kid, UUID)
            or not self.kid.int
            or not all(
                isinstance(s, str) and len(s) == 43 and s.isascii() for s in (self.x, self.y)
            )
        ):
            raise ValueError("invalid_recovery_signer")


@dataclass(frozen=True, slots=True, repr=False)
class Authority:
    """Trusted local view of the current review and the allowed signing interval."""

    review: Review
    audience: UUID
    signers: frozenset[Signer]
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "start", _utc(self.start))
        object.__setattr__(self, "end", _utc(self.end))
        if (
            not isinstance(self.review, Review)
            or not isinstance(self.audience, UUID)
            or not self.audience.int
            or not isinstance(self.signers, frozenset)
            or not all(isinstance(s, Signer) for s in self.signers)
            or len(self.signers) != len(self.review.required)
            or {s.reviewer for s in self.signers} != self.review.required
            or self.start >= self.end
        ):
            raise ValueError("invalid_recovery_authority")
        owners: dict[tuple[str, str], UUID] = {}
        keys: dict[UUID, tuple[str, str]] = {}
        for signer in self.signers:
            point = signer.x, signer.y
            owner = signer.reviewer.authority
            if (
                owners.setdefault(point, owner) != owner
                or keys.setdefault(signer.kid, point) != point
            ):
                raise ValueError("ambiguous_recovery_authority")


class _Receipt(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", hide_input_in_errors=True)
    schema_id: Literal["recovery-review-v1"]
    iss: UUID
    aud: UUID
    duty: str
    iat: int
    exp: int
    digest: str
    approved: bool


def signed_status(
    dossier: Dossier,
    receipts: tuple[tuple[Reviewer, bytes], ...],
    *,
    current: Callable[[], Authority | None],
    clock: Callable[[], datetime],
) -> Status:
    """Recheck the locally fenced authority after verification. No external I/O."""
    try:
        grant = current()
        start = _utc(clock())
        if (
            not isinstance(grant, Authority)
            or not grant.start <= start < grant.end
            or not isinstance(receipts, tuple)
            or len(receipts) != len(grant.signers)
        ):
            return Status.BLOCKED
        digest = commitment(grant.review, dossier)
        expected = {s.reviewer: s for s in grant.signers}
        endorsements = []
        for reviewer, document in receipts:
            signer = expected.pop(reviewer, None)
            if signer is None:
                return Status.BLOCKED
            body = verify_attestation(document, kid=str(signer.kid), x=signer.x, y=signer.y)
            receipt = _Receipt.model_validate_json(body)
            observed = datetime.fromtimestamp(receipt.iat, UTC)
            until = datetime.fromtimestamp(receipt.exp, UTC)
            if (
                receipt.iss != reviewer.authority
                or receipt.aud != grant.audience
                or receipt.duty != reviewer.duty.value
                or receipt.digest != digest
                or not receipt.approved
                or not grant.start <= observed <= start < until <= grant.end
            ):
                return Status.BLOCKED
            endorsements.append(Endorsement(reviewer, dossier, observed, until))
        if current() != grant:
            return Status.BLOCKED
        at = _utc(clock())
        if at < start:
            return Status.BLOCKED
        return grant.review.status(dossier, tuple(endorsements), at)
    except ValueError, TypeError, OverflowError, OSError, RecursionError:
        return Status.BLOCKED
