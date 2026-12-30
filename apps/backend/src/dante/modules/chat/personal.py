"""Local declaration intake and revocable, request-specific projection."""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid5

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.turn_graph import Intake, Mode
from dante.modules.memory import declarations, habit_store, habits, narrative
from dante.modules.memory.admission import PreferenceSplit, normalized
from dante.modules.memory.owner import locked, restrict_purchases, retract_last_declaration
from dante.modules.memory.rules import Habit, Situation, Weekday
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn

from . import presentation


@dataclass(frozen=True, slots=True)
class Request:
    kind: Literal["declare", "recall", "block_purchase", "exclude", "retract", "daily", "gift"]
    condition: Situation | None = None
    habit: Habit = "lunch"
    activity: str | None = None
    weekday: Weekday | None = None
    declarations: habits.Bundle | None = None
    preference: PreferenceSplit | None = None


_PURCHASE_VETO = re.compile(
    r"(?:(?:ricordati di |per favore,? )?non (?:salvare|memorizzare|conservare|ricordare|registrare)"
    r"(?: in memoria)? i miei acquisti"
    r"|(?:please,? )?(?:don't|do not) (?:save|store|remember|record|keep) my purchases(?: in memory)?)"
)
_VETO = r"(?:non (?:salvare|memorizzare) questo|do not save this|don't (?:save|remember) this)"
_RETRACT = re.compile(rf"(?:(?:anzi|actually)[, ]+)?{_VETO}")
_EXCLUDE = re.compile(rf"(?:^|[.,;:!] *| (?:e|ma|and|but) ){_VETO}(?=$|[.,;:!]| (?:e|and) )")


def requires_local_handling(intake: Intake) -> bool:
    """Use only for an unresolved dialogue after all native routes had their turn."""
    # A time can be separated from its predicate by a sentence boundary.
    # This aggregate can only prevent disclosure, never authorize a write.
    return habits.contains_time_claim(
        " ".join(segment.text for segment in intake.segments if segment.mode is Mode.DIRECT)
    )


def recognize(question: str, *, has_parent: bool = False) -> Request | None:
    value = normalized(question)
    if "?" not in question and _PURCHASE_VETO.fullmatch(value):
        return Request("block_purchase")
    if (
        "?" not in question
        and not any(ch in question for ch in "\r\n")
        and _RETRACT.fullmatch(value)
    ):
        return Request("retract")
    # Keep line boundaries for inline exclusions. Only a standalone request
    # can refer back to the parent turn.
    if _EXCLUDE.search(normalized("; ".join(question.splitlines()))):
        return Request("exclude")
    if narrative.matches(question):
        return Request("daily")
    if narrative.gift(question):
        return Request("gift")
    claims = habits.bundle(question)
    if claims:
        return Request("declare", declarations=claims)
    joint = habits.combined(question, has_parent=has_parent)
    if joint:
        return Request("declare", declarations=joint.times, preference=joint.preference)
    query = habits.recall(question)
    if query:
        return Request("recall", query.condition, query.habit, weekday=query.weekday)
    if not any(ch in question for ch in "?\n\r;") and (follow := narrative.before_time(value)):
        context, boundary, subject = follow
        return Request("recall", context, boundary, activity=subject)
    return None


def unknown(it: bool, habit: Habit) -> str:
    if habit != "lunch":
        return "Qual è il tuo orario abituale?" if it else "What is your usual time?"
    return "A che ora prevedi di pranzare?" if it else "What time are you planning to have lunch?"


