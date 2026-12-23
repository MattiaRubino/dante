"""Branch-local questions about lists. Never infer an approval from a reply."""

import re
from dataclasses import dataclass
from uuid import UUID

from dante.modules.intelligence.application.conversation import Source, choice_position
from dante.modules.intelligence.application.dispatch import Resolution

from .preferences import literal


@dataclass(frozen=True, slots=True, kw_only=True)
class ListQuestion(Resolution):
    lists: tuple[UUID, UUID]


# A question can safely use a shared category, never an arbitrary private
# excerpt, a model-generated title or a command embedded in past content.
_TOPICS = (
    (r"cors[oi]|courses?", "il corso", "the course"),
    (r"palestra|gym", "la palestra", "the gym"),
    (r"viaggi[oa]|trips?|travel", "il viaggio", "the trip"),
    (r"allenament[oi]|workouts?", "l’allenamento", "the workout"),
    (r"lezion[ei]|lessons?", "la lezione", "the lesson"),
    (r"ristorant[ei]|restaurants?", "il ristorante", "the restaurant"),
    (r"concert[oi]|concerts?", "il concerto", "the concert"),
    (r"alberghi|albergo|hotels?", "l’hotel", "the hotel"),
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


def _pair(
    sources: tuple[Source, ...], refs: tuple[UUID, ...], it: bool
) -> tuple[tuple[Source, str], tuple[Source, str]] | None:
    if len(refs) != 2 or refs[0] == refs[1]:
        return None
    visible = {source.ref: source for source in sources}
    first, second = visible.get(refs[0]), visible.get(refs[1])
    if not first or not second or first.excerpt or second.excerpt:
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
            else "I can’t identify the option. Can you quote it here?",
        )
    if not pair or not position:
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


def reply_topic(answer: str, it: bool) -> str | None:
    text = " ".join(answer.casefold().split()).rstrip(".!")
    topic = _topic(text, it)
    if not topic or not re.fullmatch(
        r"(?:(?:intendo|quell[ao]|quell[ao] per|per|del|della|quell[ao] del|quell[ao] della|"
        r"i mean|the one for|for) )?(?:(?:il|la|the) )?(?:(?:dell|l)['’])?[a-zà-ÿ]+",
        text,
    ):
        return None
    return topic


def follow_up(
    answer: str,
    original: str,
    sources: tuple[Source, ...],
    refs: tuple[UUID, UUID],
    it: bool,
) -> Resolution | None:
    # Only a short clarification may resume this question. Never pass a
    # mixture of instructions and topic names through a historical action.
    topic = reply_topic(answer, it)
    if not topic:
        return None
    pair = _pair(sources, refs, it)
    position = choice_position(original)
    if pair and position:
        for source, label in pair:
            if label != topic:
                continue
            # Reproduce only an unambiguous numbered line as a historical
            # quotation. This is not proof of a displayed order or availability.
            bodies = [
                body
                for body in (source.answer, source.question)
                if re.search(r"(?m)^[1-4][.)] ", body)
            ]
            if len(bodies) != 1 or len(bodies[0]) > 600:
                break
            lines = bodies[0].strip().splitlines()
            if 2 <= len(lines) <= 4:
                items = [re.fullmatch(r"([1-4])[.)] ([^\r\n]{1,140})", line) for line in lines]
                if position > len(items):
                    continue
                if any(not match or int(match[1]) != n for n, match in enumerate(items, 1)):
                    continue
                item = items[position - 1]
                if item and item[2].strip() and "`" not in item[2]:
                    value = literal(item[2])
                    return Resolution(
                        "native",
                        f"Per {label}, nel testo la {_IT[position - 1]} proposta era {value}."
                        if it
                        else f"For {label}, the {_EN[position - 1]} option in the text was {value}.",
                    )
    return Resolution(
        "native",
        "Puoi citare la proposta che intendi? Non riesco a identificarla con certezza."
        if it
        else "Can you quote the option you mean? I can’t identify it with certainty.",
    )
