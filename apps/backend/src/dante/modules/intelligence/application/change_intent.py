"""Explicit bilingual Timeline edits. No identifiers or approval fields from text."""

import re
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict

from . import duration_language, preference_language
from .timeline_intent import (
    _CLOCK,
    _DAY,
    ambiguous_title,
    calendar_pointer,
    minute_value,
    parse,
    qualified,
)

Kind = Literal[
    "outcome",
    "link",
    "unlink",
    "move",
    "resize",
    "rename",
    "remind",
    "silence",
    "remove",
    "delete",
    "start",
    "pause",
    "resume",
    "end",
    "record",
    "correct",
    "erase",
    "missed",
    "reopen",
    "routine",
    "skip",
    "delete_occurrence",
    "delete_series",
    "pause_series",
    "resume_series",
    "end_series",
    "intention",
    "schedule",
    "create",
]


class Change(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    kind: Kind
    title: str
    event: bool = False
    day: date | None = None
    target: date | None = None
    minute: int | None = None
    minutes: int | None = None
    occurrence_count: int | None = None
    until_exclusive: date | None = None
    calendar_years: int | None = None
    value: str = ""
    dependent: str = ""


_NAME = r"(?P<title>[^;<>\x00-\x1f?!\x60]{1,160}?)"
_TYPE = r"(?:(?:l['\u2019]|la |il |the )?(?P<noun>evento|event|attività|attivita|activity) )?"
_WHEN = rf" (?:(?:il|di|da|dal|on|from) )?(?P<day>{_DAY})"
_AT = rf" (?:alle|at|to) (?P<clock>{_CLOCK})"
_FOR = (
    r" (?:a |per |di |to |for )?"
    rf"(?:(?P<minutes>\d{{1,5}}) (?:minuti|min|minutes)|(?P<duration>{duration_language.AMOUNT}))"
)
_ITEM = _TYPE + _NAME + _WHEN
_SESSION = r"(?:la |the )?(?:sessione|session) (?:di |per |for )?"
_REAL = r"(?:la |the )?(?:registrazione|sessione|recording|session) (?:di |per |for )?"
_SERIES = r"(?:la |the )?(?:routine|serie|series) "
_EDGE = _NAME + r' "(?P<value>[^";<>]{1,160})" (?:prima di|before) "(?P<dependent>[^";<>]{1,160})"'
_WEEKDAYS = (
    "lunedì",
    "martedì",
    "mercoledì",
    "giovedì",
    "venerdì",
    "sabato",
    "domenica",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
_FREQUENCY = (
    r"(?P<value>ogni giorno|ogni settimana|daily|weekly|(?:ogni|every) (?P<weekday>"
    + "|".join(_WEEKDAYS)
    + r"))"
)
_RULES: tuple[tuple[Kind, str], ...] = (
    ("link", r"(?:aggiungi dipendenza nel piano|add dependency in plan) " + _EDGE),
    ("unlink", r"(?:rimuovi dipendenza nel piano|remove dependency in plan) " + _EDGE),
    (
        "outcome",
        r"(?:registra risultato|record outcome) "
        + _NAME
        + _WHEN
        + r" (?P<value>completato|parziale|completed|partial)",
    ),
    (
        "intention",
        r"(?:crea attività|crea attivita|create activity) "
        + _NAME
        + r" (?:senza orario|senza data|unscheduled)",
    ),
    ("schedule", r"(?:colloca|pianifica|place) " + _ITEM + _AT + _FOR),
    ("create", r"(?:crea|create) " + _ITEM + _AT + _FOR),
    (
        "move",
        r"(?:sposta|move|reschedule) " + _ITEM + rf"(?: (?:al |a |to )?(?P<target>{_DAY}))?" + _AT,
    ),
    (
        "resize",
        r"(?:cambia (?:la )?durata (?:di )?|durata |resize |change duration of )" + _ITEM + _FOR,
    ),
    ("rename", r"(?:rinomina|rename) " + _ITEM + r" (?:in|come|to) (?P<value>[^;<>?!\x60]{1,160})"),
    (
        "remind",
        r"(?:(?:imposta|aggiungi) (?:un )?promemoria|promemoria|set reminder|remind me) (?:per |for )?"
        + _ITEM
        + _FOR
        + r" (?:prima|before)",
    ),
    (
        "silence",
        r"(?:togli|rimuovi|disattiva|remove|disable) (?:il |the )?(?:promemoria|reminder) (?:di |per |for )?"
        + _ITEM,
    ),
    ("remove", r"(?:(?:togli|rimuovi) (?:dal calendario|dalla timeline)|unschedule) " + _ITEM),
    (
        "remove",
        r"(?:togli|rimuovi|remove) " + _ITEM + r" (?:dal calendario|dalla timeline|from calendar)",
    ),
    ("delete", r"(?:elimina|cancella|delete) (?:definitivamente |permanently )?" + _ITEM),
    ("start", r"(?:avvia|inizia|start) " + _SESSION + _NAME + _WHEN),
    ("pause", r"(?:sospendi|metti in pausa|pausa|pause) " + _SESSION + _NAME + _WHEN),
    ("resume", r"(?:riprendi|resume) " + _SESSION + _NAME + _WHEN),
    ("end", r"(?:termina|concludi|chiudi|stop|end|finish) " + _SESSION + _NAME + _WHEN),
    (
        "record",
        r"(?:registra|record) (?:una sessione di |a session for )?"
        + _NAME
        + _WHEN
        + rf" (?:dalle|from) (?P<clock>{_CLOCK}) (?:alle|to) (?P<end>{_CLOCK})",
    ),
    (
        "correct",
        r"(?:correggi|correct) "
        + _REAL
        + _NAME
        + _WHEN
        + rf" (?:dalle|from) (?P<clock>{_CLOCK}) (?:alle|to) (?P<end>{_CLOCK})",
    ),
    ("erase", r"(?:elimina|cancella|delete) " + _REAL + _NAME + _WHEN),
    ("missed", r"(?:segna come non svolta|mark as not performed) " + _NAME + _WHEN),
    ("reopen", r"(?:riapri attività|reopen activity) " + _NAME + _WHEN),
    (
        "routine",
        r"(?:crea|create) (?:routine|(?P<noun>evento|event) (?:ricorrente|series)) "
        + _NAME
        + " "
        + _FREQUENCY
        + r" (?:da|dal|from) (?P<day>"
        + _DAY
        + r")"
        + _AT
        + r" (?:(?:per|for) (?P<count>\d{1,5}) (?:volt[ae]|times?)"
        r"|(?:fino al|al|until) (?P<until>\d{4}-\d\d-\d\d) (?:escluso|exclusive)"
        r"|(?:per|for) (?P<years>\d{1,4}|un|due|one|two) (?:anno|anni|years?))",
    ),
    (
        "delete_occurrence",
        r"(?:elimina occorrenza evento|delete event occurrence) " + _NAME + _WHEN,
    ),
    ("delete_series", r"(?:elimina serie evento|delete event series) " + _NAME + _WHEN),
    ("skip", r"(?:salta|skip) (?:solo |only )?(?:occorrenza |occurrence )?" + _NAME + _WHEN),
    ("pause_series", r"(?:sospendi|metti in pausa|pause) " + _SERIES + _NAME),
    ("resume_series", r"(?:riprendi|resume) " + _SERIES + _NAME),
    ("end_series", r"(?:termina|end) " + _SERIES + _NAME),
)
_COMPILED = tuple(
    (kind, re.compile(pattern.replace(_DAY, "(?:" + _DAY + "|ieri|yesterday)"), re.I))
    for kind, pattern in _RULES
)
_PREFIX = re.compile(r"^(?:per favore|puoi|potresti|please|can you|could you) ", re.I)
_INF = {
    "rinominare": "rinomina",
    "eliminare": "elimina",
    "registrare": "registra",
    "correggere": "correggi",
    "impostare": "imposta",
    "aggiungere": "aggiungi",
    "creare": "crea",
    "avviare": "avvia",
    "sospendere": "sospendi",
    "riprendere": "riprendi",
    "terminare": "termina",
    "spostare": "sposta",
    "rimuovere": "rimuovi",
    "cambiare": "cambia",
    "togliere": "togli",
    "saltare": "salta",
    "collocare": "colloca",
}
_DIRECT = re.compile(
    r"^(?:(?:simula|simulate|anteprima|preview) (?:di )?)?(?:rinomin\w*|elimin\w*|cancell\w*|colloca\w*|pianifica\w*|rimuov\w*|togli\w*|registra\w*|corregg\w*|promemoria|salta\w*|durata|riapri|delete|unschedule|record|correct|resize|rename|set reminder|place|skip|remove|disable|aggiungi dipendenza|add dependency|imposta\w*|avvia\w*|termina\w*|sospend\w*|riprend\w*|metti in pausa|pausa|inizia|concludi|chiudi|start|end|stop|finish|pause|resume|segna|cambia\w*|mark|reopen)\b",
    re.I,
)
_SUBJECT = re.compile(
    r"\b(?:session\w*|registrazion\w*|recording|routine|serie|series|occorrenz\w*|occurrence|promemoria|reminder|dipendenza|dependency|calendario|calendar|timeline|risultato|outcome|attività|attivita|evento|event|activity|durata|duration)\b",
    re.I,
)


def incomplete_change(text: str) -> bool:
    """Keep ambiguous sensitive requests local while ordinary discussion stays conversational."""
    line = _PREFIX.sub("", text.strip())
    if re.match(
        r"^(?:(?:simula|simulate|anteprima|preview) (?:di )?)?(?:crea(?:re)?|create) (?:routine|evento ricorrente|event series)\b",
        line,
        re.I,
    ):
        return True
    return bool(_DIRECT.match(line) and (_SUBJECT.search(line) or re.search(_DAY, line, re.I))) or (
        ";" in line and bool(re.match(r"^(?:sposta|crea|move|create|add|reschedule) ", line, re.I))
    )


def as_day(value: str, today: date) -> date:
    if value[0].isdigit():
        return date.fromisoformat(value)
    return today + timedelta(
        days={
            "oggi": 0,
            "today": 0,
            "domani": 1,
            "tomorrow": 1,
            "dopodomani": 2,
            "ieri": -1,
            "yesterday": -1,
        }[value.lower()]
    )


COMMAND_LIMIT = 500
GROUP_LIMIT = 10


_TITLE_RESIDUE = re.compile(
    r"\b(?:se|if|poi|then|non|not|salvo|tranne|except|senza|every|ogni|alle|dalle|prima|dopo|at|from|before|after|domani|oggi|today|tomorrow|ieri|yesterday|e sposta|and move|e crea|and create|e cancella|e invia)\b|\d{4}-\d\d-\d\d",
    re.I,
)


def _unsafe_title(title: str) -> bool:
    return not title or qualified(title) or bool(_TITLE_RESIDUE.search(title))


def parse_one(line: str, today: date) -> Change | None:
    if len(line) > COMMAND_LIMIT:
        return None
    verb, sep, rest = line.partition(" ")
    line = _INF.get(verb.lower(), verb) + sep + rest
    for kind, pattern in _COMPILED:
        match = pattern.fullmatch(line)
        if not match:
            continue
        parts = match.groupdict()
        title = parts["title"].strip().strip('"«»')
        noun = (parts.get("noun") or "").lower()
        if kind == "delete" and not noun:
            continue
        if kind == "create" and not noun:
            continue
        if len(title) > 160 or any(
            x in (parts.get("value") or "").casefold()
            for x in (
                " e poi ",
                " and then ",
                " e sposta ",
                " e cancella ",
                " and delete ",
                " e crea ",
                " and move ",
                " e invia ",
                " e elimina ",
            )
        ):
            return None
        if kind != "create" and calendar_pointer(title):
            raw_title = parts["title"].strip()
            if (raw_title[0], raw_title[-1]) not in {('"', '"'), ("«", "»")}:
                return None
        raw_title = parts["title"].strip()
        if kind in {"create", "move", "schedule", "intention", "routine"} and ambiguous_title(
            raw_title
        ):
            return None
        if _unsafe_title(title) or qualified(parts.get("value") or ""):
            return None
        try:
            until = date.fromisoformat(parts["until"]) if parts.get("until") else None
            day = as_day(parts["day"], today) if parts.get("day") else None
            target = as_day(parts["target"], today) if parts.get("target") else None
        except ValueError, OverflowError:
            return None
        if any(x and (x.year < 2 or x.year >= 9999) for x in (day, target)):
            return None
        count = int(parts["count"]) if parts.get("count") else None
        years = None
        if word := parts.get("years"):
            years = int(word) if word.isdigit() else 1 if word.lower() in ("un", "one") else 2
        if kind == "routine":
            if not day or (until and not day < until < date(9999, 1, 1)) or years == 0:
                return None
            if (weekday := parts.get("weekday")) and day.weekday() != _WEEKDAYS.index(
                weekday.lower()
            ) % 7:
                return None
        minute = minute_value(parts["clock"]) if parts.get("clock") else None
        n = int(parts["minutes"]) if parts.get("minutes") else None
        if amount := parts.get("duration"):
            n = duration_language.explicit_minutes(amount)
            if n is None:
                return None
        if minute is not None and parts.get("end"):
            n = minute_value(parts["end"]) - minute
        if n is not None and not (0 if kind == "remind" else 1) <= n <= (
            10080 if kind == "remind" else 1439
        ):
            return None
        return Change(
            kind=kind,
            title=title,
            event=noun in ("evento", "event"),
            day=day,
            target=target,
            minute=minute,
            minutes=n,
            occurrence_count=count,
            until_exclusive=until,
            calendar_years=years,
            value=(parts.get("value") or "").strip(),
            dependent=(parts.get("dependent") or "").strip(),
        )
    return None


def _exact_step(line: str, today: date) -> Change | None:
    """Only convert losslessly representable calendar slots to group steps."""
    if re.search(r"\b(?:senza|without)\b", line, re.I):
        return None
    request = parse(line, today)
    if not request or request.simulate or request.earliest or _unsafe_title(request.title):
        return None
    return Change(
        kind="move" if request.operation == "move" else "create",
        title=request.title,
        event=request.operation == "event",
        day=request.day,
        minute=request.minute,
        minutes=request.duration,
    )


def changes(text: str, today: date) -> tuple[bool, tuple[Change, ...]] | None:
    if any(c in text for c in "\r\n"):
        return None
    line = " ".join(text.split()).rstrip(".")
    if _PREFIX.match(line):
        line = _PREFIX.sub("", line).removesuffix("?")
    body = re.sub(r"^(?:simula|simulate|anteprima|preview) (?:di )?", "", line, flags=re.I)
    parts = body.split(";")
    if len(parts) > GROUP_LIMIT:
        return None
    result = []
    for part in parts:
        item = parse_one(part.strip(), today)
        if not item and len(parts) > 1:
            item = _exact_step(part.strip(), today)
        if not item or (len(parts) > 1 and preference_language.indirect_subject(item.title)):
            return None
        result.append(item)
    return body != line, tuple(result)
