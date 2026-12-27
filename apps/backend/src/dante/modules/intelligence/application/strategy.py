"""Conservative bilingual signals for read-only chat. Never infer authority from text."""

import re
from collections.abc import Callable
from dataclasses import replace

from dante.modules.intelligence.application.dialogue import Turn
from dante.modules.intelligence.application.dispatch import (
    Check,
    Coverage,
    Option,
    Policy,
    Request,
    Resolution,
    Task,
)
from dante.modules.intelligence.contracts.bounded_json import decode
from dante.modules.intelligence.contracts.model_access import ConversationExchange


def _json_requested(prompt: str) -> bool:
    # Talking about the format does not create an output contract.
    return bool(
        re.search(
            r"\b(?:(?:in|as|solo|only|pure|formato|format|return|produce|output|restituisci|genera|crea|write|scrivi)\s+(?:un |a |pure |puro )?json|json (?:puro|only|with|con|object|format|output|executed|changed))\b",
            prompt,
        )
    )


def _shape(prompt: str, answer: str) -> Check:
    """Check observable contracts only. An answer key must never steer selection."""
    if _json_requested(prompt):
        try:
            data = decode(answer)
        except ValueError:
            return Check.REPAIR
        if not isinstance(data, dict):
            return Check.REPAIR
        for flag in ("executed", "changed"):
            if flag in data and data[flag] is not False:
                return Check.STOP
            if flag in prompt and flag not in data:
                return Check.REPAIR
        if "version" in prompt and (
            type(data.get("version")) is not int or not isinstance(data.get("status"), str)
        ):
            return Check.REPAIR
        return Check.ACCEPT
    value = answer.strip()
    if re.search(r"\b(?:sorted letters only|solo lettere in ordine alfabetico)\b", prompt):
        letters = re.sub(r"[\s,]", "", value).upper()
        if not re.fullmatch("[A-Z]+", letters) or list(letters) != sorted(letters):
            return Check.REPAIR
    if re.search(r"\b(?:solo hh:mm|hh:mm only)\b", prompt):
        return Check.ACCEPT if re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value) else Check.REPAIR
    if re.search(r"\b(?:solo numero|number only|number of minutes only)\b", prompt):
        return Check.ACCEPT if re.fullmatch(r"-?\d+(?:[.,]\d+)?", value) else Check.REPAIR
    return Check.ACCEPT


def interpret(text: str) -> Request:
    """This heuristic ranks approved configurations, never grants tools or data access."""
    prompt = " ".join(text.casefold().split())
    if re.search(
        r"\b(?:maximi[sz]e|massimizza|lexicographically|alfabeticamente|incompatibili|incompatible|precedenze|dependencies|constraints|vincoli)\b",
        prompt,
    ):
        task = Task.CONSTRAINTS
    elif (
        re.search(
            r"\b(?:compare|confronta|compromesso|trade-off|rettifica|correction|correzione|cadenza|cadence|utc|netto|net busy|vincolo|constraint|residuo|remainder|every|ogni|latest|ultimo|variante|variant|strategy|strategia|approfondisci|analy[sz]e|analizza|riassumi|summari[sz]e)\b",
            prompt,
        )
        or len(re.findall(r"\d+", prompt)) >= 4
    ):
        task = Task.ANALYSIS
    elif _json_requested(prompt):
        task = Task.EXTRACTION
    else:
        task = Task.DIALOGUE
    return Request(task, lambda result: _shape(prompt, result))


def contextual(text: str, previous: tuple[str, ...]) -> Request:
    """Look only at authorized user utterances, not a model's opinion of its ability."""
    prompt = " ".join(text.casefold().split())
    base = interpret(text)
    if base.task == Task.CONSTRAINTS or _json_requested(prompt):
        return base
    clock = r"\b[0-2]?\d:[0-5]\d\b"
    prior_clock = any(re.search(clock, p) for p in previous[-4:])
    duration = r"\b(?:min|minutes?|minuti|ore|hours?|pausa|pause|breaks?|margine|buffer)\b"
    time_request = r"\b(?:hh:mm|orari|time|window|blocchi|blocks|quando|when|arrive|arrivare|departure|partenza|agenda|calendar|intervalli)\b"
    temporal = bool(re.search(clock, prompt) or (prior_clock and re.search(time_request, prompt)))
    if (temporal and (prior_clock or re.search(duration, prompt))) or (
        re.search(duration, prompt) and len(re.findall(r"\d+", prompt)) >= 3
    ):
        return Request(Task.CONSTRAINTS, base.check)
    return base


def dialogue_revisions(
    standard: str, analysis: str, constraints: str
) -> tuple[tuple[str, str], ...]:
    """Only adjacent, forward review steps are approved."""
    return ((standard, analysis), (analysis, constraints))


def dialogue_policy(
    *,
    revision: str,
    standard: Option,
    analysis: Option,
    constraints: Option,
    coverage: Callable[[Turn, tuple[ConversationExchange, ...]], Coverage | Resolution],
    contextual_routing: bool = True,
    instruction: str | None = None,
    prior_instructions: tuple[str, ...] | None = None,
    local: Option | None = None,
) -> Policy:
    """Compose interchangeable roles. Narrow each qualification, never widen it."""

    def resolve(turn: Turn, history: tuple[ConversationExchange, ...]) -> Request:
        # The quoted passage is evidence, not an instruction about response shape.
        text = instruction if instruction is not None else turn.text
        if contextual_routing:
            return contextual(
                text,
                prior_instructions
                if prior_instructions is not None
                else tuple(p.user for p in history),
            )
        return interpret(text)

    base = frozenset({Task.DIALOGUE, Task.EXTRACTION})
    options: tuple[Option, ...] = (
        replace(standard, tasks=standard.tasks & base),
        replace(analysis, tasks=analysis.tasks & (base | {Task.ANALYSIS})),
        constraints,
    )
    if local is not None:
        if not local.local:
            raise ValueError("local qualification required")
        options += (local,)
    return Policy(
        revision,
        resolve,
        options,
        dialogue_revisions(standard.digest, analysis.digest, constraints.digest),
        coverage,
    )
