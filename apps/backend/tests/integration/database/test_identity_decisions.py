"""PK86/89. Synthetic native producer, real owner, session, transactions and index."""

import asyncio
from dataclasses import dataclass, replace
from uuid import UUID, uuid7

import pytest
from psycopg import sql
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from tests.integration.database.watch_support import Scenario, owner_scene
from tests.integration.database.watch_support import scene as scene

from dante.modules.memory.contributions import Scope
from dante.modules.memory.identity_decisions import Decision, Population, Withdrawal, apply, rebuild
from dante.modules.memory.owner import MemoryConflictError, locked
from dante.modules.memory.source_identity import Card, Cut, Key, Kind, Link

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


@dataclass
class Source:
    """Immutable original records, durable membership and receipts per fixture."""

    initial: Population
    catalog: dict[UUID, Decision]

    async def read(self, db: AsyncSession, expected: Cut) -> Population:
        row = (
            await db.execute(
                text("SELECT * FROM native.population WHERE account=:a AND person=:p"),
                {"a": expected.scope.account, "p": expected.scope.person},
            )
        ).one()
        cut = replace(self.initial.cut, revision=row.revision)
        active = []
        for key in row.links:
            original = self.catalog[key]
            assert isinstance(original, Link)
            active.append(replace(original, cut=cut))
        return Population(
            cut,
            tuple(replace(card, cut=cut) for card in self.initial.cards),
            tuple(active),
            frozenset(row.proofs),
        )

    async def receipt(self, db: AsyncSession, expected: Cut, key: UUID) -> Decision | None:
        applied = await db.scalar(
            text("SELECT :key = ANY(receipts) FROM native.population"), {"key": key}
        )
        return self.catalog[key] if applied else None

    async def commit_change(self, db: AsyncSession, change: Decision, updated: Population) -> bool:
        key = change.request if isinstance(change, Withdrawal) else change.decision
        assert self.catalog.setdefault(key, change) == change
        return bool(
            await db.scalar(
                text("""UPDATE native.population
            SET revision=:new, links=CAST(:links AS uuid[]), proofs=CAST(:proofs AS uuid[]),
                receipts=array_append(receipts,:key), representatives=NULL
            WHERE revision=:old RETURNING true"""),
                {
                    "new": updated.cut.revision,
                    "old": change.cut.revision,
                    "links": [item.decision for item in updated.links],
                    "proofs": list(updated.evidence),
                    "key": key,
                },
            )
        )

    async def publish(
        self, db: AsyncSession, expected: Cut, representatives: dict[Key, Key]
    ) -> bool:
        ids = [representatives[c.key].native for c in self.initial.cards]
        return bool(
            await db.scalar(
                text("""UPDATE native.population SET representatives=CAST(:ids AS uuid[])
                 WHERE revision=:revision RETURNING true"""),
                {"ids": ids, "revision": expected.revision},
            )
        )

    async def snapshot(self, s: Scenario) -> tuple[Population, list[UUID] | None]:
        async with s.factory.begin() as db:
            return await self.read(db, self.initial.cut), await db.scalar(
                text("SELECT representatives FROM native.population")
            )

    async def refresh(self, s: Scenario, expected: Cut) -> None:
        async with s.factory.begin() as db:
            await rebuild(db, s.ctx, 3600, self, expected, limit=8)


async def prepare(s: Scenario, *, veto: bool) -> tuple[Source, Link, Link]:
    assert s.db.name.startswith("dante_test_")
    async with s.factory.begin() as db:
        role = await db.scalar(text("SELECT current_user"))
        owner = await locked(db, s.ctx)
        scope = Scope(owner.account_ref, owner.self_person_ref, owner.memory_generation, uuid7())
    cut = Cut(scope, uuid7(), uuid7(), True)
    producer = uuid7()
    cards = tuple(
        Card(cut, Key(Kind.WORK, producer, uuid7(), uuid7()), uuid7(), ("same title",))
        for _ in range(3)
    )
    a, b, c = (card.key for card in cards)
    proofs = [uuid7() for _ in range(3)]
    ac = Link(cut, uuid7(), a, c, False, frozenset({proofs[0]}))
    ab = Link(cut, uuid7(), a, b, True, frozenset({proofs[1]}))
    bc = Link(cut, uuid7(), b, c, True, frozenset({proofs[2]}))
    state = Population(cut, cards, (ac,) if veto else (), frozenset(proofs))
    with s.admin() as conn:
        conn.execute("CREATE SCHEMA native")
        conn.execute("""CREATE TABLE native.population (
            account uuid, person uuid, revision uuid PRIMARY KEY, links uuid[] NOT NULL,
            proofs uuid[] NOT NULL, receipts uuid[] NOT NULL, representatives uuid[])""")
        conn.execute(
            "INSERT INTO native.population VALUES (%s,%s,%s,%s,%s,'{}',NULL)",
            (
                scope.account,
                scope.person,
                cut.revision,
                [item.decision for item in state.links],
                proofs,
            ),
        )
        conn.execute(sql.SQL("GRANT USAGE ON SCHEMA native TO {}").format(sql.Identifier(role)))
        conn.execute(
            sql.SQL("GRANT SELECT, UPDATE ON native.population TO {}").format(sql.Identifier(role))
        )
    return Source(state, {ac.decision: ac}), ab, bc


