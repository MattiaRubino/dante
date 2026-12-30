"""Request-local, source-addressed conversation state. No storage or provider access."""

import json
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from dante.modules.intelligence.contracts.context import ContextReadinessState
from dante.modules.intelligence.contracts.model_access import ConversationExchange

# The same vocabulary drives distant candidate discovery and the reducer.
# These are signals, never authorizations or proof of a user's long-term preference.
RULES = {
    "restriction": r"mai|non|niente|senza|vietat[oa]|evita|escludi|esclus[oa]|solo|soltanto|massimo|minimo|limite|obbligatori[oa]|never|no|not|cannot|can.t|don.t|must|avoid|exclude|without|only|limit",
    "exception": r"(?:questa|questo|this) (?:settimana|mese|volta|week|month|time)|oggi|stasera|today|tonight|eccezione|except",
    "transfer": r"vendut[oaie]|cedut[oaie]|regalat[oaie]|restituit[oaie]|sold|returned|gave away|no longer",
    "correction": r"anzi|rettifico|rettifica|corregg[oi]|correzione|invece|sostituisci|actually|instead|correction|replace|rather",
    "choice": r"(?:la|il|the) (?:prima|primo|seconda|secondo|terza|terzo|first|second|third)|scelgo|deciso|decidiamo|confermo|teniamo|facciamo|preferisco|preferirei|concordato|choose|chosen|decided|keep|prefer|confirmed|let.s",
    "goal": r"obiettivo|voglio|vorrei|goal|want|need|budget|vincol[oi]|constraint[s]?|remember|ricorda\w*",
    "discussion": r"discutiamone|parliamone|solo analisi|discussion only|discuss first",
}
# Detect challenges independently of the query terms. Generic mentions of
# today are not an exception, and previous model output remains only data.
CHALLENGE = (
    "|".join(RULES[k] for k in ("restriction", "correction", "transfer", "discussion"))
    + r"|eccezion[ei]|except|unless|tranne|salvo|a meno che"
)
COUNTER = re.compile(r"\b(?:" + CHALLENGE + r")\b", re.I)
SIGNALS = {key: re.compile(r"\b(?:" + rule + r")\b", re.I) for key, rule in RULES.items()}
FIRST = re.compile(
    r"\b(?:prim[oa] (?:domanda|messaggio|risposta)|first (?:message|question|answer)|inizio (?:della |di questa )?(?:chat|conversazione))\b",
    re.I,
)
CHOICE = re.compile(
    r"\b(?:(?:la |l['\u2019])?(?:opzione|proposta)|(?:the )?option|la|il|quell[oa]|the|keep|use|choose|take) (prim[oa]|second[oa]|terz[oa]|quart[oa]|first|second|third|fourth|[1-4]|(?:(?<=opzione )|(?<=proposta )|(?<=option ))[1-9][0-9]{0,4})\b(?! (?:volta|time|guerra|world war|parte della giornata|payment|instalments?|installments?|rata|pagamento|spesa)\b)",
    re.I,
)
OPTIONS = re.compile(
    r"(?:\b([1-9][0-9]{0,4}|[A-Z])[.):]\s|\b(?:option|opzione|proposta) ([1-9][0-9]{0,4}|[A-Z])\b)",
    re.I,
)
_ORDINALS = (
    {"prima", "primo", "first", "1"},
    {"seconda", "secondo", "second", "2"},
    {"terza", "terzo", "third", "3"},
    {"quarta", "quarto", "fourth", "4"},
)


# Inline lists also occur in user turns, for example "Options: A walk, B run".
# Require delimiter plus uppercase to avoid treating an ordinary article as a label.
_INLINE = re.compile(r"(?:^|[:,;])\s*([A-D])\s+(?=\w)")


def _labels(text: str) -> set[str]:
    labels = {(m[1] or m[2]).upper() for m in OPTIONS.finditer(text)}
    return labels | set(_INLINE.findall(text))


