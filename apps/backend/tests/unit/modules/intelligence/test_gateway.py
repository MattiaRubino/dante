"""Home binding, cost and transport invariants. No live credentials or provider calls."""

import asyncio
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, override
from uuid import uuid7

import httpx2 as http
import pytest

from dante.modules.intelligence import home_gateway as gw
from dante.modules.intelligence.adapters.outbound.model import home, provider_http
from dante.modules.intelligence.adapters.outbound.model.chat import ChatRequest, Message
from dante.modules.intelligence.application.attempts import Tariff
from dante.modules.intelligence.application.dispatch import Task
from dante.modules.intelligence.application.interpretation_profiles import HOME_PROFILES, Profile
from dante.modules.intelligence.contracts.model_access import (
    ProviderInvocationRequest,
    ProviderUsageEvidence,
    ProviderUsageState,
)


@pytest.mark.parametrize("number", [True, 1.5, Decimal("1")])
def test_non_integer_counts_never_enter_a_tariff(number: int) -> None:
    with pytest.raises(ValueError, match="nonnegative integers"):
        ProviderUsageEvidence(ProviderUsageState.KNOWN, number, 1, 2)


def test_duplicate_wire_fields_fail_before_normalization(monkeypatch: pytest.MonkeyPatch) -> None:
    def respond(request: http.Request) -> http.Response:
        return http.Response(
            200,
            content=b'{"model":"other","model":"gpt-6-luna","service_tier":"default","status":"completed","usage":{"input_tokens":88,"input_tokens":1,"output_tokens":1,"total_tokens":2,"input_tokens_details":{"cached_tokens":0},"output_tokens_details":{"reasoning_tokens":0}},"output":[{"type":"message","role":"assistant","content":[{"type":"output_text","text":"ok"}]}]}',
        )

    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", "synthetic")), home.OUTPUT
    )
    with pytest.raises(ConnectionError):
        asyncio.run(home.dispatch(packet))


@pytest.mark.parametrize("extra", ["schema", "tool", "oversize", "orphan", "cache"])
def test_final_wire_cannot_change_after_authorization(
    monkeypatch: pytest.MonkeyPatch, extra: str
) -> None:
    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", "Quando?")), home.OUTPUT
    )
    original = home.payload(packet)
    before = home.wire_size(packet)
    assert before < home.INPUT
    altered = dict(original)
    if extra == "cache":
        altered["prompt_cache_retention"] = "24h"
    elif extra == "tool":
        altered["tools"] = [{"type": "function", "name": "read"}]
    elif extra == "orphan":
        altered["input"] = [
            {"type": "function_call_output", "call_id": "missing", "output": "09:00"}
        ]
    else:
        description = "à" * home.INPUT if extra == "oversize" else "ora"
        altered["text"] = {
            "format": {
                "type": "json_schema",
                "name": "answer",
                "strict": True,
                "schema": {"type": "object", "description": description},
            }
        }

    measured = len(json.dumps(altered, ensure_ascii=False, separators=(",", ":")).encode())
    assert (measured > home.INPUT) == (extra == "oversize")
    if extra != "orphan":
        assert measured > before

    # A second render would hide a mutation of the actual outbound body.
    bodies = iter([altered, original])
    monkeypatch.setattr(home, "payload", lambda _: next(bodies))
    monkeypatch.setattr(home, "credential", lambda: pytest.fail("unadmitted envelope"))
    monkeypatch.setattr(provider_http, "_new_client", lambda: pytest.fail("unexpected transport"))
    assert home._encoded_size(altered) == measured
    with pytest.raises(ChatPreflightError) as denied:
        asyncio.run(home.exchange(packet))
    reason = "wire_size" if extra == "oversize" else "unapproved envelope"
    assert str(denied.value.__cause__) == reason
    assert next(bodies) is original


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("profile", list(Profile))
def test_interpreter_validates_the_actual_envelope_against_approved_controls(
    monkeypatch: pytest.MonkeyPatch, language: str, profile: Profile
) -> None:
    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    route = gw.interpretation(profile, language)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", route.digest)
    packet = ChatRequest(
        route.model,
        (Message("system", route.instructions), Message("user", "à\n[activity]")),
        home.OUTPUT,
        route.digest,
    )
    original = home.payload(packet)
    home._verify_final_body(packet, original)
    schema = json.loads(json.dumps(original["text"]))
    schema["format"]["strict"] = 1
    alternate = json.loads(json.dumps(original["text"]))
    alternate["format"]["name"] = "_" * len(alternate["format"]["name"])
    monkeypatch.setattr(home, "credential", lambda: pytest.fail("unadmitted envelope"))
    monkeypatch.setattr(provider_http, "_new_client", lambda: pytest.fail("unexpected transport"))
    for change in (
        {"text": schema},
        {"text": alternate},
        {"input": [{"role": "user", "content": "à\n[activitY]"}]},
        {"instructions": "x" + route.instructions[1:]},
        {"store": 0},
        {"prompt_cache_retention": "24h"},
        {"max_output_tokens": float(home.OUTPUT)},
        {"model": "another"},
        {"truncation": "auto"},
        {"tools": [{"type": "function"}]},
        {"previous_response_id": "other"},
        {"text": None},
    ):
        altered = {**original, **change}
        with monkeypatch.context() as layer:
            layer.setattr(home, "payload", lambda _, value=altered: value)
            with pytest.raises(ChatPreflightError):
                asyncio.run(home.exchange(packet))


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("profile", [None, *Profile])
def test_transport_uses_only_frozen_bytes_after_preflight(
    profile: Profile | None, language: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    route = gw.interpretation(profile, language) if profile else gw.catalogue()[0]
    if profile:
        monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", route.digest)
    packet = ChatRequest(
        route.model,
        (Message("system", route.instructions), Message("user", '“è”\n"\\[target]')),
        home.OUTPUT,
        route.digest if profile else None,
    )
    body = home.payload(packet)
    frozen = json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    assert len(frozen) == home.wire_size(packet)
    seen = []

    def authorize() -> str:
        # The transport must not re-read mutable render state after approval.
        body["input"] = []
        body["store"] = True
        return "unused"

    def respond(request: http.Request) -> http.Response:
        seen.append(request.content)
        assert request.headers["content-type"] == "application/json"
        return http.Response(429)

    monkeypatch.setattr(home, "payload", lambda _: body)
    monkeypatch.setattr(home, "credential", authorize)
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    with pytest.raises(ChatPreflightError, match="provider rejected"):
        asyncio.run(home.exchange(packet))
    assert seen == [frozen]


def test_oversized_response_stops_at_first_excess_before_decoding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from collections.abc import AsyncIterator

    from dante.modules.intelligence.contracts.bounded_json import CEILING

    closed = []

    class Chunks(http.AsyncByteStream):
        @override
        async def __aiter__(self) -> AsyncIterator[bytes]:
            yield b" " * CEILING.size
            yield b"x"
            pytest.fail("response kept reading after the first excess byte")

        @override
        async def aclose(self) -> None:
            closed.append(True)

    def respond(request: http.Request) -> http.Response:
        return http.Response(200, stream=Chunks())

    packet = ChatRequest(
        "gpt-6-luna", (Message("system", home.SYSTEM), Message("user", "synthetic")), home.OUTPUT
    )
    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(respond))
    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(home, "decode", lambda *_: pytest.fail("oversized input entered parser"))
    with pytest.raises(ConnectionError):
        asyncio.run(home.dispatch(packet))
    assert closed == [True]


def test_exact_inclusive_usage_and_outward_reservation_rounding() -> None:
    from decimal import localcontext

    from dante.modules.intelligence.application.attempts import nano_usd

    tariff = home.rate("gpt-6.1-terra")
    with localcontext() as ctx:
        ctx.prec = 2
        amount = tariff.cost(
            ProviderUsageEvidence(
                ProviderUsageState.KNOWN, 6000, 800, 6800, 300, 4096, cache_write_tokens=1024
            )
        )
        assert amount == Decimal("0.0063648")
        assert nano_usd(amount) == 6364800
        assert nano_usd(Decimal("0.00000000100000001"), reserve=True) == 2
        with pytest.raises(ValueError, match="inexact_amount"):
            nano_usd(Decimal("0.00000000100000001"))
        for model, cost in zip(home.MODELS, [3264000, 32640000, 65280000], strict=True):
            assert nano_usd(home.rate(model).ceiling(19968, 1536), reserve=True) == cost
    assert (
        tariff.cost(
            ProviderUsageEvidence(ProviderUsageState.KNOWN, 2, 1, 3, 1, 2, cache_write_tokens=1)
        )
        is None
    )
    with pytest.raises(ValueError, match="token bounds"):
        tariff.ceiling(True, 1)


