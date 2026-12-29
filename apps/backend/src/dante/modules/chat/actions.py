"""Internal Home proposals. No provider output or client-supplied plan is executable."""

import re
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import ConfigDict, TypeAdapter
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.change_intent import Change, changes
from dante.modules.intelligence.application.timeline_intent import (
    Operation,
    Request,
    one_off_minutes,
    parse,
)
from dante.modules.intelligence.application.turn_graph import Intake
from dante.modules.intelligence.application.turn_policy import instance_request
from dante.modules.intelligence.application.week_intent import looks_like
from dante.modules.temporal import application as temporal
from dante.modules.temporal import authoring, personal_plan
from dante.platform.database.mappings.chat import ChatTurnRow
from dante.platform.http.problem import ProblemError
from dante.platform.time import resolve_local_time
from dante.platform.titles import title_key

from . import changes as group
from . import course_types, move_receipt, occurrence_move, origin, series_windows, week
from .change_basis import Bundle, Run, require
from .contracts import ChatSend, problem
from .effect_catalog import Attempt, Effect
from .origin import CommandBasis
from .origin import Operation as HomeOperation
from .preferences import Reply, literal
from .timeline_checks import RefusalError as RefusalError
from .timeline_checks import busy, protect_slot, window
from .timeline_checks import validate_clock as validate_clock

_CONFIRM = {"confermo", "confirm", "i confirm"}
_CANCEL = {"no", "annulla", "non confermo", "cancel", "no grazie", "no thanks"}
_UNDO = {"annulla spostamento", "annulla lo spostamento", "undo move", "undo the move"}


def decision(text: str) -> str:
    return text.casefold().strip().rstrip(".!")


_RESTORE = {"annulla rimozione", "undo removal"}
_SPECIFIC = {
    *week.CONFIRM,
    "confermo risultato",
    "confirm outcome",
    "confermo dipendenza",
    "confirm dependency",
    "confermo eliminazione",
    "confirm deletion",
    "confermo tutte le modifiche",
    "confirm all changes",
    "confermo serie",
    "confirm series",
    "confermo registrazione",
    "confirm recording",
}


def may_apply(text: str) -> bool:
    return decision(text) in _CONFIRM | _UNDO | _RESTORE | _SPECIFIC


def _instance_return(answer: str, action: Saved | None) -> bool:
    return (
        answer in _UNDO | {"annulla", "undo"}
        and isinstance(action, occurrence_move.Applied)
        and action.creations is None
    )


def requested_step(text: str, parent: ChatTurnRow | None) -> HomeOperation | None:
    answer = decision(text)
    if answer in _UNDO | _RESTORE:
        return HomeOperation.INVERSE
    if answer in _CONFIRM | _SPECIFIC:
        return HomeOperation.ACCEPT
    if (
        parent
        and parent.timeline_action
        and answer in {"annulla", "undo"}
        and _instance_return(answer, verified_action(parent))
    ):
        return HomeOperation.INVERSE
    if parent and parent.timeline_action and answer in _CANCEL:
        return HomeOperation.CONTROL
    return None


async def confirm_instance(
    db: AsyncSession,
    ctx: DanteContext,
    q: ChatSend,
    parent: ChatTurnRow,
    basis: CommandBasis,
    idle: int,
) -> move_receipt.Evidence:
    """Typed boundary for one reviewed instance. Never infer consent from a generic ACCEPT."""
    require(
        decision(q.question) in _CONFIRM
        and basis
        == origin.resolve(
            basis.conversation, basis.revision, basis.turn, HomeOperation.ACCEPT, q, parent
        )
    )
    return await occurrence_move.accept(db, ctx, basis=basis, parent=parent, idle=idle, client=q.id)