async def handle(
    db: AsyncSession,
    owner: Owner,
    chat: Conversation,
    request: Request,
    turn: UUID,
    now: datetime,
    it: bool,
    question: str,
    parent: Turn | None,
    ctx: DanteContext,
) -> tuple[str, UUID | int | Literal["register"] | None]:
    def say(italian: str, english: str) -> tuple[str, None]:
        return (italian if it else english), None

    if request.kind == "exclude":
        return say(
            "Non aggiungo questo messaggio alla memoria. Resta nella chat.",
            "I won't add this message to memory. It stays in the chat.",
        )
    if request.kind == "retract":
        if parent and await retract_last_declaration(db, owner, chat, parent, turn, now):
            # Keep the transcript and any independent calendar receipt,
            # without letting a later summary or edit readmit this evidence.
            await db.refresh(parent, ["presentation_state"])
            previous = presentation.stored(parent.presentation_state)
            parent.presentation_state = previous.model_copy(
                update={"summary_excluded": True, "memory_boundary": "excluded"}
            ).model_dump_json()
            return say(
                "Ho rimosso dalla memoria la dichiarazione appena fatta. Il messaggio resta nella chat.",
                "I removed your last statement from memory. The message stays in this chat.",
            )
        return say(
            "Non ho trovato una dichiarazione appena salvata e ancora invariata. Nessuna modifica.",
            "I couldn't identify an unchanged statement just saved. Nothing changed.",
        )
    if request.kind in ("daily", "gift"):
        # Also on the first turn. Isolation is server-owned and deferred
        # so legacy writes never need columns introduced in a later revision.
        await db.refresh(chat, ["isolated"])
        protected = (
            bool(chat.isolated or owner.memory_paused)
            or (await declarations.load(db, owner)).purchases
        )
        if request.kind == "daily":
            today = narrative.plan(question, exclude_purchases=protected)
            if not today:
                raise ValueError("unresolved_daily_intent")
            clock = f"{today.lunch_minute // 60:02}:{today.lunch_minute % 60:02}"
            answer, _ = say(
                f"Vuoi che cerchi uno spazio per {today.activity} oggi prima del pranzo delle {clock}?",
                f"Would you like me to look for time to {today.activity} today before lunch at {clock}?",
            )
            return answer, owner.memory_generation if today.purchase_reported else None
        if not protected and parent:
            await db.refresh(parent, ["presentation_state"])
        if (
            not protected
            and parent
            and presentation.stored(parent.presentation_state).daily_generation
            == owner.memory_generation
            and parent.turn_ref == chat.head_ref
            and parent.model == "boundary"
            and not (parent.quote_ref or parent.source_ref or parent.quotation)
            and (prior := narrative.plan(parent.question, exclude_purchases=False))
            and prior.purchase_reported
        ):
            return say(
                "In questa conversazione terrò conto che era un regalo. Non lo considero un oggetto a tua disposizione.",
                "I'll treat that purchase as a gift in this conversation. I won't assume it's available to you.",
            )
        return say(
            "Non aggiungo questa precisazione alla memoria.",
            "I won't add this clarification to memory.",
        )
    # Chat isolation fences conversational material and summaries. Personal
    # values are governed by the owner even when their explanation is absent.
    policy = await declarations.load(db, owner)
    if request.kind == "block_purchase":
        if not policy.purchases:
            await restrict_purchases(db, owner, turn, now)
        return say(
            "Non userò gli acquisti per costruire la tua memoria personale. La cronologia resta invariata.",
            "I won't use purchases to build your personal memory. Chat history is unchanged.",
        )
    if request.kind == "recall":
        enabled = not policy.excludes(request.habit)
        # Persist only a fallback. Resolve the permitted reference again at delivery.
        selection = await _select(db, ctx, owner, request, turn, policy) if enabled else None
        return unknown(it, request.habit), selection.basis if selection else None
    claims = request.declarations
    if not claims:
        raise ValueError("missing declarations")
    if any(policy.excludes(item.value.habit) for item in claims.items):
        return say(
            "L'informazione resta in questa chat. Puoi gestire il divieto in Profilo → Conoscenza personale.",
            "This information stays in this chat. Manage the restriction in Profile → Personal knowledge.",
        )
    if claims.conflict:
        return say(
            "Quale orario devo usare? Non ho salvato questi orari.",
            "Which time should I use? I haven't saved these times.",
        )
    if len(claims.values) > 1:
        return (
            "Terrò conto di questi orari quando sono pertinenti."
            if it
            else "I'll use these times when relevant."
        ), "register"
    answer, _ = say(
        "Terrò conto di questo orario quando è pertinente.",
        "I'll use this time when relevant.",
    )
    return answer, "register"


@dataclass(frozen=True, slots=True, repr=False)
class _Selection:
    times: dict[Situation, int]
    basis: UUID


async def _select(
    db: AsyncSession,
    ctx: DanteContext,
    owner: Owner,
    req: Request,
    turn: UUID,
    policy: declarations.Policy,
) -> _Selection | None:
    if policy.excludes(req.habit):
        return None
    selected: set[Situation] = set()
    if req.condition:
        selected.add(req.condition)
    if req.weekday:
        selected.add(req.weekday)
    # A refused comparison must not affect retrieval, even for an old
    # explanation. An independent usual time can still answer the question.
    common = not selected and policy.allows_common_time(req.habit)
    requested: set[Situation] = selected or ({"usual", "office", "home"} if common else {"usual"})
    available = await habit_store.with_origin_state(db, owner, req.habit, requested)
    # Do not silently drop a missing day or location from a joint question.
    wanted = selected.copy()
    if not selected and "usual" in available:
        wanted.add("usual")
    if not wanted and common:
        wanted.update(("office", "home"))
    if not wanted or not wanted.issubset(available):
        return None
    if len(wanted) > 1 and not policy.allows_joint_read(
        tuple(available[k][0] for k in sorted(wanted))
    ):
        return None
    times = {key: available[key][0].minute for key in wanted}
    versions = tuple(
        (key, row.entry_ref, row.revision, row.generation, row.semantic_version, linked)
        for key in sorted(wanted)
        for row, linked in (available[key],)
    )
    key_parts = (
        "habit-read/v1",
        ctx.principal.account_ref,
        ctx.self_person_ref,
        ctx.principal.auth_session_ref,
        ctx.effective_zone_id,
        req.habit,
        req.condition,
        req.weekday,
        versions,
    )
    return _Selection(times, uuid5(turn, repr(key_parts)))


