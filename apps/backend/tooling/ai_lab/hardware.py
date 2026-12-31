"""Isolated hardware measurements. No credentials, real accounts or remote providers."""

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile
from typing import Any, Literal

import httpx2 as http
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

ROOT = Path(__file__).resolve().parents[2] / "config/intelligence/lab"
MODELS = Path("/mnt/d/DANTE-AI/models")
BASE = Path.home() / ".cache/dante/llama-b13506"
BINARY_SHA = "16cd0fe9442f7d438f5a740005b9d0f100a118f1b2db20801ab522ad6da1cf79"
CLOCK = time.monotonic
FIT_TARGET_MIB = 1024


class Weight(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    model: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]+$")
    source: str = Field(pattern=r"^[\w.-]+/[\w.-]+@[a-f0-9]{40}$")
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    task: Literal["embedding", "rerank", "dialogue", "function"]


WEIGHTS = TypeAdapter(dict[str, Weight]).validate_json((ROOT / "weights.json").read_bytes())


def verify(path: Path, expected: str) -> None:
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise ValueError("unverified artifact")


def device() -> tuple[str, int]:
    raw = subprocess.check_output(
        [
            "/usr/lib/wsl/lib/nvidia-smi",
            "-i",
            "0",
            "--query-gpu=name,memory.total",
            "--format=csv,noheader,nounits",
        ],
        timeout=8,
        text=True,
    ).strip()
    name, total = raw.rsplit(",", 1)
    return name, int(total)


def check_headroom(stats: dict[str, Any]) -> None:
    total = stats.get("vram_total_mib")
    peak = stats.get("vram_sample_max_mib")
    if type(total) is not int or type(peak) is not int or not 0 < peak <= total:
        raise ValueError("unverified device budget")
    stats["sampled_margin_mib"] = total - peak
    if total - peak < FIT_TARGET_MIB:
        raise RuntimeError("insufficient device margin")


def gpu() -> int:
    return int(
        subprocess.check_output(
            [
                "/usr/lib/wsl/lib/nvidia-smi",
                "-i",
                "0",
                "--query-gpu=memory.used",
                "--format=csv,noheader,nounits",
            ],
            timeout=8,
            text=True,
        ).strip()
    )


def elapsed(start: float) -> float:
    return round((CLOCK() - start) * 1000, 2)


@contextmanager
def monitor(stats: dict[str, Any]) -> Iterator[None]:
    """Device-wide observations, including other workloads, never process allocations."""
    with TemporaryFile() as output:
        sampler = subprocess.Popen(
            [
                "/usr/lib/wsl/lib/nvidia-smi",
                "-i",
                "0",
                "--query-gpu=memory.used,utilization.gpu",
                "--format=csv,noheader,nounits",
                "-lms",
                "250",
            ],
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.DEVNULL,
        )
        try:
            yield
        finally:
            sampler.terminate()
            try:
                sampler.wait(3)
            except subprocess.TimeoutExpired:
                sampler.kill()
                sampler.wait()
            output.seek(0)
            samples = [
                (int(m[1]), int(m[2]))
                for line in output
                if (m := re.fullmatch(rb"(\d+),\s*(\d+)\s*", line))
            ]
            stats["gpu_samples"] = len(samples)
            if samples:
                stats["gpu_busy_max_pct"] = max(p for _, p in samples)
                stats["vram_sample_max_mib"] = max(
                    stats.get("vram_sample_max_mib", 0), max(v for v, _ in samples)
                )


def active_slots(slots: object, context: int, sequences: int) -> int:
    """Reject an aggregate context masquerading as usable per-sequence capacity."""
    if not isinstance(slots, list) or len(slots) != sequences or sequences < 1:
        raise ValueError("missing slot inventory")
    ids = set()
    active = 0
    for slot in slots:
        if (
            not isinstance(slot, dict)
            or type(slot.get("id")) is not int
            or type(slot.get("n_ctx")) is not int
            or slot["n_ctx"] != context
            or type(slot.get("is_processing")) is not bool
        ):
            raise ValueError("unexpected slot layout")
        ids.add(slot["id"])
        active += int(slot["is_processing"])
    if ids != set(range(sequences)):
        raise ValueError("ambiguous slot inventory")
    return active


