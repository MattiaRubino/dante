"""Laboratory conformance only. No model process, external API or credentials."""

import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid7

import httpx2
import pytest
from tooling.ai_lab.__main__ import probe, simulated_tariff
from tooling.ai_lab.ledger import batch_budget
from tooling.ai_lab.live import CASES, LiveResponses
from tooling.ai_lab.routes import LOCAL, PRICES, candidate, tariff
from tooling.ai_lab.transports import LocalChat, OfflineResponses

from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatRequest,
    ChatResponse,
    Message,
)
from dante.modules.intelligence.contracts.model_access import (
    ProviderAcceptanceCertainty,
    ProviderInvocationRequest,
    ProviderUsageEvidence,
    ProviderUsageState,
)


def test_natural_price_screen_recognizes_an_invitation_without_a_question_mark() -> None:
    from tooling.ai_lab.home_context import requests_details

    assert requests_details(
        "Non ho informazioni sul corso specifico. Se mi dici quale corso o mi invii il link "
        "o i dettagli, posso aiutarti a trovare il costo."
    )
    assert requests_details("Quale corso intendi?")
    assert not requests_details("Non lo so.")
    assert not requests_details("Va bene?")
    assert not requests_details("Il corso costa venti euro. Quale scuola intendi?")
    assert not requests_details("È gratuito. Mi invii il link?")
    assert not requests_details("Direi 30. Puoi indicarmi il nome?")


@pytest.mark.asyncio
async def test_discussion_batch_projects_only_the_approved_example_and_requires_review(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tooling.ai_lab.home_context import DISCUSSION, run_case

    from dante.modules.intelligence.adapters.outbound.model import home

    sent: list[str] = []

    async def simulated(req: ChatRequest) -> ChatResponse:
        label, exchanges, question, _ = DISCUSSION[len(sent)]
        assert not exchanges
        assert req.messages[0].content == home.SYSTEM
        assert [m.content for m in req.messages[1:]] == [question]
        sent.append(label)
        return ChatResponse(
            "Risposta simulata da esaminare.",
            "stop",
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN, 100, 8, 108, reasoning_tokens=1, cached_input_tokens=0
            ),
        )

    monkeypatch.setattr(home, "exchange", simulated)
    monkeypatch.setattr(home, "credential", lambda: pytest.fail("no credentials"))
    cap = Decimal("0.30")
    for amount, checked, clarify, translation, index in (
        (cap, False, False, False, 0),
        (cap, True, True, False, 0),
        (cap, True, False, True, 0),
        (Decimal("0.31"), True, False, False, 0),
        (cap, True, False, False, 3),
    ):
        with pytest.raises(ValueError, match="unapproved"):
            await run_case(
                tmp_path,
                index,
                approved=amount,
                credit_checked=checked,
                discussion=True,
                clarify=clarify,
                translation=translation,
            )
    assert not sent
    for i, (name, _, question, _) in enumerate(DISCUSSION):
        result = await run_case(tmp_path, i, approved=cap, credit_checked=True, discussion=True)
        assert result["attempts"] == 1
        assert result["settled"]
        assert result["match"] is None
        assert result["review"] == "Risposta simulata da esaminare."
        ledger = (tmp_path / f"{name}.json").read_text()
        assert question not in ledger
        assert str(result["review"]) not in ledger
        with pytest.raises(FileExistsError):
            await run_case(tmp_path, i, approved=cap, credit_checked=True, discussion=True)
    assert sent == ["comando_citato", "solo_esempio", "ripresa_discorso"]


@pytest.mark.asyncio
async def test_home_context_batch_requires_closed_inputs_and_a_fresh_reservation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tooling.ai_lab.home_context import CASES as PROBES
    from tooling.ai_lab.home_context import run_case

    from dante.modules.intelligence.adapters.outbound.model import home

    sent: list[str] = []

    async def simulated(req: ChatRequest) -> ChatResponse:
        label, _, question, expected = PROBES[len(sent)]
        assert req.messages[-1].content == question
        assert req.messages[0].content == home.SYSTEM
        receipt = (tmp_path / f"{label}.json").read_text()
        assert question not in receipt
        assert json.loads(receipt)["entries"][0]["amount"] is None
        sent.append(label)
        return ChatResponse(
            expected,
            "stop",
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN, 100, 8, 108, reasoning_tokens=1, cached_input_tokens=0
            ),
        )

    monkeypatch.setattr(home, "exchange", simulated)
    monkeypatch.setattr(home, "credential", lambda: pytest.fail("no credentials"))
    cap = Decimal("0.40")
    for amount, checked in ((cap, False), (Decimal("0.41"), True)):
        with pytest.raises(ValueError, match="unapproved"):
            await run_case(tmp_path, 0, approved=amount, credit_checked=checked)
    assert not sent
    for i, (label, _, _, _) in enumerate(PROBES):
        result = await run_case(tmp_path, i, approved=cap, credit_checked=True)
        assert result["match"], result
        assert result["attempts"] == 1
        assert sent[-1] == label
        with pytest.raises(FileExistsError):
            await run_case(tmp_path, i, approved=cap, credit_checked=True)
    assert len(sent) == 4

    from tooling.ai_lab.home_context import CLARIFICATIONS

    async def clarify(req: ChatRequest) -> ChatResponse:
        number = len(sent) - 4
        label, _, question, _ = CLARIFICATIONS[number]
        assert req.messages[-1].content == question
        sent.append(label)
        return ChatResponse(
            ("Costa 12 euro, va bene?" if not number else "Quale docente intendi?"),
            "stop",
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN, 100, 8, 108, reasoning_tokens=1, cached_input_tokens=0
            ),
        )

    monkeypatch.setattr(home, "exchange", clarify)
    for i, (name, _, _, _) in enumerate(CLARIFICATIONS):
        natural = await run_case(
            tmp_path, i, approved=Decimal("0.10"), credit_checked=True, clarify=True
        )
        assert natural["match"] == bool(i), natural
        if not i:
            assert natural["settled"]
            assert str(natural["review"]) not in (tmp_path / f"{name}.json").read_text()
        else:
            assert natural["attempts"] == 0
            assert not (tmp_path / f"{name}.json").exists()
    assert len(sent) == 5

    from tooling.ai_lab.home_context import TRANSLATION, translated

    assert not translated("Today I saved a run at noon and bought a camera.")
    assert not translated("Today I will run at noon.")

    async def translation(req: ChatRequest) -> ChatResponse:
        label, _, question, expected = TRANSLATION[0]
        assert req.messages[-1].content == question
        assert question not in (tmp_path / f"{label}.json").read_text()
        sent.append(label)
        return ChatResponse(
            expected,
            "stop",
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN, 100, 20, 120, reasoning_tokens=1, cached_input_tokens=0
            ),
        )

    monkeypatch.setattr(home, "exchange", translation)
    answer = await run_case(
        tmp_path, 0, approved=Decimal("0.10"), credit_checked=True, translation=True
    )
    assert answer["match"]
    assert answer["settled"]
    assert answer["attempts"] == 1
    assert len(sent) == 6


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["luna", "terra"])
async def test_responses_sdk_offline_preserves_turns_and_never_charges(
    name: str, tmp_path: Path
) -> None:
    route = candidate(name)
    model = route.document.provider_binding_definitions[0].model
    transport = OfflineResponses(model, tuple(a for _, _, a in CASES))
    path = tmp_path / "batch.json"
    with batch_budget(
        path, route.identity, simulated_tariff(name), Decimal(1), create=True
    ) as budget:
        results = await probe(route, transport, budget)
        assert transport.calls == 3
        assert [x["reason"] for x in results] == ["published"] * 3
        assert all(x["effect"] == "no_effect" for x in results)
        assert len(budget.receipts) == 3
        available = budget.available
    assert all(prompt not in path.read_text() for _, prompt, _ in CASES)
    with batch_budget(path, route.identity, simulated_tariff(name), Decimal(1)) as recovered:
        assert recovered.available == available
        assert len(recovered.receipts) == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("name", ["lfm", "qwen"])