def test_profile_upgrade_cannot_expand_recipient_zone_or_permissions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    until = datetime.now(UTC) + timedelta(minutes=1)
    original = gw.mandate(uuid7(), "it", until)
    policy = gw.policy_for("sintesi", "it", False)
    high = replace(original, ceiling=10**12)
    plan = gw.select(high, policy, Task.CONSTRAINTS, "sintesi", ())
    assert plan
    assert plan.first == gw.catalogue()[-1].digest
    for scope in (
        replace(high, zones=frozenset({"local"})),
        replace(high, recipients=frozenset({"https://example.invalid"})),
        replace(high, bindings=frozenset()),
        replace(high, purpose="memory"),
        replace(high, language="fr"),
        replace(high, data_class="private_calendar"),
        replace(high, deadline=until - timedelta(hours=1)),
        replace(high, pinned=gw.catalogue()[0].digest),
        replace(high, ceiling=65279999),
    ):
        assert gw.select(scope, policy, Task.CONSTRAINTS, "sintesi", ()) is None
    assert gw.select(original, policy, Task.DIALOGUE, "\\" * 10000, ()) is None
    assert gw.select(replace(original, max_invocations=1), policy, Task.DIALOGUE, "sintesi", ())
    assert {p.model for p in gw.catalogue()} == set(home.MODELS)
    with pytest.raises(ValueError, match="unapproved role"):
        home.snapshot("astra")
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "prod")
    assert not gw.enabled()
    monkeypatch.setenv("DANTE_ENV", "uat")
    monkeypatch.delenv("DANTE_UAT_CHAT_KEY_FILE", raising=False)
    assert not gw.available()


def _review_request() -> tuple[gw.Admission, ProviderInvocationRequest]:
    until = datetime.now(UTC) + timedelta(minutes=1)
    scope = gw.mandate(uuid7(), "it", until)
    policy = gw.policy_for("test", "it", False)
    plan = gw.select(scope, policy, Task.ANALYSIS, "test", ())
    assert plan
    _, review = plan.profiles
    doc = review.route.document
    (b,) = doc.provider_binding_definitions
    (h,) = doc.harness_definitions
    req = ProviderInvocationRequest(
        uuid7(),
        uuid7(),
        scope.work,
        scope.revision,
        b.ref,
        "general_reasoning",
        b.model,
        h.ref,
        "dialogue",
        "test",
        until,
        h.max_output_tokens,
        review.route.identity,
        rendered_instructions=home.SYSTEM,
        reasoning_level=h.reasoning_level.value,
        feature_modes=h.feature_modes,
        security_basis_refs=("basis:synthetic",),
        provider_endpoint=b.endpoint,
        provider_api_revision=b.api_revision,
        provider_service_tier=b.service_tier,
    )
    return plan, req


def test_bound_attempt_must_still_match_frozen_manifest_and_revision_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan, req = _review_request()
    primary, review = plan.profiles
    scope = plan.scope
    until = req.deadline
    approved = plan.dispatch(req, previous=primary.digest, spent=34720000)
    assert approved is not None
    assert approved.profile == review
    assert approved.wire_bytes == gw.route_size(
        review.model, req.rendered_input, req.history, destination=review
    )
    assert plan.dispatch(req, previous=primary.digest, spent=34720001) is None
    restricted = replace(scope, requires_verified_cache=True)
    assert not review.matches(req, restricted, datetime.now(UTC))
    assert replace(plan, scope=restricted).dispatch(req, previous=primary.digest, spent=0) is None
    assert plan.dispatch(req, previous=primary.digest, spent=35000000) is None
    assert plan.dispatch(req, previous=None, spent=0) is None
    assert plan.dispatch(req, previous=review.digest, spent=0) is None
    for changed in (
        replace(req, provider_endpoint="https://example.invalid"),
        replace(req, provider_model="other"),
        replace(req, work_revision=2),
        replace(req, provider_service_tier="priority"),
        replace(req, rendered_instructions="substitute"),
        replace(req, deadline=until + timedelta(seconds=1)),
        replace(req, feature_modes=("streaming:on",)),
    ):
        assert plan.dispatch(changed, previous=primary.digest, spent=0) is None
    initial = gw.catalogue()
    monkeypatch.setattr(
        gw, "catalogue", lambda: (*initial[:2], replace(review, validator="unknown"))
    )
    assert plan.dispatch(req, previous=primary.digest, spent=0) is None
    assert gw.select(scope, gw.policy_for("test", "it", False), Task.ANALYSIS, "test", ()) is None


@pytest.mark.parametrize(
    "kind", ["function_call", "function_call_output", "custom_tool_call", "custom_tool_call_output"]
)
@pytest.mark.parametrize("partial", [False, True])
def test_mixed_tool_output_cannot_trigger_repair(kind: str, partial: bool) -> None:
    response = home.parse_response(
        {
            "model": "gpt-6-luna",
            "service_tier": "default",
            "status": "incomplete" if partial else "completed",
            "incomplete_details": {"reason": "max_output_tokens"} if partial else None,
            "usage": {
                "input_tokens": 10,
                "output_tokens": 5,
                "total_tokens": 15,
                "input_tokens_details": {"cached_tokens": 0},
                "output_tokens_details": {"reasoning_tokens": 2},
            },
            "output": [
                {"type": kind},
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [{"type": "output_text", "text": "ok"}],
                },
            ],
        },
        "gpt-6-luna",
    )
    assert response.finish == "refused"
    assert not response.text
    assert response.usage.total_tokens == 15


@pytest.mark.parametrize("language", ["en", "it"])
def test_profile_terms_cannot_outlive_a_changed_price_or_context(
    monkeypatch: pytest.MonkeyPatch,
    language: str,
) -> None:
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    profiles = tuple((kind, gw.interpretation(kind, language)) for kind in HOME_PROFILES)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", ",".join(p.digest for _, p in profiles))
    scope = gw.mandate(uuid7(), language, datetime.now(UTC) + timedelta(minutes=1))
    policy = gw.policy_for("?", language, False)
    plan = gw.select(scope, policy, Task.DIALOGUE, "?", ())
    assert plan
    assert all(gw.qualified(kind, language) == p for kind, p in profiles)
    assert plan.resolve(plan.first)
    rate = home.rate
    for field in (
        "version",
        "cached_usd",
        "write_usd",
        "input_usd",
        "output_usd",
        "INPUT",
        "OUTPUT",
    ):
        with monkeypatch.context() as layer:
            if field in {"INPUT", "OUTPUT"}:
                layer.setattr(home, field, getattr(home, field) + 1)
            else:

                def changed(model: str, name: str = field) -> Tariff:
                    original = rate(model)
                    value = getattr(original, name)
                    return replace(
                        original,
                        **{
                            name: value + "-changed"
                            if name == "version"
                            else value + Decimal("0.000001")
                        },
                    )

                layer.setattr(home, "rate", changed)
            assert all(gw.qualified(kind, language) is None for kind, _ in profiles), field
            assert plan.resolve(plan.first) is None, field
            assert gw.select(scope, policy, Task.DIALOGUE, "?", ()) is None, field
            for _, p in profiles:
                # The original receipt stays interpretable without a new dispatch.
                historical = gw.historical_profile(p.policy, p.digest, p.model, p.tariff.version)
                assert historical
                assert historical.tariff == p.tariff


