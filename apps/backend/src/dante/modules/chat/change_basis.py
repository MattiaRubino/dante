"""Immutable previews. Recreate from the authenticated source before dispatch."""

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import Literal, override
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import event
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.change_intent import Change
from dante.modules.temporal.personal_plan import ProtectedPlanError
from dante.platform.database.references import NativeRef

from .effect_catalog import Attempt, Effect
from .origin import TurnAction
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


@dataclass(slots=True)
class Dispatch:
    """One local invocation. Only the producer can supply a newly allocated identity."""

    attempt: Attempt
    created: Step | None = None

    def record(self, preview: Step, subject: UUID, recurrence: UUID | None) -> Step:
        require(self.created is None and preview.subject is None)
        self.created = preview.model_copy(
            update={"subject": subject, "recurrence_state": recurrence}
        )
        return self.created


class PersonalEffect(BaseModel):
    """Separate logical write, even when both owners share a transaction."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    source: UUID
    operation: UUID
    attempts: tuple[UUID, ...] = Field(min_length=1, max_length=2)
    result: Literal["adopted", "corrected", "conflict", "denied", "lock_timeout"]
    revision: UUID | None


class Bundle(TurnAction):
    model_config = ConfigDict(extra="forbid", frozen=True)
    state: Literal["pending", "applied", "restored"]
    owner: UUID
    actor: UUID
    session: UUID
    revision: int
    zone: str
    steps: tuple[Step, ...]
    series_basis: str | None = None
    applied_turn: UUID | None = None
    inverse: Step | None = None
    effects: tuple[Effect, ...] = ()
    restoration: Effect | None = None
    preference_basis: str | None = Field(default=None, exclude_if=lambda v: v is None)
    personal: PersonalEffect | None = Field(default=None, exclude_if=lambda v: v is None)


class _HomeSessions(async_sessionmaker[AsyncSession]):
    """Native applications may close their own session, never Home's transaction."""

    def __init__(self, owner: AsyncSession, connection: AsyncConnection) -> None:
        self.owner = owner
        self._connection = connection
        self._scope = owner.get_nested_transaction()
        self._savepoint = connection.get_nested_transaction()
        require(owner.sync_session.connection() is connection.sync_connection)
        super().__init__(connection, join_transaction_mode="create_savepoint")
        self.check(owner)

    def _check_owner(self, owner: AsyncSession) -> None:
        require(
            owner is self.owner
            and self._scope is not None
            and self._scope.is_active
            and owner.get_nested_transaction() is self._scope
            and not self._connection.closed
            and self._savepoint is not None
            and self._savepoint.is_active
        )

    def check(self, owner: AsyncSession) -> None:
        self._check_owner(owner)
        require(self._connection.get_nested_transaction() is self._savepoint)

    def _after_begin(self, session: object, transaction: object, connection: Connection) -> None:
        # The child has now opened its own savepoint. Recheck the parent
        # before the first statement, even if construction was much earlier.
        self._check_owner(self.owner)
        require(connection is self._connection.sync_connection)

    @override
    def configure(self, **new_kw: object) -> None:
        raise ProtectedPlanError

    @override
    def __call__(self, **local_kw: object) -> AsyncSession:
        require(not local_kw)
        self.check(self.owner)
        native = AsyncSession(
            self._connection, join_transaction_mode="create_savepoint", close_resets_only=False
        )
        event.listen(native.sync_session, "after_begin", self._after_begin)
        return native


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
    dispatch: Dispatch | None = None

    def created(self, preview: Step, subject: UUID, recurrence: UUID | None = None) -> Step:
        if not self.dispatch or self.operation != self.dispatch.attempt.operation:
            raise ProtectedPlanError
        require(preview == self.expected)
        return self.dispatch.record(preview, subject, recurrence)

    @classmethod
    async def bind(cls, db: AsyncSession, ctx: DanteContext, now: datetime, it: bool) -> Run:
        # Force the lazy SQLAlchemy savepoint before binding any producer.
        require(db.in_nested_transaction())
        return cls(db, _HomeSessions(db, await db.connection()), ctx, now, it)

    def __post_init__(self) -> None:
        self.check_transaction()

    def check_transaction(self) -> None:
        if not isinstance(self.factory, _HomeSessions):
            raise ProtectedPlanError
        self.factory.check(self.db)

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
