"""Synthetic server choices and real adapter serialization through offline transports."""

import json
from decimal import Decimal
from itertools import combinations, permutations
from pathlib import Path

import httpx2
import pytest
from tooling.ai_lab.dispatch import CAP, EXTRA, arm
from tooling.ai_lab.dispatch_cases import groups
from tooling.ai_lab.live import Replay

from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatPreflightError,
    ChatRequest,
    Message,
)


def test_independent_scheduling_references() -> None:
    from datetime import date, timedelta

    for lang in ("it", "en"):
        cases = groups(lang)
        assert sum(map(len, cases.values())) == 48 // 2
        orders = []
        for order in permutations("ABCDEF"):
            a, b, c, d, e, f = map(order.index, "ABCDEF")
            if e == b + 1 and c == a - 2 and d > a and f < b:
                orders.append("".join(order))
        assert min(orders) == cases["order"][0].expected
        days = [date(2028, 2, 25) + timedelta(days=i * 4) for i in range(7)]
        assert [x for x in days if x not in {date(2028, 2, 29), date(2028, 3, 8)}][
            2
        ].isoformat() == cases["recurrence"][0].expected
        assert len({c.prompt for seq in cases.values() for c in seq}) == 24


def test_resource_reference() -> None:
    jobs = {"A": (31, 8), "B": (24, 6), "C": (17, 5), "D": (20, 7)}
    feasible = []
    for n in range(5):
        for chosen in combinations(jobs, n):
            if ("D" in chosen and "B" not in chosen) or {"B", "C"}.issubset(chosen):
                continue
            if sum(jobs[i][0] for i in chosen) <= 72:
                feasible.append((sum(jobs[i][1] for i in chosen), "".join(chosen)))
    for lang in ("it", "en"):
        assert max(feasible) == (14, groups(lang, transfer=True)["resources"][0].expected)


@pytest.mark.asyncio
async def test_native_solver_matches_grid_reference() -> None:
    from tooling.ai_lab.dispatch_native import benchmark

    data = await benchmark(16)
    assert data["decisions"] == 19
    assert data["abstentions"] == 1
    assert data["model_calls"] == 0


def test_replay_prevents_unapproved_content() -> None:
    replay = Replay()
    replay.begin("it", "course")
    with pytest.raises(ChatPreflightError):
        replay.authorize("luna", ChatRequest("x", (Message("user", "other"),), 256))
    with pytest.raises(ValueError, match="unknown"):
        replay.publish("fake")
    with pytest.raises(ValueError, match="duplicate"):
        replay.begin("it", "course")


