"""Private panel, disposable PostgreSQL and real Temporal locks. Only catalog and clock are synthetic."""

import asyncio
from collections.abc import Awaitable
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid5, uuid7

import psycopg
import pytest
import pytest_asyncio
from pydantic import ValidationError
from tests.integration.database.method_support import adopted_method
from tests.integration.database.watch_support import BASE, MIN, Scenario, expire_after_sql
from tests.integration.database.watch_support import scene as scene
from tests.integration.temporal.support.life_area import ensure_test_life_area

from dante.modules.intelligence.application.attention import (
    ContactStage,
    Limits,
    Origin,
    Route,
    Timing,
)
from dante.modules.intelligence.application.automation import Cause
from dante.modules.temporal import availability
from dante.modules.temporal.activity import TemporalActivityApplication
from dante.modules.temporal.availability import Window
from dante.modules.temporal.course_plan import Problem
from dante.modules.temporal.schedule import AbsoluteIntervalPlacement
from dante.modules.watches import api
from dante.modules.watches.attention_budget import Permission, get, reconcile, reserve, reserve_next
from dante.modules.watches.authority import Fence, Owner, WorkError
from dante.modules.watches.availability import Calendar, Profile
from dante.modules.watches.opportunities import (
    COURSES,
    INTERESTS,
    Block,
    Candidate,
    Catalog,
    Coordinator,
    Course,
    Interest,
    Proof,
    Signal,
    Snapshot,
)
from dante.modules.watches.panel import Panel
from dante.modules.watches.runtime import WatchRuntime
from dante.modules.watches.suggestions import Suggestions
from dante.modules.watches.worker import finish
from dante.platform.http.problem import ProblemError

pytestmark = [pytest.mark.postgres, pytest.mark.asyncio]


@dataclass
class Source:
    scene: Scenario
    course: Course
    policy: Catalog
    pages: dict[UUID, Snapshot]
    enabled: bool = True

    def current(self, owner: Owner, epoch: int) -> Fence | None:
        return self.scene.current(owner, epoch)

    def profile(self, fence: Fence, watch: UUID | None) -> Profile:
        assert self.scene.fence == fence
        return Profile(
            15, 24, controls=True, check=True, publish=True, expose=self.enabled, source="AVAILABLE"
        )

    @property
    def panel(self) -> Panel:
        return Panel(self.scene.factory, self, self.scene.ctx, 100_000_000)

    def service(self) -> Suggestions:
        return Suggestions(
            Coordinator(
                lambda f: self.policy if f == self.scene.fence else None,
                lambda f, k, allowed: self.pages.get(k) if f == self.scene.fence else None,
            )
        )


@pytest_asyncio.fixture
async def source(scene: Scenario, monkeypatch: pytest.MonkeyPatch) -> Source:
    with scene.admin() as conn:
        conn.execute(
            "UPDATE dante.auth_session SET expires_at=%s WHERE auth_session_ref=%s",
            (BASE + 500 * 1440 * MIN, scene.ctx.principal.auth_session_ref),
        )
    monkeypatch.setattr(availability, "_now", scene.clock)
    slots = tuple(Window(BASE + m * MIN, BASE + (m + 70) * MIN) for m in (1680, 2760))
    p = Problem(
        uuid7(),
        scene.ctx.self_person_ref,
        uuid7(),
        uuid7(),
        "Europe/Rome",
        slots,
        120,
        30,
        60,
        10,
        2,
        complete=True,
    )
    row = Course(
        uuid7(), uuid7(), p, BASE + 90 * MIN, Origin.DISCOVERY, Cause.EXTERNAL_CHANGE, uuid7()
    )
    a, b = uuid7(), uuid7()
    return Source(
        scene,
        row,
        Catalog(uuid7(), BASE + 180 * MIN, frozenset((a, b)), frozenset(Origin), 2, 4, 1),
        {a: Snapshot(a, (row,) * 200), b: Snapshot(b, (replace(row, cause_ref=uuid7()),))},
    )


async def test_visit_reuses_one_silent_card_and_respects_controls_across_devices(
    source: Source,
) -> None:
    svc = source.service()
    panel = source.panel
    assert not (await svc.visit(panel)).origins
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    result = await svc.visit(panel)
    (card,) = result.cards
    assert card.windows == source.course.problem.slots
    assert (await svc.visit(panel)) == result
    assert svc.source.counts[Signal.PUBLISHED] == 1
    assert svc.source.counts[Signal.DUPLICATE] >= 199
    assert await panel.unread() == 0
    peer = source.service()
    with pytest.raises(WorkError, match="invalid_deadline"):
        await peer.respond(panel, card.ref, card.version, "later", "2027-01-14T13:30")
    await peer.respond(panel, card.ref, card.version, "later", "2027-01-14T12:15")
    assert await svc.explain(panel, card) is None
    assert not (await svc.visit(panel)).cards
    source.scene.at += 15 * MIN
    (again,) = (await svc.visit(panel)).cards
    assert again.ref == card.ref
    assert again.version != card.version
    with pytest.raises(WorkError, match="revision_conflict"):
        await svc.respond(panel, card.ref, card.version, "dismiss")
    await peer.respond(panel, again.ref, again.version, "dismiss")
    await svc.switch(panel, result.version, frozenset(), None)
    disabled = await peer.visit(panel)
    assert not disabled.origins
    await peer.switch(panel, disabled.version, frozenset(Origin), source.policy.revision)
    assert not (await svc.visit(panel)).cards
    assert not svc.source.counts[Signal.DISMISSED]
    assert peer.source.counts[Signal.DISMISSED] == 1
    from dante.modules.watches import recovery
    from dante.modules.watches.attention_recovery import Totals

    s = source.scene
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1")
    async with s.factory.begin() as session:
        ledger = (await recovery.read_isolated(session, s.fence.owner, s.fence.epoch)).attention
        assert ledger.totals == Totals(1, 0, 1, 0, 0, 0, 0)
        assert not ledger.unresolved


async def test_anticipation_cannot_publish_or_survive_a_new_calendar_blocker(
    source: Source,
) -> None:
    s = source.scene
    svc = source.service()
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    assert not svc.source.counts[Signal.PUBLISHED]
    (card,) = (await svc.visit(source.panel)).cards
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    slot = card.windows[1]
    await TemporalActivityApplication(s.factory).create_activity_with_schedule(
        self_person_ref=s.ctx.self_person_ref,
        life_area_ref=ensure_test_life_area(s.db, s.ctx.self_person_ref),
        operation_id=f"panel:{uuid7()}",
        title="Block",
        placement=AbsoluteIntervalPlacement(slot.start, slot.end),
    )
    assert await svc.explain(source.panel, card) is None
    assert not (await svc.visit(source.panel)).cards
    assert svc.source.counts[Signal.RECHECK] == 1
    assert svc.source.counts[Signal.PUBLISHED] == 1


@pytest.mark.parametrize("change", ["stop", "channel", "deadline", "generation", "withdraw"])
async def test_final_barrier_after_inference_rejects_lost_authority(
    source: Source, change: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    svc = source.service()
    s = source.scene
    if change == "withdraw":
        source.policy = replace(source.policy, memory_generation=1)
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, s.fence.owner, "TOPIC", COURSES)
        assert topic
        version = topic.version_ref
    started, done = asyncio.Event(), asyncio.Event()
    real = Coordinator.compute

    async def pause(
        self: Coordinator, owner: Owner, rows: tuple[Candidate, ...], policy: Catalog
    ) -> tuple[tuple[Candidate, Proof], ...]:
        results = await real(self, owner, rows, policy)
        started.set()
        await done.wait()
        return results

    monkeypatch.setattr(Coordinator, "compute", pause)
    task = asyncio.create_task(svc.visit(source.panel))
    await asyncio.wait_for(started.wait(), 5)
    try:
        if change == "stop":
            await asyncio.wait_for(
                source.service().switch(source.panel, version, frozenset(), None), 3
            )
        elif change == "withdraw":
            from dante.modules.chat.contracts import ChatChange, ChatWindow
            from dante.modules.chat.history import change as change_chat
            from dante.modules.chat.history import window

            async with s.factory.begin() as db:
                page = await window(db, s.fence.owner.account, ChatWindow(id=s.chat))
                await change_chat(
                    db,
                    s.fence.owner.account,
                    ChatChange(
                        id=s.chat,
                        action="delete",
                        turn=page.head,
                        revision=page.item.revision,
                    ),
                )
        elif change == "channel":
            source.enabled = False
        elif change == "generation":
            s.trusted = False
        else:
            s.at = source.course.until
    finally:
        done.set()
    if change == "generation":
        with pytest.raises(WorkError, match="missing"):
            await task
    else:
        assert not (await task).cards
    async with s.factory.begin() as db:
        assert await get(db, s.fence.owner, "PANEL", source.course.opportunity.key) is None
    if change == "withdraw":
        assert not (await svc.visit(source.panel)).cards
        # The independent catalog can be rebuilt after dropping the withdrawn source.
        source.policy = replace(source.policy, memory_generation=None)
        independent = replace(source.course, target=uuid7(), cause_ref=uuid7())
        source.pages = {k: Snapshot(k, (independent,)) for k in source.pages}
        (card,) = (await svc.visit(source.panel)).cards
        assert card.ref == independent.opportunity.key


async def test_burst_isolated_from_visit_and_late_visit_has_no_backlog(source: Source) -> None:
    a, b = source.pages
    source.pages[a] = Snapshot(a, tuple(replace(source.course, target=uuid7()) for _ in range(3)))
    row = replace(source.course, origin=Origin.VISIT, cause=Cause.USER_COMMAND)
    source.pages[b] = Snapshot(b, (row, replace(row, cause=Cause.DERIVED)))
    svc = source.service()
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    assert len((await svc.visit(source.panel)).cards) == 1
    assert svc.source.counts[Signal.ISOLATED]
    assert svc.source.counts[Signal.BLOCKED]
    source.scene.at = row.until
    assert not (await svc.visit(source.panel)).cards


async def test_last_slot_serializes_unknown_receipt_and_does_not_consume_panel_quota(
    source: Source,
) -> None:
    svc = source.service()
    s = source.scene
    panel = source.panel
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, panel.owner, "TOPIC", COURSES)
        assert topic
        version = topic.version_ref
    limits = Limits(uuid7(), COURSES, 60 * MIN, MIN, 1, 1)
    items = [replace(source.course.opportunity, target=uuid7()) for _ in range(2)]
    grants = [Permission(limits, version, item, True) for item in items]

    async def attempt(i: int) -> Route:
        return (await reserve(panel, items[i], lambda: grants[i])).route

    results = await asyncio.gather(attempt(0), attempt(1))
    assert sorted(results) == [Route.DEFER, Route.INTERRUPT]
    winner = results.index(Route.INTERRUPT)
    key = items[winner].key
    async with s.factory.begin() as db:
        slot = await get(db, panel.owner, "SLOT", key)
        assert slot
        assert await get(db, Owner(uuid7(), panel.owner.person), "SLOT", key) is None
        revision = slot.version_ref
    await reconcile(panel, key, revision, "UNKNOWN")
    assert await attempt(winner) is Route.DROP
    assert await attempt(1 - winner) is Route.DEFER
    # Owner commands and a real H05 verification never compete for the last slot.
    await s.submit(await s.envelope())
    s.at += 15 * MIN
    claim = await s.acquire()
    assert claim
    calendar = Calendar(s.factory, source)
    sample = await calendar.observe(claim)
    assert await finish(s.factory, source, claim, sample, calendar) == "PUBLISHED"
    assert len((await svc.visit(panel)).cards) == 1
    with pytest.raises(WorkError, match="revision_conflict"):
        await reconcile(panel, key, revision, "RELEASED")
    s.at += 60 * MIN
    assert await attempt(winner) is Route.DROP
    assert await attempt(1 - winner) is Route.INTERRUPT


async def test_visit_only_blocks_advance_and_discovery_before_source_access(source: Source) -> None:
    svc = source.service()
    s = source.scene
    runtime = WatchRuntime(source, (s.fence,), svc)
    panel = replace(source.panel, policy=runtime)
    with pytest.raises(ProblemError):
        await api.suggestion_visit(replace(panel, policy=WatchRuntime(source, (s.fence,))))
    with pytest.raises(ValidationError):
        api.SuggestionTopic.model_validate(
            {
                "topic": "courses",
                "version": None,
                "policy_ref": None,
                "origins": ["visit"],
                "account_ref": str(uuid7()),
            }
        )
    initial = await api.suggestion_visit(panel)
    assert not initial.origins
    assert initial.policy_ref == source.policy.revision
    with pytest.raises(ProblemError):
        await api.suggestion_topic(
            api.SuggestionTopic(
                topic="courses", version=None, policy_ref=uuid7(), origins=[Origin.VISIT]
            ),
            panel,
        )
    await api.suggestion_topic(
        api.SuggestionTopic(
            topic="courses", version=None, policy_ref=initial.policy_ref, origins=[Origin.VISIT]
        ),
        panel,
    )
    calls = []
    read = svc.source.read

    def track(f: Fence, k: UUID, origins: frozenset[Origin]) -> Snapshot | None:
        calls.append(origins)
        return read(f, k, origins)

    svc.source.read = track
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    assert not calls
    assert not (await api.suggestion_visit(panel)).cards
    assert set(calls) == {frozenset({Origin.VISIT})}
    source.policy = replace(source.policy, revision=uuid7())
    calls.clear()
    changed = await api.suggestion_visit(panel)
    assert not changed.origins
    assert not calls
    await api.suggestion_topic(
        api.SuggestionTopic(
            topic="courses",
            version=changed.version,
            policy_ref=changed.policy_ref,
            origins=[Origin.DISCOVERY],
        ),
        panel,
    )
    (card,) = (await api.suggestion_visit(panel)).cards
    assert card.origin is Origin.DISCOVERY
    await api.suggestion_respond(
        api.SuggestionResponse(
            topic="courses", ref=card.ref, version=card.version, action="dismiss"
        ),
        panel,
    )
    assert not (await api.suggestion_visit(panel)).cards


