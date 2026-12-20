"""UAT only. A single unary request, without tools, implicit retries or provider state."""

import os
import stat
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx2 as http

from dante.modules.intelligence.adapters.outbound.model.chat import ChatRequest, ChatResponse
from dante.modules.intelligence.application.attempts import Tariff
from dante.modules.intelligence.application.dispatch import Task
from dante.modules.intelligence.contracts.model_access import (
    ProviderUsageEvidence,
    ProviderUsageState,
)

NANO = 1_000_000_000
LIMIT = 10 * NANO
INPUT = 16384
OUTPUT = 1536
# Frozen UAT standard short tariffs, USD per million tokens, 2026-12-19.
ROUTES = {
    Task.DIALOGUE: "gpt-6-luna",
    Task.EXTRACTION: "gpt-6-luna",
    Task.ANALYSIS: "gpt-6.1-terra",
    Task.CONSTRAINTS: "gpt-6.2-sol",
}


def rate(model: str) -> Tariff:
    i, o, r, w = {
        "gpt-6-luna": ("0.1", "0.5", "0.01", "0.125"),
        "gpt-6.1-terra": ("1", "5", "0.05", "1.25"),
        "gpt-6.2-sol": ("2", "10", "0.1", "2.5"),
    }[model]
    return Tariff(
        "home-standard-short-20261219-" + model,
        Decimal(i) / 1000000,
        Decimal(o) / 1000000,
        Decimal(r) / 1000000,
        Decimal(w) / 1000000,
    )


def allowed(account: UUID) -> bool:
    owners = os.getenv("DANTE_UAT_CHAT_ACCOUNTS", "").split(",")
    return (
        1 <= len(owners) <= 2
        and str(account) in owners
        and os.getenv("DANTE_UAT_CHAT_ENABLED") == "1"
    )


def credential() -> str:
    path = Path(os.environ["DANTE_UAT_CHAT_KEY_FILE"])
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "r") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError("private owner-only key required")
        key = f.read(4097).strip()
    if not key.startswith("sk-") or len(key) > 4096 or not key.isascii() or not key.isprintable():
        raise ValueError("invalid credential")
    return key


def parse_response(data: dict[str, Any], model: str) -> ChatResponse:
    if (
        data["model"] != model
        or data["status"] not in ("completed", "incomplete")
        or data.get("service_tier") != "default"
    ):
        raise ValueError("unexpected provider configuration or outcome")
    usage = data["usage"]
    detail = usage["input_tokens_details"]
    numbers = (
        usage["input_tokens"],
        usage["output_tokens"],
        usage["total_tokens"],
        usage["output_tokens_details"]["reasoning_tokens"],
        detail["cached_tokens"],
        detail.get("cache_write_tokens", 0),
    )
    if any(type(n) is not int or n < 0 for n in numbers):
        raise ValueError("invalid usage")
    evidence = ProviderUsageEvidence(
        ProviderUsageState.KNOWN, *numbers[:5], cache_write_tokens=numbers[5]
    )
    messages = [x for x in data["output"] if x["type"] != "reasoning"]
    text = ""
    if (
        len(messages) == 1
        and messages[0]["type"] == "message"
        and messages[0].get("role") == "assistant"
    ):
        parts = messages[0]["content"]
        if (
            len(parts) == 1
            and parts[0]["type"] == "output_text"
            and isinstance(parts[0]["text"], str)
        ):
            text = parts[0]["text"]
    return ChatResponse(text, "stop" if data["status"] == "completed" else "length", evidence)


async def exchange(request: ChatRequest) -> ChatResponse:
    system, *history = request.messages
    if (
        system.role != "system"
        or any(m.role == "system" for m in history)
        or request.model not in ROUTES.values()
        or request.max_tokens != OUTPUT
        or sum(len(m.content.encode()) + 32 for m in request.messages) > INPUT
    ):
        raise ValueError("invalid request")
    async with http.AsyncClient(
        transport=http.AsyncHTTPTransport(retries=0, trust_env=False),
        timeout=45,
        follow_redirects=False,
        trust_env=False,
    ) as client:
        response = await client.post(
            "https://api.openai.com/v1/responses",
            headers={"Authorization": "Bearer " + credential()},
            json={
                "model": request.model,
                "instructions": system.content,
                "input": [{"role": m.role, "content": m.content} for m in history],
                "reasoning": {"effort": "low"},
                "tools": [],
                "store": False,
                "background": False,
                "stream": False,
                "service_tier": "default",
                "truncation": "disabled",
                "max_output_tokens": request.max_tokens,
            },
        )
        response.raise_for_status()
        return parse_response(response.json(), request.model)
