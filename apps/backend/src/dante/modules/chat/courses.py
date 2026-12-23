"""Read-only course comparisons from protected Timeline schedules."""

import re
from contextlib import suppress
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.memory.admission import read_scope
from dante.modules.memory.rules import application
from dante.modules.temporal import application as temporal
from dante.modules.temporal import availability, personal_plan, schedule
from dante.modules.temporal.availability_guard import lock_roots
from dante.platform.database.mappings.chat import ChatConversationRow as Conversation
from dante.platform.database.mappings.chat import ChatTurnRow as Turn
from dante.platform.time import local_day_utc_bounds, resolve_local_time

from . import preferences, presentation
from .contracts import ChatSend, problem
from .course_types import CoursePage, Option, Review
from .temporal_gateway import placement
from .timeline_checks import window

_LABEL = re.compile(r"\b(?:corso|lezione|laboratorio|course|workshop|lesson)\b", re.I)
_SHIFT = {"turno del pomeriggio", "turno pomeridiano", "afternoon shift"}


@dataclass(frozen=True)
class Request:
    kind: Literal["list", "compare", "choose", "after", "duration"]
    day: date | None = None
    reverse: bool = False
    position: int = 0
    friday: bool = False
    minutes: int = 0
    prices: tuple[Decimal, Decimal] | None = None
    allow_preferences: bool = True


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
    choose = re.fullmatch(
        r"(?:la|il|the) (prim[oa]|second[oa]|first|second)(?: corso| course)?(,? (?:ma |but |on )?(?:venerdì|venerdi|friday))?",
        value,
    )
    if choose and (linked or choose[2] or "corso" in value or "course" in value):
        return Request(
            "choose", position=1 + int(choose[1].startswith("second")), friday=bool(choose[2])
        )
    if value in {
        "quella dopo il turno del pomeriggio",
        "quello dopo il turno del pomeriggio",
        "the one after the afternoon shift",
    }:
        return Request("after")
    duration = re.fullmatch(
        r"(?:anzi,? |actually,? )?([1-9]\d{0,3})(?: minuti| minutes)?,? (?:solo (?:per )?questa volta|just this once)",
        value,
    )
    if duration and linked:
        return Request("duration", minutes=int(duration[1]))
    return None


@dataclass(frozen=True)
class Entry:
    key: Option
    title: str
    start: int
    end: int
    overlap: bool
    activity: UUID | None
    starts_at: datetime

    def label(self, it: bool) -> str:
        suffix = (" · sovrapposizione" if it else " · overlap") if self.overlap else ""
        return f"{preferences.literal(self.title)} · {self.start // 60:02}:{self.start % 60:02}-{self.end // 60:02}:{self.end % 60:02} · {self.end - self.start} min{suffix}"


class IncompleteError(Exception):
    pass


def _lesson_time(item: temporal.TimelineItem, zone: str) -> availability.Window:
    """Read the actual Schedule, independently of any calendar comparison."""
    if isinstance(item, temporal.TimelineExpectedOccurrenceItem):
        raise IncompleteError
    value = item.placement if isinstance(item, temporal.TimelineScheduledOccurrenceItem) else item
    if isinstance(
        value,
        (
            schedule.FloatingLocalIntervalPlacement,
            temporal.TimelineFloatingLocalActivityItem,
            temporal.TimelineFloatingLocalEventItem,
        ),
    ):
        try:
            return availability.Window(
                resolve_local_time(value.starts_local_at, zone),
                resolve_local_time(value.ends_local_at, zone),
            )
        except ValueError as exc:
            raise IncompleteError from exc
    if (
        isinstance(
            value,
            (
                schedule.NamedZoneLocalIntervalPlacement,
                temporal.TimelineNamedZoneLocalActivityItem,
                temporal.TimelineNamedZoneLocalEventItem,
            ),
        )
        and value.resolved_start_at is not None
        and value.resolved_end_at is not None
    ):
        return availability.Window(value.resolved_start_at, value.resolved_end_at)
    if isinstance(
        value,
        (
            schedule.AbsoluteIntervalPlacement,
            temporal.TimelineAbsoluteActivityItem,
            temporal.TimelineAbsoluteEventItem,
        ),
    ):
        return availability.Window(value.starts_at, value.ends_at)
    raise IncompleteError


def _overlap(
    key: Option,
    interval: availability.Window,
    occupied: tuple[availability.Occupation, ...],
) -> bool:
    # Never substitute a different revision or duration for the selected lesson.
    matches = [x for x in occupied if x.schedule == key.schedule]
    if len(matches) != 1 or matches[0].state != key.state_ref or matches[0].interval != interval:
        raise IncompleteError
    return any(
        x.schedule != key.schedule
        and application(interval.start, interval.end, x.interval.start, x.interval.end).overlaps
        for x in occupied
    )