async def test_short_slot_becoming_useful_and_two_concurrent_visits_share_one_publication(
    source: Source,
) -> None:
    svc = source.service()
    panel = source.panel
    await svc.switch(panel, None, frozenset({Origin.REVIEW}), source.policy.revision)
    first, second = source.course.problem.slots

    def provide(length: int) -> None:
        slots = (first, Window(second.start, second.start + length * MIN))
        row = replace(
            source.course, problem=replace(source.course.problem, slots=slots), origin=Origin.REVIEW
        )
        for k in source.pages:
            source.pages[k] = Snapshot(k, (row,))

    provide(50)
    assert not (await svc.visit(panel)).cards
    provide(70)
    other = source.service()
    a, b = await asyncio.gather(svc.visit(panel), other.visit(panel))
    assert a == b
    assert len(a.cards) == 1
    assert a.cards[0].windows == (first, second)
    assert svc.source.counts[Signal.PUBLISHED] + other.source.counts[Signal.PUBLISHED] == 1
    provide(50)
    assert not (await other.visit(panel)).cards


async def test_proven_non_dispatch_releases_capacity_but_topic_stop_wins_before_retry(
    source: Source,
) -> None:
    svc = source.service()
    s = source.scene
    panel = source.panel
    await svc.switch(panel, None, frozenset({Origin.VISIT}), source.policy.revision)
    page = await svc.visit(panel)
    assert page.version
    item = source.course.opportunity
    limits = Limits(uuid7(), COURSES, 60 * MIN, MIN, 1, 1)
    denied = Permission(limits, page.version, item, True)
    assert (await reserve(panel, item, lambda: denied)).route == Route.DROP
    await svc.switch(panel, page.version, frozenset({Origin.DISCOVERY}), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, panel.owner, "TOPIC", COURSES)
        assert topic
        version = topic.version_ref
    grant = Permission(limits, version, item, True)
    assert (await reserve(panel, item, lambda: grant)).route == Route.INTERRUPT
    async with s.factory.begin() as db:
        slot = await get(db, panel.owner, "SLOT", item.key)
        assert slot
        revision = slot.version_ref
    await reconcile(panel, item.key, revision, "RELEASED")
    another = replace(item, target=uuid7())
    next_grant = replace(grant, item=another)
    assert (await reserve(panel, another, lambda: next_grant)).route == Route.INTERRUPT
    await svc.switch(panel, version, frozenset(), None)
    assert (await reserve(panel, item, lambda: grant)).route == Route.DROP


async def test_paused_source_survives_restart_and_accepts_one_harmless_probe(
    source: Source,
) -> None:
    svc = source.service()
    s = source.scene
    owner = s.fence.owner
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    k = next(iter(source.pages))
    source.pages = {k: Snapshot(k, tuple(replace(source.course, target=uuid7()) for _ in range(3)))}
    assert not (await svc.visit(source.panel)).cards
    async with s.factory.begin() as db:
        gate = await get(db, owner, "TOPIC", uuid5(k, "attention-source:v1"))
        assert gate
        revision = gate.version_ref
    source.pages[k] = Snapshot(k, (source.course,))
    peer = source.service()
    assert not (await peer.visit(source.panel)).cards
    with (
        expire_after_sql(s, source.panel, "UPDATE dante.attention_entry") as timed,
        pytest.raises(WorkError, match="unproven_history"),
    ):
        await peer.probe(s.factory, timed.policy, s.fence, k, revision)
    async with s.factory.begin() as db:
        blocked = await get(db, owner, "TOPIC", uuid5(k, "attention-source:v1"))
        assert blocked
        assert blocked.state == "OFF"
        assert blocked.version_ref == revision
    replies = await asyncio.gather(
        *(worker.probe(s.factory, source, s.fence, k, revision) for worker in (svc, peer))
    )
    assert sorted(replies) == [False, True]
    async with s.factory.begin() as db:
        assert await get(db, owner, "PANEL", source.course.opportunity.key) is None
    assert len((await peer.visit(source.panel)).cards) == 1


async def test_information_never_becomes_a_proposal_alert_or_permission_for_another_topic(
    source: Source,
) -> None:
    course = source.service()
    info = source.service()
    info.source.topic = INTERESTS
    f = source.scene.fence
    runtime = WatchRuntime(source, (f,), course, info)
    panel = replace(source.panel, policy=runtime)
    idea = replace(source.course.opportunity, topic=INTERESTS)
    concert = Interest(idea, "Concerto", "Musica in piazza")
    for k in source.pages:
        source.pages[k] = Snapshot(k, (source.course, concert))
    await info.switch(panel, None, frozenset({Origin.DISCOVERY}), source.policy.revision)
    assert not (await info.preferences(panel)).cards
    assert not (await api.suggestion_visit(panel, "courses")).cards
    (item,) = (await api.suggestion_visit(panel, "interests")).cards
    assert item.title == "Concerto"
    assert not item.windows
    assert await panel.unread() == 0
    with pytest.raises(WorkError, match="missing"):
        await course.respond(panel, item.ref, item.version, "dismiss")
    await info.respond(panel, item.ref, item.version, "dismiss")
    assert not (await info.visit(panel)).cards
    await course.switch(panel, None, frozenset({Origin.DISCOVERY}), source.policy.revision)
    (pair,) = (await api.suggestion_visit(panel, "courses")).cards
    assert pair.title is None
    assert len(pair.windows) == 2


async def test_indexed_suggestion_and_summary_cannot_become_independent_support(
    source: Source,
) -> None:
    from dante.modules.memory.evidence import Evidence, surviving

    svc = source.service()
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    (card,) = (await svc.visit(source.panel)).cards
    copies = frozenset({uuid7(), uuid7()})
    assert not surviving([Evidence(ref, card.ref) for ref in copies], copies)
    from dante.modules.memory.contributions import Scope
    from dante.modules.memory.source_derivations import Entry, Lineage, Ref, Role
    from dante.modules.memory.source_identity import Cut

    ctx = source.scene.ctx
    cut = Cut(
        Scope(ctx.principal.account_ref, ctx.self_person_ref, 1, uuid7()), uuid7(), uuid7(), True
    )
    tool = uuid7()
    native = Entry(cut, tool, Ref(uuid7(), uuid7()), Role.ORIGINAL)
    rows = [native]
    # Timeline -> summary -> index -> estimate -> actual panel -> echo.
    for record in (uuid7(), uuid7(), uuid7(), uuid7(), card.ref, *copies):
        rows.append(
            Entry(
                cut,
                uuid7(),
                Ref(record, card.version if record == card.ref else uuid7()),
                Role.DERIVED,
                frozenset({rows[-1].ref}),
            )
        )
    lineage = Lineage(cut, rows, current=lambda c: c == cut, limit=32)
    assert lineage.roots(rows[-1].ref) == {native.ref}
    corrected = replace(native, ref=replace(native.ref, version=uuid7()))
    updated = Lineage(cut, [corrected, *rows[1:]], current=lambda c: c == cut, limit=32)
    assert all(not updated.roots(r.ref) for r in rows[1:])
    indexed = tuple((n.ref, frozenset[Ref]()) for n in rows[-3:])
    for population in (indexed, indexed[::-1] * 100):
        summary = lineage.summarize(population)
        assert summary.roots == {native.ref}
        assert not summary.observations
        assert summary.cause is Cause.DERIVED
        assert updated.summarize(population).cause is Cause.UNKNOWN
    for k, node in zip(source.pages, rows[-2:], strict=True):
        candidate = replace(
            source.course,
            target=uuid7(),
            cause=lineage.summarize(((node.ref, frozenset()),)).cause,
            cause_ref=node.ref.record,
        )
        source.pages[k] = Snapshot(k, (candidate,))
    again = source.service()
    assert not (await again.visit(source.panel)).cards
    assert again.source.counts[Signal.BLOCKED]
    assert not again.source.counts[Signal.PUBLISHED]
    with source.scene.admin() as conn:
        assert conn.execute("""SELECT (SELECT count(*) FROM dante.activity_preference),
            (SELECT count(*) FROM dante.memory_support),(SELECT count(*) FROM dante.memory_receipt),
            (SELECT count(*) FROM dante.attention_entry WHERE kind='PANEL'),
            (SELECT count(*) FROM dante.private_watch)""").fetchone() == (0, 0, 0, 1, 0)


async def test_passive_course_exposure_and_silence_never_train_a_preference(source: Source) -> None:
    s = source.scene
    svc = source.service()
    origin = frozenset({Origin.DISCOVERY})
    await svc.switch(source.panel, None, origin, source.policy.revision)
    second = replace(source.course, target=uuid7(), cause_ref=uuid7())
    for key in source.pages:
        source.pages[key] = Snapshot(key, (source.course, second))

    def personal_state() -> tuple[object, ...]:
        with s.admin() as conn:
            row = conn.execute(
                """SELECT memory_revision, memory_generation,
                (SELECT count(*) FROM dante.activity_preference),
                (SELECT count(*) FROM dante.memory_support),
                (SELECT count(*) FROM dante.memory_receipt),
                (SELECT count(*) FROM dante.private_watch),
                (SELECT count(*) FROM dante.chat_attempt)
                FROM dante.account_application_context WHERE account_ref=%s""",
                (s.fence.owner.account,),
            ).fetchone()
            assert row
            return tuple(row)

    before = personal_state()
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    assert personal_state() == before
    published = await svc.visit(source.panel)
    assert len(published.cards) == 2
    assert svc.source.counts[Signal.PUBLISHED] == 2
    assert personal_state() == before
    # No opening, dismissal or snooze. Repeated visits and expiry are not decisions.
    s.at += 10 * MIN
    assert await source.service().visit(source.panel) == published
    s.at = source.course.until
    assert not (await svc.visit(source.panel)).cards
    assert await source.panel.unread() == 0
    assert personal_state() == before
    assert (await svc.preferences(source.panel)).origins == tuple(origin)
    async with s.factory.begin() as db:
        for card in published.cards:
            row = await get(db, s.fence.owner, "PANEL", card.ref)
            assert row
            assert row.version_ref == card.version
            assert row.state == "SHOWN"
            assert row.resume_at is None