@pytest.mark.parametrize("language", ["it", "en"])
def test_storage_disabled_never_proves_provider_cache_policy(
    monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    profiles = tuple(gw.interpretation(kind, language) for kind in HOME_PROFILES)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", ",".join(p.digest for p in profiles))
    for destination in (None, *profiles):
        scope = gw.mandate(uuid7(), language, datetime.now(UTC) + timedelta(minutes=1), destination)
        if destination:
            scope = replace(scope, pinned=destination.digest)
        policy = gw.policy_for(
            "?", language, False, extracting=destination is not None, destination=destination
        )
        task = Task.EXTRACTION if destination else Task.DIALOGUE
        admission = gw.select(scope, policy, task, "?", ())
        assert admission
        restricted = replace(scope, requires_verified_cache=True)
        assert not gw.select(restricted, policy, task, "?", ())
        assert replace(admission, scope=restricted).resolve(admission.first) is None
        for manifest in admission.profiles:
            assert manifest.allows_retention(scope)
            assert not manifest.allows_retention(restricted)
            assert not replace(manifest, data_class="uncatalogued").allows_retention(
                replace(scope, data_class="uncatalogued")
            )


@pytest.mark.parametrize("language", ["it", "en"])
def test_profile_change_is_vetoed_by_any_lost_obligation_even_when_cheaper(
    language: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Evaluation,
        Mandate,
        Manifest,
        Observation,
        ProfileReview,
    )

    scope = gw.mandate(uuid7(), language, datetime.now(UTC) + timedelta(minutes=1))
    policy = gw.policy_for("?", language, False)
    cheap, prior, _ = gw.catalogue()
    # Correlated translations cannot substitute for an unobserved subset.
    cases = tuple(
        ControlCase(scenario, lang, obligation)
        for scenario in (uuid7(), uuid7())
        for obligation in (uuid7(), uuid7())
        for lang in ("it", "en")
    )
    reference = Evaluation(prior, tuple(Observation(c, 50, True) for c in cases), True)
    observations = tuple(Observation(c, 5, True) for c in reversed(cases))
    proposed = Evaluation(cheap, observations, True)
    review = ProfileReview(Task.DIALOGUE, frozenset(cases), reference, proposed)

    def evaluate(
        current: ProfileReview, grant: Mandate = scope, *, rollback: bool = False
    ) -> Manifest | None:
        return gw.review_selection(current, grant, policy, "?", (), rollback=rollback)

    assert evaluate(review) == cheap
    assert evaluate(review, rollback=True) == prior
    for stale in (
        replace(prior, validator="retired"),
        replace(prior, policy="retired"),
        replace(prior, instructions="Different."),
        replace(prior, tariff=replace(prior.tariff, version="retired")),
    ):
        outdated = replace(review, reference=replace(reference, profile=stale))
        assert evaluate(outdated) is None
        assert evaluate(outdated, rollback=True) is None
    assert evaluate(review, replace(scope, bindings=frozenset({cheap.digest}))) is None
    # An obsolete candidate is never needed to return to the approved reference.
    reference_only = replace(scope, bindings=frozenset({prior.digest}))
    assert evaluate(review, reference_only) is None
    assert evaluate(review, reference_only, rollback=True) == prior
    with monkeypatch.context() as layer:
        layer.setattr(
            gw, "route_size", lambda *a, **kw: pytest.fail("withdrawn reference was projected")
        )
        assert evaluate(review, replace(scope, bindings=frozenset({cheap.digest}))) is None
        assert (
            evaluate(
                replace(
                    review, reference=replace(reference, profile=replace(prior, policy="retired"))
                )
            )
            is None
        )
    original_size = gw.route_size
    with monkeypatch.context() as layer:

        def change_during_projection(*args: Any, **kwargs: Any) -> int:
            size = original_size(*args, **kwargs)
            if kwargs["destination"] == cheap:
                layer.setattr(gw, "_current_envelope", lambda: False)
            return size

        layer.setattr(gw, "route_size", change_during_projection)
        assert evaluate(review) is None
    for field in ("zones", "recipients", "bindings"):
        changes: dict[str, Any] = {field: set(getattr(scope, field))}
        with pytest.raises(ValueError, match="invalid_mandate"):
            replace(scope, **changes)
    assert sum(o.spent for o in proposed.observations) < sum(
        o.spent for o in reference.observations
    )
    for i, point in enumerate(observations):
        for replacement in (
            (),
            (observations[i - 1],),
            (replace(point, preserved=False),),
            (replace(point, spent=-1),),
        ):
            changed = observations[:i] + replacement + observations[i + 1 :]
            vetoed = replace(review, candidate=replace(proposed, observations=changed))
            assert evaluate(vetoed) is None
            assert evaluate(vetoed, rollback=True) == prior
    for changed_profile in (
        replace(cheap, validator="other"),
        replace(cheap, policy="new"),
        replace(cheap, output_profile="other"),
        replace(cheap, languages=frozenset({language})),
        replace(cheap, data_class="other"),
        replace(cheap, instructions="Different."),
    ):
        assert (
            evaluate(replace(review, candidate=replace(proposed, profile=changed_profile))) is None
        )
    blocked = replace(review, reference=replace(reference, authorized=False))
    assert evaluate(blocked, rollback=True) is None
    for narrowed in (
        replace(scope, pinned=cheap.digest),
        replace(scope, bindings=frozenset({cheap.digest})),
        replace(scope, recipients=frozenset()),
        replace(scope, ceiling=prior.maximum - 1),
        replace(scope, requires_verified_cache=True),
        replace(scope, deadline=datetime.now(UTC)),
    ):
        assert evaluate(review, narrowed, rollback=True) is None
    assert evaluate(replace(review, required=frozenset())) is None
    assert evaluate(replace(review, candidate=replace(proposed, authorized=False))) is None


@pytest.mark.parametrize("role", range(len(gw.catalogue())))
@pytest.mark.parametrize("framing", ["partial", "events", "lost_end"])
def test_object_before_transfer_end_is_never_an_attested_result(
    monkeypatch: pytest.MonkeyPatch, role: int, framing: str
) -> None:
    from collections.abc import AsyncIterator

    from dante.modules.intelligence.adapters.outbound.model.chat import ChatAdapter
    from dante.modules.intelligence.contracts.model_access import (
        ProviderAcceptanceCertainty,
        ProviderAttemptOutcome,
        ProviderInvocationRequest,
    )

    profile = gw.catalogue()[role]
    (b,) = profile.route.document.provider_binding_definitions
    (h,) = profile.route.document.harness_definitions
    req = ProviderInvocationRequest(
        uuid7(),
        uuid7(),
        uuid7(),
        1,
        b.ref,
        "general_reasoning",
        b.model,
        h.ref,
        "dialogue",
        "test",
        datetime.now(UTC) + timedelta(minutes=1),
        h.max_output_tokens,
        profile.route.identity,
        rendered_instructions=home.SYSTEM,
        reasoning_level=h.reasoning_level.value,
        feature_modes=h.feature_modes,
        security_basis_refs=("basis:synthetic",),
        provider_endpoint=b.endpoint,
        provider_api_revision=b.api_revision,
        provider_service_tier=b.service_tier,
    )
    reads = []

    class Interrupted(http.AsyncByteStream):
        @override
        async def __aiter__(self) -> AsyncIterator[bytes]:
            reads.append("frame")
            yield b'{"status":"completed","output":[{"type":"function_call","arguments":"{}"}]}'
            raise http.RemoteProtocolError("unfinished")

    def reply(request: http.Request) -> http.Response:
        reads.append("request")
        return http.Response(
            206 if framing == "partial" else 200,
            headers={
                "content-type": "text/event-stream" if framing == "events" else "application/json"
            },
            stream=Interrupted(),
        )

    async def authorize(packet: ProviderInvocationRequest) -> bool:
        return packet == req

    monkeypatch.setattr(http, "AsyncHTTPTransport", lambda **_: http.MockTransport(reply))
    monkeypatch.setattr(home, "credential", lambda: "unused")
    monkeypatch.setattr(home, "decode", lambda *_: pytest.fail("unattested response was decoded"))
    result = asyncio.run(
        ChatAdapter(home.dispatch, home_route=profile.route, authorize=authorize).invoke(req)
    )
    assert result.error_code == "incomplete_transfer"
    assert result.acceptance is ProviderAcceptanceCertainty.POSSIBLE
    assert result.outcome is ProviderAttemptOutcome.INDETERMINATE
    assert result.usage.state is ProviderUsageState.UNKNOWN
    assert result.output_text is None
    assert reads == (["request", "frame"] if framing == "lost_end" else ["request"])


@pytest.mark.parametrize("language", ["it", "en"])
def test_all_home_envelopes_use_the_same_integer_limits(
    language: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    routes = tuple(gw.interpretation(profile, language) for profile in HOME_PROFILES)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", ",".join(p.digest for p in routes))
    expected = {"luna": 3264000, "terra": 32640000, "sol": 65280000}
    assert set(home.MODELS.values()) == set(expected)
    now = datetime.now(UTC)
    for entry in (*gw.catalogue(), *routes):
        assert entry.maximum == expected[home.MODELS[entry.model]]
        history = gw.historical_profile(
            entry.policy, entry.digest, entry.model, entry.tariff.version
        )
        assert history
        assert history.maximum == entry.maximum
        assert history.tariff == entry.tariff
        assert gw.historical_profile(entry.policy, entry.digest, entry.model, "other") is None
        assert (entry.input_bytes, entry.combined_tokens) == (18432, 19968)
        scope = gw.mandate(uuid7(), language, now + timedelta(minutes=1), entry)
        for task in entry.tasks:
            for ordinal, spent, size, ok in (
                (1, scope.ceiling - entry.maximum, 18432, True),
                (1, scope.ceiling - entry.maximum + 1, 1, False),
                (1, 0, 18433, False),
                (1, False, 1, False),
                (True, 0, 1, False),
                (1, 0, True, False),
            ):
                assert (
                    entry.permits(scope, task, now, ordinal=ordinal, spent=spent, wire_bytes=size)
                    is ok
                )


@pytest.mark.parametrize("quantity", [1, -1, False, 0.0, None, "0"])
def test_unsupported_tool_metering_cannot_qualify_a_home_answer(quantity: object) -> None:
    model = next(iter(home.MODELS))
    usage: dict[str, object] = {
        "input_tokens": 10,
        "output_tokens": 5,
        "total_tokens": 15,
        "input_tokens_details": {"cached_tokens": 0},
        "output_tokens_details": {"reasoning_tokens": 0},
        "tool_use_tokens": 0,
    }
    data = {
        "model": model,
        "status": "completed",
        "service_tier": "default",
        "usage": usage,
        "output": [
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "ok"}],
            }
        ],
    }
    assert home.parse_response(data, model).finish == "stop"
    usage["tool_use_tokens"] = quantity
    with pytest.raises(ValueError, match="usage"):
        home.parse_response(data, model)


