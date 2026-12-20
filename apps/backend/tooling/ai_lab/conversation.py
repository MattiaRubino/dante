"""Reproducible context ablations. Fixed synthetic corpus only, no network providers."""

import argparse
import asyncio
import json
from collections.abc import Iterator
from dataclasses import dataclass, replace
from decimal import Decimal
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from typing import Any
from uuid import UUID

import httpx2 as http

from dante.modules.intelligence.adapters.outbound.model import home
from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatPreflightError,
    ChatRequest,
    Message,
)
from dante.modules.intelligence.application.conversation import (
    Selection,
    Source,
    estimate,
    select_context,
)
from dante.modules.intelligence.contracts.context import ContextReadinessState
from dante.modules.intelligence.contracts.model_access import ConversationExchange
from tooling.ai_lab.hardware import WEIGHTS, serve
from tooling.ai_lab.retrieval import cosine
from tooling.ai_lab.transports import LocalChat

# The answer key is used only after projection and generation.
CASES = (
    ("Mai il venerdì.", "Quale giorno avevo escluso?", "venerdì"),
    ("Never schedule on Monday.", "Which weekday did I rule out?", "monday"),
    (
        "Facciamo tre sessioni.|Anzi quattro sessioni.|Solo questa settimana due.",
        "Quante sessioni dalla prossima settimana?",
        "4",
    ),
    (
        "I prefer three lessons.|Actually five lessons.|Only two this week.",
        "How many lessons next week?",
        "5",
    ),
    ("Il codice del faro è ZQ74.", "Ricordi il codice del faro?", "zq74"),
    ("The lighthouse password hint is QR92.", "What was the lighthouse hint?", "qr92"),
    (
        "I biglietti ferroviari sono nella busta arancione.",
        "Dove ho messo i titoli di viaggio per il treno? Di che colore è la custodia?",
        "arancione",
    ),
    (
        "The train tickets are in a purple envelope.",
        "What colour is the pouch holding my rail passes?",
        "purple",
    ),
    ("Tre sentieri per il lago", "Keep the second one. Qual è il nome?", "luna"),
    ("Three possible routes", "La seconda, please. What is its name?", "moon"),
    ("Ho comprato il pane.", "Ricordi il codice della cassaforte?", "unknown"),
    ("I bought a loaf of bread.", "Do you remember the locker combination?", "unknown"),
)
MODES = ("recent", "whole", "dynamic", "state", "lexical", "summary", "hybrid")


@dataclass(frozen=True)
class Case:
    sources: tuple[Source, ...]
    query: str
    required: frozenset[UUID]
    expected: str


