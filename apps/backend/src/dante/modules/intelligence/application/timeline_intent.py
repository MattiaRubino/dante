"""Parse a bounded request, never permission to apply a proposed operation."""

import json
import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

from dante.modules.intelligence.contracts.bounded_json import decode
from dante.platform.titles import title_key

from . import duration_language
from . import preference_language as forms
from .preference_language import PREDICATE, memory_directive

Operation = Literal["activity", "event", "move"]


@dataclass(frozen=True)
class Request:
    operation: Operation
    title: str
    day: date
    minute: int
    duration: int | None
    earliest: bool
    simulate: bool


_DAY = r"(?:oggi|domani|dopodomani|today|tomorrow|\d{4}-\d\d-\d\d)"
_CLOCK = r"(?:[01]?[0-9]|2[0-3])(?:[:.][0-5][0-9])?"
_DURATION = forms.AMOUNT
_MOVE_VERBS = ("sposta", "spostare", "move", "reschedule")
_COMMAND = re.compile(
    r"^(?:(?:per favore|please|puoi|potresti|can you|could you) )?"
    r"(?:(simula|simulate|anteprima|preview) (?:di )?)?"
    r"(sposta(?:re)?|move|reschedule|crea(?:re)?|aggiung[i]?(?:ere)?|inserisci|programma|create|add|schedule) "
    r"(?:(?:un[' ]?|una |l'|la |il |an? |the )?(attività|attivita|evento|activity|event|appuntamento|appointment|meeting)\b[: ]*|)",
    re.I,
)
_WHEN = (
    rf"(?:alle|dalle|all'|dopo le|at|from|after|to) *({_CLOCK})(?: (?:alle|to|until|-) ({_CLOCK}))?"
)
_CLOCK_PART = re.compile(_WHEN + "$", re.I)
_RESIDUAL_CLOCK = re.compile(rf"(?<!\w){_WHEN}(?!\w)", re.I)
_DAY_SLOT = rf"(?:(?:di|il|per|on) )?({_DAY})"
_LEADING_SLOT = re.compile(rf"(?:(?P<day>{_DAY_SLOT})|(?P<clock>{_WHEN})),? ", re.I)
_LENGTH = re.compile(rf"(?<![^ ,])(?:per |di |da |for )?({_DURATION})$", re.I)
_TYPED_AMOUNT = re.compile(rf"(?<![\w.:])({_DURATION})\b", re.I)
_DATE = re.compile(rf"(?<!\S){_DAY_SLOT}(?!\S)", re.I)
_QUALIFIER = re.compile(
    r"\b(?:se|if|unless|purch[eé]|a meno che|a condizione che|provided(?: that)?|as long as|salvo|eccetto|except|tranne|o|oppure|or|instead|otherwise|altrimenti|soltanto|solo|only|non|not|senza|without|invece|a patto che|in caso di|in case of"
    # An unquoted target is not a container for an unresolved predicate,
    # an alternative or a command. Keep time conditions attached to their
    # clause even when they precede the explicit date, value or clock.
    r"|quando|ogni volta che|mentre|finch[eé]|fino a(?:l|lla|lle|i|gli)?|a partire da(?:l|lla|lle|i|gli)?"
    r"|appena|nel caso(?: in cui)?|in caso che|nel momento in cui|a seconda (?:di|del|della)|in base (?:a|al|alla)"
    r"|when(?:ever)?|while|until|as soon as|in case|depending on|subject to|on condition that|assuming|once i"
    r"|ma|per[oò]|anzi|magari|forse|eventualmente|a meno di|but|however|actually|maybe|perhaps|rather than"
    r"|(?:e|poi|and|then|also) (?:anche |poi |also |then )?(?:invia|manda|crea|sposta|cancella|elimina|inserisci|aggiungi|modifica|dimentica|avvisami|ricordami|controlla|send|create|move|reschedule|delete|add|forget|notify|check|remind|schedule))\b",
    re.I,
)


_CALENDAR_POINTER = re.compile(
    r"(?:(?:(?:quest[oa]|(?:la |il )?(?:stess[ao]|precedente)) |(?:quell|l)['\u2019](?:precedente )?)"
    r"(?:evento|appuntamento|occorrenza)|"
    r"(?:l['\u2019])?(?:evento|appuntamento|occorrenza) (?:precedente|di prima)|"
    r"(?:this|that|the same|the previous) (?:appointment|event|occurrence))",
    re.I,
)