def _positions(question: str) -> list[int]:
    positions = []
    for match in CHOICE.finditer(question):
        term = match[1].casefold()
        if term.isdecimal():
            positions.append(int(term))
        else:
            positions.extend(n for n, names in enumerate(_ORDINALS, 1) if term in names)
    return positions


def choice_position(question: str) -> int | None:
    positions = _positions(question)
    return positions[0] if len(positions) == 1 else None


def _covers_choices(question: str, text: str) -> bool:
    # Do not combine positions from two different numbering systems.
    labels = _labels(text)
    positions = _positions(question)
    if not positions:
        return False
    last = max(2, *positions)
    if last > len(labels):
        return False
    numeric = {int(label) for label in labels if label.isdecimal()}
    letters = {ord(label) - 64 for label in labels if len(label) == 1 and "A" <= label <= "Z"}
    # A missing entry anywhere can indicate a truncated or merged list.
    return any(len(group) >= last and max(group) == len(group) for group in (numeric, letters))


RECALL = re.compile(
    r"\b(?:ricordi|riprend\w*|torna\w*|avev\w+|parlav\w+|decidemmo|esclus\w*|prima avevo|previously|earlier|remember|revisit|back to|did (?:we|i)|had we|we agreed)\b",
    re.I,
)
REVIEW = re.compile(
    r"\b(?:riassum\w*|riepilog\w*|ricapitol\w*|summari[sz]\w*|recap|intera (?:chat|conversazione)|whole conversation)\b",
    re.I,
)
HISTORY = re.compile(
    r"\b(?:inizialmente|in origine|originale|prima di|initially|originally|before|why|perch[eé])\b",
    re.I,
)
FOLLOW = re.compile(
    r"^(?:ok|s[iì]|va bene|continua|prosegui|approfondisci|yes|go on|continue|do it|tell me more)\s*[.!?]*$",
    re.I,
)
# Self-contained transforms are a separate purpose. Requiring a delimiter avoids
# treating "translate what we discussed" as independent.
STANDALONE = re.compile(
    r"^(?:traduci|translate|correggi la grammatica|proofread)[^:\n]{0,40}:\s*\S", re.I
)
BAN_QUERY = re.compile(
    r"\b(?:esclus\w*|evitare|vietat\w*|giorni|diviet\w*|ruled? out|excluded?|forbidden|avoid|days)\b",
    re.I,
)
STOP = frozenset(
    [
        "come",
        "cosa",
        "alla",
        "alle",
        "dagli",
        "agli",
        "della",
        "delle",
        "dello",
        "dallo",
        "nella",
        "nelle",
        "nello",
        "nell",
        "questa",
        "questo",
        "quello",
        "quella",
        "quali",
        "quando",
        "quanto",
        "quale",
        "avevo",
        "avevi",
        "avevamo",
        "detto",
        "prima",
        "seconda",
        "terza",
        "chat",
        "messaggio",
        "risposta",
        "opzione",
        "ricordami",
        "ricordi",
        "parliamo",
        "discorso",
        "riprendiamo",
        "riprendi",
        "tornando",
        "avevano",
        "stato",
        "about",
        "what",
        "when",
        "would",
        "could",
        "should",
        "that",
        "this",
        "have",
        "with",
        "your",
        "were",
        "where",
        "which",
        "earlier",
        "again",
        "remember",
        "from",
        "first",
        "second",
        "third",
        "option",
        "message",
        "answer",
        "please",
        "conversation",
        "back",
        "keep",
        "the",
        "and",
        "for",
        "but",
        "its",
        "was",
        "did",
        "why",
        "how",
        "has",
        "now",
        "our",
        "you",
        "are",
        "can",
        "may",
        "any",
        "all",
        "out",
        "his",
        "her",
        "che",
        "del",
        "nel",
        "non",
        "gli",
        "per",
        "con",
        "una",
        "dei",
        "dai",
        "sul",
        "mia",
        "mie",
        "mio",
        "suo",
        "sua",
        "tuo",
        "tua",
        "ora",
        "tra",
        "chi",
        "only",
        "solo",
    ]
)


