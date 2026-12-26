"""Read authorized day entries by literal evidence. Never infer eligibility or location."""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from itertools import permutations
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.memory.admission import read_scope
from dante.modules.memory.rules import application
from dante.modules.temporal import application as temporal
from dante.modules.temporal import availability, personal_plan, schedule
from dante.modules.temporal.availability_guard import lock_roots
from dante.platform.time import local_day_utc_bounds, resolve_local_time

from . import preferences
from .course_types import Option
from .temporal_gateway import placement
from .timeline_checks import window

COURSE_LABEL = re.compile(r"\b(?:corso|lezione|laboratorio|course|workshop|lesson)\b", re.I)
_ATTEND = re.compile(
    r"\b(?:posso (?:seguire|frequentare|fare|praticare|partecipare a)|can i (?:attend|take|do|join)|mostrami|show me)\b"
)
_LEVEL = re.compile(
    r"\b(?:(?:per|for) )?(?:(?:livello|level) ([^\W_]+)|([abc][12]|principianti|intermedio|avanzato|beginners?|intermediate|advanced))\b"
)
_PLACE = re.compile(r"(?:^| )(?P<prep>in|ad|a) (?P<name>[^\W\d_]+(?:[ '\-][^\W\d_]+)*)$")
_RESIDUAL = re.compile(
    r"\b(?:se|if|unless|non|not|no|senza|without|o|or|e|and|poi|then|ma|but|"
    r"per|for|mia|mio|my|domani|tomorrow|ieri|yesterday|online|alle|at|"
    r"nonostante|tranne|except|però|salva|save|confermo|confirm|prenota|book|sposta|move|cancella|delete)\b"
)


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


def schedule_time(item: temporal.TimelineItem, zone: str) -> availability.Window:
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


def overlap(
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


async def entries_for_day(
    db: AsyncSession, ctx: DanteContext, day: date, include: Callable[[str], bool]
) -> list[Entry]:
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
    items = [item for item in await window(db, ctx, day) if include(item.title)]
    # A materialized routine appears as an Activity in Timeline. Its
    # schedule links to the occurrence, not directly to the series. Resolve
    # only the requested activities, in one owner-scoped round trip.
    activities = {
        item.schedule_ref
        for item in items
        if not isinstance(item, temporal.TimelineExpectedOccurrenceItem)
        and getattr(item, "activity_ref", None)
    }
    occurrences = {
        x.schedule: x.occurrence
        for x in proof.occupied
        if x.schedule in activities and x.occurrence is not None
    }
    sources: dict[UUID, UUID] = {}
    if occurrences:
        refs = set(occurrences.values())
        rows = await db.execute(
            text("""
            SELECT o.occurrence_ref, o.source_native_ref
              FROM unnest(CAST(:refs AS uuid[])) AS wanted(ref)
              CROSS JOIN LATERAL dante.get_self_occurrence(:actor, wanted.ref) o
             WHERE o.occurrence_ref = wanted.ref AND NOT o.skipped
            """),
            {"actor": ctx.self_person_ref, "refs": list(refs)},
        )
        sources = {r.occurrence_ref: r.source_native_ref for r in rows}
        if sources.keys() != refs:
            raise IncompleteError
    for item in items:
        if isinstance(item, temporal.TimelineExpectedOccurrenceItem):
            raise IncompleteError
        subject, _ = placement(item, day, ZoneInfo(zone), occupancy=True)
        interval = schedule_time(item, zone)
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
        if item.schedule_ref in occurrences:
            series = sources[occurrences[item.schedule_ref]]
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
                overlap(key, interval, proof.occupied),
                getattr(item, "activity_ref", None),
                interval.start,
            )
        )
    return sorted(entries, key=lambda x: (x.start, x.end, x.key.subject))