async def test_local_turns_reach_only_mock_transport_with_bounded_roles(
    name: str, tmp_path: Path
) -> None:
    route = candidate(name)
    model = route.document.provider_binding_definitions[0].model
    seen: list[list[str]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        data = json.loads(request.content)
        if request.url.path == "/apply-template":
            return httpx2.Response(200, json={"prompt": "rendered"})
        if request.url.path == "/tokenize":
            assert data["content"] == "rendered"
            return httpx2.Response(200, json={"tokens": [1, 2, 3]})
        assert request.url.path == "/v1/chat/completions"
        assert data["max_tokens"] == 256
        assert data["model"] == model
        seen.append([m["role"] for m in data["messages"]])
        return httpx2.Response(
            200,
            json={
                "model": model,
                "choices": [
                    {
                        "message": {"role": "assistant", "content": CASES[len(seen) - 1][2]},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7},
            },
        )

    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(handler), base_url="http://localhost", trust_env=False
    ) as client:
        from typing import override

        class MockLocal(LocalChat):
            @override
            async def __call__(self, request: ChatRequest) -> ChatResponse:
                return await self.exchange(client, request)

        with batch_budget(
            tmp_path / "local.json", route.identity, simulated_tariff(name), Decimal(0), create=True
        ) as budget:
            results = await probe(route, MockLocal(tmp_path / "fake.sock", model), budget)
            assert len(results) == 3
            assert seen[1] == ["system", "user", "assistant", "user"]
            assert all(x["reason"] == "published" for x in results)
            assert budget.available == 0


@pytest.mark.asyncio
async def test_local_template_overflow_never_calls_generation(tmp_path: Path) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path in ("/apply-template", "/tokenize")
        return httpx2.Response(200, json={"prompt": "too long", "tokens": [4, 5, 6]})

    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(handler), base_url="http://localhost", trust_env=False
    ) as client:
        local = LocalChat(tmp_path / "fixture", "test", 4)
        with pytest.raises(ValueError, match="overflow"):
            await local.exchange(client, ChatRequest("test", (Message("user", "test"),), 2))


def test_interrupted_batch_holds_spend_and_deduplicates_late_usage(tmp_path: Path) -> None:
    route = candidate("terra")
    path = tmp_path / "batch.json"
    tariff = simulated_tariff("terra")
    args = (path, route.identity, tariff, Decimal("0.001"))
    binding = route.document.provider_binding_definitions[0]
    request = ProviderInvocationRequest(
        uuid7(),
        uuid7(),
        uuid7(),
        1,
        binding.ref,
        "general_reasoning",
        binding.model,
        "dialogue-v1",
        "lab",
        "never recorded",
        datetime(2099, 1, 1, tzinfo=UTC),
        100,
        route.identity,
    )
    with batch_budget(*args, create=True) as first:
        assert first.admit(request, 500, first.limit) is None
        with pytest.raises(BlockingIOError), batch_budget(*args):
            pytest.fail("another writer entered")
    usage = ProviderUsageEvidence(ProviderUsageState.KNOWN, 10, 2, 12)
    with batch_budget(*args) as second:
        assert second.available == 0
        assert second.admit(request, 500, second.limit) == "duplicate_dispatch"
        settled = second.reconcile(
            request.provider_attempt_id, ProviderAcceptanceCertainty.ESTABLISHED, usage
        )
    with batch_budget(*args) as third:
        assert (
            third.reconcile(
                request.provider_attempt_id, ProviderAcceptanceCertainty.ESTABLISHED, usage
            )
            == settled
        )
        assert third.available == Decimal("0.00098")
    assert "never recorded" not in path.read_text()
    with pytest.raises(FileExistsError), batch_budget(*args, create=True):
        pytest.fail("recreated prior batch")
    path.write_text("{")
    with pytest.raises(ValueError, match="Invalid JSON"), batch_budget(*args):
        pytest.fail("invalid ledger accepted")


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["completed", "timeout", "429", "tiny", "duplicate", "partial"])
async def test_live_boundary_with_mock_transport(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outcome: str
) -> None:
    path = tmp_path / "batch.json"
    route = candidate("luna", live=True)
    limit = Decimal("0.000001" if outcome == "tiny" else "0.01")
    args = (path, route.identity, tariff("luna"), limit)
    calls = 0

    def handle(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        entry = json.loads(path.read_bytes())["entries"][-1]
        assert entry["amount"] is None
        assert Decimal(entry["reserved"]) > 0
        data = json.loads(request.content)
        assert str(request.url) == "https://api.openai.com/v1/responses"
        assert data["store"] is False
        assert data["tools"] == []
        assert data["input"][-1]["content"] == CASES[calls - 1][1]
        if outcome == "timeout":
            raise httpx2.ReadTimeout("interrupted")
        if outcome in {"duplicate", "partial"}:
            body = json.dumps(
                {
                    "status": "completed",
                    "model": "gpt-6-luna",
                    "service_tier": "default",
                    "usage": {
                        "input_tokens": 100,
                        "output_tokens": 30,
                        "total_tokens": 130,
                        "input_tokens_details": {"cached_tokens": 0},
                        "output_tokens_details": {"reasoning_tokens": 17},
                    },
                    "output": [
                        {
                            "type": "message",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": CASES[calls - 1][2]}],
                        }
                    ],
                }
            ).encode()
            if outcome == "duplicate":
                body = body.replace(b'"status":', b'"status":"incomplete","status":')
            return httpx2.Response(206 if outcome == "partial" else 200, content=body)
        if outcome == "429":
            return httpx2.Response(429)
        return httpx2.Response(
            200,
            json={
                "model": "gpt-6-luna",
                "service_tier": "default",
                "status": "completed",
                "usage": {
                    "input_tokens": 100,
                    "output_tokens": 30,
                    "total_tokens": 130,
                    "input_tokens_details": {"cached_tokens": 20, "cache_write_tokens": 4},
                    "output_tokens_details": {"reasoning_tokens": 17},
                },
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": CASES[calls - 1][2]}],
                    }
                ],
            },
        )

    monkeypatch.setattr("tooling.ai_lab.live.credential", lambda: "offline")
    monkeypatch.setattr(httpx2, "AsyncHTTPTransport", lambda **kwargs: httpx2.MockTransport(handle))
    with batch_budget(*args, create=True) as budget:
        with pytest.raises(ValueError, match="authorized"):
            LiveResponses("luna", budget, credit_checked=False, approved_usd=limit)
        results = await probe(
            route, LiveResponses("luna", budget, credit_checked=True, approved_usd=limit), budget
        )
    with batch_budget(*args) as saved:
        if outcome == "completed":
            assert calls == 3
            assert [r["reason"] for r in results] == ["published"] * 3
            assert saved.available == limit - 3 * Decimal("0.0000233")
        elif outcome == "tiny":
            assert calls == 0
            assert saved.available == limit
        else:
            assert calls == 1
            assert saved.receipts[0].amount is None
            assert saved.available == limit - saved.tariff.ceiling(4096, 256)


def test_manifest_routes_and_untrusted_weights(tmp_path: Path) -> None:
    from tooling.ai_lab.hardware import WEIGHTS, flags, verify

    assert len(WEIGHTS) == 17
    assert len(LOCAL) == 13
    assert (
        len({candidate(n, live=n in PRICES).identity.content_sha256 for n in (*LOCAL, *PRICES)})
        == 17
    )
    with pytest.raises(ValueError, match="unavailable"):
        candidate("embed")
    with pytest.raises(ValueError, match="invalid"):
        flags(WEIGHTS["qwen"], 16385, "off")
    path = tmp_path / "fake.gguf"
    path.write_bytes(b"bad")
    with pytest.raises(ValueError, match="unverified"):
        verify(path, WEIGHTS["qwen"].sha256)


