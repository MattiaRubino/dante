"""Immutable previews. Recreate from the authenticated source before dispatch."""

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.change_intent import Change
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.platform.database.references import NativeRef

from .timeline_checks import RefusalError


def basis_stamp(basis: object) -> str:
    return sha256(repr(basis).encode()).hexdigest()


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    change: Change
    subject: UUID | None
    recurrence_state: UUID | None = None
    stamp: str
    summary: str
    slot: tuple[datetime, datetime] | None = None
    schedule: UUID | None = None
    previous: tuple[datetime, datetime] | None = None


class Bundle(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    state: Literal["pending", "applied", "restored"]
    owner: UUID
    actor: UUID
    session: UUID
    revision: int
    zone: str
    steps: tuple[Step, ...]
    applied_turn: UUID | None = None
    inverse: Step | None = None


@dataclass(frozen=True)
class Run:
    db: AsyncSession
    factory: async_sessionmaker[AsyncSession]
    ctx: DanteContext
    now: datetime
    it: bool
    expected: Step | None = None
    operation: str | None = None
    releasing: UUID | None = None

    @property
    def actor(self) -> NativeRef:
        return self.ctx.self_person_ref

    @property
    def zone(self) -> str:
        return self.ctx.effective_zone_id

    def say(self, it: str, en: str) -> str:
        return it if self.it else en

    def check(
        self,
        change: Change,
        subject: UUID | None,
        basis: object,
        summary: str,
        slot: tuple[datetime, datetime] | None = None,
        schedule: UUID | None = None,
        previous: tuple[datetime, datetime] | None = None,
    ) -> Step:
        step = Step(
            change=change,
            subject=subject,
            stamp=basis_stamp(basis),
            summary=summary,
            slot=slot,
            schedule=schedule,
            previous=previous,
        )
        if self.expected and self.expected != step:
            raise RefusalError(
                "I dati sono cambiati. Chiedi una nuova anteprima.",
                "The data changed. Request a new preview.",
            )
        if self.operation and not self.expected:
            raise ProtectedPlanError
        return step


def require(ok: object) -> None:
    if not ok:
        raise ProtectedPlanError


def unique[T](items: list[T]) -> T:
    if len(items) != 1:
        raise RefusalError(
            "Non trovo un solo elemento corrispondente. Controlla tipo, titolo e giorno nella Timeline.",
            "No unique match. Check the type, title and date in the Timeline.",
        )
    return items[0]