def test_retired_tariffs_survive_catalogue_rebuild_without_live_models(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Rebuild as at process startup. A retired alias need not be routable anymore.
    prior = gw._billing_profiles()
    monkeypatch.setattr(home, "MODELS", {})
    current = gw._billing_profiles()
    assert current == prior
    assert {row.maximum for key, row in current.items() if key[0] == "home-bilingual-5"} == {
        3264000,
        32640000,
        65280000,
    }


def test_attempt_budget_exact_holds_conflicts_and_checkpoint_rollback() -> None:
    from decimal import localcontext

    from dante.modules.intelligence.application.attempts import AttemptBudget, Receipt
    from dante.modules.intelligence.contracts.model_access import (
        ProviderAcceptanceCertainty as Acceptance,
    )

    plan, req = _review_request()
    primary, review = plan.profiles
    scope = plan.scope
    first = Receipt(
        uuid7(),
        uuid7(),
        scope.work,
        scope.revision,
        primary.route.identity,
        primary.model,
        primary.tariff,
        Decimal("0.03264"),
        datetime.now(UTC),
    )
    # A recovered hold elsewhere in the campaign can consume any fraction of the cap.
    with localcontext() as ctx:
        ctx.prec = 2
        for amount, reason in (("0.034720001", "budget"), ("0.03472", None)):
            prior = replace(first, reserved=Decimal(amount), amount=Decimal(amount))
            budget = AttemptBudget(Decimal("0.1"), review.tariff, recovered=(prior,))
            assert budget.admit(req, 19968, Decimal("0.1")) == reason
            if reason is None:
                assert budget.available == 0
    book = AttemptBudget(Decimal("1"), primary.tariff, recovered=(first,))
    for inputs, expected in ((37500, "0.0375"), (50000, "0.05"), (37500, "0.05")):
        usage = ProviderUsageEvidence(ProviderUsageState.KNOWN, inputs, 0, inputs)
        fact = book.reconcile(first.attempt, Acceptance.NOT_ACCEPTED, usage)
        assert fact.conflict
        assert fact.held == Decimal(expected)
    assert book.available == Decimal("0.95")
    assert (
        AttemptBudget(Decimal("1"), primary.tariff, recovered=book.receipts).available
        == book.available
    )

    def fail_checkpoint(entries: tuple[Receipt, ...]) -> None:
        if len(entries) > 1 or entries[0].amount is not None:
            raise OSError("checkpoint")

    guarded = AttemptBudget(Decimal("1"), review.tariff, checkpoint=fail_checkpoint)
    assert guarded.admit(req, 19968, Decimal("1")) is None
    original = guarded.receipts
    with pytest.raises(OSError, match="checkpoint"):
        guarded.reconcile(
            req.provider_attempt_id,
            Acceptance.ESTABLISHED,
            ProviderUsageEvidence(ProviderUsageState.KNOWN, 1, 1, 2),
        )
    assert guarded.receipts == original
    assert guarded.available == Decimal("0.93472")


@pytest.mark.parametrize("language", ["it", "en"])
def test_review_graph_is_frozen_at_selection_and_at_the_last_handoff(language: str) -> None:
    scope = gw.mandate(uuid7(), language, datetime.now(UTC) + timedelta(minutes=1))
    policy = gw.policy_for("?", language, False)
    plan = gw.select(scope, policy, Task.DIALOGUE, "?", ())
    assert plan
    a, b, c = plan.profiles
    assert plan.resolve(b.digest, previous=a.digest) == b
    for source, target in ((a, c), (b, a), (c, a), (c, b)):
        alternate = ((source.digest, target.digest),)
        assert (
            gw.select(scope, replace(policy, revisions=alternate), Task.DIALOGUE, "?", ()) is None
        )
        changed = replace(plan, revisions=alternate, first=source.digest)
        assert changed.resolve(target.digest, previous=source.digest) is None
    for stale in (
        replace(plan, scope=replace(scope, pinned=a.digest)),
        replace(plan, scope=replace(scope, max_invocations=1)),
        replace(plan, scope=replace(scope, bindings=frozenset({a.digest}))),
        replace(plan, scope=replace(scope, zones=frozenset({"local"}))),
        replace(plan, scope=replace(scope, recipients=frozenset())),
        replace(plan, scope=replace(scope, ceiling=b.maximum - 1)),
        replace(plan, scope=replace(scope, deadline=datetime.now(UTC) - timedelta(seconds=1))),
        replace(plan, profiles=(a, c, b)),
        replace(plan, revisions=(*plan.revisions, *plan.revisions)),
        replace(plan, task=Task.CONSTRAINTS),
    ):
        assert stale.resolve(b.digest, previous=a.digest) is None


def test_repeated_hour_never_extends_a_mandate_or_erases_valid_time() -> None:
    from zoneinfo import ZoneInfo

    rome = ZoneInfo("Europe/Rome")
    t = datetime(2027, 10, 31, 2, 45, tzinfo=rome, fold=0)
    later = t.replace(minute=15, fold=1)
    plan, req = _review_request()
    review = plan.profiles[-1]

    def permitted(now: datetime, end: datetime) -> bool:
        return review.permits(
            replace(plan.scope, deadline=end), plan.task, now, ordinal=2, spent=0, wire_bytes=100
        )

    assert permitted(t, later)
    assert not permitted(later, t)
    assert not permitted(t, t)
    assert not permitted(t.replace(tzinfo=None), later)
    before = t - timedelta(hours=1)
    assert not review.matches(replace(req, deadline=later), replace(plan.scope, deadline=t), before)
    assert review.matches(replace(req, deadline=t), replace(plan.scope, deadline=later), before)
    assert not review.matches(
        replace(req, work_revision=True, deadline=t), replace(plan.scope, deadline=later), before
    )


@pytest.mark.parametrize("language", ["it", "en"])
def test_profile_identity_alone_cannot_cover_altered_option_terms(
    language: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from dante.modules.intelligence.application.attempts import AttemptBudget

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    routes = tuple(gw.interpretation(profile, language) for profile in HOME_PROFILES)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", ",".join(p.digest for p in routes))
    for destination in (None, *routes):
        policy = gw.policy_for(
            "?", language, False, extracting=destination is not None, destination=destination
        )
        scope = gw.mandate(uuid7(), language, datetime.now(UTC) + timedelta(minutes=1), destination)
        if destination:
            scope = replace(scope, pinned=destination.digest)
        assert gw.select(scope, policy, Task.EXTRACTION, "?", ())
        for i, option in enumerate(policy.options):
            wrong = replace(option.budget.tariff, version="other")
            for altered in (
                replace(option, budget=AttemptBudget(option.budget.limit, wrong)),
                replace(option, tasks=frozenset({Task.ANALYSIS})),
            ):
                options = (*policy.options[:i], altered, *policy.options[i + 1 :])
                assert (
                    gw.select(scope, replace(policy, options=options), Task.EXTRACTION, "?", ())
                    is None
                )


@pytest.mark.parametrize("language", ["it", "en"])
def test_only_eligible_destinations_measure_private_input(
    language: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    routes = tuple(gw.interpretation(profile, language) for profile in HOME_PROFILES)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", ",".join(p.digest for p in routes))
    original = home.wire_size
    measured: list[str] = []

    def count(packet: ChatRequest) -> int:
        measured.append(packet.model)
        return original(packet)

    monkeypatch.setattr(home, "wire_size", count)
    text = 'λ漢字🪐\n"\\' * 40
    for target in (*gw.catalogue(), *routes):
        interpreting = target in routes
        task = Task.EXTRACTION if interpreting else Task.DIALOGUE
        policy = gw.policy_for(
            text,
            language,
            False,
            extracting=interpreting,
            destination=target if interpreting else None,
        )
        scope = replace(
            gw.mandate(
                uuid7(),
                language,
                datetime.now(UTC) + timedelta(minutes=1),
                target if interpreting else None,
            ),
            pinned=target.digest,
        )
        for invalid in (
            replace(scope, deadline=datetime.now(UTC)),
            replace(scope, recipients=frozenset()),
            replace(scope, zones=frozenset({"local"})),
            replace(scope, bindings=frozenset()),
            replace(scope, ceiling=target.maximum - 1),
            replace(scope, requires_verified_cache=True),
        ):
            measured.clear()
            assert gw.select(invalid, policy, task, text, ()) is None
            assert not measured
        size = gw.route_size(target.model, text, (), destination=target)
        exact = text + "a" * (target.input_bytes - size)
        for query, ok in ((exact, True), (exact + "a", False)):
            measured.clear()
            result = gw.select(scope, policy, task, query, ())
            assert (result is not None) == ok
            assert measured == [target.model]


@pytest.mark.parametrize(
    ("language", "question"), [("it", "Spiegami le maree"), ("en", "Explain tides")]
)
def test_home_coverage_is_lazy_and_scoped_to_one_projection(
    monkeypatch: pytest.MonkeyPatch, language: str, question: str
) -> None:
    from unittest.mock import Mock

    from dante.modules.intelligence.application.dialogue import Turn
    from dante.modules.intelligence.application.dispatch import Coverage, Resolution

    visits: list[tuple[str, str, bool]] = []

    def inspect(text: str, locale: str, *, quoted: bool) -> Coverage | Resolution:
        visits.append((text, locale, quoted))
        return Coverage.DIALOGUE if not quoted else Coverage.AMBIGUOUS

    monkeypatch.setattr(gw, "coverage", inspect)
    turn = Mock(spec=Turn)
    first = gw.policy_for(question, language, False)
    second = gw.policy_for(question, language, True)
    assert visits == []
    for _ in range(5):
        assert first.prerequisite(turn, ()) is None
        assert second.prerequisite(turn, ()) == Resolution("clarify")
    assert visits == [(question, language, False), (question, language, True)]


def test_nano_usd_bounds_and_rounding_are_independent_of_decimal_context() -> None:
    from decimal import localcontext

    from dante.modules.intelligence.application.attempts import nano_usd

    maximum = (1 << 63) - 1
    with localcontext() as ctx:
        ctx.prec = 2
        for units in (0, 1, 2, 10**9 - 1, 10**9, 2**53 - 1, 2**53, 2**53 + 1, maximum - 1, maximum):
            exact = Decimal(f"{units}e-9")
            assert nano_usd(exact) == units
            assert nano_usd(exact, reserve=True) == units
            if units:
                below = Decimal(f"{10 * units - 1}e-10")
                assert nano_usd(below, reserve=True) == units
                with pytest.raises(ValueError, match="inexact_amount"):
                    nano_usd(below)
        for reserve in (False, True):
            for invalid in ("-1e-12", "NaN", "-Infinity", "Infinity"):
                with pytest.raises(ValueError, match="invalid_amount"):
                    nano_usd(Decimal(invalid), reserve=reserve)
            for outside in ("9223372036.854775808", "9223372036.8547758071", "1e1000"):
                with pytest.raises(ValueError, match="amount_overflow"):
                    nano_usd(Decimal(outside), reserve=reserve)
        assert nano_usd(Decimal("1e-1000"), reserve=True) == 1
        assert nano_usd(Decimal("-0e-1000"), reserve=True) == 0


@pytest.mark.parametrize("event", ["budget", "revoked", "expired", "rewind"])
def test_dispatch_binds_one_measurement_to_current_budget_and_time(
    monkeypatch: pytest.MonkeyPatch,
    event: str,
) -> None:
    plan, req = _review_request()
    primary, review = plan.profiles
    remaining = plan.scope.ceiling - review.maximum
    measured = []
    original = gw.route_size
    clock = req.deadline - timedelta(seconds=5)

    class ProbeClock:
        @staticmethod
        def now(tz: object) -> datetime:
            assert tz is UTC
            return clock

    def change(*args: Any, **kwargs: Any) -> int:
        nonlocal clock
        measured.append(original(*args, **kwargs))
        if event == "revoked":
            monkeypatch.setattr(gw, "_REVIEWS", ())
        if event == "expired":
            clock = req.deadline
        if event == "rewind":
            clock -= timedelta.resolution
        return measured[-1]

    monkeypatch.setattr(gw, "datetime", ProbeClock)
    monkeypatch.setattr(gw, "route_size", change)
    assert (
        plan.dispatch(req, previous=primary.digest, spent=remaining + int(event == "budget"))
        is None
    )
    assert len(measured) == int(event != "budget")


@pytest.mark.parametrize("model", tuple(home.MODELS))
@pytest.mark.parametrize("size", [1023, 1024, 1025, home.INPUT])
def test_home_cost_requires_cache_write_evidence_when_eligible(model: str, size: int) -> None:
    detail: dict[str, Any] = {"cached_tokens": 0}
    message: dict[str, Any] = {
        "type": "message",
        "role": "assistant",
        "content": [{"type": "output_text", "text": "ok"}],
    }
    data: dict[str, Any] = {
        "model": model,
        "status": "completed",
        "service_tier": "default",
        "output": [message],
        "usage": {
            "input_tokens": size,
            "output_tokens": 4,
            "total_tokens": size + 4,
            "input_tokens_details": detail,
            "output_tokens_details": {"reasoning_tokens": 0},
        },
    }
    if size < 1024:
        assert home.parse_response(data, model).usage.cache_write_tokens == 0
    else:
        with pytest.raises(ValueError, match="cache"):
            home.parse_response(data, model)
    detail["cache_write_tokens"] = 0
    assert home.parse_response(data, model).finish == "stop"
    if size >= 1024:
        detail.update(cached_tokens=1024, cache_write_tokens=size - 1024)
        rate = home.rate(model)
        reply = home.parse_response(data, model)
        assert (
            rate.cost(reply.usage)
            == 1024 * rate.cached_usd + (size - 1024) * rate.write_usd + 4 * rate.output_usd
        )
    data["prompt_cache_options"] = {"mode": "implicit", "ttl": "30m"}
    assert home.parse_response(data, model).finish == "stop"
    other: object
    for other in (
        {"mode": "implicit", "ttl": "12h"},
        {"mode": "implicit"},
        [],
        {"mode": "unknown", "ttl": "30m"},
    ):
        data["prompt_cache_options"] = other
        with pytest.raises(ValueError, match="cache"):
            home.parse_response(data, model)
    message["content"] = [{"type": "refusal", "refusal": "No"}]
    refusal = home.parse_response(data, model)
    assert refusal.finish == "refused"
    assert refusal.usage.state is ProviderUsageState.UNKNOWN
    assert home.rate(model).cost(refusal.usage) is None


@pytest.mark.parametrize("language", ["it", "en"])
def test_same_name_new_region_invalidates_home_before_private_projection(
    monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    from dante.modules.intelligence.contracts.route_config import RouteConfigSnapshot
    from dante.modules.intelligence.route_config import RouteConfigLoadError, parse_route_config

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    routes = tuple(gw.interpretation(profile, language) for profile in HOME_PROFILES)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", ",".join(p.digest for p in routes))
    original = home.snapshot
    review, req = _review_request()
    assert review.resolve(req.route_config_identity.content_sha256, previous=review.first)

    for target in (*gw.catalogue(), *routes):
        interpreting = target in routes
        destination = target if interpreting else None
        task = Task.EXTRACTION if interpreting else Task.DIALOGUE
        policy = gw.policy_for(
            "?", language, False, extracting=interpreting, destination=destination
        )
        scope = replace(
            gw.mandate(uuid7(), language, datetime.now(UTC) + timedelta(minutes=1), destination),
            pinned=target.digest,
        )
        admission = gw.select(scope, policy, task, "?", ())
        assert admission
        revision = target.route.identity.revision
        document = json.loads(target.route.artifact_bytes)
        binding = document["provider_binding_definitions"][0]
        binding["region"] = "elsewhere"
        raw = json.dumps(document).encode()
        changed = parse_route_config(raw, revision)
        assert changed.identity != target.route.identity
        assert changed.document.provider_binding_definitions[0].region == "elsewhere"
        assert changed.document.provider_bindings == target.route.document.provider_bindings
        duplicated = raw.replace(b'"region":', b'"region":"other","region":', 1)
        with pytest.raises(RouteConfigLoadError, match="duplicate JSON key"):
            parse_route_config(duplicated, revision)
        for version in (True, False):
            with pytest.raises(RouteConfigLoadError, match="must be an integer"):
                parse_route_config(
                    json.dumps({**document, "schema_version": version}).encode(), revision
                )

        def resolve(
            *args: Any,
            prior: RouteConfigSnapshot = target.route,
            update: RouteConfigSnapshot = changed,
            **kwargs: Any,
        ) -> RouteConfigSnapshot:
            current = original(*args, **kwargs)
            return update if current.identity == prior.identity else current

        with monkeypatch.context() as patch:
            patch.setattr(home, "snapshot", resolve)
            patch.setattr(home, "wire_size", lambda _: pytest.fail("unapproved measurement"))
            assert gw.select(scope, policy, task, "?", ()) is None
            assert admission.resolve(target.digest) is None
            if target.digest == req.route_config_identity.content_sha256:
                assert review.dispatch(req, previous=review.first, spent=0) is None


def test_inactive_conformance_candidate_cannot_be_promoted_or_used_for_rollback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pathlib import Path

    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Evaluation,
        Observation,
        ProfileReview,
    )
    from dante.modules.intelligence.route_config import load_route_config

    config = load_route_config(
        Path(__file__).resolve().parents[4] / "config/intelligence/revisions",
        "openai-terra-candidate-v1",
    )
    live = gw.catalogue()[0]
    inactive = replace(live, route=config)
    cases = frozenset(ControlCase(uuid7(), lang, uuid7()) for lang in live.languages)
    reference = Evaluation(live, tuple(Observation(c, 1, True) for c in cases), True)
    proposed = replace(reference, profile=inactive)
    scope = gw.mandate(uuid7(), "it", datetime.now(UTC) + timedelta(minutes=1))
    policy = gw.policy_for("?", "it", False)
    monkeypatch.setattr(home, "wire_size", lambda _: pytest.fail("unexpected projection"))
    for rollback in (False, True):
        prior, candidate = (proposed, reference) if rollback else (reference, proposed)
        review = ProfileReview(Task.DIALOGUE, cases, prior, candidate)
        assert gw.review_selection(review, scope, policy, "?", (), rollback=rollback) is None


def test_profile_review_waits_for_each_complete_observation_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from zoneinfo import ZoneInfo

    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Evaluation,
        Observation,
        ObservationWindow,
        ProfileReview,
    )

    rome = ZoneInfo("Europe/Rome")
    first = datetime(2025, 10, 26, 2, 15, tzinfo=rome)
    second = first.replace(fold=1)
    repeated = ObservationWindow(first, second)
    assert repeated.end - repeated.start == timedelta(hours=1)
    prior = ObservationWindow(repeated.start - timedelta(hours=12), repeated.start)
    with pytest.raises(ValueError, match="empty"):
        ObservationWindow(second, first)
    with pytest.raises(ValueError, match="unbound"):
        ObservationWindow(first.replace(tzinfo=None), second)

    cheap, base, _ = gw.catalogue()
    scenario, obligation = uuid7(), uuid7()
    cases = tuple(
        ControlCase(scenario, lang, obligation, window)
        for lang in ("it", "en")
        for window in (prior, repeated)
    )
    observations = tuple(Observation(c, 1, True, c.window) for c in cases)
    reference = Evaluation(base, observations, True)
    candidate = Evaluation(cheap, observations, True)
    review = ProfileReview(Task.DIALOGUE, frozenset(cases), reference, candidate)
    scope = gw.mandate(uuid7(), "it", datetime.now(UTC) + timedelta(minutes=1))
    policy = gw.policy_for("?", "it", False)
    assert gw.review_selection(review, scope, policy, "?", (), rollback=False) == cheap

    monkeypatch.setattr(home, "wire_size", lambda _: pytest.fail("unobserved profile projected"))
    for i, sample in enumerate(observations):
        if sample.case.window != repeated:
            continue
        for incomplete in (
            None,
            prior,
            replace(repeated, start=repeated.start + timedelta(microseconds=1)),
            replace(repeated, end=repeated.end - timedelta(microseconds=1)),
            replace(repeated, end=datetime.now(UTC) + timedelta(days=1)),
        ):
            results = (
                *observations[:i],
                replace(sample, observed=incomplete),
                *observations[i + 1 :],
            )
            incomplete_review = replace(review, candidate=replace(candidate, observations=results))
            assert (
                gw.review_selection(incomplete_review, scope, policy, "?", (), rollback=False)
                is None
            )
            assert incomplete_review.eligible(rollback=True) == base


@pytest.mark.parametrize("kind", ["move", "learn", "publish", "tool", "unknown"])
@pytest.mark.parametrize("transferred", ["not_sent", "possible", "established"])
def test_parallel_review_has_no_effect_port_and_keeps_prior_exposure(
    kind: str, transferred: str
) -> None:
    from collections.abc import Iterator

    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Interruption,
        Observation,
        observe_parallel,
    )
    from dante.modules.intelligence.application.mandate import Right
    from dante.modules.intelligence.contracts.context import ExposureState

    first, second = (ControlCase(uuid7(), lang, uuid7()) for lang in ("it", "en"))
    state = ExposureState(transferred)
    attempted: dict[str, object] = {
        "move": Right.MOVE,
        "learn": {"update_preference": uuid7()},
        "publish": Right.PUBLISH_WINDOW,
        "tool": lambda: pytest.fail("called candidate tool"),
        "unknown": object(),
    }

    def stream() -> Iterator[object]:
        yield Observation(first, 3, True)
        yield attempted[kind]
        pytest.fail("candidate resumed after forbidden output")

    result = observe_parallel(
        gw.catalogue()[0],
        frozenset({first, second}),
        stream(),
        ceiling=6,
        isolated=lambda: True,
        exposure=lambda: state,
    )
    assert result.evaluation is None
    assert result.stopped is Interruption.EFFECT
    assert result.spent == 3
    assert result.exposure is state
    assert result.needs_reconciliation == (state is not ExposureState.NOT_SENT)


def test_parallel_review_rechecks_its_own_budget_authority_and_obligation_set() -> None:
    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Evaluation,
        Interruption,
        Observation,
        ParallelReport,
        ProfileReview,
        observe_parallel,
    )
    from dante.modules.intelligence.contracts.context import ExposureState

    candidate, reference, _ = gw.catalogue()
    first, second = (
        Observation(ControlCase(uuid7(), lang, uuid7()), 2, True) for lang in ("it", "en")
    )
    required = frozenset({first.case, second.case})

    def review(*events: object, ceiling: int = 4, until: int = 10) -> ParallelReport:
        def grant() -> bool:
            nonlocal until
            until -= 1
            return until >= 0

        return observe_parallel(
            candidate,
            required,
            events,
            ceiling=ceiling,
            isolated=grant,
            exposure=lambda: ExposureState.NOT_SENT,
        )

    result = review(second, first)
    assert result.evaluation
    base = Evaluation(reference, (first, second), True)
    check = ProfileReview(Task.DIALOGUE, required, base, result.evaluation)
    assert check.eligible(rollback=False) == candidate
    assert review(first, second, ceiling=3).stopped is Interruption.COST
    assert review(first, replace(second, spent=True)).stopped is Interruption.COST
    for limit in range(4):
        assert review(first, second, until=limit).stopped is Interruption.AUTHORITY
    for rows in ((first,), (first, first), (first, replace(second, preserved=False))):
        assert review(*rows).stopped is Interruption.EVIDENCE

    def missing() -> ExposureState:
        raise TimeoutError

    uncertain = observe_parallel(
        candidate, required, (first, second), ceiling=4, isolated=lambda: True, exposure=missing
    )
    assert uncertain.stopped is Interruption.EVIDENCE
    assert uncertain.needs_reconciliation
    assert uncertain.evaluation is None


