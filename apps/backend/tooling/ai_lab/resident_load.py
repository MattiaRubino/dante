"""Offline, synthetic residence trials on the verified private llama.cpp socket."""

import argparse
import asyncio
import json
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from time import monotonic_ns
from typing import Any, override

import httpx2

from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatPreflightError,
    ChatRequest,
    ChatResponse,
    Message,
)
from dante.modules.intelligence.application.sizing import distribution

from .hardware import WEIGHTS, Server, active_slots, check_headroom, serve
from .transports import LocalChat


@dataclass(frozen=True, slots=True)
class Trial:
    language: str
    long: bool
    state: str
    elapsed_ms: int
    tokens_in: int | None = None
    tokens_out: int | None = None
    cached: int | None = None
    prefill_ms: float | None = None
    decode_ms: float | None = None


def request(model: str, context: int, index: int, long: bool) -> tuple[ChatRequest, str]:
    # Separate expected output for each caller. Never save prompts or completions.
    code = str(381276094523861702 + index)
    language = "it" if index % 2 == 0 else "en"
    label = "Ripeti solo il codice" if language == "it" else "Repeat only the code"
    padding = " alpha" * (context - 160) if long else ""
    return ChatRequest(
        model,
        (
            Message("system", "Copy the requested numeric code exactly. Output only its digits."),
            Message("user", f"{padding}\n{label}: {code}"),
        ),
        64,
    ), code


class GrammarClient(LocalChat):
    """One private lab schema. No changes to the product gateway's allowed formats."""

    @override
    async def _generate(
        self,
        request: ChatRequest,
        submit: Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]],
    ) -> ChatResponse:
        async def constrain(path: str, payload: dict[str, Any]) -> dict[str, Any]:
            if path == "/v1/chat/completions":
                payload = payload | {
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "code_copy",
                            "strict": True,
                            "schema": {
                                "type": "object",
                                "properties": {"code": {"type": "string"}},
                                "required": ["code"],
                                "additionalProperties": False,
                            },
                        },
                    }
                }
            return await submit(path, payload)

        return await super()._generate(request, constrain)


def exact_code(text: str, expected: str, structured: bool) -> bool:
    if not structured:
        return text.strip() == expected
    try:
        # Keep duplicate keys observable, including repeated identical values.
        parsed: object = json.loads(text, object_pairs_hook=tuple)
    except ValueError, RecursionError:
        return False
    return parsed == (("code", expected),)


async def run_one(client: LocalChat, index: int, long: bool) -> Trial:
    query, expected = request(client.model, client.context, index, long)
    language = "it" if index % 2 == 0 else "en"
    then = monotonic_ns()

    def elapsed() -> int:
        return (monotonic_ns() - then + 999999) // 1000000

    try:
        answer = await client(query)
    except ChatPreflightError as error:
        return Trial(language, long, "busy" if str(error) == "busy" else "refused", elapsed())
    except TimeoutError, ConnectionError, ValueError:
        return Trial(language, long, "failed", elapsed())
    ok = answer.finish == "stop" and exact_code(
        answer.text, expected, isinstance(client, GrammarClient)
    )
    usage = answer.usage
    return Trial(
        language,
        long,
        "verified" if ok else "invalid",
        elapsed(),
        usage.input_tokens,
        usage.output_tokens,
        usage.cached_input_tokens,
        client.timings.get("prompt_ms"),
        client.timings.get("predicted_ms"),
    )


def summarize(rows: list[Trial]) -> dict[str, Any]:
    qualified = [row for row in rows if row.state == "verified"]
    return {
        "offered": len(rows),
        "verified": len(qualified),
        "busy": sum(row.state == "busy" for row in rows),
        "other": sum(row.state not in ("busy", "verified") for row in rows),
        "verified_ms": asdict(distribution(row.elapsed_ms for row in qualified)),
        "input_tokens": asdict(distribution(row.tokens_in for row in rows)),
        "output_tokens": asdict(distribution(row.tokens_out for row in rows)),
    }


async def _observe(client: httpx2.AsyncClient, width: int, context: int) -> int:
    slots = (await client.get("/slots")).raise_for_status().json()
    return active_slots(slots, context, width)


