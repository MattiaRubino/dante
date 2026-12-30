"""Bind a masked Home interpretation at admission and revalidate it for the domain owners."""

from dataclasses import dataclass, replace
from datetime import UTC
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.gateway import Manifest
from dante.modules.intelligence.application.interpretation import ProposalError, View
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.interpretation_routes import Projection
from dante.modules.intelligence.application.turn_graph import Intake, matches_direct, prepare
from dante.modules.intelligence.application.turn_policy import instance_request
from dante.modules.memory import declarations, targets
from dante.modules.memory.admission import (
    ActivityClaim,
    DirectPreference,
    SeriesName,
    activity_name,
    series_name,
)
from dante.modules.memory.owner import apply_chat as apply
from dante.modules.temporal.availability_guard import lock_roots
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from . import actions, availability, preferences
from .contracts import ChatSend
from .diagnostics import Checkpoint, checkpoint
from .origin import CommandBasis, Operation


def fallback(language: str) -> str:
    return (
        "Con questi dati non posso eseguire la richiesta."
        if language == "it"
        else "I can't execute that request as written."
    )


class StaleInterpretationError(Exception):
    """Stop the turn without discarding the settled provider attempt."""


@dataclass(frozen=True, slots=True, repr=False)
class Binding:
    revision: UUID | None
    generation: int
    activities: frozenset[tuple[UUID, int]]
    series: frozenset[tuple[str, UUID, UUID]]


async def binding(db: AsyncSession, owner: Owner, p: Projection) -> Binding | None:
    if p.profile is not Profile.MEMORY or owner.memory_paused:
        return None
    claim = ActivityClaim.from_source(p.native_intake())
    if not claim or (
        any(x.role == "period" for x in p.pieces)
        and (await declarations.load(db, owner)).periods_blocked
    ):
        return None
    person = owner.self_person_ref
    named = series_name(claim.title)
    explicit = activity_name(claim.title)
    # Lock for this transaction only. Never hold a Temporal lock over model I/O.
    await lock_roots(db, person)
    selected = [] if named else await targets.activities(db, person, explicit or claim.title)
    series = (
        []
        if explicit or (not named and len(selected) != 1)
        else await targets.matching(db, person, named or SeriesName(claim.title), p.turn.zone)
    )
    return Binding(
        owner.memory_revision,
        owner.memory_generation,
        frozenset((a.activity_ref, a.profile_revision) for a in selected),
        frozenset((s.kind, s.ref, s.state) for s in series),
    )


