"""PostgreSQL controls the whole delegated action, never just the first leaf."""

import asyncio
from dataclasses import replace
from typing import Any
from uuid import uuid7

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from tests.integration.database.delegation_support import Issuance
from tests.integration.database.watch_support import BASE, MIN, Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene

from dante.modules.integrations.delegation import Receipt, execute_local, inspect_ledger, install
from dante.modules.intelligence.application.delegation import (
    DelegationDeniedError,
    Instruction,
    Leaf,
    Target,
)
from dante.modules.watches.authority import Fence, WorkError

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


class Local:
    """A transactional owner with observable writes. Never uses the user's calendar."""

    def __init__(self, s: Scenario) -> None:
        self.s = s
        self.issuer = Issuance(
            s,
            *(
                Target(
                    family=family,
                    subject=uuid7(),
                    channel=uuid7(),
                    recipient=s.fence.owner.person,
                    indirect=False,
                )
                for family in ("allocate", "prepare")
            ),
        )
        with s.admin() as db:
            db.execute("CREATE TABLE dante.test_allocated(ref uuid PRIMARY KEY)")
            db.execute("GRANT INSERT ON dante.test_allocated TO dante_runtime")
        self.behavior = "complete"

    async def apply(self, db: AsyncSession, fence: Fence, action: Instruction) -> tuple[Leaf, ...]:
        assert fence == self.s.fence
        for leaf in action.leaves:
            await db.execute(
                text("INSERT INTO dante.test_allocated VALUES(:ref)"), {"ref": leaf.ref}
            )
            if self.behavior == "partial":
                return (leaf,)
        if self.behavior == "permission":
            self.issuer.allowed = False
        if self.behavior == "expired":
            self.s.at = action.deadline
        if self.behavior == "crash":
            raise RuntimeError("interrupted")
        return action.leaves

    async def install(self) -> None:
        await install(self.s.factory, self.issuer, self.s.fence, self.issuer.live)

    async def run(self, action: Instruction) -> Receipt:
        return await execute_local(self.s.factory, self.issuer, self.s.fence, action, self)

    def count(self) -> int:
        with self.s.admin() as db:
            row = db.execute("SELECT count(*) FROM dante.test_allocated").fetchone()
            assert row
            return int(row[0])


async def test_last_quota_serializes_two_results_and_replays_only_the_winner(
    scene: Scenario,
) -> None:
    owner = Local(scene)
    issuer = owner.issuer
    await owner.install()
    actions = issuer.issue(), issuer.issue()
    results = await asyncio.gather(*(owner.run(a) for a in actions), return_exceptions=True)
    (winner,) = [r for r in results if isinstance(r, Receipt)]
    (failure,) = [r for r in results if isinstance(r, DelegationDeniedError)]
    assert str(failure) == "quota_exhausted"
    assert issuer.balances() == [(0, 2), (0, 4)]
    assert await owner.run(winner.action) == winner
    with pytest.raises(DelegationDeniedError, match="intent_conflict"):
        await owner.run(winner.action.model_copy(update={"basis": uuid7()}))
    with pytest.raises(DelegationDeniedError, match="member_reuse"):
        await owner.run(winner.action.model_copy(update={"command": uuid7()}))
    issuer.revise(state="suspended")
    await owner.install()
    with pytest.raises(DelegationDeniedError, match="not_authorized"):
        await owner.run(issuer.issue())
    issuer.revise(state="active")
    await owner.install()
    with pytest.raises(DelegationDeniedError, match="quota_exhausted"):
        await owner.run(issuer.issue())
    issuer.revise(state="revoked")
    await owner.install()
    assert await owner.run(winner.action) == winner
    issuer.expose = False
    with pytest.raises(DelegationDeniedError, match="not_visible"):
        await owner.run(winner.action)
    issuer.revise(state="active")
    with pytest.raises(DelegationDeniedError, match="revision_conflict"):
        await owner.install()
    assert owner.count() == 2


@pytest.mark.parametrize("reason", ["partial", "permission", "expired", "crash"])
async def test_owner_failure_cannot_leave_one_leaf_or_a_spent_reservation(
    scene: Scenario, reason: str
) -> None:
    owner = Local(scene)
    await owner.install()
    action = owner.issuer.issue().model_copy(update={"deadline": BASE + MIN})
    owner.behavior = reason
    with pytest.raises(RuntimeError if reason == "crash" else DelegationDeniedError):
        await owner.run(action)
    assert owner.count() == 0
    assert not owner.issuer.balances()
    owner.behavior = "complete"
    owner.issuer.allowed = True
    assert (await owner.run(owner.issuer.issue())).state == "spent"
    assert owner.count() == 2


