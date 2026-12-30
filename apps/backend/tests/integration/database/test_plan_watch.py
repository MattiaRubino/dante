"""One-shot private plan alerts on PostgreSQL. Only source, issuer and time are injected."""

import asyncio
from dataclasses import replace
from threading import Event
from uuid import UUID, uuid7

import pytest
from tests.integration.database.watch_support import (
    MIN,
    Scenario,
    plan_source,
)
from tests.integration.database.watch_support import (
    PlanSource as Source,
)
from tests.integration.database.watch_support import (
    plan_request as request,
)
from tests.integration.database.watch_support import scene as scene
from tests.integration.temporal.support.life_area import ensure_test_life_area

from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.course_plan import Problem, Result
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.modules.watches import plan_watch as plans
from dante.modules.watches import recovery
from dante.modules.watches.authority import Fence, Owner, WorkError
from dante.platform.http.problem import ProblemError

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


@pytest.fixture
def source(scene: Scenario, monkeypatch: pytest.MonkeyPatch) -> Source:
    return plan_source(scene, monkeypatch)


async def test_unclear_change_keeps_current_plan_without_a_watch(source: Source) -> None:
    for count, active, prep in ((1, 29, 0), (2, 60, 10), (3, 47, 6), (5, 30, 3)):
        original = request(source.scene, count, active, prep)
        for ambiguous, expected in ((True, "clarify"), (False, "current")):
            source.item = replace(
                original,
                terms=replace(original.terms, condition=None if ambiguous else "all_sittings"),
                closures=(),
            )
            response = await plans.admit(source.panel, source.ref, source.read)
            assert response.state == expected
            assert response.offer is None
            assert response.plan
            assert response.plan.active == count * active
            assert response.plan.occupied == count * (active + prep)
    with source.scene.admin() as db:
        assert db.execute("SELECT count(*) FROM dante.plan_watch").fetchone() == (0,)


