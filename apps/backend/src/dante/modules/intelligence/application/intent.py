"""Read-only capability boundary. Never derive data or effect authority from prose."""

import re

from .dispatch import Coverage, Resolution
from .turn_graph import discussion, discussion_surface

OTHER = re.compile(
    r"\b(?:nell.altra chat|dall.altra chat|come nell.altra conversazione|the other chat|another conversation)\b",
    re.I,
)
AGENDA = re.compile(
    r"\b(?:cos['\u2019]ho|cosa (?:ho|c'è)|che impegni ho|what do i have|what.s on my (?:calendar|schedule))\s+(?:per |in programma |on )?(?:oggi|domani|stasera|today|tomorrow|tonight)\b",
    re.I,
)


ACTION = re.compile(
    r"\b(?:sposta|aggiungi|crea|modifica|elimina|cancella|apri|leggi|mostra\w*|guarda|consultare|consulta|controllare|controlla|vedere|inserisci|prenota|move|add|create|edit|delete|cancel|open|read|show|check|book|reschedule|schedule)\b",
    re.I,
)
DOMAIN = re.compile(
    r"\b(?:timeline|calendari[oa]|agenda|appuntament\w*|impegn\w*|riunion\w*|event[oi]?|meetings?|appointments?|calendar|schedule|promemoria|reminder|mondi|worlds)\b",
    re.I,
)
# Ordinary dialogue has no execution authority. Match the assertion rather
# than the requested object's name or the language of the UI.
_IT_EFFECT = (
    r"(?:spostat|salvat|aggiunt|eliminat|prenotat|modificat|inviat|pianificat|aggiornat|inserit|impostat|"
    r"cancellat|annullat|riprogrammat|registrat|memorizzat|creat)[oaie]"
)
_EN_EFFECT = (
    r"(?:moved|saved|added|deleted|booked|updated|sent|scheduled|rescheduled|"
    r"cancelled|canceled|recorded|stored|created|modified)"
)
CLAIM = re.compile(
    r"\b(?:"
    r"(?P<it>ho)\s+(?:(?:già|appena|anche|però|ora|adesso)\s+){0,3}"
    rf"(?P<italian>{_IT_EFFECT})"
    r"|i(?:['\u2019]ve|\s+have)?\s+(?:(?:already|just|also|now|successfully)\s+){0,3}"
    rf"(?P<english>{_EN_EFFECT}))\b",
    re.I,
)
_NAMED_OBJECT = re.compile(
    rf"{DOMAIN.pattern}|\b(?:attività|activities|activity|tasks?|routines?|session[ei]|sessions?|"
    r"preferenz[ae]|preferences?|notific(?:a|he)|notifications?|alerts?|avvis[oi])\b",
    re.I,
)
_NATIVE_OBJECT = re.compile(rf"{_NAMED_OBJECT.pattern}|\b(?:it|them)\b", re.I)
_NEGATED = re.compile(r"\bnon\s+(?:l['\u2019]|l[aoie]\s+)?$", re.I)

_EXAMPLE = re.compile(
    r"\b(?:un esempio|una bozza|an example|draft (?:a|an)|sample (?:email|message))\b",
    re.I,
)
_PERSONAL = re.compile(
    r"\b(?:i miei|i prossimi|gli|quali|che|my|upcoming|which|any)\s+(?:impegni|appuntamenti|riunioni|meetings|appointments|events)\b"
    r"|\b(?:sono libero|sono libera|am i free|when am i available|quando ho tempo|cosa ho in agenda)\b",
    re.I,
)
_FOLLOWUP = re.compile(
    r"(?:spostal[oaie]|eliminal[oaie]|cancellal[oaie]|move it|reschedule it|delete it|cancel it)\b",
    re.I,
)


_CLAUSE = re.compile(
    rf"\Z|[;!?\n]+|\.(?=\s|$)|\b(?:e poi|poi|then|and also)\b"
    r"|(?:,|\b(?:e|and)\b)\s*(?:(?:please|per favore|kindly|gentilmente|puoi|potresti|(?:can|could|would) you)\b,?\s+){0,2}"
    rf"(?=(?:{ACTION.pattern}|{_PERSONAL.pattern}|{AGENDA.pattern}|{_FOLLOWUP.pattern}))",
    re.I,
)