def calendar_pointer(title: str) -> bool:
    """An unbound pointer cannot identify an existing calendar object by name."""
    return forms.indirect_subject(title) or bool(
        _CALENDAR_POINTER.fullmatch(" ".join(title.split()))
    )


# An unquoted modifier cannot silently become the name of a subject
# when the first parser abstains and a different parser takes over.
_ADDITIONAL_REQUEST = re.compile(
    r"\b(?:con|col|coi|colla|with|aggiungendo|impostando|includendo|adding|including|setting) "
    r"(?:un[ao]? |an? |il |la |the )?"
    r"(?:color[ei]?|colour|descrizione|description|promemoria|reminder|notific[ah]e?|"
    r"notification|alert|avvis[oi]|not[ae]|notes?|invit[oi]|invite|luogo|location|durata|duration|area di lavoro|workspace)"
    r"\b|\b(?:di|in) (?:colore|colou?r|area di lavoro|workspace)\b"
    r"|\b(?:e|poi|anche|and|then|also) (?:poi |anche |also |please )?"
    r"(?:invit\w*|avvert\w*|avvis\w*|notific\w*|mett\w*|impost\w*|mand\w*|aggiung\w*|promemoria|"
    r"set|include|attach|notify|remind|schedule|alert|send|add)\b",
    re.I,
)


def qualified(text: str) -> bool:
    """An unconsumed clause or scope restriction cannot form a subject."""
    compact = " ".join(text.split())
    return bool(
        _QUALIFIER.search(compact)
        or _ADDITIONAL_REQUEST.search(compact)
        or memory_directive(compact)
        or PREDICATE.search(compact)
    )


_AMBIGUOUS = re.compile(
    r"[\n\r;?!]|(?:^| )(?:(?:e|and|poi|then|also) (?:poi |anche )?(?:invia|manda|send|crea|sposta|cancella|elimina|inserisci|aggiungi|modifica|add|move|schedule|delete|create)|ogni|every|ricorrente|weekly|repeat|tutti i|tranne|except|se |if |non |not |senza |with |con |remind|ricordami|avvisami|invita|invite)\b",
    re.I,
)


def unresolved_coordinates(title: str) -> bool:
    """A second time, date or duration cannot be part of an implicit name."""
    return bool(
        _DATE.search(title)
        or _RESIDUAL_CLOCK.search(title)
        or _TYPED_AMOUNT.search(title)
        or forms.unresolved_length(title)
    )


def ambiguous_title(raw: str) -> bool:
    if len(raw) > 1 and (raw[0], raw[-1]) in {('"', '"'), ("«", "»")}:
        return False
    return bool(_AMBIGUOUS.search(raw))


def minute_value(value: str) -> int:
    hour, _, minutes = value.replace(".", ":").partition(":")
    return int(hour) * 60 + int(minutes or 0)


_ONCE = re.compile(
    r"(?<!\S)(?:solo (?:per )?questa volta|just this once|only this time|"
    r"questa volta(?= ne faccio ))(?=,? |$)"
)


def one_off_minutes(text: str) -> int | None:
    """Require one exception scope and consume the complete duration delta."""
    if len(text) > 160 or any(ch in text for ch in "\r\n;"):
        return None
    line = " ".join(text.casefold().replace("\u2019", "'").split()).removesuffix(".")
    line = re.sub(r"^(?:anzi|actually),? ", "", line)
    scopes = list(_ONCE.finditer(line))
    if len(scopes) != 1:
        return None
    scope = scopes[0]
    if scope.start() == 0:
        value = line[scope.end() :].removeprefix(",").strip()
    elif scope.end() == len(line):
        value = line[: scope.start()].rstrip().removesuffix(",")
    else:
        return None
    value = value.removeprefix("ne faccio ")
    minutes: int | None
    if re.fullmatch(r"[1-9][0-9]{0,3}", value):
        minutes = int(value)
    elif re.fullmatch(duration_language.DELTA, value) and not value.startswith("0"):
        minutes = forms.duration(value)
    else:
        return None
    return minutes if minutes is not None and 0 < minutes < 1440 else None


