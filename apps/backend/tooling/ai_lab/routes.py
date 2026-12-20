"""Materialize lab revisions from checked templates with a digest of every effective choice."""

import json
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from dante.modules.intelligence.application.attempts import Tariff
from dante.modules.intelligence.contracts.route_config import RouteConfigSnapshot
from dante.modules.intelligence.route_config import load_route_config
from tooling.ai_lab.hardware import ROOT, WEIGHTS

# Standard, short context, USD per million (input, output, cached, cache write).
PRICES = {
    "luna": ("gpt-6-luna", "0.1", "0.5", "0.01", "0.125"),
    "terra": ("gpt-6.1-terra", "1", "5", "0.05", "1.25"),
    "sol": ("gpt-6.2-sol", "2", "10", "0.1", "2.5"),
    "astra": ("gpt-6.3-astra", "8", "40", "0.4", "10"),
}
LOCAL = tuple(k for k, w in WEIGHTS.items() if w.task == "dialogue")
ENDPOINT = "https://api.openai.com/v1/responses"


def tariff(name: str) -> Tariff:
    _, i, o, r, w = PRICES[name]
    return Tariff(
        "standard-short-2026-12-19-" + name,
        Decimal(i) / 1000000,
        Decimal(o) / 1000000,
        Decimal(r) / 1000000,
        Decimal(w) / 1000000,
    )


def candidate(name: str, *, live: bool = False, extended: bool = False) -> RouteConfigSnapshot:
    if extended and (not live or name not in ("luna", "terra", "sol")):
        raise ValueError("unavailable extended candidate")
    if name in {"luna", "terra"} and not live:
        return load_route_config(ROOT, f"lab-{name}-v1")
    if name not in (tuple(PRICES) if live else LOCAL):
        raise ValueError("unavailable lab combination")
    template = "luna" if live else "qwen" if name == "qwen" else "lfm"
    document = json.loads(load_route_config(ROOT, f"lab-{template}-v1").artifact_bytes)
    ref = ("live-" if live else "local-") + name
    if extended:
        ref += "-768"
        document["harness_definitions"][0]["max_output_tokens"] = 768
    revision = ref + "-v1"
    document["revision"] = revision
    document["provider_bindings"] = [ref]
    document["target_routes"][0]["champion_binding_ref"] = ref
    binding = document["provider_binding_definitions"][0]
    binding["ref"] = ref
    if live:
        document["qualification_requirements"] = ["explicit-live-synthetic"]
        document["control_profiles"] = [
            "tool-choice:none",
            "context:4096",
            "prompt:v1",
            "network:openai-only",
            "sdk-retry:off",
            "reasoning:low",
            tariff(name).version,
        ]
        binding.update(
            provider="openai-lab",
            serving_platform="openai",
            endpoint=ENDPOINT,
            model=PRICES[name][0],
            region="global",
            api_revision="responses-v1",
            service_tier="default",
            data_zone="remote",
            model_version="alias",
            versioning_posture="alias",
            retention_mode="store-false",
        )
    else:
        weight = WEIGHTS[name]
        document["control_profiles"] = [
            "source:" + weight.source
            if p.startswith("source:")
            else "reasoning:auto"
            if p == "reasoning:off" and name in ("reason8", "oss20")
            else p
            for p in document["control_profiles"]
        ]
        binding.update(model=weight.model, model_version=weight.sha256)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / (revision + ".json")).write_text(json.dumps(document, sort_keys=True))
        return load_route_config(path, revision)