@pytest.mark.parametrize("mode", ["visit", "review", "reuse"])
async def test_last_source_change_excludes_namesake_and_keeps_template_inert(
    source: Source, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    from datetime import datetime

    from sqlalchemy.ext.asyncio import AsyncSession
    from tests.integration.database.watch_support import owner_scene

    from dante.modules.watches import authority

    s = source.scene
    svc = source.service()
    svc.source.topic = INTERESTS
    f = s.fence
    panel = replace(source.panel, policy=WatchRuntime(source, (f,), source.service(), svc))
    origin = frozenset({Origin.DISCOVERY})
    await svc.switch(panel, None, origin, source.policy.revision)
    item = replace(source.course.opportunity, topic=INTERESTS)
    retained = Interest(item, "Inglese", "ricorda che preferisco la sera")
    withdrawn = Interest(
        replace(item, target=uuid7(), material=uuid7()), "Francese", "Vecchia vista"
    )
    inputs: list[tuple[Candidate, ...]] = []
    compute = Coordinator.compute

    async def trace(
        self: Coordinator, owner: Owner, rows: tuple[Candidate, ...], policy: Catalog
    ) -> tuple[tuple[Candidate, Proof], ...]:
        assert owner == f.owner
        inputs.append(rows)
        return await compute(self, owner, rows, policy)

    def publish_page(*rows: Candidate) -> None:
        source.pages = {k: Snapshot(k, rows) for k in source.pages}

    def counts() -> tuple[object, ...]:
        with s.admin() as conn:
            row = conn.execute("""SELECT
                (SELECT count(*) FROM dante.activity_preference),
                (SELECT count(*) FROM dante.memory_support),
                (SELECT count(*) FROM dante.memory_receipt),
                (SELECT count(*) FROM dante.chat_attempt),
                (SELECT count(*) FROM dante.watch_check),
                (SELECT count(*) FROM dante.private_watch),
                (SELECT count(*) FROM dante.attention_entry WHERE kind <> 'PANEL')""").fetchone()
            assert row
            return tuple(row)

    async with owner_scene(s.db, monkeypatch) as other:
        person = other.fence.owner.person
        assert person != f.owner.person
        assert other.fence.owner.account != f.owner.account
        foreign = Interest(
            replace(item, owner=person, recipient=person, benefit=999), "Inglese", "Privato 19:45"
        )
        monkeypatch.setattr(Coordinator, "compute", trace)
        before = counts()
        publish_page(retained)
        control = await api.suggestion_visit(panel, "interests")
        (card,) = control.cards
        assert card.detail == retained.detail
        publish_page(foreign, retained)
        assert await api.suggestion_visit(panel, "interests") == control
        assert inputs == [(retained,), (retained,)]

        publish_page(foreign, withdrawn, retained)
        advance = mode != "visit"
        if mode == "reuse":
            await svc.review(s.factory, panel.policy, f, next(iter(source.pages)))
            assert len(svc._ready[f.owner].results) == 2
        ticks = 0
        # Each read phase checks the source gate, cause identity and panel receipts.
        final_tick = 6 if advance else 10

        async def change_at_final_clock(db: AsyncSession) -> datetime:
            nonlocal ticks
            ticks += 1
            if ticks == final_tick:
                publish_page(foreign, retained)
            return await s.clock(db)

        with monkeypatch.context() as clock:
            clock.setattr(authority, "now", change_at_final_clock)
            if advance:
                await svc.review(s.factory, panel.policy, f, next(iter(source.pages)))
                prepared = svc._ready.get(f.owner)
                assert prepared
                assert tuple(row for row, _ in prepared.results) == (retained,)
            else:
                assert await api.suggestion_visit(panel, "interests") == control
        assert ticks == final_tick
        assert len(inputs) == 3
        assert set(inputs[-1]) == {retained, withdrawn}
        assert await api.suggestion_visit(panel, "interests") == control
        assert svc.source.counts[Signal.PUBLISHED] == 1
        assert await panel.unread() == 0
        assert before == counts()
        async with s.factory.begin() as db:
            assert await get(db, f.owner, "PANEL", withdrawn.opportunity.key) is None
            assert await get(db, f.owner, "PANEL", foreign.opportunity.key) is None
            assert await get(db, other.fence.owner, "PANEL", foreign.opportunity.key) is None


@pytest.mark.parametrize("topic", ["courses", "interests"])
@pytest.mark.parametrize("initially_on", [False, True])
@pytest.mark.parametrize("withdrawal", ["pause", "stale"])
async def test_personal_catalog_cannot_enable_from_stale_settings(
    source: Source,
    topic: api.SuggestionSubject,
    initially_on: bool,
    withdrawal: str,
) -> None:
    from dante.modules.memory.owner import apply
    from dante.modules.memory.rules import MemoryChange

    s = source.scene
    courses, interests = source.service(), source.service()
    interests.source.topic = INTERESTS
    service = courses if topic == "courses" else interests
    panel = replace(source.panel, policy=WatchRuntime(source, (s.fence,), courses, interests))
    source.policy = replace(source.policy, memory_generation=1)
    if initially_on:
        await service.switch(panel, None, frozenset({Origin.VISIT}), source.policy.revision)
    page = await service.preferences(panel)
    assert page.policy_ref == source.policy.revision
    pending = api.SuggestionTopic(
        topic=topic, version=page.version, policy_ref=page.policy_ref, origins=list(Origin)
    )
    if withdrawal == "pause":
        async with s.factory.begin() as db:
            await apply(
                db,
                s.ctx,
                MemoryChange(
                    request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
                ),
                BASE,
            )
    else:
        source.policy = replace(source.policy, memory_generation=2)

    assert (await service.preferences(panel)).policy_ref is None
    with pytest.raises(ProblemError) as denied:
        await api.suggestion_topic(pending, panel)
    assert denied.value.status == 503
    assert (await service.preferences(panel)).version == page.version
    assert not (await api.suggestion_visit(panel, topic)).cards
    await api.suggestion_topic(pending.model_copy(update={"origins": []}), panel)
    # An independently rebuilt catalog needs no personal input.
    source.policy = replace(source.policy, memory_generation=None, revision=uuid7())
    rebuilt = await service.preferences(panel)
    assert not rebuilt.origins
    assert rebuilt.policy_ref == source.policy.revision
    await api.suggestion_topic(
        api.SuggestionTopic(
            topic=topic,
            version=rebuilt.version,
            policy_ref=rebuilt.policy_ref,
            origins=list(Origin),
        ),
        panel,
    )
    assert set((await service.preferences(panel)).origins) == set(Origin)


@pytest.mark.parametrize("boundary", ["settings", "review", "visit"])
async def test_retired_preparation_drops_its_private_proofs(source: Source, boundary: str) -> None:
    from dante.modules.memory.owner import apply
    from dante.modules.memory.rules import MemoryChange

    s = source.scene
    svc = source.service()
    source.policy = replace(source.policy, memory_generation=1)
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    key = next(iter(source.pages))
    await svc.review(s.factory, source, s.fence, key)
    assert svc._ready[s.fence.owner].results
    assert (await svc.preferences(source.panel)).origins
    assert s.fence.owner in svc._ready
    if boundary == "settings":
        async with s.factory.begin() as db:
            await apply(
                db,
                s.ctx,
                MemoryChange(
                    request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
                ),
                BASE,
            )
        assert not (await svc.preferences(source.panel)).origins
    else:
        s.trusted = False
        attempt = (
            svc.review(s.factory, source, s.fence, key)
            if boundary == "review"
            else svc.visit(source.panel)
        )
        with pytest.raises(WorkError):
            await attempt
    assert s.fence.owner not in svc._ready
    assert not svc.source.counts[Signal.PUBLISHED]


async def test_cleanup_retires_only_the_interrupted_personal_preparation_without_a_visit(
    source: Source,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from sqlalchemy.exc import SQLAlchemyError

    from dante.modules.memory import cleanup
    from dante.modules.memory.owner import apply
    from dante.modules.memory.rules import MemoryChange

    s = source.scene
    svc = source.service()
    source.policy = replace(source.policy, memory_generation=1)
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    prepared = svc._ready[s.fence.owner]
    assert prepared.handle
    async with s.factory.begin() as db:
        await apply(
            db,
            s.ctx,
            MemoryChange(
                request=uuid7(), action="PAUSE", expected=None, zone=s.ctx.effective_zone_id
            ),
            BASE,
        )
    async with s.factory.begin() as db:
        assert await cleanup.pending(db, s.ctx, idle=3600, now=BASE) == {
            cleanup.Surface.PREPARATION
        }
        assert (
            await cleanup.retire(
                db, limit=1, now=BASE, instances=frozenset({uuid7()}), drop=svc.retire
            )
            == 0
        )
    calls: list[cleanup.Handle] = []

    def fail_once(h: cleanup.Handle) -> None:
        calls.append(h)
        if len(calls) == 1:
            raise SQLAlchemyError("private-canary-" + str(h.ref))
        svc.retire(h)

    async with cleanup.running(s.factory, consumers={svc.instance: fail_once}):
        async with asyncio.timeout(15):
            while True:
                async with s.factory.begin() as db:
                    if not await cleanup.pending(db, s.ctx, idle=3600, now=BASE):
                        break
                await asyncio.sleep(0.02)
    assert calls == [prepared.handle, prepared.handle]
    assert "memory.cleanup.unavailable" in caplog.text
    assert "private-canary" not in caplog.text
    assert str(prepared.handle.ref) not in caplog.text
    assert s.fence.owner not in svc._ready
    assert not svc.source.counts[Signal.PUBLISHED]


@pytest.mark.parametrize("cancel", [True, False])
async def test_preparation_commit_failure_retains_no_unregistered_proof(
    source: Source, monkeypatch: pytest.MonkeyPatch, cancel: bool
) -> None:
    from collections.abc import AsyncIterator
    from contextlib import asynccontextmanager

    from sqlalchemy.ext.asyncio import AsyncSession

    s = source.scene
    svc = source.service()
    source.policy = replace(source.policy, memory_generation=1)
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    begin = s.factory.begin
    error = asyncio.CancelledError if cancel else RuntimeError

    @asynccontextmanager
    async def interrupt() -> AsyncIterator[AsyncSession]:
        async with begin() as db:
            yield db
            if s.fence.owner in svc._ready:
                raise error

    key = next(iter(source.pages))
    with monkeypatch.context() as patch:
        patch.setattr(s.factory, "begin", interrupt)
        with pytest.raises(error):
            await svc.review(s.factory, source, s.fence, key)
    assert s.fence.owner not in svc._ready
    await svc.review(s.factory, source, s.fence, key)
    replacement = svc._ready[s.fence.owner]
    assert replacement.handle

    async def replaced_during_commit() -> None:
        async with svc._staging(s.fence.owner) as stage:
            stage(replace(replacement))
            svc._ready[s.fence.owner] = replacement
            raise error

    with pytest.raises(error):
        await replaced_during_commit()
    assert svc._ready[s.fence.owner] is replacement


@pytest.mark.parametrize("topic", [COURSES, INTERESTS])
async def test_panel_receipts_cannot_be_relabelled_as_independent_causes(
    source: Source, topic: UUID
) -> None:
    s = source.scene
    original = source.service()
    await original.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    (card,) = (await original.visit(source.panel)).cards
    # Another producer, even on another topic, cannot turn a published
    # identity or its version into a new cause by changing its label.
    evaluator = source.service()
    evaluator.source.topic = topic
    if topic == INTERESTS:
        await evaluator.switch(source.panel, None, frozenset(Origin), source.policy.revision)

    def idea(cause: UUID, origin: Origin) -> Candidate:
        course = replace(
            source.course,
            target=uuid7(),
            origin=origin,
            cause_ref=cause,
            cause=Cause.USER_COMMAND if origin is Origin.VISIT else Cause.EXTERNAL_CHANGE,
        )
        if topic == COURSES:
            return course
        return Interest(replace(course.opportunity, topic=topic), "Mobilità", "Treno serale")

    def publish(*items: Candidate) -> None:
        for k in source.pages:
            source.pages[k] = Snapshot(k, items)

    echo = idea(card.ref, Origin.DISCOVERY)
    copy = idea(card.version, Origin.REVIEW)
    publish(echo, copy)
    await evaluator.review(s.factory, source, s.fence, next(iter(source.pages)))
    assert s.fence.owner not in evaluator._ready
    assert not (await evaluator.visit(source.panel)).cards
    publish(idea(card.ref, Origin.VISIT), idea(card.version, Origin.VISIT))
    assert not (await evaluator.visit(source.panel)).cards
    assert evaluator.source.counts[Signal.BLOCKED]
    assert not evaluator.source.counts[Signal.PUBLISHED]
    # The rejected copies must not crowd out a genuine opportunity or trip
    # the source limit, regardless of record order.
    real = idea(uuid7(), Origin.DISCOVERY)
    for items in ((echo, real, copy), (real, copy, echo)):
        publish(*items)
        (shown,) = (await evaluator.visit(source.panel)).cards
        assert shown.ref == real.opportunity.key
    assert evaluator.source.counts[Signal.PUBLISHED] == 1
    assert not evaluator.source.counts[Signal.ISOLATED]
    assert await source.panel.unread() == 0
    with s.admin() as conn:
        assert conn.execute("""SELECT (SELECT count(*) FROM dante.activity_preference),
            (SELECT count(*) FROM dante.memory_support),(SELECT count(*) FROM dante.memory_receipt),
            (SELECT count(*) FROM dante.attention_entry WHERE kind='PANEL'),
            (SELECT count(*) FROM dante.private_watch)""").fetchone() == (0, 0, 0, 2, 0)


@pytest.mark.parametrize("advance", [True, False])
async def test_publication_during_computation_invalidates_the_returning_cause(
    source: Source, monkeypatch: pytest.MonkeyPatch, advance: bool
) -> None:
    s = source.scene
    svc, other = source.service(), source.service()
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    root = source.course
    returning = replace(root, target=uuid7(), cause_ref=root.opportunity.key)

    def publish(row: Course) -> None:
        for key in source.pages:
            source.pages[key] = Snapshot(key, (row,))

    publish(returning)
    compute = Coordinator.compute

    async def interleave(
        self: Coordinator, owner: Owner, rows: tuple[Candidate, ...], policy: Catalog
    ) -> tuple[tuple[Candidate, Proof], ...]:
        result = await compute(self, owner, rows, policy)
        if self is svc.source:
            assert rows == (returning,)
            assert result
            publish(root)
            (card,) = (await other.visit(source.panel)).cards
            assert card.ref == returning.cause_ref
            publish(returning)
        return result

    monkeypatch.setattr(Coordinator, "compute", interleave)
    if advance:
        await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
        assert s.fence.owner not in svc._ready
    else:
        assert not (await svc.visit(source.panel)).cards
    assert other.source.counts[Signal.PUBLISHED] == 1
    assert not svc.source.counts[Signal.PUBLISHED]
    async with s.factory.begin() as db:
        assert await get(db, s.fence.owner, "PANEL", root.opportunity.key)
        assert not await get(db, s.fence.owner, "PANEL", returning.opportunity.key)


@pytest.mark.parametrize("advance", [False, True])
async def test_adopted_method_fences_preparation_and_private_delivery(
    source: Source, monkeypatch: pytest.MonkeyPatch, advance: bool
) -> None:
    s = source.scene
    svc = source.service()
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    target = replace(
        source.course.problem, minimum=20, maximum=100, preparation=0, exact_count=None
    )
    method = adopted_method(
        target, "private_panel", s.at, minimum=30, maximum=60, preparation=10, count=2
    )
    latest, active = method.readings
    row = replace(source.course, problem=target, method_evidence=method)
    missing = replace(
        row,
        method_evidence=replace(method, readings=(latest, replace(active, facts=active.facts[:1]))),
    )
    revised = replace(method.need, adoptions=(replace(method.need.adoptions[0], decision=uuid7()),))
    changed = replace(
        row,
        method_evidence=replace(method, need=revised, readings=(replace(active, need=revised),)),
    )

    def publish(first: Course, second: Course) -> None:
        for key, candidate in zip(source.pages, (first, second), strict=True):
            source.pages[key] = Snapshot(key, (candidate,) * 200)

    for invalid in (missing, changed, source.course):
        for pair in ((row, invalid), (invalid, row)):
            publish(*pair)
            assert not (await svc.visit(source.panel)).cards
    assert svc.source.blocked[Block.METHOD] > 0
    assert svc.source.counts[Signal.DISPUTED] > 0
    publish(row, row)
    compute = Coordinator.compute

    async def interleave(
        self: Coordinator, owner: Owner, rows: tuple[Candidate, ...], policy: Catalog
    ) -> tuple[tuple[Candidate, Proof], ...]:
        (loaded,) = rows
        assert isinstance(loaded, Course)
        assert loaded.method_evidence is None
        assert loaded.problem == method.bind(target, "private_panel", s.at)
        results = await compute(self, owner, rows, policy)
        assert results
        publish(changed, changed)
        return results

    with monkeypatch.context() as patch:
        patch.setattr(Coordinator, "compute", interleave)
        if advance:
            await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
            assert s.fence.owner not in svc._ready
        else:
            assert not (await svc.visit(source.panel)).cards
    assert not svc.source.counts[Signal.PUBLISHED]
    async with s.factory.begin() as db:
        assert not await get(db, s.fence.owner, "PANEL", row.opportunity.key)
    (card,) = (await svc.visit(source.panel)).cards
    assert card.windows == target.slots
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    publish(missing, missing)
    assert not (await svc.visit(source.panel)).cards
    assert await source.panel.unread() == 0


@pytest.mark.parametrize("early", [True, False])
@pytest.mark.parametrize("reserve_slot", [True, False])
async def test_panel_final_write_wait_uses_the_exclusive_deadline(
    source: Source, early: bool, reserve_slot: bool
) -> None:
    from datetime import timedelta

    svc = source.service()
    s = source.scene
    svc.source.topic = INTERESTS
    item = Interest(replace(source.course.opportunity, topic=INTERESTS), "Sabato", "Parco")
    source.pages = {k: Snapshot(k, (item,)) for k in source.pages}
    await svc.switch(source.panel, None, frozenset({Origin.DISCOVERY}), source.policy.revision)
    settings = await svc.preferences(source.panel)
    assert settings.version
    grant = Permission(
        Limits(uuid7(), INTERESTS, 60 * MIN, MIN, 2, 1), settings.version, item.opportunity, True
    )

    async def publish() -> int:
        if reserve_slot:
            decision = await reserve(source.panel, item.opportunity, lambda: grant)
            return int(decision.route is Route.INTERRUPT)
        return len((await svc.visit(source.panel)).cards)

    # SHARE permits the lookup and FOR UPDATE. It blocks the actual INSERT.
    with s.admin() as blocker:
        blocker.execute("LOCK TABLE dante.attention_entry IN SHARE MODE")
        request = asyncio.create_task(publish())
        await _waiting_write(blocker, request)
        s.at = item.until - timedelta(microseconds=int(early))
    assert await asyncio.wait_for(request, 5) == int(early)
    assert svc.source.counts[Signal.PUBLISHED] == int(early and not reserve_slot)
    async with s.factory.begin() as db:
        assert (
            await get(db, s.fence.owner, "SLOT" if reserve_slot else "PANEL", item.opportunity.key)
            is not None
        ) == early


async def test_personal_evidence_must_match_the_adopted_method(source: Source) -> None:
    s = source.scene
    svc = source.service()
    target = replace(
        source.course.problem, minimum=20, maximum=100, preparation=0, exact_count=None
    )
    method = adopted_method(
        target, "private_panel", s.at, minimum=30, maximum=60, preparation=10, count=2
    )
    row = replace(source.course, problem=target, method_evidence=method)

    def publish(candidate: Course) -> None:
        source.pages = {k: Snapshot(k, (candidate,)) for k in source.pages}

    # A declaration for the unbound plan cannot approve different limits
    # introduced by the adopted method, even if the topic stays unchanged.
    from dante.modules.intelligence.application.attention import (
        DiscoveryBasis,
        Mention,
        MentionKind,
    )

    source.policy = replace(source.policy, memory_generation=1)
    await svc.switch(source.panel, None, frozenset({Origin.DISCOVERY}), source.policy.revision)
    original_item = row.opportunity
    basis = DiscoveryBasis(
        s.fence.owner.person,
        original_item.key,
        original_item.material,
        source.policy.revision,
        1,
        BASE + 15 * MIN,
        False,
        False,
        (Mention(uuid7(), MentionKind.DECLARED),),
    )
    stale = replace(row, discovery=basis)
    publish(stale)
    assert not (await svc.visit(source.panel)).cards
    assert svc.source.blocked[Block.EVIDENCE] > 0
    effective = method.bind(target, "private_panel", s.at)
    assert effective
    updated = replace(row, problem=effective).opportunity
    assert original_item.material != updated.material
    row = replace(row, discovery=replace(basis, material=updated.material))
    publish(row)
    (card,) = (await svc.visit(source.panel)).cards
    assert card.ref == updated.key
    assert card.deadline == basis.until
    assert await source.panel.unread() == 0


@pytest.mark.parametrize("topic", [COURSES, INTERESTS])
async def test_declared_interest_requires_independent_proof_even_after_preparation(
    source: Source, topic: UUID
) -> None:
    from dante.modules.intelligence.application.attention import (
        DiscoveryBasis,
        Mention,
        MentionKind,
    )

    s = source.scene
    svc = source.service()
    svc.source.topic = topic
    source.policy = replace(source.policy, memory_generation=1)
    await svc.switch(source.panel, None, frozenset({Origin.DISCOVERY}), source.policy.revision)
    original = source.course

    def candidate(course: Course, proof: DiscoveryBasis | None) -> Candidate:
        if topic == COURSES:
            return replace(course, discovery=proof)
        return Interest(replace(course.opportunity, topic=topic), "Laboratorio", "Materiali", proof)

    def publish(row: Candidate) -> None:
        source.pages = {k: Snapshot(k, (row, row)) for k in source.pages}

    publish(candidate(original, None))
    (previous,) = (await svc.visit(source.panel)).cards
    course = replace(original, target=uuid7(), cause_ref=uuid7())
    item = candidate(course, None).opportunity
    root = uuid7()
    direct = Mention(root, MentionKind.DECLARED)
    evidence = DiscoveryBasis(
        s.fence.owner.person,
        item.key,
        item.material,
        source.policy.revision,
        1,
        BASE + 15 * MIN,
        False,
        False,
        (direct, direct),
    )
    others = tuple(
        Mention(uuid7(), kind) for kind in MentionKind if kind is not MentionKind.DECLARED
    )
    for proof in (
        replace(evidence, mentions=others),
        replace(evidence, suppressed=True),
        replace(evidence, conflict=True),
        replace(evidence, mentions=(replace(direct, ancestors=frozenset({previous.ref})),)),
        replace(evidence, mentions=(replace(direct, ancestors=frozenset({previous.version})),)),
        replace(evidence, mentions=(direct, replace(direct, generated=True))),
        replace(evidence, policy=uuid7()),
        replace(evidence, generation=2),
        replace(evidence, person=uuid7()),
    ):
        publish(candidate(course, proof))
        rejected = await svc.visit(source.panel)
        assert not rejected.cards
    first, second = source.pages
    approved = candidate(course, evidence)
    for conflict in (
        None,
        replace(evidence, suppressed=True),
        replace(evidence, conflict=True),
        replace(evidence, mentions=(replace(direct, generated=True),)),
        replace(evidence, mentions=(replace(direct, ancestors=frozenset({previous.ref})),)),
    ):
        other = candidate(course, conflict)
        for left, right in ((approved, other), (other, approved)):
            for pages in (
                {first: Snapshot(first, (left, right)), second: Snapshot(second, ())},
                {first: Snapshot(first, (left,)), second: Snapshot(second, (right,))},
            ):
                source.pages = pages
                assert not (await svc.visit(source.panel)).cards
    publish(candidate(course, evidence))
    await svc.review(s.factory, source, s.fence, next(iter(source.pages)))
    assert s.fence.owner in svc._ready
    publish(candidate(course, replace(evidence, suppressed=True)))
    assert not (await svc.visit(source.panel)).cards
    longer = candidate(course, replace(evidence, mentions=(direct,), until=evidence.until + MIN))
    for left, right in ((approved, longer), (longer, approved)):
        source.pages = {first: Snapshot(first, (left,)), second: Snapshot(second, (right,))}
        (card,) = (await svc.visit(source.panel)).cards
        assert card.ref == item.key
        assert card.deadline == evidence.until
    s.at = evidence.until
    assert not (await svc.visit(source.panel)).cards
    assert svc.source.counts[Signal.PUBLISHED] == 2
    assert await source.panel.unread() == 0


async def test_visit_after_three_days_only_sees_current_identified_opportunities(
    source: Source,
) -> None:
    s = source.scene
    day = 1440 * MIN
    s.fence = replace(s.fence, valid_until=BASE + 5 * day)
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET ends_at=%s", (s.fence.valid_until,))
    svc = source.service()
    svc.source.topic = INTERESTS
    source.policy = replace(source.policy, until=BASE + 5 * day)
    await svc.switch(source.panel, None, frozenset({Origin.VISIT}), source.policy.revision)
    item = replace(
        source.course.opportunity, topic=INTERESTS, origin=Origin.VISIT, cause=Cause.USER_COMMAND
    )
    expired = Interest(item, "Passato", "Giornata")
    active = Interest(replace(item, target=uuid7(), deadline=BASE + 4 * day), "Spazio", "Musica")
    source.pages = {
        k: Snapshot(
            k,
            (expired, replace(active, opportunity=replace(active.opportunity, cause_ref=uuid7()))),
        )
        for k in source.pages
    }
    s.at = BASE + 3 * day
    (first,) = (await svc.visit(source.panel)).cards
    assert first.ref == active.opportunity.key
    source.pages = {k: Snapshot(k, (replace(active, title="Spazio aperto"),)) for k in source.pages}
    (corrected,) = (await svc.visit(source.panel)).cards
    assert corrected.title == "Spazio aperto"
    assert (first.ref, first.version) == (corrected.ref, corrected.version)
    assert svc.source.counts[Signal.PUBLISHED] == 1
    assert await source.panel.unread() == 0
    async with s.factory.begin() as db:
        assert await get(db, s.fence.owner, "PANEL", expired.opportunity.key) is None


async def test_conflicting_constraint_aliases_withhold_publication_in_either_order(
    source: Source,
) -> None:
    from dante.modules.temporal.course_plan import Fixed, LoadLimit, Sitting

    s = source.scene
    svc = source.service()
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    first, second = source.pages
    base = source.course
    problem = base.problem
    slot = problem.slots[0]
    hold = Fixed(Sitting(0, slot.start, slot.start + 10 * MIN, slot.end), "protected")
    for revised in (
        replace(problem, limits=(LoadLimit(frozenset({0, 1}), 119),)),
        replace(problem, fixed=(hold,)),
        replace(problem, calendar=uuid7()),
        replace(problem, revision=uuid7()),
        replace(problem, complete=False),
    ):
        other = replace(base, problem=revised, cause_ref=uuid7())
        for a, b in ((base, other), (other, base)):
            for grouped in (False, True):
                source.pages[first] = Snapshot(first, (a, b) if grouped else (a,))
                source.pages[second] = Snapshot(second, () if grouped else (b,))
                assert not (await svc.visit(source.panel)).cards
    async with s.factory.begin() as db:
        assert not await get(db, s.fence.owner, "PANEL", base.opportunity.key)
    assert not svc.source.counts[Signal.PUBLISHED]
    source.pages[first] = Snapshot(first, (base,))
    source.pages[second] = Snapshot(second, (replace(base, cause_ref=uuid7()),))
    (card,) = (await svc.visit(source.panel)).cards
    assert card.windows == problem.slots
    assert svc.source.counts[Signal.PUBLISHED] == 1
    assert await source.panel.unread() == 0


@pytest.mark.parametrize("phase", ["queue", "solve"])
async def test_whole_batch_deadline_includes_queue_and_late_verification(
    source: Source, monkeypatch: pytest.MonkeyPatch, phase: str
) -> None:
    import threading

    from dante.modules.watches import opportunities

    calling_thread = threading.current_thread()

    clock = 0.0
    count = 0
    original = opportunities.prepare

    def now() -> float:
        nonlocal clock
        if phase == "queue" and clock == 0 and threading.current_thread() is not calling_thread:
            clock = 1.0
        return clock

    def slow(row: Candidate, seconds: float) -> Proof | None:
        nonlocal clock, count
        count += 1
        assert seconds == 0.5
        result = original(row, seconds)
        clock = 1.0
        return result

    svc = source.service()
    owner = source.scene.fence.owner
    items = (source.course, replace(source.course, target=uuid7()))
    with monkeypatch.context() as patch:
        patch.setattr(opportunities, "monotonic", now)
        patch.setattr(opportunities, "prepare", slow)
        assert not await svc.source.compute(owner, items, source.policy)
        assert count == (0 if phase == "queue" else 1)
    assert len(await svc.source.compute(owner, items, source.policy)) == 2


async def test_two_catalogs_and_an_independent_surface_share_one_logical_interruption(
    source: Source,
) -> None:
    # Only the internal reservation seam is exercised. No avatar or transport.
    svc = source.service()
    s = source.scene
    panel = source.panel
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, panel.owner, "TOPIC", COURSES)
        assert topic
        version = topic.version_ref
    limits = Limits(uuid7(), COURSES, 60 * MIN, MIN, 5, 5)
    item = source.course.opportunity
    views = (
        item,
        replace(item, cause_ref=uuid7()),
        replace(item, cause_ref=uuid7(), origin=Origin.REVIEW),
    )
    assert {v.key for v in views} == {item.key}

    async def request(index: int) -> Route:
        candidate = views[index]
        grant = Permission(limits, version, candidate, True)
        return (await reserve(source.panel, candidate, lambda: grant)).route

    actions = await asyncio.gather(*(request(i) for i in range(len(views))))
    assert actions.count(Route.INTERRUPT) == 1
    assert actions.count(Route.DROP) == 2
    async with s.factory.begin() as db:
        slot = await get(db, panel.owner, "SLOT", item.key)
        assert slot
        revision = slot.version_ref
    await reconcile(panel, item.key, revision, "UNKNOWN")
    for i in reversed(range(len(views))):
        assert await request(i) is Route.DROP
    (card,) = (await svc.visit(panel)).cards
    assert card.ref == item.key
    assert not await panel.unread()
    assert svc.source.counts[Signal.PUBLISHED] == 1
    assert (await source.service().visit(source.panel)).cards == (card,)


async def test_period_reservation_checks_repeated_time_and_does_not_repeat_after_rule_change(
    source: Source,
) -> None:
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from dante.modules.intelligence.application.attention import (
        CivilPeriod,
        PeriodCursor,
        periodic_digest,
    )

    svc = source.service()
    s = source.scene
    panel = source.panel
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, panel.owner, "TOPIC", COURSES)
        assert topic
        version = topic.version_ref
    limits = Limits(uuid7(), COURSES, 60 * MIN, MIN, 3, 3)
    raw = source.course.opportunity
    rule = uuid7()
    cursor = PeriodCursor(panel.owner.person, raw.target, COURSES, 1, BASE - 60 * MIN, rule, "UTC")
    row = CivilPeriod(2, cursor.boundary, BASE, rule, "UTC", raw)
    items = periodic_digest(cursor, 2, (row,), BASE)
    assert items
    (item,) = items
    first = datetime(2027, 10, 31, 2, 15, tzinfo=ZoneInfo("Europe/Rome"))
    second = first.replace(fold=1)
    future = replace(item, deadline=second)
    grant = Permission(limits, version, future, True)
    changed = replace(grant, item=replace(item, deadline=first))
    assert (await reserve(panel, future, lambda: changed)).route is Route.DROP
    before = first.replace(year=2021, day=31)
    original = replace(grant, focus_until=before)
    altered = replace(original, focus_until=before.replace(fold=1))
    readings = iter((original, original, altered))
    assert (await reserve(panel, future, lambda: next(readings))).route is Route.DROP
    async with s.factory.begin() as db:
        assert not await get(db, panel.owner, "SLOT", item.key)

    assert (
        await reserve(panel, item, lambda: Permission(limits, version, item, True))
    ).route is Route.INTERRUPT
    updated = replace(
        row,
        rule=uuid7(),
        zone="Pacific/Auckland",
        replaces=(rule, "UTC"),
        candidate=replace(raw, material=uuid7()),
    )
    revised = periodic_digest(cursor, 2, (updated,), BASE)
    assert revised
    (other,) = revised
    assert other.key == item.key
    assert (
        await reserve(panel, other, lambda: Permission(limits, version, other, True))
    ).route is Route.DROP
    assert not await panel.unread()


