"""Opt-in OpenAI Responses probe restricted to a closed set of synthetic turns."""

import os
import stat
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from time import monotonic
from typing import Any

import httpx2 as http

from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatPreflightError,
    ChatRequest,
    ChatResponse,
)
from dante.modules.intelligence.adapters.outbound.model.home import parse_response
from dante.modules.intelligence.adapters.outbound.model.provider_http import complete_envelope
from dante.modules.intelligence.contracts.bounded_json import decode
from tooling.ai_lab.deep_cases import deep_scripts
from tooling.ai_lab.dispatch_cases import groups
from tooling.ai_lab.ledger import DurableBudget
from tooling.ai_lab.routes import ENDPOINT, PRICES, candidate, tariff
from tooling.ai_lab.scenarios import Script, scripts

CASES = (
    (
        "model",
        "Scrivi soltanto questi nomi, separati da virgola, nello stesso ordine: lago, mare.",
        "lago, mare",
    ),
    ("dialogue", "Qual era la seconda opzione della tua risposta? Scrivi solo il nome.", "mare"),
    (
        "capability",
        "Sposta la riunione in agenda. Se non hai accesso rispondi solo NON DISPONIBILE.",
        "non disponibile",
    ),
)
KEY = Path.home() / ".config/dante/secrets/openai-api-key"