def verify_layout(slots: object, context: int, sequences: int) -> int:
    if active_slots(slots, context, sequences):
        raise ValueError("busy slot at startup")
    return context * sequences


def flags(w: Weight, ctx: int, reasoning: str, *, sequences: int = 1) -> list[str]:
    if (
        type(ctx) is not int
        or ctx not in (4096, 8192, 16384)
        or reasoning not in ("on", "off", "auto")
        or type(sequences) is not int
        or sequences < 1
        or ctx * sequences > 16384
        or (sequences != 1 and w.task != "dialogue")
    ):
        raise ValueError("invalid run configuration")
    common = [
        "--offline",
        "-lv",
        "4",
        "--no-webui",
        "--fit",
        "on",
        "--fit-target",
        str(FIT_TARGET_MIB),
        "-np",
        str(sequences),
        "-c",
        str(ctx * sequences),
        "--no-context-shift",
    ]
    if w.task in ("embedding", "rerank"):
        return [
            *common,
            "--embedding",
            "--pooling",
            {"rerank": "rank", "embed": "last", "bge": "cls"}[
                "rerank" if w.task == "rerank" else "bge" if w.model.startswith("bge-") else "embed"
            ],
            *(["--reranking"] if w.task == "rerank" else []),
        ]
    if sequences > 1:
        common.extend(
            ["--no-kv-unified", "--no-cache-prompt", "--no-cache-idle-slots", "--cache-ram", "0"]
        )
    return [*common, "--reasoning", reasoning]


@dataclass
class Server:
    sock: Path
    pid: int
    stats: dict[str, Any]

    def sample(self) -> None:
        status = Path(f"/proc/{self.pid}/status").read_text()
        self.stats["rss_peak_mib"] = int(status.split("VmHWM:")[1].split()[0]) // 1024
        self.stats["vram_sample_max_mib"] = max(self.stats.get("vram_sample_max_mib", 0), gpu())
        ticks = Path(f"/proc/{self.pid}/stat").read_text().split()
        self.stats["cpu_seconds"] = round(
            (int(ticks[13]) + int(ticks[14])) / os.sysconf("SC_CLK_TCK"), 2
        )


@contextmanager
def serve(
    w: Weight,
    ctx: int,
    reasoning: str,
    stats: dict[str, Any],
    models: Path = MODELS,
    base: Path = BASE,
    *,
    sequences: int = 1,
) -> Iterator[Server]:
    binary = base / "llama-b13506"
    exe = binary / "llama-server"
    env = {
        "LD_LIBRARY_PATH": f"{base}/cudart-llama-b13506-bin-ubuntu-cuda-12.8-x64:{binary}:/usr/lib/wsl/lib",
        "PATH": os.defpath,
        "HOME": str(Path.home()),
    }
    model = models / (w.model + ".gguf")
    args = flags(w, ctx, reasoning, sequences=sequences)
    stats["sequences"] = sequences
    if w.task == "dialogue":
        stats["gpu"], stats["vram_total_mib"] = device()
    stats.update(w.model_dump(), ctx=ctx, flags=args, build=BINARY_SHA, vram_before_mib=gpu())
    t = CLOCK()
    verify(exe, BINARY_SHA)
    verify(model, w.sha256)
    stats["verify_ms"] = elapsed(t)
    with (
        TemporaryDirectory(prefix="dante-model-") as directory,
        TemporaryFile() as logs,
        monitor(stats),
    ):
        sock = Path(directory) / "model.sock"
        t = CLOCK()
        p = subprocess.Popen(  # noqa: S603 - verified binary, fixed argv, no shell
            [exe, *args, "--host", sock, "--alias", w.model, "-m", model],
            env=env,
            stdout=logs,
            stderr=logs,
            stdin=subprocess.DEVNULL,
        )
        server = Server(sock, p.pid, stats)
        try:
            with http.Client(
                transport=http.HTTPTransport(uds=str(sock)),
                base_url="http://localhost",
                trust_env=False,
                timeout=5,
            ) as client:
                while p.poll() is None and CLOCK() - t < 210:
                    try:
                        if client.get("/health").status_code == 200:
                            break
                    except http.ConnectError:
                        pass
                    time.sleep(0.15)
                else:
                    raise RuntimeError("startup failed")
                stats["load_ms"] = elapsed(t)
                props = client.get("/props").raise_for_status().json()
                template = str(props.get("chat_template") or "")
                stats["template_sha"] = hashlib.sha256(template.encode()).hexdigest()
                stats["actual_context"] = props.get("default_generation_settings", {}).get("n_ctx")
                if w.task == "dialogue":
                    slots = client.get("/slots").raise_for_status().json()
                    stats["total_context"] = verify_layout(slots, ctx, sequences)
                    if (
                        props.get("total_slots") != sequences
                        or type(props["total_slots"]) is not int
                    ):
                        raise ValueError("unexpected slot count")
                if stats["actual_context"] != ctx:
                    raise ValueError("unexpected context size")
                stats["reasoning_markers"] = [
                    marker
                    for marker in ("enable_thinking", "reasoning_effort", "[THINK]")
                    if marker in template
                ]
            server.sample()
            stats["cpu_load_seconds"] = stats["cpu_seconds"]
            if sequences > 1:
                check_headroom(stats)
            from tooling.ai_lab.transports import resident_socket

            with resident_socket(sock, w.model, ctx, sequences=sequences):
                yield server
        finally:
            t = CLOCK()
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
            stats["unload_ms"] = elapsed(t)
            logs.seek(0)
            lines = logs.read().decode(errors="replace").splitlines()
            stats["placement"] = [
                s[-160:]
                for s in lines
                if re.search(
                    r"offloaded |model buffer size|KV buffer size|offloading \d+|layers to GPU",
                    s,
                    re.I,
                )
            ][:256]
            if "load_ms" not in stats:
                stats["startup_diagnostics"] = [
                    s[-160:] for s in lines if "error" in s.lower() or "failed" in s.lower()
                ][-3:]
            stats["vram_after_mib"] = gpu()