async def _entries(db: AsyncSession, ctx: DanteContext, day: date) -> list[Entry]:
    zone = ctx.effective_zone_id
    left, right = local_day_utc_bounds(day, zone)
    if right - left != timedelta(days=1):
        raise IncompleteError
    roots = await lock_roots(db, ctx.self_person_ref)
    proof = await availability.personal_day(db, ctx, day)
    if (
        not proof
        or proof.roots != roots
        or proof.account != ctx.principal.account_ref
        or proof.session != ctx.principal.auth_session_ref
        or proof.display_zone != zone
        or proof.request != availability.Question(availability.Window(left, right), 1, zone)
    ):
        raise IncompleteError
    entries = []
    for item in await window(db, ctx, day):
        if not (_LABEL.search(item.title) or item.title.casefold() in _SHIFT):
            continue
        if isinstance(item, temporal.TimelineExpectedOccurrenceItem):
            raise IncompleteError
        subject, _ = placement(item, day, ZoneInfo(zone), occupancy=True)
        interval = _lesson_time(item, zone)
        start, end = interval.start - left, interval.end - left
        minute = timedelta(minutes=1)
        if (
            not application(interval.start, interval.end, left, right).fully_covered
            or start % minute
            or end % minute
        ):
            raise IncompleteError
        series = (
            item.source_native_ref
            if isinstance(item, temporal.TimelineScheduledOccurrenceItem)
            else getattr(item, "event_ref", None)
        )
        key = Option(
            subject=subject,
            schedule=item.schedule_ref,
            state_ref=item.placement_material_state_ref,
            series=series,
        )
        entries.append(
            Entry(
                key,
                item.title,
                start // minute,
                end // minute,
                _overlap(key, interval, proof.occupied),
                getattr(item, "activity_ref", None),
                interval.start,
            )
        )
    return sorted(entries, key=lambda x: (x.start, x.end, x.key.subject))


async def _pages(db: AsyncSession, c: Conversation, q: ChatSend) -> list[Turn]:
    # Carry ids only. A second possible list is enough to require clarification.
    ids = list(
        await db.scalars(
            text("""
        WITH RECURSIVE chain AS (
          SELECT turn_ref,parent_ref FROM dante.chat_turn WHERE chat_ref=:chat AND turn_ref=:tip
          UNION ALL
          SELECT t.turn_ref,t.parent_ref FROM dante.chat_turn t
          JOIN chain ON chain.parent_ref=t.turn_ref WHERE t.chat_ref=:chat
        )
        SELECT t.turn_ref FROM chain JOIN dante.chat_turn t USING(turn_ref)
        WHERE t.chat_ref=:chat AND t.status='completed'
         AND (CAST(:quote AS uuid) IS NULL OR t.turn_ref=:quote)
         AND CAST(t.timeline_action AS jsonb)->>'state'='course_list'
        LIMIT 2
    """),
            {"chat": c.chat_ref, "tip": q.parent, "quote": q.quote},
        )
    )
    rows = (
        list(
            await db.scalars(
                select(Turn).where(Turn.chat_ref == c.chat_ref, Turn.turn_ref.in_(ids))
            )
        )
        if len(ids) == 1
        else []
    )
    if q.quote and (
        not rows
        or not rows[0].answer
        or not q.excerpt
        or rows[0].answer.find(q.excerpt) < 0
        or rows[0].answer.find(q.excerpt) != rows[0].answer.rfind(q.excerpt)
    ):
        raise problem("quote")
    return rows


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
    options = [e for e in entries if _LABEL.search(e.title)]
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
    page = CoursePage(
        day=day,
        zone=ctx.effective_zone_id,
        revision=revision,
        options=tuple(o.key for o in options),
    )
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
    lines = [f"Timeline · {day} · {page.zone}"]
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
            pages = [parent]
        else:
            pages = await _pages(db, c, q)
        if len(pages) != 1:
            return clarify
        row = pages[0]
        page = CoursePage.model_validate_json(row.timeline_action or "")
        if page.zone != zone or page.revision > c.revision:
            return clarify
        day = page.day
        entries = await _entries(db, ctx, day)
        if req.kind == "compare":
            if set(page.options) != {e.key for e in entries if _LABEL.search(e.title)}:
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
        if req.kind == "after":
            shifts = [e for e in entries if e.title.casefold() in _SHIFT]
            if len(shifts) != 1 or not set(page.options).issubset({e.key for e in entries}):
                return clarify
            matches = [e for e in entries if e.key in page.options and e.start >= shifts[0].end]
            if len(matches) != 1:
                return (
                    "Quale lezione e quale orario del turno intendi?"
                    if it
                    else "Which lesson and shift time do you mean?"
                ), None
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
        if req.friday and day.weekday() != 4:
            if day.weekday() > 4:
                return (
                    "Quale venerdì intendi? Indicami la data."
                    if it
                    else "Which Friday? Please give the date."
                ), None
            day += timedelta(days=4 - day.weekday())
            alternatives = [
                e
                for e in await _entries(db, ctx, day)
                if picked.key.series
                and e.key.series == picked.key.series
                and _LABEL.search(e.title)
            ]
            if len(alternatives) != 1:
                name = preferences.literal(picked.title)
                return (
                    f"Ho identificato {name}. Non posso collegare una lezione a venerdì {day}. Quali sono la data e l\u2019ora esatte?"
                    if it
                    else f"I identified {name}. I can't link it to a lesson on Friday {day}. What are the exact date and time?"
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
