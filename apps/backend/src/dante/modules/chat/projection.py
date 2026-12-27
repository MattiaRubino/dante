"""C07-07 projection of authorized observations into Home parts."""

from dataclasses import dataclass, field
from datetime import datetime

from dante.modules.intelligence.application.turn_results import (
    Access,
    Context,
    Match,
    Receipt,
    compose,
)

from .contracts import Interval, LimitPart, OutcomePart, ReadPart, WatchPart, WatchView


@dataclass(frozen=True, slots=True)
class Presentation:
    parts: tuple[OutcomePart, ...] = field(repr=False)
    text: str = field(repr=False)


_CLOCK_LIMITS = {
    "missing_time": (
        "Con il cambio dell\u2019ora, questo orario non esiste. Quale altro orario vuoi usare?",
        "The clock change skips this time. What other time would you like to use?",
    ),
    "repeated_time": (
        "Con il cambio dell\u2019ora, questo orario si verifica due volte. Intendi la prima o la seconda?",
        "This time occurs twice when the clocks change. Do you mean the first or the second?",
    ),
}
_QUERY_LIMITS = {
    **_CLOCK_LIMITS,
    "duration_exceeds_window": (
        "La durata richiesta supera la fascia indicata.",
        "The requested duration exceeds the specified time window.",
    ),
    "duration": (
        "Quanti minuti consecutivi ti servono?",
        "How many consecutive minutes do you need?",
    ),
}
_WATCH = {
    **_CLOCK_LIMITS,
    "withdrawn": ("L'avviso è inattivo.", "The alert is inactive."),
    "window": (
        "L'avviso non è partito perché lo spazio c'è già.",
        "The alert was not started because a slot is already available.",
    ),
    "deadline": (
        "Fino a che ora vuoi che ricontrolli? Il controllo è inattivo.",
        "Until what time should I recheck? Monitoring is inactive.",
    ),
    "condition": (
        "In quale caso vuoi che ricontrolli?",
        "Under what condition should I check again?",
    ),
    "observation": (
        "Vuoi un avviso al rilevamento o un riepilogo finale?",
        "Would you like an alert on detection or a final summary?",
    ),
    "incomplete": (
        "Non ho attivato il controllo periodico.",
        "I have not started periodic checks.",
    ),
    "conditional": (
        "Per attivare i controlli, conferma in Notifiche → Monitoraggi.",
        "To start checks, confirm in Notifications → Monitoring.",
    ),
    "refused": ("L'attivazione è stata rifiutata.", "Activation was refused."),
    "access": ("Non posso attivare il controllo.", "I cannot start monitoring."),
    "reconcile": ("Non ho ancora conferma dell'attivazione.", "I cannot yet confirm activation."),
    "history_only": (
        "Il controllo era stato attivato. Lo stato attuale non è verificato.",
        "Monitoring was activated. Its current status is unverified.",
    ),
    "STOPPED": (
        "Il controllo era stato attivato e ora è fermo.",
        "Monitoring was activated and is now stopped.",
    ),
    "EXPIRED": ("Il controllo è scaduto.", "Monitoring has expired."),
    "REVOKED": ("Il controllo è stato revocato.", "Monitoring was revoked."),
    "FAILED": ("Il controllo non è riuscito.", "Monitoring failed."),
    "PUBLISHED": ("L'avviso è stato pubblicato.", "The alert was posted."),
}


def interval_text(left: datetime, right: datetime, *, separator: str = "-") -> str:
    """The first occurrence of a repeated local time also needs its offset."""
    if (
        left.date() != right.date()
        or left.utcoffset() != right.utcoffset()
        or any(
            t.replace(fold=0).utcoffset() != t.replace(fold=1).utcoffset() for t in (left, right)
        )
    ):
        return f"{left:%Y-%m-%d %H:%M %z} \u2013 {right:%Y-%m-%d %H:%M %z}"
    return f"{left:%Y-%m-%d %H:%M}{separator}{right:%H:%M}"


def present(
    ctx: Context,
    access: Access,
    now: datetime,
    matched: Match | None = None,
    receipt: Receipt | None = None,
) -> Presentation | None:
    outcome = compose(ctx, access, now, matched, receipt)
    if outcome is None:
        return None
    d = ctx.decision
    query = d.graph.parts[0]
    en = d.graph.intake.locale == "en"
    parts: list[OutcomePart] = []
    lines: list[str] = []
    read = outcome.reading
    intent = d.intent
    if read:
        window = None
        if read.span and intent:
            start, end = read.span
            window = Interval(start=start, end=end, zone=intent.zone)
            span = f"{interval_text(start, end)} ({intent.zone})"
            lines.append(
                f"You have {intent.duration_minutes} minutes free on {span}."
                if en
                else f"Hai {intent.duration_minutes} minuti liberi il {span}."
            )
        elif read.result == "NO_WINDOW" and intent:
            span = f"{interval_text(intent.window_start, intent.window_end)} ({intent.zone})"
            lines.append(
                f"No {intent.duration_minutes} consecutive minutes are free within {span}."
                if en
                else f"Non ci sono {intent.duration_minutes} minuti consecutivi liberi nella fascia {span}."
            )
        elif read.result == "DENIED":
            lines.append(
                "I cannot access the calendar." if en else "Non posso accedere al calendario."
            )
        else:
            lines.append(
                "I cannot verify the entire interval."
                if en
                else "Non riesco a verificare tutta la fascia."
            )
        parts.append(
            ReadPart(
                kind="availability",
                clause=query.ref,
                as_of=read.as_of,
                result=read.result,
                window=window,
            )
        )
    else:
        parts.append(
            LimitPart(
                kind="limit",
                clause=query.ref,
                as_of=now,
                reason="unavailable" if intent or d.alert_unavailable else "needs_input",
            )
        )
        if d.alert_unavailable:
            lines.append(_WATCH["access"][en])
        elif not intent and query.reason in _QUERY_LIMITS:
            lines.append(_QUERY_LIMITS[query.reason][en])
        else:
            lines.append(
                "I cannot verify that request." if en else "Non posso verificare la richiesta."
            )
    watch = d.part("watch")
    if watch and outcome.reason != "withheld":
        state = outcome.current
        view = None
        if state:
            view = WatchView(
                ref=state.ref,
                revision=state.revision,
                state=state.status,
                deadline=state.deadline,
                card_ref=None,
            )
        parts.append(
            WatchPart(
                kind="watch",
                clause=watch.ref,
                as_of=state.as_of if state else now,
                admission=outcome.admission,
                current=view,
            )
        )
        if state and state.status == "ACTIVE":
            cadence = state.cadence_minutes
            if not intent or not intent.conditional_request:
                return None
            deadline = intent.conditional_request.publish_before
            lines.append(
                f"I will check every {cadence} minutes until before {deadline:%Y-%m-%d %H:%M} ({intent.zone}). If I find a slot, I will post a single alert in Notifications. I will not move anything."
                if en
                else f"Ricontrollerò ogni {cadence} minuti fino a prima delle {deadline:%H:%M} del {deadline:%Y-%m-%d} ({intent.zone}). Se trovo spazio inserirò un solo avviso in Notifiche. Non sposterò nulla."
            )
        else:
            lines.append(_WATCH[state.status if state else outcome.reason][en])
    return Presentation(tuple(parts), " ".join(lines))