def specialist(
    client: http.Client,
    w: Weight,
    *,
    weather: tuple[str, str] = ("What is the weather in Rome?", "Rome"),
) -> dict[str, Any]:
    docs = ["La visita e venerdi.", "La ricetta richiede sale."]
    t = CLOCK()
    if w.task == "function":
        name = "get_weather"
        data = (
            client.post(
                "/v1/chat/completions",
                json={
                    "model": w.model,
                    "messages": [
                        {
                            "role": "developer",
                            "content": "You are a model that can do function calling with the following functions",
                        },
                        {"role": "user", "content": weather[0]},
                    ],
                    "tools": [
                        {
                            "type": "function",
                            "function": {
                                "name": name,
                                "description": "Return the weather for a city.",
                                "parameters": {
                                    "type": "object",
                                    "properties": {
                                        "city": {"type": "string", "description": "The city name."}
                                    },
                                    "required": ["city"],
                                },
                            },
                        }
                    ],
                    "temperature": 0,
                    "max_tokens": 96,
                    "stop": ["<end_function_call>"],
                    "stream": False,
                    "cache_prompt": False,
                },
            )
            .raise_for_status()
            .json()
        )
        (choice,) = data["choices"]
        message = choice["message"]
        calls = message.get("tool_calls") or []
        # Native text loses its stop marker. Match only this exact fixture.
        valid = (
            not calls
            and choice.get("finish_reason") == "stop"
            and message.get("content")
            == "<start_function_call>call:get_weather{city:<escape>" + weather[1] + "<escape>}"
        )
        if (
            len(calls) == 1
            and calls[0]["function"]["name"] == name
            and choice.get("finish_reason") in {"tool_calls", "stop"}
            and not message.get("content")
        ):
            args = json.loads(calls[0]["function"]["arguments"])
            valid = args == {"city": weather[1]}
        return {
            "ms": elapsed(t),
            "valid_call": valid,
            "format": "tool_calls" if calls else "native",
            "usage": data.get("usage"),
        }
    if w.task == "embedding":
        d = (
            client.post(
                "/v1/embeddings", json={"model": w.model, "input": docs, "encoding_format": "float"}
            )
            .raise_for_status()
            .json()
        )
        rows = [i["embedding"] for i in d["data"]]
        if len(rows) != 2 or any(len(v) != 1024 or not 0 < math.hypot(*v) < math.inf for v in rows):
            raise ValueError("invalid embedding")
        return {"ms": elapsed(t), "dimensions": len(rows[0]), "usage": d.get("usage")}
    if w.task == "rerank":
        d = (
            client.post(
                "/v1/rerank",
                json={"model": w.model, "query": "Quando ho la visita?", "documents": docs},
            )
            .raise_for_status()
            .json()
        )
        pairs = [(i["index"], i["relevance_score"]) for i in d["results"]]
        if sorted(i for i, _ in pairs) != [0, 1] or not all(math.isfinite(v) for _, v in pairs):
            raise ValueError("invalid rank")
        return {"ms": elapsed(t), "scores": pairs, "usage": d.get("usage")}
    raise ValueError("not a retrieval model")