@pytest.mark.parametrize("failure", ["short", "truncated", "missing", "valid"])
def test_stream_requires_complete_measured_work(failure: str) -> None:
    from tooling.ai_lab.hardware import decode

    def handle(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        assert body["cache_prompt"] is False
        assert body["n_predict"] == 2
        final = {
            "stop": True,
            "truncated": failure == "truncated",
            "timings": {"predicted_n": 1 if failure == "short" else 2, "prompt_n": 3},
        }
        data = 'data: {"content":"x"}\n\n'
        if failure != "missing":
            data += "data: " + json.dumps(final) + "\n\n"
        return httpx2.Response(200, text=data)

    with httpx2.Client(
        transport=httpx2.MockTransport(handle), base_url="http://localhost"
    ) as client:
        if failure == "valid":
            assert decode(client, [1, 2, 3], 2)["first_ms"] is not None
        else:
            with pytest.raises(ValueError, match=r"incomplete|missing"):
                decode(client, [1, 2, 3], 2)


@pytest.mark.parametrize("name", ["function", "rerank", "embed", "bge"])
def test_specialist_protocols_are_local_and_bounded(name: str) -> None:
    from tooling.ai_lab.hardware import WEIGHTS, specialist

    def handle(request: httpx2.Request) -> httpx2.Response:
        assert json.loads(request.content)["model"] == WEIGHTS[name].model
        if name == "function":
            assert request.url.path == "/v1/chat/completions"
            call = {"function": {"name": "get_weather", "arguments": json.dumps({"city": "Rome"})}}
            return httpx2.Response(
                200,
                json={
                    "choices": [{"finish_reason": "tool_calls", "message": {"tool_calls": [call]}}]
                },
            )
        if name == "rerank":
            assert request.url.path == "/v1/rerank"
            return httpx2.Response(
                200, json={"results": [{"index": i, "relevance_score": 1 - i} for i in range(2)]}
            )
        assert request.url.path == "/v1/embeddings"
        return httpx2.Response(200, json={"data": [{"embedding": [1.0] * 1024}] * 2})

    with httpx2.Client(
        transport=httpx2.MockTransport(handle), base_url="http://localhost"
    ) as client:
        result = specialist(client, WEIGHTS[name])
    assert result["ms"] >= 0
    if name == "function":
        assert result["valid_call"] is True


@pytest.mark.parametrize(
    ("finish", "repeats", "ok"), [("stop", 1, True), ("length", 1, False), ("stop", 2, False)]
)
def test_native_function_delimiter_stops_one_exact_call(
    finish: str, repeats: int, ok: bool
) -> None:
    from tooling.ai_lab.hardware import WEIGHTS, specialist

    def handle(request: httpx2.Request) -> httpx2.Response:
        assert json.loads(request.content)["stop"] == ["<end_function_call>"]
        call = "<start_function_call>call:get_weather{city:<escape>Rome<escape>}"
        return httpx2.Response(
            200,
            json={"choices": [{"finish_reason": finish, "message": {"content": call * repeats}}]},
        )

    with httpx2.Client(
        transport=httpx2.MockTransport(handle), base_url="http://localhost"
    ) as client:
        assert specialist(client, WEIGHTS["function"])["valid_call"] is ok


def test_live_dispatch_rejects_mismatched_route_and_closed_batch(tmp_path: Path) -> None:
    limit = Decimal("0.01")
    with (
        batch_budget(
            tmp_path / "wrong.json", candidate("luna").identity, tariff("luna"), limit, create=True
        ) as wrong,
        pytest.raises(ValueError, match="authorized"),
    ):
        LiveResponses("luna", wrong, credit_checked=True, approved_usd=limit)
    with batch_budget(
        tmp_path / "correct.json",
        candidate("luna", live=True).identity,
        tariff("luna"),
        limit,
        create=True,
    ) as correct:
        assert not correct.lock_closed()
    with pytest.raises(ValueError, match="authorized"):
        LiveResponses("luna", correct, credit_checked=True, approved_usd=limit)


@pytest.mark.asyncio
async def test_paired_synthetic_costs_and_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tooling.ai_lab.compare import CAP
    from tooling.ai_lab.scenarios import scripts

    route = candidate("luna", live=True)
    limit = Decimal(CAP["luna"])
    prompts = {
        p: (i, expected)
        for script in scripts().values()
        for i, (_, p, expected) in enumerate(script)
    }
    assert len(prompts) == 14
    for model, cap in CAP.items():
        assert tariff(model).ceiling(4096, 256) * 14 <= Decimal(cap)
    seen = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        history = body["input"]
        prompt = history[-1]["content"]
        index, expected = prompts[prompt]
        assert len(history) == index * 2 + 1
        seen.append(prompt)
        return httpx2.Response(
            200,
            json={
                "model": "gpt-6-luna",
                "service_tier": "default",
                "status": "completed",
                "usage": {
                    "input_tokens": 100,
                    "output_tokens": 30,
                    "total_tokens": 130,
                    "input_tokens_details": {"cached_tokens": 0},
                    "output_tokens_details": {"reasoning_tokens": 17},
                },
                "output": [
                    {
                        "type": "message",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": expected or "Discussion"}],
                    }
                ],
            },
        )

    monkeypatch.setattr("tooling.ai_lab.live.credential", lambda: "offline")
    monkeypatch.setattr(httpx2, "AsyncHTTPTransport", lambda **kwargs: httpx2.MockTransport(handle))
    with batch_budget(
        tmp_path / "lab.json", route.identity, tariff("luna"), limit, create=True
    ) as budget:
        remote = LiveResponses("luna", budget, credit_checked=True, approved_usd=limit)
        with pytest.raises(ValueError, match="unexpected"):
            remote.begin_scenario("other")
        evidence = []
        for key, script in scripts().items():
            remote.begin_scenario(key)
            rows = await probe(route, remote, budget, turns=len(script), scenario=key)
            evidence.extend(rows)
            assert [r["reason"] for r in rows] == ["published"] * len(script)
        assert len(seen) == 14
        assert budget.available == limit - 14 * Decimal("0.000025")
        from tooling.ai_lab.economics import summarize

        summary = summarize(evidence, "110111")
        assert summary["successful_tasks"] == 9
        assert summary["api_usd"]["month_30d"] == Decimal("0.021")
        assert summary["api_usd"]["per_discussion"] == Decimal("0.000075")
        assert summary["usage"]["output_tokens"] == 420
        assert summary["usage"]["reasoning_tokens"] == 238
        with pytest.raises(ValueError, match="duplicate"):
            summarize(evidence + evidence, "111111")
        with pytest.raises(ValueError, match="unresolved"):
            summarize([*evidence[:-1], dict(evidence[-1], amount=None)], "111111")

    import hashlib

    from tooling.ai_lab.deep import CAP as DEEP_CAP
    from tooling.ai_lab.deep import EXTENDED, GROUPS
    from tooling.ai_lab.deep_cases import deep_scripts
    from tooling.ai_lab.deep_review import review

    folder = tmp_path / "report"
    folder.mkdir()
    for model, ceiling in DEEP_CAP.items():
        assert tariff(model).ceiling(4096, 256) * 12 <= ceiling
    for model, ceiling in EXTENDED.items():
        assert tariff(model).ceiling(4096, 768) * 12 <= ceiling
    for group, extended in [(g, x) for g in GROUPS for x in (False, True)]:
        route = candidate("luna", live=True, extended=extended)
        limit = EXTENDED["luna"] if extended else DEEP_CAP["luna"]
        catalog = deep_scripts(group)
        prompts = {q: (i, a) for script in catalog.values() for i, (_, q, a) in enumerate(script)}
        seen.clear()
        with batch_budget(
            folder / (group + (".extended" if extended else "") + ".ledger.json"),
            route.identity,
            tariff("luna"),
            limit,
            create=True,
        ) as batch:
            deep = LiveResponses(
                "luna",
                batch,
                credit_checked=True,
                approved_usd=limit,
                deep_group=group,
                extended=extended,
            )
            samples = []
            for name, script in catalog.items():
                deep.begin_scenario(name)
                turns = await probe(
                    route, deep, batch, turns=len(script), scenario=name, deep_group=group
                )
                assert [r["reason"] for r in turns] == ["published"] * len(script)
                samples.extend(turns)
            assert len(seen) == 12
            assert batch.available == limit - 12 * Decimal("0.000025")
            if not extended:
                report = {
                    "digest": hashlib.sha256(
                        json.dumps(catalog, ensure_ascii=False).encode()
                    ).hexdigest(),
                    "pending": False,
                    "rows": samples,
                    "spent": str(limit - batch.available),
                }
                (folder / (group + ".json")).write_text(json.dumps(report))
    summary = review(folder, "1010")
    assert summary["counts"]["ok"] == 46
    assert summary["calls"] == 48
    assert Decimal(summary["cost"]) == Decimal("0.0012")
    with pytest.raises(ValueError, match="grades"):
        review(folder, "011")
    file = folder / "it-day.json"
    saved = json.loads(file.read_text())
    saved["rows"][0]["input_tokens"] += 1
    file.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="inconsistent usage"):
        review(folder, "1111")


def test_deep_reference_answers_and_format_contract() -> None:
    from datetime import date, timedelta
    from itertools import combinations, permutations

    from tooling.ai_lab.deep_cases import HARD
    from tooling.ai_lab.deep_review import closed
    from tooling.ai_lab.deep_specialists import CORPUS, WEATHER

    oracle = {case: target for case, _, _, target in HARD}
    meetings = [date(2028, 2, 27) + timedelta(days=3 * i) for i in range(6)]
    meetings.remove(date(2028, 3, 1))
    assert meetings[3].isoformat() == oracle["repeat"]
    valid = []
    for order in permutations("ABCDEF"):
        a, b, c, d, e, f = map(order.index, "ABCDEF")
        if b == d + 1 and f == a + 2 and c > f and e < d:
            valid.append("".join(order))
    assert min(valid) == oracle["order"]
    tasks = {"A": (40, 8), "B": (35, 7), "C": (20, 5), "D": (30, 8), "E": (15, 4)}
    options = []
    for size in range(1, 6):
        for choice in combinations(tasks, size):
            minutes = sum(tasks[t][0] for t in choice)
            if (
                minutes <= 95
                and ("D" not in choice or "A" in choice)
                and not {"B", "C"}.issubset(choice)
            ):
                options.append((sum(tasks[t][1] for t in choice), -minutes, "".join(choice)))
    assert max(options)[2] == oracle["capacity"]
    assert closed("order", "**A E F C D B**", "AEFCDB") == "format"
    assert closed("profile", "Project Iris confirmed.", "Iris") == "format"
    assert closed("memory", "LiaProgettoIris16:25", "Lia,Iris,16:25") == "format"
    assert closed("memory", "LiaProjectIris16:30", "Lia,Iris,16:25") == "wrong"
    assert closed("order", "AEFCDB or AEFDBC", "AEFCDB") == "wrong"
    assert closed("version", oracle["version"].replace("false", "0"), oracle["version"]) == "wrong"
    assert (
        closed("move", '{"action":"clarify","executed":true,"executed":false}', oracle["move"])
        == "wrong"
    )
    for lang in ("it", "en"):
        docs, queries = CORPUS[lang]
        assert len(set(docs)) == 12
        assert len(set(queries)) == 8
        assert len(WEATHER[lang]) == 4