class Ticket(origin.TurnAction):
    model_config = ConfigDict(extra="forbid", frozen=True)
    state: Literal["pending", "applied", "restored"]
    owner: UUID
    actor: UUID
    session: UUID
    revision: int
    zone: str
    operation: Operation
    title: str
    start: datetime
    end: datetime
    source: personal_plan.Source | None
    result: UUID | None = None
    after: personal_plan.Source | None = None
    effect: Effect | None = None

    def intent(self) -> Change:
        return Change(
            kind="move" if self.operation == "move" else "create",
            event=self.operation == "event",
            title=self.title,
            day=self.start.date(),
            minute=self.start.hour * 60 + self.start.minute,
            minutes=int((self.end - self.start).total_seconds() // 60),
        )

    def current_for(self, ctx: DanteContext, revision: int) -> bool:
        return (
            self.owner == ctx.principal.account_ref
            and self.actor == ctx.self_person_ref
            and self.zone == ctx.effective_zone_id
            and self.session == ctx.principal.auth_session_ref
            and self.revision == revision
        )


Saved = (
    Ticket
    | Bundle
    | week.Proposal
    | week.SearchAgain
    | course_types.CoursePage
    | course_types.Review
    | occurrence_move.Offer
    | occurrence_move.Applied
)


def instance_button(row: ChatTurnRow, session: UUID | None, revision: int) -> bool:
    if not session or not row.timeline_action:
        return False
    try:
        plan = occurrence_move.Offer.model_validate_json(row.timeline_action)
    except ValueError:
        return False
    return (plan.session, plan.proposal, plan.conversation, plan.revision) == (
        session,
        row.turn_ref,
        row.chat_ref,
        revision,
    )


@dataclass(frozen=True)
class Result:
    reply: Reply
    ticket: Saved | None = None


_saved: TypeAdapter[Saved] = TypeAdapter(Saved)


def saved_action(data: str | None) -> Saved | None:
    return _saved.validate_json(data) if data else None


def serialize(row: ChatTurnRow, ticket: Saved | None) -> str | None:
    if isinstance(ticket, origin.TurnAction):
        return ticket.for_turn(row)
    return ticket.model_dump_json() if ticket else None


def _consistent(ticket: origin.TurnAction, turn: UUID) -> bool:
    # Old receipts are readable, but carry no dispatch evidence and cannot
    # authorize another write. Mixed generations are not a recovered receipt.
    if isinstance(ticket, Bundle):
        part = ticket.personal
        if ticket.preference_basis is not None or part is not None:
            if (
                not ticket.turn_basis
                or not ticket.preference_basis
                or len(ticket.steps) != 1
                or ticket.steps[0].change.kind != "routine"
                or (part is None) != (ticket.state == "pending")
            ):
                return False
            if part and (
                part.operation != ticket.applied_turn
                or len(set(part.attempts)) != len(part.attempts)
                or any(effect.attempt.dispatch in part.attempts for effect in ticket.effects)
                or (part.revision is not None) != (part.result in {"adopted", "corrected"})
            ):
                return False
        if ticket.state == "pending":
            return not (ticket.effects or ticket.applied_turn or ticket.restoration)
        if ticket.state == "applied":
            if ticket.applied_turn != turn or ticket.restoration:
                return False
            if ticket.turn_basis is None:
                return not ticket.effects
            return group.complete_effects(ticket, turn)
        inverse = ticket.restoration
        if ticket.turn_basis is None:
            return not ticket.effects and not inverse
        return bool(
            inverse
            and ticket.applied_turn
            and len(ticket.steps) == 1
            and group.complete_effects(ticket, ticket.applied_turn)
            and inverse.subject == ticket.steps[0].subject
            and inverse.attempt.matches(ticket.steps[0].change, group.key(turn, 0), inverse=True)
            and inverse.attempt.dispatch != ticket.effects[0].attempt.dispatch
        )
    if isinstance(ticket, Ticket):
        if ticket.turn_basis is None or ticket.state == "pending":
            return ticket.effect is None
        return bool(
            ticket.effect
            and ticket.effect.subject == ticket.result
            and ticket.effect.attempt.matches(
                ticket.intent(), f"chat:{turn}", inverse=ticket.state == "restored"
            )
        )
    if isinstance(ticket, occurrence_move.Applied):
        creations = ticket.creations
        if ticket.operation != f"chat:{turn}":
            return False
        return creations is None or bool(
            ticket.turn_basis
            and creations.state == "applied"
            and group.complete_effects(creations, turn)
            and all(step.change.kind == "create" for step in creations.steps)
        )
    return isinstance(ticket, week.Proposal)


def verified_action(row: ChatTurnRow) -> Saved | None:
    try:
        ticket = saved_action(row.timeline_action)
        if isinstance(ticket, origin.TurnAction):
            if ticket.turn_basis is not None and not ticket.matches(row):
                raise problem("conflict")
            if (
                isinstance(ticket, Bundle)
                and ticket.personal
                and ticket.state == "applied"
                and ticket.personal.source != row.parent_ref
            ):
                raise problem("conflict")
            if not _consistent(ticket, row.turn_ref):
                raise problem("conflict")
    except ValueError as exc:
        raise problem("conflict") from exc
    return ticket


def changed(ticket: Saved | None) -> bool:
    return ticket is not None and ticket.state in {"applied", "restored"}


async def propose(
    db: AsyncSession, ctx: DanteContext, req: Request, now: datetime, revision: int, turn: UUID
) -> Ticket:
    zone = ctx.effective_zone_id
    rows = await window(db, ctx, req.day)
    source = None
    title = req.title
    duration = req.duration
    if req.operation == "move":
        matches = [
            row
            for row in rows
            if hasattr(row, "activity_ref") and title_key(row.title) == title_key(title)
        ]
        if not matches:
            raise RefusalError(
                "Non trovo questa attività nel giorno indicato. Verifica titolo e data.",
                "Check the activity title and date. No matching activity was found.",
            )
        if len(matches) > 1:
            raise RefusalError(
                "Più attività hanno questo titolo. Seleziona quella giusta nella Timeline.",
                "Multiple activities match. Select the right one in the Timeline.",
            )
        row = matches[0]
        if not isinstance(
            row,
            (
                temporal.TimelineNamedZoneLocalActivityItem,
                temporal.TimelineFloatingLocalActivityItem,
            ),
        ):
            raise personal_plan.ProtectedPlanError
        title = row.title
        source = await personal_plan.inspect_source(db, ctx, row.activity_ref, title)
        if (
            source.start.date() != req.day
            or source.state != row.placement_material_state_ref
            or source.schedule != row.schedule_ref
        ):
            raise personal_plan.ProtectedPlanError
        validate_clock(source.start, source.end, zone, now)
        duration = int((source.end - source.start).total_seconds() // 60)
    if not duration:
        raise personal_plan.ProtectedPlanError
    minute = req.minute
    for a, b in busy(rows, req.day, zone, source.schedule if source else None):
        if a < minute + duration and b > minute:
            if req.earliest:
                minute = b
            else:
                raise RefusalError(
                    "Questo orario è occupato. Indica un altro orario.",
                    "That time is occupied. Choose another time.",
                )
    if minute + duration >= 1440:
        raise RefusalError(
            "Non trovo un intervallo adatto entro la giornata.",
            "No suitable interval within that day.",
        )
    start = datetime.combine(req.day, time.min) + timedelta(minutes=minute)
    end = start + timedelta(minutes=duration)
    validate_clock(start, end, zone, now)
    if source:
        if source.start == start:
            raise RefusalError(
                "L\u2019attività è già in questo orario.", "The activity is already at this time."
            )
        await personal_plan.preflight(db, ctx, source, start, end, turn)
    return Ticket(
        state="pending",
        owner=ctx.principal.account_ref,
        actor=ctx.self_person_ref,
        session=ctx.principal.auth_session_ref,
        revision=revision,
        zone=zone,
        operation=req.operation,
        title=title,
        start=start,
        end=end,
        source=source,
    )


def describe(plan: Ticket, it: bool) -> str:
    name = {
        "activity": ("Attività", "Activity"),
        "event": ("Evento", "Event"),
        "move": ("Spostamento", "Move"),
    }[plan.operation][0 if it else 1]
    origin = f"{plan.source.start:%H:%M}-{plan.source.end:%H:%M} → " if plan.source else ""
    day = plan.start.strftime("%d/%m/%Y" if it else "%Y-%m-%d")
    minutes = int((plan.end - plan.start).total_seconds() // 60)
    return f"{name} · {literal(plan.title)}\n\n{day} · {origin}{plan.start:%H:%M}-{plan.end:%H:%M} · {minutes} min · {plan.zone}"


async def apply(
    db: AsyncSession, ctx: DanteContext, plan: Ticket, now: datetime, turn: UUID, undo: bool
) -> Ticket:
    if undo:
        if not plan.source or not plan.after:
            raise personal_plan.ProtectedPlanError
        start, end = plan.source.start, plan.source.end
    else:
        start, end = plan.start, plan.end
    intent = Request(
        plan.operation,
        plan.title,
        start.date(),
        start.hour * 60 + start.minute,
        None if plan.source else int((end - start).total_seconds() // 60),
        False,
        False,
    )
    current = await propose(db, ctx, intent, now, plan.revision, turn)
    if (current.start, current.end, current.source, current.title) != (
        start,
        end,
        plan.after if undo else plan.source,
        plan.title,
    ):
        raise personal_plan.ProtectedPlanError
    require((current.source is not None) == (current.operation == "move"))
    attempt = Attempt.prepare(current.intent(), f"chat:{turn}", inverse=undo)
    await protect_slot(db, ctx, start, end, plan.source.schedule if plan.source else None)
    after = None
    if current.source:
        after = await personal_plan.move(db, ctx, current.source, current.title, start, end, turn)
        ref = after.activity
    else:
        ref = await personal_plan.create(
            db,
            ctx,
            current.title,
            validate_clock(start, end, plan.zone, now),
            turn,
            event=plan.operation == "event",
        )
    rows = await window(db, ctx, start.date())
    found = [
        r
        for r in rows
        if getattr(r, "event_ref" if plan.operation == "event" else "activity_ref", None) == ref
    ]
    if len(found) != 1 or not isinstance(
        found[0],
        (
            temporal.TimelineNamedZoneLocalActivityItem,
            temporal.TimelineFloatingLocalActivityItem,
            temporal.TimelineNamedZoneLocalEventItem,
        ),
    ):
        raise personal_plan.ProtectedPlanError
    row = found[0]
    if (row.title, row.starts_local_at, row.ends_local_at) != (current.title, start, end) or (
        after and after.state != row.placement_material_state_ref
    ):
        raise personal_plan.ProtectedPlanError
    return current.model_copy(
        update={
            "state": "restored" if undo else "applied",
            "result": ref,
            "effect": Effect(attempt=attempt, subject=ref),
            "after": after,
            "revision": plan.revision + 1,
        }
    )


def _zone_review(
    pending: Saved | None,
    ctx: DanteContext,
    parent: ChatTurnRow,
    q: ChatSend,
    basis: CommandBasis,
    display: week.DisplayedOption | None,
) -> Result | None:
    """Explain a changed instant without transferring consent or issuing a ticket."""
    target = ctx.effective_zone_id
    source = parent.read_zone
    if not source or source == target or not basis.permits(HomeOperation.ACCEPT, parent):
        return None
    if basis != origin.resolve(
        basis.conversation, basis.revision, basis.turn, HomeOperation.ACCEPT, q, parent
    ):
        return None
    answer = decision(q.question)
    plan: Ticket | Bundle | occurrence_move.Offer
    if isinstance(pending, week.Proposal):
        index = week.CONFIRM.get(answer)
        if (
            index is None
            or index >= len(pending.choices)
            or not display
            or display.position != index
            or display.event != q.presentation_ref
            or display.turn != parent.turn_ref
            or display.revision != basis.revision
            or display.zone != source
        ):
            return None
        plan = pending.choices[index].bundle
    elif isinstance(pending, Bundle):
        if not pending.steps or answer not in {
            group.confirmation(pending, language).casefold() for language in (True, False)
        }:
            return None
        plan = pending
    elif isinstance(pending, (Ticket, occurrence_move.Offer)) and answer in _CONFIRM:
        if isinstance(pending, occurrence_move.Offer) and (
            pending.conversation != basis.conversation or pending.proposal != parent.turn_ref
        ):
            return None
        plan = pending
    else:
        return None
    if (
        plan.owner != ctx.principal.account_ref
        or plan.actor != ctx.self_person_ref
        or plan.session != ctx.principal.auth_session_ref
        or plan.zone != source
        or plan.revision != basis.revision
        or plan.state != "pending"
    ):
        return None
    slots = (
        [step.slot for step in plan.steps if step.slot]
        if isinstance(plan, Bundle)
        else [(plan.start, plan.end)]
    )
    it = q.language == "it"
    lines = []
    try:
        destination = ZoneInfo(target)
        if isinstance(plan, Bundle):
            for step in plan.steps:
                if step.change.kind == "routine":
                    lines.extend(
                        series_windows.zone_comparison(step, parent.created_at, source, destination)
                    )
        for start, end in slots:
            left = resolve_local_time(start, source).astimezone(destination)
            right = resolve_local_time(end, source).astimezone(destination)
            # Include dates and UTC offsets even on a repeated wall hour.
            lines.append(
                f"{start:%Y-%m-%d %H:%M}\u2013{end:%Y-%m-%d %H:%M} ({source}) → "
                f"{left:%Y-%m-%d %H:%M %z}\u2013{right:%Y-%m-%d %H:%M %z} ({target})"
            )
    except ValueError, OverflowError, RefusalError:
        return None
    if not lines:
        return None
    lines.append(
        "Nessuna modifica. Quale orario vuoi usare?"
        if it
        else "No changes. Which time do you want to use?"
    )
    return Result(Reply("\n\n".join(lines)))


def _instance_preview(reviewed: occurrence_move.Offer, it: bool, *, simulate: bool) -> Result:
    old = reviewed.source
    time_range = (
        f"{old.start:%H:%M}\u2013{old.end:%H:%M} → {reviewed.start:%H:%M}\u2013{reviewed.end:%H:%M}"
    )
    summary = (
        f"{literal(reviewed.title)} · {reviewed.start.date()} · {reviewed.zone}\n\n{time_range}"
    )
    if simulate:
        return Result(
            Reply(
                ("Simulazione · nessuna modifica" if it else "Simulation · no changes")
                + "\n\n"
                + summary
            )
        )
    scope = (
        "Sposto solo questa occorrenza. La serie resta invariata."
        if it
        else "Only this occurrence will move. The series stays unchanged."
    )
    if reviewed.notify:
        scope += (
            " La ricevuta arriverà in Notifiche dopo lo spostamento, prima del nuovo inizio."
            if it
            else "The receipt will follow in Notifications after the move, before the new start."
        )
    return Result(
        Reply(("Anteprima" if it else "Preview") + " · " + summary + "\n\n" + scope),
        reviewed,
    )


async def handle(
    db: AsyncSession,
    ctx: DanteContext,
    q: ChatSend,
    parent: ChatTurnRow | None,
    now: datetime,
    revision: int,
    turn: UUID,
    basis: CommandBasis,
    interpreted: Request | None = None,
    *,
    intake: Intake | None = None,
    idle: int | None = None,
    notices_available: bool = False,
    shown: int | None = None,
    confirmed_option: week.DisplayedOption | None = None,
) -> Result | None:
    it = q.language == "it"

    def say(italian: str, english: str) -> Result:
        return Result(Reply(italian if it else english))

    if basis.turn != turn or (
        parent is not None
        and (basis.conversation != parent.chat_ref or basis.revision != revision - 1)
    ):
        raise ValueError("Unbound Home command")
    answer = decision(q.question)
    today = now.astimezone(ZoneInfo(ctx.effective_zone_id)).date()

    req = interpreted or parse(q.question, today)
    saved = parent.timeline_action if parent else None
    try:
        pending = saved_action(saved)
    except ValueError as exc:
        raise problem("conflict") from exc
    if (
        parent
        and isinstance(pending, origin.TurnAction)
        and (
            basis.operation in {HomeOperation.ACCEPT, HomeOperation.REVISE, HomeOperation.INVERSE}
            or (isinstance(pending, week.Proposal) and week.preference(answer) is not None)
        )
        and not pending.matches(parent)
    ):
        raise problem("conflict")
    # A rejected decision must not advance the head before its actual
    # recipient can respond. Exact committed retries have already returned.
    if basis.permits(HomeOperation.ACCEPT, parent):
        session = ctx.principal.auth_session_ref
        if (
            isinstance(pending, (Ticket, Bundle, occurrence_move.Offer))
            and pending.state == "pending"
            and pending.session != session
        ) or (
            isinstance(pending, week.Proposal)
            and any(choice.bundle.session != session for choice in pending.choices)
        ):
            raise problem("conflict")
    if parent and (review := _zone_review(pending, ctx, parent, q, basis, confirmed_option)):
        return review
    instance = instance_request(intake) if intake and not interpreted else None
    returning = _instance_return(answer, pending)
    if (
        returning
        or instance
        or (isinstance(pending, occurrence_move.Offer) and answer in _CONFIRM | _CANCEL)
    ):
        if q.source or q.quote or q.excerpt or q.parent != q.head:
            return say(
                "Invia un messaggio senza citazioni sul ramo attivo.",
                "Send an unquoted message on the active branch.",
            )
        try:
            async with db.begin_nested():
                if returning:
                    if (
                        not parent
                        or idle is None
                        or basis
                        != origin.resolve(
                            basis.conversation,
                            basis.revision,
                            turn,
                            HomeOperation.INVERSE,
                            q,
                            parent,
                        )
                    ):
                        raise personal_plan.ProtectedPlanError
                    reviewed = await occurrence_move.inverse_preview(
                        db, ctx, basis=basis, parent=parent, idle=idle, client=q.id
                    )
                    return _instance_preview(reviewed, it, simulate=False)
                if instance and intake:
                    require(
                        basis.operation
                        is (HomeOperation.SIMULATE if instance.simulate else HomeOperation.PROPOSE)
                    )
                    require(not instance.notify or notices_available)
                    reviewed = await occurrence_move.from_intake(db, ctx, intake, instance, turn)
                    return _instance_preview(reviewed, it, simulate=instance.simulate)
                if answer in _CANCEL:
                    return say(
                        "Proposta scartata. Nessuna modifica.", "Proposal discarded. No changes."
                    )
                if not isinstance(pending, occurrence_move.Offer) or not parent or idle is None:
                    raise personal_plan.ProtectedPlanError
                require(not pending.notify or notices_available)
                accepted = await confirm_instance(db, ctx, q, parent, basis, idle)
                message = (
                    ("Fatto" if it else "Done")
                    + f" · {pending.start.date()} · {pending.start:%H:%M}\u2013{pending.end:%H:%M} · {pending.zone}"
                )
                return Result(
                    Reply(message),
                    occurrence_move.Applied(
                        placement=accepted.result, operation=accepted.operation
                    ),
                )
        except RefusalError as exc:
            return say(exc.it + " Nessuna modifica.", exc.en + " No changes.")
        except occurrence_move.PreviousSlotOccupiedError:
            return say(
                "Questo orario è occupato. Indica un altro orario. Nessuna modifica.",
                "That time is occupied. Choose another time. No changes.",
            )
        except occurrence_move.ActiveSessionError:
            return say(
                "La sessione di questa occorrenza è in corso. Nessuna modifica.",
                "This occurrence has an active session. No changes.",
            )
        except ValueError, RuntimeError, LookupError, OverflowError, ProblemError, SQLAlchemyError:
            return say(
                "Nessuna modifica. Controlla l\u2019occorrenza nella Timeline e chiedi una nuova anteprima.",
                "No changes. Check the occurrence in Timeline and request a fresh preview.",
            )
    planning = interpreted is None and looks_like(q.question)
    indicated = week.preference(answer) if isinstance(pending, week.Proposal) else None
    retry = isinstance(pending, week.SearchAgain) and answer in _CANCEL | {
        "sì",
        "si",
        "sì grazie",
        "si grazie",
        "sì, grazie",
        "si, grazie",
        "yes",
        "yes please",
        "yes, please",
    }
    if req and not (q.source or q.quote):
        expected = HomeOperation.SIMULATE if req.simulate else HomeOperation.PROPOSE
        if basis.operation is not expected:
            raise ValueError("Mismatched preview operation")
    if (
        planning
        or retry
        or indicated is not None
        or answer in week.CONFIRM
        or (isinstance(pending, week.Proposal) and answer in _CONFIRM | _SPECIFIC | _CANCEL)
    ):
        if q.source or q.quote or q.excerpt or q.parent != q.head:
            return say(
                "Invia la richiesta sul ramo attivo senza citazioni.",
                "Send your request on the active branch without quotes.",
            )
        try:
            async with db.begin_nested():
                run = await Run.bind(db, ctx, now, it)
                if planning:
                    message, offer = await week.preview(
                        run, q.question, revision, conversation=basis.conversation, turn=turn
                    )
                    return Result(Reply(message), offer)
                if retry and isinstance(pending, week.SearchAgain) and parent:
                    if answer in _CANCEL:
                        return say("Va bene, nessuna modifica.", "Okay, no changes.")
                    require(
                        pending.revision == revision - 1
                        and pending.proposal == parent.parent_ref
                        and basis.operation is HomeOperation.DIALOGUE
                    )
                    previous = await db.get(ChatTurnRow, pending.proposal)
                    if (
                        not previous
                        or previous.chat_ref != parent.chat_ref
                        or previous.status != "completed"
                        or not previous.timeline_action
                    ):
                        raise personal_plan.ProtectedPlanError
                    prior = week.Proposal.model_validate_json(previous.timeline_action)
                    original, question = await week.original_request(run, previous, prior)
                    message, offer = await week.preview(
                        run,
                        question,
                        revision,
                        conversation=basis.conversation,
                        turn=turn,
                        original=original,
                    )
                    return Result(Reply(message), offer)
                if not isinstance(pending, week.Proposal) or not parent:
                    return say(
                        "Nessuna proposta valida. Nessuna modifica.",
                        "No valid proposal. No changes.",
                    )
                if answer in _CANCEL:
                    return say(
                        "Proposta scartata. Nessuna modifica.", "Proposal discarded. No changes."
                    )
                if indicated is not None:
                    require(basis.operation is HomeOperation.DIALOGUE)
                    original, question = await week.original_request(run, parent, pending)
                    known = indicated == shown and indicated < len(pending.choices)
                    message, offer = await week.preview(
                        run,
                        question,
                        revision,
                        conversation=basis.conversation,
                        turn=turn,
                        original=original,
                        reviewing=(pending, indicated) if known else None,
                    )
                    if not known:
                        message = week.unverified_order(run) + "\n\n" + message
                    return Result(Reply(message), offer)
                if answer not in week.CONFIRM:
                    return say(
                        "Serve la conferma del piano scelto. Chiedi una nuova anteprima. Nessuna modifica.",
                        "Confirm a specific plan. Request a fresh preview. No changes.",
                    )
                require(basis.permits(HomeOperation.ACCEPT, parent))
                if idle is None or basis != origin.resolve(
                    basis.conversation, basis.revision, turn, HomeOperation.ACCEPT, q, parent
                ):
                    raise personal_plan.ProtectedPlanError
                if not confirmed_option or confirmed_option.event != q.presentation_ref:
                    raise personal_plan.ProtectedPlanError
                message, applied_week = await week.confirm(
                    run,
                    pending,
                    parent,
                    week.CONFIRM[answer],
                    revision,
                    basis,
                    idle,
                    q.id,
                    confirmed_option,
                )
                return Result(Reply(message), applied_week)
        except week.OccupiedError:
            index = indicated if indicated is not None else week.CONFIRM[answer]
            label = ("prima", "seconda")[index] if it else ("first", "second")[index]
            message = run.say(
                f"Il calendario è cambiato e la {label} proposta non è più disponibile. "
                "Non ho modificato l\u2019agenda. Vuoi che cerchi un\u2019alternativa simile?",
                f"The calendar changed and the {label} option is no longer available. "
                "I haven\u2019t changed your calendar. Would you like me to find a similar option?",
            )
            if not parent:
                raise personal_plan.ProtectedPlanError from None
            return Result(
                Reply(message), week.SearchAgain(proposal=parent.turn_ref, revision=revision)
            )
        except RefusalError as exc:
            return say(exc.it + " Nessuna modifica.", exc.en + " No changes.")
        except ValueError, RuntimeError, LookupError, OverflowError, SQLAlchemyError, ProblemError:
            return say(
                "Non posso verificare il piano. Controlla la Timeline e chiedi una nuova anteprima. Nessuna modifica.",
                "Unable to verify this plan. Check the Timeline and request a new preview. No changes.",
            )
    proposal = changes(q.question, today) if not req else None
    reply_group = (
        not req
        and isinstance(pending, Bundle)
        and answer in _CONFIRM | _SPECIFIC | _RESTORE | _CANCEL | _UNDO
    )
    if proposal or reply_group:
        if q.source or q.quote or q.excerpt or q.parent != q.head:
            return say(
                "Invia un messaggio senza citazioni sul ramo attivo.",
                "Send an unquoted message on the active branch.",
            )
        try:
            async with db.begin_nested():
                run = await Run.bind(db, ctx, now, it)
                if proposal:
                    simulate, commands = proposal
                    expected = HomeOperation.SIMULATE if simulate else HomeOperation.PROPOSE
                    require(basis.operation is expected)
                    bundle = await group.preview(run, commands, revision)
                    info = group.details(bundle)
                    if simulate:
                        return Result(
                            Reply(
                                run.say("Simulazione · nessuna modifica", "Simulation · no changes")
                                + "\n\n"
                                + info
                            )
                        )
                    word = group.confirmation(bundle, it)
                    note = run.say(
                        "Scrivi «" + word + "» per applicare o «No» per scartare.",
                        "Reply “" + word + "” to apply or “No” to discard.",
                    )
                    if len(commands) > 1:
                        note = run.say("Tutte o nessuna. ", "All or none. ") + note
                    if len(commands) == 1 and commands[0].kind == "remove":
                        note += " " + run.say(
                            "Ripristino con «Annulla rimozione» se ancora possibile.",
                            "Reply “Undo removal” to restore if still possible.",
                        )
                    return Result(
                        Reply(run.say("Anteprima", "Preview") + "\n\n" + info + "\n\n" + note),
                        bundle,
                    )
                if not isinstance(pending, Bundle):
                    raise personal_plan.ProtectedPlanError
                require(
                    pending.owner == ctx.principal.account_ref
                    and pending.actor == ctx.self_person_ref
                    and pending.session == ctx.principal.auth_session_ref
                    and pending.revision == revision - 1
                    and pending.zone == ctx.effective_zone_id
                )
                if answer in _RESTORE | _UNDO:
                    require(basis.permits(HomeOperation.INVERSE, parent))
                    message, restored = await group.restore(
                        run, pending, turn, move=answer in _UNDO
                    )
                    return Result(Reply(message), restored)
                require(pending.state == "pending")
                if answer in _CANCEL:
                    return say(
                        "Proposta scartata. Nessuna modifica.", "Proposal discarded. No changes."
                    )
                require(
                    answer
                    in {
                        group.confirmation(pending, language).casefold()
                        for language in (True, False)
                    }
                )
                require(basis.permits(HomeOperation.ACCEPT, parent))
                result = await group.commit(run, pending, turn)
                return Result(
                    Reply(
                        run.say("Timeline aggiornata", "Timeline updated")
                        + "\n\n"
                        + group.details(result)
                        + (
                            run.say(
                                "\n\nPer ripristinare l'orario scrivi «Annulla spostamento».",
                                "\n\nReply “Undo move” to restore the previous time.",
                            )
                            if result.inverse
                            else ""
                        )
                    ),
                    result,
                )
        except RefusalError as exc:
            return say(exc.it + " Nessuna modifica.", exc.en + " No changes.")
        except ValueError, RuntimeError, LookupError, SQLAlchemyError, ProblemError:
            return say(
                "Nessuna modifica. Controlla lo stato e le opzioni nell'editor della Timeline e chiedi una nuova anteprima.",
                "No changes. Check the Timeline editor and request a new preview.",
            )
    if basis.operation is HomeOperation.REVISE:
        minutes = one_off_minutes(q.question)
        if (
            minutes is None
            or interpreted is not None
            or not basis.permits(HomeOperation.REVISE, parent)
            or not isinstance(pending, Ticket)
            or pending.state != "pending"
            or pending.operation not in {"activity", "event"}
            or pending.source is not None
            or not pending.current_for(ctx, revision - 1)
        ):
            return say(
                "Nessuna proposta valida. Nessuna modifica.", "No valid proposal. No changes."
            )
        # Keep the displayed civil start, even if the original command said
        # "tomorrow" or "after". Recheck the new interval as a fresh preview.
        req = Request(
            pending.operation,
            pending.title,
            pending.start.date(),
            pending.start.hour * 60 + pending.start.minute,
            minutes,
            earliest=False,
            simulate=False,
        )
    if not req and answer in _RESTORE | _SPECIFIC:
        return say("Nessuna proposta valida. Nessuna modifica.", "No valid proposal. No changes.")
    if not req and not saved and answer not in _UNDO:
        return None
    if not req and answer not in _UNDO | _CONFIRM | _CANCEL:
        if (
            saved
            and pending
            and pending.state == "pending"
            and re.fullmatch(r"(?:s[iì]|yes|ok|confermo|confirm)\??", answer)
        ):
            return say(
                "Non ho applicato la proposta. Ripeti la richiesta per una nuova anteprima.",
                "Nothing applied. Repeat the request for a new preview.",
            )
        return None
    if q.source or q.quote or q.excerpt or q.parent != q.head:
        return say(
            "Per modificare la Timeline invia un nuovo messaggio sul ramo attivo senza citazioni.",
            "Send a new unquoted message on the active branch.",
        )
    try:
        async with db.begin_nested():
            if req:
                plan = await propose(db, ctx, req, now, revision, turn)
                info = describe(plan, it)
                if req.simulate:
                    return say(
                        "Simulazione · nessuna modifica\n\n" + info,
                        "Simulation · no changes\n\n" + info,
                    )
                if plan.source:
                    note = (
                        "Sposto solo questa attività. Potrai scrivere «Annulla spostamento» se l\u2019orario resterà disponibile."
                        if it
                        else "Only this activity moves. You can reply “Undo move” if the old time stays available."
                    )
                else:
                    note = (
                        "Creo un solo impegno senza ripetizioni o promemoria. Per rimuoverlo usa la Timeline."
                        if it
                        else "One entry, no repeats or reminders. Remove it in the Timeline."
                    )
                prompt = (
                    "Scrivi «Confermo» per applicare o «No» per scartare."
                    if it
                    else "Reply “Confirm” to apply or “No” to discard."
                )
                return Result(
                    Reply(
                        ("Anteprima" if it else "Preview")
                        + " · "
                        + info
                        + "\n\n"
                        + note
                        + "\n\n"
                        + prompt
                    ),
                    plan,
                )
            undo = answer in _UNDO
            if not saved:
                raise personal_plan.ProtectedPlanError
            plan = Ticket.model_validate_json(saved)
            if (
                not plan.current_for(ctx, revision - 1)
                or plan.state != ("applied" if undo else "pending")
                or (undo and not plan.after)
            ):
                raise personal_plan.ProtectedPlanError
            if answer in _CANCEL:
                return say(
                    "Proposta scartata. Nessuna modifica.", "Proposal discarded. No changes."
                )
            require(basis.permits(HomeOperation.INVERSE if undo else HomeOperation.ACCEPT, parent))
            receipt = await apply(db, ctx, plan, now, turn, undo)
            heading = (
                ("Orario ripristinato" if it else "Time restored")
                if undo
                else ("Timeline aggiornata" if it else "Timeline updated")
            )
            note = ""
            if receipt.after and not undo:
                note = (
                    "\n\nPer tornare all\u2019orario precedente scrivi «Annulla spostamento»."
                    if it
                    else "\n\nReply “Undo move” to restore the previous time."
                )
            return Result(Reply(heading + " · " + describe(receipt, it) + note), receipt)
    except RefusalError as exc:
        return say(exc.it + " Nessuna modifica.", exc.en + " No changes.")
    except (
        ValueError,
        ProblemError,
        authoring.TemporalAuthoringStructureConflictError,
        authoring.TemporalAuthoringOperationIdReuseError,
    ):
        return say(
            "Non posso applicare questa operazione in sicurezza. Controlla lo stato nella Timeline e chiedi una nuova anteprima. Nessuna modifica.",
            "I can't safely apply this operation. Check the Timeline and request a new preview. No changes.",
        )
    except (
        SQLAlchemyError,
        temporal.TimelinePersistenceError,
        authoring.TemporalAuthoringPersistenceError,
    ):
        return say(
            "Timeline non disponibile. Nessuna modifica.", "Timeline unavailable. No changes."
        )