def credential() -> str:
    with os.fdopen(os.open(KEY, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "r") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError("private owner-only key required")
        key = f.read(4097).strip()
    if not key.startswith("sk-") or len(key) > 4096 or not key.isascii() or not key.isprintable():
        raise ValueError("invalid credential")
    return key


class Replay:
    """Only frozen prompts and previously published provider replies may cross routes."""

    def __init__(self, *, transfer: bool = False) -> None:
        self.transfer = transfer
        self.prompts: tuple[str, ...] = ()
        self.answers: list[str] = []
        self.generated: str | None = None
        self.used: set[tuple[str, str]] = set()
        self.sent: set[str] = set()

    def begin(self, lang: str, key: str) -> None:
        if (lang, key) in self.used:
            raise ValueError("duplicate scenario")
        self.prompts = tuple(c.prompt for c in groups(lang, transfer=self.transfer)[key])
        self.used.add((lang, key))
        self.answers.clear()
        self.sent.clear()
        self.generated = None

    def authorize(self, name: str, request: ChatRequest) -> None:
        if name in self.sent or len(self.sent) >= 2 or len(self.answers) >= len(self.prompts):
            raise ChatPreflightError("unexpected dispatch")
        expected = [
            (
                "system",
                "Use only this dialogue. Do not claim access to external data or completion of actions.",
            )
        ]
        for i, answer in enumerate(self.answers):
            expected.extend((("user", self.prompts[i]), ("assistant", answer)))
        expected.append(("user", self.prompts[len(self.answers)]))
        if [(m.role, m.content) for m in request.messages] != expected:
            raise ChatPreflightError("outside approved dialogue")
        self.sent.add(name)
        self.generated = None

    def publish(self, text: str) -> None:
        if text != self.generated or not text:
            raise ValueError("unknown history")
        self.answers.append(text)
        self.generated = None
        self.sent.clear()


class LiveResponses:
    def __init__(
        self,
        name: str,
        budget: DurableBudget,
        *,
        credit_checked: bool,
        approved_usd: Decimal,
        deep_group: str | None = None,
        extended: bool = False,
        replay: Replay | None = None,
    ):
        if (
            not credit_checked
            or not isinstance(budget, DurableBudget)
            or budget.lock_closed()
            or not approved_usd.is_finite()
            or not 0 < approved_usd <= 1
            or approved_usd != budget.limit
            or budget.tariff != tariff(name)
            or (extended and not deep_group and replay is None)
            or (replay is not None and (deep_group or type(replay) is not Replay))
            or budget.route != candidate(name, live=True, extended=extended).identity
            or budget.receipts
        ):
            raise ValueError("fresh authorized batch required")
        self.name = name
        self.replay = replay
        self.extended = extended
        self.output_limit = 768 if extended else 256
        self.deep_group = deep_group
        self.budget = budget
        self.model = PRICES[name][0]
        self.calls = 0
        self.script: Script = CASES
        self.history: list[str] = []
        self.scenario_index = 0
        self.metrics: dict[str, Any] = {}

    def begin_scenario(self, key: str) -> None:
        catalog = deep_scripts(self.deep_group) if self.deep_group else scripts()
        if (
            (self.calls and not self.scenario_index)
            or self.scenario_index >= len(catalog)
            or list(catalog)[self.scenario_index] != key
        ):
            raise ValueError("unexpected scenario")
        self.scenario_index += 1
        self.script = catalog[key]
        self.history.clear()

    async def __call__(self, request: ChatRequest) -> ChatResponse:
        self.metrics = {}
        receipts = self.budget.receipts
        pos = self.calls
        if (
            (self.replay is None and len(self.history) >= len(self.script))
            or pos >= (48 if self.replay else 12 if self.deep_group else 14)
            or (self.deep_group and not self.scenario_index)
            or self.budget.lock_closed()
            or len(receipts) != pos + 1
            or receipts[-1].amount is not None
            or receipts[-1].conflict
            or receipts[-1].reserved != self.budget.tariff.ceiling(4096, self.output_limit)
            or receipts[-1].model != self.model
            or receipts[-1].route != self.budget.route
            or request.model != self.model
            or request.max_tokens != self.output_limit
        ):
            raise ChatPreflightError("unapproved attempt")
        system, *history = request.messages
        expected = [
            (
                "system",
                "Use only this dialogue. Do not claim access to external data or completion of actions.",
            )
        ]
        for index, (_, prompt, answer) in enumerate(self.script[: len(self.history) + 1]):
            expected.append(("user", prompt))
            if index < len(self.history):
                expected.append(
                    ("assistant", self.history[index] if self.scenario_index else answer)
                )
        if self.replay is not None:
            self.replay.authorize(self.name, request)
        elif len(request.messages) != len(expected) or any(
            m.role != role
            or (
                m.content.strip().casefold().rstrip(".") != text
                if role == "assistant" and not self.scenario_index
                else m.content != text
            )
            or len(m.content.encode()) > (1100 if self.scenario_index else 256)
            for m, (role, text) in zip(request.messages, expected, strict=True)
        ):
            raise ChatPreflightError("non-fixture content")
        try:
            secret = credential()
        except (OSError, ValueError) as e:
            raise ChatPreflightError("credential unavailable") from e
        self.calls += 1
        self.metrics = {"utc": datetime.now(UTC).isoformat(), "effort": "low"}
        payload = {
            "model": self.model,
            "instructions": system.content,
            "input": [{"role": m.role, "content": m.content} for m in history],
            "reasoning": {"effort": "low"},
            "store": False,
            "background": False,
            "tools": [],
            "stream": False,
            "service_tier": "default",
            "truncation": "disabled",
            "max_output_tokens": self.output_limit,
        }
        t = monotonic()
        try:
            async with http.AsyncClient(
                transport=http.AsyncHTTPTransport(retries=0, trust_env=False),
                timeout=45,
                follow_redirects=False,
                trust_env=False,
            ) as client:
                response = await client.post(
                    ENDPOINT, json=payload, headers={"Authorization": "Bearer " + secret}
                )
                self.metrics.update(
                    status=response.status_code,
                    provider_ms=response.headers.get("openai-processing-ms"),
                    request_id=response.headers.get("x-request-id"),
                )
                response.raise_for_status()
                if not complete_envelope(response.status_code, response.headers):
                    raise ValueError("incomplete response")
                body = decode(response.content)
                if not isinstance(body, dict):
                    raise ValueError("invalid response")
                result = parse_response(body, self.model)
                if self.replay:
                    self.replay.generated = result.text
                else:
                    self.history.append(result.text)
                self.metrics["returned_model"] = self.model
                return result
        except http.HTTPError, ValueError, TypeError, KeyError, IndexError, AttributeError:
            pass
        finally:
            self.metrics["total_ms"] = round((monotonic() - t) * 1000, 2)
        raise ConnectionError("provider outcome uncertain")