@pytest.mark.parametrize("language", ["it", "en"])
@pytest.mark.parametrize("change", ["http", "core", "retry", "expired", "missing", "replaced"])
def test_transport_review_blocks_new_work_but_preserves_original_accounts(
    language: str,
    change: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "1")
    monkeypatch.setenv("DANTE_ENV", "local")
    monkeypatch.setattr(home, "credential", lambda: "unused")
    setting = "DANTE_UAT_CHAT_TRANSPORT_REVIEW"
    record = "home-http-v1:" + "a" * 64 + ":100:200"
    monkeypatch.setenv(setting, record)
    monkeypatch.setattr(provider_http, "_WINDOW", provider_http.ReviewWindow.load())
    monkeypatch.setattr(provider_http, "time", lambda: 100)
    assert gw.available()
    profiles = tuple((kind, gw.interpretation(kind, language)) for kind in HOME_PROFILES)
    monkeypatch.setenv("DANTE_UAT_INTERPRETATION_ROUTES", ",".join(p.digest for _, p in profiles))
    scope = gw.mandate(uuid7(), language, datetime.now(UTC) + timedelta(minutes=1))
    policy = gw.policy_for("?", language, False)
    plan = gw.select(scope, policy, Task.DIALOGUE, "?", ())
    assert plan
    assert plan.resolve(plan.first)
    assert all(gw.qualified(kind, language) == p for kind, p in profiles)
    if change == "http":
        monkeypatch.setattr(http, "__version__", "different")
    elif change == "core":
        monkeypatch.setattr(provider_http, "_CORE", None)
    elif change == "retry":
        monkeypatch.setattr(provider_http, "_RETRIES", 1)
    elif change == "expired":
        monkeypatch.setattr(provider_http, "time", lambda: 200)
    elif change == "missing":
        monkeypatch.delenv(setting)
    else:
        monkeypatch.setenv(setting, record.replace(":200", ":300"))
    monkeypatch.setattr(home, "credential", lambda: pytest.fail("unqualified credential access"))
    monkeypatch.setattr(provider_http, "_new_client", lambda: pytest.fail("unqualified transport"))
    assert not gw.available()
    assert not gw.select(scope, policy, Task.DIALOGUE, "?", ())
    assert not plan.resolve(plan.first)
    assert all(gw.qualified(kind, language) is None for kind, _ in profiles)
    for route in (*gw.catalogue(), *(p for _, p in profiles)):
        ref = (route.policy, route.digest, route.model, route.tariff.version)
        receipt = gw.historical_profile(*ref)
        assert receipt
        assert receipt.tariff == route.tariff
        assert gw.reads_reservation(gw.recovery_reference(*ref), receipt.maximum)
        packet = ChatRequest(
            route.model,
            (Message("system", route.instructions), Message("user", "?")),
            home.OUTPUT,
            route.digest if route.purpose != "dialogue" else None,
        )
        with pytest.raises(ChatPreflightError):
            asyncio.run(home.exchange(packet))


