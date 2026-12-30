"""Read-only course comparisons from protected Timeline schedules."""

import re
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.timeline_intent import one_off_minutes
from dante.modules.memory.admission import read_scope
from dante.modules.temporal import personal_plan
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.titles import title_key

from . import preferences, presentation
from .contracts import ChatSend, problem
from .course_types import CoursePage, Review
from .timeline_titles import COURSE_LABEL, Entry, IncompleteError, entries_for_day

_RELATIVE = re.compile(
    r"(?:(?:quell[oa]|l'opzione|la proposta) (dopo|prima di|prima)"
    r"|(?:the )?(?:one|option) (after|before)) (.{1,256})"
)
_ARTICLE = re.compile(r"^(?:(?:il|lo|la|i|gli|le|the) |l')")
_BEFORE = re.compile(r"^(?:del |dello |della |dei |degli |delle |dell')")


def _reference_keys(phrase: str, *, contracted: bool) -> frozenset[str]:
    # Preserve both readings when the article might belong to the title.
    bare = (_BEFORE if contracted else _ARTICLE).sub("", phrase, count=1)
    return frozenset(title_key(key) for key in (phrase, bare) if key)


_IT_DAYS = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_EN_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_WEEKDAY = {
    name: index
    for index, (it, en) in enumerate(zip(_IT_DAYS, _EN_DAYS, strict=True))
    for name in (it, it.replace("ì", "i"), en.casefold())
}
_CHOICE = re.compile(
    r"(?:la|il|the) (prim[oa]|second[oa]|first|second)(?: corso| course)?"
    r"(?:,? (?:ma |but )?(?:on )?(" + "|".join(_WEEKDAY) + r"))?"
)


@dataclass(frozen=True)
class Request:
    kind: Literal["list", "compare", "choose", "before", "after", "duration"]
    day: date | None = None
    reverse: bool = False
    position: int = 0
    weekday: int | None = None
    minutes: int = 0
    prices: tuple[Decimal, Decimal] | None = None
    allow_preferences: bool = True
    anchors: frozenset[str] = field(default=frozenset(), repr=False)


def recognize(question: str, today: date, *, linked: bool) -> Request | None:
    value, allow_preferences = read_scope(question)
    if linked:
        price = r"(\d{1,6}(?:[.,]\d{1,2})?)\s*(?:euro|eur|€)"
        amounts = re.fullmatch(
            r"(?:il primo|the first)(?: costa| costs)? "
            + price
            + r",? (?:e |and )?(?:il secondo|the second)(?: costa| costs)? "
            + price,
            value,
        )
        if amounts:
            return Request(
                "compare",
                allow_preferences=allow_preferences,
                prices=(
                    Decimal(amounts[1].replace(",", ".")),
                    Decimal(amounts[2].replace(",", ".")),
                ),
            )
    listing = re.fullmatch(
        r"(quali (?:corsi|lezioni|laboratori) ho|mostrami (?:i corsi|le lezioni|i laboratori)|"
        r"quale corso scelgo|show (?:my )?courses|which course should i choose)"
        r"(?: (?:il |on )?(oggi|domani|today|tomorrow|\d{4}-\d\d-\d\d))?"
        r"(,? (?:in ordine inverso|in reverse order))?"
        # This entire path is read-only. A restriction can narrow it, never
        # grant a move, a reservation or persistence of a new preference.
        r"(?:[?.,!]? (?:non spostare|non modificare|do not move|do not change) [\w '\u2019\-]{1,100})?",
        value,
    )
    if listing:
        day = None
        token = listing[2]
        if token:
            with suppress(ValueError):
                day = (
                    date.fromisoformat(token)
                    if token[0].isdigit()
                    else today + timedelta(days=int(token in {"domani", "tomorrow"}))
                )
        compare = listing[1].startswith(("quale", "which"))
        return Request(
            "compare" if compare else "list",
            day,
            bool(listing[3]),
            allow_preferences=allow_preferences,
        )
    choose = _CHOICE.fullmatch(value)
    if choose and (linked or "corso" in value or "course" in value):
        return Request(
            "choose",
            position=1 + int(choose[1].startswith("second")),
            weekday=_WEEKDAY.get(choose[2]),
        )
    if linked and (minutes := one_off_minutes(question)) is not None:
        return Request("duration", minutes=minutes)
    if linked and _single_line(question) and (relative := _RELATIVE.fullmatch(value)):
        direction = relative[1] or relative[2]
        return Request(
            "before" if direction in {"prima", "prima di", "before"} else "after",
            anchors=_reference_keys(relative[3], contracted=direction == "prima"),
            allow_preferences=allow_preferences,
        )
    return None


