"""Join a settled, masked Home interpretation to the authorized domain owners."""

from dataclasses import dataclass, replace
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence import home_gateway as gateway
from dante.modules.intelligence.application.interpretation import View
from dante.modules.intelligence.application.interpretation_profiles import Profile
from dante.modules.intelligence.application.interpretation_routes import Projection
from dante.modules.intelligence.application.turn_graph import prepare
from dante.modules.intelligence.application.turn_policy import instance_request
from dante.modules.memory import declarations
from dante.modules.memory.admission import ActivityClaim, DirectPreference
from dante.modules.memory.owner import apply_chat as apply
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from . import actions, availability, preferences
from .contracts import ChatSend
from .origin import CommandBasis, Operation


def fallback(language: str) -> str:
    return (
        "Con questi dati non posso eseguire la richiesta."
        if language == "it"
        else "I can't execute that request as written."
    )


async def permitted(db: AsyncSession, owner: Owner, p: Projection) -> bool:
    if p.profile is not Profile.MEMORY:
        return True
    if owner.memory_paused or (
        any(x.role == "period" for x in p.pieces)
        and (await declarations.load(db, owner)).periods_blocked
    ):
        return False
    return ActivityClaim.from_source(p.native_intake()) is not None


@dataclass(frozen=True, slots=True, repr=False)
class Pending:
    ctx: DanteContext
    projection: Projection
    digest: str
    revision: UUID | None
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
            or row.created_at != t.accepted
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
        if (
            not owner
            or (p.profile is Profile.MEMORY and owner.memory_revision != self.revision)
            or not await permitted(db, owner, p)
        ):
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