async def test_stale_history_and_redefined_period_cannot_reset_consumption(scene: Scenario) -> None:
    owner = Local(scene)
    issuer = owner.issuer
    await owner.install()
    await owner.run(issuer.issue())
    with pytest.raises(WorkError, match="stale_generation"):
        await execute_local(
            scene.factory, issuer, replace(scene.fence, generation=2), issuer.issue(), owner
        )
    original = issuer.live
    issuer.revise(zone="UTC")
    with pytest.raises(DelegationDeniedError, match="revision_conflict"):
        await owner.install()
    issuer.live = original
    issuer.revise(limits=original.limits[1:])
    with pytest.raises(DelegationDeniedError, match="revision_conflict"):
        await owner.install()
    issuer.live = original
    outsider = uuid7()
    issuer.revise(owner=(uuid7(), outsider), beneficiary=outsider)
    with pytest.raises(DelegationDeniedError, match="not_issued"):
        await owner.install()
    assert owner.count() == 2
    assert issuer.balances() == [(0, 2), (0, 4)]


async def test_upgrade_preserves_existing_owner_and_does_not_infer_a_grant(
    provisioned_database: Any, alembic_config: Config, monkeypatch: pytest.MonkeyPatch
) -> None:
    await asyncio.to_thread(command.upgrade, alembic_config, "20261229_238")
    async with owner_scene(provisioned_database, monkeypatch) as s:
        watch = await s.submit(await s.envelope())
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
        await asyncio.to_thread(command.upgrade, alembic_config, "head")
        owner = Local(s)
        with s.admin() as db:
            assert db.execute("SELECT watch_ref FROM dante.private_watch").fetchall() == [
                (watch.watch,)
            ]
            assert db.execute("SELECT count(*) FROM dante.delegation_record").fetchone() == (0,)
        with pytest.raises(DelegationDeniedError, match="unknown_grant"):
            await owner.run(owner.issuer.issue())
        await owner.install()
        assert (await owner.run(owner.issuer.issue())).state == "spent"


@pytest.mark.parametrize("damage", ["balance", "member", "history"])
async def test_restart_rejects_missing_or_inconsistent_quota_evidence(
    scene: Scenario, damage: str
) -> None:
    owner = Local(scene)
    await owner.install()
    await owner.run(owner.issuer.issue())
    ref = owner.issuer.live.ref
    await scene.factory.kw["bind"].dispose()
    assert (await inspect_ledger(scene.factory, owner.issuer, scene.fence, ref)).actions == 1
    with scene.admin() as db:
        if damage == "balance":
            db.execute("""UPDATE dante.delegation_record SET payload=jsonb_set(payload,'{spent}','0')
                       WHERE kind='BALANCE' """)
        elif damage == "history":
            db.execute(
                "UPDATE dante.delegation_record SET history_ref=%s WHERE kind='USE'", (uuid7(),)
            )
        else:
            db.execute("DELETE FROM dante.delegation_record WHERE kind='MEMBER'")
    with pytest.raises(
        DelegationDeniedError, match=r"incompatible_history|unbalanced_reservations"
    ):
        await inspect_ledger(scene.factory, owner.issuer, scene.fence, ref)
    assert owner.count() == 2


async def test_civil_rollover_reopens_only_the_daily_limit_and_never_resets_total(
    scene: Scenario,
) -> None:
    owner = Local(scene)
    issuer = owner.issuer
    issuer.live = issuer.live.model_copy(update={"zone": "Pacific/Tarawa"})
    await owner.install()
    await owner.run(issuer.issue())
    scene.at = BASE + 59 * MIN
    with pytest.raises(DelegationDeniedError, match="quota_exhausted"):
        await owner.run(issuer.issue())
    scene.at += MIN
    with pytest.raises(DelegationDeniedError, match="quota_exhausted"):
        await owner.run(issuer.issue())
    assert issuer.balances() == [(0, 2), (0, 4)]
    action = issuer.issue()
    smaller = tuple(leaf.model_copy(update={"units": 1}) for leaf in action.leaves)
    await owner.run(action.model_copy(update={"leaves": smaller}))
    assert issuer.balances() == [(0, 2), (0, 2), (0, 6)]
    assert owner.count() == 4


@pytest.mark.parametrize("size", [2, 128])
async def test_quota_queries_are_batched_independently_of_action_size(
    scene: Scenario, size: int
) -> None:
    from sqlalchemy import event
    from sqlalchemy.ext.asyncio import AsyncEngine

    owner = Local(scene)
    template = owner.issuer.live.rules[0].target
    owner.issuer = Issuance(
        scene, *(template.model_copy(update={"subject": uuid7()}) for _ in range(size))
    )
    terms = owner.issuer.live
    effects, units = terms.limits
    units = units.model_copy(update={"per_action": 2 * size, "maximum": 2 * size})
    owner.issuer.live = terms.model_copy(update={"limits": (effects, units)})
    await owner.install()
    action = owner.issuer.issue()
    async with scene.factory() as db:
        engine = db.bind
        assert isinstance(engine, AsyncEngine)
    calls: list[str] = []

    def capture(conn: Any, cursor: Any, sql: str, *args: Any) -> None:
        if "FROM dante.delegation_record" in sql and "FOR UPDATE" in sql:
            calls.append(sql)

    event.listen(engine.sync_engine, "before_cursor_execute", capture)
    try:
        first = await owner.run(action)
        assert len(calls) == 4
        calls.clear()
        assert await owner.run(action) == first
        assert len(calls) == 1
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", capture)
    assert owner.count() == size
    assert owner.issuer.balances() == [(0, size), (0, 2 * size)]