@dataclass(frozen=True, slots=True)
class Query:
    day: date
    terms: tuple[str, ...] = field(repr=False)
    course: bool

    def matches(self, title: str) -> bool:
        normalized = " ".join(title.casefold().replace("\u2019", "'").split())
        # Level, place and optional subject each need their own span.
        # Trying each order of the three slots allows the earliest ending
        # match to be used without rejecting a later viable occurrence.
        if len(self.terms) not in (2, 3):
            return False
        patterns = [re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)") for term in self.terms]
        if self.course:
            patterns.append(COURSE_LABEL)
        if not all(pattern.search(normalized) for pattern in patterns):
            return False
        for order in permutations(patterns):
            cursor = 0
            for pattern in order:
                found = pattern.search(normalized, cursor)
                if not found:
                    break
                cursor = found.end()
            else:
                return True
        return False


def recognize(question: str, today: date) -> Query | None:
    """Bind the subject independently from the level, day and place.

    A course noun can stand for its established family. For all other
    subjects require a direct request and keep the volunteered title terms.
    """
    if any(ch in question for ch in "\r\n;"):
        return None
    value, _ = read_scope(question)
    if len(value) > 360 or not re.fullmatch(r"[\w ',\-]+", value):
        return None
    text, actions = _ATTEND.subn(" | ", value)
    text, days = re.subn(r"\b(?:oggi|today)\b", " | ", text)
    levels = list(_LEVEL.finditer(text))
    labels = COURSE_LABEL.findall(text)
    if actions > 1 or days != 1 or len(levels) != 1 or len(labels) > 1:
        return None
    course = bool(labels)
    if not course and not actions:
        return None
    level = levels[0][1] or levels[0][2]
    text = _LEVEL.sub(" # ", text)
    if _RESIDUAL.search(text) or _RESIDUAL.search(level):
        return None
    # Keep separators between proven slots. A leading place with no
    # delimiter ends only at an identifiable noun, never by guessing.
    text = re.sub(r"\b(?:a|an|the|un|una|la|il) +(?=#|" + COURSE_LABEL.pattern + ")", "", text)
    text = re.sub(
        r"((?:^| )(?:a|ad|in) [^|,#]+?) +(?=" + COURSE_LABEL.pattern + r")", r"\1 | ", text
    )
    place = None
    topic = None
    for part in re.split(r"[|,]", text):
        part = " ".join(part.split())
        if marker := _PLACE.search(part):
            if place is not None or re.search(r"\b(?:a|ad|in)\b", marker["name"]):
                return None
            place = marker["name"]
            part = part[: marker.start()]
        part = " ".join(part.replace("#", " ").split())
        if not part:
            continue
        if topic is not None:
            return None
        if course:
            if not COURSE_LABEL.search(part):
                return None
            before, after = (x.strip() for x in COURSE_LABEL.split(part))
            if before and (after or not re.search(r"\b(?:course|workshop|lesson)\b", part)):
                return None
            topic = before or after.removeprefix("di ")
        else:
            topic = re.sub(r"^(?:an|the|un|una|la|il) ", "", part)
        if topic and not re.fullmatch(r"[^\W_]+(?:[ '\-][^\W_]+)*", topic):
            return None
    if not place or topic is None or (not topic and not course):
        return None
    return Query(today, (level, place, topic) if topic else (level, place), course)


async def answer(db: AsyncSession, ctx: DanteContext, query: Query, it: bool) -> str:
    prompt = (
        "Che livello hai e dove ti trovi oggi?"
        if it
        else "What is your level and where are you today?"
    )
    try:
        entries = await entries_for_day(db, ctx, query.day, query.matches)
    except IncompleteError, personal_plan.ProtectedPlanError:
        # Never present a partial match as complete or invent unavailable times.
        return prompt
    if not entries:
        return prompt
    lines = [f"Timeline · {query.day} · {ctx.effective_zone_id}"]
    lines.extend(entry.label(it) for entry in entries)
    lines.append(
        "Solo voci riconosciute dal titolo. Posti non verificati. Nessuna modifica."
        if it
        else "Only entries identified by title. Seats unverified. No changes."
    )
    lines.append(prompt)
    return "\n\n".join(lines)