def words(text: str) -> frozenset[str]:
    parts = re.findall(r"[^\W_]{3,48}", text.casefold())
    return frozenset(w for w in parts if w not in STOP)


_IDENTIFIER = re.compile(
    r"(?<![\w-])(?=[a-z0-9-]*\d)[a-z][a-z0-9]{0,15}(?:-[a-z0-9]{1,16}){1,4}(?![\w-])",
    re.I | re.ASCII,
)


def descriptive_terms(text: str) -> tuple[str, ...]:
    """Rank the description separately from mandatory literal identifiers."""
    return query_terms(_IDENTIFIER.sub(" ", text))


def identifiers(text: str) -> frozenset[str]:
    return frozenset(code.lower() for code in _IDENTIFIER.findall(text))


def query_terms(text: str) -> tuple[str, ...]:
    return tuple(sorted(words(text), key=lambda w: (-len(w), w))[:10])


def folded(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c)
    )


@dataclass(frozen=True, slots=True)
class Source:
    ref: UUID
    depth: int  # distance from the active tip before filtering
    question: str = field(repr=False)
    answer: str = field(repr=False)
    excerpt: str | None = field(default=None, repr=False)
    root: bool = False


class MemoryReader(Protocol):
    """Reserved for a future, independently authorized personal-memory capability."""

    def references(self, *, account: UUID, purpose: str, grant: UUID) -> tuple[UUID, ...]: ...


@dataclass(frozen=True, slots=True)
class Note:
    source: Source
    signals: frozenset[str]
    terms: frozenset[str] = field(repr=False)
    options: bool
    revises: UUID | None
    antecedent: UUID | None


@dataclass(frozen=True, slots=True)
class Segment:
    """Extractive index. A summary is always built from its sources, never another summary."""

    notes: tuple[Note, ...]
    topics: frozenset[str] = field(repr=False)


class State:
    """Fold an ordered path incrementally. Gaps delimit unrelated source spans."""

    def __init__(self) -> None:
        self.closed: list[Segment] = []
        self.pending: list[Note] = []
        self.latest: Note | None = None

    def append(self, source: Source) -> None:
        labels = frozenset(k for k, r in SIGNALS.items() if r.search(source.question))
        if COUNTER.search(source.question):
            labels = labels | {"challenge"}
        terms = words(source.question)
        previous = self.latest
        adjacent = bool(previous and previous.source.depth == source.depth + 1)
        if self.pending and (
            not adjacent or len(self.pending) >= 8 or RECALL.search(source.question)
        ):
            self.closed.append(self.segment())
            self.pending = []
        revises = None
        if previous and adjacent and "correction" in labels and "exception" not in labels:
            # Preserve the original and the correction. A link is a candidate, not an overwrite.
            revises = previous.source.ref
        antecedent = None
        if previous and adjacent and previous.options and CHOICE.search(source.question):
            antecedent = previous.source.ref
            labels = labels | {"choice"}
        note = Note(
            source,
            labels,
            terms,
            len(_labels(source.question)) >= 2 or len(_labels(source.answer)) >= 2,
            revises,
            antecedent,
        )
        self.pending.append(note)
        self.latest = note

    def segment(self) -> Segment:
        return Segment(tuple(self.pending), frozenset().union(*(n.terms for n in self.pending)))

    def segments(self) -> tuple[Segment, ...]:
        return (*self.closed, self.segment()) if self.pending else tuple(self.closed)


def quoted(question: str, excerpt: str | None) -> str:
    if not excerpt:
        return question
    return json.dumps(
        {"quoted_data": excerpt, "question": question}, ensure_ascii=False, separators=(",", ":")
    )


def estimate(text: str) -> int:
    """Soft ranking estimate only. Non-ASCII symbols, numbers and punctuation cost extra."""
    return sum(
        (len(s) + 2) // 3
        if s.isascii() and s.isalpha()
        else (len(s) + 1) // 2
        if s.isdigit()
        else 1
        if s.isascii()
        else len(s.encode())
        for s in re.findall(r"[A-Za-z]+|[0-9]+|[^\s]", text)
    ) + text.count("\n")


