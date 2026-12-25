"""Branch-local questions about lists. Never infer an approval from a reply."""

import re
from dataclasses import dataclass
from uuid import UUID

from dante.modules.intelligence.application.conversation import CHOICE, Source, choice_position
from dante.modules.intelligence.application.dispatch import Resolution

from .preferences import literal
from .protected_content import excluded


@dataclass(frozen=True, slots=True, kw_only=True)
class ListQuestion(Resolution):
    lists: tuple[UUID, ...]


# A question can safely use a shared category, never an arbitrary private
# excerpt, a model-generated title or a command embedded in past content.
_TOPICS = (
    (r"cors[oi]|courses?", "il corso", "the course"),
    (r"palestra|gym", "la palestra", "the gym"),
    (r"viaggi[oa]|trips?|travel", "il viaggio", "the trip"),
    (r"allenament[oi]|workouts?", "l\u2019allenamento", "the workout"),
    (r"lezion[ei]|lessons?", "la lezione", "the lesson"),
    (r"ristorant[ei]|restaurants?", "il ristorante", "the restaurant"),
    (r"concert[oi]|concerts?", "il concerto", "the concert"),
    (r"alberghi|albergo|hotels?", "l\u2019hotel", "the hotel"),
    (r"vol[oi]|flights?", "il volo", "the flight"),
)
_IT = ("prima", "seconda", "terza", "quarta")
_EN = ("first", "second", "third", "fourth")


def _topic(text: str, it: bool) -> str | None:
    labels = [
        italian if it else english
        for pattern, italian, english in _TOPICS
        if re.search(rf"\b(?:{pattern})\b", text, re.I)
    ]
    return labels[0] if len(labels) == 1 else None


def _usable(source: Source) -> bool:
    return not source.excerpt and not excluded(source.question) and not excluded(source.answer)


def _pair(
    sources: tuple[Source, ...], refs: tuple[UUID, ...], it: bool
) -> tuple[tuple[Source, str], tuple[Source, str]] | None:
    if len(refs) != 2 or refs[0] == refs[1]:
        return None
    visible = {source.ref: source for source in sources}
    first, second = visible.get(refs[0]), visible.get(refs[1])
    if not first or not second or not _usable(first) or not _usable(second):
        return None
    a, b = _topic(first.question, it), _topic(second.question, it)
    if not a or not b or a == b:
        return None
    return (first, a), (second, b)


def ask(question: str, sources: tuple[Source, ...], refs: tuple[UUID, ...], it: bool) -> Resolution:
    position = choice_position(question)
    pair = _pair(sources, refs, it)
    if not refs:
        return Resolution(
            "native",
            "Non riesco a identificare la proposta. Puoi citarla qui?"
            if it
            else "I can\u2019t identify the option. Can you quote it here?",
        )
    if not pair or not position or position > len(_IT):
        if position and len(set(refs)) == len(refs) and len(refs) > 1:
            return ListQuestion(
                "native",
                "A quale elenco ti riferisci? Puoi citare la proposta?"
                if it
                else "Which list do you mean? Can you quote the option?",
                lists=refs,
            )
        return Resolution(
            "native",
            "A quale elenco ti riferisci? Puoi citare la proposta?"
            if it
            else "Which list do you mean? Can you quote the option?",
        )
    (first, a), (second, b) = pair
    text = (
        f"Intendi la {_IT[position - 1]} proposta per {a} o quella per {b}?"
        if it
        else f"Do you mean the {_EN[position - 1]} option for {a} or the one for {b}?"
    )
    return ListQuestion("native", text, lists=(first.ref, second.ref))


_SUBJECT = re.compile(
    r"(?:(?:intendo|quell[ao](?: (?:per|del|della|dei|degli|delle))?|"
    r"per|del|della|i mean|the one for|for) )?"
    r"(?:(?:il|la|lo|i|gli|le|the) )?(?:(?:dell|l)['\u2019])?"
    r"(?P<subject>[^\W_]+(?:[ '\u2019-][^\W_]+)*)"
)
_DIRECTIVE = re.compile(
    r"\b(?:confermo|approvo|esegui|cancella|elimina|sposta|ricorda|salva|"
    r"confirm|approve|execute|delete|move|remember|save|poi|then|invece|instead)\b"
)


def reply_topic(answer: str, it: bool) -> str | None:
    """Only use text volunteered by the person after the clarification."""
    if len(answer) > 160 or "\n" in answer or "\r" in answer:
        return None
    text = " ".join(answer.casefold().split()).rstrip(".!")
    match = _SUBJECT.fullmatch(text)
    if not match or _DIRECTIVE.search(text):
        return None
    term = match["subject"]
    if len(term) < 2:
        return None
    return term


def _selected_text(source: Source, position: int) -> str | None:
    """An exact historical quotation has no action or display authority."""
    bodies = [
        body
        for body in (source.answer, source.question)
        if re.search(r"(?m)^[1-9][0-9]*[.)] ", body)
    ]
    if len(bodies) != 1:
        return None
    lines = bodies[0].strip().splitlines()
    if len(lines) < 2 or position > len(lines):
        return None
    chosen = None
    for n, line in enumerate(lines, 1):
        item = re.fullmatch(r"([1-9][0-9]{0,4})[.)] ([^\r\n]+)", line)
        if not item or int(item[1]) != n or not item[2].strip():
            return None
        if n == position:
            chosen = item[2]
    if not chosen or len(chosen) > 140 or "\x60" in chosen:
        return None
    return literal(chosen)


def follow_up(
    answer: str,
    original: str,
    sources: tuple[Source, ...],
    refs: tuple[UUID, ...],
    it: bool,
) -> Resolution | None:
    term = reply_topic(answer, it)
    if not term:
        return None
    visible = {source.ref: source for source in sources if _usable(source)}
    position = choice_position(original)
    if position and len(set(refs)) == len(refs) and len(refs) >= 2 and visible.keys() >= set(refs):
        # The closed vocabulary only supplies safe localized wording. Unknown
        # subjects are matched literally against authorized user turns only.
        pair = _pair(sources, refs, it)
        label = _topic(term, it) if " " not in term else None
        if pair and label:
            matches = [s for s, name in pair if name == label]
        else:
            pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)")
            matches = [
                visible[ref]
                for ref in refs
                if pattern.search(" ".join(visible[ref].question.casefold().split()))
            ]
            label = literal(term)
        if not matches:
            return None
        # A quotation alone cannot fulfill a qualified or compound request.
        remainder = CHOICE.sub("", original.casefold()).strip(" .!?")
        if (
            remainder in {"", "one", "preferisco", "scelgo", "i prefer", "i choose"}
            and len(matches) == 1
            and (value := _selected_text(matches[0], position))
        ):
            if position <= len(_IT):
                ordinal = (_IT if it else _EN)[position - 1]
            elif it:
                ordinal = f"{position}ª"
            else:
                suffix = (
                    "th"
                    if 11 <= position % 100 <= 13
                    else {1: "st", 2: "nd", 3: "rd"}.get(position % 10, "th")
                )
                ordinal = f"{position}{suffix}"
            return Resolution(
                "native",
                f"Per {label}, nel testo la {ordinal} proposta era {value}."
                if it
                else f"For {label}, the {ordinal} option in the text was {value}.",
            )
    return Resolution(
        "native",
        "Puoi citare la proposta che intendi? Non riesco a identificarla con certezza."
        if it
        else "Can you quote the option you mean? I can\u2019t identify it with certainty.",
    )
