"""Private, read-only projection of owner-attested program choices.

The caller supplies a closed inventory for this request. A conversation is
never a source of new programs, permissions, deadlines or past instructions.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.evidence import (
    Need,
    Reading,
    SourceSlice,
    deadline_conflict,
)
from dante.modules.intelligence.application.private_read import ReadOperation
from dante.platform.titles import title_key

from .access import private_read


@dataclass(frozen=True, slots=True, repr=False)
class ProgramChoice:
    """Effective choice certified by its owner, never an inferred title match."""

    turn: UUID
    program: UUID
    method: UUID
    title: str


@dataclass(frozen=True, slots=True, repr=False)
class ProgramRequest:
    work: UUID
    owner: UUID
    session: UUID
    client: UUID
    head: UUID
    revision: int
    zone: str
    title: str
    days: frozenset[date] | None
    source: SourceSlice
    choices: tuple[ProgramChoice, ...]


@dataclass(frozen=True, slots=True, repr=False)
class ProgramMatch:
    program: UUID
    method: UUID


@dataclass(frozen=True, slots=True)
class Clarify:
    def message(self, *, it: bool) -> str:
        return (
            "Quale programma intendi? Indicami un dettaglio per distinguerlo."
            if it
            else "Which program do you mean? Give me a detail to tell them apart."
        )


# Inspect only the active ancestry of this account and client. UNION stops
# cycles. A tombstone or a cycle leaves no root, hence no usable matches.
_CHOICES = text("""
WITH RECURSIVE active AS (
  SELECT chat_ref,head_ref FROM dante.chat_conversation
  WHERE account_ref=:account AND client_ref=:client AND head_ref=:head
    AND revision=:rev AND NOT archived AND NOT deleted FOR SHARE
), chain AS (
  SELECT t.chat_ref,t.turn_ref,t.parent_ref FROM active c JOIN dante.chat_turn t
    ON t.chat_ref=c.chat_ref AND t.turn_ref=c.head_ref WHERE t.status<>'deleted'
  UNION
  SELECT p.chat_ref,p.turn_ref,p.parent_ref FROM chain t JOIN dante.chat_turn p
    ON p.chat_ref=t.chat_ref AND p.turn_ref=t.parent_ref WHERE p.status<>'deleted'
)
SELECT t.turn_ref,t.created_at FROM chain c JOIN dante.chat_turn t USING(chat_ref,turn_ref)
WHERE EXISTS (SELECT 1 FROM chain WHERE parent_ref IS NULL)
 AND t.turn_ref=ANY(CAST(:turns AS uuid[])) AND t.status='completed'
 AND t.source_ref IS NULL AND t.quote_ref IS NULL AND t.quotation IS NULL
""")


def _title(value: str) -> str:
    return title_key(" ".join(value.split()))


async def resolve(
    db: AsyncSession, ctx: DanteContext, request: ProgramRequest, *, idle: int
) -> ProgramMatch | Clarify | None:
    if (
        request.owner != ctx.self_person_ref
        or request.session != ctx.principal.auth_session_ref
        or request.zone != ctx.effective_zone_id
        or not request.source.closed
        or type(request.revision) is not int
        or request.revision < 1
        or not isinstance(request.choices, tuple)
        or not all(isinstance(v, UUID) for v in (request.work, request.client, request.head))
        or (
            request.days is not None
            and (
                not isinstance(request.days, frozenset)
                or not request.days
                or any(type(d) is not date for d in request.days)
            )
        )
    ):
        return None
    title = _title(request.title)
    if not title:
        return None
    choices: dict[UUID, set[ProgramMatch]] = {}
    for choice in request.choices:
        if not isinstance(choice, ProgramChoice) or not all(
            isinstance(v, UUID) for v in (choice.turn, choice.program, choice.method)
        ):
            return None
        if _title(choice.title) == title:
            choices.setdefault(choice.turn, set()).add(ProgramMatch(choice.program, choice.method))
    if not choices:
        return None
    async with private_read(db, ctx, idle, request.work, ReadOperation.HISTORY):
        rows = await db.execute(
            _CHOICES,
            {
                "account": ctx.principal.account_ref,
                "client": request.client,
                "head": request.head,
                "rev": request.revision,
                "turns": list(choices),
            },
        )
        zone = ZoneInfo(request.zone)
        matches = {
            item
            for turn, at in rows
            if request.days is None or at.astimezone(zone).date() in request.days
            for item in choices[turn]
        }
        if not matches:
            return None
        if len({m.program for m in matches}) > 1:
            return Clarify()
        # One program with competing effective methods requires fresh owner data.
        return next(iter(matches)) if len(matches) == 1 else None


@dataclass(frozen=True, slots=True, repr=False)
class DeadlineGrant:
    """One same-authority group certified by the owner for a private explanation."""

    decision: UUID
    session: UUID
    inventory: SourceSlice
    need: Need
    readings: tuple[Reading, ...]
    peers: frozenset[UUID]
    allow_conflict: bool
    visible: frozenset[UUID]
    coherent: bool
    expires: datetime

    def conflict(self, request: ProgramRequest, match: ProgramMatch) -> tuple[date, ...] | None:
        now = datetime.now(UTC)
        if (
            not isinstance(self.decision, UUID)
            or self.session != request.session
            or not self.inventory.closed
            or self.inventory != request.source
            or self.need.owner != request.owner
            or self.need.ref != request.work
            or self.need.subject != match.program
            or self.need.purpose != "explain_deadline"
            or self.need.known > now
            or not isinstance(self.need.sources, frozenset)
            or self.allow_conflict is not True
            or self.expires.utcoffset() is None
            or self.expires <= now
            or not isinstance(self.peers, frozenset)
            or self.peers != self.need.sources
            or not isinstance(self.visible, frozenset)
            or not self.visible <= self.peers
            or not isinstance(self.readings, tuple)
            or any(not isinstance(row.facts, tuple) for row in self.readings)
        ):
            return None
        return deadline_conflict(self.need, self.readings, coherent=self.coherent)


async def explain_deadline(
    factory: async_sessionmaker[AsyncSession],
    ctx: DanteContext,
    request: ProgramRequest,
    authorize: Callable[[], Awaitable[DeadlineGrant | None]],
    *,
    idle: int,
    it: bool,
) -> str | None:
    """Return only the permitted local conflict. Never send reports to a model."""
    async with factory.begin() as db:
        choice = await resolve(db, ctx, request, idle=idle)
    if isinstance(choice, Clarify):
        return choice.message(it=it)
    if choice is None:
        return None
    first = await authorize()
    if first is None or first.conflict(request, choice) is None:
        return None
    # Owner reads do not hold conversation locks or database connections.
    latest = await authorize()
    if latest is None:
        return None
    async with factory.begin() as db:
        if await resolve(db, ctx, request, idle=idle) != choice:
            return None
        values = latest.conflict(request, choice)
        if not values:
            return None
        if replace(first, readings=()) != replace(latest, readings=()) or frozenset(
            first.readings
        ) != frozenset(latest.readings):
            return None
        message = (
            "Le fonti non concordano sulla scadenza."
            if it
            else "The sources disagree on the deadline."
        )
        if latest.visible != latest.peers:
            return message
        zone = ZoneInfo(request.zone)
        dates = " · ".join(
            d.astimezone(zone).isoformat() if isinstance(d, datetime) else d.isoformat()
            for d in values
        )
        return f"{message} {dates}"
