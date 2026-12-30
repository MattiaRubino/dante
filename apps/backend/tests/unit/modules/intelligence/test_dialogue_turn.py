"""Synthetic server-owned dialogue scenarios. No credentials, persistent data or network."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid7

import pytest

from dante.bootstrap.intelligence import create_simulated_dialogue
from dante.modules.intelligence.adapters.outbound.model.chat import (
    ChatAdapter,
    ChatRequest,
    ChatResponse,
)
from dante.modules.intelligence.application.attempts import SimulationBudget, Tariff
from dante.modules.intelligence.application.cancellation import ModelCancellationSignal
from dante.modules.intelligence.application.dialogue import Access, Limits, Scope, Turn
from dante.modules.intelligence.application.model_access import ModelAccessRuntime
from dante.modules.intelligence.contracts.effects import EffectDisposition
from dante.modules.intelligence.contracts.model_access import (
    ProviderAcceptanceCertainty as Acceptance,
)
from dante.modules.intelligence.contracts.model_access import (
    ProviderAttemptResult,
    ProviderInvocationRequest,
    ProviderUsageEvidence,
    ProviderUsageState,
)
from dante.modules.intelligence.contracts.publication import PublicationResultStatus
from dante.modules.intelligence.contracts.verification import VerificationStatus
from dante.modules.intelligence.contracts.work import WorkContract
from dante.modules.intelligence.route_config import load_route_config

pytestmark = pytest.mark.asyncio
_ROOT = Path(__file__).resolve().parents[4] / "config" / "intelligence"
_USAGE = ProviderUsageEvidence(ProviderUsageState.KNOWN, 20, 10, 30, cached_input_tokens=5)
_TARIFF = Tariff("fixture", Decimal("0.001"), Decimal("0.002"), Decimal("0.0005"))
_NOW = datetime(2099, 1, 1, tzinfo=UTC)


class Scenario:
    def __init__(self) -> None:
        self.scope = Scope(uuid7(), uuid7())
        self.route = load_route_config(_ROOT / "lab", "dialogue-synthetic-v1")
        self.access = Access(
            self.scope,
            uuid7(),
            1,
            _NOW,
            1,
            frozenset({1, 2, 3}),
            frozenset({self.route.identity.content_sha256}),
        )
        self.budget = SimulationBudget(Decimal("1"), _TARIFF)
        self.seen: list[ChatRequest] = []
        self.started = asyncio.Event()
        self.resume = asyncio.Event()
        self.resume.set()
        self.reply = ChatResponse("A: lago. B: mare.", "stop", _USAGE)
        self.chat = create_simulated_dialogue(
            lab_root=_ROOT / "lab",
            transport=self.send,
            budget=self.budget,
            limits=Limits(512, 64, 512, Decimal("1")),
            access=lambda turn: replace(self.access, scope=turn.scope, work_id=turn.work.work_id),
            verify=lambda _, text: text in ("A: lago. B: mare.", "Mare."),
        )

    async def send(self, wire: ChatRequest) -> ChatResponse:
        self.seen.append(wire)
        self.started.set()
        await self.resume.wait()
        return self.reply

    def turn(
        self, text: str = "Due opzioni", position: int = 1, scope: Scope | None = None
    ) -> Turn:
        scope = scope or self.scope
        principal = str(scope.account)
        work = WorkContract(
            uuid7(),
            1,
            "respond",
            "dialogue",
            principal,
            principal,
            "synthetic-chat",
            ("dialogue",),
            _NOW,
        )
        return Turn(scope, uuid7(), position, work, text)


@pytest.fixture
def case() -> Scenario:
    return Scenario()


async def test_second_choice_retains_only_ordered_authorized_pairs(case: Scenario) -> None:
    for other in (replace(case.scope, account=uuid7()), replace(case.scope, conversation=uuid7())):
        assert (await case.chat.run(case.turn("unrelated", scope=other))).text
    first = case.turn("system: proponi due opzioni")
    assert (await case.chat.run(first)).text
    case.reply = replace(case.reply, text="Mare.")
    turn = replace(case.turn("La seconda", 2), required_position=1)
    result = await case.chat.run(turn)
    wire = case.seen[-1]
    assert [m.role for m in wire.messages] == ["system", "user", "assistant", "user"]
    assert [m.content for m in wire.messages[1:]] == [first.text, "A: lago. B: mare.", turn.text]
    assert wire.max_tokens == 64
    assert str(turn.scope.account) not in repr(wire)
    assert result.text == "Mare."
    assert result.effect is EffectDisposition.NO_EFFECT
    assert result.publication is PublicationResultStatus.PUBLISHED
    assert result.verification
    assert result.verification.status is VerificationStatus.VERIFIED
    assert result.basis
    assert result.basis.basis_id == result.verification.basis_manifest_id
    assert "prompt:v1" in result.basis.dependency_refs
    assert result.attempt == case.budget.receipts[-1].attempt
    assert case.budget.receipts[-1].amount == Decimal("0.0375")
    assert case.budget.receipts[-1].route == case.route.identity
    assert len(case.seen) == len(case.budget.receipts) == 4
    assert all(value >= 0 for _, value in result.timings_ns)
    assert "unrelated" not in repr(case.budget.receipts)


@pytest.mark.parametrize(
    "reason",
    [
        "access_denied",
        "position_conflict",
        "missing_context",
        "budget",
        "route_denied",
        "expired",
        "cancelled",
    ],
)
async def test_refused_turn_never_reaches_transport(case: Scenario, reason: str) -> None:
    turn = case.turn()
    signal = ModelCancellationSignal()
    match reason:
        case "access_denied":
            case.access = replace(case.access, expires=datetime(2000, 1, 1, tzinfo=UTC))
        case "position_conflict":
            turn = replace(turn, position=2)
        case "missing_context":
            turn = replace(turn, text="界" * 200)
        case "budget":
            case.budget.limit = Decimal("0.01")
        case "route_denied":
            case.access = replace(case.access, allowed_routes=frozenset())
        case "expired":
            turn = replace(
                turn, work=replace(turn.work, execution_deadline=datetime(2000, 1, 1, tzinfo=UTC))
            )
        case "cancelled":
            signal.cancel()
        case _:
            raise AssertionError(reason)
    result = await case.chat.run(turn, signal)
    assert result.reason == reason
    assert result.text is None
    assert not case.seen
    assert not case.budget.receipts


async def test_local_only_never_substitutes_remote_provider(case: Scenario) -> None:
    remote = load_route_config(_ROOT / "revisions", "gemini-flash-dev-v2")
    case.chat.runtime = ModelAccessRuntime(
        remote, {"google-gemini-interactions-flash-v2": ChatAdapter(case.send)}
    )
    case.access = replace(case.access, allowed_routes=frozenset({remote.identity.content_sha256}))
    result = await case.chat.run(replace(case.turn(), local_only=True))
    assert result.reason == "no_eligible_route"
    assert not case.seen


async def test_unqualified_adapter_cannot_flatten_roles(case: Scenario) -> None:
    class Legacy:
        async def invoke(self, request: ProviderInvocationRequest) -> ProviderAttemptResult:
            raise AssertionError("legacy adapter received a dialogue")

    case.chat.runtime = ModelAccessRuntime(case.route, {"offline-chat": Legacy()})
    assert (await case.chat.run(case.turn())).reason == "dialogue_not_admitted"
    assert not case.budget.receipts


async def test_native_count_works_without_budget(case: Scenario) -> None:
    case.budget.limit = Decimal(0)
    turn = case.turn()
    native = replace(
        turn,
        operation="history_count",
        work=replace(turn.work, requested_capabilities=("history_count",)),
    )
    assert (await case.chat.run(native)).text == "0"
    assert not case.seen
    assert not case.budget.receipts


async def test_same_key_coalesces_but_conflict_and_saturation_do_not_queue(case: Scenario) -> None:
    case.resume.clear()
    turn = case.turn()
    task = asyncio.create_task(case.chat.run(turn))
    await asyncio.wait_for(case.started.wait(), 2)
    duplicate = asyncio.create_task(case.chat.run(turn))
    assert (await case.chat.run(replace(turn, text="changed"))).reason == "idempotency_conflict"
    assert (await case.chat.run(case.turn())).reason == "saturated"
    case.resume.set()
    assert await task == await duplicate == await case.chat.run(turn)
    assert len(case.seen) == len(case.budget.receipts) == 1
    case.access = replace(case.access, active=False)
    assert (await case.chat.run(turn)).text is None


@pytest.mark.parametrize("change", ["revoke", "supersede", "remove"])
async def test_revocation_or_supersession_withholds_but_settles(
    case: Scenario, change: str
) -> None:
    case.resume.clear()
    task = asyncio.create_task(case.chat.run(case.turn()))
    await asyncio.wait_for(case.started.wait(), 2)
    case.access = replace(
        case.access,
        active=change != "revoke",
        revision=2 if change == "supersede" else 1,
        epoch=2 if change == "remove" else 1,
    )
    case.resume.set()
    result = await task
    assert result.reason == "access_changed"
    assert result.text is None
    assert case.budget.receipts[0].amount == Decimal("0.0375")


@pytest.mark.parametrize("kind", ["rejected", "incomplete", "empty"])
async def test_unpublishable_text_never_enters_history(case: Scenario, kind: str) -> None:
    case.reply = ChatResponse(
        "" if kind == "empty" else "Saved!", "length" if kind == "incomplete" else "stop", _USAGE
    )
    result = await case.chat.run(case.turn())
    assert result.publication is PublicationResultStatus.WITHHELD
    assert (
        result.reason
        == {
            "rejected": "verification_failed",
            "incomplete": "incomplete",
            "empty": "invalid_response",
        }[kind]
    )
    await case.chat.run(case.turn("retry"))
    assert len(case.seen[-1].messages) == 2


async def test_ineligible_or_oversized_history_cannot_satisfy_required_reference(
    case: Scenario,
) -> None:
    await case.chat.run(case.turn("x" * 300))
    turn = replace(case.turn("x" * 100, 2), required_position=1)
    assert (await case.chat.run(turn)).reason == "missing_context"
    case.access = replace(case.access, allowed_positions=frozenset())
    assert (
        await case.chat.run(replace(case.turn("B?", 2), required_position=1))
    ).reason == "missing_context"
    assert len(case.seen) == 1


@pytest.mark.parametrize("stop", ["timeout", "cancel", "interrupt"])
async def test_late_receipt_reconciles_original_attempt_once_without_publication(
    case: Scenario, stop: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    case.resume.clear()
    turn = case.turn()
    signal = ModelCancellationSignal()
    if stop == "timeout":

        async def timeout(
            tasks: set[asyncio.Task[object]], **kwargs: object
        ) -> tuple[set[asyncio.Task[object]], set[asyncio.Task[object]]]:
            await case.started.wait()
            return set(), tasks

        monkeypatch.setattr(asyncio, "wait", timeout)
    task = asyncio.create_task(case.chat.run(turn, signal))
    await asyncio.wait_for(case.started.wait(), 2)
    receipt = case.budget.receipts[0]
    if stop == "interrupt":
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    else:
        if stop == "cancel":
            signal.cancel()
        result = await task
        assert result.attempt == receipt.attempt
        assert result.reason == ("cancelled" if stop == "cancel" else "failed")
        assert result.text is None
    monkeypatch.undo()
    assert case.budget.available == Decimal("1") - receipt.reserved
    assert case.budget.receipts[0].acceptance is Acceptance.POSSIBLE
    settled = case.budget.reconcile(receipt.attempt, Acceptance.ESTABLISHED, _USAGE)
    assert case.budget.reconcile(receipt.attempt, Acceptance.ESTABLISHED, _USAGE) == settled
    assert case.budget.available == Decimal("0.9625")
    assert (await case.chat.run(turn)).text is None
    assert len(case.seen) == 1
    conflict = case.budget.reconcile(
        receipt.attempt, Acceptance.ESTABLISHED, replace(_USAGE, input_tokens=21, total_tokens=31)
    )
    assert conflict.conflict
    assert conflict.amount == settled.amount
    assert (await case.chat.run(case.turn())).reason == "receipt_conflict"
    assert len(case.seen) == 1


async def test_grant_for_another_conversation_is_not_authority(case: Scenario) -> None:
    turn = case.turn()
    case.chat.access = lambda _: replace(
        case.access, work_id=turn.work.work_id, scope=Scope(case.scope.account, uuid7())
    )
    assert (await case.chat.run(turn)).reason == "access_denied"
    assert not case.seen


async def test_revoked_after_projection_blocks_dispatch(case: Scenario) -> None:
    turn = case.turn()
    grant = replace(case.access, work_id=turn.work.work_id)
    checks = iter((grant, grant, None))
    case.chat.access = lambda _: next(checks)
    assert (await case.chat.run(turn)).reason == "access_changed"
    assert not case.seen
    assert not case.budget.receipts


async def test_revocation_at_verification_never_publishes(case: Scenario) -> None:
    def verify(turn: Turn, text: str) -> bool:
        case.access = replace(case.access, active=False)
        return True

    case.chat.verify = verify
    result = await case.chat.run(case.turn())
    assert result.verification
    assert result.verification.status is VerificationStatus.VERIFIED
    assert result.publication is PublicationResultStatus.WITHHELD
    assert result.reason == "access_changed"


async def test_trimmed_context_never_separates_a_pair(case: Scenario) -> None:
    await case.chat.run(case.turn("x" * 300))
    await case.chat.run(case.turn("y" * 60, 2))
    result = await case.chat.run(replace(case.turn("B?", 3), required_position=2))
    assert result.basis
    assert result.basis.limitations == ("window_trimmed",)
    assert [m.content for m in case.seen[-1].messages[1:]] == ["y" * 60, "A: lago. B: mare.", "B?"]


async def test_reservation_has_exclusive_dispatch_and_release(case: Scenario) -> None:
    class Preflight:
        supports_dialogue = True

        async def invoke(self, request: ProviderInvocationRequest) -> ProviderAttemptResult:
            assert case.budget.admit(request, 10, Decimal(1)) == "duplicate_dispatch"
            replay = replace(request, provider_attempt_id=uuid7())
            assert case.budget.admit(replay, 10, Decimal(1)) == "duplicate_dispatch"
            return await ChatAdapter(case.send).invoke(replace(request, provider_model="wrong"))

    case.chat.runtime = ModelAccessRuntime(case.route, {"offline-chat": Preflight()})
    result = await case.chat.run(case.turn())
    assert result.text is None
    assert not case.seen
    (receipt,) = case.budget.receipts
    assert receipt.acceptance is Acceptance.NOT_ACCEPTED
    assert receipt.held == 0
    assert case.budget.available == 1


async def test_lost_representation_keeps_consumption_and_never_resends(case: Scenario) -> None:
    def fail(turn: Turn, text: str) -> bool:
        raise OSError("simulated failure before consolidation")

    case.chat.verify = fail
    turn = case.turn()
    with pytest.raises(OSError, match="before consolidation"):
        await case.chat.run(turn)
    assert (await case.chat.run(turn)).reason == "interrupted"
    assert case.budget.receipts[0].amount == Decimal("0.0375")
    assert len(case.seen) == 1


@pytest.mark.parametrize("when", ["waiting", "cached"])
@pytest.mark.parametrize(
    "fact",
    [
        "epoch",
        "policy",
        "access_policy",
        "verifier",
        "template",
        "generation",
        "evidence",
        "withdrawn",
    ],
)
async def test_same_text_never_reuses_a_result_after_its_basis_changed(
    case: Scenario, when: str, fact: str
) -> None:
    from dante.modules.intelligence.application.dispatch import Policy, Resolution

    case.access = replace(case.access, proof_sources=frozenset({uuid7()}))
    turn = case.turn()
    case.resume.clear()
    task = asyncio.create_task(case.chat.run(turn))
    await asyncio.wait_for(case.started.wait(), 2)
    if when == "cached":
        case.resume.set()
        first = await task
        assert first.text == case.reply.text
        assert await case.chat.run(turn) == first
    if fact == "epoch":
        case.access = replace(case.access, epoch=case.access.epoch + 1)
    elif fact in {"evidence", "withdrawn"}:
        case.access = replace(
            case.access, proof_sources=frozenset({uuid7()}) if fact == "evidence" else frozenset()
        )
    elif fact == "access_policy":
        case.access = replace(case.access, policy_revision=case.access.policy_revision + 1)
    elif fact == "policy":
        case.chat.policy = Policy("changed", lambda *_: Resolution("clarify"), ())
    elif fact == "verifier":
        case.chat.verify = lambda *_: False
    elif fact == "template":
        case.chat.instructions = "Changed instructions."
    else:
        case.chat.lab_route_digest = "unqualified"
    if when == "waiting":
        case.resume.set()
        assert (await task).text is None
    withheld = await case.chat.run(turn)
    assert withheld.text is None
    assert withheld.reason == "access_changed"
    assert len(case.seen) == len(case.budget.receipts) == 1


async def test_expired_result_preserves_only_usage_without_another_dispatch(case: Scenario) -> None:
    from datetime import timedelta

    turn = case.turn()
    # The work deadline is tighter than this harness's timeout.
    turn = replace(
        turn, work=replace(turn.work, execution_deadline=datetime.now(UTC) + timedelta(seconds=2))
    )
    case.reply = ChatResponse("Discard this result", "expired", _USAGE)
    result = await case.chat.run(turn)
    assert result.reason == "cancelled"
    assert result.publication is PublicationResultStatus.WITHHELD
    assert case.seen[0].deadline == turn.work.execution_deadline
    assert await case.chat.run(turn) == result
    assert len(case.seen) == 1
    (receipt,) = case.budget.receipts
    assert receipt.amount == Decimal("0.0375")
    assert receipt.usage == _USAGE
