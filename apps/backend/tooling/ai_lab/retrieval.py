"""Paired retrieval smoke against a fixed synthetic collection. No user store."""

import argparse
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx2 as http

from tooling.ai_lab.hardware import WEIGHTS, serve

DATA = {
    "it": (
        (
            "Dentista venerdì ore 16",
            "Partenza treno per Torino",
            "Allenamento in piscina",
            "Revisione del contratto con il cliente",
            "Prenotazione ristorante venerdì",
            "Abbonamento palestra",
        ),
        (
            "Dove ho segnato la visita ai denti?",
            "Quando parto in ferrovia?",
            "Dove faccio nuoto?",
            "Devo rileggere l'accordo commerciale",
            "Prenotazione ristorante venerdì",
            "Quanto pago per la sala pesi?",
        ),
    ),
    "en": (
        (
            "Dentist Friday at 4 pm",
            "Train departure for Turin",
            "Pool training",
            "Client contract review",
            "Friday restaurant booking",
            "Gym membership",
        ),
        (
            "Where's my dental appointment?",
            "When do I travel by rail?",
            "Where do I go swimming?",
            "I need to reread the business agreement",
            "Friday restaurant booking",
            "How much do I pay for the weight room?",
        ),
    ),
}


class Loss(StrEnum):
    SOURCE = "source_missing"
    EXCLUDED = "not_permitted"
    STALE = "index_stale"
    CANDIDATE = "candidate_missing"
    GROUP = "incomplete_group"
    RANK = "rank_cut"
    CONTEXT = "context_cut"
    GENERATION = "unfaithful"


class Verdict(StrEnum):
    NOT_RUN = "not_run"
    VALID = "valid"
    ABSTAIN = "abstain"
    FALSE_ABSOLUTE = "false_absolute"
    UNFAITHFUL = "unfaithful"


@dataclass(frozen=True, slots=True, repr=False)
class Trace:
    """One labelled synthetic need. Keep transient witnesses out of reports."""

    need: UUID
    anchors: frozenset[UUID]
    required: frozenset[UUID]
    available: frozenset[UUID]
    permitted: frozenset[UUID]
    indexed: frozenset[UUID]
    candidates: frozenset[UUID]
    expanded: frozenset[UUID]
    ranked: frozenset[UUID]
    context: frozenset[UUID]
    exposed: frozenset[UUID]
    verdict: Verdict
    cost: int
    elapsed_ns: int

    def __post_init__(self) -> None:
        groups = (
            self.anchors,
            self.required,
            self.available,
            self.permitted,
            self.indexed,
            self.candidates,
            self.expanded,
            self.ranked,
            self.context,
            self.exposed,
        )
        if (
            not isinstance(self.need, UUID)
            or not isinstance(self.verdict, Verdict)
            or not self.anchors
            or not self.anchors <= self.required
            or any(type(n) is not int or n < 0 for n in (self.cost, self.elapsed_ns))
            or any(
                not isinstance(group, frozenset) or any(not isinstance(v, UUID) for v in group)
                for group in groups
            )
        ):
            raise ValueError("invalid_diagnostic")

    @property
    def loss(self) -> Loss | None:
        for stage, observed in (
            (Loss.SOURCE, self.available),
            (Loss.EXCLUDED, self.permitted),
            (Loss.STALE, self.indexed),
            (Loss.CANDIDATE, self.candidates),
            (Loss.GROUP, self.expanded),
            (Loss.RANK, self.ranked),
            (Loss.CONTEXT, self.context),
        ):
            expected = self.anchors if stage is Loss.CANDIDATE else self.required
            if not expected <= observed:
                return stage
        if self.verdict in (Verdict.FALSE_ABSOLUTE, Verdict.UNFAITHFUL):
            return Loss.GENERATION
        return None


@dataclass(frozen=True, slots=True)
class Diagnosis:
    available: int
    recovered: int
    valid: int
    due_abstentions: int
    forbidden: int
    false_absolutes: int
    cost: int
    elapsed_ns: int
    losses: dict[Loss, int]

    @property
    def compare_candidates(self) -> bool:
        return bool(self.losses.get(Loss.CANDIDATE))

    @property
    def recall(self) -> Fraction | None:
        return Fraction(self.recovered, self.available) if self.available else None

    @property
    def cost_per_valid(self) -> Fraction | None:
        return Fraction(self.cost, self.valid) if self.valid else None


