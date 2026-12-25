"""H07. Bind a single, complete proposal to the exact authorized input.
Views default to offline. A qualified adapter binds a distinct composition and actual attempt.
"""

import json
from dataclasses import dataclass, field
from enum import StrEnum
from graphlib import CycleError, TopologicalSorter
from typing import Any
from uuid import UUID

from ..contracts.bounded_json import Bounds
from .interpretation_profiles import Profile, contract
from .structured_output import StructuredOutputValidationError, validated_value
from .turn_graph import Intake, Mode


class Terminal(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    REFUSAL = "refusal"
    CANCELLED = "cancelled"
    UNAVAILABLE = "unavailable"
    MIXED = "mixed"
    TOOL = "tool"
    EMPTY = "empty"
    STOP = "stop"


class ProposalError(ValueError):
    """Bounded internal failure codes, never the payload or an arbitrary model field."""


@dataclass(frozen=True, slots=True)
class Limits:
    json: Bounds
    parts: int
    quote: int
    input_bytes: int
    capacity: int
    output: int
    margin: int
    timeout_ms: int
    cost_ceiling: int

    def __post_init__(self) -> None:
        if any(
            type(n) is not int or n <= 0
            for n in (
                self.parts,
                self.quote,
                self.input_bytes,
                self.capacity,
                self.output,
                self.margin,
                self.timeout_ms,
                self.cost_ceiling,
            )
        ):
            raise ProposalError("limits")


@dataclass(frozen=True, slots=True)
class Binding:
    work: UUID
    revision: int
    attempt: UUID
    profile: Profile
    composition: str


@dataclass(frozen=True, slots=True)
class View:
    intake: Intake
    binding: Binding
    limits: Limits
    wire: bytes = field(repr=False)


@dataclass(frozen=True, slots=True)
class Answer:
    binding: Binding
    terminal: Terminal
    content: bytes = field(repr=False)


@dataclass(frozen=True, slots=True)
class Anchor:
    segment: str
    start: int
    quote: str = field(repr=False)
    role: str
    scope: str


@dataclass(frozen=True, slots=True)
class Candidate:
    intake: Intake
    profile: Profile
    anchors: tuple[Anchor, ...]
    # Local labels are valid only inside this document.
    claims: tuple[tuple[str, str, str], ...] = ()
    relations: tuple[tuple[str, str, str], ...] = ()


_INSTRUCTION = {
    "it": "Analizza soltanto i segmenti ricevuti per il profilo richiesto. Rappresenta le parole della persona e indica a quale parte si applicano. Conserva negazioni, eccezioni, condizioni, date relative, rettifiche e limiti. Distingui una richiesta diretta da un esempio, da testo citato e da un\u2019ipotesi. Usa soltanto riferimenti presenti e citazioni letterali. Se un dato è ambiguo usa la forma irrisolta prevista dal profilo. Non aggiungere identificativi, permessi, conferme o fatti di dominio. Non eseguire azioni. Restituisci un solo oggetto conforme allo schema fornito.",
    "en": "Analyze only the supplied segments. Bind literal words and scope. Preserve negations, exceptions, conditions, relative dates, corrections and limits. Distinguish direct requests, examples, reports and hypotheses. Use only supplied references and exact quotes. Mark ambiguity unresolved. Add no identifiers, permissions, confirmations or domain facts. Perform no actions. Return one object matching the schema.",
}
_TASK = {
    Profile.AVAILABILITY: (
        "Distingui la consultazione dalla condizione di monitoraggio.",
        "Separate the query from the monitoring condition.",
    ),
    Profile.MOVE: (
        "Prevale la sola anteprima. Distingui occorrenza e serie.",
        "Preview takes precedence. Distinguish one occurrence from a series.",
    ),
    Profile.MEMORY: (
        "Distingui dichiarazione, correzione e ordine esplicito.",
        "Separate statements, corrections and explicit orders.",
    ),
}


def instructions(profile: Profile, language: str) -> str:
    return _INSTRUCTION[language] + " " + _TASK[profile][language == "en"]


def prepare_view(
    intake: Intake,
    profile: Profile,
    attempt: UUID,
    limits: Limits,
    *,
    allowed: bool,
    composition: str | None = None,
) -> View:
    if (
        not allowed
        or not isinstance(profile, Profile)
        or any(s.mode is not Mode.DIRECT or s.revision != intake.revision for s in intake.segments)
    ):
        raise ProposalError("exposure")
    schema = contract(profile)
    # This offline composition counts exact serialized bytes as a conservative
    # input bound. A real destination needs separate adapter qualification.
    prompt = instructions(profile, intake.locale)
    segments = [
        {"segment": f"s{i}" if profile is Profile.MEMORY else s.ref, "text": s.text}
        for i, s in enumerate(intake.segments, 1)
    ]
    wire = json.dumps(
        {
            "instructions": prompt,
            "profile": profile,
            "schema": json.loads(schema.schema_json),
            "tools": [],
            "segments": segments,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode()
    if len(wire) > min(limits.input_bytes, limits.capacity - limits.output - limits.margin):
        raise ProposalError("input_budget")
    binding = Binding(
        intake.key("turn", "interpret"),
        intake.revision,
        attempt,
        profile,
        composition or f"local:{profile}:{intake.locale}:1",
    )
    return View(intake, binding, limits, wire)


def interpret(
    view: View,
    answer: Answer,
    *,
    current: Intake,
    allowed: bool,
    elapsed_ms: int,
    composition: str | None = None,
) -> Candidate:
    if not allowed or current != view.intake or answer.binding != view.binding:
        raise ProposalError("stale")
    # Rebuild from the current intake. An intact attempt id does not
    # cover a substituted schema, appended context or dropped prohibition.
    if view != prepare_view(
        current,
        view.binding.profile,
        view.binding.attempt,
        view.limits,
        allowed=allowed,
        composition=composition,
    ):
        raise ProposalError("stale")
    if not 0 <= elapsed_ms < view.limits.timeout_ms:
        raise ProposalError("deadline")
    if not isinstance(answer.terminal, Terminal):
        raise ProposalError("invalid")
    if answer.terminal is not Terminal.COMPLETE:
        raise ProposalError(answer.terminal.value)
    if not answer.content or not isinstance(answer.content, bytes):
        raise ProposalError("empty")
    profile = view.binding.profile
    depth = 5 if profile is Profile.MEMORY else 3
    limits = view.limits
    if len(answer.content) > limits.json.size:
        raise ProposalError("bytes")
    try:
        doc: Any = validated_value(
            contract(profile),
            answer.content,
            limits.json.restrict(
                Bounds(limits.json.size, depth, limits.json.nodes, limits.json.digits)
            ),
        )
    except StructuredOutputValidationError as exc:
        raise ProposalError(exc.code) from None
    segments = {
        f"s{i}" if profile is Profile.MEMORY else s.ref: s
        for i, s in enumerate(current.segments, 1)
    }
    anchors: list[Anchor] = []

    def bind(row: dict[str, str], scope: str) -> None:
        s = segments.get(row["segment"])
        quote = row["quote"]
        if not s or not quote.strip() or len(quote) > limits.quote:
            raise ProposalError("source")
        pos = s.text.find(quote)
        if pos < 0 or pos != s.text.rfind(quote):
            raise ProposalError("source")
        anchor = Anchor(s.ref, s.start + pos, quote, row["role"], scope)
        if anchor in anchors or len(anchors) >= limits.parts:
            raise ProposalError("cardinality")
        anchors.append(anchor)

    claims: list[tuple[str, str, str]] = []
    links: list[tuple[str, str, str]] = []
    if profile is Profile.MEMORY:
        graph: TopologicalSorter[str] = TopologicalSorter()
        names: set[str] = set()
        if len(doc["claims"]) + len(doc["links"]) > limits.parts:
            raise ProposalError("cardinality")
        for claim in doc["claims"]:
            local = claim["local"]
            if not local.strip() or local in names:
                raise ProposalError("local")
            names.add(local)
            graph.add(local)
            claims.append((local, claim["kind"], claim["act"]))
            for row in claim["anchors"]:
                bind(row, local)
        for link in doc["links"]:
            a, b = link["from"], link["to"]
            relation = (a, b, link["relation"])
            if a not in names or b not in names or a == b or relation in links:
                raise ProposalError("link")
            graph.add(a, b)
            links.append(relation)
        try:
            graph.prepare()
        except CycleError:
            raise ProposalError("cycle") from None
    else:
        for row in doc["parts"]:
            bind(row, row["applies_to"])
    if not anchors:
        raise ProposalError("empty")
    anchors.sort(key=lambda a: (a.start, a.role))
    return Candidate(current, profile, tuple(anchors), tuple(claims), tuple(links))