def _single_line(text: str) -> bool:
    return not any(c in text for c in "\r\n;")


def _anchor(title: str, keys: frozenset[str]) -> bool:
    return bool(keys) and title_key(" ".join(title.replace("\u2019", "'").split())) in keys


async def _entries(
    db: AsyncSession, ctx: DanteContext, day: date, anchors: frozenset[str] = frozenset()
) -> list[Entry]:
    return await entries_for_day(
        db, ctx, day, lambda title: bool(COURSE_LABEL.search(title)) or _anchor(title, anchors)
    )


def relative_option(req: Request, page: CoursePage, entries: list[Entry]) -> Entry | None:
    anchors = [e for e in entries if _anchor(e.title, req.anchors)]
    if len(anchors) != 1 or req.kind not in {"after", "before"}:
        return None
    options = [e for e in entries if e.key in page.options]
    if len(options) != len(page.options) or {e.key for e in options} != set(page.options):
        return None
    anchor = anchors[0]
    matches = [
        e
        for e in options
        if e.key != anchor.key
        and (e.start >= anchor.end if req.kind == "after" else e.end <= anchor.start)
    ]
    return matches[0] if len(matches) == 1 else None


async def _page(db: AsyncSession, c: Conversation, q: ChatSend, zone: str) -> Turn | date | None:
    """A common day permits a fresh read, never a choice between old orders."""
    groups = (
        await db.execute(
            text("""
        WITH RECURSIVE chain AS (
          SELECT turn_ref,parent_ref FROM dante.chat_turn WHERE chat_ref=:chat AND turn_ref=:tip
          UNION ALL
          SELECT t.turn_ref,t.parent_ref FROM dante.chat_turn t
          JOIN chain ON chain.parent_ref=t.turn_ref WHERE t.chat_ref=:chat
        ), pages AS (
          SELECT t.turn_ref, CAST(t.timeline_action AS jsonb) AS page
          FROM chain JOIN dante.chat_turn t USING(turn_ref)
          WHERE t.chat_ref=:chat AND t.status='completed'
           AND (CAST(:quote AS uuid) IS NULL OR t.turn_ref=:quote)
        )
        SELECT page->>'day' AS day, page->>'zone' AS zone,
               CASE WHEN count(*)=1 THEN min(turn_ref::text)::uuid END AS ref
          FROM pages WHERE page->>'state'='course_list'
          GROUP BY 1,2 LIMIT 2
        """),
            {"chat": c.chat_ref, "tip": q.parent, "quote": q.quote},
        )
    ).all()
    if len(groups) != 1:
        if q.quote:
            raise problem("quote")
        return None
    (group,) = groups
    if group.ref is None:
        if group.zone == zone and group.day and not q.quote:
            with suppress(ValueError):
                return date.fromisoformat(group.day)
        return None
    row: Turn | None = await db.scalar(
        select(Turn)
        .where(Turn.chat_ref == c.chat_ref, Turn.turn_ref == group.ref)
        .execution_options(populate_existing=True)
    )
    if q.quote and (
        not row
        or not row.answer
        or not q.excerpt
        or row.answer.find(q.excerpt) < 0
        or row.answer.find(q.excerpt) != row.answer.rfind(q.excerpt)
    ):
        raise problem("quote")
    return row


type Result = tuple[str, CoursePage | Review | None]