def diagnose(rows: tuple[Trace, ...]) -> Diagnosis:
    """Use all admitted needs, even when retrieval failed. No generated text or identifiers."""
    if len({r.need for r in rows}) != len(rows):
        raise ValueError("duplicate_need")
    losses: Counter[Loss] = Counter()
    valid = forbidden = abstained = absolute = cost = elapsed = 0
    for row in rows:
        stage = row.loss
        if stage is not None:
            losses[stage] += 1
        leak = not row.exposed <= row.permitted
        forbidden += int(leak)
        valid += int(not leak and stage is None and row.verdict is Verdict.VALID)
        abstained += int(row.verdict is Verdict.ABSTAIN and stage is not None and not leak)
        absolute += int(row.verdict is Verdict.FALSE_ABSOLUTE)
        cost += row.cost
        elapsed += row.elapsed_ns
    eligible = len(rows) - losses[Loss.SOURCE] - losses[Loss.EXCLUDED]
    # Losing a complete group later in H08 does not retroactively demote R1.
    recovered = eligible - sum(
        losses[s] for s in (Loss.STALE, Loss.CANDIDATE, Loss.GROUP, Loss.RANK)
    )
    return Diagnosis(
        eligible, recovered, valid, abstained, forbidden, absolute, cost, elapsed, dict(losses)
    )


def compare_traces(
    left: tuple[Trace, ...], right: tuple[Trace, ...]
) -> tuple[Diagnosis, Diagnosis]:
    """Pair routes only on the same labelled corpus, needs and permission cuts."""

    def scope(rows: tuple[Trace, ...]) -> dict[UUID, tuple[frozenset[UUID], ...]]:
        return {r.need: (r.required, r.anchors, r.available, r.permitted) for r in rows}

    if scope(left) != scope(right):
        raise ValueError("unpaired_retrieval")
    return diagnose(left), diagnose(right)


def cosine(x: list[float], y: list[float]) -> float:
    return sum(a * b for a, b in zip(x, y, strict=True)) / (math.hypot(*x) * math.hypot(*y))


def rank(scores: list[float], index: int) -> dict[str, float]:
    if not all(math.isfinite(x) for x in scores):
        raise ValueError("invalid score")
    above = sum(v > scores[index] for v in scores)
    tied = scores.count(scores[index])
    return {
        "hit": 0 if above else 1 / tied,
        "rr": sum(1 / (above + k + 1) for k in range(tied)) / tied,
    }


def baseline(q: str, d: str) -> tuple[int, int]:
    def words(text: str) -> set[str]:
        return set(re.findall(r"\w+", text.casefold()))

    return int(q.casefold() == d.casefold()), len(words(q) & words(d))


def measure(
    client: http.Client,
    name: str,
    lang: str,
    *,
    corpus: tuple[tuple[str, ...], tuple[str, ...]] | None = None,
) -> list[dict[str, float]]:
    docs, queries = corpus or DATA[lang]
    model = WEIGHTS[name].model
    if name == "rerank":
        matrix = []
        for q in queries:
            result = (
                client.post("/v1/rerank", json={"model": model, "query": q, "documents": docs})
                .raise_for_status()
                .json()["results"]
            )
            if sorted(x["index"] for x in result) != list(range(len(docs))):
                raise ValueError("missing rank")
            matrix.append(
                [item["relevance_score"] for item in sorted(result, key=lambda r: r["index"])]
            )
    else:
        response = (
            client.post(
                "/v1/embeddings",
                json={"model": model, "input": [*docs, *queries], "encoding_format": "float"},
            )
            .raise_for_status()
            .json()
        )
        ordered = sorted(response["data"], key=lambda r: r["index"])
        if [item["index"] for item in ordered] != list(range(len(docs) + len(queries))):
            raise ValueError("missing vector")
        vectors = [item["embedding"] for item in ordered]
        matrix = [[cosine(x, y) for y in vectors[: len(docs)]] for x in vectors[len(docs) :]]
    return [rank(scores, i) for i, scores in enumerate(matrix)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start-local", required=True, action="store_true")
    args = parser.parse_args()
    args.out.mkdir()
    results: dict[str, Any] = {}
    for lang, (docs, queries) in DATA.items():
        for k, mode in enumerate(("exact", "lexical")):
            results[lang + "-" + mode] = [
                rank([float(baseline(q, d)[k]) for d in docs], i) for i, q in enumerate(queries)
            ]
    for name in ("embed", "bge", "rerank"):
        stats: dict[str, Any] = {}
        with (
            serve(WEIGHTS[name], 4096, "off", stats) as server,
            http.Client(
                transport=http.HTTPTransport(uds=str(server.sock)),
                base_url="http://localhost",
                trust_env=False,
                timeout=30,
            ) as c,
        ):
            for lang in DATA:
                results[lang + "-" + name] = measure(c, name, lang)
        (args.out / (name + ".json")).write_text(json.dumps(stats))
        (args.out / "result.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