async def cancel_live(
    client: LocalChat, observer: httpx2.AsyncClient, width: int
) -> dict[str, int]:
    """Close the active transport and await a separate physical idle observation."""
    query, _ = request(client.model, client.context, 0, True)
    task = asyncio.create_task(client(query))
    try:
        async with asyncio.timeout(55):
            while not await _observe(observer, width, client.context):
                if task.done():
                    raise RuntimeError("missed cancellation window")
                await asyncio.sleep(0.01)
            then = monotonic_ns()
            if not task.cancel():
                raise RuntimeError("missed cancellation window")
            await asyncio.gather(task, return_exceptions=True)
            if not task.cancelled() or client.runtime.ready:
                raise RuntimeError("unsafe reuse after cancellation")
            idle_samples = 0
            while idle_samples < 2:
                await asyncio.sleep(0.02)
                active = await _observe(observer, width, client.context)
                idle_samples = 0 if active else idle_samples + 1
            return {"idle_observed_after_ms": (monotonic_ns() - then + 999999) // 1000000}
    finally:
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)


async def exercise(
    server: Server, model: str, context: int, width: int, rounds: int
) -> dict[str, Any]:
    clients = [LocalChat(server.sock, model, context) for _ in range(width + 1)]
    report: dict[str, Any] = {}
    async with httpx2.AsyncClient(
        transport=httpx2.AsyncHTTPTransport(uds=str(server.sock), retries=0),
        base_url="http://localhost",
        trust_env=False,
        timeout=10,
    ) as observer:
        for phase in ("first", "short", "mixed", "long", "overflow"):
            samples: list[Trial] = []
            peaks: list[int] = []
            offered = width + int(phase == "overflow")
            for number in range(1 if phase in ("first", "overflow") else rounds):
                tasks = [
                    asyncio.create_task(
                        run_one(
                            clients[i],
                            i + number * offered,
                            phase in ("long", "overflow")
                            or (phase == "mixed" and (i + number) % 2 == 0),
                        )
                    )
                    for i in range(offered)
                ]
                peak = 0
                try:
                    while any(not task.done() for task in tasks):
                        peak = max(peak, await _observe(observer, width, context))
                        await asyncio.sleep(0.02)
                    samples.extend(await asyncio.gather(*tasks))
                finally:
                    for task in tasks:
                        if not task.done():
                            task.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)
                peaks.append(peak)
                if not clients[0].runtime.ready:
                    raise RuntimeError("runtime isolated")
            report[phase] = {
                "samples": [asdict(row) for row in samples],
                "peaks": peaks,
                "summary": summarize(samples),
                "short": summarize([row for row in samples if not row.long]),
                "long": summarize([row for row in samples if row.long]),
            }
            server.sample()
            check_headroom(server.stats)
        grammar = GrammarClient(server.sock, model, context)
        checks = [await run_one(grammar, i, False) for i in range(2)]
        server.stats["grammar"] = [asdict(row) for row in checks]
        server.stats["cancellation"] = await cancel_live(clients[0], observer, width)
        server.sample()
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model", required=True, choices=[k for k, w in WEIGHTS.items() if w.task == "dialogue"]
    )
    parser.add_argument("--context", type=int, required=True)
    parser.add_argument("--sequences", type=int, required=True)
    parser.add_argument("--rounds", type=int, required=True)
    parser.add_argument("--start-local", required=True, action="store_true")
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("positive round count required")
    weight = WEIGHTS[args.model]
    stats: dict[str, Any] = {}
    with serve(weight, args.context, "off", stats, sequences=args.sequences) as server:
        results = asyncio.run(
            exercise(server, weight.model, args.context, args.sequences, args.rounds)
        )
    check_headroom(stats)
    print(json.dumps({"hardware": stats, "results": results}, allow_nan=False))  # noqa: T201
    if any(
        v["summary"]["other"] or v["summary"]["busy"] != int(k == "overflow")
        for k, v in results.items()
    ):
        raise SystemExit("unverified responses")
    if any(
        row["state"] == "verified"
        and (row["cached"] != 0 or (row["long"] and row["tokens_in"] < args.context - 160))
        for v in results.values()
        for row in v["samples"]
    ):
        raise SystemExit("unverified cache or long input")
    if any(row["state"] != "verified" or row["cached"] != 0 for row in stats["grammar"]):
        raise SystemExit("unverified grammar")
    if min(results["long"]["peaks"]) < args.sequences:
        raise SystemExit("physical concurrency not observed")


if __name__ == "__main__":
    main()