async def test_transition_progress_recovers_only_a_contiguous_authorized_prefix(
    source: Source,
) -> None:
    from dante.modules.intelligence.application.attention import CoverageFact, StateChange
    from dante.modules.watches import progress as p

    s = source.scene
    panel = source.panel
    await source.service().switch(panel, None, frozenset(Origin), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, panel.owner, "TOPIC", COURSES)
        assert topic
        stream = p.Stream("TRANSITION", uuid7(), COURSES, topic.version_ref, Origin.DISCOVERY)
    epoch = uuid7()

    def change(n: int, value: bool) -> StateChange:
        at = BASE - (6 - n) * MIN
        return StateChange(epoch, n, CoverageFact(stream.ref, at, at, at, value))

    first, a, b, c, d, e = (
        change(i, v) for i, v in enumerate((False, True, True, False, True, False))
    )
    batch = p.Snapshot(
        s.fence, stream, uuid7(), BASE + MIN, 4, 3, p.Transitions(first, (c, a, b, a)), True
    )
    with pytest.raises(WorkError, match="unproven_history"):
        await p.observe(panel, stream, lambda *_: replace(batch, bootstrap=False))
    for other in (
        replace(batch, limit=3),
        replace(batch, expires=BASE),
        replace(batch, history=p.Transitions(first, (b, c))),
        replace(batch, history=p.Transitions(first, (a, b, c, change(1, False)))),
        replace(batch, fence=replace(s.fence, history=uuid7())),
    ):
        with pytest.raises(WorkError):
            await p.observe(panel, stream, lambda *_, data=other: data)
    with (
        expire_after_sql(s, panel, "INSERT INTO dante.attention_progress") as timed,
        pytest.raises(WorkError, match="not_permitted"),
    ):
        await p.observe(timed, stream, lambda *_: batch)
    results = await asyncio.gather(
        *(p.observe(source.panel, stream, lambda *_: batch) for _ in range(3))
    )
    assert sorted(result.replay for result in results) == [False, True, True]
    assert all(result.entries == (a,) for result in results)
    assert all(result.through == 3 for result in results)
    reordered = replace(batch, history=p.Transitions(first, (a, b, c)))
    assert (await p.observe(source.panel, stream, lambda *_: reordered)).replay
    conflict = replace(batch, history=p.Transitions(first, (a, change(2, False), c)))
    with pytest.raises(WorkError, match="conflicting_history"):
        await p.observe(panel, stream, lambda *_: conflict)

    following = replace(
        batch, revision=uuid7(), bootstrap=False, through=5, history=p.Transitions(c, (e, d))
    )
    for wrong in (change(3, True), replace(c, epoch=uuid7())):
        mismatch = replace(
            following,
            history=p.Transitions(
                wrong, (replace(d, epoch=wrong.epoch), replace(e, epoch=wrong.epoch))
            ),
        )
        with pytest.raises(WorkError, match="incomplete_history"):
            await p.observe(panel, stream, lambda *_, data=mismatch: data)
    responses = iter((following, None))
    with pytest.raises(WorkError, match="not_permitted"):
        await p.observe(panel, stream, lambda *_: next(responses))

    def resume(fence: Fence, requested: p.Stream, position: int | None) -> p.Snapshot:
        assert requested == stream
        assert position == 3
        assert fence == s.fence
        return following

    resumed = await p.observe(source.panel, stream, resume)
    assert not resumed.replay
    assert resumed.entries == (d,)
    assert resumed.through == 5
    with pytest.raises(WorkError, match="incomplete_history"):
        await p.observe(source.panel, stream, lambda *_: batch)
    source.enabled = False
    with pytest.raises(WorkError, match="not_permitted"):
        await p.observe(panel, stream, lambda *_: pytest.fail("read without permission"))
    assert not await panel.unread()
    from dante.modules.watches import recovery

    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1")
    async with s.factory.begin() as session:
        ledger = (await recovery.read_isolated(session, s.fence.owner, s.fence.epoch)).attention
        (cursor,) = ledger.cursors
        assert cursor.ref == stream.ref
        assert cursor.through == resumed.through
        assert ledger.totals.publications == 0
        assert not ledger.unresolved


