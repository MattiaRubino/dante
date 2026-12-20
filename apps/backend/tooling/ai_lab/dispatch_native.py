"""Synthetic server-resolved jobs. No text parsing, model, persistence or Timeline access."""

import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from random import Random
from time import monotonic
from uuid import uuid7

from dante.modules.intelligence.application.attempts import SimulationBudget
from dante.modules.intelligence.application.dialogue import Access, Dialogue, Limits, Scope, Turn
from dante.modules.intelligence.application.dispatch import Policy, Resolution
from dante.modules.intelligence.application.model_access import ModelAccessRuntime
from dante.modules.intelligence.contracts.model_access import ConversationExchange
from dante.modules.intelligence.contracts.work import WorkContract
from dante.modules.temporal.plan_candidate_solver import (
    CENTER_INDEX,
    GRID_SIZE,
    select_nearby_indices,
)
from tooling.ai_lab.routes import candidate, tariff


@dataclass(frozen=True)
class Grid:
    allowed: tuple[int, ...]
    count: int
    complete: bool = True


def plan(job: Grid) -> Resolution:
    if not job.complete:
        return Resolution("abstain")
    answer = select_nearby_indices(job.allowed, limit=job.count)
    if answer.status == "INFEASIBLE":
        return Resolution("native", "[]")
    if answer.status != "OPTIMAL":
        return Resolution("abstain")
    return Resolution("native", json.dumps(answer.indices))


async def benchmark(size: int = 256) -> dict[str, int | float]:
    rng = Random(625)  # noqa: S311 - reproducible synthetic grids
    jobs = [
        Grid((), 3),
        Grid((0, GRID_SIZE - 1), 1),
        Grid((CENTER_INDEX,), 3),
        Grid((1,), 1, False),
    ]
    for _ in range(size):
        slots = tuple(sorted(rng.sample(range(GRID_SIZE), rng.randrange(GRID_SIZE + 1))))
        jobs.append(Grid(slots, rng.randrange(1, 4)))
    store = {}
    turns = []
    deadline = datetime.now(UTC) + timedelta(seconds=60)
    for job in jobs:
        scope = Scope(uuid7(), uuid7())
        work = WorkContract(
            uuid7(),
            1,
            "nearby",
            "dialogue",
            str(scope.account),
            str(scope.account),
            "synthetic-chat",
            ("dialogue",),
            deadline,
        )
        store[(scope, work.work_id, work.revision)] = job
        turns.append(Turn(scope, uuid7(), 1, work, "Synthetic grid", local_only=True))

    def resolve(t: Turn, _history: tuple[ConversationExchange, ...]) -> Resolution:
        return plan(store[(t.scope, t.work.work_id, t.work.revision)])

    budget = SimulationBudget(Decimal(0), tariff("luna"))
    session = Dialogue(
        ModelAccessRuntime(candidate("luna"), {}),
        budget,
        Limits(4096, 256, 8192, Decimal(0)),
        lambda t: Access(t.scope, t.work.work_id, 1, deadline, 1, frozenset(), frozenset()),
        lambda *_: False,
        policy=Policy("synthetic-grid-1", resolve, ()),
    )
    start = monotonic()
    expected = [
        sorted(job.allowed, key=lambda x: (abs(x - CENTER_INDEX), x))[: job.count]
        if job.complete
        else None
        for job in jobs
    ]
    native_ms = (monotonic() - start) * 1000
    start = monotonic()
    for turn, reference in zip(turns, expected, strict=True):
        result = await session.run(turn)
        if reference is None:
            if result.reason != "abstain" or result.text is not None:
                raise ValueError("unverified availability")
        elif result.reason != "native" or not result.text or json.loads(result.text) != reference:
            raise ValueError("unexpected solution")
    if budget.receipts:
        raise ValueError("unexpected model dispatch")
    return {
        "jobs": len(turns),
        "decisions": len(turns) - 1,
        "abstentions": 1,
        "model_calls": 0,
        "sort_only_ms": native_ms,
        "dialogue_with_solver_ms": (monotonic() - start) * 1000,
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(benchmark())))  # noqa: T201
