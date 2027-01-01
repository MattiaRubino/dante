"""A private read for one additional slot. No action, schedule or recurrence mutation."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application import preference_language as forms
from dante.modules.intelligence.application.change_intent import as_day
from dante.modules.intelligence.application.timeline_intent import qualified
from dante.modules.intelligence.application.turn_graph import Intake, Mode
from dante.modules.memory import targets
from dante.modules.memory.admission import (
    SeriesName,
    detail_minutes,
    mentions_series,
    narrow_series,
    normalized,
    series_name,
    starts_on,
)
from dante.modules.memory.owner import current_knowledge
from dante.modules.memory.rules import BANDS, Resolution, resolve, segments
from dante.modules.temporal.availability import Question, Window, assess
from dante.platform.database.mappings.application_context import (
    AccountApplicationContextRow as Owner,
)
from dante.platform.database.mappings.chat import ActivityPreferenceRow as Rule
from dante.platform.time import local_day_utc_bounds

from .availability import free_windows, verified_basis
from .preference_reason import Proof as PreferenceProof
from .preferences import Reply, literal, series_question
from .projection import interval_text
from .series_reason import Proof

_DURATION = rf"({forms.AMOUNT})"
_HEADER = (
    r"(?:quando (?:posso|potrei|potremmo)|when (?:can|could) (?:i|we)) "
    r"(?:aggiungere|inserire|pianificare|programmare|add|schedule|plan) "
    r"(?:(?:una|un'altra|a|another|an extra) )?(?:sessione|occorrenza|session|occurrence)"
    r"\b"
)
_PREFIX = (
    _HEADER + rf"(?: (?:da|di|for) {_DURATION})? "
    r"(?:della |dell'|del |per |of |for |to )?"
)
_REQUEST = re.compile(
    _PREFIX + r"(.+?)"
    rf"(?: (?:da|di|per|for) {_DURATION})?"
    r" (?:il |on )?(oggi|domani|dopodomani|today|tomorrow|\d{4}-\d\d-\d\d|"
    r"luned[ìi]|marted[ìi]|mercoled[ìi]|gioved[ìi]|venerd[ìi]|sabato|domenica|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    rf"(?: (?:da|di|per|for) {_DURATION})?"
)


def addressed(source: Intake) -> bool:
    """Keep incomplete or inconsistent requests for a private series local."""
    text = normalized(source.text)
    start = re.match(_HEADER, text)
    return bool(start and mentions_series(text[start.end() :]))


@dataclass(frozen=True, slots=True)
class Request:
    subject: SeriesName
    day: date
    minutes: int | None


def recognize(
    source: Intake, prior: str | None = None, selected: tuple[str, ...] = ()
) -> Request | None:
    if len(source.segments) != 1 or source.segments[0].mode is not Mode.DIRECT:
        return None
    match = _REQUEST.fullmatch(normalized(prior or source.text))
    if not match:
        return None
    before, title, middle, day, last = match.groups()
    subject = series_name(title)
    if not subject or not subject.title or subject.invalid or qualified(title):
        return None
    if forms.unresolved_length(subject.title):
        return None
    lengths: list[int] = []
    for token in (before, middle, last):
        if token is not None:
            duration = forms.duration(token)
            if lengths or duration is None:
                return None
            lengths.append(duration)
    if prior and (amount := detail_minutes(source.text)):
        if lengths:
            return None
        lengths.append(amount)
    elif prior:
        selected = (*selected, source.text)
    if selected:
        subject = narrow_series(subject, selected)
        if not subject:
            return None
    zone = ZoneInfo(source.zone)
    today = source.accepted.astimezone(zone).date()
    try:
        if day[0].isdigit() or day in {"oggi", "domani", "dopodomani", "today", "tomorrow"}:
            target = as_day(day, today)
        else:
            instant = starts_on("from " + day, source.accepted, source.zone)
            if not instant:
                return None
            target = instant.astimezone(zone).date()
    except ValueError, OverflowError:
        return None
    if target < today or target == date.max:
        return None
    return Request(subject, target, lengths[0] if lengths else None)


def select_slot(
    free: tuple[tuple[datetime, datetime], ...],
    rules: list[Rule],
    request: Request,
    known: datetime,
    zone: ZoneInfo,
) -> Window | None:
    return selection(free, rules, request, known, zone)[0]


def selection(
    free: tuple[tuple[datetime, datetime], ...],
    rules: list[Rule],
    request: Request,
    known: datetime,
    zone: ZoneInfo,
) -> tuple[Window | None, bool]:
    """The first feasible start is the counterfactual without soft preferences."""
    first = None
    unit = timedelta(minutes=1)
    for left, right in free:
        for start, stop, decision in segments(rules, left, right, known):
            minutes, period = decision.values
            if not (duration := request.minutes or minutes):
                continue
            delta = duration * unit
            cursor = start.replace(second=0, microsecond=0)
            if cursor < start:
                cursor += unit
            if cursor >= stop or right - cursor < delta:
                continue
            if first is None:
                first = Window(cursor, cursor + delta)
            if not period:
                continue
            lo, hi = next(bounds for key, bounds in BANDS.items() if key == period)
            # At most one local day. Iterate UTC minutes only inside feasible
            # windows so gaps and both folds respect the calendar's actual clock.
            while cursor < stop and right - cursor >= delta:
                wall = cursor.astimezone(zone)
                if lo <= wall.hour * 60 + wall.minute < hi:
                    return Window(cursor, cursor + delta), cursor != first.start
                cursor += unit
    return first, False


async def answer(
    db: AsyncSession,
    ctx: DanteContext,
    owner: Owner,
    request: Request,
    now: datetime,
    until: datetime,
    it: bool,
    *,
    turn: UUID,
) -> Reply:
    unknown = Reply(
        "Non riesco a verificare tutta la fascia." if it else "I cannot verify the entire interval."
    )
    zone = ctx.effective_zone_id
    try:
        start, stop = local_day_utc_bounds(request.day, zone)
    except OverflowError, ValueError:
        return unknown
    start = max(start, now)
    if stop - start < timedelta(minutes=1):
        return unknown
    # Assess under the common Temporal fence before reading the matching
    # subject. A partial expansion cannot prove a free window.
    query = Question(Window(start, stop), 1, zone)
    evidence = await assess(db, ctx, query, until=until)
    if not verified_basis(ctx, query, evidence, until=until):
        return unknown
    matches = await targets.matching(db, owner.self_person_ref, request.subject, zone)
    if len(matches) != 1:
        return series_question(it, clarify=len(matches) > 1)
    (series,) = matches
    # A pause suppresses both optional dimensions. The calendar and the
    # request for an explicit duration remain independent of profile time.
    if not owner.memory_paused and not await current_knowledge(db, owner, now):
        return unknown
    try:
        rules = await targets.proposal_fields(
            db,
            owner,
            series.kind,
            series.ref,
            series.state,
            now,
            open_duration=request.minutes is None,
            open_start=True,
            require_subject=True,
        )
    except targets.StaleSeriesError:
        return unknown
    if request.minutes is None and not any(
        v.values[0] for _, _, v in segments(rules, start, stop, now)
    ):
        return Reply(
            "Quanti minuti consecutivi ti servono?"
            if it
            else "How many consecutive minutes do you need?",
            ask_minutes=True,
        )
    local = ZoneInfo(zone)
    available = tuple(
        (max(a, evidence.observed), b) for a, b in free_windows(evidence) if b > evidence.observed
    )
    choice, preferred = selection(available, rules, request, now, local)
    if not choice:
        return Reply(
            "Non trovo un intervallo adatto entro la giornata."
            if it
            else "No suitable interval within that day."
        )
    left, right = choice.start.astimezone(local), choice.end.astimezone(local)
    length = (choice.end - choice.start) // timedelta(minutes=1)
    span = interval_text(left, right, separator="\u2013")
    effective = resolve(rules, choice.start, now)
    decisive = Resolution(
        effective.minutes if request.minutes is None else None,
        effective.period if preferred else None,
    )
    return Reply(
        ("Serie" if it else "Series")
        + " · "
        + literal(series.title)
        + f" · {span} ({zone}) · {length} min",
        preference_proof=PreferenceProof.capture(
            ctx,
            turn,
            series.ref,
            series.kind,
            series.state,
            decisive,
            at=choice.start,
        ),
        slot_proof=Proof.capture(
            ctx,
            turn,
            series.kind,
            series.ref,
            series.state,
            choice.start,
            effective,
            uses_duration=request.minutes is None,
            preferred=preferred,
        ),
    )