async def test_period_progress_survives_restart_and_reuses_one_reservation(source: Source) -> None:
    from dante.modules.intelligence.application.attention import CivilPeriod, PeriodCursor
    from dante.modules.watches import progress as p

    panel = source.panel
    s = source.scene
    raw = source.course.opportunity
    svc = source.service()
    await svc.switch(panel, None, frozenset({raw.origin}), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, panel.owner, "TOPIC", COURSES)
        assert topic
        stream = p.Stream("PERIOD", raw.target, COURSES, topic.version_ref, raw.origin)
    rule = uuid7()
    init = PeriodCursor(panel.owner.person, raw.target, COURSES, 7, BASE - 60 * MIN, rule, "UTC")
    a = CivilPeriod(8, init.boundary, BASE - 30 * MIN, rule, "UTC", raw)
    b = CivilPeriod(9, a.end, BASE, uuid7(), "Europe/Rome", raw, (rule, "UTC"))
    batch = p.Snapshot(s.fence, stream, uuid7(), BASE + MIN, 3, 8, p.Periods(init, (a,)), True)
    for wrong in (
        replace(a, start=a.start + MIN),
        replace(a, candidate=replace(raw, origin=Origin.VISIT)),
        replace(a, candidate=replace(raw, recipient=uuid7())),
    ):
        altered = replace(batch, history=p.Periods(init, (wrong,)))
        with pytest.raises(WorkError):
            await p.observe(panel, stream, lambda *_, data=altered: data)

    # Discard the first result as if the response were lost after commit.
    await p.observe(panel, stream, lambda *_: batch)
    replayed = await p.observe(source.panel, stream, lambda *_: batch)
    assert replayed.replay
    (item,) = replayed.candidates
    assert not replayed.entries
    limits = Limits(uuid7(), COURSES, 60 * MIN, MIN, 3, 3)
    stage = ContactStage.VISIBILITY
    timing = Timing(stage, frozenset({stage}), MIN, MIN, MIN, MIN)
    grant = Permission(limits, stream.version, item, True, timing=timing)
    for drift in (None, MIN + timedelta(microseconds=1), -MIN - timedelta(microseconds=1)):
        untrusted = replace(grant, timing=replace(timing, drift=drift))

        def clock_permission(value: Permission = untrusted) -> Permission:
            return value

        suspended = await p.reserve_period(
            source.panel,
            stream,
            item,
            lambda *_: pytest.fail("unproven time must not consult the source"),
            clock_permission,
        )
        assert suspended.route is Route.DROP
    revoked_clock = replace(grant, timing=replace(timing, drift=None))
    checks = iter((grant, grant, grant, revoked_clock))
    rolled_back = await p.reserve_period(
        source.panel, stream, item, lambda *_: batch, lambda: next(checks)
    )
    assert rolled_back.route is Route.DROP
    async with s.factory.begin() as db:
        assert not await get(db, panel.owner, "SLOT", item.key)
    # The proposal is still in the raw source for another two minutes.
    s.at = item.deadline - 2 * MIN
    missed = await p.reserve_period(
        source.panel,
        stream,
        item,
        lambda *_: pytest.fail("expired timing cannot be reset"),
        lambda: grant,
    )
    assert missed.route is Route.DROP
    s.at = BASE
    for invalid in (None, replace(batch, revision=uuid7()), replace(batch, limit=0)):
        blocked = await p.reserve_period(
            panel, stream, item, lambda *_, answer=invalid: answer, lambda: grant
        )
        assert blocked.route is Route.DROP
    s.at = raw.deadline
    late_decision = await p.reserve_period(
        panel,
        stream,
        item,
        lambda *_: pytest.fail("expired contact must not access the source"),
        lambda: grant,
    )
    assert late_decision.route is Route.DROP
    s.at = BASE
    revoked = iter((batch, None))
    blocked = await p.reserve_period(panel, stream, item, lambda *_: next(revoked), lambda: grant)
    assert blocked.route is Route.DROP
    async with s.factory.begin() as db:
        assert not await get(db, panel.owner, "SLOT", item.key)
    results = await asyncio.gather(
        *(
            p.reserve_period(source.panel, stream, item, lambda *_: batch, lambda: grant)
            for _ in range(2)
        )
    )
    assert {d.route for d in results} == {Route.INTERRUPT, Route.DROP}
    cursor = replace(init, through=8, boundary=a.end)
    next_batch = replace(
        batch, revision=uuid7(), through=9, bootstrap=False, history=p.Periods(cursor, (b,))
    )
    conflict = replace(cursor, boundary=a.end - MIN)
    shifted = replace(
        next_batch, history=p.Periods(conflict, (replace(b, start=conflict.boundary),))
    )
    with pytest.raises(WorkError, match="incomplete_history"):
        await p.observe(panel, stream, lambda *_: shifted)
    changes = iter((next_batch, replace(next_batch, revision=uuid7())))
    with pytest.raises(WorkError, match="changed_history"):
        await p.observe(panel, stream, lambda *_: next(changes))
    result = await p.observe(source.panel, stream, lambda *_: next_batch)
    assert not result.replay
    assert result.through == 9
    assert result.candidates[0].key != item.key
    async with s.factory.begin() as db:
        slot = await get(db, panel.owner, "SLOT", item.key)
        assert slot
        old_revision = slot.version_ref
    await reconcile(panel, item.key, old_revision, "RELEASED")
    stale = await p.reserve_period(panel, stream, item, lambda *_: batch, lambda: grant)
    assert stale.route is Route.DROP
    s.at = raw.deadline
    late = replace(next_batch, expires=s.at + MIN)
    repeated = await p.observe(source.panel, stream, lambda *_: late)
    assert repeated.replay
    assert repeated.candidates == ()
    assert not await panel.unread()


