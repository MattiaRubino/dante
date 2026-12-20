"""Paired retrieval smoke against a fixed synthetic collection. No user store."""

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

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
