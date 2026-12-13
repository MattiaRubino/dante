"""Shared, owner-scoped deletion phase of both serializable editor Saves."""

from __future__ import annotations

import hashlib
import json
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class SessionRecordingDeletions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    session_refs: list[Annotated[UUID, Field(strict=False)]] = Field(
        default_factory=list, max_length=101
    )
    not_performed: list[Annotated[UUID, Field(strict=False)] | None] = Field(
        default_factory=list, max_length=101
    )

    @model_validator(mode="after")
    def distinct_targets(self) -> SessionRecordingDeletions:
        if not self.session_refs and not self.not_performed:
            raise ValueError("Choose at least one recording to delete.")
        if len(set(self.session_refs)) != len(self.session_refs) or len(
            set(self.not_performed)
        ) != len(self.not_performed):
            raise ValueError("Duplicate recording deletion.")
        return self


def deletion_intent(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


async def apply_recording_deletions(
    session: AsyncSession,
    *,
    actor: UUID,
    activity: UUID,
    changes: SessionRecordingDeletions,
    operation_id: str,
    fingerprint: str,
    result: object = None,
) -> dict[str, Any]:
    value = await session.scalar(
        text(
            "SELECT dante.apply_self_session_recording_deletions(:actor,:activity,:operation,:fingerprint,:expected,CAST(:sessions AS jsonb),CAST(:marks AS jsonb),CAST(:result AS jsonb))"
        ),
        {
            "actor": actor,
            "activity": activity,
            "operation": operation_id,
            "fingerprint": fingerprint,
            "expected": changes.expected_fingerprint,
            "sessions": json.dumps([str(ref) for ref in changes.session_refs]),
            "marks": json.dumps([str(ref) if ref else None for ref in changes.not_performed]),
            "result": json.dumps(result, default=str) if result is not None else None,
        },
    )
    if not isinstance(value, dict):
        raise ValueError("Invalid deletion receipt.")
    if value.get("replayed") and value.get("result") is None:
        raise ValueError("Incomplete deletion receipt.")
    return value