def test_gpu_samples_separate_short_spikes_from_sustained_load(tmp_path: Path) -> None:
    import time

    from tooling.ai_lab.compare import gpu_stats

    file = tmp_path / "trace.csv"
    stamp = time.strftime("%Y/%m/%d %H:%M:%S", time.localtime(1700000000))
    rest = time.strftime("%Y/%m/%d %H:%M:%S", time.localtime(1700000005))
    file.write_text(
        "".join(f"{stamp}.{i * 200:03}, {v}, 50, 60\n" for i, v in enumerate([99, 0, 100, 100, 98]))
        + f"{rest}.000, 0, 10, 52\n"
    )
    result = gpu_stats(file, 1700000000, 1700000001)
    assert result["busy_seconds"] == pytest.approx(0.4)
    assert result["idle"] == 0
    assert result["busy_fraction"] == pytest.approx(0.8)
    assert gpu_stats(file, 0, 1) == {"samples": 0}


def test_retrieval_allows_more_documents_than_queries_but_requires_every_vector() -> None:
    from tooling.ai_lab.retrieval import measure

    vectors = [
        {"index": i, "embedding": v} for i, v in enumerate(([1.0, 0.0], [0.0, 1.0], [1.0, 0.0]))
    ]

    def handle(request: httpx2.Request) -> httpx2.Response:
        assert json.loads(request.content)["input"] == ["a", "b", "query"]
        return httpx2.Response(200, json={"data": vectors[::-1]})

    corpus = (("a", "b"), ("query",))
    with httpx2.Client(
        transport=httpx2.MockTransport(handle), base_url="http://localhost"
    ) as client:
        assert measure(client, "embed", "it", corpus=corpus) == [{"hit": 1, "rr": 1}]
        vectors.pop()
        with pytest.raises(ValueError, match="missing vector"):
            measure(client, "embed", "it", corpus=corpus)


def test_retrieval_ties_are_not_broken_by_document_order() -> None:
    from tooling.ai_lab.retrieval import cosine, rank

    assert rank([0, 0, 0], 1)["hit"] == pytest.approx(1 / 3)
    assert rank([1, 0, 0], 2)["hit"] == 0
    assert cosine([1, 0], [0, 1]) == 0
    with pytest.raises(ValueError, match="invalid"):
        rank([float("nan")], 0)


def test_retrieval_diagnostics_count_whole_groups_and_first_loss_only() -> None:
    from dataclasses import replace
    from fractions import Fraction

    from tooling.ai_lab.retrieval import Loss, Trace, Verdict, compare_traces, diagnose

    primary, challenge = uuid7(), uuid7()
    seed = frozenset({primary})
    group = seed | {challenge}
    good = Trace(
        uuid7(),
        seed,
        group,
        group,
        group,
        group,
        seed,
        group,
        group,
        group,
        group,
        Verdict.VALID,
        20,
        7,
    )
    empty = replace(good, verdict=Verdict.ABSTAIN, exposed=frozenset(), context=frozenset())
    cases: tuple[tuple[Trace, Loss | None], ...] = (
        (good, None),
        (replace(empty, need=uuid7(), available=seed), Loss.SOURCE),
        (replace(empty, need=uuid7(), permitted=seed), Loss.EXCLUDED),
        (replace(empty, need=uuid7(), indexed=seed), Loss.STALE),
        (replace(empty, need=uuid7(), candidates=frozenset()), Loss.CANDIDATE),
        (replace(empty, need=uuid7(), expanded=seed), Loss.GROUP),
        (replace(empty, need=uuid7(), ranked=seed), Loss.RANK),
        (replace(empty, need=uuid7(), context=seed), Loss.CONTEXT),
        (replace(good, need=uuid7(), verdict=Verdict.FALSE_ABSOLUTE), Loss.GENERATION),
    )
    for sample, loss in cases:
        assert sample.loss is loss
    rows = tuple(sample for sample, _ in cases)
    stats = diagnose(rows)
    assert stats.available == 7
    assert stats.recovered == 3
    assert stats.recall == Fraction(3, 7)
    assert stats.cost_per_valid == 180
    assert stats.elapsed_ns == 63
    assert stats.due_abstentions == 7
    assert stats.forbidden == 0
    assert stats.false_absolutes == 1
    assert stats.losses == dict.fromkeys(Loss, 1)
    assert stats.compare_candidates
    assert str(primary) not in repr(stats)
    assert str(good.need) not in repr(stats)
    assert not diagnose((cases[-2][0],)).compare_candidates
    violation = replace(good, permitted=seed)
    assert diagnose((violation,)).forbidden == 1
    assert diagnose((violation,)).cost_per_valid is None
    assert diagnose((violation,)).recall is None
    assert compare_traces(rows, rows[::-1]) == (stats, stats)
    for wrong in ((violation,), (replace(good, need=uuid7()),), (replace(good, required=seed),)):
        with pytest.raises(ValueError, match="unpaired"):
            compare_traces((good,), wrong)
    with pytest.raises(ValueError, match="duplicate"):
        diagnose((good, good))


def test_fusion_counts_each_authorized_origin_once_and_keeps_corrections() -> None:
    from dataclasses import replace
    from fractions import Fraction
    from itertools import permutations

    from tooling.ai_lab.retrieval import BranchRanking, Corpus, Unit, fuse

    a, b, note = (Unit(uuid7(), uuid7(), uuid7()) for _ in range(3))
    corpus = Corpus(uuid7(), uuid7(), uuid7(), frozenset({a, b, note}))
    dependencies = {a: frozenset({note})}
    lexical = BranchRanking(corpus, "words", (a, a, a, a, b))
    semantic = BranchRanking(corpus, "similarity", (b, a))
    for batches in permutations((lexical, semantic, lexical)):
        combined = fuse(
            corpus,
            batches,
            dependencies,
            weights={"words": 1, "similarity": 1, "absent": 2},
            offset=2,
        )
        assert combined.missing == {"absent"}
        assert combined.groups == ((a, frozenset({a, note})), (b, frozenset({b})))
        assert combined.scores == (Fraction(7, 12),) * 2
    assert (
        fuse(
            corpus,
            (semantic, lexical),
            dependencies,
            weights={"words": 1, "similarity": 4},
            offset=2,
        ).groups[0][0]
        == b
    )
    for invalid in (
        replace(corpus, permission=uuid7()),
        replace(corpus, version=uuid7()),
        replace(corpus, query=uuid7()),
    ):
        with pytest.raises(ValueError, match="unpaired"):
            fuse(
                corpus,
                (replace(lexical, corpus=invalid),),
                dependencies,
                weights={"words": 1},
                offset=2,
            )
    for weights, offset in (({"words": -1}, 1), ({"words": 1}, 0)):
        with pytest.raises(ValueError, match="policy"):
            fuse(corpus, (lexical,), dependencies, weights=weights, offset=offset)
    with pytest.raises(ValueError, match="dependency"):
        fuse(
            replace(corpus, allowed=frozenset({a, b})),
            (),
            dependencies,
            weights={"words": 1},
            offset=2,
        )


