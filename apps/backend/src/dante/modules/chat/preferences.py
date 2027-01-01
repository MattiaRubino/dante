"""Direct personal choices and explicit decisions on pending proposals."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID, uuid7
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.preference_language import indirect_subject
from dante.modules.intelligence.application.timeline_intent import Request
from dante.modules.intelligence.application.turn_graph import Intake, Mode
from dante.modules.memory import bands, declarations, period_choices
from dante.modules.memory import targets as subjects
from dante.modules.memory.admission import (
    TARGET,
    YES,
    ActivityClaim,
    ChatApproval,
    SeriesName,
    activity_name,
    declaration,
    direct,
    independent_declarations,
    normalized,
    paired,
    period_revision,
    preference_sources,
    referenced_choice,
    series_name,
    starts_on,
    unresolved_control,
)
from dante.modules.memory.owner import (
    MemoryConflictError,
    adopt_exclusion,
    apply_chat,
    current_knowledge,
    existing_series,
    inventory,
    period_subject,
    previous_preference,
    selected_rules,
)
from dante.modules.memory.rules import (
    MemoryChange,
    exclusions,
    layers,
    resolve,
    segments,
    snapshot,
    upcoming,
)
from dante.modules.memory.rules import (
    expiry as expiry,
)
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.time import local_day_utc_bounds

from .adaptation import declared
from .contracts import ChatSend
from .origin import CommandBasis, Operation
from .preference_reason import Proof as PreferenceProof
from .series_reason import Proof as SlotProof

_UNIQUE_ACTIVITY = (
    "Non trovo una sola attività con questo titolo. Indica il titolo esatto. Non ho modificato nulla.",
    "I need a unique activity title. Nothing changed.",
)

_CONTROL = {
    "disattiva la memoria": "pause",
    "sospendi la memoria": "pause",
    "disable memory": "pause",
    "pause memory": "pause",
    "riattiva la memoria": "resume",
    "attiva la memoria": "resume",
    "enable memory": "resume",
    "resume memory": "resume",
    "cosa ricordi": "inspect",
    "che preferenze hai salvato": "inspect",
    "preferenze salvate": "inspect",
    "che cosa ricordi": "inspect",
    "cosa ricordi di me": "inspect",
    "le mie preferenze": "inspect",
    "cosa ricordi delle mie preferenze": "inspect",
    "che cosa ricordi delle mie preferenze": "inspect",
    "what do you remember about my preferences": "inspect",
    "what do you remember": "inspect",
    "what do you remember about me": "inspect",
    "my preferences": "inspect",
}
_NO = {"no", "non salvare", "no grazie", "no, grazie", "don't save", "do not save", "annulla"}


@dataclass(frozen=True)
class Reply:
    text: str
    proposed: UUID | None = None
    revision: UUID | None = None
    inference: UUID | None = None
    declaration: MemoryChange | None = None
    additional: tuple[MemoryChange, ...] = ()
    clarify_series: bool = False
    ask_minutes: bool = False
    preference_proof: PreferenceProof | None = None
    slot_proof: SlotProof | None = None


PERIOD_BLOCKED = (
    "Le preferenze di fascia oraria di attività e serie sono bloccate in Profilo → Conoscenza personale. Nessuna preferenza salvata.",
    "Activity and series time preferences are blocked in Profile → Personal knowledge. No preference saved.",
)


def series_question(it: bool, *, clarify: bool = False) -> Reply:
    return Reply(
        "Quale serie intendi? Indica il tipo e la data di inizio."
        if it
        else "Which series do you mean? Specify the type and start date.",
        clarify_series=clarify,
    )


def literal(title: str) -> str:
    # Render source data as inline code, never as a link or markup.
    return "\u0060" + " ".join(title.replace("\u0060", "'").split())[:160] + "\u0060"


def describe(minutes: int | None, period: str | None, it: bool) -> str:
    values = []
    if minutes:
        values.append(f"{minutes} min")
    if period:
        values.append(
            {"morning": "mattina", "afternoon": "pomeriggio", "evening": "sera"}[period]
            if it
            else period
        )
    return " · ".join(values)


def decision_on_proposal(question: str) -> bool:
    return normalized(question) in YES | _NO


def requested_operation(q: ChatSend, parent: Turn | None) -> Operation | None:
    text = normalized(q.question)
    if parent and parent.proposal_revision and decision_on_proposal(q.question):
        return Operation.SAVE if text in YES else Operation.CONTROL
    if bands.parse(q.question) or (
        parent and parent.answer in bands.QUESTION and bands.parse(parent.question)
    ):
        return Operation.PREFERENCE
    if (
        period_revision(q.question)
        or referenced_choice(q.question)
        or independent_declarations(q.question)
    ):
        return Operation.PREFERENCE
    choice = declaration(q.question)
    if choice:
        previous = declaration(parent.question) if parent and parent.proposal_revision else None
        if previous and (choice.title, choice.weekly) == (previous.title, previous.weekly):
            return Operation.CORRECT
        return Operation.PREFERENCE
    target = None if text in _CONTROL else TARGET.fullmatch(text)
    action = _CONTROL.get(text)
    if action in {"pause", "resume"} or (target and target[1] in {"dimentica", "forget"}):
        return Operation.CONTROL
    if target or action == "inspect":
        return Operation.READ
    return None


@dataclass(frozen=True, slots=True, repr=False)
class SharedActivity:
    move: Request
    preview_target: UUID | None


async def preference(
    db: AsyncSession,
    ctx: DanteContext,
    q: ChatSend,
    parent: Turn | None,
    now: datetime,
    owner: Owner,
    basis: CommandBasis,
    intake: Intake,
    *,
    shared: SharedActivity | None = None,
) -> Reply | None:
    it = q.language == "it"

    def say(italian: str, english: str) -> Reply:
        return Reply(italian if it else english)

    if independent_declarations(q.question):
        if (
            q.parent != q.head
            or q.quote
            or q.source
            or q.excerpt
            or q.presentation_ref
            or q.question != intake.text
            or basis.operation is not Operation.PREFERENCE
            or not (parts := preference_sources(intake))
        ):
            return say("Non ho effettuato modifiche.", "No changes made.")
        labels: list[str] = []
        commands: list[MemoryChange] = []
        for source in parts:
            # Independent SET declarations only. Never invoke a control/confirmation
            # or interpret a partial answer with a different parent.
            item = await _single_preference(
                db,
                ctx,
                q.model_copy(update={"question": source.text}),
                None,
                now,
                owner,
                basis,
                source,
                in_group=True,
            )
            if not item or not item.declaration or item.additional:
                if item and not item.revision and not item.clarify_series and not item.ask_minutes:
                    return item
                return say("Non ho effettuato modifiche.", "No changes made.")
            commands.append(item.declaration)
            labels.append(item.text)
        if len({(c.target, c.series) for c in commands}) != len(commands):
            return say("Non ho effettuato modifiche.", "No changes made.")
        return Reply("\n\n".join(labels), declaration=commands[0], additional=tuple(commands[1:]))

    return await _single_preference(
        db, ctx, q, parent, now, owner, basis, intake, in_group=False, shared=shared
    )


async def _single_preference(
    db: AsyncSession,
    ctx: DanteContext,
    q: ChatSend,
    parent: Turn | None,
    now: datetime,
    owner: Owner,
    basis: CommandBasis,
    intake: Intake,
    *,
    in_group: bool,
    shared: SharedActivity | None = None,
) -> Reply | None:
    text = normalized(q.question)
    it = q.language == "it"

    def say(italian: str, english: str) -> Reply:
        return Reply(italian if it else english)

    action = _CONTROL.get(text)
    target = None if text in _CONTROL else TARGET.fullmatch(text)
    choice = declaration(q.question)
    relative = referenced_choice(q.question) if not choice else None
    if relative:
        choice = relative
    pending = parent is not None and parent.proposal_revision is not None
    deciding = pending and decision_on_proposal(q.question)
    revision = period_revision(parent.question if deciding and parent else q.question)
    original = parent if deciding else None
    preceding = (
        (await db.get(Turn, original.parent_ref) if original.parent_ref else None)
        if original
        else parent
    )
    instruction = await bands.contextual(
        db,
        owner.account_ref,
        ctx.self_person_ref,
        intake.branch,
        original.question if original else q.question,
        preceding,
    )
    if in_group and (
        not choice
        or choice.cancel
        or action
        or target
        or deciding
        or revision
        or relative
        or (instruction and instruction.operation != "prefer")
    ):
        # A group can return candidate fields only. Even a future overlap
        # with an imperative grammar must never call a write handler here.
        return say("Non ho effettuato modifiche.", "No changes made.")
    if not (choice or action or target or deciding or revision or instruction):
        if re.match(
            r"^(?:ricorda(?:ti)? |remember |(?:per|for) .{1,160} (?:preferisco|i prefer|i always prefer|la mia preferenza è|my preference is) )",
            text,
        ):
            return say(
                "Non ho salvato nulla. Indica una sola attività, la durata in minuti o la fascia oraria.",
                "Nothing saved. Specify one activity and a duration in minutes or time of day.",
            )
        return None
    if deciding and parent:
        previous = TARGET.fullmatch(normalized(parent.question))
        if previous and previous[1] in ("dimentica", "forget"):
            target = previous
    forgetting = bool(target and target[1] in ("dimentica", "forget"))
    if target and (unresolved_control(target[2]) if forgetting else indirect_subject(target[2])):
        return say("Non ho effettuato modifiche.", "No changes made.")
    if (deciding or forgetting or action in {"pause", "resume"}) and "?" in q.question:
        return say("Non ho effettuato modifiche.", "No changes made.")
    if q.quote or q.source or q.excerpt or "\n" in q.question:
        return say(
            "Per gestire le preferenze scrivimi un nuovo messaggio senza citazioni.",
            "Use a new message without quotes to manage preferences.",
        )
    if deciding and text in YES and not direct(intake):
        return say("Non ho effettuato modifiche.", "No changes made.")
    if instruction and (
        not direct(intake)
        or q.excerpt
        or q.parent != q.head
        or (not deciding and basis.operation is not Operation.PREFERENCE)
    ):
        return say("Non ho effettuato modifiche.", "No changes made.")
    if revision and not direct(intake):
        return say("Non ho effettuato modifiche.", "No changes made.")
    if (
        (choice or forgetting)
        and not instruction
        and not deciding
        and not relative
        and not ActivityClaim.from_source(intake)
    ):
        return say("Non ho effettuato modifiche.", "No changes made.")
    if (
        not deciding
        and (forgetting or action in {"pause", "resume"})
        and basis.operation is not Operation.CONTROL
    ):
        raise ValueError("Invalid control basis")
    if action in {"pause", "resume"}:
        await apply_chat(
            db,
            ctx,
            MemoryChange(
                request=basis.turn,
                expected=owner.memory_revision,
                action="PAUSE" if action == "pause" else "RESUME",
                zone=ctx.effective_zone_id,
            ),
            now,
            chat_control=True,
        )
        if owner.memory_paused:
            return say(
                "Memoria sospesa. Le preferenze restano salvate ma non verranno usate. I divieti orari restano attivi nei piani settimanali.",
                "Memory paused. Saved preferences won't be used. Time restrictions still apply to weekly plans.",
            )
        return say("Memoria riattivata.", "Memory resumed.")
    inspecting = action == "inspect" or bool(
        target
        and target[1].startswith(("cosa ricordi", "che cosa ricordi", "what do you remember"))
    )
    review = declaration(parent.question) if deciding and parent else choice
    cancelling = bool(review and review.cancel)
    if owner.memory_paused and not forgetting and not inspecting and not cancelling:
        return say("La memoria è sospesa.", "Memory is paused.")
    actor = ctx.self_person_ref
    if deciding:
        if parent is None:
            raise ValueError("Invalid local request state")
        if (
            not basis.permits(Operation.SAVE if text in YES else Operation.CONTROL, parent)
            or parent.proposal_revision != owner.memory_revision
            or q.parent != q.head
            or not parent.proposal_activity_ref
        ):
            return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
        if text in _NO:
            owner.memory_revision = uuid7()
            if forgetting or cancelling:
                return say("Cancellazione annullata.", "Deletion cancelled.")
            return say("Preferenza non salvata.", "Preference not saved.")
        await db.refresh(parent, ["presentation_state"])
        from .presentation import stored

        inference = stored(parent.presentation_state).inference
        if inference:
            if parent.read_zone != ctx.effective_zone_id:
                return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
            offers = await period_choices.suggestions(
                db, owner, now, ctx.effective_zone_id, target=parent.proposal_activity_ref
            )
            offer = next(
                (
                    x
                    for x in offers
                    if x.basis == inference and x.target == parent.proposal_activity_ref
                ),
                None,
            )
            if not offer:
                return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
            await apply_chat(
                db,
                ctx,
                MemoryChange(
                    request=basis.turn,
                    expected=parent.proposal_revision,
                    action="EDIT",
                    target=offer.target,
                    zone=ctx.effective_zone_id,
                    changes=(offer.change(),),
                    inference=inference,
                ),
                now,
                proposal=ChatApproval(intake, basis.turn, parent.turn_ref, actor),
            )
            return Reply(
                ("Preferenza salvata. " if it else "Preference saved. ")
                + literal(offer.name)
                + " · "
                + describe(None, offer.period, it)
            )
        pair = paired(parent.question, parent.created_at, ctx.effective_zone_id)
        choice = declaration(pair.memory if pair else parent.question)
        if (
            (not forgetting and not choice and not revision and not instruction)
            or parent.read_zone != ctx.effective_zone_id
            or (
                choice
                and choice.bounded
                and expiry(parent.created_at, parent.read_zone)
                != expiry(now, ctx.effective_zone_id)
            )
        ):
            return say(
                "È cambiato il periodo o il fuso. Ripeti la preferenza.",
                "The period or time zone changed. Please repeat your preference.",
            )
    if (
        (choice and (choice.period or choice.exception))
        or revision
        or (instruction and instruction.operation == "prefer")
    ) and (await declarations.load(db, owner)).periods_blocked:
        return say(*PERIOD_BLOCKED)
    blocked = say(
        "Questa fascia è esclusa per l\u2019attività. Prima rimuovi il divieto.",
        "This time is excluded for this activity. Remove the restriction first.",
    )
    if instruction:
        activity = await bands.subject(db, actor, instruction)
        if not activity:
            return say(*bands.QUESTION)
        ref: UUID = activity.activity_ref
        active = await subjects.activity_periods(db, owner, {ref}, now)
        restricted = instruction.band in exclusions(active, now, now)
        label = literal(activity.title) + " · " + bands.BAND_NAMES[instruction.band][0 if it else 1]
        if instruction.operation == "exclude":
            if deciding:
                return say("Non ho effettuato modifiche.", "No changes made.")
            saved = await adopt_exclusion(
                db,
                ctx,
                intake,
                q.head,
                ref,
                instruction.band,
                basis.turn,
                now,
            )
            return say(
                ("Fatto. " if saved else "Già esclusa. ")
                + label
                + " · Escluderò anche le sovrapposizioni parziali.",
                ("Done. " if saved else "Already excluded. ")
                + label
                + " · I will also exclude partial overlaps.",
            )
        removing = instruction.operation == "release"
        if removing and not restricted:
            return say(
                "Non c\u2019è un divieto per questa fascia.",
                "There is no restriction for this time.",
            )
        if restricted and not removing:
            return blocked
        if not deciding:
            if removing:
                prompt = (
                    "Confermi la rimozione di questo divieto?" if it else "Remove this restriction?"
                )
            else:
                prior = layers(active, now, now).get((False, "period"))
                if not in_group and prior and prior.period == instruction.band:
                    return Reply(label)
                if prior:
                    label += (" · sostituisce " if it else " · replaces ") + _details(prior, it)
                return Reply(
                    label,
                    declaration=MemoryChange(
                        request=basis.turn,
                        expected=owner.memory_revision,
                        action="EDIT",
                        target=ref,
                        zone=ctx.effective_zone_id,
                        changes=(instruction.choice(),),
                    ),
                )
            owner.memory_revision = uuid7()
            return Reply(label + "\n\n" + prompt, ref, owner.memory_revision)
        if not parent or parent.proposal_activity_ref != ref:
            return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
        await apply_chat(
            db,
            ctx,
            MemoryChange(
                request=basis.turn,
                expected=owner.memory_revision,
                action="EDIT",
                target=ref,
                zone=ctx.effective_zone_id,
                changes=() if removing else (instruction.choice(),),
                release=instruction.band if removing else None,
                confirm_erasure=removing,
            ),
            now,
            proposal=ChatApproval(intake, basis.turn, parent.turn_ref, actor),
        )
        return Reply(("Fatto. " if it else "Done. ") + label)
    if revision:
        subject = await period_subject(db, owner, revision, now)
        if not subject:
            return say(
                "Non trovo una sola attività con questa preferenza di base. Per quale attività vuoi cambiarla?",
                "I can't identify one activity with that default preference. Which activity do you mean?",
            )
        ref, name = subject
        if revision.replacement in exclusions(
            await subjects.activity_periods(db, owner, {ref}, now), now, now
        ):
            return blocked
        prior_label = describe(None, revision.previous, it)
        new = describe(None, revision.replacement, it)
        summary = (
            literal(name)
            + " · "
            + ("fascia di base" if it else "default time of day")
            + f" · {prior_label} → "
            + (new or ("nessuna preferenza" if it else "no preference"))
        )
        if not deciding:
            if revision.replacement:
                return Reply(
                    summary,
                    declaration=MemoryChange(
                        request=basis.turn,
                        expected=owner.memory_revision,
                        action="EDIT",
                        target=ref,
                        zone=ctx.effective_zone_id,
                        changes=(revision.change(),),
                    ),
                )
            owner.memory_revision = uuid7()
            prompt = (
                "Confermi la rimozione di questa sola fascia?"
                if it
                else "Remove just this time preference?"
            )
            return Reply(summary + "\n\n" + prompt, ref, owner.memory_revision)
        if not parent or parent.proposal_activity_ref != ref:
            return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
        await apply_chat(
            db,
            ctx,
            MemoryChange(
                request=basis.turn,
                expected=parent.proposal_revision,
                action="EDIT",
                target=ref,
                zone=ctx.effective_zone_id,
                changes=(revision.change(),),
                confirm_erasure=revision.replacement is None,
            ),
            now,
            proposal=ChatApproval(intake, basis.turn, parent.turn_ref, actor),
        )
        return Reply(("Fatto. " if it else "Done. ") + summary)
    title = choice.title if choice else target[2] if target else None
    selected = None
    live = None
    named = series_name(title) if title else None
    explicit_activity = activity_name(title) if title else None
    if shared:
        if (
            not relative
            or not referenced_choice(q.question, source=intake)
            or basis.operation is not Operation.PREFERENCE
            or q.parent != q.head
        ):
            raise MemoryConflictError
        if shared.preview_target:
            # The calendar already proved a single match. The owner repeats
            # that proof under lock before publishing any field.
            linked = await subjects.referenced(db, actor, (shared.preview_target, None))
            if not linked or isinstance(linked, subjects.Series):
                raise MemoryConflictError
            selected = linked
        else:
            # The slot may be busy even though the subject is unambiguous.
            selected = await subjects.on_day(db, ctx, shared.move.title, shared.move.day)
        if not selected:
            return say(*_UNIQUE_ACTIVITY)
    elif relative:
        if (
            not parent
            or parent.turn_ref != q.parent
            or q.parent != q.head
            or intake.text != q.question
            or basis.operation is not Operation.PREFERENCE
        ):
            return say("Non ho effettuato modifiche.", "No changes made.")
        bound = await previous_preference(db, owner, intake, q.parent)
        if not bound:
            return say("Non ho effettuato modifiche.", "No changes made.")
        if isinstance(bound, subjects.Series):
            live = bound
        else:
            selected = bound
    elif named:
        if cancelling or forgetting or deciding:
            return say("Non ho effettuato modifiche.", "No changes made.")
        found = await existing_series(
            db, owner, ctx.principal.auth_session_ref, intake, q.parent, named
        )
        if len(found) != 1:
            return series_question(it, clarify=bool(choice and named.title))
        live = found[0]
    elif title:
        title = explicit_activity or title
        matches = await subjects.activities(db, actor, title)
        if len(matches) != 1:
            return say(*_UNIQUE_ACTIVITY)
        selected = matches[0]
        if (
            choice
            and not explicit_activity
            and not deciding
            and not cancelling
            and await subjects.matching(db, actor, SeriesName(title), ctx.effective_zone_id)
        ):
            return Reply(
                "Per la preferenza intendi l\u2019attività o la serie?"
                if it
                else "Is the preference for the activity or the series?",
                clarify_series=True,
            )
    if choice and (selected or live):
        if live:
            ref, label_title = live.ref, ("Serie" if it else "Series") + " · " + literal(live.title)
        elif selected:
            ref, label_title = selected.activity_ref, literal(selected.title)
        else:
            raise MemoryConflictError
        known = await subjects.fields(
            db, owner, [(ref, live.kind if live else None)], now, changes=choice.fields()
        )
        scheduled = None
        if choice.date_phrase:
            accepted = parent.created_at if deciding and parent else now
            scheduled = starts_on(choice.date_phrase, accepted, ctx.effective_zone_id)
            if scheduled is None or scheduled <= now:
                return say(
                    "È cambiato il periodo o il fuso. Ripeti la preferenza.",
                    "The period or time zone changed. Please repeat your preference.",
                )
        denied = exclusions(known, now, now)
        if any(c.period in denied for c in choice.fields()):
            return blocked
        label = label_title + " · " + describe(choice.minutes, choice.period, it)
        if scheduled:
            if choice.cancel:
                existing = next(
                    (
                        r
                        for r in upcoming(known, now)
                        if r.since_at == scheduled and r.dimension == choice.cancel
                    ),
                    None,
                )
                if not existing:
                    return say(
                        "Non trovo questo cambio programmato. Nessuna modifica.",
                        "I can't find this scheduled change. Nothing changed.",
                    )
                label = label_title + " · " + _details(existing, it)
            label += _starting(scheduled, ctx.effective_zone_id, it)
        until = expiry(now, ctx.effective_zone_id) if choice.bounded else None
        if choice.exception or choice.exception_minutes:
            label += (" · base\n\n" if it else " · default\n\n") + describe(
                choice.exception_minutes, choice.exception, it
            )
        if until:
            label += (
                " · solo questa settimana" if it else " · this week only"
            ) + f" ({ctx.effective_zone_id})"
        if not deciding:
            if basis.operation is Operation.CORRECT and (
                not basis.permits(Operation.CORRECT, parent)
                or not parent
                or parent.proposal_activity_ref != ref
                or parent.proposal_revision != owner.memory_revision
            ):
                return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
            current = layers(known, scheduled or now, now)
            if choice.cancel:
                owner.memory_revision = uuid7()
                prompt = (
                    "Confermi di annullare solo questo cambio?"
                    if it
                    else "Cancel only this scheduled change?"
                )
                return Reply(label + "\n\n" + prompt, ref, owner.memory_revision)
            if not in_group and all(
                (field := current.get((change.weekly, change.dimension))) is not None
                and (not scheduled or field.since_at == scheduled)
                and field.disposition == change.operation
                and (field.minutes, field.period) == (change.minutes, change.period)
                and field.ends_at == (until if change.weekly else None)
                for change in choice.fields()
            ):
                return Reply(label)
            replacing = [
                _details(old, it) + (_through(old, it) if old.weekly else " · base")
                for change in choice.fields()
                if (old := current.get((change.weekly, change.dimension))) is not None
                and (old.minutes, old.period) != (change.minutes, change.period)
            ]
            if replacing:
                label += (" · sostituisce " if it else " · replaces ") + " · ".join(replacing)
            if q.parent != q.head or basis.operation not in {
                Operation.PREFERENCE,
                Operation.CORRECT,
            }:
                return say("Non ho effettuato modifiche.", "No changes made.")
            return Reply(
                label,
                declaration=MemoryChange(
                    request=basis.turn,
                    expected=owner.memory_revision,
                    action="EDIT",
                    target=ref,
                    series=live.kind if live else None,
                    changes=choice.fields(),
                    zone=ctx.effective_zone_id,
                    week_end=until,
                    scheduled_for=scheduled,
                ),
            )
        if parent is None:
            raise ValueError("Invalid local request state")
        if parent.proposal_activity_ref != ref:
            return say(
                "L'attività è cambiata. Non ho salvato nulla.",
                "The activity changed. Nothing saved.",
            )
        await apply_chat(
            db,
            ctx,
            MemoryChange(
                request=basis.turn,
                expected=parent.proposal_revision,
                action="EDIT",
                target=ref,
                changes=choice.fields(),
                zone=ctx.effective_zone_id,
                week_end=until,
                scheduled_for=scheduled,
                confirm_erasure=bool(choice.cancel),
            ),
            now,
            proposal=ChatApproval(intake, basis.turn, parent.turn_ref, actor),
        )
        if choice.cancel:
            return Reply(("Cambio annullato. " if it else "Change cancelled. ") + label)
        return Reply(("Preferenza salvata. " if it else "Preference saved. ") + label)
    if forgetting and selected:
        if not deciding:
            if not await inventory(db, owner, now, target=selected.activity_ref):
                return say(
                    "Non ho preferenze salvate per questa attività.",
                    "No saved preferences for this activity.",
                )
            owner.memory_revision = uuid7()
            prompt = (
                "Elimino tutte le preferenze di questa attività, compresi i divieti orari, le eccezioni e le versioni precedenti? Chat, appuntamenti e monitoraggi resteranno invariati. Confermi?"
                if it
                else "Delete all preferences for this activity, including time restrictions, exceptions and previous versions? Chats, events and monitors will remain unchanged. Confirm?"
            )
            return Reply(
                literal(selected.title) + "\n\n" + prompt,
                selected.activity_ref,
                owner.memory_revision,
            )
        if not parent or parent.proposal_activity_ref != selected.activity_ref:
            return say("Questa proposta non è più valida.", "This proposal is no longer valid.")
        await apply_chat(
            db,
            ctx,
            MemoryChange(
                request=basis.turn,
                expected=owner.memory_revision,
                action="FORGET",
                confirm_erasure=True,
                target=selected.activity_ref,
                zone=ctx.effective_zone_id,
            ),
            now,
            proposal=ChatApproval(intake, basis.turn, parent.turn_ref, actor),
        )
        return say(
            "Non conserverò preferenze per questa attività. La cronologia resta invariata.",
            "No preferences retained for this activity. History is unchanged.",
        )
    if not await current_knowledge(db, owner, now):
        raise MemoryConflictError
    if (
        selected
        and target
        and not inspecting
        and len(intake.segments) == 1
        and intake.segments[0].mode is Mode.DIRECT
        and q.parent == q.head
        and not q.excerpt
        and basis.operation is Operation.READ
        and target[1].startswith(
            (
                "quando preferisco fare",
                "when do i prefer to do",
                "when do i prefer doing",
                "quale preferenza vale per",
                "preferenze per",
                "preferences for",
            )
        )
    ):
        offers = await period_choices.suggestions(
            db, owner, now, ctx.effective_zone_id, target=selected.activity_ref
        )
        offer = next((x for x in offers if x.target == selected.activity_ref), None)
        if offer:
            owner.memory_revision = uuid7()
            label = literal(offer.name) + " · " + describe(None, offer.period, it)
            note = (
                f"Deduzione da {offer.count} scelte. Salvo questa fascia come preferenza di base per tutte le chat? Non sostituisce altre preferenze. Resterà anche se elimini la chat."
                if it
                else f"Inferred from {offer.count} choices. Save this time as the default across chats? It replaces no preferences and stays if you delete the chat."
            )
            return Reply(label + "\n\n" + note, offer.target, owner.memory_revision, offer.basis)
    if live:
        targets = [(live.ref, ("Serie" if it else "Series") + " · " + live.title, False)]
    else:
        targets = await inventory(
            db, owner, now, target=selected.activity_ref if selected else None, limit=101
        )
    duration_only = bool(
        target
        and target[1]
        in {"quanto tempo preferisco per", "quanto tempo dedicare a", "how long do i prefer for"}
    )
    period_only = bool(
        target
        and target[1]
        in {"quando preferisco fare", "when do i prefer to do", "when do i prefer doing"}
    )
    if inspecting:
        rows = await selected_rules(
            db,
            owner,
            [ref for ref, _, _ in targets[:100]],
            now,
            inspect=True,
            series=live.kind if live else None,
        )
    elif live:
        rows = await subjects.proposal_fields(
            db,
            owner,
            live.kind,
            live.ref,
            live.state,
            now,
            open_duration=not period_only,
            open_start=not duration_only,
        )
    elif selected:
        rows = await subjects.activity_fields(
            db,
            owner.account_ref,
            owner.self_person_ref,
            {selected.activity_ref},
            now,
            open_duration=not period_only,
            open_start=not duration_only,
            planning=False,
        )
    else:
        return None
    lines: list[str] = []
    grouped = subjects.by_subject(rows)
    for ref, name, retired in targets[:100]:
        display = snapshot(grouped.get((ref, live.kind if live else None), []), now)
        limits = [
            ("fascia esclusa" if it else "excluded time")
            + " · "
            + bands.BAND_NAMES[band][0 if it else 1]
            for band in display.excluded
        ]
        if not inspecting and not retired:
            future = [
                _details(r, it) + _starting(r.since_at, r.zone_id, it)
                for r in display.fields
                if r.since_at > now
            ]
            result = display.effective
            fields = [r for r in (result.minutes, result.period) if r]
            if not fields and not limits:
                if future:
                    return Reply(literal(name) + " · " + " · ".join(future))
                continue
            values = " · ".join(
                [
                    *(_details(r, it) + (_through(r, it) if r.weekly else "") for r in fields),
                    *limits,
                ]
            )
            return Reply(
                ("Preferenza attuale" if it else "Current preference")
                + f" · {literal(name)} · {values}"
                + ("\n\n" + " · ".join(future) if future else ""),
                preference_proof=PreferenceProof.capture(
                    ctx,
                    basis.turn,
                    ref,
                    live.kind if live else None,
                    live.state if live else None,
                    result,
                ),
            )
        for rule in display.fields:
            if rule.since_at > now:
                lines.append(
                    f"- {literal(name)} · {_details(rule, it)}{_starting(rule.since_at, rule.zone_id, it)}"
                )
                continue
            details = _details(rule, it) + (_through(rule, it) if rule.weekly else " · base")
            if retired:
                details += " · " + ("ritirata" if it else "retired")
            lines.append(
                f"- {literal(name)} · {details} · {rule.confirmed_at.astimezone(ZoneInfo(rule.zone_id)):%Y-%m-%d}"
            )
        lines.extend(f"- {literal(name)} · {value}" for value in limits)
    pause = ("Memoria sospesa. " if it else "Memory paused. ") if owner.memory_paused else ""
    if not lines:
        return Reply(
            pause
            + (
                "Non ho preferenze salvate per questa richiesta."
                if it
                else "No saved preferences match this request."
            )
        )
    return Reply(
        pause
        + ("Preferenze confermate" if it else "Confirmed preferences")
        + "\n\n"
        + "\n".join(lines[:100])
        + (" …" if len(lines) > 100 or len(targets) > 100 else "")
    )


def _starting(when: datetime, zone: str, it: bool) -> str:
    return (
        " · dal " if it else " · from "
    ) + f"{when.astimezone(ZoneInfo(zone)):%Y-%m-%d} ({zone})"


def _through(rule: Rule, it: bool) -> str:
    if not rule.ends_at:
        return ""
    through = rule.ends_at.astimezone(ZoneInfo(rule.zone_id)).date() - timedelta(days=1)
    return f" · {'fino al' if it else 'through'} {through} ({rule.zone_id})"


def _details(rule: Rule, it: bool) -> str:
    if rule.disposition == "MASK":
        if rule.dimension == "period":
            return "fascia sospesa" if it else "time preference suspended"
        return "durata sospesa" if it else "duration preference suspended"
    return describe(rule.minutes, rule.period, it)


async def applicable(
    db: AsyncSession,
    ctx: DanteContext,
    refs: set[UUID],
    day: date,
    now: datetime,
    it: bool,
    *,
    starts: dict[UUID, datetime] | None = None,
) -> dict[UUID, str]:
    """Resolve on the target day, or at each verified start for a comparison."""
    if not refs:
        return {}
    start, end = local_day_utc_bounds(day, ctx.effective_zone_id)
    if starts is not None:
        refs = {
            ref
            for ref in refs
            if (at := starts.get(ref)) is not None
            and at.utcoffset() is not None
            and max(start, now) <= at < end
        }
    if not refs or end <= now:
        return {}
    rows = await subjects.activity_fields(
        db,
        ctx.principal.account_ref,
        ctx.self_person_ref,
        refs,
        now,
        open_duration=True,
        open_start=True,
        planning=False,
    )
    result = {}
    for (ref, _), rules in subjects.by_subject(rows).items():
        if starts is None:
            periods = segments(rules, max(start, now), end, now)
            if len(periods) > 1:
                result[ref] = (
                    "preferenze variabili nella giornata"
                    if it
                    else "preferences vary during the day"
                )
                continue
            decision = periods[0][2]
        else:
            decision = resolve(rules, starts[ref], now)
        rule = declared(decision)
        if values := describe(rule.minutes, rule.period, it):
            result[ref] = values
    return result