async def _show(
    db: AsyncSession,
    ctx: DanteContext,
    day: date,
    entries: list[Entry],
    revision: int,
    request: Request,
    it: bool,
    now: datetime,
) -> Result:
    options = [e for e in entries if COURSE_LABEL.search(e.title)]
    if not options:
        return (
            "Non trovo corsi identificabili dal titolo in Timeline. Qual è il titolo esatto?"
            if it
            else "I can't identify courses by title in Timeline. What is the exact title?"
        ), None
    if len(options) > 2 or len({o.key.subject for o in options}) != len(options):
        return (
            "Ci sono più possibilità. Quali due titoli vuoi confrontare?"
            if it
            else "There are several possibilities. Which two titles should I compare?"
        ), None
    if request.reverse:
        options.reverse()
    rules = (
        await preferences.applicable(
            db,
            ctx,
            {e.activity for e in options if e.activity},
            day,
            now,
            it,
            starts={e.activity: e.starts_at for e in options if e.activity},
        )
        if request.kind == "compare" and request.allow_preferences
        else {}
    )
    lines = [f"Timeline · {day} · {ctx.effective_zone_id}"]
    for i, entry in enumerate(options, 1):
        name = "Corso" if it else "Course"
        rule = rules.get(entry.activity) if entry.activity else None
        note = (" · preferenza salvata " if it else " · saved preference ") + rule if rule else ""
        if request.prices:
            note += f" · {request.prices[i - 1]:.2f} EUR"
        lines.append(f"**{name} {i}** · {entry.label(it)}{note}")
    if request.kind == "compare" and len(options) == 2:
        if options[0].start != options[1].start:
            first = 1 if options[0].start < options[1].start else 2
            lines.append(
                f"Il corso {first} inizia prima del corso {3 - first}."
                if it
                else f"Course {first} starts earlier than course {3 - first}."
            )
        if request.prices:
            a, b = request.prices
            cheaper = 1 if a < b else 2
            if a == b:
                lines.append(
                    "I prezzi che mi hai indicato sono uguali."
                    if it
                    else "The prices you gave me are equal."
                )
            else:
                delta = abs(a - b)
                lines.append(
                    f"Con i prezzi che mi hai indicato, il corso {cheaper} costa {delta:.2f} EUR in meno del corso {3 - cheaper}."
                    if it
                    else f"At the prices you gave me, course {cheaper} costs {delta:.2f} EUR less than course {3 - cheaper}."
                )
        else:
            lines.append(
                "Non conosco i prezzi. Quanto costano i due corsi?"
                if it
                else "I don't know the prices. How much does each cost?"
            )
    lines.append(
        "Solo voci riconosciute dal titolo. Posti non verificati. Nessuna modifica."
        if it
        else "Only entries identified by title. Seats unverified. No changes."
    )
    page = CoursePage(
        day=day,
        zone=ctx.effective_zone_id,
        revision=revision,
        options=tuple(o.key for o in options),
    )
    return "\n\n".join(lines), page