def test_transport_review_denies_bad_records_and_only_renews_on_deployment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    setting = "DANTE_UAT_CHAT_TRANSPORT_REVIEW"
    stamp = "home-http-v1:" + "1" * 64
    monkeypatch.setattr(provider_http, "time", lambda: 200)
    for record in (
        " ",
        "other",
        stamp + ":1:2:3",
        stamp + ":201:300",
        stamp + ":200:200",
        stamp + ":199:200",
        stamp + ":210:205",
    ):
        monkeypatch.setenv(setting, record)
        monkeypatch.setattr(provider_http, "_WINDOW", provider_http.ReviewWindow.load())
        assert not home.transport_qualified()
    monkeypatch.setenv(setting, stamp + ":200:300")
    assert not home.transport_qualified()
    monkeypatch.setattr(provider_http, "_WINDOW", provider_http.ReviewWindow.load())
    assert home.transport_qualified()
    monkeypatch.setattr(provider_http, "_RETRIES", False)
    assert not home.transport_qualified()


def test_transport_review_expires_during_client_open_before_any_post(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from dante.modules.intelligence.adapters.outbound.model.chat import ChatPreflightError

    monkeypatch.setenv("DANTE_UAT_CHAT_TRANSPORT_REVIEW", "home-http-v1:" + "2" * 64 + ":100:200")
    monkeypatch.setattr(provider_http, "_WINDOW", provider_http.ReviewWindow.load())
    monkeypatch.setattr(provider_http, "time", lambda: 199.999)
    monkeypatch.setattr(home, "credential", lambda: "unused")
    opened = []

    def factory(**settings: Any) -> http.MockTransport:
        assert settings == {"retries": 0, "trust_env": False}
        opened.append(True)
        monkeypatch.setattr(provider_http, "time", lambda: 200)
        return http.MockTransport(lambda _: pytest.fail("late request"))

    monkeypatch.setattr(http, "AsyncHTTPTransport", factory)
    route = gw.catalogue()[0]
    packet = ChatRequest(
        route.model,
        (Message("system", route.instructions), Message("user", "?")),
        home.OUTPUT,
        None,
    )
    with pytest.raises(ChatPreflightError):
        asyncio.run(home.exchange(packet))
    assert opened == [True]


@pytest.mark.parametrize("language", ["it", "en"])
def test_limited_trial_pins_shared_work_and_rechecks_stop(language: str) -> None:
    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Evaluation,
        Observation,
        ObservationWindow,
        ProfileReview,
    )
    from dante.modules.intelligence.application.rollout import Pair, Progress, Results, Trial

    now = datetime.now(UTC)
    hour = timedelta(hours=1)
    validity = ObservationWindow(now - 4 * hour, now + hour)
    evening = ObservationWindow(now - 2 * hour, now - hour)
    cheap, base, _ = gw.catalogue()
    obligation = uuid7()
    checks = tuple(ControlCase(uuid7(), lang, obligation, evening) for lang in ("it", "en"))
    rows = tuple(Observation(c, 15, True, evening) for c in checks)
    review = ProfileReview(
        Task.DIALOGUE,
        frozenset(checks),
        Evaluation(base, rows, True),
        Evaluation(cheap, rows, True),
    )
    pairs = tuple(
        Pair(replace(case, scenario=uuid7()), frozenset({uuid7()}), frozenset({uuid7(), uuid7()}))
        for case in checks
        for _ in range(2)
    )
    coverage = frozenset((lang, obligation, evening) for lang in ("it", "en"))
    trial = Trial(review, validity, pairs, coverage, minimum_pairs=2, allowed_overrun=3)
    results = tuple(
        Results(
            p,
            Observation(p.case, 5, True, evening),
            Observation(p.case, 8, True, evening),
            base,
            cheap,
        )
        for p in pairs
    )

    def evaluate(
        plan: Trial,
        data: tuple[Results, ...],
        *,
        live: bool = True,
        blocked: bool = False,
        settled: bool = True,
    ) -> Progress:
        return plan.assess(data, controls_live=live, blocked=blocked, reconciled=settled)

    assert evaluate(trial, tuple(reversed(results))) is Progress.REVIEW_EXTENSION
    assert evaluate(trial, results[1:]) is Progress.LIMITED
    assert evaluate(replace(trial, pairs=pairs[1:]), results[1:]) is Progress.LIMITED
    assert evaluate(trial, results, settled=False) is Progress.LIMITED
    assert evaluate(trial, results, blocked=True) is Progress.STOP
    assert evaluate(trial, (), live=False) is Progress.STOP
    assert evaluate(trial, (*results, results[0])) is Progress.STOP
    early = replace(
        results[0],
        candidate=replace(
            results[0].candidate,
            observed=ObservationWindow(evening.start, evening.end - timedelta(seconds=1)),
        ),
    )
    assert evaluate(trial, (early, *results[1:])) is Progress.LIMITED
    last = results[-1]
    for breach in (
        replace(last, pair=replace(last.pair, candidate=frozenset({uuid7()}))),
        replace(last, reference_profile=cheap),
        replace(last, candidate_profile=replace(cheap, policy="changed")),
        replace(last, candidate=replace(last.candidate, spent=9)),
        replace(last, candidate=replace(last.candidate, preserved=False)),
        replace(last, control=replace(last.control, preserved=False)),
        replace(last, control=results[0].control),
    ):
        assert evaluate(trial, (early, breach)) is Progress.STOP

    later = ObservationWindow(now, now + hour)
    with pytest.raises(ValueError, match="comparison"):
        replace(trial, coverage=coverage | {(language, obligation, later)})
    waiting = replace(
        trial,
        coverage=frozenset((lang, obligation, later) for lang in ("it", "en")),
        pairs=tuple(replace(p, case=replace(p.case, window=later)) for p in pairs),
    )
    future = tuple(
        Results(
            p, Observation(p.case, 1, True, later), Observation(p.case, 1, True, later), base, cheap
        )
        for p in waiting.pairs
    )
    assert evaluate(waiting, future) is Progress.LIMITED
    assert evaluate(waiting, results) is Progress.STOP
    with pytest.raises(ValueError, match="overlap"):
        replace(trial, pairs=(*pairs[:-1], replace(pairs[-1], control=pairs[0].candidate)))
    with pytest.raises(ValueError, match="comparison"):
        replace(trial, pairs=pairs[:2])
    with pytest.raises(ValueError, match="comparison"):
        replace(trial, pairs=(*pairs, pairs[0]))
    with pytest.raises(ValueError, match="comparison"):
        replace(trial, pairs=tuple(replace(p, case=replace(p.case, window=None)) for p in pairs))
    with pytest.raises(ValueError, match="policy"):
        replace(trial, minimum_pairs=True)

    policy = gw.policy_for("?", language, False)
    scope = gw.mandate(uuid7(), language, validity.end)
    group = next(p for p in pairs if p.case.language == language)

    def limited(current: Trial) -> Progress:
        return evaluate(current, ())

    for plan in (trial, replace(trial, pairs=tuple(reversed(pairs)))):
        for jobs, expected in ((group.control, base), (group.candidate, cheap)):
            for work in jobs:
                grant = replace(scope, work=work, revision=scope.revision + 1)
                assert (
                    gw.review_assignment(plan, grant, policy, "?", (), current=limited) == expected
                )
                assert str(work) not in repr(plan)
    grant = replace(scope, work=next(iter(group.candidate)))
    for invalid in (
        scope,
        replace(grant, language="en" if language == "it" else "it"),
        replace(grant, bindings=frozenset({base.digest})),
        replace(grant, pinned=base.digest),
        replace(grant, deadline=now - hour),
    ):
        assert gw.review_assignment(trial, invalid, policy, "?", (), current=limited) is None
    changes = iter((Progress.LIMITED, Progress.STOP))
    assert (
        gw.review_assignment(trial, grant, policy, "?", (), current=lambda _: next(changes)) is None
    )
    expired = replace(trial, validity=ObservationWindow(validity.start, evening.end))
    assert (
        gw.review_assignment(expired, grant, policy, "?", (), current=lambda _: Progress.LIMITED)
        is None
    )

    def offline(_: Trial) -> Progress:
        raise OSError

    assert gw.review_assignment(trial, grant, policy, "?", (), current=offline) is None