async def edit(s: Scenario, source: Source, change: Decision, limit: int = 8) -> bool:
    async with s.factory.begin() as db:
        return await apply(db, s.ctx, 3600, source, change, limit=limit)


@pytest.mark.parametrize("reverse", [False, True])
async def test_two_editors_never_join_separated_members(scene: Scenario, reverse: bool) -> None:
    s = scene
    source, ab, bc = await prepare(s, veto=True)
    first, second = (bc, ab) if reverse else (ab, bc)
    started: asyncio.Future[int] = asyncio.get_running_loop().create_future()

    async def competitor() -> None:
        async with s.factory.begin() as db:
            started.set_result(
                int((await db.execute(text("SELECT pg_backend_pid()"))).scalar_one())
            )
            await apply(db, s.ctx, 3600, source, second, limit=8)

    async with asyncio.timeout(10):
        async with s.factory.begin() as db:
            assert await apply(db, s.ctx, 3600, source, first, limit=8)
            pending = asyncio.create_task(competitor())
            pid = await started
            while not await db.scalar(
                text("SELECT pg_backend_pid() = ANY(pg_blocking_pids(:pid))"), {"pid": pid}
            ):
                if pending.done():
                    await pending
                    pytest.fail("the competitor did not wait")
                await asyncio.sleep(0.01)
        with pytest.raises(MemoryConflictError):
            await pending
    state, index = await source.snapshot(s)
    assert index is None
    assert state.cut != first.cut
    assert {e.decision for e in state.links if e.same} == {first.decision}
    with pytest.raises(ValueError, match="transitive veto"):
        await edit(s, source, replace(second, cut=state.cut))
    assert not await edit(s, source, first)
    with pytest.raises(MemoryConflictError):
        await edit(s, source, replace(first, left=first.right, right=first.left))
    with pytest.raises(MemoryConflictError):
        await edit(
            s,
            source,
            replace(first, cut=state.cut, decision=uuid7(), left=first.right, right=first.left),
        )
    await source.refresh(s, state.cut)
    final, ids = await source.snapshot(s)
    assert final == state
    assert ids
    assert len(set(ids)) == 2
    assert ids[0] != ids[2]
    assert (ids[1] == ids[2]) == reverse


async def test_proof_withdrawal_fences_pending_refresh_and_clean_rebuild(scene: Scenario) -> None:
    s = scene
    source, ab, bc = await prepare(s, veto=False)
    assert await edit(s, source, ab)
    partial, _ = await source.snapshot(s)
    assert await edit(s, source, replace(bc, cut=partial.cut))
    state, _ = await source.snapshot(s)
    await source.refresh(s, state.cut)
    before, ids = await source.snapshot(s)
    assert before == state
    assert ids
    assert len(set(ids)) == 1
    change = Withdrawal(state.cut, uuid7(), next(iter(ab.proofs)))

    async def interrupted() -> None:
        async with s.factory.begin() as db:
            assert await apply(db, s.ctx, 3600, source, change, limit=8)
            raise RuntimeError("abort")

    with pytest.raises(RuntimeError, match="abort"):
        await interrupted()
    assert await source.snapshot(s) == (before, ids)

    # Work starts from the old snapshot. Finish only after the withdrawal commits.
    ready, finish = asyncio.Event(), asyncio.Event()

    async def delayed() -> None:
        async with s.factory.begin() as db:
            old = await source.read(db, state.cut)
            assert old == state
            ready.set()
            await finish.wait()
            await rebuild(db, s.ctx, 3600, source, old.cut, limit=8)

    async with asyncio.timeout(10):
        job = asyncio.create_task(delayed())
        try:
            await ready.wait()
            assert await edit(s, source, change)
        finally:
            finish.set()
        with pytest.raises(MemoryConflictError):
            await job
    current, index = await source.snapshot(s)
    assert current.cut != state.cut
    assert index is None
    assert change.proof not in current.evidence
    assert [item.decision for item in current.links] == [bc.decision]
    assert not await edit(s, source, change)
    assert not await edit(s, source, ab)
    with pytest.raises(MemoryConflictError):
        await edit(s, source, replace(ab, decision=uuid7(), cut=current.cut))
    a, b, c = (card.key for card in current.cards)
    clean = [a.native, min(b, c).native, min(b, c).native]
    for _ in range(2):
        await source.refresh(s, current.cut)
        assert await source.snapshot(s) == (current, clean)
    with pytest.raises(MemoryConflictError):
        await source.refresh(s, state.cut)
    assert await source.snapshot(s) == (current, clean)


