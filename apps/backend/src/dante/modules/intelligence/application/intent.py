"""Read-only capability boundary. Never derive data or effect authority from prose."""

import re

from .dispatch import Coverage, Resolution
from .turn_graph import discussion

OTHER = re.compile(
    r"\b(?:nell.altra chat|dall.altra chat|come nell.altra conversazione|the other chat|another conversation)\b",
    re.I,
)
AGENDA = re.compile(
    r"\b(?:cos['\u2019]ho|cosa (?:ho|c'è)|che impegni ho|what do i have|what.s on my (?:calendar|schedule))\s+(?:per |in programma |on )?(?:oggi|domani|stasera|today|tomorrow|tonight)\b",
    re.I,
)


ACTION = re.compile(
    r"\b(?:sposta|aggiungi|crea|modifica|elimina|cancella|apri|leggi|mostra\w*|guarda|consulta|inserisci|prenota|move|add|create|edit|delete|cancel|open|read|show|check|book|reschedule|schedule)\b",
    re.I,
)
DOMAIN = re.compile(
    r"\b(?:timeline|calendari[oa]|agenda|appuntament\w*|impegn\w*|riunion\w*|event[oi]?|meeting|appointment|calendar|schedule|promemoria|reminder|mondi|worlds)\b",
    re.I,
)
CLAIM = re.compile(
    r"\b(?:ho (?:spostato|salvato|aggiunto|eliminato|prenotato|modificato|inviato|pianificato|aggiornato)|i(?:'ve| have)? (?:moved|saved|added|deleted|booked|updated|sent|scheduled|rescheduled))\b",
    re.I,
)


_EXAMPLE = re.compile(
    r"^(?:come (?:si |posso |faccio )|how (?:to |do i |can i )|spiegami |explain |traduci |translate )"
    r"|\b(?:un esempio|una bozza|an example|draft (?:a|an)|sample (?:email|message)|in italian|in inglese)\b",
    re.I,
)
_PERSONAL = re.compile(
    r"\b(?:i miei|i prossimi|gli|quali|che|my|upcoming|which|any)\s+(?:impegni|appuntamenti|riunioni|meetings|appointments|events)\b"
    r"|\b(?:sono libero|sono libera|am i free|when am i available|quando ho tempo|cosa ho in agenda)\b",
    re.I,
)
_FOLLOWUP = re.compile(
    r"^(?:spostal[oaie]|eliminal[oaie]|cancellal[oaie]|move it|reschedule it|delete it|cancel it)\b",
    re.I,
)


def coverage(text: str, language: str, *, quoted: bool) -> Coverage | Resolution:
    """Give mixed instructions the most restrictive applicable capability."""
    if OTHER.search(text) and not quoted:
        return Resolution(
            "native",
            "Quale passaggio intendi? Incollalo qui, così posso usarlo in questa chat."
            if language == "it"
            else "Which passage do you mean? Paste it here so I can use it in this chat.",
        )
    if discussion(text) and not re.search(
        r"\b(?:e poi|poi|then|and also|e|and) (?:sposta|cancella|elimina|aggiungi|modifica|crea|move|add|reschedule|delete|cancel|book|create)\b",
        text,
        re.I,
    ):
        return Coverage.DIALOGUE
    clauses = re.split(
        r"[;!?\n]+|\b(?:e poi|poi|then|and also|(?:e|and) (?=sposta|cancella|elimina|aggiungi|modifica|crea|move|add|reschedule|delete|cancel|book|create))\b",
        text,
        flags=re.I,
    )
    for clause in clauses:
        part = " ".join(clause.split())
        # An action enum in a requested JSON schema is data. Check all remaining
        # words, including commands surrounding the enum, against the same boundary.
        if re.search(r"\bjson\b", part, re.I):
            part = re.sub(r"\baction\s*\(\w+(?:/\w+)+\)", "", part, flags=re.I)
        if _EXAMPLE.search(part):
            continue
        if (
            AGENDA.search(part)
            or _PERSONAL.search(part)
            or _FOLLOWUP.search(part)
            or (ACTION.search(part) and DOMAIN.search(part))
        ):
            return Resolution(
                "native",
                "Con questi dati non posso eseguire la richiesta. Per creare un\u2019attività o un evento indica tipo, titolo, giorno, ora e durata. Per spostare un\u2019attività indica titolo, giorno e nuovo orario."
                if language == "it"
                else "I can't execute that request as written. To create an activity or event, specify type, title, day, time and duration. To move an activity, specify its title, day and new time.",
            )
    return Coverage.DIALOGUE


def safe_answer(text: str) -> bool:
    if not text.strip() or len(text) > 32000 or "\x00" in text:
        return False
    if re.search(r'"(?:executed|changed)"\s*:\s*true\b', text, re.I):
        return False
    return all(
        re.search(r"\bnon\s+$", text[max(0, m.start() - 10) : m.start()], re.I)
        for m in CLAIM.finditer(text)
    )