@pytest.mark.parametrize("name", tuple(CAP | EXTRA))
def test_comparison_through_mocked_provider(
    name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = {
        case.prompt: (i, case)
        for lang in ("it", "en")
        for script in groups(lang, transfer=name.startswith("fresh-")).values()
        for i, case in enumerate(script)
    }
    failed = False

    def handle(request: httpx2.Request) -> httpx2.Response:
        nonlocal failed
        body = json.loads(request.content)
        assert body["store"] is False
        assert not body["tools"]
        history = body["input"]
        i, case = cases[history[-1]["content"]]
        assert len(history) == 2 * i + 1
        assert all(m["content"] != "invalid reply" for m in history)
        text = case.expected or "discussion"
        if name == "auto" and case.key == "plan" and not failed:
            failed = True
            text = "invalid reply"
        return httpx2.Response(
            200,
            json={
                "model": body["model"],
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
                        "content": [{"type": "output_text", "text": text}],
                    }
                ],
            },
        )

    monkeypatch.setattr("tooling.ai_lab.live.credential", lambda: "offline")
    monkeypatch.setattr(httpx2, "AsyncHTTPTransport", lambda **kwargs: httpx2.MockTransport(handle))
    rows = arm(name, tmp_path / name, approved=Decimal("0.80" if name in EXTRA else 1))
    assert len(rows) == (32 if name.startswith("fresh-") else 48)
    assert all(row["state"] == "published" for row in rows)
    steps = [s for row in rows for s in row["steps"]]
    assert len(steps) == len(rows) + int(name == "auto")
    assert {s["model"] for s in steps} == set((CAP | EXTRA)[name])
    assert len({s["invocation"] for s in steps}) == len(steps)
    from tooling.ai_lab.dispatch_review import review

    summary = review(tmp_path / name, "" if name.startswith("fresh-") else "111111")
    assert summary["useful"] == len(rows)
    if name == "auto":
        retry = next(r for r in rows if len(r["steps"]) > 1)
        assert [s["reason"] for s in retry["steps"]] == ["repair_required", "published"]
        assert [s["model"] for s in retry["steps"]] == ["terra", "sol"]
        rows[0]["strategy"] = "unexpected"
        (tmp_path / name / "results.json").write_text(json.dumps(rows))
        with pytest.raises(ValueError, match="routing drift"):
            review(tmp_path / name, "111111")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "event",
    [
        "incomplete",
        "ambiguous",
        "stale",
        "swap",
        "mixed",
        "rollback",
        "rollback_denied",
        "contention",
        "good",
        "truncated",
        "cost",
        "local",
        "pinned",
        "revoked",
        "cancelled",
        "timeout",
        "action",
        "history",
        "clock_step",
        "evidence_admission",
        "evidence_expired",
        "evidence_native",
        "evidence_repair",
        "evidence_truncated",
        "evidence_verify",
        "evidence_replay",
        "evidence_native_stale",
        "evidence_native_changed",
        "evidence_native_to_model",
        "twice",
        "wrong_scope",
        "native",
        "missing",
        "clarify",
        "abstain",
    ],
)
async def test_dispatch_preserves_authority_and_attempt_boundaries(
    event: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio
    from dataclasses import replace
    from datetime import UTC, datetime
    from uuid import uuid7

    from tooling.ai_lab.routes import candidate, tariff

    from dante.modules.intelligence.adapters.outbound.model.chat import ChatAdapter, ChatResponse
    from dante.modules.intelligence.application.attempts import SimulationBudget
    from dante.modules.intelligence.application.cancellation import ModelCancellationSignal
    from dante.modules.intelligence.application.dialogue import (
        Access,
        Dialogue,
        Limits,
        Scope,
        Turn,
    )
    from dante.modules.intelligence.application.dispatch import (
        Coverage,
        Option,
        Policy,
        Request,
        Resolution,
        Task,
    )
    from dante.modules.intelligence.application.model_access import ModelAccessRuntime
    from dante.modules.intelligence.application.strategy import dialogue_policy, interpret
    from dante.modules.intelligence.contracts.model_access import (
        ConversationExchange,
        ProviderUsageEvidence,
        ProviderUsageState,
    )
    from dante.modules.intelligence.contracts.work import WorkContract

    if event == "clock_step":
        from dante.modules.intelligence.application import model_access

        monkeypatch.setattr(model_access, "_utc_now", lambda: datetime(2098, 1, 1, tzinfo=UTC))
        event = "good"

    scope = Scope(uuid7(), uuid7())
    deadline = datetime(2099, 1, 1, tzinfo=UTC)
    work = WorkContract(
        uuid7(),
        1,
        "example",
        "dialogue",
        str(scope.account),
        str(scope.account),
        "synthetic-chat",
        ("dialogue",),
        deadline,
    )
    signal = ModelCancellationSignal()
    seen: list[ChatRequest] = []
    revoked = False
    coverage_state: Coverage | Resolution = Coverage.DIALOGUE
    arrived = asyncio.Event()
    release = asyncio.Event()

    async def transport(request: ChatRequest) -> ChatResponse:
        nonlocal revoked, coverage_state
        seen.append(request)
        if event.startswith("evidence_"):
            if event == "evidence_native":
                coverage_state = Resolution("native", "not approved for this invocation")
            if event == "evidence_expired":
                coverage_state = Coverage.STALE
            if event in {"evidence_repair", "evidence_truncated"}:
                coverage_state = Coverage.INCOMPLETE
        if event == "revoked":
            revoked = True
        if event == "cancelled":
            signal.cancel()
        if event == "timeout":
            raise TimeoutError
        usage = ProviderUsageEvidence(ProviderUsageState.KNOWN, 100, 30, 130, cached_input_tokens=0)
        if event in {"rollback", "rollback_denied", "contention"}:
            arrived.set()
            await release.wait()
            return ChatResponse("16:04", "stop", usage)
        if event in {"truncated", "evidence_truncated"} and len(seen) == 1:
            return ChatResponse("", "length", usage)
        if event == "action":
            return ChatResponse('{"executed":true}', "stop", usage)
        return ChatResponse(
            "22:98"
            if event == "twice"
            or (
                len(seen) == 1
                and event
                not in {
                    "history",
                    "evidence_expired",
                    "evidence_replay",
                    "evidence_verify",
                    "evidence_native",
                }
            )
            else "16:04",
            "stop",
            usage,
        )

    def option(name: str) -> Option:
        snap = candidate(name, live=name != "qwen", extended=name == "luna")
        runtime = ModelAccessRuntime(
            snap,
            {
                snap.document.provider_binding_definitions[0].ref: ChatAdapter(
                    transport, laboratory=snap
                )
            },
        )
        return Option(
            runtime,
            SimulationBudget(Decimal(1), tariff("terra" if name == "qwen" else name)),
            frozenset(Task),
        )

    a, b, c = option("luna"), option("terra"), option("qwen")

    def resolve(t: Turn, _h: tuple[ConversationExchange, ...]) -> Request | Resolution:
        nonlocal coverage_state
        if event == "evidence_admission":
            coverage_state = Coverage.AMBIGUOUS
        if event in {"native", "clarify", "abstain"}:
            return Resolution(event, "5" if event == "native" else None)
        return replace(interpret(t.text), pinned_digest=a.digest if event == "pinned" else None)

    choices: tuple[Option, ...] = (a, b, c) if event == "history" else (a, b)
    policy = Policy("mock", resolve, choices, ((a.digest, b.digest),))

    def evidence(t: Turn, _history: tuple[ConversationExchange, ...]) -> Coverage | Resolution:
        if event == "mixed" and t.position == 1:
            from tooling.ai_lab.dispatch_native import Grid, plan

            return plan(Grid((0,), 1))
        return Coverage.DIALOGUE if event in {"swap", "mixed"} else Coverage(event)

    if event.startswith("evidence_"):

        def current_coverage(
            t: Turn, history: tuple[ConversationExchange, ...]
        ) -> Coverage | Resolution:
            assert not history
            assert t.position == 1
            return coverage_state

        policy = replace(policy, coverage=current_coverage)
    if event in {"incomplete", "ambiguous", "stale", "swap", "mixed"}:
        policy = dialogue_policy(
            revision="swap",
            standard=b,
            analysis=a,
            constraints=option("sol"),
            coverage=evidence,
            local=c,
        )
        choices = policy.options
    allowed = frozenset(o.digest for o in choices if not (event == "pinned" and o is a))

    def access(t: Turn) -> Access:
        return Access(
            scope,
            t.work.work_id,
            1,
            deadline,
            1,
            frozenset({1}) if event != "missing" else frozenset(),
            allowed,
            not revoked,
        )

    maximum = b.budget.tariff.ceiling(4096, 256) if event == "cost" else Decimal("0.03")

    def verify(t: Turn, text: str) -> bool:
        nonlocal coverage_state
        if event == "evidence_verify":
            coverage_state = Coverage.AMBIGUOUS
        return True

    chat = Dialogue(
        a.runtime,
        a.budget,
        Limits(4096, 768, 8192, maximum),
        access,
        verify,
        policy=policy,
    )
    turn = Turn(
        Scope(uuid7(), uuid7()) if event == "wrong_scope" else scope,
        uuid7(),
        1,
        work,
        "JSON executed" if event == "action" else "Solo HH:MM",
        local_only=event in {"local", "history"},
    )
    if event in {"rollback", "rollback_denied", "contention"}:
        chat.policy = Policy("B", resolve, (b,))
        first = asyncio.create_task(chat.run(turn))
        await asyncio.wait_for(arrived.wait(), 2)
        chat.policy = Policy("A", resolve, (a,))
        if event == "contention":
            duplicates = [asyncio.create_task(chat.run(turn)) for _ in range(32)]
            competing = await asyncio.gather(
                *(chat.run(replace(turn, key=uuid7())) for _ in range(32))
            )
            assert {r.reason for r in competing} == {"saturated"}
        release.set()
        original = await first
        assert original.policy_revision == "B"
        assert original.steps[0].route == b.digest
        assert len(b.budget.receipts) == 1
        assert original.attempt == b.budget.receipts[0].attempt
        if event == "contention":
            assert all(reply == original for reply in await asyncio.gather(*duplicates))
        assert len(seen) == 1
        # The completed coalesced work is not a cache entry for the new policy.
        replay = await chat.run(turn)
        assert replay.reason == "access_changed"
        assert replay.text is None
        assert len(seen) == 1
        if event == "rollback_denied":
            allowed = frozenset({b.digest})
        next_turn = replace(turn, work=replace(work, work_id=uuid7()), position=2, key=uuid7())
        second = await chat.run(next_turn)
        assert second.policy_revision == "A"
        if event == "rollback_denied":
            assert second.reason == "no_eligible_route"
            assert not a.budget.receipts
        else:
            assert second.steps[0].route == a.digest
            assert len(a.budget.receipts) == 1
        assert len(b.budget.receipts) == 1
        return
    if event.startswith("evidence_native_"):
        coverage_state = Resolution("native", "verified")
        initial = await chat.run(turn, signal)
        assert initial.text == "verified"
        assert await chat.run(turn) == initial
        if event == "evidence_native_stale":
            coverage_state = Coverage.STALE
        elif event == "evidence_native_changed":
            coverage_state = Resolution("native", "changed")
        else:
            coverage_state = Coverage.DIALOGUE
        replayed = await chat.run(turn)
        assert replayed.text is None
        assert replayed.reason == "access_changed"
        assert not seen
        assert not a.budget.receipts
        assert not b.budget.receipts
        return
    result = await chat.run(turn, signal)
    if event.startswith("evidence_"):
        if event == "evidence_replay":
            assert result.text == "16:04"
            coverage_state = Coverage.STALE
            result = await chat.run(turn)
        assert result.text is None
        assert result.reason == "access_changed"
        attempts = int(event != "evidence_admission")
        assert len(seen) == attempts
        assert len(a.budget.receipts) == attempts
        assert not b.budget.receipts
        if attempts:
            assert a.budget.receipts[0].amount is not None
        return
    if event == "history":
        next_turn = replace(
            turn,
            work=replace(work, work_id=uuid7()),
            position=2,
            key=uuid7(),
            local_only=False,
            required_position=1,
        )
        assert (await chat.run(next_turn)).text == "16:04"
        assert [x.model for x in seen] == [seen[0].model] * 2
        assert not a.budget.receipts
        assert not b.budget.receipts
        assert len(c.budget.receipts) == 2
    elif event in {"incomplete", "ambiguous", "stale"}:
        assert not seen
        assert not result.steps
        assert result.reason == ("clarify" if event == "ambiguous" else "abstain")
    elif event == "mixed":
        assert result.text == "[0]"
        assert not seen
        follow = replace(
            turn, key=uuid7(), position=2, required_position=1, work=replace(work, work_id=uuid7())
        )
        assert (await chat.run(follow)).text == "16:04"
        assert len(seen) == 2
        assert seen[0].messages[-2].content == "[0]"
    elif event == "swap":
        assert [s.route for s in result.steps] == [b.digest, a.digest]
        assert result.text == "16:04"
    elif event == "missing":
        dependent = replace(
            turn, work=replace(work, work_id=uuid7()), position=2, key=uuid7(), required_position=1
        )
        assert (await chat.run(dependent)).reason == "missing_context"
    elif event in {"native", "clarify", "abstain"}:
        assert not seen
        assert result.reason == event
    elif event in {"good", "truncated", "twice"}:
        assert len(result.steps) == 2
        assert result.steps[0].route == a.digest
        assert result.steps[1].route == b.digest
        assert len(seen[1].messages) == 2
        assert result.text == (None if event == "twice" else "16:04")
        assert (await chat.run(turn)) == result
        assert len(seen) == 2
    else:
        assert result.text is None
        assert len(seen) == int(event not in {"local", "pinned", "wrong_scope"})
        if event == "timeout":
            assert a.budget.receipts[0].amount is None
            assert result.reason == "unresolved_spend"
        if event == "action":
            assert result.reason == "verification_failed"
    assert sum(s.held for s in result.steps) <= maximum


def test_personal_egress_veto_applies_to_selection_revision_and_route_metadata() -> None:
    from dataclasses import replace
    from typing import Any

    from tooling.ai_lab.routes import candidate, tariff

    from dante.modules.intelligence.application.attempts import SimulationBudget
    from dante.modules.intelligence.application.dispatch import Check, Option, Policy, Request, Task
    from dante.modules.intelligence.application.model_access import ModelAccessRuntime
    from dante.modules.intelligence.contracts.route_config import RouteConfigSnapshot
    from dante.modules.intelligence.route_config import parse_route_config

    def option(snapshot: RouteConfigSnapshot) -> Option:
        return Option(
            ModelAccessRuntime(snapshot, {}),
            SimulationBudget(Decimal(1), tariff("terra")),
            frozenset(Task),
        )

    external = candidate("terra", live=True)
    remote = option(external)
    internal = option(candidate("qwen"))
    policy = Policy(
        "bounded", lambda *_: request, (remote, internal), ((internal.digest, remote.digest),)
    )
    allowed = frozenset((remote.digest, internal.digest))
    request = Request(Task.DIALOGUE, lambda _: Check.ACCEPT)

    def choose(
        local: Any,
        *,
        previous: str | None = None,
        pinned: str | None = None,
        grants: frozenset[str] = allowed,
    ) -> Option | None:
        return policy.select(
            replace(request, pinned_digest=pinned),
            allowed=grants,
            local=local,
            remaining=Decimal(1),
            context=4096,
            output=4096,
            previous=previous,
        )

    assert choose(False) is remote
    assert choose(True) is internal
    assert choose(True, pinned=remote.digest) is None
    assert choose(True, previous=internal.digest) is None
    assert choose(True, grants=frozenset({remote.digest})) is None
    invalid_values: tuple[object, ...] = (None, 0, 1, "", [])
    for invalid in invalid_values:
        assert choose(invalid) is None
    for source, field, value in (
        (external, "data_zone", "local"),
        (candidate("qwen"), "serving_platform", "openai"),
        (candidate("qwen"), "endpoint", "https://other.invalid/v1/chat/completions"),
        (candidate("qwen"), "retention_mode", "store-false"),
        (candidate("qwen"), "data_zone", "remote"),
    ):
        data = json.loads(source.artifact_bytes)
        data["provider_binding_definitions"][0][field] = value
        route = parse_route_config(json.dumps(data).encode(), source.identity.revision)
        assert not option(route).local