@dataclass(frozen=True, slots=True, repr=False)
class Pending:
    ctx: DanteContext
    projection: Projection
    digest: str
    subject: Binding | None
    cadence: int | None
    notices: bool

    async def current(
        self, db: AsyncSession, c: Conversation, row: Turn, *, publish: bool
    ) -> Owner | None:
        p = self.projection
        t = p.turn
        manifest = gateway.qualified(p.profile, t.locale)
        if (
            not manifest
            or self.digest != manifest.digest
            or row.model != manifest.model
            or t.branch != c.chat_ref
            or c.archived
            or c.deleted
            or c.head_ref != row.turn_ref
            or c.revision != t.revision + int(publish)
            or row.question != t.text
            or row.request_ref != t.request
            or row.created_at.astimezone(UTC) != t.accepted.astimezone(UTC)
            or c.account_ref != t.owner
            or row.request_language != t.locale
            or row.parent_ref != row.expected_head
            or row.source_ref
            or row.quote_ref
            or row.quotation
            or t.zone != self.ctx.effective_zone_id
        ):
            return None
        owner = await db.scalar(
            select(Owner)
            .where(Owner.account_ref == t.owner, Owner.self_person_ref == self.ctx.self_person_ref)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if not owner or (p.profile is Profile.MEMORY) != (self.subject is not None):
            return None
        if self.subject != await binding(db, owner, p):
            if publish:
                raise StaleInterpretationError
            return None
        return owner

    async def publish(
        self,
        db: AsyncSession,
        c: Conversation,
        row: Turn,
        basis: CommandBasis,
        idle: int,
        attempt: UUID,
        sent: View | None,
        payload: str,
        answer: str,
    ) -> bool:
        if sent is None or row.finished_at is None or row.latency_ms is None:
            return False
        try:
            if self.projection.payload(self.digest) != payload:
                return False
        except ValueError:
            return False
        owner = await self.current(db, c, row, publish=True)
        if not owner:
            return False
        proof = self.projection.received(sent, attempt, self.digest, answer, row.latency_ms)
        t = self.projection.turn
        source = prepare(
            row.question,
            request=row.request_ref,
            owner=c.account_ref,
            branch=c.chat_ref,
            revision=c.revision,
            accepted=row.created_at,
            zone=t.zone,
            locale=t.locale,
        )
        intent = proof.for_owner(source)
        q = ChatSend(
            id=c.client_ref,
            request=row.request_ref,
            question=row.question,
            language="it" if t.locale == "it" else "en",
            parent=row.parent_ref,
            head=row.expected_head,
        )
        match self.projection.profile:
            case Profile.AVAILABILITY:
                message, historical = await availability.answer(
                    db, self.ctx, idle, row.turn_ref, intent, cadence=self.cadence
                )
                row.availability_receipt = historical.bind(
                    c.chat_ref, row.turn_ref, row.request_ref
                ).model_dump_json()
                row.answer = message
            case Profile.MOVE:
                instance = instance_request(intent)
                if not instance:
                    raise ValueError("unresolved occurrence")
                op = Operation.SIMULATE if instance.simulate else Operation.PROPOSE
                result = await actions.handle(
                    db,
                    self.ctx,
                    q,
                    None,
                    row.finished_at,
                    c.revision,
                    row.turn_ref,
                    replace(basis, operation=op),
                    intake=intent,
                    idle=idle,
                    notices_available=self.notices,
                )
                if not result:
                    raise ValueError("unresolved operation")
                row.answer = result.reply.text
                row.timeline_action = result.ticket.model_dump_json() if result.ticket else None
            case Profile.MEMORY:
                reply = await preferences.preference(
                    db,
                    self.ctx,
                    q.model_copy(update={"question": intent.text}),
                    None,
                    row.created_at,
                    owner,
                    replace(basis, operation=Operation.PREFERENCE),
                    intent,
                )
                if not reply or reply.proposed:
                    raise ValueError("unapproved change")
                if reply.declaration:
                    await apply(
                        db,
                        self.ctx,
                        reply.declaration,
                        row.created_at,
                        proposal=DirectPreference(source, row.turn_ref, proof),
                    )
                row.answer = reply.text
        return True


@dataclass(frozen=True, slots=True, repr=False)
class Admission:
    destination: Manifest
    payload: str
    pending: Pending


async def admit(
    db: AsyncSession,
    ctx: DanteContext,
    owner: Owner,
    candidate: Projection,
    intake: Intake,
    *,
    cadence: int | None,
    notices: bool,
) -> Admission | None:
    """Bind the initial projection to the locked turn before any subject lookup."""
    destination = (
        gateway.qualified(candidate.profile, intake.locale) if gateway.available() else None
    )
    checkpoint(
        Checkpoint.INTERPRET,
        policy=destination.policy if destination else "unavailable",
        parts=len(intake.segments),
    )
    if (
        not destination
        or owner.account_ref != ctx.principal.account_ref
        or owner.account_ref != intake.owner
        or owner.self_person_ref != ctx.self_person_ref
        or ctx.effective_zone_id != intake.zone
    ):
        return None
    try:
        expected = candidate.turn.bind_new_turn(intake.branch, intake.revision)
    except ValueError:
        return None
    if not matches_direct(intake, expected):
        return None
    projection = replace(candidate, turn=intake)
    try:
        # payload() reconstructs all constituents from the bound source.
        # Neither the preliminary selection nor a digest authorizes exposure.
        payload = projection.payload(destination.digest)
    except ProposalError:
        return None
    subject = await binding(db, owner, projection)
    if projection.profile is Profile.MEMORY and subject is None:
        return None
    return Admission(
        destination,
        payload,
        Pending(ctx, projection, destination.digest, subject, cadence, notices),
    )