def _command(line: str) -> tuple[re.Match[str] | None, str, str]:
    """Consume only leading typed slots. Keep the rest of the command intact."""
    day = clock = ""
    for _ in range(2):
        slot = _LEADING_SLOT.match(line)
        if not slot:
            break
        if slot["day"] and not day:
            day = slot["day"]
        elif slot["clock"] and not clock:
            clock = slot["clock"]
        else:
            return None, "", ""
        line = line[slot.end() :]
    return _COMMAND.match(line), day, clock


def coordinate_prefix(text: str) -> bool:
    """A comma after a leading date or clock does not end a directive."""
    line = " ".join(text.replace("\u2019", "'").split()) + " "
    for _ in range(2):
        slot = _LEADING_SLOT.match(line)
        if not slot:
            return False
        line = line[slot.end() :]
        if not line:
            return True
    return False


def incomplete(text: str, *, clock_hint: bool = False) -> bool:
    """Recognize direct scheduling instructions even when a parameter is missing."""
    line = " ".join(text.replace("\u2019", "'").split())
    command, day, clock = _command(line)
    if not command:
        return False
    if command[3] or day or _DATE.search(line.rstrip(".?")):
        return True
    # A clock can justify asking for the missing day, never a partition
    # or an implicit date. Keep the stricter default for native consumers.
    return bool(
        clock_hint
        and command[2].casefold() in _MOVE_VERBS
        and (clock or _RESIDUAL_CLOCK.search(command.string, command.end()))
    )


_PROTECTION = re.compile(
    r",? (?:senza toccare altro|without moving anything else|"
    r"(?:senza (?:spostare|toccare|modificare)|without (?:moving|changing|rescheduling)) "
    r"(?P<protected>[\w][\w '&/-]{0,159}))$",
    re.I,
)
_ARTICLE = re.compile(r"^(?:(?:il|la|lo|i|gli|le|the) |l')")
_GUARD_RESIDUE = re.compile(
    r"\b(?:it|them|that|this|quell[oaie]|quest[oaie]|altro|altra|same|other|"
    r"and|e|poi|anche|also|then|con|with|alle|at|before|after|prima|dopo|"
    r"cancella|elimina|delete|remove|send|invia)\b",
    re.I,
)


def _distinct_guard(title: str, protected: str) -> bool:
    # Single-activity moves cannot relocate neighbours. A nominal exclusion
    # never authorizes a second operation or overrides a conflicting target.
    name = _ARTICLE.sub("", title_key(protected))
    target = _ARTICLE.sub("", title_key(title))
    return bool(
        name
        and target
        and name not in target
        and target not in name
        and not qualified(name)
        and not forms.unresolved_subject(name)
        and not _DATE.search(name)
        and not _VERBS.search(name)
        and not _AMBIGUOUS.search(name)
        and not _GUARD_RESIDUE.search(name)
    )