async def test_only_complete_current_owner_can_decide_or_publish(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, ab, _ = await prepare(scene, veto=True)
    cut = ab.cut
    async with owner_scene(scene.db, monkeypatch) as other:
        with pytest.raises(MemoryConflictError):
            await edit(other, source, ab)
        with pytest.raises(MemoryConflictError):
            await source.refresh(other, cut)
    for stale in (
        replace(cut, complete=False),
        replace(cut, purpose=uuid7()),
        replace(cut, revision=uuid7()),
        replace(cut, scope=replace(cut.scope, generation=cut.scope.generation + 1)),
        replace(cut, scope=replace(cut.scope, work=uuid7())),
    ):
        with pytest.raises(MemoryConflictError):
            await edit(scene, source, replace(ab, cut=stale))
        with pytest.raises(MemoryConflictError):
            await source.refresh(scene, stale)
    with pytest.raises(ValueError, match="budget"):
        await edit(scene, source, ab, limit=4)
    with pytest.raises(ValueError, match="incomplete component"):
        await edit(scene, source, replace(ab, left=replace(ab.left, incarnation=uuid7())))
    assert await source.snapshot(scene) == (source.initial, None)
    veto = source.initial.links[0]
    await source.refresh(scene, cut)
    assert await edit(scene, source, Withdrawal(cut, uuid7(), next(iter(veto.proofs))))
    state, ids = await source.snapshot(scene)
    assert ids is None
    with pytest.raises(MemoryConflictError):
        await source.refresh(scene, state.cut)
    with pytest.raises(MemoryConflictError):
        await edit(scene, source, replace(ab, cut=state.cut))
    # A missing veto basis must not prevent the owner withdrawing further proofs.
    proof = next(iter(ab.proofs))
    assert await edit(scene, source, Withdrawal(state.cut, uuid7(), proof))
    updated, ids = await source.snapshot(scene)
    assert proof not in updated.evidence
    assert ids is None


async def test_lookup_rechecks_eligibility_and_revision_before_delivery(scene: Scenario) -> None:
    from datetime import UTC, datetime, timedelta

    from dante.modules.memory.identity_decisions import lookup
    from dante.modules.memory.source_identity import Choice, Eligibility, Inquiry, Outcome

    source, ab, _ = await prepare(scene, veto=False)
    initial = source.initial
    cut = initial.cut
    now = datetime(2027, 1, 7, tzinfo=UTC)
    q = Inquiry(cut, uuid7(), uuid7(), now, frozenset({Kind.WORK}))
    grants = tuple(
        Eligibility(cut, c.key, c.revision, cut.scope.person, q.role, now, now + timedelta(days=1))
        for c in initial.cards[:2]
    )

    async def eligible(db: AsyncSession, query: Inquiry) -> tuple[Eligibility, ...]:
        assert query == q
        return grants

    async with scene.factory.begin() as db:
        offered = await lookup(
            db, scene.ctx, 3600, source, q, eligible, label="same title", limit=8
        )
        assert offered.outcome is Outcome.AMBIGUOUS
    choice = Choice(offered, initial.cards[0].key)
    async with scene.factory.begin() as db:
        answer = await lookup(
            db, scene.ctx, 3600, source, q, eligible, label="same title", choice=choice, limit=8
        )
        assert answer.outcome is Outcome.TURN
    checks = iter([grants, grants[1:]])

    async def revoked(db: AsyncSession, query: Inquiry) -> tuple[Eligibility, ...]:
        return next(checks)

    async with scene.factory.begin() as db:
        with pytest.raises(MemoryConflictError):
            await lookup(
                db, scene.ctx, 3600, source, q, revoked, label="same title", choice=choice, limit=8
            )
    assert await edit(scene, source, ab)
    async with scene.factory.begin() as db:
        with pytest.raises(MemoryConflictError):
            await lookup(
                db, scene.ctx, 3600, source, q, eligible, label="same title", choice=choice, limit=8
            )


async def test_identity_replay_after_generation_change_never_reopens_source(
    scene: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.integration.database.watch_support import BASE

    from dante.modules.memory.owner import apply as change_memory
    from dante.modules.memory.rules import MemoryChange

    source, first, second = await prepare(scene, veto=False)
    assert await edit(scene, source, first)
    async with scene.factory.begin() as db:
        await change_memory(
            db,
            scene.ctx,
            MemoryChange(
                request=uuid7(), expected=None, zone=scene.ctx.effective_zone_id, action="PAUSE"
            ),
            BASE,
        )

    async def unavailable(*_: object) -> Population:
        pytest.fail("a stale source must not be opened")

    monkeypatch.setattr(source, "read", unavailable)
    assert not await edit(scene, source, first)
    for stale in (
        second,
        replace(first, same=False),
        replace(first, cut=replace(first.cut, purpose=uuid7())),
    ):
        with pytest.raises(MemoryConflictError):
            await edit(scene, source, stale)