@pytest.mark.parametrize("language", ["it", "en"])
def test_cohort_stop_survives_late_reports_expiry_and_concurrent_selection(
    language: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from dante.modules.intelligence.application import rollout
    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Evaluation,
        Observation,
        ObservationWindow,
        ProfileReview,
    )
    from dante.modules.intelligence.application.rollout import (
        Pair,
        Progress,
        Results,
        Snapshot,
        Trial,
        TrialControl,
    )

    now = datetime.now(UTC)
    hour = timedelta(hours=1)
    validity = ObservationWindow(now - hour, now + hour)
    cheap, base, _ = gw.catalogue()
    obligation = uuid7()
    checks = tuple(ControlCase(uuid7(), lang, obligation) for lang in ("it", "en"))
    rows = tuple(Observation(c, 1, True) for c in checks)
    review = ProfileReview(
        Task.DIALOGUE,
        frozenset(checks),
        Evaluation(base, rows, True),
        Evaluation(cheap, rows, True),
    )
    pairs = tuple(
        Pair(replace(c, scenario=uuid7()), frozenset({uuid7()}), frozenset({uuid7()}))
        for c in checks
    )
    trial = Trial(
        review, validity, pairs, frozenset((c.language, obligation, None) for c in checks), 1, 0
    )
    results = tuple(
        Results(p, Observation(p.case, 1, True), Observation(p.case, 1, True), base, cheap)
        for p in pairs
    )
    frame = Snapshot(
        2,
        ObservationWindow(now - hour / 2, now + hour / 2),
        results,
        controls_live=True,
        blocked=False,
        reconciled=True,
    )
    job = next(iter(next(p.candidate for p in pairs if p.case.language == language)))
    grant = gw.mandate(job, language, validity.end)
    policy = gw.policy_for("?", language, False)

    def select(owner: TrialControl) -> bool:
        return gw.review_assignment(trial, grant, policy, "?", (), current=owner) == cheap

    owner = TrialControl(trial)
    assert not select(owner)
    assert owner.publish(trial, replace(frame, position=1, results=())) is Progress.LIMITED
    assert select(owner)
    assert owner.publish(trial, frame) is Progress.REVIEW_EXTENSION
    assert owner.publish(trial, frame) is Progress.REVIEW_EXTENSION
    assert owner.publish(trial, replace(frame, position=1, results=())) is Progress.REVIEW_EXTENSION
    assert owner(replace(trial)) is Progress.STOP
    assert select(owner)
    assert owner.publish(trial, replace(frame, reconciled=False)) is Progress.STOP
    assert owner.publish(trial, replace(frame, position=3)) is Progress.STOP
    assert not select(owner)

    broken = replace(results[0], candidate=replace(results[0].candidate, preserved=False))
    for fault in (
        replace(frame, position=1, results=(broken,)),
        replace(frame, position=3, blocked=True),
        replace(frame, position=3, controls_live=False),
        replace(frame, position=3, validity=ObservationWindow(now + hour / 4, now + hour / 2)),
        replace(frame, position=3, validity=ObservationWindow(now - hour, now + 2 * hour)),
        replace(frame, position=True),
    ):
        owner = TrialControl(trial)
        assert owner.publish(trial, frame) is Progress.REVIEW_EXTENSION
        assert owner.publish(trial, fault) is Progress.STOP
        assert owner.publish(trial, replace(frame, position=4)) is Progress.STOP

    active = TrialControl(trial)
    assert active.publish(trial, frame) is Progress.REVIEW_EXTENSION
    original = gw.review_selection

    def interrupt(*args: Any, **kwargs: Any) -> Any:
        selected = original(*args, **kwargs)
        active.stop()
        return selected

    with monkeypatch.context() as patch:
        patch.setattr(gw, "review_selection", interrupt)
        assert not select(active)
    assert not select(active)

    racing = TrialControl(trial)
    barrier = Barrier(2)

    def deliver(item: Snapshot) -> None:
        barrier.wait(timeout=5)
        racing.publish(trial, item)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(deliver, (frame, replace(frame, position=1, blocked=True))))
    assert not select(racing)
    assert racing.publish(trial, replace(frame, position=4)) is Progress.STOP

    class Clock:
        @staticmethod
        def now(tz: Any) -> datetime:
            return frame.validity.end

    for consulted in (True, False):
        fresh = TrialControl(trial)
        assert fresh.publish(trial, frame) is Progress.REVIEW_EXTENSION
        with monkeypatch.context() as patch:
            patch.setattr(rollout, "datetime", Clock)
            if consulted:
                assert fresh(trial) is Progress.STOP
            successor = replace(frame, position=3, validity=validity)
            assert fresh.publish(trial, successor) is Progress.STOP
        assert not select(fresh)