def parse(text: str, today: date) -> Request | None:
    if len(text) > 360 or any(x in text for x in "\r\n;"):
        return None
    line = " ".join(text.replace("\u2019", "'").split()).rstrip(".")
    cmd, leading_day, leading_clock = _command(line)
    if not cmd:
        return None
    preview, verb, noun = (x.casefold() if x else "" for x in cmd.groups())
    move = verb in _MOVE_VERBS
    event = noun in ("evento", "event", "appuntamento", "appointment", "meeting")
    if (move and event) or (not move and not noun):
        return None
    tail = cmd.string[cmd.end() :]
    guard = _PROTECTION.search(tail) if move else None
    if guard:
        tail = tail[: guard.start()]
    if leading_day:
        tail = leading_day + " " + tail
    if leading_clock:
        tail += " " + leading_clock
    if _AMBIGUOUS.search(tail):
        return None
    dates = list(_DATE.finditer(tail))
    if len(dates) != 1:
        return None
    token = dates[0][1].lower()
    try:
        day = (
            date.fromisoformat(token)
            if token[0].isdigit()
            else today + timedelta(days={"domani": 1, "tomorrow": 1, "dopodomani": 2}.get(token, 0))
        )
    except ValueError:
        return None
    if day < today or day >= date.max - timedelta(days=1):
        return None
    tail = " ".join(_DATE.sub(" ", tail).split()).strip(" ,")
    duration = None
    start = None
    earliest = False
    for _ in range(2):
        span = _CLOCK_PART.search(tail)
        size = _LENGTH.search(tail)
        if span and (not span.start() or tail[span.start() - 1] in " ,"):
            if start is not None:
                return None
            start = minute_value(span[1])
            earliest = span[0].lower().startswith(("dopo", "after"))
            if span[2]:
                if (
                    duration is not None
                    or earliest
                    or not span[0].lower().startswith(("dalle", "from"))
                ):
                    return None
                duration = minute_value(span[2]) - start
            tail = tail[: span.start()].strip(" ,")
        elif size and duration is None and (not size.start() or tail[size.start() - 1] in " ,"):
            duration = forms.duration(size[1])
            if duration is None:
                return None
            tail = tail[: size.start()].strip(" ,")
        else:
            break
    if start is None or (not move and duration is None) or (move and duration is not None):
        return None
    if duration is not None and not 0 < duration < 1440:
        return None
    title = re.sub(r"^(?:chiamata |chiamato |dal titolo |named )", "", tail, flags=re.I)
    if len(title) > 1 and (title[0], title[-1]) in [("«", "»"), ('"', '"'), ("'", "'")]:
        title = title[1:-1].strip()
        if any(c in title for c in ('"', "«", "»")):
            return None
    elif (
        (move and title == tail and calendar_pointer(title))
        or qualified(title)
        or _RESIDUAL_CLOCK.search(title)
        or forms.unresolved_length(title)
    ):
        return None
    if (
        not title
        or len(title) > 160
        or re.search(
            r"[\x00-\x1f<>|\x60]|(?:^| )(?:alle|dalle|dopo|prima|at|from|after|before|per|for) \d|(?:^| )\d+ (?:minuti|ore|minutes|hours)\b",
            title,
            re.I,
        )
    ):
        return None
    if guard and guard["protected"] and not _distinct_guard(title, guard["protected"]):
        return None
    return Request(
        "move" if move else "event" if event else "activity",
        title,
        day,
        start,
        duration,
        earliest,
        bool(preview),
    )


_VERBS = re.compile(
    r"\b(?:spost(?:a|ami|are|eresti)|move|reschedule|crea(?:re|mi)?|aggiung(?:i|imi|ere)|inser(?:isci|ire|iscimi)|metti(?:mi)?|segn(?:a|ami|are)|programma(?:re|mi)?|create|add|schedule|put)\b",
    re.I,
)

_NOUNS = re.compile(
    r"\b(?:attività|attivita|evento|event|appuntamento|appointment|meeting|activity)\b", re.I
)

_NAMING = re.compile(r"\b(?:chiamat[ao]|dal titolo|named|called|titled)\b", re.I)
_GLUE = re.compile(
    r"\b(?:mi|puoi|potresti|per favore|per piacere|vorrei|che|tu|please|can you|could you|i want to|una?|un'|il|la|lo|l'|di|da|per|del|della|in|a|an|the|of|for|on|to|my|in agenda|in calendario|sul calendario)\b",
    re.I,
)


def _whole_subject(line: str, title: str) -> bool:
    # Prove both boundaries. Removing the proposed span must leave only
    # the complete command, its typed slots and grammatical connectors.
    matches = list(re.finditer(r"(?<!\w)" + re.escape(title) + r"(?!\w)", line))
    if len(matches) != 1 or _NAMING.search(title):
        return False
    start, end = matches[0].span()
    prefix, suffix = line[:start], line[end:]
    delimited = prefix.endswith(('"', "«")) and suffix.startswith(('"', "»"))
    if delimited:
        prefix, suffix = prefix[:-1], suffix[1:]
    marker = _NAMING.search(line)
    if not delimited and not marker and calendar_pointer(title):
        return False
    if marker and (marker.end() > len(prefix) or prefix[marker.end() :].strip()):
        return False
    if not marker:
        # A leading article can belong to a name. Never strip it implicitly.
        before = prefix.rstrip()
        boundary = list(_VERBS.finditer(before)) + list(_NOUNS.finditer(before))
        if not (before.endswith("]") or any(token.end() == len(before) for token in boundary)):
            return False
    # A title can be followed by typed slots, but never by a dropped
    # article, a trailing qualifier or arbitrary free-form content.
    if not re.fullmatch(
        r"(?:\s*(?:(?:per|di|da|for|on|il|del)\s+)?\[(?:DATE|TIME|DURATION)\])*\s*", suffix, re.I
    ):
        return False
    shell = prefix + " " + suffix
    if not _VERBS.search(shell) or len(_NOUNS.findall(shell)) != len(_NOUNS.findall(line)):
        return False
    shell = re.sub(r"\[(?:DATE|TIME|DURATION)\]", " ", shell)
    for token in (_VERBS, _NOUNS, _NAMING, _GLUE):
        shell = token.sub(" ", shell)
    return not shell.strip()


