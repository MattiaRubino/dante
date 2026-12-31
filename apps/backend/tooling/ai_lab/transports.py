"""Test-only transports for a private Unix socket or an in-memory SDK probe."""

import asyncio
import json
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import RLock
from typing import Any
from uuid import uuid7

import httpx2
from openai import AsyncOpenAI
from openai.types.responses.response_input_param import ResponseInputParam

from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatPreflightError,
    ChatRequest,
    ChatResponse,
)
from dante.modules.intelligence.adapters.outbound.model.provider_http import (
    IncompleteTransferError,
    complete_envelope,
)
from dante.modules.intelligence.application.capacity import (
    Admission,
    Capacity,
    Demand,
    Resident,
    Schedule,
    Slots,
)
from dante.modules.intelligence.contracts.bounded_json import decode
from dante.modules.intelligence.contracts.model_access import (
    ProviderUsageEvidence,
    ProviderUsageState,
)


def _resident(context: int, sequences: int = 1) -> Resident:
    # Memory is in preallocated slot units. A short prompt cannot share a block
    # or use the remainder of another sequence. No estimate from GGUF file size.
    if (
        type(context) is not int
        or context <= 0
        or type(sequences) is not int
        or sequences < 1
        or context * sequences > 16384
    ):
        raise ValueError("invalid resident layout")
    return Resident(
        Slots(Capacity(sequences + 1, 1, 0, sequences, 1, context, context * sequences, sequences)),
        ready=True,
    )


_sockets: dict[Path, tuple[str, int, Resident]] = {}
_socket_lock = RLock()


@contextmanager
def resident_socket(
    socket: Path, model: str, context: int, *, sequences: int = 1
) -> Iterator[None]:
    """Publish one generation only after the hardware owner verifies its runtime."""
    runtime = _resident(context, sequences)
    with _socket_lock:
        if socket in _sockets:
            raise ValueError("socket already owned")
        _sockets[socket] = (model, context, runtime)
    try:
        yield
    finally:
        with _socket_lock:
            runtime.isolate()
            del _sockets[socket]


def verified_usage(raw: object, context: int, limit: int) -> ProviderUsageEvidence:
    """Fail closed on invalid accounting or evidence of unsolicited prefix reuse."""
    if not isinstance(raw, dict):
        raise IncompleteTransferError
    inputs = raw.get("prompt_tokens_details", {})
    outputs = raw.get("completion_tokens_details", {})
    if not isinstance(inputs, dict) or not isinstance(outputs, dict):
        raise IncompleteTransferError
    try:
        usage = ProviderUsageEvidence(
            ProviderUsageState.KNOWN,
            raw.get("prompt_tokens"),
            raw.get("completion_tokens"),
            raw.get("total_tokens"),
            cached_input_tokens=inputs.get("cached_tokens"),
            reasoning_tokens=outputs.get("reasoning_tokens"),
        )
    except ValueError:
        raise IncompleteTransferError from None
    if (
        not usage.input_tokens
        or usage.output_tokens is None
        or usage.total_tokens is None
        or usage.total_tokens != usage.input_tokens + usage.output_tokens
        or usage.input_tokens + limit > context
        or usage.output_tokens > limit
        or usage.cached_input_tokens
        or (usage.reasoning_tokens or 0) > usage.output_tokens
    ):
        raise IncompleteTransferError
    return usage