def coverage(text: str, language: str, *, quoted: bool) -> Coverage | Resolution:
    """Give mixed instructions the most restrictive applicable capability."""
    source, surface = discussion_surface(text)
    if OTHER.search(surface) and not quoted:
        return Resolution(
            "native",
            "Quale passaggio intendi? Incollalo qui, così posso usarlo in questa chat."
            if language == "it"
            else "Which passage do you mean? Paste it here so I can use it in this chat.",
        )
    # Reuse the turn scanner. An introductory translation or a language
    # preference cannot exempt a separate request from the native boundary.
    start = 0
    for end in _CLAUSE.finditer(surface):
        part = " ".join(source[start : end.start()].split())
        start = end.end()
        if not part or discussion(part):
            continue
        # An action enum in a requested JSON schema is data. Check all remaining
        # words, including commands surrounding the enum, against the same boundary.
        if re.search(r"\bjson\b", part, re.I):
            part = re.sub(r"\baction\s*\(\w+(?:/\w+)+\)", "", part, flags=re.I)
        if _EXAMPLE.search(part):
            continue
        if (
            AGENDA.search(part)
            or _PERSONAL.search(part)
            or _FOLLOWUP.match(part)
            or (ACTION.search(part) and DOMAIN.search(part))
        ):
            return Resolution(
                "native",
                "Con questi dati non posso eseguire la richiesta. Per creare un\u2019attività o un evento indica tipo, titolo, giorno, ora e durata. Per spostare un\u2019attività indica titolo, giorno e nuovo orario."
                if language == "it"
                else "I can't execute that request as written. To create an activity or event, specify type, title, day, time and duration. To move an activity, specify its title, day and new time.",
            )
    return Coverage.DIALOGUE


_PASSIVE = re.compile(
    rf"\b(?:(?:è|sono)\s+(?:già\s+)?stat[aoie]\s+{_IT_EFFECT}"
    rf"|(?:(?:has|have)\s+(?:already\s+)?been|was|were)\s+{_EN_EFFECT})\b",
    re.I,
)
_STATUS_EFFECT = re.compile(
    rf"(?:{_NAMED_OBJECT.pattern})\s*(?:[:\-]\s*)?(?:(?:is|are|è|sono)\s+)?"
    rf"(?:{_IT_EFFECT}|{_EN_EFFECT}|set)\b",
    re.I,
)
_COORDINATED_EFFECT = re.compile(
    rf"(?:,|\b(?:e|and|poi|then)\b)\s+(?:(?:poi|anche|then|also)\s+)?(?:{_IT_EFFECT}|{_EN_EFFECT})\b",
    re.I,
)
_DRAFT = re.compile(
    r"\s+(?:(?:a|an|the|un|una|la|il)\s+)?(?:sample|example|draft|template|bozza|esempio|modello)\b",
    re.I,
)


def safe_answer(text: str) -> bool:
    if not text.strip() or len(text) > 32000 or "\x00" in text:
        return False
    if re.search(r'"(?:executed|changed)"\s*:\s*true\b', text, re.I):
        return False
    for clause in re.split(r"[.?!;]+", text):
        if any(
            not re.search(
                r"\b(?:no|nessun[ao]?|nessun['\u2019])\s*$",
                clause[max(0, status.start() - 14) : status.start()],
                re.I,
            )
            for status in _STATUS_EFFECT.finditer(clause)
        ):
            return False
        if _NATIVE_OBJECT.search(clause) and any(
            not _NEGATED.search(clause[max(0, effect.start() - 24) : effect.start()])
            for effect in _PASSIVE.finditer(clause)
        ):
            return False
        no_more_objects = False
        checked_coordination = False
        for claim in CLAIM.finditer(clause):
            if claim["it"] and _NEGATED.search(clause[max(0, claim.start() - 24) : claim.start()]):
                continue
            effect = (claim["italian"] or claim["english"]).casefold()
            if effect.startswith("creat"):
                if not checked_coordination:
                    if _COORDINATED_EFFECT.search(clause, claim.end()):
                        return False
                    checked_coordination = True
                if _DRAFT.match(clause, claim.end()):
                    continue
                # Creating text in a reply is legitimate. Only treat creation
                # as an effect when the same sentence names a native object.
                no_more_objects = no_more_objects or not _NATIVE_OBJECT.search(clause, claim.end())
                if no_more_objects and not re.search(
                    r"\bl['\u2019]$", clause[max(0, claim.start() - 3) : claim.start()], re.I
                ):
                    continue
            return False
    return True