@dataclass(frozen=True)
class Frame:
    """Only subject extraction is delegated. Dates and amounts stay server-owned."""

    operation: Operation
    day: date
    minute: int
    duration: int | None
    utterance: str

    def payload(self) -> str:
        """Only masked data. Instructions are part of the selected manifest."""
        return json.dumps({"utterance": self.utterance}, ensure_ascii=False, separators=(",", ":"))

    def resolve(self, output: str) -> Request | None:
        try:
            value = decode(output)
        except ValueError, RecursionError:
            return None
        if (
            not isinstance(value, dict)
            or set(value) != {"operation", "title"}
            or value["operation"] != self.operation
        ):
            return None
        title = value["title"]
        if (
            not isinstance(title, str)
            or not title.strip()
            or title.strip() != title
            or len(title) > 160
            or any(c in title for c in "<>[]|\x60")
        ):
            return None
        if not _whole_subject(self.utterance, title):
            return None
        return Request(self.operation, title, self.day, self.minute, self.duration, False, False)


def extraction(text: str, today: date) -> Frame | None:
    """Eligible paraphrases contain a single explicit date, exact time and operation."""
    if len(text) > 360 or any(x in text for x in "\r\n;[]"):
        return None
    line = " ".join(text.replace("\u2019", "'").split()).rstrip(".?")
    if (
        qualified(line)
        or _AMBIGUOUS.search(line)
        or re.search(
            r"\b(?:simula\w*|preview|anteprima|esempio|traduci|translate|example|perhaps|maybe|forse|cancell\w*|elimina\w*|delete|without|invece|after|dopo|prima|before|potrei|potremmo|would|could i|suppose|what if|fing\w*|ipot\w*)\b",
            line,
            re.I,
        )
    ):
        return None
    verbs = _VERBS.findall(line)
    if len(verbs) != 1:
        return None
    move = verbs[0].lower().startswith(("spost", "move", "reschedule"))
    nouns = _NOUNS.findall(line)
    if len(nouns) > 1 or (not move and not nouns):
        return None
    event = bool(nouns and nouns[0].casefold() not in ("attività", "attivita", "activity"))
    if move and event:
        return None
    cleaned = re.sub(r",", " ", line)
    dates = list(_DATE.finditer(cleaned))
    if len(dates) != 1:
        return None
    clock = re.compile(rf"\b(?:alle |all'|ore |at |to )({_CLOCK})(?![\d.:])\b", re.I)
    size = _TYPED_AMOUNT
    clocks = list(clock.finditer(cleaned))
    durations = list(size.finditer(cleaned))
    if any(forms.duration(match[1]) is None for match in durations):
        return None
    if len(clocks) != 1 or len(durations) != int(not move):
        return None
    masked = clock.sub("[TIME]", size.sub("[DURATION]", _DATE.sub("[DATE]", cleaned)))
    if any(c.isdigit() for c in masked):
        return None
    # Reuse the local grammar to check the exact bounds before contacting a provider.
    shape = parse(
        ("Sposta " if move else "Crea attività ")
        + "X "
        + dates[0][1]
        + " alle "
        + clocks[0][1]
        + (" per " + durations[0][1] if durations else ""),
        today,
    )
    if not shape:
        return None
    return Frame(
        "move" if move else "event" if event else "activity",
        shape.day,
        shape.minute,
        shape.duration,
        masked,
    )