class LocalChat:
    """A process-owned llama.cpp socket. No TCP, environment proxies or redirects."""

    def __init__(self, socket: Path, model: str, context: int = 4096) -> None:
        self.socket = socket
        self.model = model
        self.context = context
        self.timings: dict[str, float] = {}
        # One synthetic stream per client. Capacity is shared by the process
        # incarnation, never inferred from how many clients were constructed.
        self._owner = uuid7()
        with _socket_lock:
            registered = _sockets.get(socket)
            if registered and registered[:2] != (model, context):
                raise ChatPreflightError("local profile mismatch")
            # An injected test client may use exchange() without a real socket.
            self.runtime = registered[2] if registered else _resident(context)

    async def __call__(self, request: ChatRequest) -> ChatResponse:
        if request.model != self.model:
            raise ChatPreflightError("local model mismatch")
        with _socket_lock:
            registered = _sockets.get(self.socket)
        if registered != (self.model, self.context, self.runtime) or not self.socket.is_socket():
            self.runtime.isolate()
            raise ChatPreflightError("local model or socket missing")
        transport = httpx2.AsyncHTTPTransport(uds=str(self.socket), trust_env=False, retries=0)
        async with httpx2.AsyncClient(
            transport=transport, base_url="http://localhost", trust_env=False, timeout=55
        ) as client:
            return await self.exchange(client, request)

    async def exchange(self, client: httpx2.AsyncClient, request: ChatRequest) -> ChatResponse:
        if request.model != self.model:
            raise ChatPreflightError("local model mismatch")
        if type(request.max_tokens) is not int or not 0 < request.max_tokens < self.context:
            raise ChatPreflightError("invalid output reservation")
        now = datetime.now(UTC)
        timeout = timedelta(seconds=55)
        until = now + timeout
        if request.deadline is not None:
            if request.deadline.utcoffset() is None:
                raise ChatPreflightError("local deadline missing offset")
            until = min(until, request.deadline.astimezone(UTC))
        schedule = Schedule(until, timedelta(), timedelta(), timedelta())
        demand = Demand(uuid7(), self._owner, schedule, 0, self.context, 1)
        decision = self.runtime.admit(demand, now)
        if decision is not Admission.ACQUIRED:
            raise ChatPreflightError(decision.value)
        self.timings.clear()
        released = True
        started = False

        async def submit(path: str, payload: dict[str, Any]) -> dict[str, Any]:
            nonlocal released, started
            if not self.runtime.permitted(demand, datetime.now(UTC)):
                raise ChatPreflightError("expired local request")
            released = False
            started = path == "/v1/chat/completions"
            reply = await client.post(path, json=payload)
            reply.raise_for_status()
            if not complete_envelope(reply.status_code, reply.headers):
                raise IncompleteTransferError
            try:
                body = decode(reply.content)
            except ValueError:
                raise IncompleteTransferError from None
            if not isinstance(body, dict) or "error" in body:
                raise IncompleteTransferError
            # Template and tokenization have their own terminal response.
            # Generation must also prove a valid finish and usage below.
            released = not started
            return body

        try:
            async with asyncio.timeout(schedule.wait_seconds(datetime.now(UTC))):
                response = await self._generate(request, submit)
                released = True
                if not self.runtime.permitted(demand, datetime.now(UTC)):
                    return ChatResponse("", "expired", response.usage)
                return response
        except asyncio.CancelledError:
            self.runtime.cancel(demand)
            raise
        except MemoryError:
            self.runtime.isolate()
            raise ConnectionError("resident capacity lost") from None
        except (httpx2.HTTPError, TimeoutError, IncompleteTransferError) as error:
            if not started:
                raise ChatPreflightError("generation not started") from None
            if isinstance(error, (TimeoutError, httpx2.TimeoutException)):
                raise TimeoutError from None
            raise ConnectionError("local transport failure") from None
        finally:
            if not released:
                self.runtime.isolate()
            self.runtime.release(demand, confirmed=released)

    async def _generate(
        self,
        request: ChatRequest,
        submit: Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]],
    ) -> ChatResponse:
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
        ).get("tokens")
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
        choices = data.get("choices")
        if (
            data.get("model") != self.model
            or not isinstance(choices, list)
            or len(choices) != 1
            or not isinstance(choices[0], dict)
        ):
            raise IncompleteTransferError
        choice = choices[0]
        message = choice.get("message")
        if (
            not isinstance(message, dict)
            or message.get("role") != "assistant"
            or not isinstance(message.get("content"), str)
            or message.get("tool_calls") not in (None, [])
            or message.get("function_call") is not None
            or message.get("refusal") is not None
            or message.get("audio") is not None
            or choice.get("finish_reason") not in ("stop", "length")
        ):
            raise IncompleteTransferError
        usage = verified_usage(data.get("usage"), self.context, request.max_tokens)
        timings = data.get("timings")
        self.timings = {
            key: float(v)
            for key, v in (timings if isinstance(timings, dict) else {}).items()
            if key in {"prompt_ms", "predicted_ms", "predicted_per_second"}
            and isinstance(v, (float, int))
        }
        return ChatResponse(
            message["content"],
            choice["finish_reason"],
            usage,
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
