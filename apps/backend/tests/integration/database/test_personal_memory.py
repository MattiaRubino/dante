"""Private memory on disposable PostgreSQL. Only seeding uses the administrator."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

import pytest
from sqlalchemy import select
from tests.integration.database.watch_support import BASE, Scenario
from tests.integration.database.watch_support import scene as scene

from dante.modules.chat.contracts import ChatChange, ChatSend, ChatWindow
from dante.modules.chat.history import change, window
from dante.modules.chat.service import admit
from dante.modules.memory.api import MemoryPage, MemoryQuery, page
from dante.modules.memory.evidence import Checkpoint, rebuild
from dante.modules.memory.owner import (
    MemoryConflictError,
    MemoryResult,
    apply,
    locked,
    selected_rules,
)
from dante.modules.memory.rules import FieldChange, MemoryChange, expiry, resolve
from dante.platform.database.mappings.chat import (
    ActivityPreferenceRow as Rule,
)
from dante.platform.database.mappings.chat import (
    MemorySupportRow as Support,
)

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]
ZONE = "Europe/Rome"
DAY = timedelta(days=1)


def activity(s: Scenario, title: str = "Inglese") -> UUID:
    target = uuid7()
    with s.admin() as conn:
        conn.execute("INSERT INTO dante.activity VALUES (%s)", (target,))
        conn.execute(
            "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
            (target, s.ctx.self_person_ref, title),
        )
    return target


def duration(value: int) -> FieldChange:
    return FieldChange(weekly=False, dimension="minutes", operation="SET", minutes=value)


def edit(target: UUID, expected: UUID | None, *changes: FieldChange) -> MemoryChange:
    return MemoryChange(
        request=uuid7(),
        expected=expected,
        target=target,
        action="EDIT",
        zone=ZONE,
        changes=changes,
        confirm_erasure=any(c.operation in {"REMOVE_OVERRIDE", "RETIRE_BASE"} for c in changes),
        week_end=expiry(BASE, ZONE) if any(c.weekly for c in changes) else None,
    )


async def issue(s: Scenario, q: MemoryChange, at: datetime = BASE) -> MemoryResult:
    async with s.factory.begin() as db:
        return await apply(db, s.ctx, q, at)


async def view(s: Scenario, q: MemoryQuery | None = None, at: datetime = BASE) -> MemoryPage:
    async with s.factory.begin() as db:
        return await page(db, s.ctx, q or MemoryQuery(), at)


async def test_partial_correction_masks_and_removal_preserve_independent_fields(
    scene: Scenario,
) -> None:
    s = scene
    target = activity(s)
    base = await issue(
        s,
        edit(
            target,
            None,
            duration(45),
            FieldChange(weekly=False, dimension="period", operation="SET", period="evening"),
        ),
    )
    week = await issue(
        s,
        edit(
            target,
            base.applied,
            FieldChange(weekly=True, dimension="period", operation="SET", period="morning"),
        ),
    )
    q = edit(target, week.applied, duration(30)).model_copy(update={"effective_from": BASE})
    updated = await issue(s, q, BASE + DAY)
    async with s.factory.begin() as db:
        owner = await locked(db, s.ctx)
        assert owner.memory_paused is None
        rows = await selected_rules(db, owner, [target], BASE + DAY)
        assert resolve(rows, BASE, BASE).values == (45, "morning")
        assert resolve(rows, BASE, BASE + DAY).values == (30, "morning")
        assert resolve(rows, expiry(BASE, ZONE), BASE + DAY).values == (30, "evening")
    mask = await issue(
        s,
        edit(
            target, updated.applied, FieldChange(dimension="period", weekly=True, operation="MASK")
        ),
        BASE + DAY,
    )
    masked = await view(s, at=BASE + DAY)
    fields = masked.entries[0].fields
    assert [(r.minutes, r.masked) for r in fields if r.effective] == [(30, False), (None, True)]
    cleared = await issue(
        s,
        edit(
            target,
            mask.applied,
            FieldChange(dimension="period", weekly=True, operation="REMOVE_OVERRIDE"),
        ),
        BASE + DAY,
    )
    assert [r.period for r in (await view(s, at=BASE + DAY)).entries[0].fields if r.effective] == [
        None,
        "evening",
    ]
    await issue(
        s,
        edit(
            target,
            cleared.applied,
            FieldChange(dimension="period", weekly=False, operation="RETIRE_BASE"),
        ),
        BASE + DAY,
    )
    assert len((await view(s, at=BASE + DAY)).entries[0].fields) == 1


async def test_concurrent_commands_replay_after_forget_and_pause_fence(scene: Scenario) -> None:
    s = scene
    target = activity(s)
    first, second = edit(target, None, duration(45)), edit(target, None, duration(30))
    results = await asyncio.gather(issue(s, first), issue(s, second), return_exceptions=True)
    assert sum(isinstance(x, MemoryConflictError) for x in results) == 1
    winner = first if isinstance(results[0], MemoryResult) else second
    current = await view(s)
    with pytest.raises(MemoryConflictError):
        await issue(s, winner.model_copy(update={"changes": (duration(15),)}))
    pause = await issue(
        s, MemoryChange(request=uuid7(), action="PAUSE", expected=current.revision, zone=ZONE)
    )
    assert (await view(s)).paused
    assert not (await view(s)).entries[0].fields[0].effective
    async with s.factory.begin() as db:
        assert not await selected_rules(db, await locked(db, s.ctx), [target], BASE)
    with pytest.raises(MemoryConflictError):
        await issue(s, edit(target, pause.applied, duration(72)))
    forgotten = await issue(
        s,
        MemoryChange(
            request=uuid7(),
            confirm_erasure=True,
            action="FORGET",
            target=target,
            expected=pause.applied,
            zone=ZONE,
        ),
    )
    replay = await issue(s, winner)
    assert replay.replay
    assert replay.applied == current.revision
    assert replay.current == forgotten.applied
    assert (await view(s)).entries == []
    assert (await view(s)).paused
    await issue(
        s, MemoryChange(request=uuid7(), action="RESUME", expected=forgotten.applied, zone=ZONE)
    )
    assert (await view(s)).entries == []


async def test_lost_source_drops_explanation_and_refuses_rebuild_from_previous_head(
    scene: Scenario,
) -> None:
    s = scene
    activity(s)
    chat = uuid7()
    parent = None
    for message in ["Per Inglese preferisco 45 minuti la sera", "Sì"]:
        q = ChatSend(id=chat, request=uuid7(), question=message, head=parent, parent=parent)
        async with s.factory.begin() as db:
            receipt, job = await admit(db, s.ctx.principal, q, 3600, identity=s.ctx)
            assert job is None
            parent = receipt.turn
    now = datetime.now(UTC)
    inventory = await view(s, at=now)
    assert len(inventory.entries[0].fields) == 2
    assert all(f.source_available for f in inventory.entries[0].fields)
    old = Checkpoint(
        s.ctx.principal.account_ref,
        s.ctx.self_person_ref,
        inventory.generation,
        inventory.revision,
        "COMMITTED",
    )
    async with s.factory.begin() as db:
        assert len(await rebuild(db, s.ctx, now=now, independent=old)) == 2
        before = await window(db, old.account, ChatWindow(id=chat))
        await change(
            db,
            old.account,
            ChatChange(id=chat, action="delete", revision=before.item.revision, turn=parent),
        )
    fresh = await view(s, at=now)
    assert len(fresh.entries[0].fields) == 2
    assert not any(f.source_available for f in fresh.entries[0].fields)
    async with s.factory.begin() as db:
        assert await db.scalar(select(Support)) is None
        new = replace(old, generation=fresh.generation, revision=fresh.revision)
        for missing in [None, old, replace(new, status="PREPARED"), replace(new, account=uuid7())]:
            with pytest.raises(MemoryConflictError):
                await rebuild(db, s.ctx, now=now, independent=missing)
        assert not await rebuild(db, s.ctx, now=now, independent=new)


async def test_pagination_refuses_stale_cursor_and_owner_rollback(scene: Scenario) -> None:
    s = scene
    revision = None
    refs = [uuid7() for _ in range(101)]
    with s.admin() as conn, conn.cursor() as cursor:
        cursor.executemany("INSERT INTO dante.activity VALUES (%s)", [(ref,) for ref in refs])
        cursor.executemany(
            "INSERT INTO dante.activity_intention(activity_ref,self_person_ref,title,created_at) VALUES (%s,%s,%s,now())",
            [(ref, s.ctx.self_person_ref, str(i)) for i, ref in enumerate(refs)],
        )
    for i, target in enumerate(refs):
        revision = (await issue(s, edit(target, revision, duration(i + 1)))).applied
    first = await view(s)
    assert first.more
    assert len(first.entries) == 25
    second = await view(s, MemoryQuery(cursor=first.more))
    seen = [entry.target for entry in first.entries]
    while True:
        seen.extend(entry.target for entry in second.entries)
        if not second.more:
            break
        second = await view(s, MemoryQuery(cursor=second.more))
    assert seen == sorted(refs)

    async def cancel() -> None:
        async with s.factory.begin() as db:
            await apply(
                db,
                s.ctx,
                MemoryChange(
                    request=uuid7(),
                    confirm_erasure=True,
                    action="FORGET_ALL",
                    expected=revision,
                    zone=ZONE,
                ),
                BASE,
            )
            raise RuntimeError("rollback")

    with pytest.raises(RuntimeError, match="rollback"):
        await cancel()
    assert await view(s) == first
    await issue(
        s,
        MemoryChange(
            request=uuid7(), confirm_erasure=True, action="FORGET_ALL", expected=revision, zone=ZONE
        ),
    )
    with pytest.raises(MemoryConflictError):
        await view(s, MemoryQuery(cursor=first.more))
    async with s.factory.begin() as db:
        assert await db.scalar(select(Rule)) is None