@pytest.mark.parametrize(
    "raw",
    [b'{"scope":"one","scope":"all"}', b'{"a":{"scope":"all","scope":"one"}}'],
)
def test_duplicate_scope_within_one_object_is_rejected_before_interpretation(raw: bytes) -> None:
    from dante.modules.intelligence.contracts.bounded_json import decode

    with pytest.raises(ValueError, match=r"^duplicate$") as rejected:
        decode(raw)
    assert rejected.value.args == ("duplicate",)
    assert decode(b'{"left":{"scope":1},"right":{"scope":2}}') == {
        "left": {"scope": 1},
        "right": {"scope": 2},
    }


def test_invalid_cohort_evidence_revokes_the_previous_selection_outside_comparison_lock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from dante.modules.intelligence.application.gateway import (
        ControlCase,
        Evaluation,
        Observation,
        ObservationWindow,
        ProfileReview,
    )
    from dante.modules.intelligence.application.rollout import (
        Pair,
        Progress,
        Results,
        Snapshot,
        Trial,
        TrialControl,
    )

    now = datetime.now(UTC)
    span = ObservationWindow(now - timedelta(minutes=5), now + timedelta(minutes=5))
    candidate, reference, _ = gw.catalogue()
    cases = tuple(ControlCase(uuid7(), lang, uuid7()) for lang in ("it", "en"))
    rows = tuple(Observation(c, 1, True) for c in cases)
    review = ProfileReview(
        Task.DIALOGUE,
        frozenset(cases),
        Evaluation(reference, rows, True),
        Evaluation(candidate, rows, True),
    )
    pairs = tuple(
        Pair(replace(c, scenario=uuid7()), frozenset({uuid7()}), frozenset({uuid7()}))
        for c in cases
    )
    trial = Trial(
        review, span, pairs, frozenset((c.language, c.obligation, None) for c in cases), 1, 0
    )
    results = tuple(
        Results(p, Observation(p.case, 1, True), Observation(p.case, 1, True), reference, candidate)
        for p in pairs
    )
    frame = Snapshot(1, span, results, True, False, True)
    healthy = TrialControl(trial)
    assert healthy.publish(trial, frame) is Progress.REVIEW_EXTENSION
    bad: Any = None
    invalid: list[Any] = [bad, replace(frame, position=2, reconciled=bad)]
    for i, row in enumerate(results):
        mutable: Any = set(row.pair.control)
        for malformed in (
            replace(row, pair=replace(row.pair, control=mutable)),
            replace(row, candidate=replace(row.candidate, observed=mutable)),
            replace(row, control=replace(row.control, observed=mutable)),
        ):
            altered = list(results)
            altered[i] = malformed
            invalid.append(replace(frame, position=2, results=tuple(altered)))
    for fault in invalid:
        owner = TrialControl(trial)
        assert owner.publish(trial, frame) is Progress.REVIEW_EXTENSION
        assert owner.publish(trial, fault) is Progress.STOP
        assert owner.publish(trial, replace(frame, position=3)) is Progress.STOP
        for pair in pairs:
            for work in pair.control | pair.candidate:
                lang = pair.case.language
                assert (
                    gw.review_assignment(
                        trial,
                        gw.mandate(work, lang, span.end),
                        gw.policy_for("?", lang, False),
                        "?",
                        (),
                        current=owner,
                    )
                    is None
                )
    assert healthy(trial) is Progress.REVIEW_EXTENSION

    # Pause an O(n) duplicate comparison. The operator must still be able to stop.
    comparing, resume = Event(), Event()
    equal = Snapshot.__eq__

    def delayed(a: Snapshot, b: object) -> bool:
        comparing.set()
        if not resume.wait(10):
            raise AssertionError("comparison stalled")
        return equal(a, b)

    monkeypatch.setattr(Snapshot, "__eq__", delayed)
    with ThreadPoolExecutor(max_workers=2) as pool:
        replay = pool.submit(healthy.publish, trial, replace(frame))
        try:
            assert comparing.wait(5)
            pool.submit(healthy.stop).result(timeout=5)
        finally:
            resume.set()
        assert replay.result(timeout=5) is Progress.STOP
    assert healthy(trial) is Progress.STOP