@dataclass(frozen=True, slots=True)
class Selection:
    readiness: ContextReadinessState
    pairs: tuple[ConversationExchange, ...] = ()
    refs: tuple[UUID, ...] = ()
    routing: tuple[str, ...] = field(default=(), repr=False)
    summaries: tuple[UUID, ...] = ()
    trimmed: bool = False
    estimated_tokens: int = 0
    upper_bound: int = 0
    required: frozenset[UUID] = frozenset()
    counters: frozenset[UUID] = frozenset()
    ambiguous_lists: tuple[UUID, ...] = ()
    insufficient_coverage: bool = False


def _digest(note: Note, keys: frozenset[str]) -> str:
    # Preserve the exact user text (including negations). Extract complete, bounded
    # assistant sentences only. No incomplete sentence is presented as an exact fact.
    if COUNTER.search(note.source.answer):
        return note.source.answer
    sentences = re.split(r"(?<=[.!?])\s+|\n+", note.source.answer)
    candidates = [s for s in sentences if s.strip() and len(s) <= 320]
    picked = max(candidates, key=lambda s: len(words(s) & keys), default="")
    # Excerpts contain no new assertions, grants or synthesized user instructions.
    if not picked:
        return '{"assistant_content_omitted":true}'
    return json.dumps({"partial_assistant_excerpt": picked}, ensure_ascii=False)


def _input_size(current: str, system: str, ceiling: int, measure: Callable[[str], int]) -> int:
    base = measure(current) + measure(system) + 64
    if base > ceiling:
        raise ValueError("input length")
    return base


def select_current_projection(
    *, current: str, system: str, ceiling: int, encoded_size: Callable[[str], int]
) -> Selection:
    """The structured envelope has no dialogue dependencies or optional history."""
    base = _input_size(current, system, ceiling, encoded_size)
    return Selection(
        ContextReadinessState.READY,
        estimated_tokens=estimate(current) + estimate(system) + 64,
        upper_bound=base,
    )


