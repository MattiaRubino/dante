"""Test-only transports for a private Unix socket or an in-memory SDK probe."""

import json
from pathlib import Path
from typing import Any

import httpx2
from openai import AsyncOpenAI
from openai.types.responses.response_input_param import ResponseInputParam

from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatPreflightError,
    ChatRequest,
    ChatResponse,
)
from dante.modules.intelligence.contracts.model_access import (
    ProviderUsageEvidence,
    ProviderUsageState,
)


class LocalChat:
    """A process-owned llama.cpp socket. No TCP, environment proxies or redirects."""

    def __init__(self, socket: Path, model: str, context: int = 4096) -> None:
        self.socket = socket
        self.model = model
        self.context = context
        self.timings: dict[str, float] = {}

    async def __call__(self, request: ChatRequest) -> ChatResponse:
        self.timings.clear()
        if request.model != self.model or not self.socket.is_socket():
            raise ChatPreflightError("local model or socket missing")
        transport = httpx2.AsyncHTTPTransport(uds=str(self.socket), trust_env=False, retries=0)
        async with httpx2.AsyncClient(
            transport=transport, base_url="http://localhost", trust_env=False, timeout=55
        ) as client:
            return await self.exchange(client, request)

    async def exchange(self, client: httpx2.AsyncClient, request: ChatRequest) -> ChatResponse:
        async def submit(path: str, payload: dict[str, Any]) -> dict[str, Any]:
            try:
                reply = await client.post(path, json=payload)
                reply.raise_for_status()
            except httpx2.HTTPError as error:
                raise ConnectionError("local transport failure") from error
            body = reply.json()
            if not isinstance(body, dict):
                raise ValueError("invalid local response")
            return body

        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        template = await submit(
            "/apply-template", {"messages": messages, "add_generation_prompt": True}
        )
        if not isinstance(template.get("prompt"), str):
            raise ChatPreflightError("invalid template")
        tokens = (
            await submit(
                "/tokenize",
                {"content": template["prompt"], "add_special": True, "parse_special": True},
            )
        )["tokens"]
        if (
            not isinstance(tokens, list)
            or not tokens
            or len(tokens) + request.max_tokens > self.context
        ):
            raise ChatPreflightError("context overflow before inference")
        data = await submit(
            "/v1/chat/completions",
            {
                "model": self.model,
                "messages": messages,
                "max_tokens": request.max_tokens,
                "temperature": 0,
                "stream": False,
                "cache_prompt": False,
            },
        )
        if data.get("model") != self.model:
            raise ValueError("model mismatch")
        (choice,) = data["choices"]
        message = choice["message"]
        if (
            message.get("role") != "assistant"
            or message.get("tool_calls")
            or choice["finish_reason"] not in ("stop", "length")
        ):
            raise ValueError("unexpected output")
        counts = data["usage"]
        self.timings = {
            key: float(v)
            for key, v in data.get("timings", {}).items()
            if key in {"prompt_ms", "predicted_ms", "predicted_per_second"}
            and isinstance(v, (float, int))
        }
        return ChatResponse(
            message["content"] if isinstance(message.get("content"), str) else "",
            choice["finish_reason"],
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN,
                counts["prompt_tokens"],
                counts["completion_tokens"],
                counts["total_tokens"],
                cached_input_tokens=(counts.get("prompt_tokens_details") or {}).get(
                    "cached_tokens"
                ),
                reasoning_tokens=(counts.get("completion_tokens_details") or {}).get(
                    "reasoning_tokens"
                ),
            ),
        )


class OfflineResponses:
    """Verify SDK serialization without any network transport or account."""

    def __init__(self, model: str, replies: tuple[str, ...]) -> None:
        self.model = model
        self._replies = iter(replies)
        self.calls = 0

    async def __call__(self, request: ChatRequest) -> ChatResponse:
        system, *history = request.messages
        if (
            request.model != self.model
            or system.role != "system"
            or any(m.role == "system" for m in history)
        ):
            raise ValueError("invalid SDK projection")
        inputs: ResponseInputParam = [{"role": m.role, "content": m.content} for m in history]

        def handle(wire: httpx2.Request) -> httpx2.Response:
            data = json.loads(wire.content)
            if (
                str(wire.url) != "https://openai.invalid/v1/responses"
                or wire.method != "POST"
                or data.get("model") != self.model
                or data.get("instructions") != system.content
                or data.get("input") != inputs
                or data.get("tools") != []
                or any(data.get(k) is not False for k in ("store", "stream", "background"))
                or data.get("max_output_tokens") != request.max_tokens
                or data.get("truncation") != "disabled"
                or "previous_response_id" in data
            ):
                raise ValueError("SDK request failed offline conformance")
            self.calls += 1
            return httpx2.Response(
                200,
                json={
                    "id": "resp_fixture",
                    "object": "response",
                    "created_at": 1,
                    "model": self.model,
                    "status": "completed",
                    "output": [
                        {
                            "type": "message",
                            "id": "msg_fixture",
                            "role": "assistant",
                            "status": "completed",
                            "content": [
                                {
                                    "type": "output_text",
                                    "text": next(self._replies),
                                    "annotations": [],
                                }
                            ],
                        }
                    ],
                    "usage": {"input_tokens": 32, "output_tokens": 8, "total_tokens": 40},
                },
            )

        http = httpx2.AsyncClient(transport=httpx2.MockTransport(handle), trust_env=False)
        async with AsyncOpenAI(
            api_key="offline-placeholder",
            base_url="https://openai.invalid/v1",
            organization="offline",
            project="offline",
            http_client=http,
            max_retries=0,
        ) as client:
            response = await client.responses.create(
                model=self.model,
                instructions=system.content,
                input=inputs,
                max_output_tokens=request.max_tokens,
                store=False,
                stream=False,
                background=False,
                tools=[],
                truncation="disabled",
                timeout=10,
            )
        usage = response.usage
        if response.status != "completed" or usage is None or response.model != self.model:
            raise ValueError("invalid SDK response")
        return ChatResponse(
            response.output_text,
            "stop",
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN,
                usage.input_tokens,
                usage.output_tokens,
                usage.total_tokens,
            ),
        )