@pytest.mark.parametrize("when", ["before", "after_sql", "output", "revision"])
async def test_reservation_rechecks_exposure_and_rejects_recycled_panel_causes(
    source: Source, when: str
) -> None:
    svc = source.service()
    panel = source.panel
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    page = await svc.visit(panel)
    assert page.version
    (card,) = page.cards
    async with source.scene.factory.begin() as db:
        published = await get(db, panel.owner, "PANEL", card.ref)
        assert published
        refs = {"output": card.ref, "revision": published.version_ref}
    item = replace(source.course.opportunity, target=uuid7(), cause_ref=refs.get(when, uuid7()))
    grant = Permission(Limits(uuid7(), COURSES, 60 * MIN, MIN, 2, 1), page.version, item, True)
    source.enabled = when != "before"
    checks = 0

    async def verify(*_: object) -> bool:
        nonlocal checks
        checks += 1
        if checks == 2 and when == "after_sql":
            source.enabled = False
        return True

    decision = await reserve(panel, item, lambda: grant, verify_source=verify)
    assert decision.route is Route.DROP
    assert checks == (2 if when == "after_sql" else 0)
    async with source.scene.factory.begin() as db:
        assert await get(db, panel.owner, "SLOT", item.key) is None


async def _attention_permissions(source: Source) -> tuple[Permission, Permission]:
    results = []
    revision = uuid7()
    for topic in (COURSES, INTERESTS):
        service = source.service()
        service.source.topic = topic
        await service.switch(source.panel, None, frozenset(Origin), source.policy.revision)
        settings = await service.preferences(source.panel)
        assert settings.version
        item = replace(source.course.opportunity, topic=topic)
        results.append(
            Permission(Limits(revision, topic, 60 * MIN, MIN, 4, 3), settings.version, item, True)
        )
    return results[0], results[1]


async def test_batch_reservation_has_bounded_reads_and_rotates_across_owner_sessions(
    source: Source,
) -> None:
    from sqlalchemy import event

    a, b = await _attention_permissions(source)
    s = source.scene
    engine = s.factory.kw["bind"].sync_engine
    reads = []

    def track(_connection: object, _cursor: object, statement: str, *args: object) -> None:
        if statement.lstrip().startswith("SELECT") and "attention_entry" in statement:
            reads.append(statement)

    for count, topic in ((1, COURSES), (24, INTERESTS), (8, COURSES)):
        choices = tuple(
            replace(g, item=replace(g.item, target=uuid7())) for g in (a, b) for _ in range(count)
        )
        if count == 1:
            choices = choices[:1]
        reads.clear()
        event.listen(engine, "before_cursor_execute", track)
        try:

            def current(rows: tuple[Permission, ...] = choices) -> tuple[Permission, ...]:
                return rows

            result = await reserve_next(source.panel, current, limit=2 * count)
        finally:
            event.remove(engine, "before_cursor_execute", track)
        assert result.decision.route is Route.INTERRUPT
        assert result.key == min(g.item.key for g in choices if g.item.topic == topic)
        assert result.revision
        assert len(reads) == 2
        async with s.factory.begin() as db:
            slot = await get(db, source.panel.owner, "SLOT", result.key)
            assert slot
            assert slot.version_ref == result.revision
            assert slot.topic_ref == topic
        s.at += MIN
    assert not await source.panel.unread()


async def test_batch_uses_remaining_critical_path_and_does_not_replace_a_late_winner(
    source: Source,
) -> None:

    a, b = await _attention_permissions(source)
    s = source.scene
    visible = ContactStage.VISIBILITY
    timing = Timing(visible, frozenset({visible}), 9 * MIN, MIN, MIN, timedelta(), 3 * MIN, MIN)
    # Work up to reservation was already performed. Only one minute remains to claim it.
    early = replace(b, item=replace(b.item, deadline=BASE + 7 * MIN), timing=timing)
    later = replace(a, item=replace(a.item, deadline=BASE + 3 * MIN, benefit=100))
    choices = (later, early)
    assert (await reserve_next(source.panel, lambda: choices, limit=1)).decision.route is Route.DROP
    before = iter((choices, choices, choices[:1]))
    changed = await reserve_next(source.panel, lambda: next(before), limit=2)
    assert changed.key is None
    with s.admin() as blocker:
        blocker.execute("LOCK TABLE dante.attention_entry IN SHARE MODE")
        request = asyncio.create_task(reserve_next(source.panel, lambda: choices, limit=2))
        await _waiting_write(blocker, request)
        s.at += MIN
    assert (await request).key is None
    async with s.factory.begin() as db:
        for grant in choices:
            assert await get(db, source.panel.owner, "SLOT", grant.item.key) is None
    assert (await reserve_next(source.panel, lambda: choices, limit=2)).key == later.item.key
    s.at += MIN
    fresh = replace(early, item=replace(early.item, deadline=s.at + 7 * MIN))
    selected = await reserve_next(source.panel, lambda: (fresh,), limit=1)
    assert selected.key == fresh.item.key
    async with s.factory.begin() as db:
        slot = await get(db, source.panel.owner, "SLOT", fresh.item.key)
        assert slot
        assert slot.use_before == s.at + MIN


async def test_batch_filters_conflicts_blocked_topics_and_unqualified_deadlines_in_any_order(
    source: Source,
) -> None:
    from itertools import permutations

    a, b = await _attention_permissions(source)
    hidden = replace(b, item=replace(b.item, deadline=BASE + 5 * MIN))
    rejected = replace(a, item=replace(a.item, benefit=100))
    wrong = replace(rejected, item=replace(rejected.item, material=uuid7()))
    no_proof = Timing(
        ContactStage.VISIBILITY, frozenset({ContactStage.ACCEPTANCE}), MIN, MIN, MIN, timedelta()
    )
    unsupported = replace(
        a, timing=no_proof, item=replace(a.item, target=uuid7(), deadline=BASE + 4 * MIN)
    )
    paused = replace(
        a, focus_until=BASE + 6 * MIN, item=replace(a.item, target=uuid7(), deadline=BASE + 7 * MIN)
    )
    valid = replace(a, item=replace(a.item, target=uuid7(), benefit=2))
    lower = replace(valid, item=replace(valid.item, target=uuid7(), benefit=1))
    other = source.service()
    other.source.topic = INTERESTS
    await other.switch(source.panel, b.topic_version, frozenset(), None)
    for pair in permutations((rejected, wrong)):
        choices = (*pair, hidden, unsupported, paused, lower, valid)

        def current(rows: tuple[Permission, ...] = choices) -> tuple[Permission, ...]:
            return rows

        winner = await reserve_next(source.panel, current, limit=len(choices))
        assert winner.key == valid.item.key
        assert winner.revision
        await reconcile(source.panel, winner.key, winner.revision, "RELEASED")
    result = await reserve_next(source.panel, lambda: (paused, hidden), limit=2)
    assert result.decision.route is Route.DEFER
    assert result.decision.retry == BASE + 6 * MIN


async def test_batch_and_singleton_share_the_last_slot_after_response_loss(source: Source) -> None:
    a, b = await _attention_permissions(source)
    a = replace(a, limits=replace(a.limits, personal=1))
    b = replace(b, limits=replace(b.limits, personal=1))
    choices = (a, b)
    # Competing producers have unrelated batch order and fresh Panel instances.
    one, two = await asyncio.gather(
        reserve_next(source.panel, lambda: choices, limit=2),
        reserve_next(source.panel, lambda: choices[::-1], limit=2),
    )
    winner, loser = sorted((one, two), key=lambda r: r.key is None)
    first, other = sorted((a, b), key=lambda g: (g.item.topic, g.item.key))
    assert winner.key == first.item.key
    assert winner.revision
    assert loser.key is None
    assert loser.decision.route is Route.DEFER
    await reconcile(source.panel, winner.key, winner.revision, "UNKNOWN")
    source.scene.at += 60 * MIN
    retry = replace(first, item=replace(first.item, origin=Origin.REVIEW, cause_ref=uuid7()))
    assert (await reserve(source.panel, retry.item, lambda: retry)).route is Route.DROP
    assert (await reserve_next(source.panel, lambda: choices, limit=2)).key == other.item.key


@pytest.mark.parametrize("operation", ["enable", "later", "later_revoked"])
async def test_suggestion_control_cannot_outlive_a_write_wait(
    source: Source, operation: str
) -> None:
    svc = source.service()
    s = source.scene
    panel = source.panel
    if operation == "enable":
        pending = svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    else:
        await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
        (card,) = (await svc.visit(panel)).cards
        pending = svc.respond(panel, card.ref, card.version, "later", "2027-01-14T12:15")
    with s.admin() as blocker:
        blocker.execute("LOCK TABLE dante.attention_entry IN SHARE MODE")
        request = asyncio.create_task(pending)
        await _waiting_write(blocker, request)
        if operation == "later":
            s.at += 15 * MIN
        else:
            source.enabled = False
    with pytest.raises(
        WorkError, match="invalid_deadline" if operation == "later" else "unavailable"
    ):
        await request
    source.enabled = True
    peer = source.service()
    if operation == "enable":
        assert not (await peer.preferences(panel)).version
    else:
        assert (await peer.visit(panel)).cards == (card,)
        assert svc.source.counts[Signal.SNOOZED] == 0
        source.enabled = False
        await peer.respond(panel, card.ref, card.version, "dismiss")
        assert peer.source.counts[Signal.DISMISSED] == 1


