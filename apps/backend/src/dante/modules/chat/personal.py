"""Local declaration intake and revocable, request-specific projection."""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.memory import declarations, narrative
from dante.modules.memory.admission import normalized
from dante.modules.memory.owner import locked, record_source, retract_last_declaration
from dante.modules.memory.rules import Situation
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
    variable_home: bool = False
    running: bool = False
    friday: bool = False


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
    claim = declarations.statement(question)
    if claim:
        return Request(
            "declare", claim[0], value.endswith(("a casa dipende", "at home it depends"))
        )
    both = re.fullmatch(
        r"(?:a che ora pranzo (?:il )?venerdì|when do i have lunch on fridays) (in ufficio|a casa|at the office|at home)",
        value,
    )
    if both:
        return Request("recall", declarations.condition(both[1]), friday=True)
    match = re.fullmatch(
        r"(?:a che ora pranzo|when do i have lunch)(?: (in ufficio|a casa|il venerdì|at the office|at home|on fridays))?",
        value,
    )
    if match:
        return Request("recall", declarations.condition(match[1]))
    run = re.fullmatch(
        r"domani sarò (in ufficio|a casa)[.,] (?:trovami un posto per la corsa|vorrei correre) prima di pranzo",
        value,
    )
    if run:
        return Request("recall", declarations.condition(run[1]), running=True)
    return None


def unknown(it: bool) -> str:
    return "A che ora prevedi di pranzare?" if it else "What time are you planning to have lunch?"


async def handle(
    db: AsyncSession,
    owner: Owner,
    chat: Conversation,
    request: Request,
    turn: UUID,
    now: datetime,
    it: bool,
    creating: bool,
    question: str,
    parent: Turn | None,
) -> tuple[str, UUID | int | None]:
    def say(italian: str, english: str) -> tuple[str, None]:
        return (italian if it else english), None

    if request.kind == "exclude":
        return say(
            "Non aggiungo questo messaggio alla memoria. Resta nella chat.",
            "I won't add this message to memory. It stays in the chat.",
        )
    if not creating:
        await db.refresh(chat, ["isolated"])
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
                f"Vuoi che cerchi uno spazio per correre oggi prima del pranzo delle {clock}?",
                f"Would you like me to look for time to run today before lunch at {clock}?",
            )
            return answer, owner.memory_generation if not protected else None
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
    if chat.isolated:
        if request.kind == "recall":
            return unknown(it), None
        return say(
            "Questa chat è isolata. Puoi gestire la memoria nelle impostazioni.",
            "This chat is isolated. You can manage memory in settings.",
        )
    policy = await declarations.load(db, owner)
    if request.kind == "block_purchase":
        if not policy.purchases:
            await record_source(db, owner, turn, policy.model_copy(update={"purchases": True}), now)
        return say(
            "Non userò gli acquisti per costruire la tua memoria personale. La cronologia resta invariata.",
            "I won't use purchases to build your personal memory. Chat history is unchanged.",
        )
    enabled = policy.enabled and not policy.blocked and not owner.memory_paused
    if request.kind == "recall":
        # Persist only a fallback. Resolve the permitted reference again at delivery.
        return unknown(it), owner.memory_revision if enabled else None
    if not enabled or not request.condition:
        return say(
            "L'informazione resta in questa chat. Puoi gestire il riuso in Impostazioni → Memoria.",
            "This information stays in this chat. Manage reuse under Settings → Memory.",
        )
    if request.variable_home:
        policy = policy.model_copy(
            update={"pointers": tuple(p for p in policy.pointers if p.condition != "home")}
        )
    pointer = declarations.Pointer(condition=request.condition, chat=chat.chat_ref, turn=turn)
    await record_source(db, owner, turn, policy.revise(pointer), now)
    return say(
        "Terrò conto di questo orario quando è pertinente e la chat è disponibile. Puoi correggerlo in Memoria.",
        "I'll use this time when relevant while this chat is available. You can correct it in Memory.",
    )


async def project(
    db: AsyncSession, ctx: DanteContext, dest: Conversation, head: Turn
) -> str | None:
    it = head.request_language == "it"
    if (
        dest.deleted
        or dest.archived
        or dest.isolated
        or dest.account_ref != ctx.principal.account_ref
        or head.status != "completed"
        or head.model != "boundary"
        or head.answer != unknown(it)
    ):
        return None
    req = recognize(head.question)
    if not req or req.kind != "recall":
        return None
    await db.refresh(head, ["presentation_state"])
    stamp = presentation.stored(head.presentation_state).declaration_revision
    if not stamp:
        return None
    owner = await locked(db, ctx)
    if owner.memory_paused or owner.memory_revision != stamp:
        return None
    policy = await declarations.load(db, owner)
    if not policy.enabled or policy.blocked:
        return None
    if not req.condition and policy.rejected:
        return None
    wanted = {req.condition} if req.condition else {"office", "home"}
    if req.friday:
        wanted.add("friday")
    times = {}
    for pointer in policy.pointers:
        if pointer.condition not in wanted:
            continue
        row = await declarations.read_item(db, owner, pointer)
        if not row:
            # Unknown or inaccessible is not proof of compatibility.
            return None
        times[pointer.condition] = row.minute
    if not times or (not req.condition and len(times) != 2):
        return None
    if len(set(times.values())) != 1:
        if not req.friday:
            return None
        return (
            "Quale orario devo usare, quello del venerdì o quello del luogo in cui pranzi?"
            if it
            else "Which lunch time should I use, Friday's or the one for that location?"
        )
    minute = next(iter(times.values()))
    clock = f"{minute // 60:02}:{minute % 60:02}"
    scope = {
        "office": ("in ufficio", "at the office"),
        "home": ("a casa", "at home"),
        "friday": ("il venerdì", "on Fridays"),
        None: ("a casa e in ufficio", "at home and at the office"),
    }[req.condition if req.condition in times else "friday" if req.friday else None]
    if it:
        return f"Hai indicato che {scope[0]} pranzi alle {clock}." + (
            " Quanti minuti vuoi dedicare alla corsa?" if req.running else ""
        )
    return f"You said you have lunch at {clock} {scope[1]}."