def decode(client: http.Client, prompt: list[int], count: int) -> dict[str, Any]:
    t = CLOCK()
    first = None
    with client.stream(
        "POST",
        "/completion",
        json={
            "prompt": prompt,
            "n_predict": count,
            "temperature": 0,
            "stream": True,
            "ignore_eos": True,
            "cache_prompt": False,
            "seed": 42,
        },
    ) as stream:
        stream.raise_for_status()
        for line in stream.iter_lines():
            if not line.startswith("data: {"):
                continue
            chunk = json.loads(line[6:])
            if first is None and chunk.get("content"):
                first = elapsed(t)
            if chunk.get("stop"):
                times = chunk["timings"]
                if (
                    chunk.get("truncated")
                    or times["predicted_n"] != count
                    or times["prompt_n"] + times.get("cache_n", 0) < len(prompt)
                ):
                    raise ValueError("incomplete hardware trial")
                return {
                    "ms": elapsed(t),
                    "first_ms": first,
                    "prompt_length": len(prompt),
                    "engine": times,
                }
    raise ValueError("missing final event")


def measure(name: str, ctx: int, long: bool) -> dict[str, Any]:
    w = WEIGHTS[name]
    rows: list[dict[str, Any]] = []
    stats: dict[str, Any] = {"id": name, "samples": rows, "protocol": "hardware-v2"}
    try:
        with (
            serve(w, ctx, "auto" if name in {"oss20", "reason8"} else "off", stats) as server,
            http.Client(
                transport=http.HTTPTransport(uds=str(server.sock)),
                base_url="http://localhost",
                timeout=120,
                trust_env=False,
            ) as client,
        ):
            if w.task != "dialogue":
                for _ in range(3):
                    rows.append(specialist(client, w))
                    server.sample()
            else:
                tokens = (
                    client.post(
                        "/tokenize",
                        json={
                            "content": " Monday Tuesday March morning evening time meeting agenda. "
                            * 24,
                            "add_special": False,
                        },
                    )
                    .raise_for_status()
                    .json()["tokens"]
                )
                if len(tokens) < 128:
                    raise ValueError("short token sequence")
                for n in [128] * 3 + (
                    [v - 64 for v in (4096, 8192, 16384) if v <= ctx] if long else []
                ):
                    ids = (tokens * (n // len(tokens) + 1))[:n]
                    rows.append(decode(client, ids, 32 if n == 128 else 8))
                    server.sample()
        stats["ok"] = all(row.get("valid_call", True) for row in rows)
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        IndexError,
        http.HTTPError,
        subprocess.SubprocessError,
    ) as err:
        stats.update(
            ok=False,
            error=type(err).__name__,
            status=err.response.status_code if isinstance(err, http.HTTPStatusError) else None,
        )
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+", choices=tuple(WEIGHTS))
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--start-local", required=True, action="store_true")
    parser.add_argument("--stretch", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=False)
    for name in args.models:
        print("starting", name, flush=True)  # noqa: T201 - CLI progress
        ctx = 16384 if args.stretch and WEIGHTS[name].task == "dialogue" else 4096
        data = measure(name, ctx, args.stretch and WEIGHTS[name].task == "dialogue")
        (args.out / (name + ".json")).write_text(json.dumps(data, indent=2, allow_nan=False))
        print(  # noqa: T201 - CLI progress
            name,
            data["ok"],
            data.get("error"),
            data.get("status"),
            data.get("load_ms"),
            data.get("vram_sample_max_mib"),
            [i["ms"] for i in data["samples"]],
            flush=True,
        )


if __name__ == "__main__":
    main()