async def test_one_publication_survives_races_and_never_adopts(
    source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    s = source.scene
    confirmation = await source.activate()
    assert (
        await plans.admit(source.panel, source.ref, source.read, confirm=confirmation)
    ).state == "active"
    assert (await source.tick()).state == "waiting"
    s.at += 15 * MIN
    source.item = replace(source.item, revision=uuid7())
    assert (await source.tick()).state == "active"
    source.item = replace(source.item, revision=uuid7(), closures=())
    assert (await source.tick()).state == "waiting"
    s.at += 15 * MIN
    calls = []
    calculate = plans._calculate

    def counted(problem: Problem, end: float) -> Result:
        calls.append(problem.revision)
        return calculate(problem, end)

    monkeypatch.setattr(plans, "_calculate", counted)
    results = await asyncio.gather(*(source.tick() for _ in range(4)))
    receipts = [r.receipt for r in results if r.receipt]
    assert len(receipts) == len(calls) == 1
    assert (await source.tick()).receipt is None
    with s.admin() as db:
        assert db.execute("select state,position,card_ref from dante.plan_watch").fetchall() == [
            ("PUBLISHED", 2, receipts[0])
        ]
        assert db.execute("select count(*) from dante.private_watch").fetchone() == (0,)
        assert db.execute("select count(*) from dante.schedule").fetchone() == (0,)
    fresh = Source(s, source.item)
    card = await plans.consult(fresh.panel, source.ref, fresh.read)
    assert card.receipt == receipts[0]
    assert card.plan
    assert card.plan.active == 120
    assert card.plan.occupied == 140
    assert len(card.plan.sittings) == 2
    slot = card.plan.sittings[-1]
    await TemporalActivityApplication(s.factory).create_activity_with_schedule(
        self_person_ref=s.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(s.db, s.ctx.self_person_ref),
        operation_id=f"watch:{uuid7()}",
        title="Block",
        placement=AbsoluteIntervalPlacement(slot.start, slot.end),
    )
    assert (await plans.consult(fresh.panel, source.ref, fresh.read)).state == "unavailable"
    assert (await plans.stop(source.panel, source.ref)).state == "published"
    assert (await fresh.tick()).receipt is None


async def test_invalid_confirmation_and_inconclusive_source_never_arm(source: Source) -> None:
    s = source.scene
    original = source.item
    with pytest.raises(WorkError, match="confirmation_required"):
        await plans.admit(source.panel, source.ref, source.read, confirm=uuid7())
    for p in (
        replace(original.profile, capacity=4),
        replace(original.profile, check=False),
        replace(original.profile, revoked=True),
        replace(original.profile, publish=False),
    ):
        source.item = replace(original, profile=p)
        assert (await plans.admit(source.panel, source.ref, source.read)).state == "unavailable"
    source.item = original
    assert (
        await plans.admit(source.panel, source.ref, source.read, seconds=1e-10)
    ).state == "unknown"
    offer = (await plans.admit(source.panel, source.ref, source.read)).offer
    assert offer
    source.item = replace(original, confirmation=offer, terms=replace(original.terms, cadence=1800))
    with pytest.raises(WorkError, match="confirmation_required"):
        await plans.admit(source.panel, source.ref, source.read, confirm=offer)
    source.item = replace(original, confirmation=offer, closures=())
    assert (
        await plans.admit(source.panel, source.ref, source.read, confirm=offer)
    ).state == "current"
    with s.admin() as db:
        assert db.execute("select count(*) from dante.plan_watch").fetchone() == (0,)


async def test_stop_and_expiry_dominate_a_late_result(source: Source) -> None:
    s = source.scene
    await source.activate()
    s.at += 15 * MIN
    original = source.item
    source.item = replace(
        original,
        terms=replace(original.terms, target=replace(original.terms.target, method=uuid7())),
    )
    with pytest.raises(WorkError, match="not_permitted"):
        await source.tick()
    source.item = replace(original, closures=())
    source.enabled = False
    with pytest.raises(WorkError, match="unavailable"):
        await source.tick()
    assert (await plans.stop(source.panel, source.ref)).state == "stopped"
    source.enabled = True
    assert (await source.tick()).state == "stopped"
    source.item = request(s, 3, 33, 7)
    await source.activate()
    source.item = replace(source.item, closures=())
    s.at = source.item.terms.deadline
    assert (await source.tick()).state == "expired"
    with s.admin() as db:
        assert db.execute("select count(card_ref) from dante.plan_watch").fetchone() == (0,)


async def test_stop_commits_while_solver_runs_without_holding_owner_lock(
    source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    await source.activate()
    source.item = replace(source.item, closures=())
    source.scene.at += 15 * MIN
    ready, release = Event(), Event()
    calculate = plans._calculate

    def pause(problem: Problem, end: float) -> Result:
        result = calculate(problem, end)
        assert result.witness
        ready.set()
        assert release.wait(5)
        return result

    monkeypatch.setattr(plans, "_calculate", pause)
    runner = asyncio.create_task(source.tick())
    try:
        assert await asyncio.to_thread(ready.wait, 5)
        assert (await source.tick()).state == "waiting"
        assert (await plans.stop(source.panel, source.ref)).state == "stopped"
    finally:
        release.set()
        answer = await runner
    assert answer.state == "stopped"
    assert answer.receipt is None
    with source.scene.admin() as db:
        assert db.execute("select state,position,card_ref from dante.plan_watch").fetchone() == (
            "STOPPED",
            1,
            None,
        )


async def test_withdrawal_after_flush_discards_publication_without_reusing_check(
    source: Source,
) -> None:
    await source.activate()
    s = source.scene
    source.item = replace(source.item, closures=())
    s.at += 15 * MIN
    reads = 0

    def withdraw(fence: Fence, ref: UUID) -> plans.Sample | None:
        nonlocal reads
        reads += 1
        if reads == 3:
            source.item = replace(source.item, profile=replace(source.item.profile, revoked=True))
        return source.read(fence, ref)

    with pytest.raises(WorkError, match="stale_sample"):
        await plans.sample(s.factory, source, s.fence, source.ref, withdraw)
    assert reads == 3
    with s.admin() as db:
        assert db.execute("select state,position,card_ref from dante.plan_watch").fetchone() == (
            "ACTIVE",
            1,
            None,
        )
    assert (await source.tick()).state == "waiting"
    s.at += 15 * MIN
    with pytest.raises(WorkError, match="not_permitted"):
        await source.tick()


async def test_private_plan_needs_live_exposure_but_no_browser_for_sampling(source: Source) -> None:
    s = source.scene
    await source.activate()
    s.at += 15 * MIN
    source.item = replace(source.item, closures=())
    with s.admin() as db:
        db.execute(
            "UPDATE dante.auth_session SET revoked_at=clock_timestamp(),revocation_reason_code='logout' WHERE auth_session_ref=%s",
            (s.ctx.principal.auth_session_ref,),
        )
    assert (await source.tick()).state == "published"
    with pytest.raises(ProblemError):
        await plans.consult(source.panel, source.ref, source.read)
    with pytest.raises(ProblemError):
        await plans.stop(source.panel, source.ref)


async def test_incompatible_source_stale_clock_and_inconsistent_receipt(source: Source) -> None:
    s = source.scene
    original = source.item
    for other in (
        replace(original, fence=replace(s.fence, history=uuid7())),
        replace(original, fence=replace(s.fence, owner=Owner(uuid7(), s.ctx.self_person_ref))),
        replace(original, observed=s.at + MIN),
        replace(original, until=s.at),
    ):
        source.item = other
        with pytest.raises(WorkError, match="unavailable"):
            await plans.admit(source.panel, source.ref, source.read)
    source.item = original
    await source.activate()
    s.at += 45 * MIN
    source.item = replace(source.item, closures=())
    s.trusted = False
    with pytest.raises(WorkError, match="unproven_history"):
        await source.tick()
    s.trusted = True
    assert (await source.tick()).state == "published"
    with s.admin() as db:
        assert db.execute("select position from dante.plan_watch").fetchone() == (3,)
        db.execute("update dante.plan_watch set basis_ref=%s", (uuid7(),))
    assert (await plans.consult(source.panel, source.ref, source.read)).state == "unavailable"
    assert (await source.tick()).receipt is None
    with s.admin() as db:
        db.execute("UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1")
    async with s.factory.begin() as session:
        with pytest.raises(WorkError, match="invalid_plan_history"):
            await recovery.read_isolated(session, s.fence.owner, s.fence.epoch)


@pytest.mark.parametrize("when", ["before", "during", "stop"])
async def test_existing_plan_keeps_covered_followup_when_new_work_is_disabled(
    source: Source, monkeypatch: pytest.MonkeyPatch, when: str
) -> None:
    from dante.modules.intelligence.adapters.outbound.model import home

    s = source.scene
    confirmation = await source.activate()
    monkeypatch.setattr(home, "LIMIT", 0)
    monkeypatch.setenv("DANTE_UAT_CHAT_ENABLED", "0")
    original = source.item
    restricted = replace(original.profile, admit=False)
    source.item = replace(original, profile=restricted)
    other = request(s, 3, 41, 7)
    blocked = Source(s, replace(other, profile=replace(other.profile, admit=False)))
    assert (await plans.admit(blocked.panel, blocked.ref, blocked.read)).state == "unavailable"
    assert (
        await plans.admit(source.panel, source.ref, source.read, confirm=confirmation)
    ).state == "active"
    if when == "stop":
        assert (await plans.stop(source.panel, source.ref)).state == "stopped"
        s.at += 15 * MIN
        assert (await source.tick()).state == "stopped"
        return
    s.at += 15 * MIN
    for invalid in (
        replace(restricted, capacity=4),
        replace(restricted, check=False),
        replace(restricted, revoked=True),
        replace(restricted, source="REMOVED"),
        replace(restricted, publish=False),
        replace(restricted, cadence_minutes=10),
    ):
        source.item = replace(original, closures=(), profile=invalid)
        with pytest.raises(WorkError, match="not_permitted"):
            await source.tick()
    source.item = replace(
        original, closures=(), profile=original.profile if when == "during" else restricted
    )
    reads = 0

    def current(fence: Fence, ref: UUID) -> plans.Sample | None:
        nonlocal reads
        reads += 1
        if reads == 2:
            source.item = replace(source.item, profile=restricted)
        return source.read(fence, ref)

    receipt = await plans.sample(s.factory, source, s.fence, source.ref, current)
    assert receipt.state == "published"
    assert receipt.receipt
    assert (await plans.consult(source.panel, source.ref, source.read)).receipt == receipt.receipt
    assert (await source.tick()).receipt is None
    with s.admin() as db:
        assert db.execute("SELECT position,state FROM dante.plan_watch").fetchall() == [
            (1, "PUBLISHED")
        ]
        assert db.execute("SELECT count(*) FROM dante.chat_attempt").fetchone() == (0,)


async def test_incompatible_worker_cannot_consume_existing_plan_position(source: Source) -> None:
    s = source.scene
    await source.activate()
    s.at += 15 * MIN
    source.item = replace(source.item, closures=())

    def forbidden(fence: Fence, ref: UUID) -> plans.Sample | None:
        raise AssertionError("an incompatible worker cannot read the source")

    incompatible = replace(s.fence, version=s.fence.version + 1)
    with pytest.raises(WorkError, match="stale_generation"):
        await plans.sample(s.factory, source, incompatible, source.ref, forbidden)
    with s.admin() as db:
        assert db.execute("SELECT position,state FROM dante.plan_watch").fetchall() == [
            (0, "ACTIVE")
        ]
    assert (await source.tick()).state == "published"
    assert (await source.tick()).receipt is None
