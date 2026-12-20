"""Paired retrieval with confusable records, plus inert weather call parsing."""

import argparse
import json
from pathlib import Path
from typing import Any

import httpx2 as http

from tooling.ai_lab.hardware import WEIGHTS, serve, specialist
from tooling.ai_lab.retrieval import baseline, measure, rank

CORPUS = {
    "it": (
        (
            "Iris revisione attuale ore 15:40",
            "Iris stesura cancellata martedì",
            "Nuoto con Lea venerdì sera",
            "Nuoto con Leo venerdì mattina",
            "Treno Torino rientro domenica",
            "Treno Torino andata sabato",
            "Visita dentista annullata",
            "Controllo dentista confermato",
            "Iris revisione superata ore 16",
            "Iris consegna attuale ore 16:25",
            "Nuoto con Lea sabato sera",
            "Visita oculista confermata",
        ),
        (
            "Quando ricontrollo Iris secondo il piano valido?",
            "Quale attività di scrittura di Iris è stata annullata?",
            "Piscina con Lea di venerdì dopo cena",
            "Quando mi alleno in acqua al mattino con Leo?",
            "Ritorno in ferrovia da Torino",
            "Partenza per Torino in treno",
            "Quale appuntamento per i denti è saltato?",
            "Prossima visita odontoiatrica ancora valida",
        ),
    ),
    "en": (
        (
            "Iris current review at 15:40",
            "Iris draft cancelled Tuesday",
            "Swim with Lea Friday evening",
            "Swim with Leo Friday morning",
            "Turin train return Sunday",
            "Turin train outbound Saturday",
            "Dentist visit cancelled",
            "Dentist check-up confirmed",
            "Iris obsolete review at 16",
            "Iris current delivery at 16:25",
            "Swim with Lea Saturday evening",
            "Eye doctor visit confirmed",
        ),
        (
            "When do I double-check Iris in the valid plan?",
            "Which Iris writing task was called off?",
            "Friday pool session after dinner with Lea",
            "When do I train in the water before noon with Leo?",
            "Back from Turin by rail",
            "Departure for Turin by train",
            "Which dental appointment fell through?",
            "Upcoming dental appointment still on",
        ),
    ),
}
WEATHER = {
    "it": (
        ("Meteo a Roma?", "Roma"),
        ("Vivo a Pisa ma voglio il meteo di Bari.", "Bari"),
        ("Meteo per Torino, anzi Genova.", "Genova"),
        ("Non Parigi, dimmi il meteo di New York.", "New York"),
    ),
    "en": (
        ("Weather in Rome?", "Rome"),
        ("I live in Pisa but want the weather for Bari.", "Bari"),
        ("Weather in Turin, actually Genoa.", "Genoa"),
        ("Not Paris, tell me the weather in New York.", "New York"),
    ),
}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start-local", required=True, action="store_true")
    args = p.parse_args()
    args.out.mkdir()
    results: dict[str, Any] = {}
    for lang, (docs, queries) in CORPUS.items():
        for i, k in enumerate(("exact", "lexical")):
            results[lang + "-" + k] = [
                rank([float(baseline(q, d)[i]) for d in docs], j) for j, q in enumerate(queries)
            ]
    for name in ("function", "embed", "bge", "rerank"):
        hw: dict[str, Any] = {}
        with (
            serve(WEIGHTS[name], 4096, "off", hw) as server,
            http.Client(
                transport=http.HTTPTransport(uds=str(server.sock)),
                base_url="http://localhost",
                trust_env=False,
                timeout=30,
            ) as c,
        ):
            for lang, data in CORPUS.items():
                results[lang + "-" + name] = (
                    [specialist(c, WEIGHTS[name], weather=x) for x in WEATHER[lang]]
                    if name == "function"
                    else measure(c, name, lang, corpus=data)
                )
            server.sample()
        (args.out / (name + ".json")).write_text(json.dumps(hw))
        (args.out / "result.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
