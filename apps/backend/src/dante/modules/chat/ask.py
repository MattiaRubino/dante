"""Read-only Home questions. Only a complete, unambiguous request can start a read."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from dante.context.contracts import DanteContext
from dante.modules.intelligence.application.private_read import ReadDecision, ReadOperation
from dante.modules.intelligence.contracts.policy import PolicyBoundary, PolicyDecisionOutcome
from dante.modules.intelligence.contracts.semantic_query import (
    SemanticQueryStatus,
    SemanticRecordSet,
)
from dante.modules.memory.admission import read_scope
from dante.platform.time import local_day_utc_bounds

from .contracts import problem
from .preferences import applicable, literal
from .temporal_gateway import TemporalGateway, request_for


@dataclass(frozen=True)
class Ask:
    day: date | None
    kind: str
    after: int = 0
    before: int = 1440
    preferences: bool = False

    @property
    def operation(self) -> ReadOperation:
        choice = {
            "agenda": ReadOperation.DAY,
            "activity": ReadOperation.ACTIVITIES,
            "event": ReadOperation.EVENTS,
            "free": ReadOperation.AVAILABILITY,
            "session": ReadOperation.SESSIONS,
            "follow": ReadOperation.CLARIFICATION,
        }.get(self.kind)
        if choice is None:
            raise problem("session", 403)
        return choice


_DAYS = "oggi|domani|dopodomani|ieri|stasera|today|tomorrow|yesterday|tonight|[0-9]{4}-[0-9]{2}-[0-9]{2}"
_WHEN = re.compile(rf"\b({_DAYS})\b")
_HOUR = r"([01]?\d|2[0-3])(?:[:.]([0-5]\d))?"
_TIME = re.compile(
    rf"(?:^| )(dopo|prima|dalle|alle|after|before|from|at) (?:le |delle |dell[']|della )?{_HOUR}(?: (?:alle|to|until) {_HOUR})?$"
)
_READS = {
    "agenda": r"(?:(?:che )?cosa (?:ho|c'è|c'e|devo fare|ho da fare)|cos'ho|che (?:impegni|appuntamenti|programmi) ho|ho (?:impegni|appuntamenti)|(?:quali sono )?(?:i miei )?(?:impegni|appuntamenti)|agenda|timeline|calendario|what do i have|what's on my (?:calendar|schedule|agenda)|what is on my (?:calendar|schedule)|my (?:calendar|schedule)|do i have any (?:appointments|plans))(?: in (?:agenda|programma|calendario)| sulla timeline| scheduled| on my calendar)?",
    "activity": r"(?:(?:che|quali) )?(?:(?:le )?mie )?attività(?: ho)?|(?:what |which |my )?activities(?: do i have)?",
    "event": r"(?:(?:che|quali) )?(?:i miei )?eventi(?: ho)?|(?:what |which |my )?events(?: do i have)?",
    "session": r"(?:(?:che|quali|quante) )?(?:(?:le )?mie )?sessioni(?: ho(?: fatto| registrato)?)?|storico (?:delle )?sessioni|(?:what |which |my |how many )?sessions(?: did i (?:record|do|have))?|session history",
    "free": r"(?:quando |a che ora )?(?:sono liber[oa]|ho tempo(?: libero)?)|(?:che |quali )?(?:spazi|buchi) (?:liberi )?ho|disponibilità|tempo libero|(?:when )?am i (?:free|available)|free time|availability",
}


def parse_ask(
    question: str, today: date, prior: date | None, *, prior_kind: str | None = "agenda"
) -> Ask | None:
    text, allow_preferences = read_scope(question)
    if len(text) > 240:
        return None
    text = re.sub(
        r"^(?:per favore |puoi |please )?(?:mostrami |mostra |dimmi |fammi vedere |show me |tell me )?",
        "",
        text,
    )
    qualified = re.search(r" (?:con (?:le )?mie preferenze|with my preferences)$", text)
    if qualified:
        text = text[: qualified.start()].strip(" ,")
    days = _WHEN.findall(text)
    if len(days) > 1:
        return None
    token = days[0] if days else ""
    if token:
        text = re.sub(rf"\b(?:(?:di|per|on|il) )?{token}\b", "", text)
    text = " ".join(text.strip(" ,").split())
    lower = 1080 if token in {"stasera", "tonight"} else 0
    upper = 1440
    text = text.replace("prima delle ", "prima ").replace("prima dell'", "prima ")
    match = _TIME.search(text)
    if match:
        which, h, m, h2, m2 = match.groups()
        clock = int(h) * 60 + int(m or 0)
        if which in {"prima", "before"}:
            upper = clock
        else:
            lower = clock
            if which in {"alle", "at"}:
                upper = lower + 1
        if h2:
            upper = int(h2) * 60 + int(m2 or 0)
        text = text[: match.start()].strip()
    if text in {"e", "and", ""} and (match or (token and (prior or text))):
        kind = prior_kind
    else:
        kind = next((key for key, pattern in _READS.items() if re.fullmatch(pattern, text)), "")
    if not kind:
        return None
    if qualified and kind not in {"agenda", "activity"}:
        return Ask(None, kind)
    if match and (
        (h2 and which not in {"dalle", "from"})
        or (not h2 and which in {"alle", "at"} and kind == "free" and not token and not prior)
    ):
        return Ask(None, kind)
    if not token:
        day = prior
    elif token[0].isdigit():
        try:
            day = date.fromisoformat(token)
        except ValueError:
            day = None
    else:
        day = today + timedelta(
            days={"ieri": -1, "yesterday": -1, "domani": 1, "tomorrow": 1, "dopodomani": 2}.get(
                token, 0
            )
        )
    return Ask(
        day if lower < upper and day not in (date.min, date.max) else None,
        kind,
        lower,
        upper,
        bool(qualified) and allow_preferences,
    )


def clock(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def gaps(rows: list[tuple[int, int]], lower: int, upper: int) -> list[str]:
    cursor = lower
    result = []
    for start, end in sorted(rows):
        if start > cursor:
            result.append(f"{clock(cursor)}-{clock(min(start, upper))}")
        cursor = max(cursor, end)
        if cursor >= upper:
            break
    if cursor < upper:
        result.append(f"{clock(cursor)}-{clock(upper)}")
    return result


def render(
    payload: SemanticRecordSet,
    ask: Ask,
    zone: str,
    it: bool,
    account_zone: str,
    preferences: dict[UUID, str] | None = None,
) -> str:
    if ask.day is None:
        raise ValueError("Invalid local request state")
    day = ask.day
    heading = f"**{day.strftime('%d/%m/%Y') if it else day.isoformat()} · {zone}**"
    if account_zone != zone:
        heading += f" (account · {account_zone})"
    rows = [{f.name: f.value for f in r.fields} for r in payload.records]
    items: list[tuple[int, str]] = []
    busy = []
    uncertain = False
    for row in rows:
        kind = "free" if ask.kind == "free" else row["kind"]
        if ask.kind not in {"agenda", "free", kind} and not (
            kind == "routine" and ask.kind == "activity"
        ):
            continue
        if kind == "session":
            left, right = row["start"], row["end"]
            if not (isinstance(left, datetime) and isinstance(right, datetime)):
                raise ValueError("Invalid local request state")
            if (
                right.date() == day
                and (
                    right.hour * 3600
                    + right.minute * 60
                    + right.second
                    + right.microsecond / 1000000
                )
                <= ask.after * 60
            ):
                continue
            minute = left.hour * 60 + left.minute
            if minute >= ask.before:
                continue
            state = str(row["state"])
            label = (
                {"finished": "conclusa", "paused": "in pausa", "running": "in corso"}[state]
                if it
                else state
            )
            info = f"{left:%H:%M}-{right:%H:%M} · {row['minutes']} min · {label}"
        elif row["form"] == "clock":
            start, end = row["start"], row["end"]
            if not (isinstance(start, int) and isinstance(end, int)):
                raise ValueError("Invalid local request state")
            if start >= ask.before or end <= ask.after:
                continue
            busy.append((start, end))
            minute = start
            info = f"{clock(start)}-{clock(end)}"
        else:
            minute = -1
            form = str(row["form"])
            uncertain = True
            labels = (
                {
                    "expected": "attesa, senza orario pianificato",
                    "morning": "mattina",
                    "afternoon": "pomeriggio",
                    "evening": "sera",
                    "day": "giornata intera",
                    "fold": "cambio d'ora",
                }
                if it
                else {"expected": "expected, unscheduled", "day": "all day", "fold": "clock change"}
            )
            info = labels.get(form, form)
            if "label" in row:
                info += " " + str(row["label"])
            if ask.after or ask.before != 1440:
                info += " (orario da verificare)" if it else " (check time)"
        if ask.kind != "free":
            line = f"{info} · {literal(str(row['title']))}"
            ref = row.get("ref")
            if preferences and isinstance(ref, UUID) and ref in preferences:
                line += (" · Preferenza " if it else " · Preference ") + preferences[ref]
            items.append((minute, line))
    if ask.kind == "free":
        a, b = local_day_utc_bounds(day, zone)
        if uncertain or b - a != timedelta(days=1):
            return (
                heading
                + "\n\n"
                + (
                    "La giornata contiene impegni senza orario preciso o un cambio d'ora. Non posso confermare gli intervalli liberi."
                    if it
                    else "Imprecise times or a clock change prevent confirming free intervals."
                )
            )
        slots = gaps(busy, ask.after, ask.before)
        label = (
            "Intervalli senza impegni nella Timeline attuale"
            if it
            else "Gaps in the current Timeline"
        )
        return (
            heading
            + "\n\n"
            + label
            + "\n\n"
            + (", ".join(slots[:60]) or ("Nessuno" if it else "None"))
            + (" …" if len(slots) > 60 else "")
        )
    if not items:
        empty = (
            ("Nessuna sessione registrata" if it else "No recorded sessions")
            if ask.kind == "session"
            else (
                "Nessun impegno corrispondente nella Timeline"
                if it
                else "No matching Timeline entries"
            )
        )
        return heading + "\n\n" + empty + "."
    label = (
        ("Sessioni registrate" if it else "Recorded sessions")
        if ask.kind == "session"
        else ("In programma" if it else "Scheduled")
    )
    if len(items) > 60:
        label += f" (60/{len(items)})"
    return (
        heading + "\n\n" + label + "\n\n" + "\n".join("- " + line for _, line in sorted(items)[:60])
    )


async def ask_day(
    db: AsyncSession,
    ctx: DanteContext,
    ask: Ask,
    access: ReadDecision,
    now: datetime,
    it: bool,
    account_zone: str,
) -> tuple[str, date | None]:
    if not ask.day:
        return (
            "Quale giorno e fascia oraria intendi?"
            if it
            else "Which day and time range do you mean?"
        ), None
    scope = access.request
    if (
        access.outcome is not PolicyDecisionOutcome.ALLOW
        or access.boundary is not PolicyBoundary.CONTEXT_EXPOSURE
        or scope.operation is not ask.operation
        or scope.account != ctx.principal.account_ref
        or scope.session != ctx.principal.auth_session_ref
        or scope.subject != ctx.self_person_ref
        or (
            ask.preferences and scope.operation not in {ReadOperation.DAY, ReadOperation.ACTIVITIES}
        )
    ):
        raise problem("session", 403)
    req = request_for(scope.work, ask.day, ctx.effective_zone_id, ask.operation)
    outcome = await TemporalGateway(db, ctx, ask.day, req, now, ask.operation).execute(req)
    if outcome.status != SemanticQueryStatus.SUCCEEDED or not isinstance(
        outcome.payload, SemanticRecordSet
    ):
        return (
            "Non riesco a leggere la Timeline adesso. Riprova."
            if it
            else "I can't read the Timeline right now. Try again."
        ), None
    preferences = None
    if ask.preferences:
        refs = set()
        for row in outcome.payload.records:
            fields = {f.name: f.value for f in row.fields}
            ref = fields.get("ref")
            if fields.get("kind") == "activity" and isinstance(ref, UUID):
                refs.add(ref)
        preferences = await applicable(db, ctx, refs, ask.day, now, it)
    return render(
        outcome.payload, ask, ctx.effective_zone_id, it, account_zone, preferences
    ), ask.day
