"""Local declaration intake and revocable, request-specific projection."""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.memory import declarations, habit_store, habits, narrative
from dante.modules.memory.admission import normalized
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


def recognize(question: str) -> Request | None:
    value = normalized(question)
    if "?" not in question and value in {
        "ricordati di non salvare i miei acquisti",
        "non salvare i miei acquisti",
        "don't remember my purchases",
        "do not save my purchases",
    }:
        return Request("block_purchase")
    if (
        "?" not in question
        and "\n" not in question
        and re.fullmatch(
            r"(?:(?:anzi|actually)[, ]+)?(?:non (?:salvare|memorizzare) questo|do not save this|don't (?:save|remember) this)",
            value,
        )
    ):
        return Request("retract")
    if re.search(
        r"(?:^|[.,;] )(?:non salvare questo|non memorizzare questo|do not save this|don't remember this)(?:$|[.,;:])",
        value,
    ):
        return Request("exclude")
    if narrative.matches(question):
        return Request("daily")
    if narrative.gift(question):
        return Request("gift")
    claim = habits.statement(question)
    if claim:
        return Request("declare", claim.condition, claim.habit)
    query = habits.recall(question)
    if query:
        return Request("recall", query.condition, query.habit, weekday=query.weekday)
    if not any(ch in question for ch in "?\n\r;"):
        follow = re.fullmatch(
            r"(?:domani sarò|tomorrow i(?: will|'ll) be) (in ufficio|a casa|at the office|at home)[.,] "
            r"(?:trovami un posto per|vorrei|find time for|i(?: want to|'d like to)) (.+) (?:prima di pranzo|before lunch)",
            value,
        )
        if follow and (subject := narrative.activity(follow[2])):
            context: Situation = (
                "office" if follow[1] in ("in ufficio", "at the office") else "home"
            )
            return Request("recall", context, activity=subject)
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
    enabled = not policy.excludes(request.habit)
    if request.kind == "recall":
        # Persist only a fallback. Resolve the permitted reference again at delivery.
        return unknown(it, request.habit), owner.memory_revision if enabled else None
    if not enabled or not request.condition:
        return say(
            "L'informazione resta in questa chat. Puoi gestire il divieto in Profilo → Conoscenza personale.",
            "This information stays in this chat. Manage the restriction in Profile → Personal knowledge.",
        )
    answer, _ = say(
        "Terrò conto di questo orario quando è pertinente.",
        "I'll use this time when relevant.",
    )
    return answer, "register"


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
    stamp = presentation.stored(head.presentation_state).declaration_revision
    if not stamp:
        return None
    owner = await locked(db, ctx)
    if owner.memory_revision != stamp:
        return None
    policy = await declarations.load(db, owner)
    if policy.excludes(req.habit):
        return None
    selected: set[Situation] = set()
    if req.condition:
        selected.add(req.condition)
    if req.weekday:
        selected.add(req.weekday)
    requested: set[Situation] = selected or (
        {"usual", "office", "home"} if req.habit == "lunch" else {"usual"}
    )
    available = {p.condition: p for p in await habit_store.current(db, owner, req.habit, requested)}
    # Do not silently drop a missing day or location from a joint question.
    wanted = selected.copy()
    if not selected and "usual" in available:
        wanted.add("usual")
    if not wanted and not selected and req.habit == "lunch":
        wanted.update(("office", "home"))
    if not wanted or not wanted.issubset(available):
        return None
    if len(wanted) > 1 and not policy.allows_joint_read(tuple(available[k] for k in wanted)):
        return None
    times = {key: available[key].minute for key in wanted}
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
