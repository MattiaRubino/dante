"""A serializable abort retries the entire hard-delete transaction, not its statement."""

from __future__ import annotations

from collections.abc import Awaitable
from types import SimpleNamespace
from typing import cast
from uuid import uuid4

import pytest
from fastapi import Request, Response
from sqlalchemy.exc import OperationalError

from dante.context.contracts import DanteContext
from dante.modules.temporal.activity_inspector_api import (
    ActivityHardDeleteCommand,
    ActivityHardDeleteResponse,
    delete_self_activity_hard,
)
from dante.modules.temporal.reality_objective_api import (
    TemporalHardDeleteCommand,
    TemporalHardDeleteResult,
    _hard_delete_serialization_edge,
    apply_temporal_hard_deletion,
)
from dante.platform.http.problem import ProblemError


class _SqlStateError(Exception):
    diag: SimpleNamespace

    def __init__(self, code: str) -> None:
        super().__init__("redacted database diagnostic")
        self.sqlstate = code


class _Transaction:
    def __init__(self, outcomes: list[int | Exception], calls: list[dict[str, object]]) -> None:
        self.outcomes = outcomes
        self.calls = calls

    async def __aenter__(self) -> _Transaction:
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    def begin(self) -> _Transaction:
        return self

    async def execute(self, *_: object) -> None:
        return None

    async def scalar(self, _statement: object, parameters: dict[str, object]) -> int:
        self.calls.append(parameters)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _error(code: str) -> OperationalError:
    return OperationalError("redacted statement", {}, _SqlStateError(code))


@pytest.mark.parametrize(
    ("context", "edge"),
    [
        (
            'SQL statement "SELECT 1,child.ctid FROM dante.session AS child '
            'JOIN dante.native_address AS parent ON child.session_ref=parent.native_ref"',
            "dante.session->dante.native_address",
        ),
        (
            'SQL statement "SELECT 1,child.ctid FROM session AS child '
            'JOIN native_address AS parent ON child.session_ref=parent.native_ref"',
            "dante.session->dante.native_address",
        ),
        (
            'SQL statement "SELECT 1,address.ctid FROM dante.scoped_address AS address '
            'JOIN dante.schedule AS item ON item.schedule_ref=address.scoped_ref"',
            "dante.scoped_address->dante.schedule",
        ),
        ('SQL statement "SELECT personal.email FROM users"', "unknown"),
    ],
)
def test_serialization_diagnostic_logs_only_graph_relation_names(context: str, edge: str) -> None:
    original = _SqlStateError("40001")
    original.diag = SimpleNamespace(context=context)
    error = OperationalError("redacted statement", {}, original)
    assert _hard_delete_serialization_edge(error) == edge


@pytest.mark.parametrize(
    ("endpoint", "outcomes", "expected_status"),
    [
        ("activity", [_error("40001"), 2], None),
        ("activity", [_error("40001")] * 3, 503),
        ("activity", [_error("23505")], 503),
        ("temporal", [_error("40001"), 2], None),
        ("temporal", [_error("40001")] * 3 + [2], None),
        ("temporal", [_error("40001")] * 4, 503),
        ("temporal", [_error("23505")], 409),
    ],
)
@pytest.mark.asyncio
async def test_hard_delete_retries_only_serialization_abort_with_same_cas(
    endpoint: str,
    outcomes: list[int | Exception],
    expected_status: int | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    delays: list[float] = []

    async def record_delay(seconds: float) -> None:
        delays.append(seconds)

    monkeypatch.setattr("dante.modules.temporal.reality_objective_api.asyncio.sleep", record_delay)
    attempts: list[dict[str, object]] = []
    transactions: list[_Transaction] = []
    remaining = outcomes.copy()

    def session_factory() -> _Transaction:
        transaction = _Transaction(remaining, attempts)
        transactions.append(transaction)
        return transaction

    actor, ref = uuid4(), uuid4()
    context = cast(DanteContext, SimpleNamespace(self_person_ref=actor))
    request = cast(
        Request,
        SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    database_runtime=SimpleNamespace(session_factory=session_factory)
                )
            )
        ),
    )
    fingerprint = "a" * 64
    operation: Awaitable[ActivityHardDeleteResponse | TemporalHardDeleteResult]
    if endpoint == "activity":
        operation = delete_self_activity_hard(
            ref,
            ActivityHardDeleteCommand(expected_session_fingerprint=fingerprint),
            context,
            request,
            Response(),
        )
    else:
        operation = apply_temporal_hard_deletion(
            ref,
            TemporalHardDeleteCommand(scope="activity_series", expected_fingerprint=fingerprint),
            context,
            request,
            Response(),
        )
    if expected_status is None:
        result = await operation
        assert result.deleted_rows == 2
    else:
        with pytest.raises(ProblemError) as raised:
            await operation
        assert raised.value.status == expected_status
    assert len(transactions) == len(outcomes)
    assert len(attempts) == len(outcomes)
    assert all(parameters == attempts[0] for parameters in attempts)
    assert attempts[0]["fingerprint"] == fingerprint
    if endpoint == "temporal":
        assert delays == [0.5 * (2**attempt) for attempt in range(len(outcomes) - 1)]