async def answer(
    db: AsyncSession,
    ctx: DanteContext,
    idle: int,
    c: Conversation,
    q: ChatSend,
    parent: Turn | None,
    surface: UUID | None,
    req: Request,
    now: datetime,
) -> Result:
    it = q.language == "it"
    zone = ctx.effective_zone_id
    revision = c.revision + int(c.head_ref is not None)
    # Admission has checked the global head for optimistic concurrency and
    # the selected parent for ancestry. A sibling can never supply a quote,
    # an implicit price order or an instruction to this read-only operation.
    if (
        (q.source and (req.kind != "list" or not req.day))
        or (q.head != q.parent and q.parent is not None and parent is None)
        or (q.quote and (req.kind == "duration" or req.day or req.kind == "list"))
    ):
        raise problem("quote" if q.quote else "conflict")
    clarify = (
        (
            "A quale elenco ti riferisci? Cita un corso nell\u2019elenco che hai visto."
            if it
            else "Which list do you mean? Quote a course in the list you saw."
        ),
        None,
    )
    withdrawn = (
        (
            "Ho identificato la voce precedente, ma non risulta più con gli stessi dati. Puoi indicarmi la lezione aggiornata?"
            if it
            else "I identified the earlier entry but its details are no longer current. Which updated lesson do you mean?"
        ),
        None,
    )
    try:
        if req.kind == "duration":
            try:
                review = Review.model_validate_json(
                    parent.timeline_action if parent and parent.timeline_action else ""
                )
            except ValueError:
                return clarify
            if review.zone != zone:
                return clarify
            selected = [e for e in await _entries(db, ctx, review.day) if e.key == review.option]
            if len(selected) != 1:
                return withdrawn
            length = selected[0].end - selected[0].start
            if req.minutes != length:
                return (
                    f"La lezione in agenda dura {length} minuti. La richiesta di {req.minutes} minuti non coincide con questa durata. Preferenze e appuntamenti invariati."
                    if it
                    else f"The scheduled lesson lasts {length} minutes. {req.minutes} minutes does not match the full lesson. Preferences and appointments unchanged."
                ), review
            return (
                "La durata coincide. Preferenze e appuntamenti invariati."
                if it
                else "The duration matches. Preferences and appointments unchanged."
            ), review
        if req.day and 1 < req.day.year < 9999:
            return await _show(
                db, ctx, req.day, await _entries(db, ctx, req.day), revision, req, it, now
            )
        if req.kind == "list" or req.day or (req.kind == "compare" and not q.parent):
            return (
                "Per quale data? Indicala come AAAA-MM-GG." if it else "Which date? Use YYYY-MM-DD."
            ), None
        # A price answer can name the two positions of the immediately
        # preceding comparison. It cannot pick an arbitrary older page.
        if req.prices and not q.quote:
            if not parent or not parent.timeline_action or not parent.question:
                return clarify
            prior = recognize(parent.question, now.astimezone(ZoneInfo(zone)).date(), linked=True)
            if not prior or prior.kind != "compare":
                return clarify
            try:
                CoursePage.model_validate_json(parent.timeline_action)
            except ValueError:
                return clarify
            row = parent
        else:
            anchor = await _page(db, c, q, zone)
            if isinstance(anchor, date) and req.kind == "choose":
                # Never copy old labels, prices or preference annotations.
                current, fresh = await _show(
                    db,
                    ctx,
                    anchor,
                    await _entries(db, ctx, anchor),
                    revision,
                    Request("list"),
                    it,
                    now,
                )
                return (clarify[0] + "\n\n" + current if fresh else current), fresh
            if not isinstance(anchor, Turn):
                return clarify
            row = anchor
        page = CoursePage.model_validate_json(row.timeline_action or "")
        if page.zone != zone or page.revision > c.revision:
            return clarify
        day = page.day
        entries = await _entries(db, ctx, day, req.anchors)
        if req.kind == "compare":
            if set(page.options) != {e.key for e in entries if COURSE_LABEL.search(e.title)}:
                return withdrawn
            if req.prices:
                if len(page.options) != 2 or not surface:
                    return clarify
                expected = presentation.course_manifest(c, row, ctx, surface, page)
                shown = await presentation.resolve_display(
                    db, ctx, idle, c, row, surface, None, 2, expected
                )
                if shown != 1:
                    message, fresh = await _show(
                        db,
                        ctx,
                        day,
                        entries,
                        revision,
                        Request("compare", allow_preferences=req.allow_preferences),
                        it,
                        now,
                    )
                    return (
                        "Non posso verificare l'ordine dei prezzi. "
                        if it
                        else "I can't verify the order of the prices. "
                    ) + message, fresh
                by_key = {e.key: e for e in entries}
                entries = [by_key[k] for k in page.options]
            return await _show(db, ctx, day, entries, revision, req, it, now)
        if req.kind in {"after", "before"}:
            match = relative_option(req, page, entries)
            if not match:
                return clarify
            picked = match
        else:
            index = None
            if surface:
                expected = presentation.course_manifest(c, row, ctx, surface, page)
                index = await presentation.resolve_display(
                    db, ctx, idle, c, row, surface, None, req.position, expected
                )
            if index is None:
                result, fresh = await _show(
                    db, ctx, day, entries, revision, Request("list"), it, now
                )
                prefix = (
                    "Non posso verificare l\u2019ordine che hai visto. "
                    if it
                    else "I can't verify the order you saw. "
                )
                return prefix + result, fresh
            original = page.options[index]
            matches = [e for e in entries if e.key == original]
            if len(matches) != 1:
                return withdrawn
            picked = matches[0]
        if req.weekday is not None and day.weekday() != req.weekday:
            weekday = (_IT_DAYS if it else _EN_DAYS)[req.weekday]
            if day.weekday() > req.weekday:
                return (
                    f"Quale {weekday} intendi? Indicami la data."
                    if it
                    else f"Which {weekday}? Please give the date."
                ), None
            day += timedelta(days=req.weekday - day.weekday())
            alternatives = [
                e
                for e in await _entries(db, ctx, day)
                if picked.key.series
                and e.key.series == picked.key.series
                and COURSE_LABEL.search(e.title)
            ]
            if len(alternatives) != 1:
                name = preferences.literal(picked.title)
                return (
                    f"Ho identificato {name}. Non posso collegare una lezione a {weekday} {day}. Quali sono la data e l\u2019ora esatte?"
                    if it
                    else f"I identified {name}. I can't link it to a lesson on {weekday} {day}. What are the exact date and time?"
                ), None
            picked = alternatives[0]
        result = f"{day} · {zone} · {picked.label(it)}"
        result += (
            "\n\nPosti non verificati. Nessuna prenotazione o modifica."
            if it
            else "\n\nSeats unverified. No booking or changes."
        )
        return result, Review(page=row.turn_ref, option=picked.key, day=day, zone=zone)
    except IncompleteError, personal_plan.ProtectedPlanError:
        return (
            "Non posso verificare tutti gli orari nella Timeline. Puoi precisare data, ora e fuso della lezione?"
            if it
            else "I can't verify all Timeline times. What is the lesson date, time and time zone?"
        ), None