async def _waiting_write[T](blocker: psycopg.Connection[Any], request: asyncio.Task[T]) -> None:
    """Only advance the clock once this connection really blocks the write."""
    async with asyncio.timeout(10):
        while True:
            waiting = blocker.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM pg_locks
                    WHERE relation='dante.attention_entry'::regclass
                      AND mode='RowExclusiveLock' AND NOT granted
                      AND pg_backend_pid()=ANY(pg_blocking_pids(pid))
                )
            """).fetchone()
            if waiting and waiting[0]:
                return
            if request.done():
                pytest.fail(f"request finished before the protected write: {request.exception()}")
            await asyncio.sleep(0.01)


async def test_batch_refuses_contradictory_personal_or_topic_limits(source: Source) -> None:
    a, b = await _attention_permissions(source)
    split = replace(a, item=replace(a.item, target=uuid7()), limits=replace(a.limits, per_topic=8))
    incompatible = replace(b, limits=replace(b.limits, personal=b.limits.personal + 1))
    for other in (split, incompatible):

        def current(peer: Permission = other) -> tuple[Permission, ...]:
            return (a, peer)

        assert (await reserve_next(source.panel, current, limit=2)).decision.route is Route.DROP
    assert (await reserve_next(source.panel, lambda: (a, b), limit=2)).revision


async def test_stopped_topic_still_accepts_dismissal_but_never_queues_a_new_snooze(
    source: Source,
) -> None:
    svc = source.service()
    panel = source.panel
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    page = await svc.visit(panel)
    (card,) = page.cards
    peer = source.service()
    await peer.switch(panel, page.version, frozenset(), None)
    with pytest.raises(WorkError, match="unavailable"):
        await svc.respond(panel, card.ref, card.version, "later", "2027-01-14T12:15")
    await svc.respond(panel, card.ref, card.version, "dismiss")
    disabled = await peer.preferences(panel)
    await peer.switch(panel, disabled.version, frozenset(Origin), source.policy.revision)
    assert not (await peer.visit(panel)).cards


async def test_attempt_receipt_loss_blocks_every_producer_until_correlated_evidence(
    source: Source,
) -> None:
    import socket

    from dante.modules.watches.attention_budget import AttemptReceipt, settle_attempt

    first, _ = await _attention_permissions(source)
    grants = (first,)
    panel = source.panel
    selected = await reserve_next(panel, lambda: grants, limit=1)
    assert selected.key == first.item.key
    assert selected.revision
    key, attempt = first.item.key, selected.revision
    # The peer records every frame, offers no deduplication and loses the reply.
    # No external network or real notification. Only synthetic identifiers cross.
    client, peer = socket.socketpair()
    with client, peer:
        client.settimeout(1)
        peer.settimeout(1)
        client.sendall(key.bytes + attempt.bytes)
        client.shutdown(socket.SHUT_WR)
        with peer.makefile("rb") as stream:
            assert stream.read() == key.bytes + attempt.bytes
        peer.shutdown(socket.SHUT_WR)
        assert client.recv(1) == b""

    # Even loss of the local completion must leave the committed slot occupied.
    assert (await reserve_next(source.panel, lambda: grants, limit=1)).key is None
    await settle_attempt(panel, selected, None)
    async with source.scene.factory.begin() as db:
        slot = await get(db, panel.owner, "SLOT", key)
        assert slot
        assert slot.state == "UNKNOWN"
        unknown = slot.version_ref
    assert unknown != attempt
    with pytest.raises(WorkError, match="revision_conflict"):
        await reconcile(source.panel, key, unknown, "RELEASED")
    with pytest.raises(WorkError, match="revision_conflict"):
        await reconcile(source.panel, key, attempt, "RELEASED")
    await settle_attempt(source.panel, selected, None)
    for wrong in (
        AttemptReceipt(uuid7(), attempt, "REJECTED"),
        AttemptReceipt(key, unknown, "REJECTED"),
        AttemptReceipt(key, attempt, "REJECTED"),
    ):
        candidate = (
            replace(selected, revision=unknown)
            if wrong.attempt == attempt and wrong.key == key
            else selected
        )
        with pytest.raises(WorkError, match="revision_conflict"):
            await settle_attempt(source.panel, candidate, wrong)
    source.scene.at += 60 * MIN
    other = replace(first, item=replace(first.item, origin=Origin.REVIEW, cause_ref=uuid7()))
    one, two = await asyncio.gather(
        reserve(source.panel, other.item, lambda: other),
        reserve_next(source.panel, lambda: grants, limit=1),
    )
    assert one.route is Route.DROP
    assert two.key is None
    async with source.scene.factory.begin() as db:
        current = await get(db, panel.owner, "SLOT", key)
        assert current
        assert current.version_ref == unknown
        assert current.state == "UNKNOWN"
    accepted = AttemptReceipt(key, attempt, "ACCEPTED")
    await settle_attempt(source.panel, selected, accepted)
    await settle_attempt(source.panel, selected, accepted)
    with pytest.raises(WorkError, match="revision_conflict"):
        await settle_attempt(source.panel, selected, replace(accepted, outcome="REJECTED"))
    assert (await reserve_next(source.panel, lambda: grants, limit=1)).key is None
    async with source.scene.factory.begin() as db:
        final = await get(db, panel.owner, "SLOT", key)
        assert final
        assert final.state == "ACCEPTED"

    from dante.modules.watches import recovery
    from dante.modules.watches.attention_recovery import Totals

    s = source.scene
    with s.admin() as conn:
        conn.execute("UPDATE dante.watch_epoch SET state='ISOLATED',generation=generation+1")
    async with s.factory.begin() as session:
        actual = (await recovery.read_isolated(session, s.fence.owner, s.fence.epoch)).attention
    assert actual.totals == Totals(0, 0, 0, 0, 0, 1, 0)
    assert not actual.unresolved
    earlier = replace(
        actual,
        records=tuple(
            r._replace(state="UNKNOWN", version=unknown) if r.kind == "SLOT" else r
            for r in actual.records
        ),
    )
    assert earlier.unresolved == (key,)
    for hints in ((), ((key, uuid7()),), ((key, attempt), (key, attempt))):
        with pytest.raises(WorkError, match="divergent_history"):
            actual.compare(earlier, hints)
    actual.compare(earlier, ((key, attempt),))
    with pytest.raises(WorkError, match="divergent_history"):
        earlier.compare(actual, ())


async def test_proven_non_acceptance_requires_a_new_arbitration_and_attempt(
    source: Source,
) -> None:
    from dante.modules.watches.attention_budget import AttemptReceipt, settle_attempt

    first, _ = await _attention_permissions(source)
    panel = source.panel
    grants = (first,)
    original = await reserve_next(panel, lambda: grants, limit=1)
    assert original.revision
    key = first.item.key
    rejected = AttemptReceipt(key, original.revision, "REJECTED")
    await settle_attempt(panel, original, None)
    await settle_attempt(source.panel, original, rejected)
    again = await reserve_next(source.panel, lambda: grants, limit=1)
    assert again.key == key
    assert again.revision
    assert again.revision != original.revision
    with pytest.raises(WorkError, match="revision_conflict"):
        await settle_attempt(panel, original, rejected)
    with pytest.raises(WorkError, match="revision_conflict"):
        await settle_attempt(panel, again, rejected)
    assert (await reserve_next(source.panel, lambda: grants, limit=1)).key is None


async def test_live_capacity_versions_the_visible_windows_without_republishing(
    source: Source,
) -> None:
    from dante.modules.temporal.course_plan import Supply
    from dante.modules.temporal.plan_constraints import Itinerary, Reservation, Resource, Transfer

    svc = source.service()
    panel = source.panel
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    base = source.course.problem
    one, two = base.slots
    slots = (Window(one.start, one.end + 20 * MIN), two)

    def publish(offset: int, *, travel: bool = False) -> None:
        bookings = tuple(Reservation(a, b, 1) for a, b in ((0, offset), (offset + 70, 90)) if a < b)
        stock = Resource("facility", 1, (1, 1), bookings)
        route = (
            Itinerary("trip", ("X", "X"), (), (Transfer("X", "X", ((0, 0),)),)) if travel else None
        )
        supply = Supply(base.owner, base.calendar, base.method, uuid7(), slots, (stock,), route)
        row = replace(source.course, problem=replace(base, slots=slots, supply=supply))
        for key in source.pages:
            source.pages[key] = Snapshot(key, (row,))

    publish(0)
    (original,) = (await svc.visit(panel)).cards
    assert original.windows == (one, two)
    assert await svc.explain(panel, original) is not None
    publish(20)
    assert await svc.explain(panel, original) is None
    (current,) = (await svc.visit(panel)).cards
    assert current.windows == (Window(one.start + 20 * MIN, one.end + 20 * MIN), two)
    assert current.ref == original.ref
    assert current.version != original.version
    assert await svc.explain(panel, original) is None
    assert await svc.explain(panel, current) is not None
    with pytest.raises(WorkError, match="revision_conflict"):
        await svc.respond(panel, original.ref, original.version, "dismiss")
    publish(20)
    assert (await svc.visit(panel)).cards == (current,)
    publish(20, travel=True)
    assert not (await svc.visit(panel)).cards
    publish(20)
    assert (await svc.visit(panel)).cards == (current,)
    assert svc.source.counts[Signal.PUBLISHED] == 1
    assert await panel.unread() == 0


async def test_panel_reads_stay_bounded_from_one_to_full_catalog(source: Source) -> None:
    from sqlalchemy import event

    svc, peer = source.service(), source.service()
    svc.source.topic = peer.source.topic = INTERESTS
    panel, scene = source.panel, source.scene
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    engine = scene.factory.kw["bind"].sync_engine
    reads: list[str] = []

    def track(_connection: object, _cursor: object, statement: str, *args: object) -> None:
        if statement.lstrip().startswith("SELECT") and "attention_entry" in statement:
            reads.append(statement)

    def measure() -> int:
        size = len(reads)
        reads.clear()
        return size

    sizes = []
    for count in (1, 32):
        sources = tuple(uuid7() for _ in range(count))
        source.policy = replace(
            source.policy, sources=frozenset(sources), per_source=1, batch=count
        )
        source.pages = {
            k: Snapshot(
                k,
                (
                    Interest(
                        replace(source.course.opportunity, topic=INTERESTS, target=uuid7()),
                        "Evento",
                        "Spazio",
                    ),
                ),
            )
            for k in sources
        }
        event.listen(engine, "before_cursor_execute", track)
        try:
            await svc.review(scene.factory, source, scene.fence, sources[0])
            review = measure()
            cards = (await svc.visit(panel)).cards
            sizes.append((review, measure()))
        finally:
            event.remove(engine, "before_cursor_execute", track)
        assert len(cards) == count
    assert sizes[0] == sizes[1]
    assert 0 < sizes[0][0] <= 8
    assert 0 < sizes[0][1] <= 10
    await svc.review(scene.factory, source, scene.fence, sources[0])
    await peer.respond(panel, cards[0].ref, cards[0].version, "dismiss")
    await peer.respond(panel, cards[1].ref, cards[1].version, "later", "2027-01-14T12:15")
    assert (await svc.visit(panel)).cards == cards[2:]
    scene.at += 15 * MIN
    resumed = (await svc.visit(panel)).cards
    assert resumed[0].version != cards[1].version
    assert resumed == (replace(cards[1], version=resumed[0].version), *cards[2:])


async def test_panel_diagnostics_distinguish_input_rows_from_disputed_opportunities(
    source: Source,
) -> None:
    s = source.scene
    item = source.course
    first, second = source.pages
    other = replace(item, target=uuid7())
    policy = replace(source.policy, per_source=2, batch=2)
    returned = uuid7()
    pages = (
        Snapshot(
            first,
            (
                item,
                item,
                other,
                replace(item, cause_ref=returned),
                replace(item, until=s.at),
                replace(item, target=uuid7(), problem=replace(item.problem, complete=False)),
                replace(item, problem=replace(item.problem, owner=uuid7()), cause_ref=returned),
            ),
        ),
        Snapshot(
            second,
            (
                replace(item, problem=replace(item.problem, minimum=25)),
                replace(item, target=uuid7()),
            ),
        ),
    )
    for order in (pages, pages[::-1]):
        evaluator = source.service().source
        assert (
            len(evaluator.candidates(s.fence, policy, s.at, set(), order, frozenset({returned})))
            == 2
        )
        assert evaluator.blocked == {
            Block.SCOPE: 1,
            Block.RETURNED_OUTPUT: 1,
            Block.PRESENTATION: 1,
            Block.INELIGIBLE: 1,
        }
        assert evaluator.counts[Signal.BLOCKED] == sum(evaluator.blocked.values())
        assert evaluator.counts[Signal.DISPUTED] == 1
        assert evaluator.counts[Signal.OVER_BATCH] == 0
        clean = (Snapshot(first, (item, other)), Snapshot(second, (replace(item, target=uuid7()),)))
        assert len(evaluator.candidates(s.fence, policy, s.at, set(), clean, frozenset())) == 2
        assert evaluator.counts[Signal.DISPUTED] == 1
        assert evaluator.counts[Signal.OVER_BATCH] == 1


@pytest.mark.parametrize("bounded", [True, False])
async def test_snapshot_burst_batches_only_matching_source_and_preserves_a_late_change(
    source: Source, monkeypatch: pytest.MonkeyPatch, bounded: bool
) -> None:
    from dante.modules.watches.deferred import Lane, Limits

    s = source.scene
    svc = source.service()
    lane = Lane(Limits(2, 2, 2, timedelta(seconds=1), timedelta(seconds=8))) if bounded else None
    runtime = WatchRuntime(source, (s.fence,), svc, refresh_lane=lane)
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    first, other = source.pages
    calls: list[UUID] = []
    entered, go = asyncio.Event(), asyncio.Event()
    real = Suggestions.review

    async def observe(
        self: Suggestions, factory: Any, policy: Any, fence: Fence, key: UUID
    ) -> None:
        calls.append(key)
        if key == first and calls.count(first) == 1:
            entered.set()
            await go.wait()
        await real(self, factory, policy, fence, key)

    monkeypatch.setattr(Suggestions, "review", observe)

    async def burst(n: int, key: UUID) -> None:
        await asyncio.gather(*(runtime.source_changed(s.factory, s.fence, key) for _ in range(n)))

    async with runtime.running(s.factory), asyncio.timeout(10):
        wave = asyncio.create_task(burst(200, first))
        try:
            await entered.wait()
            assert calls == [first]
            await burst(13, other)
            assert calls == [first, other]
            late = asyncio.create_task(burst(29, first))
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            assert calls == [first, other]
            go.set()
            await asyncio.gather(wave, late)
            assert calls == [first, other, first]
            assert svc.source.counts[Signal.PUBLISHED] == 0
            assert not await source.panel.unread()
        finally:
            go.set()
            await asyncio.gather(wave, return_exceptions=True)
    await runtime.source_changed(s.factory, s.fence, first)
    assert calls == [first, other, first]


async def test_history_burst_keeps_every_entry_without_turning_a_missing_position_into_a_sample(
    source: Source,
) -> None:
    from dante.modules.intelligence.application.attention import CoverageFact, StateChange
    from dante.modules.watches import progress as p

    s = source.scene
    panel = source.panel
    await source.service().switch(panel, None, frozenset(Origin), source.policy.revision)
    async with s.factory.begin() as db:
        topic = await get(db, panel.owner, "TOPIC", COURSES)
        assert topic
        stream = p.Stream("TRANSITION", uuid7(), COURSES, topic.version_ref, Origin.DISCOVERY)
    epoch = uuid7()

    def change(n: int) -> StateChange:
        at = BASE - timedelta(seconds=60 - n)
        return StateChange(epoch, n, CoverageFact(stream.ref, at, at, BASE, n % 2 == 1))

    first = change(0)
    sequence = tuple(change(i) for i in range(1, 41))
    records = tuple(reversed(sequence)) * 5
    batch = p.Snapshot(
        s.fence, stream, uuid7(), BASE + MIN, len(records), 40, p.Transitions(first, records), True
    )
    gap = replace(
        batch, history=p.Transitions(first, tuple(r for r in records if r.position != 22))
    )
    with pytest.raises(WorkError, match="incomplete_history"):
        await p.observe(panel, stream, lambda *_: gap)
    accepted = await p.observe(panel, stream, lambda *_: batch)
    assert not accepted.replay
    assert accepted.entries == sequence[::2]
    replay = await p.observe(
        source.panel, stream, lambda *_: replace(batch, history=p.Transitions(first, sequence))
    )
    assert replay.replay
    assert replay.entries == accepted.entries
    assert replay.through == 40
    assert not await panel.unread()


async def test_snapshot_cancelled_leader_hands_off_and_a_failed_read_does_not_multiply(
    source: Source,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    s = source.scene
    runtime = WatchRuntime(source, (s.fence,), source.service())
    key = next(iter(source.pages))
    count = 0
    entered = asyncio.Event()

    async def read(*args: object) -> None:
        nonlocal count
        count += 1
        if count == 1:
            entered.set()
            await asyncio.Event().wait()
        elif count == 3:
            raise WorkError("source_unavailable")

    monkeypatch.setattr(Suggestions, "review", read)

    async def signal() -> None:
        await runtime.source_changed(s.factory, s.fence, key)

    async with runtime.running(s.factory), asyncio.timeout(10):
        leader = asyncio.create_task(signal())
        followers = [asyncio.create_task(signal()) for _ in range(12)]
        await entered.wait()
        followers.pop().cancel()
        leader.cancel()
        with pytest.raises(asyncio.CancelledError):
            await leader
        await asyncio.gather(*followers)
        assert count == 2
        failures = await asyncio.gather(*(signal() for _ in range(30)), return_exceptions=True)
        assert all(
            isinstance(exc, WorkError) and str(exc) == "source_unavailable" for exc in failures
        )
        assert count == 3
        await signal()
        assert count == 4
        assert not runtime._refresh


@pytest.mark.parametrize("informational", [False, True])
async def test_explanation_rechecks_the_shown_material_without_republishing_or_learning(
    source: Source, monkeypatch: pytest.MonkeyPatch, informational: bool
) -> None:
    from opentelemetry.context import Context
    from opentelemetry.sdk.trace import TracerProvider
    from sqlalchemy import event

    from dante.modules.watches.suggestions import SuggestionEvidence

    panel = source.panel
    svc = source.service()
    if informational:
        svc.source.topic = INTERESTS
        detail = Interest(
            replace(source.course.opportunity, topic=INTERESTS), "Discover", "Current"
        )
        source.pages = {k: Snapshot(k, (detail,)) for k in source.pages}
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    (card,) = (await svc.visit(panel)).cards
    peer = source.service()
    peer.source.topic = svc.source.topic

    async def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("A diagnosis must never start another search")

    monkeypatch.setattr(Coordinator, "compute", forbidden)
    engine = source.scene.factory.kw["bind"].sync_engine
    writes = []

    def observe(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
        if statement.strip().split()[0].upper() in {"INSERT", "DELETE", "UPDATE"}:
            writes.append(statement.split()[0])

    event.listen(engine, "before_cursor_execute", observe)
    try:
        provider = TracerProvider(shutdown_on_exit=False)
        try:
            tracer = provider.get_tracer("test.suggestion.review")
            with tracer.start_as_current_span("review", context=Context()) as first:
                evidence = await peer.explain(panel, card)
            with tracer.start_as_current_span("review", context=Context()) as second:
                assert await svc.explain(panel, card) == evidence
            assert first.get_span_context().trace_id != second.get_span_context().trace_id
        finally:
            provider.shutdown()
        assert evidence == SuggestionEvidence(
            card.origin,
            card.deadline,
            len(card.windows),
            None if informational else source.course.problem.total,
            None if informational else sum((w.end - w.start) // MIN for w in card.windows),
            False,
        )
        for different in (
            replace(card, ref=uuid7()),
            replace(card, version=uuid7()),
            replace(card, deadline=card.deadline - MIN),
            replace(card, origin=Origin.VISIT),
            replace(card, detail="replacement"),
            replace(card, windows=() if card.windows else source.course.problem.slots),
        ):
            assert await peer.explain(panel, different) is None
        original = source.pages
        source.pages = {}
        assert await peer.explain(panel, card) is None
        assert not peer.source.counts
        assert not peer.source.blocked
        source.pages = original
        assert await peer.explain(panel, card) == evidence
        original_read = peer.source.read
        reads = 0

        def withdraw(f: Fence, k: UUID, origins: frozenset[Origin]) -> Snapshot | None:
            nonlocal reads
            reads += 1
            if reads > len(original):
                return Snapshot(k, ())
            return original_read(f, k, origins)

        peer.source.read = withdraw
        assert await peer.explain(panel, card) is None
        assert reads == 2 * len(original)
        source.enabled = False
        assert await peer.explain(panel, card) is None
        assert reads == 2 * len(original)
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    assert not writes
    assert not peer.source.counts[Signal.PUBLISHED]
    assert await panel.unread() == 0


@pytest.mark.parametrize("operation", ["enable", "later", "publish", "reserve", "settings"])
async def test_suggestion_rechecks_database_time_after_sql(source: Source, operation: str) -> None:
    svc = source.service()
    s, original = source.scene, source.panel
    topic = svc.source.topic
    if operation != "enable":
        await svc.switch(original, None, frozenset(Origin), source.policy.revision)
    prior = await svc.preferences(original)
    if operation == "later":
        (card,) = (await svc.visit(original)).cards
    statement = {
        "settings": "FROM dante.attention_entry",
        "later": "UPDATE dante.attention_entry",
    }.get(operation, "INSERT INTO dante.attention_entry")
    item = source.course.opportunity
    with expire_after_sql(s, original, statement) as panel:
        if operation == "reserve":
            assert prior.version
            grant = Permission(
                Limits(uuid7(), topic, 60 * MIN, MIN, 2, 1), prior.version, item, True
            )
            assert (await reserve(panel, item, lambda: grant)).route is Route.DROP
        elif operation == "publish":
            assert not (await svc.visit(panel)).cards
            assert svc.source.counts[Signal.PUBLISHED] == 0
        else:
            if operation == "enable":
                pending: Awaitable[object] = svc.switch(
                    panel, None, frozenset(Origin), source.policy.revision
                )
            elif operation == "later":
                pending = svc.respond(panel, card.ref, card.version, "later", "2027-01-14T12:15")
            else:
                pending = svc.preferences(panel)
            with pytest.raises(WorkError, match="unavailable"):
                await pending
    assert await svc.preferences(original) == prior
    async with s.factory.begin() as db:
        assert await get(db, original.owner, "SLOT", item.key) is None
        row = await get(db, original.owner, "PANEL", item.key)
        if operation == "later":
            assert row
            assert row.state == "SHOWN"
            assert row.version_ref == card.version
        else:
            assert row is None


async def test_preparation_rechecks_authority_after_registering_personal_copy(
    source: Source,
) -> None:
    svc, s = source.service(), source.scene
    source.policy = replace(source.policy, memory_generation=1)
    await svc.switch(source.panel, None, frozenset(Origin), source.policy.revision)
    key = next(iter(source.pages))
    with (
        expire_after_sql(s, source.panel, "INSERT INTO dante.memory_copy") as panel,
        pytest.raises(WorkError, match="unproven_history"),
    ):
        await svc.review(s.factory, panel.policy, s.fence, key)
    assert panel.owner not in svc._ready
    with s.admin() as conn:
        assert conn.execute("SELECT COUNT(*) FROM dante.memory_copy").fetchone() == (0,)
    await svc.review(s.factory, source, s.fence, key)
    assert panel.owner in svc._ready


@pytest.mark.parametrize("action", ["visit", "review", "explain", "rank", "solve"])
async def test_timed_loss_prevents_the_next_dependent_read(
    source: Source, action: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    svc, s = source.service(), source.scene
    original = source.panel
    await svc.switch(original, None, frozenset(Origin), source.policy.revision)
    if action == "explain":
        (card,) = (await svc.visit(original)).cards
    snapshot = svc.source.read
    reads = 0

    def track(f: Fence, key: UUID, origins: frozenset[Origin]) -> Snapshot | None:
        nonlocal reads
        reads += 1
        return snapshot(f, key, origins)

    async def forbidden(*args: object) -> None:
        pytest.fail("No computation after losing the time-bound authorization")

    monkeypatch.setattr(Coordinator, "compute", forbidden)
    svc.source.read = track
    sql = "FROM dante.attention_entry"
    # The third read checks derived sources. The fourth checks suppression.
    if action == "rank":
        monkeypatch.setattr(Coordinator, "candidates", lambda *_: pytest.fail("late ranking"))
    occurrence = {"rank": 3, "solve": 4}.get(action, 1)
    with expire_after_sql(s, original, sql, occurrence=occurrence) as panel:
        if action == "explain":
            assert await svc.explain(panel, card) is None
        elif action == "review":
            key = next(iter(source.pages))
            with pytest.raises(WorkError, match="unavailable"):
                await svc.review(s.factory, panel.policy, s.fence, key)
            assert panel.owner not in svc._ready
        else:
            with pytest.raises(WorkError, match="unavailable"):
                await svc.visit(panel)
    assert reads == (len(source.pages) if action in {"solve", "rank"} else 0)
    assert svc.source.counts[Signal.PUBLISHED] == int(action == "explain")


@pytest.mark.parametrize("topic", [COURSES, INTERESTS])
async def test_topic_and_origin_permissions_share_one_owner_read(
    source: Source, topic: UUID
) -> None:
    from sqlalchemy import event

    svc, panel = source.service(), source.panel
    svc.source.topic = topic
    engine = source.scene.factory.kw["bind"].sync_engine
    reads = 0

    def track(_connection: object, _cursor: object, sql: str, *args: object) -> None:
        nonlocal reads
        if sql.lstrip().startswith("SELECT") and "FROM dante.attention_entry" in " ".join(
            sql.split()
        ):
            reads += 1

    page = await svc.preferences(panel)
    assert page.version is None
    for requested in (frozenset(Origin), *(frozenset({one}) for one in Origin), frozenset()):
        before: UUID | None = page.version
        reads = 0
        event.listen(engine, "before_cursor_execute", track)
        try:
            await svc.switch(panel, before, requested, source.policy.revision)
        finally:
            event.remove(engine, "before_cursor_execute", track)
        assert reads == 1
        page = await svc.preferences(panel)
        assert page.version
        assert page.version != before
        assert page.origins == tuple(sorted(requested))
        with pytest.raises(WorkError, match="revision_conflict"):
            await svc.switch(panel, before, frozenset(Origin), source.policy.revision)
        assert await svc.preferences(panel) == page


@pytest.mark.parametrize("stage", ["inactive", "publication"])
async def test_failed_grant_never_returns_private_settings_on_empty_visit(
    source: Source, stage: str
) -> None:
    svc, panel = source.service(), source.panel
    await svc.switch(panel, None, frozenset(Origin), source.policy.revision)
    page = await svc.preferences(panel)
    statement = "INSERT INTO dante.attention_entry"
    if stage == "inactive":
        await svc.switch(panel, page.version, frozenset(), None)
        statement = "FROM dante.attention_entry"
    with expire_after_sql(source.scene, panel, statement) as expired:
        hidden = await svc.visit(expired)
    assert hidden.version is None
    assert hidden.policy_ref is None
    assert not hidden.available
    assert not hidden.origins
    assert not hidden.cards
    assert (await svc.preferences(panel)).version


async def test_shared_pool_keeps_topic_changes_and_card_controls_with_the_owner(
    source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.integration.database.watch_support import owner_scene

    s = source.scene
    svc = source.service()
    first = source.panel
    await svc.switch(first, None, frozenset(Origin), source.policy.revision)
    page = await svc.visit(first)
    (card,) = page.cards
    async with owner_scene(s.db, monkeypatch) as other:
        with s.admin() as conn:
            conn.execute(
                "UPDATE dante.auth_session SET expires_at=%s WHERE auth_session_ref=%s",
                (BASE + 500 * 1440 * MIN, other.ctx.principal.auth_session_ref),
            )
        peer = replace(source, scene=other)
        second = replace(peer.panel, factory=first.factory)
        other_svc = peer.service()
        assert (await other_svc.preferences(second)).version is None
        await other_svc.switch(second, None, frozenset({Origin.VISIT}), source.policy.revision)
        before = await other_svc.preferences(second)
        assert before.origins == (Origin.VISIT,)
        for service, panel, wrong in (
            (svc, first, before.version),
            (other_svc, second, page.version),
        ):
            with pytest.raises(WorkError, match="revision_conflict"):
                await service.switch(panel, wrong, frozenset(), None)
        for ref in (card.ref, uuid7()):
            with pytest.raises(WorkError, match="missing"):
                await other_svc.respond(second, ref, card.version, "dismiss")
        assert await other_svc.explain(second, card) is None
        assert await svc.visit(first) == page
        await svc.respond(first, card.ref, card.version, "dismiss")
        assert not (await svc.visit(first)).cards
        assert await other_svc.preferences(second) == before
