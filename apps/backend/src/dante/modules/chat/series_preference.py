"""An explicit personal clause is independent of the series owner's receipt."""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid7

from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.turn_graph import prepare
from dante.modules.memory import declarations, owner
from dante.modules.memory.admission import ActivityClaim, SeriesPair, SeriesPreference
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from . import actions, origin, presentation
from .access import require_interactive
from .change_basis import Bundle, PersonalEffect
from .contracts import ChatSend, problem
from .preferences import PERIOD_BLOCKED, Reply, literal, preference


async def preview(
    db: AsyncSession,
    ctx: DanteContext,
    q: ChatSend,
    parent: Turn | None,
    now: datetime,
    account: Owner,
    basis: origin.CommandBasis,
    pair: SeriesPair,
    idle: int,
) -> tuple[Reply, Bundle | None, str | None]:
    if pair.ambiguous:
        return (
            Reply(
                "Per la preferenza intendi l\u2019attività o la serie?"
                if q.language == "it"
                else "Is the preference for the activity or the series?"
            ),
            None,
            None,
        )
    agenda = q.model_copy(update={"question": pair.agenda})
    proposal = origin.resolve(
        basis.conversation, basis.revision, basis.turn, origin.Operation.PROPOSE, agenda, parent
    )
    result = await actions.handle(
        db,
        ctx,
        agenda,
        parent,
        now,
        basis.revision + int(parent is not None),
        basis.turn,
        proposal,
        idle=idle,
    )
    if not result:
        raise problem("conflict")
    ticket = result.ticket
    if not ticket:
        return result.reply, None, None
    if (
        not isinstance(ticket, Bundle)
        or ticket.state != "pending"
        or len(ticket.steps) != 1
        or ticket.steps[0].change != pair.change
    ):
        raise problem("conflict")
    claim = prepare(
        pair.memory,
        request=q.request,
        owner=account.account_ref,
        branch=basis.conversation,
        revision=basis.revision,
        accepted=now,
        zone=ctx.effective_zone_id,
        locale=q.language,
    )
    if pair.series:
        declaration = ActivityClaim.from_source(claim)
        if not declaration or declaration.erase:
            raise problem("conflict")
        it = q.language == "it"
        if account.memory_paused:
            return (
                Reply(
                    ("La memoria è sospesa." if it else "Memory is paused.")
                    + "\n\n"
                    + result.reply.text
                ),
                ticket,
                None,
            )
        if (
            any(f.period for f in declaration.fields)
            and (await declarations.load(db, account)).periods_blocked
        ):
            return (
                Reply(PERIOD_BLOCKED[0 if it else 1] + "\n\n" + result.reply.text),
                ticket,
                None,
            )
        label = (
            ("Serie" if it else "Series")
            + " · "
            + literal(pair.change.title)
            + " · `"
            + pair.memory
            + "`"
        )
        return (
            Reply(label + "\n\n" + result.reply.text),
            ticket,
            pair.binding(account.memory_revision, ctx.effective_zone_id),
        )
    personal = await preference(
        db, ctx, q.model_copy(update={"question": pair.memory}), None, now, account, basis, claim
    )
    if not personal or personal.revision or personal.proposed:
        raise problem("conflict")
    stamp = SeriesPreference.binding(personal.declaration) if personal.declaration else None
    return Reply(personal.text + "\n\n" + result.reply.text), ticket, stamp


async def settle(
    db: AsyncSession,
    ctx: DanteContext,
    q: ChatSend,
    parent: Turn,
    now: datetime,
    basis: origin.CommandBasis,
    ticket: Bundle,
    reply: Reply,
    idle: int,
) -> tuple[Reply, Bundle]:
    await db.refresh(parent, ["presentation_state"])
    stamp = presentation.stored(parent.presentation_state).series_preference
    if not stamp and not ticket.preference_basis:
        return reply, ticket
    if not stamp or stamp != ticket.preference_basis:
        raise problem("conflict")
    if (
        not basis.permits(origin.Operation.ACCEPT, parent)
        or ticket.applied_turn != basis.turn
        or len(ticket.steps) != 1
        or not ticket.steps[0].subject
        or not ticket.steps[0].recurrence_state
        or parent.read_zone != ctx.effective_zone_id
        or parent.request_language is None
    ):
        raise problem("conflict")
    pair = await owner.series_source(
        db,
        basis.conversation,
        parent.question,
        parent.parent_ref,
        parent.created_at,
        parent.read_zone,
        ctx.principal.auth_session_ref,
    )
    if not pair or pair.ambiguous or pair.change != ticket.steps[0].change:
        raise problem("conflict")
    source = prepare(
        parent.question,
        request=parent.request_ref,
        owner=ctx.principal.account_ref,
        branch=basis.conversation,
        revision=basis.revision,
        accepted=parent.created_at,
        zone=parent.read_zone,
        locale=parent.request_language,
    )
    # Persist the provisional head in Home's transaction so the memory
    # owner can independently verify the applied successor, even on retry.
    await db.flush()
    proof = SeriesPreference(
        source,
        basis.turn,
        parent.turn_ref,
        ticket.model_dump_json(),
        ctx.principal.auth_session_ref,
    )
    failure: Literal["denied", "lock_timeout", "conflict"] = "lock_timeout"
    attempts: list[UUID] = []
    for attempt in range(2):
        attempts.append(uuid7())
        await require_interactive(db, ctx, idle, lock=True)
        try:
            async with db.begin_nested():
                response = await owner.adopt_series_preference(
                    db, ctx, proof, pair.memory, stamp, now
                )
                await db.flush()
                revision, disposition = await owner.confirm_series_preference(
                    db, ctx, proof, response, now
                )
        except owner.MemoryConflictError:
            failure = "conflict"
            break
        except DBAPIError as exc:
            # Only a statement-local lock failure recovered by the savepoint.
            # Transaction aborts and connection loss belong to the Home owner.
            state = getattr(exc.orig, "sqlstate", None)
            if exc.connection_invalidated or not db.is_active or state not in {"55P03", "42501"}:
                raise
            if state == "42501" or attempt:
                failure = "denied" if state == "42501" else "lock_timeout"
                break
        else:
            effect = PersonalEffect(
                source=parent.turn_ref,
                operation=basis.turn,
                attempts=tuple(attempts),
                result=disposition,
                revision=revision,
            )
            return Reply(
                reply.text
                + ("\n\nPreferenza salvata." if q.language == "it" else "\n\nPreference saved.")
            ), ticket.model_copy(update={"personal": effect})
    effect = PersonalEffect(
        source=parent.turn_ref,
        operation=basis.turn,
        attempts=tuple(attempts),
        result=failure,
        revision=None,
    )
    return Reply(
        reply.text
        + "\n\n"
        + (
            "Serie creata. Non ho salvato la preferenza. Puoi ripetere solo la preferenza."
            if q.language == "it"
            else "Series created. I did not save the preference. You can repeat just the preference."
        )
    ), ticket.model_copy(update={"personal": effect})