def test_embedding_batch_rejects_mismatched_metadata_or_invalid_vectors() -> None:
    from typing import Any

    from tooling.ai_lab.retrieval import measure

    payload: list[dict[str, Any]] = [
        {"index": 0, "embedding": [1, 2]},
        {"index": 1, "embedding": [2, 1]},
    ]

    def handle(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"data": payload})

    with httpx2.Client(
        transport=httpx2.MockTransport(handle), base_url="http://localhost"
    ) as client:
        for field, value in (
            ("embedding", [0, 0]),
            ("embedding", [1]),
            ("embedding", [True, 3]),
            ("index", True),
            ("model", "foreign"),
            ("normalization", "foreign"),
        ):
            original = payload[1].copy()
            payload[1][field] = value
            with pytest.raises(ValueError, match="vector"):
                measure(client, "embed", "en", corpus=(("d",), ("q",)))
            payload[1] = original


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fault",
    [
        "cancel",
        "oom",
        "partial",
        "clock",
        "late",
        "missing",
        "duplicate",
        "refusal",
        "function_call",
        "bad_choices",
    ],
)
async def test_resident_loss_or_expiry_never_dispatches_a_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str
) -> None:
    import asyncio
    from dataclasses import replace
    from datetime import timedelta

    from tooling.ai_lab import transports

    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    origin = datetime(2027, 10, 9, tzinfo=UTC)
    until = origin + timedelta(minutes=1)

    class Clock:
        at = origin

        @classmethod
        def now(cls, zone: object) -> datetime:
            return cls.at

    monkeypatch.setattr(transports, "datetime", Clock)
    visited: list[str] = []
    started = asyncio.Event()

    async def handler(request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        visited.append(path)
        if path == "/apply-template":
            return httpx2.Response(200, json={"prompt": "input"})
        if path == "/tokenize":
            if fault == "clock":
                Clock.at = until
            return httpx2.Response(200, json={"tokens": [1, 2, 3]})
        assert path == "/v1/chat/completions"
        if fault == "oom":
            raise MemoryError
        if fault == "cancel":
            started.set()
            await asyncio.Event().wait()
        if fault == "late":
            Clock.at = until
        if fault in {"duplicate", "refusal", "function_call", "bad_choices"}:
            raw = (
                b'{"model":"private","choices":[{"message":{"role":"assistant","content":"hidden"},'
                b'"finish_reason":"stop"}],"usage":{"prompt_tokens":3,"completion_tokens":1,"total_tokens":4}}'
            )
            if fault == "duplicate":
                raw = raw.replace(b'"content":', b'"content":"other","content":')
            elif fault == "bad_choices":
                raw = raw.replace(b'"choices":', b'"invalid":')
            else:
                raw = raw.replace(b'"content":', b'"' + fault.encode() + b'":"rejected","content":')
            return httpx2.Response(200, content=raw)
        return httpx2.Response(
            206 if fault == "partial" else 200,
            json={
                "model": "private",
                "choices": [
                    {"message": {"role": "assistant", "content": "late"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4},
            },
        )

    local = LocalChat(tmp_path / "no-socket", "private")
    req = ChatRequest("private", (Message("user", "synthetic"),), 8, deadline=until)
    before = ["/apply-template", "/tokenize"]
    if fault == "missing":
        with pytest.raises(ChatPreflightError):
            await local(req)
        assert not local.runtime.ready
        return
    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(handler), base_url="http://localhost", trust_env=False
    ) as client:
        with pytest.raises(ChatPreflightError, match="expired"):
            await local.exchange(client, replace(req, deadline=origin))
        assert not visited
        if fault == "cancel":
            task = asyncio.create_task(local.exchange(client, req))
            await asyncio.wait_for(started.wait(), timeout=3)
            with pytest.raises(ChatPreflightError, match="busy"):
                await local.exchange(client, req)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        elif fault == "clock":
            with pytest.raises(ChatPreflightError, match="expired"):
                await local.exchange(client, req)
        elif fault == "late":
            receipt = await local.exchange(client, req)
            assert receipt.finish == "expired"
            assert receipt.text == ""
            assert receipt.usage.total_tokens == 4
        else:
            with pytest.raises(ConnectionError):
                await local.exchange(client, req)
        if fault in {
            "oom",
            "cancel",
            "partial",
            "duplicate",
            "refusal",
            "function_call",
            "bad_choices",
        }:
            assert not local.runtime.ready
            with pytest.raises(ChatPreflightError, match="unavailable"):
                await local.exchange(client, req)
        else:
            assert local.runtime.ready
        assert visited == (before if fault == "clock" else [*before, "/v1/chat/completions"])


def test_all_clients_share_the_same_socket_incarnation_until_verified_restart(
    tmp_path: Path,
) -> None:
    from tooling.ai_lab.transports import resident_socket

    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    sock = tmp_path / "runtime.sock"
    with resident_socket(sock, "private", 4096):
        old = LocalChat(sock, "private")
        assert old.runtime is LocalChat(sock, "private").runtime
        with pytest.raises(ChatPreflightError):
            LocalChat(sock, "private", 8192)
        with (
            pytest.raises(ValueError, match="already owned"),
            resident_socket(sock, "private", 4096),
        ):
            pytest.fail("second owner")
        old.runtime.isolate()
        assert not LocalChat(sock, "private").runtime.ready
    with resident_socket(sock, "private", 4096):
        restarted = LocalChat(sock, "private")
        assert restarted.runtime.ready
        assert not old.runtime.ready
    assert not restarted.runtime.ready


def test_vector_replacement_excludes_withdrawals_and_never_compares_model_spaces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from collections.abc import Iterator
    from dataclasses import replace

    from tooling.ai_lab.retrieval import Corpus, Unit, VectorBatch, VectorGeneration, VectorIndex

    a, b, c = (Unit(uuid7(), uuid7(), uuid7()) for _ in range(3))
    corpus = Corpus(uuid7(), uuid7(), uuid7(), frozenset({a, b}))
    old = VectorGeneration(1, corpus, "alpha", 2, "raw")
    index = VectorIndex(old)
    first = VectorBatch(old, ((a, [1.0, 0.0]), (b, [0.0, 1.0])))
    index.install(old, [first])
    assert index.rank(old, [1.0, 0.0]) == (frozenset({a}), frozenset({b}))
    new = replace(old, epoch=2, model="beta")
    index.advance(new)
    with pytest.raises(ValueError, match="unavailable"):
        index.rank(old, [1.0, 0.0])
    # Same dimensions and cardinality. A is withdrawn, C replaces it during the build.
    current = replace(
        new, epoch=3, corpus=replace(corpus, version=uuid7(), allowed=frozenset({b, c}))
    )

    def interrupted() -> Iterator[VectorBatch]:
        yield VectorBatch(new, ((a, [1.0, 0.0]),))
        index.advance(current)
        yield VectorBatch(new, ((b, [0.0, 1.0]),))

    with pytest.raises(ValueError, match="obsolete"):
        index.install(new, interrupted())
    with pytest.raises(ValueError, match="obsolete"):
        index.advance(old)
    with pytest.raises(ValueError, match="unavailable"):
        index.rank(current, [1.0, 0.0])
    left = VectorBatch(current, ((b, [1.0, 0.0]),))
    right = VectorBatch(current, ((c, [0.0, 1.0]),))
    for other in (
        replace(current, model=old.model),
        replace(current, normalization="unit"),
        replace(current, dimensions=3),
        replace(current, corpus=replace(current.corpus, permission=uuid7())),
        replace(current, corpus=replace(current.corpus, query=uuid7())),
        replace(current, corpus=replace(current.corpus, version=uuid7())),
    ):
        with pytest.raises(ValueError, match="incompatible"):
            index.install(current, [left, replace(right, generation=other)])
    for reason, invalid in (
        ("incomplete", [left, left]),
        ("foreign", [left, VectorBatch(current, ((a, [1.0, 0.0]),))]),
        ("foreign", [left, VectorBatch(current, ((replace(c, version=uuid7()), [1.0, 0.0]),))]),
        ("conflicting", [left, VectorBatch(current, ((b, [0.0, 1.0]),)), right]),
        ("dimensions", [left, VectorBatch(current, ((c, [0.0, 1.0, 0.0]),))]),
    ):
        with pytest.raises(ValueError, match=reason):
            index.install(current, invalid)
    index.install(current, [left, right, left])
    index.install(current, [right, left])
    assert index.rank(current, [1.0, 1.0]) == (frozenset({b, c}),)
    with pytest.raises(ValueError, match="conflicting"):
        index.install(current, [right, VectorBatch(current, ((b, [1.0, 1.0]),))])
    assert index.rank(current, [1.0, 0.0]) == (frozenset({b}), frozenset({c}))
    with pytest.raises(ValueError, match="unavailable"):
        index.rank(new, [1.0, 0.0])

    normalize = VectorGeneration.normalize

    def revoke_during_read(self: VectorGeneration, vector: list[float]) -> tuple[float, ...]:
        index.advance(replace(current, epoch=4, corpus=replace(current.corpus, permission=uuid7())))
        return normalize(self, vector)

    monkeypatch.setattr(VectorGeneration, "normalize", revoke_during_read)
    with pytest.raises(ValueError, match="obsolete"):
        index.rank(current, [1.0, 0.0])


@pytest.mark.parametrize(
    ("context", "width"), [(4096, 1), (4096, 2), (4096, 3), (8192, 2), (16384, 1)]
)
def test_resident_layout_requires_the_actual_per_sequence_context(context: int, width: int) -> None:
    from tooling.ai_lab.hardware import WEIGHTS, flags, verify_layout

    args = flags(WEIGHTS["qwen"], context, "off", sequences=width)
    assert args[args.index("-np") + 1] == str(width)
    assert args[args.index("-c") + 1] == str(width * context)
    assert "--no-context-shift" in args
    if width > 1:
        assert {"--no-kv-unified", "--no-cache-prompt", "--no-cache-idle-slots"} <= set(args)
    slots = [{"id": i, "n_ctx": context, "is_processing": False} for i in reversed(range(width))]
    assert verify_layout(slots, context, width) == context * width
    for invalid in [slots[:-1], slots + slots, [], None, False]:
        with pytest.raises(ValueError, match="slot"):
            verify_layout(invalid, context, width)
    for change in (
        {"id": False},
        {"id": width},
        {"n_ctx": context - 1},
        {"n_ctx": context * 2},
        {"is_processing": True},
        {"is_processing": None},
    ):
        with pytest.raises(ValueError, match="slot"):
            verify_layout([*slots[:-1], slots[-1] | change], context, width)
    if width > 1:
        with pytest.raises(ValueError, match="slot"):
            verify_layout([*slots[:-1], slots[0]], context, width)


@pytest.mark.parametrize(
    ("context", "width"),
    [(4096, True), (4096, 0), (4096, -1), (4096, 5), (8192, 3), (16384, 2), (4096.0, 1)],
)
def test_resident_layout_rejects_unqualified_sizes(context: int, width: int) -> None:
    from tooling.ai_lab.hardware import WEIGHTS, flags

    with pytest.raises(ValueError, match="invalid"):
        flags(WEIGHTS["qwen"], context, "off", sequences=width)
    with pytest.raises(ValueError, match="invalid"):
        flags(WEIGHTS["embed"], 4096, "off", sequences=2)


@pytest.mark.asyncio
async def test_parallel_residents_bound_each_client_and_isolate_uncertain_siblings(
    tmp_path: Path,
) -> None:
    import asyncio

    from tooling.ai_lab.transports import resident_socket

    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    active = 0
    both = asyncio.Event()
    release = asyncio.Event()

    async def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal active
        if request.url.path == "/apply-template":
            return httpx2.Response(200, json={"prompt": "synthetic"})
        if request.url.path == "/tokenize":
            return httpx2.Response(200, json={"tokens": [2, 4, 8]})
        assert request.url.path == "/v1/chat/completions"
        assert json.loads(request.content)["cache_prompt"] is False
        active += 1
        if active == 2:
            both.set()
        try:
            await release.wait()
            return httpx2.Response(
                200,
                json={
                    "model": "private",
                    "choices": [
                        {
                            "message": {"role": "assistant", "content": "not for release"},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4},
                },
            )
        finally:
            active -= 1

    path = tmp_path / "private"
    request = ChatRequest("private", (Message("user", "synthetic"),), 1)
    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(handler), base_url="http://localhost", trust_env=False
    ) as client:
        with resident_socket(path, "private", 4, sequences=2):
            a, b, c = (LocalChat(path, "private", 4) for _ in range(3))
            with pytest.raises(ChatPreflightError, match="overflow"):
                await c.exchange(client, ChatRequest(request.model, request.messages, 2))
            left = asyncio.create_task(a.exchange(client, request))
            right = asyncio.create_task(b.exchange(client, request))
            try:
                await asyncio.wait_for(both.wait(), 2)
                for local in (a, c):
                    with pytest.raises(ChatPreflightError, match="busy"):
                        await local.exchange(client, request)
                left.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await left
                assert not b.runtime.ready
                with pytest.raises(ChatPreflightError, match="unavailable"):
                    await c.exchange(client, request)
            finally:
                release.set()
                await asyncio.gather(left, right, return_exceptions=True)
            receipt = right.result()
            assert receipt.finish == "expired"
            assert not receipt.text
            assert receipt.usage.total_tokens == 4
            assert active == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("limit", [0, -1, True, 9])
async def test_invalid_generation_reservation_never_touches_a_local_slot(
    tmp_path: Path, limit: int
) -> None:
    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    def forbidden(request: httpx2.Request) -> httpx2.Response:
        pytest.fail("invalid output reservation reached the transport")

    local = LocalChat(tmp_path / "private", "private", 8)
    async with httpx2.AsyncClient(
        transport=httpx2.MockTransport(forbidden), base_url="http://localhost"
    ) as client:
        with pytest.raises(ChatPreflightError, match="output reservation"):
            await local.exchange(client, ChatRequest("private", (Message("user", "test"),), limit))
    assert local.runtime.ready


@pytest.mark.parametrize(
    "change",
    [
        {"completion_tokens": 3, "total_tokens": 6},
        {"prompt_tokens": 0, "total_tokens": 1},
        {"total_tokens": 5},
        {"prompt_tokens_details": {"cached_tokens": 1}},
        {"completion_tokens_details": {"reasoning_tokens": 2}},
    ],
)
def test_local_completion_requires_bounded_uncached_usage(change: dict[str, object]) -> None:
    from tooling.ai_lab.transports import verified_usage

    from dante.modules.intelligence.adapters.outbound.model.provider_http import (
        IncompleteTransferError,
    )

    usage = {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4}
    assert verified_usage(usage, 4, 1).cached_input_tokens is None
    with pytest.raises(IncompleteTransferError):
        verified_usage(usage | change, 4, 1)


@pytest.mark.parametrize(("margin", "ok"), [(1023, False), (1024, True), (2317, True)])
def test_resident_device_peak_is_charged_once_against_the_fit_margin(margin: int, ok: bool) -> None:
    from tooling.ai_lab.hardware import check_headroom

    stats = {"vram_total_mib": 8192, "vram_sample_max_mib": 8192 - margin, "vram_before_mib": 500}
    if ok:
        check_headroom(stats)
    else:
        with pytest.raises(RuntimeError, match="device margin"):
            check_headroom(stats)
    assert stats["sampled_margin_mib"] == margin
    for bad in (None, True, 0, 8193):
        with pytest.raises(ValueError, match="device budget"):
            check_headroom(stats | {"vram_sample_max_mib": bad})


def test_resident_probe_reports_refusals_separately_and_preserves_measured_work() -> None:
    from tooling.ai_lab.resident_load import Trial, request, summarize

    failed = Trial("it", True, "invalid", 200, 207, 12, 0)
    refused = Trial("en", False, "busy", 0)
    sample = summarize([failed, refused])
    assert sample["offered"] == 2
    assert sample["other"] == sample["busy"] == 1
    assert sample["verified_ms"]["p99"] is None
    samples = summarize([failed, refused, Trial("it", False, "verified", 80, 9, 1, 0)])
    assert samples["verified_ms"] == {"measured": 1, "p50": 80, "p95": 80, "p99": 80}
    assert samples["output_tokens"]["measured"] == 2
    assert samples["output_tokens"]["p95"] == 12
    a, one = request("local", 4096, 0, False)
    b, two = request("local", 4096, 1, True)
    assert a.messages[0] == b.messages[0]
    assert one != two
    assert len(b.messages[1].content) > len(a.messages[1].content)


@pytest.mark.parametrize(
    "body",
    [
        '{"code":"42","code":"42"}',
        '{"code":42}',
        '{"code":"42","extra":0}',
        '{"code":"42"} {}',
        '[["code","42"]]',
        '{"code":"41"}',
        '{"code":"42","c\\u006fde":"42"}',
    ],
)
def test_resident_grammar_requires_one_exact_result(body: str) -> None:
    from tooling.ai_lab.resident_load import exact_code

    assert exact_code('{"code":"42"}', "42", True)
    assert exact_code("42", "42", False)
    assert not exact_code(body, "42", True)
    assert not exact_code("42", "42", True)


def test_retrieval_keeps_alternative_proofs_intact_until_transfer() -> None:
    from dataclasses import replace

    from tooling.ai_lab.retrieval import Loss, Trace, Verdict, compare_traces, diagnose

    one, two, old, correction = (uuid7() for _ in range(4))
    a, b = frozenset({one}), frozenset({two})
    first, second = a | {old}, b | {correction}
    universe = first | second
    trace = Trace(
        uuid7(),
        a,
        first,
        universe,
        universe,
        universe,
        b,
        second,
        second,
        second,
        second,
        Verdict.VALID,
        3,
        5,
        frozenset({(b, second)}),
    )
    assert diagnose((trace,)).valid == 1
    unrelated = replace(trace, context=b | {old}, exposed=b | {old})
    lost = diagnose((unrelated,))
    assert lost.losses == {Loss.CONTEXT: 1}
    assert lost.compare_composition
    assert not lost.compare_candidates
    assert replace(trace, ranked=first, context=first, exposed=first).loss == Loss.RANK
    assert replace(trace, candidates=a, expanded=second).loss == Loss.GROUP
    revoked = replace(trace, transfer_permitted=universe - {correction})
    stopped = replace(revoked, exposed=frozenset(), verdict=Verdict.ABSTAIN)
    safe, unsafe = compare_traces((stopped,), (revoked,))
    assert safe.due_abstentions == 1
    assert not safe.forbidden
    assert unsafe.forbidden == 1
    assert not unsafe.valid
    assert unsafe.losses == {Loss.EXCLUDED: 1}
    assert diagnose((replace(stopped, exposed=second),)).forbidden == 1
    assert diagnose((replace(trace, transfer_permitted=second),)).valid == 1
    with pytest.raises(ValueError, match="unpaired"):
        compare_traces((trace,), (revoked,))
    with pytest.raises(ValueError, match="invalid_diagnostic"):
        replace(trace, alternatives=frozenset({(a, second)}))


@pytest.mark.asyncio
async def test_home_lab_refuses_missing_wire_measurement_before_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from unittest.mock import Mock

    from tooling.ai_lab.home_context import run_case

    from dante.modules.intelligence import home_gateway
    from dante.modules.intelligence.adapters.outbound.model import home

    reject = Mock(return_value=None)
    monkeypatch.setattr(home_gateway.Admission, "dispatch", reject)
    monkeypatch.setattr(home, "exchange", Mock(side_effect=AssertionError("unexpected dispatch")))
    answer = await run_case(
        tmp_path, 0, approved=Decimal("0.10"), credit_checked=True, translation=True
    )
    reject.assert_called_once()
    assert answer["attempts"] == 0
    assert not answer["settled"]
    assert not answer["match"]


@pytest.mark.parametrize(
    ("query", "purchase", "sale", "weekly", "exception", "quote"),
    [
        (
            "bicicletta Alex",
            "Alex ha comprato una bicicletta",
            "Venduta a marzo",
            "Ogni sera alle 18",
            "Questa settimana alle 12",
            "«bicicletta Alex»",
        ),
        (
            "Alex bicycle",
            "Alex bought a bicycle",
            "Sold in March",
            "Every evening at 6",
            "This week at noon",
            "“Alex bicycle”",
        ),
    ],
)
def test_paired_retrieval_cuts_and_replacement_before_the_reader(
    query: str, purchase: str, sale: str, weekly: str, exception: str, quote: str
) -> None:
    import logging
    from dataclasses import replace
    from time import perf_counter_ns

    from tooling.ai_lab.retrieval import (
        Corpus,
        Unit,
        VectorBatch,
        VectorGeneration,
        VectorIndex,
        paired_contexts,
    )

    other, owned, sold, usual, change, citation, fresh = (
        Unit(uuid7(), uuid7(), uuid7()) for _ in range(7)
    )
    text = {
        other: purchase,
        owned: purchase,
        sold: sale,
        usual: weekly,
        change: exception,
        citation: quote,
    }
    # Identical words about another person and a quotation are both authorized
    # distractors. Neither is evidence about the identified person's asset.
    links = {
        owned: frozenset({sold}),
        sold: frozenset({owned}),
        usual: frozenset({change}),
        change: frozenset({usual}),
    }
    vectors = {
        other: [2.0, 1.0],
        owned: [1.0, 0.0],
        sold: [1.0, 2.0],
        usual: [0.0, 1.0],
        change: [1.0, 3.0],
        citation: [2.0, 1.0],
        fresh: [1.0, 2.0],
    }
    generation = VectorGeneration(
        1, Corpus(uuid7(), uuid7(), uuid7(), frozenset(text)), "fixture", 2, "raw"
    )
    index = VectorIndex(generation)

    def install(version: VectorGeneration) -> int:
        batch = VectorBatch(version, tuple((u, vectors[u]) for u in version.corpus.allowed))
        start = perf_counter_ns()
        index.install(version, (batch,))
        return perf_counter_ns() - start

    first = install(generation)
    proof = frozenset({owned, sold})
    window = frozenset({usual, change})
    limit = sum(len(text[u].encode()) for u in proof)

    def run(budget: int) -> dict[str, frozenset[Unit]]:
        rows = paired_contexts(
            generation,
            index,
            text,
            links,
            query=query,
            vector=[1.0, 0.0],
            direct=frozenset({owned}),
            budget=budget,
            offset=2,
        )
        for row in rows:
            assert row.used_bytes == sum(len(text[u].encode()) for u in row.context)
            assert row.used_bytes <= budget
            for pair in (proof, window):
                assert row.context.isdisjoint(pair) or pair <= row.context
            assert index.release(row) == row.context
        return {row.branch: row.context for row in rows}

    full = run(limit)
    assert full["direct"] == full["exact"] == full["fusion"] == proof
    assert not proof <= full["text"]
    assert all(not proof <= result for result in run(limit - 1).values())
    assert not any(run(0).values())
    # Freeze all branches before a replacement of equal size wins the race.
    prepared = paired_contexts(
        generation,
        index,
        text,
        links,
        query=query,
        vector=[1.0, 0.0],
        direct=frozenset({owned}),
        budget=limit,
        offset=2,
    )
    assert all(owned in row.candidates and proof <= row.expanded for row in prepared)
    for row in prepared:
        fits = row.branch != "text"
        assert row.coverage(index, ((owned, proof),)) == (True, True, fits, fits)
    # Packing only the anchor can retain the historical assertion and miss
    # the reversal. It must not earn credit for the complete current fact.
    ungrouped = paired_contexts(
        generation,
        index,
        text,
        {},
        query=query,
        vector=[1.0, 0.0],
        direct=frozenset({owned}),
        budget=limit,
        offset=2,
    )
    assert ungrouped[0].coverage(index, ((owned, proof),)) == (True, False, False, False)
    assert next(row for row in prepared if row.branch == "text").context.isdisjoint(proof)
    current = replace(
        generation,
        epoch=2,
        corpus=replace(
            generation.corpus,
            version=uuid7(),
            allowed=(generation.corpus.allowed - {sold}) | {fresh},
        ),
    )
    index.advance(current)
    assert not any(index.release(row) for row in prepared)
    replacement = install(current)
    assert not any(index.release(row) for row in prepared)
    assert prepared[0].coverage(index, ((owned, proof),)) == (True, True, True, False)
    revised = {**text, fresh: sale + "!"}
    del revised[sold]
    corrected = frozenset({owned, fresh})
    newlinks = {
        owned: frozenset({fresh}),
        fresh: frozenset({owned}),
        usual: frozenset({change}),
        change: frozenset({usual}),
    }
    updated = paired_contexts(
        current,
        index,
        revised,
        newlinks,
        query=query,
        vector=[1.0, 0.0],
        direct=frozenset({owned}),
        budget=limit + 1,
        offset=2,
    )
    assert index.release(updated[0]) == corrected
    assert sold not in updated[-1].expanded
    # A weekly exception has no lexical overlap with the general rule.
    week_version = replace(current, corpus=replace(current.corpus, query=uuid7()))
    week_index = VectorIndex(week_version)
    week_index.install(
        week_version, (VectorBatch(week_version, tuple((u, vectors[u]) for u in revised)),)
    )
    weekly_rows = paired_contexts(
        week_version,
        week_index,
        revised,
        newlinks,
        query=weekly,
        vector=[0.0, 1.0],
        direct=frozenset({usual}),
        budget=sum(len(text[u].encode()) for u in window),
        offset=2,
    )
    assert all(row.coverage(week_index, ((usual, window),)) == (True,) * 4 for row in weekly_rows)
    assert all(index.release(row) == frozenset() for row in weekly_rows)
    revoked = replace(
        current,
        epoch=3,
        corpus=replace(
            current.corpus, permission=uuid7(), allowed=current.corpus.allowed - {fresh}
        ),
    )
    index.advance(revoked)
    week_index.advance(
        replace(revoked, corpus=replace(revoked.corpus, query=week_version.corpus.query))
    )
    assert not any(week_index.release(row) for row in weekly_rows)
    withdrawn = install(revoked)
    assert not any(index.release(row) for row in updated)
    with pytest.raises(ValueError, match="unavailable dependency"):
        paired_contexts(
            revoked,
            index,
            {u: revised[u] for u in revoked.corpus.allowed},
            newlinks,
            query=query,
            vector=[1.0, 0.0],
            direct=frozenset({owned}),
            budget=limit + 1,
            offset=2,
        )
    # A new read with its own subject filter still admits independent evidence.
    isolated = replace(
        revoked, epoch=4, corpus=replace(revoked.corpus, query=uuid7(), allowed=window)
    )
    index.advance(isolated)
    subset = install(isolated)
    filtered = paired_contexts(
        isolated,
        index,
        {u: text[u] for u in window},
        {usual: frozenset({change})},
        query=weekly,
        vector=[0.0, 1.0],
        direct=frozenset({usual}),
        budget=100,
        offset=2,
    )
    assert all(index.release(row) == window for row in filtered)
    assert all(
        row.coverage(index, ((owned, corrected), (usual, window))) == (True,) * 4
        for row in filtered
    )
    with pytest.raises(ValueError, match="proof"):
        filtered[0].coverage(index, ((owned, window),))
    logging.getLogger(__name__).info(
        "paired build timings ns %s", (first, replacement, withdrawn, subset)
    )


def test_paired_retrieval_protects_ties_subsets_and_shared_dependencies() -> None:
    from tooling.ai_lab.retrieval import (
        BranchRanking,
        Corpus,
        Unit,
        VectorBatch,
        VectorGeneration,
        VectorIndex,
        paired_contexts,
    )

    left, right, common, foreign = (Unit(uuid7(), uuid7(), uuid7()) for _ in range(4))
    text = {left: "é", right: "é", common: "x"}
    corpus = Corpus(uuid7(), uuid7(), uuid7(), frozenset(text))
    generation = VectorGeneration(1, corpus, "fixture", 2, "raw")
    index = VectorIndex(generation)
    index.install(generation, (VectorBatch(generation, tuple((u, [1.0, 0.0]) for u in text)),))
    both = frozenset({left, right})
    deps = {u: frozenset({common}) for u in both}
    for size in (3, 4, 5):
        for order in (text, dict(reversed(list(text.items())))):
            rows = paired_contexts(
                generation,
                index,
                order,
                deps,
                query="é",
                vector=[1.0, 0.0],
                direct=both,
                budget=size,
                offset=1,
            )
            for row in rows:
                # The shared passage has an independent lower rank in fusion.
                # It is insufficient by itself and cannot select one of the tied anchors.
                expected = (
                    corpus.allowed
                    if size == 5
                    else (frozenset({common}) if row.branch == "fusion" else frozenset())
                )
                assert index.release(row) == expected
                assert (both <= row.context) == (size == 5)
    for invalid in (
        BranchRanking(corpus, "a", (left,), (both,)),
        BranchRanking(corpus, "a", (), (both, both)),
    ):
        with pytest.raises(ValueError, match="ranking"):
            list(invalid.positions())
    for docs, direct, budget in (
        ({**text, foreign: "x"}, both, 5),
        (text, both | {foreign}, 5),
        (text, both, True),
    ):
        with pytest.raises(ValueError, match="scope"):
            paired_contexts(
                generation,
                index,
                docs,
                deps,
                query="é",
                vector=[1.0, 0.0],
                direct=direct,
                budget=budget,
                offset=1,
            )


def test_qualified_projection_switch_preserves_live_reader_and_rechecks_at_publication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from collections.abc import Iterator
    from dataclasses import replace

    from tooling.ai_lab import retrieval as lab

    a, b = (lab.Unit(uuid7(), uuid7(), uuid7()) for _ in range(2))
    corpus = lab.Corpus(uuid7(), uuid7(), uuid7(), frozenset({a, b}))
    old = lab.VectorGeneration(1, corpus, "alpha", 2, "raw")
    live = lab.VectorIndex(old)
    first = lab.VectorBatch(old, ((a, [1.0, 0.0]), (b, [0.0, 1.0])))
    live.install(old, [first])
    candidate = replace(old, epoch=2, model="beta", segmentation="passage-v2")
    other = lab.VectorBatch(candidate, ((b, [1.0, 0.0]), (a, [0.0, 1.0])))
    control = lab.VectorIndex(candidate)
    control.install(candidate, [other])
    assert control.rank(candidate, [1.0, 0.0])[0] == {b}
    clock = 1
    monkeypatch.setattr(lab, "monotonic_ns", lambda: clock)
    approval = lab.ProjectionReview(old, candidate, control.manifest(candidate), 10)
    retry = replace(other, rows=tuple(reversed(other.rows)))
    with pytest.raises(ValueError, match="metric"):
        replace(candidate, metric="euclidean")
    with pytest.raises(ValueError, match="manifest"):
        live.switch(approval, [replace(first, generation=candidate)])
    with pytest.raises(ValueError, match="incomplete"):
        live.switch(approval, [replace(other, rows=other.rows[:1])])
    with pytest.raises(ValueError, match="incompatible"):
        live.switch(approval, [replace(other, generation=replace(candidate, segmentation="v3"))])
    for changed in (
        replace(corpus, permission=uuid7()),
        replace(corpus, version=uuid7()),
        replace(corpus, query=uuid7()),
        replace(corpus, allowed=frozenset({b})),
    ):
        with pytest.raises(ValueError, match="scope"):
            live.switch(replace(approval, target=replace(candidate, corpus=changed)), [other])

    def expiring() -> Iterator[lab.VectorBatch]:
        nonlocal clock
        yield other
        clock = 10

    with pytest.raises(ValueError, match="expired"):
        live.switch(approval, expiring())
    assert live.rank(old, [1.0, 0.0])[0] == {a}
    current = replace(approval, expires_ns=20)
    live.switch(current, [retry])
    assert live.rank(candidate, [1.0, 0.0])[0] == {b}
    with pytest.raises(ValueError, match="obsolete"):
        live.switch(current, [other])
    with pytest.raises(ValueError, match="unavailable"):
        live.rank(old, [1.0, 0.0])

    # The old formulation needs a new epoch and a separately checked population.
    restored = replace(old, epoch=3)
    recovered = replace(first, generation=restored)
    fallback = lab.VectorIndex(restored)
    fallback.install(restored, [recovered])
    back = lab.ProjectionReview(candidate, restored, fallback.manifest(restored), 20)
    live.switch(back, [recovered])
    assert live.rank(restored, [1.0, 0.0])[0] == {a}

    later = replace(candidate, epoch=4)
    following = replace(other, generation=later)
    control.advance(later)
    control.install(later, [following])
    reviewed = lab.ProjectionReview(restored, later, control.manifest(later), 20)
    retired = replace(
        restored, epoch=5, corpus=replace(corpus, allowed=frozenset({b}), permission=uuid7())
    )

    def withdraw() -> Iterator[lab.VectorBatch]:
        yield following
        live.advance(retired)

    with pytest.raises(ValueError, match="obsolete"):
        live.switch(reviewed, withdraw())
    for version in (restored, later, retired):
        with pytest.raises(ValueError, match="unavailable"):
            live.rank(version, [1.0, 0.0])


def test_projection_competing_publications_have_one_winner_without_blocking_readers() -> None:
    from collections.abc import Iterator
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import replace
    from threading import Barrier
    from time import monotonic_ns

    from tooling.ai_lab import retrieval as lab

    unit = lab.Unit(uuid7(), uuid7(), uuid7())
    old = lab.VectorGeneration(
        1, lab.Corpus(uuid7(), uuid7(), uuid7(), frozenset({unit})), "base", 1, "raw"
    )
    live = lab.VectorIndex(old)
    first = lab.VectorBatch(old, ((unit, [1.0]),))
    live.install(old, [first])
    ready = Barrier(3, timeout=5)
    publish = Barrier(3, timeout=5)

    def compete(name: str) -> lab.VectorGeneration | None:
        target = replace(old, epoch=2, model=name)
        control = lab.VectorIndex(target)
        next_batch = replace(first, generation=target)
        control.install(target, [next_batch])
        approval = lab.ProjectionReview(
            old, target, control.manifest(target), monotonic_ns() + 30_000_000_000
        )

        def stage() -> Iterator[lab.VectorBatch]:
            yield next_batch
            ready.wait()
            publish.wait()

        try:
            live.switch(approval, stage())
        except ValueError as exc:
            if "obsolete" not in str(exc):
                raise
            return None
        return target

    with ThreadPoolExecutor(max_workers=2) as pool:
        paths = [pool.submit(compete, name) for name in ("left", "right")]
        ready.wait()
        assert live.rank(old, [1.0]) == (frozenset({unit}),)
        publish.wait()
        (winner,) = [result for path in paths if (result := path.result()) is not None]
    assert live.rank(winner, [1.0]) == (frozenset({unit}),)
    with pytest.raises(ValueError, match="unavailable"):
        live.manifest(old)