def select_context(
    question: str,
    sources: tuple[Source, ...],
    *,
    current: str,
    system: str,
    ceiling: int,
    has_quote: bool = False,
    incomplete: bool = False,
    overflow: bool = False,
    ranking: tuple[UUID, ...] = (),
    summarize: bool = True,
    lexical: bool = True,
    encoded_size: Callable[[str], int] | None = None,
) -> Selection:
    """Resolve dependencies before optional recency. Never truncate a required instruction."""
    missing = Selection(ContextReadinessState.NEEDS_CLARIFICATION)
    first = bool(
        FIRST.search(question) and (sources or incomplete or not FIRST.fullmatch(question))
    )
    ordinal = bool(CHOICE.search(question)) and not first and not has_quote
    recap = bool(REVIEW.search(question))
    recall = bool(RECALL.search(question))
    follow = bool(FOLLOW.fullmatch(question.strip()))
    keys = words(question)
    codes = identifiers(question)
    if STANDALONE.search(question) and not has_quote:
        sources = ()
        first = ordinal = recap = recall = follow = overflow = False
    state = State()
    for source in sources:
        state.append(source)
    segments = state.segments()
    notes = [n for seg in segments for n in seg.notes]
    if overflow:
        return Selection(ContextReadinessState.NEEDS_CLARIFICATION, insufficient_coverage=True)
    if first and not any(s.root for s in sources):
        return missing
    required: set[UUID] = set()
    exact: set[UUID] = set()
    choices = [n for n in notes if n.options]
    if first:
        exact.update(s.ref for s in sources if s.root)
    if ordinal:
        # A preference verb or ordinal shared with an older prompt cannot
        # disambiguate two lists. Rank only by the remaining terms.
        topic_keys = keys.difference(
            {
                "preferisco",
                "preferirei",
                "scelgo",
                "direi",
                "prefer",
                "choose",
                "one",
                "primo",
                "secondo",
                "terzo",
                "quarto",
                "quarta",
                "fourth",
                "proposta",
                "piano",
            }
        )
        matches = [n for n in choices if topic_keys & n.terms]
        if len(matches) == 1:
            proposed = matches[0].source
        elif len(choices) == 1:
            proposed = choices[-1].source
        else:
            return Selection(
                ContextReadinessState.NEEDS_CLARIFICATION,
                ambiguous_lists=tuple(n.source.ref for n in (matches or choices)),
            )
        if not any(
            _covers_choices(question, side) for side in (proposed.question, proposed.answer)
        ):
            return missing
        exact.add(proposed.ref)
    if follow and not has_quote:
        if not notes or notes[-1].source.depth != 0:
            return missing
        if (
            re.fullmatch(r"(?:ok|yes|s[iì]|va bene)[.!?]*", question.strip(), re.I)
            and notes[-1].options
        ):
            return missing
        exact.add(notes[-1].source.ref)

    decision_depths = {n.source.depth for n in notes if n.signals - {"exception"}}
    scores: dict[UUID, int] = {}
    for note in notes:
        s = note.source
        score = 3 * len(keys & note.terms) + len(keys & words(s.answer))
        if not score and keys and any(not term.isascii() for term in keys | note.terms):
            score = int(bool({folded(k) for k in keys} & {folded(k) for k in note.terms}))
        if codes:
            # Even one transposed digit changes the referent. Lexical overlap
            # can rank within an exact match but cannot repair a missing code.
            score = score + 1 if codes <= identifiers(s.question + " " + s.answer) else 0
        if lexical and score:
            scores[s.ref] = score
        # A partial assistant excerpt can reverse a statement by omitting a
        # qualification. Preserve the entire exchange or abstain.
        if COUNTER.search(s.answer) and (score or note.signals or recall or recap or s.depth < 3):
            exact.add(s.ref)
        # Temporal mentions alone are not constraints. Keep exceptions next
        # to a decision even if the question does not repeat the same nouns.
        if note.signals - {"exception"} or (
            "exception" in note.signals and (score or s.depth < 3 or s.depth + 1 in decision_depths)
        ):
            required.add(s.ref)
            if note.revises:
                required.add(note.revises)
            if note.antecedent:
                exact.add(note.antecedent)
    # Precomputed offline order only. No callback sees the question, source
    # bodies or unresolved candidates, even when the ranking is malformed.
    if type(ranking) is not tuple or any(type(ref) is not UUID for ref in ranking):
        raise ValueError("invalid_offline_ranking")
    if ranking and sources:
        allowed = {s.ref for s in sources}
        # A rank is per original passage, not per rewrite. Ignore unknown
        # and repeated references *before* taking the three admitted hits.
        admitted = 0
        for ref in ranking:
            if ref not in allowed or (codes and ref not in scores):
                continue
            allowed.remove(ref)
            scores[ref] = scores.get(ref, 0) + 1
            admitted += 1
            if admitted == 3:
                break
    ranked = sorted(
        (s for s in sources if s.ref in scores), key=lambda s: (-scores[s.ref], s.depth, s.ref)
    )
    if recall and not has_quote and not first and not ordinal:
        if codes and not ranked:
            return missing
        if ranked:
            exact.add(ranked[0].ref)
        elif not recap and not (
            required and (BAN_QUERY.search(question) or not keys or HISTORY.search(question))
        ):
            return missing
    required.update(exact)
    if recap and not sources and not has_quote and len(question.split()) <= 3:
        return missing

    # Account for escaped content before compacting assistant replies. Keep
    # the dialogue projection's independent UTF-8 measure in Selection.
    measure = encoded_size or (lambda text: len(text.encode()))
    base = _input_size(current, system, ceiling, measure)
    soft = estimate(current) + estimate(system) + 64
    target = 6000 if recap else 4000 if recall or ordinal else 2200
    chosen: dict[UUID, tuple[str, str]] = {}
    summaries: list[UUID] = []
    by_ref = {n.source.ref: n for n in notes}

    def compact_answer(note: Note) -> str:
        original = note.source.answer
        if COUNTER.search(original):
            return original
        if not summarize or len(original.encode()) <= 480:
            return original
        digest = _digest(note, keys)
        return digest if len(digest.encode()) < len(original.encode()) else original

    # Reserve the mandatory set as a whole. A greedy prefix could take all
    # available space before the last correction. Compact only older assistant
    # replies, never user text, an exact antecedent or the last two responses.
    smaller: list[Source] = []
    for s in sources:
        if s.ref not in required:
            continue
        user = quoted(s.question, s.excerpt)
        answer = s.answer
        if summarize and s.ref not in exact and s.depth >= 2:
            if len(answer.encode()) <= 480:
                smaller.append(s)
            else:
                answer = compact_answer(by_ref[s.ref])
        chosen[s.ref] = user, answer
        base += measure(user) + measure(answer) + 64
    if base > ceiling:
        # Keep the usual representation when it fits. Under pressure extract
        # only as many additional replies as needed, least relevant first.
        for s in sorted(smaller, key=lambda s: (scores.get(s.ref, 0), -s.depth)):
            digest = _digest(by_ref[s.ref], keys)
            saving = measure(s.answer) - measure(digest)
            if saving <= 0:
                continue
            chosen[s.ref] = chosen[s.ref][0], digest
            base -= saving
            if base <= ceiling:
                break
        if base > ceiling:
            return Selection(ContextReadinessState.NEEDS_CLARIFICATION, insufficient_coverage=True)
    for ref, (user, answer) in chosen.items():
        soft += estimate(user) + estimate(answer) + 64
        if answer != by_ref[ref].source.answer:
            summaries.append(ref)

    def add(ref: UUID, *, compact: bool = False) -> None:
        nonlocal base, soft
        if ref in chosen:
            return
        note = by_ref[ref]
        s = note.source
        user = quoted(s.question, s.excerpt)
        answer = compact_answer(note) if compact else s.answer
        size = measure(user) + measure(answer) + 64
        if base + size > ceiling:
            return
        cost = estimate(user) + estimate(answer) + 64
        if soft + cost > target:
            return
        chosen[ref] = (user, answer)
        if answer != s.answer:
            summaries.append(ref)
        base += size
        soft += cost

    # A resolved, distant question should not drag an unrelated recent topic
    # into the prompt. Leave the local conversation intact for open questions.
    focused = not (recap or follow or has_quote) and (
        first
        or ordinal
        or recall
        or (
            bool(ranked)
            and ranked[0].depth >= 8
            and not any(s.depth < 3 for s in ranked)
            and "?" in question
        )
    )
    if not focused:
        for s in reversed(sources[-3:]):
            if s.depth < 3:
                add(s.ref)
    for s in ranked[:5]:
        add(s.ref, compact=s.depth >= 3)
    if recap or recall:
        for seg in reversed(segments):
            if not recap and not keys & seg.topics:
                continue
            representative = max(seg.notes, key=lambda n: (len(n.terms & keys), bool(n.signals)))
            add(representative.source.ref, compact=True)
    if not focused:
        for s in reversed(sources):
            if s.depth < 8:
                add(s.ref, compact=s.depth >= 3)
    picked = [s for s in sources if s.ref in chosen]
    pairs = tuple(ConversationExchange(k, *chosen[s.ref]) for k, s in enumerate(picked, 1))
    trimmed = incomplete or len(picked) != len(sources) or bool(summaries)
    return Selection(
        ContextReadinessState.PARTIAL_WITH_DECLARED_LIMITATION
        if trimmed
        else ContextReadinessState.READY,
        pairs,
        tuple(s.ref for s in picked),
        tuple(s.question for s in picked if s.depth < 4),
        tuple(summaries),
        trimmed,
        soft,
        len(current.encode())
        + len(system.encode())
        + 64
        + sum(len(p.user.encode()) + len(p.assistant.encode()) + 64 for p in pairs),
        frozenset(required),
        frozenset(
            s.ref
            for s in picked
            if "challenge" in by_ref[s.ref].signals or COUNTER.search(s.answer)
        ),
    )