_CLOCK_REASON = re.compile(
    r"(?:perch[éeè]|come mai|per quale motivo|why)"
    r"(?: (?:alle |at )?(?P<hour>[01]?[0-9]|2[0-3])[:.](?P<minute>[0-5][0-9]))?"
)


def reason_requested(text: str) -> bool:
    return bool(_CLOCK_REASON.fullmatch(normalized(text)))


async def explain(
    db: AsyncSession, ctx: DanteContext, turn: UUID, basis: UUID, question: str, it: bool
) -> str | None:
    """Only for a direct, authorized parent in the current branch."""
    match = _CLOCK_REASON.fullmatch(normalized(question))
    if not match:
        return None
    parent = await db.get(Turn, turn)
    if not parent:
        return None
    req = recognize(parent.question)
    if (
        not req
        or req.kind != "recall"
        or parent.answer != unknown(parent.request_language == "it", req.habit)
    ):
        return None
    owner = await locked(db, ctx)
    selected = await _select(db, ctx, owner, req, turn, await declarations.load(db, owner))
    if not selected or selected.basis != basis or len(set(selected.times.values())) != 1:
        return None
    if match["hour"] and int(match["hour"]) * 60 + int(match["minute"]) != next(
        iter(selected.times.values())
    ):
        return None
    return _render(
        Request("recall", req.condition, req.habit, weekday=req.weekday), selected.times, it
    )


async def project(
    db: AsyncSession, ctx: DanteContext, dest: Conversation, head: Turn
) -> str | None:
    it = head.request_language == "it"
    if (
        dest.deleted
        or dest.archived
        or dest.account_ref != ctx.principal.account_ref
        or head.status != "completed"
        or head.model != "boundary"
        or head.chat_ref != dest.chat_ref
        or head.quote_ref
        or head.quotation
        or head.source_ref
    ):
        return None
    req = recognize(head.question)
    if not req or req.kind != "recall" or head.answer != unknown(it, req.habit):
        return None
    await db.refresh(head, ["presentation_state"])
    binding = presentation.stored(head.presentation_state)
    if not (binding.habit_basis or binding.declaration_revision):
        return None
    owner = await locked(db, ctx)
    if not binding.habit_basis and owner.memory_revision != binding.declaration_revision:
        return None
    selected = await _select(db, ctx, owner, req, head.turn_ref, await declarations.load(db, owner))
    if not selected or (binding.habit_basis and selected.basis != binding.habit_basis):
        return None
    return _render(req, selected.times, it)


def _render(req: Request, times: dict[Situation, int], it: bool) -> str | None:
    if len(set(times.values())) != 1:
        if not req.weekday:
            return None
        return (
            f"Quale orario devo usare, quello {'della' if req.weekday == 'sunday' else 'del'} {habits.WEEKDAYS[req.weekday]} o quello del luogo?"
            if it
            else f"Which time should I use, {req.weekday.title()}'s or the one for that location?"
        )
    minute = next(iter(times.values()))
    clock = f"{minute // 60:02}:{minute % 60:02}"
    scopes: dict[Situation | None, tuple[str, str]] = {
        "office": ("in ufficio", "at the office"),
        "home": ("a casa", "at home"),
        "usual": ("di solito", "usually"),
        None: ("a casa e in ufficio", "at home and at the office"),
    }
    scopes.update(habits.DAY_LABELS.items())
    scope = scopes[
        req.condition if req.condition in times else "usual" if "usual" in times else req.weekday
    ]
    verb = {
        "lunch": ("pranzi", "have lunch"),
        "wake": ("ti svegli", "wake up"),
        "rise": ("ti alzi", "get up"),
        "breakfast": ("fai colazione", "have breakfast"),
        "dinner": ("ceni", "have dinner"),
        "bedtime": ("vai a letto", "go to bed"),
    }[req.habit]
    if it:
        question = ""
        if req.activity:
            subject = (
                "alla " + req.activity[3:]
                if req.activity.startswith("la ")
                else "a " + req.activity
            )
            question = f" Quanti minuti vuoi dedicare {subject}?"
        return f"Hai indicato che {scope[0]} {verb[0]} alle {clock}." + question
    question = (
        f" How many minutes do you want to set aside for {req.activity}?" if req.activity else ""
    )
    if "usual" in times:
        return f"You said you usually {verb[1]} at {clock}." + question
    return f"You said you {verb[1]} at {clock} {scope[1]}." + question