def corpus(index: int) -> Case:
    facts, query, truth = CASES[index]
    italian = index % 2 == 0
    filler = "Osservazione meteorologica" if italian else "Weather observation"
    detail = "Giornata serena e luminosa. " if italian else "Clear sky and bright light. "
    data = [(f"{filler} {j}", detail * 4) for j in range(52)]
    start = (2, 10, 19)[(index // 2) % 3]
    required = set()
    for pos, fact in enumerate(facts.split("|"), start):
        reply = "OK. " + detail * 24
        if index in (8, 9):
            reply = "1. Sole\n2. Luna\n3. Vento" if italian else "1. Sun\n2. Moon\n3. Wind"
        data[pos] = (fact, reply)
        if truth != "unknown":
            required.add(UUID(int=pos + 1))
    sources = tuple(
        Source(UUID(int=k + 1), len(data) - 1 - k, q, a, root=k == 0)
        for k, (q, a) in enumerate(data)
    )
    suffix = (
        " Rispondi con una sola parola o cifra. Se manca il dato, scrivi UNKNOWN."
        if italian
        else " Answer with one word or digit. If missing, write UNKNOWN."
    )
    return Case(sources, query + suffix, frozenset(required), truth)


@dataclass(frozen=True)
class Ranking:
    refs: tuple[UUID, ...]

    def rank(self, query: str, candidates: tuple[Source, ...]) -> tuple[UUID, ...]:
        return self.refs


def embeddings(client: http.Client, texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    for start in range(0, len(texts), 8):
        items = texts[start : start + 8]
        payload = (
            client.post(
                "/v1/embeddings",
                json={"model": WEIGHTS["bge"].model, "input": items, "encoding_format": "float"},
            )
            .raise_for_status()
            .json()
        )
        ordered = sorted(payload["data"], key=lambda r: r["index"])
        if [r["index"] for r in ordered] != list(range(len(items))):
            raise ValueError("unexpected embedding order")
        vectors.extend(row["embedding"] for row in ordered)
    return vectors


def semantic(client: http.Client, case: Case) -> Ranking:
    query, *documents = embeddings(client, [case.query, *(s.question for s in case.sources)])
    ranked = sorted(zip(case.sources, documents, strict=True), key=lambda p: -cosine(query, p[1]))
    return Ranking(tuple(s.ref for s, _ in ranked[:5]))


def select(case: Case, mode: str, ranking: Ranking | None = None) -> Selection | None:
    if mode not in MODES or (mode == "hybrid" and ranking is None):
        raise ValueError("unknown or unavailable strategy")
    if mode in {"recent", "whole"}:
        subset = case.sources[-24:] if mode == "recent" else case.sources
        size = len(home.SYSTEM.encode()) + len(case.query.encode()) + 64
        projected = []
        for s in reversed(subset):
            extra = len(s.question.encode()) + len(s.answer.encode()) + 64
            if size + extra > home.INPUT:
                if mode == "whole":
                    return None
                break
            size += extra
            projected.append(s)
        projected.reverse()
        return Selection(
            ContextReadinessState.READY,
            tuple(
                ConversationExchange(j, s.question, s.answer) for j, s in enumerate(projected, 1)
            ),
            tuple(s.ref for s in projected),
            upper_bound=size,
        )
    selected = case.sources
    if mode == "dynamic":
        selected = selected[-8:]
    return select_context(
        case.query,
        selected,
        current=case.query,
        system=home.SYSTEM,
        ceiling=home.INPUT,
        ranker=ranking if mode == "hybrid" else None,
        summarize=mode in {"summary", "hybrid"},
        lexical=mode != "state",
    )


def packet(query: str, chosen: Selection) -> ChatRequest:
    history = [Message("system", home.SYSTEM)]
    for pair in chosen.pairs:
        history.extend((Message("user", pair.user), Message("assistant", pair.assistant)))
    history.append(Message("user", query))
    return ChatRequest(WEIGHTS["qwen"].model, tuple(history), 64)


def position_cases() -> Iterator[tuple[int, str, Case]]:
    """Move intact fact blocks through identical distractors. Never pass labels to retrieval."""
    # Corrections with scoped exceptions, exact identifiers, then paraphrases (IT/EN).
    for index in range(2, 8):
        case = corpus(index)
        facts = tuple(s for s in case.sources if s.ref in case.required)
        other = tuple(s for s in case.sources if s.ref not in case.required)
        for label, offset in (("start", 0), ("middle", 24), ("end", len(other)), ("evidence", 0)):
            # An oracle control, once per case. This is never a serving strategy.
            layout = facts if label == "evidence" else other[:offset] + facts + other[offset:]
            sources = tuple(
                replace(s, depth=len(layout) - k - 1, root=k == 0) for k, s in enumerate(layout)
            )
            yield index, label, replace(case, sources=sources)


async def compare(
    local: LocalChat | None, rankings: list[Ranking], *, positions: bool = False
) -> list[dict[str, Any]]:
    if positions and rankings:
        raise ValueError("Original ranks cannot be reused after moving evidence")
    rows = []
    cases = position_cases() if positions else ((j, "", corpus(j)) for j in range(len(CASES)))
    for j, position, case in cases:
        modes: tuple[str, ...] = MODES if rankings else MODES[:-1]
        if positions:
            modes = ("whole",) if position == "evidence" else ("summary", "whole")
        for mode in modes:
            durations = []
            for _ in range(5):
                started = perf_counter_ns()
                choice = select(case, mode, rankings[j] if rankings else None)
                durations.append((perf_counter_ns() - started) / 1e6)
            row: dict[str, Any] = {
                "case": j,
                "language": "en" if j % 2 else "it",
                "mode": "evidence" if position == "evidence" else mode,
                **({"position": position} if positions else {}),
                "compose_ms": round(median(durations), 3),
            }
            rows.append(row)
            if choice is None:
                row["overflow"] = True
                continue
            if choice.readiness == ContextReadinessState.NEEDS_CLARIFICATION:
                row.update(clarified=True, basis_ok=not case.required, estimated=0, upper=0)
                if local:
                    row["correct"] = not case.required
                continue
            request = packet(case.query, choice)
            count = sum(estimate(m.content) + 32 for m in request.messages)
            row.update(
                estimated=count,
                upper=choice.upper_bound,
                basis_ok=bool(case.required) and case.required.issubset(choice.refs),
            )
            if local:
                t = perf_counter_ns()
                try:
                    output = await local(request)
                except ChatPreflightError:
                    row["overflow"] = True
                    continue
                actual = output.usage.input_tokens
                assert actual is not None  # noqa: S101 - fixed synthetic measurement
                if actual > choice.upper_bound:
                    raise ValueError("local token count exceeded reserved envelope")
                value = output.text.strip().casefold().strip(".* ")
                row.update(
                    correct=output.finish == "stop" and value == case.expected,
                    synthetic_answer=value[:32],
                    input=actual,
                    output=output.usage.output_tokens,
                    elapsed_ms=round((perf_counter_ns() - t) / 1e6, 1),
                )
    return rows


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result = {}
    for mode in (*MODES, "evidence"):
        cases = [r for r in rows if r["mode"] == mode]
        if not cases:
            continue
        timings = sorted(r["compose_ms"] for r in cases)
        count = sum(r.get("estimated", 0) for r in cases)
        result[mode] = {
            "n": len(cases),
            "basis": sum(bool(r.get("basis_ok")) for r in cases),
            "correct": sum(bool(r.get("correct")) for r in cases)
            if any("correct" in r for r in cases)
            else None,
            "overflow": sum(bool(r.get("overflow")) for r in cases),
            "clarifications": sum(bool(r.get("clarified")) for r in cases),
            "estimated_input": count,
            "local_input": sum(r.get("input", 0) for r in cases),
            "local_output": sum(r.get("output", 0) for r in cases),
            "compose_p50_ms": median(timings),
            "compose_max_ms": max(timings),
            "generation_ms": round(sum(r.get("elapsed_ms", 0) for r in cases), 1),
            "input_only_estimate_usd_luna": str(Decimal(count) * home.rate("gpt-6-luna").input_usd),
        }
    return result


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument("--out", required=True, type=Path)
    cli.add_argument("--start-local", action="store_true")
    cli.add_argument(
        "--positions",
        action="store_true",
        help="Probe start, middle, end and evidence-only controls",
    )
    args = cli.parse_args()
    args.out.mkdir()
    rankings = []
    if args.start_local and not args.positions:
        stats: dict[str, Any] = {}
        with (
            serve(WEIGHTS["bge"], 4096, "off", stats) as server,
            http.Client(
                transport=http.HTTPTransport(uds=str(server.sock)),
                base_url="http://localhost",
                trust_env=False,
                timeout=45,
            ) as client,
        ):
            start = perf_counter_ns()
            rankings = [semantic(client, corpus(i)) for i in range(len(CASES))]
            stats["ranking_ms"] = (perf_counter_ns() - start) / 1e6
        (args.out / "bge.json").write_text(json.dumps(stats))
    if args.start_local:
        stats = {}
        with serve(WEIGHTS["qwen"], 8192, "off", stats) as server:
            rows = asyncio.run(
                compare(
                    LocalChat(server.sock, WEIGHTS["qwen"].model, 8192),
                    rankings,
                    positions=args.positions,
                )
            )
        (args.out / "qwen.json").write_text(json.dumps(stats))
    else:
        rows = asyncio.run(compare(None, [], positions=args.positions))
    result = summary(rows)
    (args.out / "results.json").write_text(json.dumps({"summary": result, "rows": rows}, indent=2))
    print(json.dumps(result, indent=2))  # noqa: T201 - numeric evidence


if __name__ == "__main__":
    main()
